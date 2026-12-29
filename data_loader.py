import math
import pandas as pd
import streamlit as st
from data_loader import LEAGUES, load_results

st.set_page_config(page_title="Football Predictions", layout="wide")
st.title("Football predictions")

def prepare(df):
    df = df.copy()
    required = ["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"]
    missing = [c for c in required if c not in df]
    if missing:
        raise ValueError("Missing columns: " + ", ".join(missing))
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce", dayfirst=True)
    for c in ["FTHG", "FTAG", "HC", "AC"]:
        if c in df:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=required)
    df = df[(df.FTHG >= 0) & (df.FTAG >= 0)]
    return df.sort_values("Date").reset_index(drop=True)

def team_stats(df, team, home, league_for, league_against):
    h = df[df.HomeTeam == team]
    a = df[df.AwayTeam == team]
    games = pd.concat([
        h.assign(gf=h.FTHG, ga=h.FTAG, cf=h.get("HC", float("nan")), ca=h.get("AC", float("nan")), venue=1),
        a.assign(gf=a.FTAG, ga=a.FTHG, cf=a.get("AC", float("nan")), ca=a.get("HC", float("nan")), venue=0)
    ]).sort_values("Date")
    # Shrink small samples toward league averages.
    def estimate(series, prior, weight=5):
        s = series.dropna()
        return (s.sum() + weight * prior) / (len(s) + weight)
    def blended(col, prior):
        if games.empty:
            return prior
        return sum(w * estimate(games.tail(n)[col], prior) for n,w in [(5,.4),(10,.35),(20,.25)])
    venue = games[games.venue == int(home)]
    gf = .65 * blended("gf", league_for) + .35 * estimate(venue.gf.tail(10), league_for)
    ga = .65 * blended("ga", league_against) + .35 * estimate(venue.ga.tail(10), league_against)
    return {"gf": gf, "ga": ga, "cf": blended("cf", 5), "ca": blended("ca", 5), "n": len(games)}

def predict(df, home, away):
    if len(df) < 5:
        raise ValueError("At least five completed historical matches are required.")
    lh = max(float(df.FTHG.mean()), .2)
    la = max(float(df.FTAG.mean()), .2)
    avg = (lh + la) / 2
    h = team_stats(df, home, True, avg, avg)
    a = team_stats(df, away, False, avg, avg)
    # Partial league home advantage; no additional home bonus.
    xh = min(6, max(.15, lh * h["gf"] / avg * a["ga"] / avg))
    xa = min(6, max(.15, la * a["gf"] / avg * h["ga"] / avg))
    def pois(k, lam):
        return math.exp(-lam) * lam**k / math.factorial(k)
    ph = [pois(i, xh) for i in range(21)]
    pa = [pois(i, xa) for i in range(21)]
    p = {"Home": 0., "Draw": 0., "Away": 0., "Over 2.5": 0., "BTTS Yes": 0.}
    scores = []
    for i in range(21):
        for j in range(21):
            v = ph[i] * pa[j]
            p["Home" if i > j else "Draw" if i == j else "Away"] += v
            if i+j >= 3: p["Over 2.5"] += v
            if i and j: p["BTTS Yes"] += v
            scores.append((v, i, j))
    p["Under 2.5"] = 1-p["Over 2.5"]
    p["BTTS No"] = 1-p["BTTS Yes"]
    return p, xh, xa, sorted(scores, reverse=True)[:5], h, a

def backtest(df, count):
    rows = []
    # Each match uses only earlier dates (not other results from the same date).
    for _, match in df.tail(count).iterrows():
        hist = df[df.Date.dt.normalize() < match.Date.normalize()]
        if len(hist) < 30:
            continue
        p, *_ = predict(hist, match.HomeTeam, match.AwayTeam)
        actual = "Home" if match.FTHG > match.FTAG else "Away" if match.FTHG < match.FTAG else "Draw"
        pick = max(["Home", "Draw", "Away"], key=lambda k: p[k])
        over = match.FTHG + match.FTAG >= 3
        btts = match.FTHG > 0 and match.FTAG > 0
        rows.append({"Date": match.Date.date(), "Home": match.HomeTeam, "Away": match.AwayTeam,
                     "Score": f"{int(match.FTHG)}-{int(match.FTAG)}", "Pick": pick,
                     "1X2 correct": pick == actual, "Over 2.5 correct": (p["Over 2.5"] >= .5) == over,
                     "BTTS correct": (p["BTTS Yes"] >= .5) == btts,
                     "1X2 Brier": sum((p[k] - int(k == actual))**2 for k in ["Home","Draw","Away"])})
    return pd.DataFrame(rows)

