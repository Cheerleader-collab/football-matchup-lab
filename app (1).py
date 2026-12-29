
import streamlit as st
import pandas as pd
import math
from data_loader import LEAGUES, load_results

st.set_page_config(page_title="Football Matchup Lab", layout="wide")
st.title("⚽ Football Matchup Lab V3")
st.caption("Historical prediction research • Not guaranteed outcomes")

# ==========================================
# DATA SOURCE
# ==========================================

st.sidebar.header("Data source")
source = st.sidebar.radio(
    "Choose data source",
    ["Football-Data", "Automatic GitHub", "Manual CSV"]
)

@st.cache_data(ttl=3600)
def load_fd(code, season):
    url = f"https://www.football-data.co.uk/mmz4281/{season}/{code}.csv"
    return pd.read_csv(url, encoding="latin1")

if source == "Football-Data":
    codes = {
        "Premier League": "E0",
        "La Liga": "SP1",
        "Bundesliga": "D1",
        "Serie A": "I1",
        "Ligue 1": "F1"
    }

    league = st.sidebar.selectbox("Select league", list(codes))
    seasons = st.sidebar.multiselect(
        "Seasons",
        ["2627", "2526", "2425", "2324"],
        default=["2627", "2526"]
    )

    frames = []
    for season in seasons:
        try:
            frame = load_fd(codes[league], season).copy()
            frame["Season"] = season
            frames.append(frame)
        except Exception as exc:
            st.warning(f"Could not load {season}: {exc}")

    if not frames:
        st.error("No seasons loaded.")
        st.stop()

    df = pd.concat(frames, ignore_index=True)

elif source == "Automatic GitHub":
    league = st.sidebar.selectbox("Select league", list(LEAGUES))
    try:
        df = load_results(league).copy()
    except Exception as exc:
        st.error(f"Data loading error: {exc}")
        st.stop()

else:
    file = st.file_uploader("Upload historical CSV", type="csv")
    if file is None:
        st.stop()
    try:
        df = pd.read_csv(file, encoding="utf-8-sig")
    except UnicodeDecodeError:
        file.seek(0)
        df = pd.read_csv(file, encoding="latin1")

# ==========================================
# CLEAN DATA
# ==========================================

required = ["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"]
missing = [c for c in required if c not in df.columns]

if missing:
    st.error("Missing columns: " + ", ".join(missing))
    st.stop()

df = df.copy()
df["Date"] = pd.to_datetime(
    df["Date"], dayfirst=True, errors="coerce", format="mixed"
).dt.normalize()

for c in ["FTHG", "FTAG", "HC", "AC"]:
    if c in df:
        df[c] = pd.to_numeric(df[c], errors="coerce")

df = df.dropna(subset=required)
df = df[(df.FTHG >= 0) & (df.FTAG >= 0)]
df = df.drop_duplicates(subset=["Date", "HomeTeam", "AwayTeam"])
df = df.sort_values("Date").reset_index(drop=True)

cutoff = st.date_input("Prediction date", value=pd.Timestamp.today().date())
df = df[df.Date.dt.date < cutoff].copy()

st.write(f"Completed matches loaded: **{len(df)}**")

teams = sorted(set(df.HomeTeam) | set(df.AwayTeam))
if len(teams) < 2:
    st.warning("Not enough historical matches.")
    st.stop()

# ==========================================
# MODEL SETTINGS
# ==========================================

st.sidebar.header("Model settings")
form_weight = st.sidebar.slider(
    "Recent form influence", 0.0, 0.8, 0.35, 0.05
)
h2h_weight = st.sidebar.slider(
    "Head-to-head influence", 0.0, 0.3, 0.10, 0.05
)

if form_weight + h2h_weight > 1:
    st.error("Combined weights cannot exceed 100%.")
    st.stop()

FORM_WEIGHTS = [0.30, 0.25, 0.20, 0.15, 0.10]

# ==========================================
# TEAM STATISTICS
# ==========================================

def games(data, team):
    g = data[
        (data.HomeTeam == team) | (data.AwayTeam == team)
    ].copy()

    is_home = g.HomeTeam == team
    g["GF"] = g.FTHG.where(is_home, g.FTAG)
    g["GA"] = g.FTAG.where(is_home, g.FTHG)
    g["Points"] = (
        (g.GF > g.GA).astype(int) * 3
        + (g.GF == g.GA).astype(int)
    )
    return g.sort_values("Date")


def weighted_form(g, column):
    values = g.tail(5)[column].iloc[::-1].tolist()
    if not values:
        return None
    weights = FORM_WEIGHTS[:len(values)]
    return sum(v*w for v, w in zip(values, weights)) / sum(weights)


def team_stats(data, team):
    g = games(data, team)
    if g.empty:
        return {}

    hg = g[g.HomeTeam == team]
    ag = g[g.AwayTeam == team]

    return {
        "Matches": len(g),
        "Overall PPG": round(g.Points.mean(), 2),
        "Weighted form PPG": round(weighted_form(g, "Points"), 2),
        "Home PPG": round(hg.Points.mean(), 2) if len(hg) else None,
        "Away PPG": round(ag.Points.mean(), 2) if len(ag) else None,
        "Goals scored/game": round(g.GF.mean(), 2),
        "Goals conceded/game": round(g.GA.mean(), 2)
    }


def head_to_head(data, home, away):
    h = data[
        ((data.HomeTeam == home) & (data.AwayTeam == away))
        | ((data.HomeTeam == away) & (data.AwayTeam == home))
    ].tail(10)

    if h.empty:
        return None

    hg = h.FTHG.where(h.HomeTeam == home, h.FTAG)
    ag = h.FTAG.where(h.HomeTeam == home, h.FTHG)

    return {
        "matches": len(h),
        "home_goals": hg.mean(),
        "away_goals": ag.mean(),
        "home_wins": int((hg > ag).sum()),
        "draws": int((hg == ag).sum()),
        "away_wins": int((hg < ag).sum()),
        "over25": (hg + ag > 2.5).mean(),
        "btts": ((hg > 0) & (ag > 0)).mean()
    }

# ==========================================
# PREDICTION MODEL
# ==========================================

def poisson(k, lam):
    return math.exp(-lam) * lam**k / math.factorial(k)


def predict(data, home, away):
    hg = games(data, home)
    ag = games(data, away)

    if len(hg) < 5 or len(ag) < 5:
        return None

    h = data[data.HomeTeam == home]
    a = data[data.AwayTeam == away]

    if len(h) < 3 or len(a) < 3:
        return None

    venue_home = (h.FTHG.mean() + a.FTHG.mean()) / 2
    venue_away = (a.FTAG.mean() + h.FTAG.mean()) / 2

    recent_home = (
        weighted_form(hg, "GF") + weighted_form(ag, "GA")
    ) / 2

    recent_away = (
        weighted_form(ag, "GF") + weighted_form(hg, "GA")
    ) / 2

    h2h = head_to_head(data, home, away)
    hw = h2h_weight if h2h else 0.0
    vw = 1 - form_weight - hw

    lh = vw * venue_home + form_weight * recent_home
    la = vw * venue_away + form_weight * recent_away

    if h2h:
        lh += hw * h2h["home_goals"]
        la += hw * h2h["away_goals"]

    lh, la = max(0.05, lh), max(0.05, la)

    grid = [
        (i, j, poisson(i, lh) * poisson(j, la))
        for i in range(25) for j in range(25)
    ]
    mass = sum(p for i, j, p in grid)
    grid = [(i, j, p/mass) for i, j, p in grid]

    return {
        "home": sum(p for i,j,p in grid if i > j),
        "draw": sum(p for i,j,p in grid if i == j),
        "away": sum(p for i,j,p in grid if i < j),
        "over25": sum(p for i,j,p in grid if i+j > 2.5),
        "btts": sum(p for i,j,p in grid if i > 0 and j > 0),
        "lh": lh, "la": la, "grid": grid, "h2h": h2h
    }

# ==========================================
# HISTORICAL ODDS
# ==========================================

# Prefer available average odds, then Bet365.
# Do not substitute closing odds automatically.
ODDS_SETS = {
    "Average": ["AvgH", "AvgD", "AvgA"],
    "Bet365": ["B365H", "B365D", "B365A"],
    "Pinnacle": ["PSH", "PSD", "PSA"]
}

def get_odds(match, columns):
    try:
        odds = [float(match[c]) for c in columns]
        if all(math.isfinite(o) and o > 1 for o in odds):
            return odds
    except (KeyError, TypeError, ValueError):
        pass
    return None


def no_margin(odds):
    implied = [1/o for o in odds]
    total = sum(implied)
    return [p/total for p in implied]