league = st.selectbox("League", list(LEAGUES))
season = st.text_input("Season code", "2627", help="Use the code used by your data repository, e.g. 2627.")
upload = st.file_uploader("Optional: upload results CSV instead", type="csv")
try:
    raw = pd.read_csv(upload) if upload is not None else load_results(league, season.strip())
    df = prepare(raw)
except Exception as e:
    st.error(f"Could not load results: {e}")
    st.info("Check the season code and repository, or upload a CSV with Date, HomeTeam, AwayTeam, FTHG and FTAG columns.")
    st.stop()
if df.empty:
    st.warning("No completed matches found.")
    st.stop()

st.caption(f"{len(df)} completed matches loaded. Latest: {df.Date.max().date()}")
tab, test = st.tabs(["Match prediction", "Backtest"])
with tab:
    date = st.date_input("Prediction date", value=(df.Date.max() + pd.Timedelta(days=1)).date())
    hist = df[df.Date.dt.normalize() < pd.Timestamp(date)]
    teams = sorted(set(df.HomeTeam) | set(df.AwayTeam))
    home = st.selectbox("Home team", teams)
    away = st.selectbox("Away team", teams, index=1 if len(teams)>1 else 0)
    if st.button("Predict match", type="primary"):
        if home == away:
            st.warning("Choose two different teams.")
        else:
            try:
                p, xh, xa, scores, h, a = predict(hist, home, away)
                st.subheader(f"{home} vs {away}")
                c = st.columns(3)
                for col, key in zip(c, ["Home", "Draw", "Away"]):
                    col.metric(key, f"{p[key]:.1%}")
                st.write(f"Estimated goals: **{xh:.2f} – {xa:.2f}**")
                st.caption("Model goal estimates, not shot-based xG.")
                for key in ["Over 2.5", "Under 2.5", "BTTS Yes", "BTTS No"]:
                    st.write(f"{key}: {p[key]:.1%}")
                st.write("Most likely scores")
                st.dataframe(pd.DataFrame([{"Score": f"{i}-{j}", "Probability": f"{v:.1%}"} for v,i,j in scores]), hide_index=True)
                top = max(p[k] for k in ["Home", "Draw", "Away"])
                confidence = "Low" if top < .45 or min(h["n"], a["n"]) < 10 else "Moderate" if top < .60 else "Higher"
                st.write(f"1X2 confidence: **{confidence}** (top probability {top:.1%})")
                st.caption("Confidence is a heuristic, not a calibrated accuracy guarantee.")
                st.write("Team form and strength (goals per match)")
                st.dataframe(pd.DataFrame([{"Team": home, "Scored": h["gf"], "Conceded": h["ga"]}, {"Team": away, "Scored": a["gf"], "Conceded": a["ga"]}]), hide_index=True)
                st.caption(f"Historical matches: {home} {h['n']}, {away} {a['n']}. Probability is not a guarantee.")
                if "HC" in hist and "AC" in hist and hist[["HC","AC"]].notna().all(axis=1).sum() >= 5:
                    corners = (h["cf"] + a["ca"] + a["cf"] + h["ca"]) / 2
                    st.write(f"Estimated total corners: {corners:.1f} (rough average)")
                    line = st.selectbox("Corner line", [7.5, 8.5, 9.5, 10.5, 11.5], index=2)
                    under = sum(math.exp(-corners) * corners**k / math.factorial(k) for k in range(int(line)+1))
                    st.write(f"Over {line} corners: {1-under:.1%} | Under: {under:.1%}")
                    st.caption("Corner probabilities use a rough Poisson model.")
                else:
                    st.info("Corner data unavailable or insufficient.")
            except ValueError as e:
                st.warning(str(e))
with test:
    st.write("Walk-forward backtest using only matches before each match date.")
    n = st.slider("Recent matches to test", 20, 200, 50, 10)
    if st.button("Run backtest"):
        with st.spinner("Testing historical matches..."):
            results = backtest(df, n)
        if results.empty:
            st.warning("Not enough earlier matches for backtesting.")
        else:
            st.write(f"Matches tested: {len(results)}")
            for col in ["1X2 correct", "Over 2.5 correct", "BTTS correct"]:
                st.metric(col, f"{results[col].mean():.1%}")
            st.write(f"Mean 1X2 Brier score: {results['1X2 Brier'].mean():.3f} (lower is better)")
            st.dataframe(results, hide_index=True)
            st.download_button("Download backtest CSV", results.to_csv(index=False), "backtest.csv", "text/csv")
st.caption("Statistical estimates only. Past performance does not guarantee future results.")