def brier(probs, actual):
    return sum(
        (p - int(i == actual))**2
        for i, p in enumerate(probs)
    )


def logloss(probs, actual):
    return -math.log(max(probs[actual], 1e-15))

# ==========================================
# MATCH PREDICTION
# ==========================================

st.header("Match prediction")
c1, c2 = st.columns(2)
home = c1.selectbox("Home team", teams)
away = c2.selectbox("Away team", teams, index=1)

if home == away:
    st.warning("Choose different teams.")
    st.stop()

st.subheader("Team form")
st.dataframe(pd.DataFrame({
    home: team_stats(df, home),
    away: team_stats(df, away)
}), use_container_width=True)

h2h = head_to_head(df, home, away)
st.subheader("Head-to-head")

if h2h:
    st.write(f"Previous meetings: {h2h['matches']}")
    c1, c2, c3 = st.columns(3)
    c1.metric(f"{home} wins", h2h["home_wins"])
    c2.metric("Draws", h2h["draws"])
    c3.metric(f"{away} wins", h2h["away_wins"])
    st.write(f"Over 2.5: {h2h['over25']:.1%}")
    st.write(f"BTTS: {h2h['btts']:.1%}")
else:
    st.info("No previous meetings available.")

result = predict(df, home, away)
if result is None:
    st.warning("Insufficient historical data for this matchup.")
    st.stop()

st.subheader("Full-time prediction")
c1, c2, c3 = st.columns(3)
c1.metric(f"{home} win", f"{result['home']:.1%}")
c2.metric("Draw", f"{result['draw']:.1%}")
c3.metric(f"{away} win", f"{result['away']:.1%}")

st.subheader("Expected goals")
c1, c2, c3 = st.columns(3)
c1.metric("Home goals", f"{result['lh']:.2f}")
c2.metric("Away goals", f"{result['la']:.2f}")
c3.metric("Total goals", f"{result['lh']+result['la']:.2f}")

line = st.selectbox(
    "Total goals line", [0.5, 1.5, 2.5, 3.5, 4.5, 5.5], index=2
)
over = sum(p for i,j,p in result["grid"] if i+j > line)

c1, c2, c3 = st.columns(3)
c1.metric(f"Over {line}", f"{over:.1%}")
c2.metric(f"Under {line}", f"{1-over:.1%}")
c3.metric("BTTS Yes", f"{result['btts']:.1%}")

st.subheader("Most likely scores")
scores = sorted(result["grid"], key=lambda x: x[2], reverse=True)[:5]
st.dataframe(pd.DataFrame([
    {"Score": f"{i}-{j}", "Probability": f"{p:.1%}"}
    for i,j,p in scores
]), use_container_width=True)

# ==========================================
# MANUAL ODDS COMPARISON
# ==========================================

st.subheader("Bookmaker odds comparison")
st.caption("Enter decimal odds manually. These are not live prices.")

c1, c2, c3 = st.columns(3)
oh = c1.number_input(f"{home} odds", min_value=1.01, value=2.00, step=0.01)
od = c2.number_input("Draw odds", min_value=1.01, value=3.50, step=0.01)
oa = c3.number_input(f"{away} odds", min_value=1.01, value=3.50, step=0.01)

probs = [result["home"], result["draw"], result["away"]]
odds = [oh, od, oa]
market = no_margin(odds)

rows = []
for label, p, o, m in zip([home, "Draw", away], probs, odds, market):
    rows.append({
        "Outcome": label,
        "Model probability": f"{p:.1%}",
        "Fair odds": round(1/p, 2) if p > 0 else None,
        "Bookmaker odds": o,
        "Market no-margin": f"{m:.1%}",
        "Estimated EV": f"{p*o-1:.1%}"
    })

st.dataframe(pd.DataFrame(rows), use_container_width=True)
st.write(f"Bookmaker overround: {sum(1/o for o in odds)-1:.1%}")
st.caption("Estimated EV depends on model accuracy. It is not guaranteed profit.")

# ==========================================
# CORNERS
# ==========================================

st.subheader("Corners")
if "HC" in df and "AC" in df:
    h = df[df.HomeTeam == home]
    a = df[df.AwayTeam == away]
    ch = (h.HC.mean() + a.HC.mean()) / 2
    ca = (a.AC.mean() + h.AC.mean()) / 2
    if pd.notna(ch) and pd.notna(ca):
        c1, c2, c3 = st.columns(3)
        c1.metric("Home corners", f"{ch:.2f}")
        c2.metric("Away corners", f"{ca:.2f}")
        c3.metric("Total corners", f"{ch+ca:.2f}")
    else:
        st.info("Insufficient corner data.")
else:
    st.info("Corner data unavailable.")

# ==========================================
# HISTORICAL BACKTEST V3
# ==========================================

st.divider()
st.header("Historical backtesting V3")

st.caption(
    "Only earlier dates are used for each prediction. "
    "Historical odds may not reflect prices available at a specific betting time."
)

n_test = st.selectbox(
    "Number of recent matches to test",
    [25, 50, 100, 200, 500, 1000],
    index=4
)

book = st.selectbox("Historical bookmaker odds", list(ODDS_SETS))
odds_cols = ODDS_SETS[book]

if all(c in df.columns for c in odds_cols):
    st.success(f"Historical {book} odds columns found.")
else:
    st.warning("Selected odds columns are missing. Model-only testing is available.")

threshold = st.slider(
    "Minimum estimated EV for simulation",
    0.0, 0.30, 0.05, 0.01,
    format="%.2f"
)

st.caption(
    "Simulation uses one flat unit per qualifying match, "
    "at most one selection per match. No real bets are placed."
)

if st.button("Run V3 backtest", type="primary"):
    records = []
    test_matches = df.tail(n_test)
    progress = st.progress(0)
    skipped = 0

    for idx, (_, match) in enumerate(test_matches.iterrows()):
        history = df[df.Date < match.Date]
        pred = predict(history, match.HomeTeam, match.AwayTeam)

        if pred is None:
            skipped += 1
        else:
            actual = (
                0 if match.FTHG > match.FTAG
                else 1 if match.FTHG == match.FTAG
                else 2
            )

            p = [pred["home"], pred["draw"], pred["away"]]
            chosen = max(range(3), key=lambda k: p[k])

            actual_over = int(match.FTHG + match.FTAG > 2.5)
            actual_btts = int(match.FTHG > 0 and match.FTAG > 0)

            # Simple baseline: historical league result frequencies.
            home_wins = (history.FTHG > history.FTAG).sum()
            draws = (history.FTHG == history.FTAG).sum()
            away_wins = (history.FTHG < history.FTAG).sum()
            counts = [home_wins, draws, away_wins]
            total = sum(counts)
            baseline = [(v+1)/(total+3) for v in counts]
            base_pick = max(range(3), key=lambda k: baseline[k])

            row = {
                "Date": match.Date,
                "Home": match.HomeTeam,
                "Away": match.AwayTeam,
                "Score": f"{int(match.FTHG)}-{int(match.FTAG)}",
                "Prediction": ["H", "D", "A"][chosen],
                "Actual": ["H", "D", "A"][actual],
                "Correct": int(chosen == actual),
                "Brier": brier(p, actual),
                "Log loss": logloss(p, actual),
                "Baseline correct": int(base_pick == actual),
                "Baseline Brier": brier(baseline, actual),
                "Baseline log loss": logloss(baseline, actual),
                "Over25 correct": int((pred["over25"] >= 0.5) == actual_over),
                "BTTS correct": int((pred["btts"] >= 0.5) == actual_btts),
                "P home": p[0],
                "P draw": p[1],
                "P away": p[2],
                "Actual index": actual,
                "Odds available": False,
                "Market correct": None,
                "Market Brier": None,
                "Market log loss": None,
                "Selection": "",
                "Selected odds": None,
                "Estimated EV": None,
                "Simulated profit": 0.0
            }

            hist_odds = get_odds(match, odds_cols)
            if hist_odds:
                mp = no_margin(hist_odds)
                market_pick = max(range(3), key=lambda k: mp[k])

                row["Odds available"] = True
                row["Market correct"] = int(market_pick == actual)
                row["Market Brier"] = brier(mp, actual)
                row["Market log loss"] = logloss(mp, actual)

                evs = [p[k]*hist_odds[k]-1 for k in range(3)]
                pick = max(range(3), key=lambda k: evs[k])

                if evs[pick] > threshold:
                    row["Selection"] = ["H", "D", "A"][pick]
                    row["Selected odds"] = hist_odds[pick]
                    row["Estimated EV"] = evs[pick]
                    row["Simulated profit"] = (
                        hist_odds[pick]-1 if pick == actual else -1.0
                    )

            records.append(row)

        progress.progress((idx+1)/len(test_matches))

    if not records:
        st.warning("Not enough historical data for backtesting.")
        st.stop()

    bt = pd.DataFrame(records)
    st.write(f"Tested: **{len(bt)}** | Skipped: **{skipped}**")

    c1, c2, c3 = st.columns(3)
    c1.metric("1X2 accuracy", f"{bt.Correct.mean():.1%}")
    c2.metric("Brier score", f"{bt.Brier.mean():.3f}")
    c3.metric("Log loss", f"{bt['Log loss'].mean():.3f}")

    c1, c2, c3 = st.columns(3)
    c1.metric("Over 2.5 accuracy", f"{bt['Over25 correct'].mean():.1%}")
    c2.metric("BTTS accuracy", f"{bt['BTTS correct'].mean():.1%}")
    c3.metric("Baseline accuracy", f"{bt['Baseline correct'].mean():.1%}")

    # Compare all methods on identical matches with valid odds.
    st.subheader("Model vs bookmaker")
    matched = bt[bt["Odds available"]].copy()

    if len(matched):
        comparison = pd.DataFrame({
            "Method": ["Model", "Bookmaker", "League baseline"],
            "Accuracy": [
                matched.Correct.mean(),
                matched["Market correct"].mean(),
                matched["Baseline correct"].mean()
            ],
            "Brier": [
                matched.Brier.mean(),
                matched["Market Brier"].mean(),
                matched["Baseline Brier"].mean()
            ],
            "Log loss": [
                matched["Log loss"].mean(),
                matched["Market log loss"].mean(),
                matched["Baseline log loss"].mean()
            ]
        })
        st.write(f"Comparable matches with odds: {len(matched)}")
        st.dataframe(comparison, use_container_width=True)

        # Flat-unit historical simulation.
        st.subheader("Historical return simulation")
        selections = matched[matched.Selection != ""].copy()
        n = len(selections)
        profit = selections["Simulated profit"].sum()

        c1, c2, c3 = st.columns(3)
        c1.metric("Selections", n)
        c2.metric("Net units", f"{profit:.2f}")
        c3.metric("ROI", f"{profit/n:.1%}" if n else "N/A")

        if n:
            selections["Cumulative profit"] = selections["Simulated profit"].cumsum()
            curve = pd.Series([0.0] + selections["Cumulative profit"].tolist())
            drawdown = curve.cummax() - curve
            st.metric("Maximum drawdown (units)", f"{drawdown.max():.2f}")
            st.line_chart(
                selections.set_index("Date")[["Cumulative profit"]]
            )
            st.dataframe(selections, use_container_width=True)
        else:
            st.info("No selections passed the EV threshold.")

        st.caption(
            "Hypothetical returns exclude execution limits, price changes "
            "and fees. Odds timestamps are not verified."
        )
    else:
        st.info("No valid historical odds found for the selected bookmaker.")

    # Calibration: compare predicted probabilities with actual frequency.
    st.subheader("Probability calibration")
    calibration_rows = []

    for _, r in bt.iterrows():
        for k, col in enumerate(["P home", "P draw", "P away"]):
            calibration_rows.append({
                "Probability": r[col],
                "Occurred": int(k == r["Actual index"])
            })

    cal = pd.DataFrame(calibration_rows)
    cal["Probability band"] = pd.cut(
        cal["Probability"],
        bins=[0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1],
        include_lowest=True
    )
    calibration = cal.groupby(
        "Probability band", observed=True
    ).agg(
        Count=("Occurred", "size"),
        Mean_probability=("Probability", "mean"),
        Actual_frequency=("Occurred", "mean")
    ).reset_index()

    calibration["Probability band"] = calibration["Probability band"].astype(str)
    st.dataframe(calibration, use_container_width=True)
    st.line_chart(
        calibration.set_index("Probability band")[
            ["Mean_probability", "Actual_frequency"]
        ]
    )

    st.subheader("Match-by-match results")
    st.dataframe(bt, use_container_width=True)

    st.download_button(
        "Download V3 backtest CSV",
        bt.to_csv(index=False).encode("utf-8"),
        file_name="backtest_v3.csv",
        mime="text/csv"
    )

st.caption(
    "Heuristic Poisson model • Historical research only • "
    "No live odds • No guaranteed profitability"
)
