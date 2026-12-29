
import streamlit as st
import pandas as pd
import math
import numpy as np
from data_loader import LEAGUES, load_results

st.set_page_config(page_title="Football Matchup Lab V4", layout="wide")
st.title("⚽ Football Matchup Lab V4")
st.caption("Time-decay model • Historical research • V3 benchmark")

# ==========================================
# DATA SOURCE
# ==========================================

st.sidebar.header("Data source")
source = st.sidebar.radio(
    "Choose data source",
    ["Football-Data", "Automatic GitHub", "Manual CSV"]
)

CODES = {
    "Premier League": "E0",
    "La Liga": "SP1",
    "Bundesliga": "D1",
    "Serie A": "I1",
    "Ligue 1": "F1"
}

@st.cache_data(ttl=3600)
def load_fd(code, season):
    url = f"https://www.football-data.co.uk/mmz4281/{season}/{code}.csv"
    return pd.read_csv(url, encoding="latin1")

if source == "Football-Data":
    league = st.sidebar.selectbox("League", list(CODES))
    seasons = st.sidebar.multiselect(
        "Seasons",
        ["2627", "2526", "2425", "2324", "2223"],
        default=["2627", "2526", "2425"]
    )

    frames = []
    for season in seasons:
        try:
            frame = load_fd(CODES[league], season).copy()
            frame["Season"] = season
            frames.append(frame)
        except Exception as exc:
            st.warning(f"Could not load {season}: {exc}")

    if not frames:
        st.error("No seasons loaded.")
        st.stop()

    df = pd.concat(frames, ignore_index=True)

elif source == "Automatic GitHub":
    league = st.sidebar.selectbox("League", list(LEAGUES))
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
df = df[df.HomeTeam != df.AwayTeam]
df = df.drop_duplicates(subset=["Date", "HomeTeam", "AwayTeam"])
df = df.sort_values("Date").reset_index(drop=True)

cutoff = st.date_input(
    "Prediction date — only earlier matches",
    value=pd.Timestamp.today().date()
)

df = df[df.Date.dt.date < cutoff].copy()

st.write(f"Completed matches loaded: **{len(df)}**")

teams = sorted(set(df.HomeTeam) | set(df.AwayTeam))
if len(teams) < 2:
    st.warning("Not enough historical data.")
    st.stop()

# ==========================================
# MODEL SETTINGS
# ==========================================

st.sidebar.header("V4 model settings")

half_life = st.sidebar.slider(
    "Form half-life (days)", 30, 365, 120, 15
)

prior_matches = st.sidebar.slider(
    "League-average shrinkage", 2, 30, 10
)

h2h_weight = st.sidebar.slider(
    "Head-to-head influence", 0.0, 0.15, 0.05, 0.01
)

v3_form = 0.35
v3_h2h = 0.10

st.sidebar.caption(
    "V4 settings are heuristic starting values, not fitted parameters."
)

# ==========================================
# SHARED FUNCTIONS
# ==========================================

def poisson(k, lam):
    return math.exp(-lam) * lam**k / math.factorial(k)


def probabilities(lh, la):
    lh = max(0.05, min(float(lh), 8.0))
    la = max(0.05, min(float(la), 8.0))

    hp = [poisson(i, lh) for i in range(25)]
    ap = [poisson(i, la) for i in range(25)]

    grid = [
        (i, j, hp[i] * ap[j])
        for i in range(25)
        for j in range(25)
    ]

    mass = sum(p for i, j, p in grid)
    grid = [(i, j, p / mass) for i, j, p in grid]

    return {
        "p": [
            sum(p for i, j, p in grid if i > j),
            sum(p for i, j, p in grid if i == j),
            sum(p for i, j, p in grid if i < j)
        ],
        "over25": sum(p for i, j, p in grid if i + j > 2.5),
        "btts": sum(p for i, j, p in grid if i > 0 and j > 0),
        "lh": lh,
        "la": la,
        "grid": grid
    }


def games(data, team):
    g = data[
        (data.HomeTeam == team) | (data.AwayTeam == team)
    ].copy()

    home = g.HomeTeam == team
    g["GF"] = g.FTHG.where(home, g.FTAG)
    g["GA"] = g.FTAG.where(home, g.FTHG)
    g["Points"] = (
        3 * (g.GF > g.GA).astype(int)
        + (g.GF == g.GA).astype(int)
    )
    return g.sort_values("Date")


def weighted_form(g, column):
    values = g.tail(5)[column].iloc[::-1].tolist()
    if not values:
        return None
    weights = [0.30, 0.25, 0.20, 0.15, 0.10][:len(values)]
    return sum(v*w for v, w in zip(values, weights)) / sum(weights)


def h2h(data, home, away):
    g = data[
        ((data.HomeTeam == home) & (data.AwayTeam == away))
        | ((data.HomeTeam == away) & (data.AwayTeam == home))
    ].tail(10)

    if g.empty:
        return None

    hg = g.FTHG.where(g.HomeTeam == home, g.FTAG)
    ag = g.FTAG.where(g.HomeTeam == home, g.FTHG)

    return {
        "matches": len(g),
        "home_goals": hg.mean(),
        "away_goals": ag.mean(),
        "home_wins": int((hg > ag).sum()),
        "draws": int((hg == ag).sum()),
        "away_wins": int((hg < ag).sum())
    }


# ==========================================
# V3 MODEL — FROZEN BENCHMARK
# ==========================================

def predict_v3(data, home, away):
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

    meetings = h2h(data, home, away)
    hw = v3_h2h if meetings else 0.0
    vw = 1 - v3_form - hw

    lh = vw * venue_home + v3_form * recent_home
    la = vw * venue_away + v3_form * recent_away

    if meetings:
        lh += hw * meetings["home_goals"]
        la += hw * meetings["away_goals"]

    return probabilities(lh, la)


# ==========================================
# V4 MODEL — TIME-DECAY TEAM RATINGS
# ==========================================

def build_ratings(data, reference_date):
    if data.empty:
        return None

    age = (reference_date - data.Date).dt.days.clip(lower=0)
    weights = np.power(0.5, age.to_numpy() / half_life)

    temp = data.copy()
    temp["weight"] = weights

    total_weight = weights.sum()
    if total_weight <= 0:
        return None

    league_home = max(
        0.1, np.average(temp.FTHG, weights=weights)
    )
    league_away = max(
        0.1, np.average(temp.FTAG, weights=weights)
    )

    ratings = {}

    def rate(group, scored, conceded, avg_for, avg_against):
        w = group["weight"].to_numpy()
        n = w.sum()

        gf = (
            (group[scored].to_numpy() * w).sum()
            + prior_matches * avg_for
        ) / (n + prior_matches)

        ga = (
            (group[conceded].to_numpy() * w).sum()
            + prior_matches * avg_against
        ) / (n + prior_matches)

        return gf / avg_for, ga / avg_against

    all_teams = set(temp.HomeTeam) | set(temp.AwayTeam)

    for team in all_teams:
        home = temp[temp.HomeTeam == team]
        away = temp[temp.AwayTeam == team]

        ha, hd = rate(
            home, "FTHG", "FTAG", league_home, league_away
        )
        aa, ad = rate(
            away, "FTAG", "FTHG", league_away, league_home
        )

        ratings[team] = {
            "home_attack": ha,
            "home_defence": hd,
            "away_attack": aa,
            "away_defence": ad,
            "home_games": len(home),
            "away_games": len(away),
            "total_games": len(home) + len(away)
        }

    return {
        "teams": ratings,
        "league_home": league_home,
        "league_away": league_away
    }


def predict_v4(data, home, away, ratings):
    if ratings is None:
        return None

    if home not in ratings["teams"] or away not in ratings["teams"]:
        return None

    h = ratings["teams"][home]
    a = ratings["teams"][away]

    if min(h["home_games"], a["away_games"]) < 3:
        return None

    lh = (
        ratings["league_home"]
        * h["home_attack"]
        * a["away_defence"]
    )

    la = (
        ratings["league_away"]
        * a["away_attack"]
        * h["home_defence"]
    )

    meetings = h2h(data, home, away)

    if meetings and meetings["matches"] >= 3:
        # Reduce H2H influence when few meetings are available.
        w = h2h_weight * min(1.0, meetings["matches"] / 10)
        lh = (1-w)*lh + w*meetings["home_goals"]
        la = (1-w)*la + w*meetings["away_goals"]

    return probabilities(lh, la)


# ==========================================
# ODDS AND SCORING
# ==========================================

ODDS_SETS = {
    "Pinnacle": ["PSH", "PSD", "PSA"],
    "Bet365": ["B365H", "B365D", "B365A"],
    "Average": ["AvgH", "AvgD", "AvgA"]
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
    raw = [1/o for o in odds]
    total = sum(raw)
    return [p/total for p in raw]


def brier(probs, actual):
    return sum(
        (p - int(i == actual))**2
        for i, p in enumerate(probs)
    )


def logloss(probs, actual):
    return -math.log(max(probs[actual], 1e-15))


def score(probs, actual):
    return {
        "Accuracy": int(
            max(range(3), key=lambda i: probs[i]) == actual
        ),
        "Brier": brier(probs, actual),
        "Log loss": logloss(probs, actual)
    }


# ==========================================
# CURRENT MATCH PREDICTION
# ==========================================

st.header("Match prediction")
c1, c2 = st.columns(2)
home = c1.selectbox("Home team", teams)
away = c2.selectbox("Away team", teams, index=1)

if home == away:
    st.warning("Choose two different teams.")
    st.stop()

ratings = build_ratings(df, pd.Timestamp(cutoff))
v4 = predict_v4(df, home, away, ratings)
v3 = predict_v3(df, home, away)

if v4 is None:
    st.warning("Insufficient venue history for this matchup.")
    st.stop()

st.subheader("Team form")

def team_stats(team):
    g = games(df, team)
    return {
        "Matches": len(g),
        "Overall PPG": round(g.Points.mean(), 2),
        "Last 5 PPG": round(g.tail(5).Points.mean(), 2),
        "Last 10 PPG": round(g.tail(10).Points.mean(), 2),
        "Goals scored/game": round(g.GF.mean(), 2),
        "Goals conceded/game": round(g.GA.mean(), 2)
    }

st.dataframe(pd.DataFrame({
    home: team_stats(home),
    away: team_stats(away)
}), use_container_width=True)

st.subheader("Head-to-head")
meetings = h2h(df, home, away)
if meetings:
    st.write(meetings)
else:
    st.info("No previous meetings available.")

st.subheader("V4 full-time prediction")
labels = [home, "Draw", away]

for col, label, p in zip(st.columns(3), labels, v4["p"]):
    col.metric(label, f"{p:.1%}")

st.subheader("Expected goals")
c1, c2, c3 = st.columns(3)
c1.metric("Home goals", f"{v4['lh']:.2f}")
c2.metric("Away goals", f"{v4['la']:.2f}")
c3.metric("Total goals", f"{v4['lh']+v4['la']:.2f}")

line = st.selectbox(
    "Total goals line", [0.5, 1.5, 2.5, 3.5, 4.5, 5.5], index=2
)
over = sum(p for i, j, p in v4["grid"] if i+j > line)

c1, c2, c3 = st.columns(3)
c1.metric(f"Over {line}", f"{over:.1%}")
c2.metric(f"Under {line}", f"{1-over:.1%}")
c3.metric("BTTS Yes", f"{v4['btts']:.1%}")

st.subheader("Most likely scores")
scores = sorted(v4["grid"], key=lambda x: x[2], reverse=True)[:5]
st.dataframe(pd.DataFrame([
    {"Score": f"{i}-{j}", "Probability": f"{p:.1%}"}
    for i, j, p in scores
]), use_container_width=True)

if v3:
    st.subheader("V3 versus V4")
    st.dataframe(pd.DataFrame({
        "Outcome": labels,
        "V3": [f"{p:.1%}" for p in v3["p"]],
        "V4": [f"{p:.1%}" for p in v4["p"]]
    }), use_container_width=True)

# ==========================================
# MANUAL ODDS COMPARISON
# ==========================================

st.subheader("Manual odds comparison")
st.caption("Enter decimal odds. These are not live prices.")

c1, c2, c3 = st.columns(3)
odds = [
    c1.number_input("Home odds", min_value=1.01, value=2.00),
    c2.number_input("Draw odds", min_value=1.01, value=3.50),
    c3.number_input("Away odds", min_value=1.01, value=3.50)
]

market = no_margin(odds)

st.dataframe(pd.DataFrame([
    {
        "Outcome": label,
        "Model probability": f"{p:.1%}",
        "Fair odds": round(1/p, 2) if p > 0 else None,
        "Entered odds": o,
        "Market probability": f"{m:.1%}",
        "Estimated EV": f"{p*o-1:.1%}"
    }
    for label, p, o, m in zip(labels, v4["p"], odds, market)
]), use_container_width=True)

st.caption("Estimated EV is model-dependent, not a guaranteed edge.")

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
# HISTORICAL BACKTEST V4
# ==========================================

st.divider()
st.header("Historical backtesting V4")
st.caption(
    "V3 and V4 use only results from earlier dates. "
    "All model comparisons use identical eligible matches."
)

n_test = st.selectbox(
    "Number of recent matches to test",
    [25, 50, 100, 200, 500, 1000],
    index=4
)

book = st.selectbox("Historical bookmaker odds", list(ODDS_SETS))
odds_cols = ODDS_SETS[book]

if all(c in df.columns for c in odds_cols):
    st.success(f"{book} odds columns found.")
else:
    st.warning("Selected odds columns are missing.")

threshold = st.slider(
    "Minimum estimated EV for simulation",
    0.0, 0.30, 0.05, 0.01, format="%.2f"
)

st.caption(
    "Historical simulation only: one flat unit per qualifying match, "
    "maximum one selection per match. Odds timestamps are unverified."
)

if st.button("Run V4 backtest", type="primary"):
    records = []
    test_matches = df.tail(n_test)
    progress = st.progress(0)
    skipped = 0

    last_date = None
    history = None
    ratings = None
    baseline = None

    for idx, (_, match) in enumerate(test_matches.iterrows()):
        date = match.Date

        # Rebuild once per date. Same-day results are excluded.
        if last_date is None or date != last_date:
            history = df[df.Date < date].copy()
            ratings = build_ratings(history, date)

            counts = [
                (history.FTHG > history.FTAG).sum(),
                (history.FTHG == history.FTAG).sum(),
                (history.FTHG < history.FTAG).sum()
            ]
            baseline = [(v+1)/(sum(counts)+3) for v in counts]
            last_date = date

        p4 = predict_v4(
            history, match.HomeTeam, match.AwayTeam, ratings
        )
        p3 = predict_v3(history, match.HomeTeam, match.AwayTeam)

        if p4 is None or p3 is None:
            skipped += 1
            progress.progress((idx+1)/len(test_matches))
            continue

        actual = (
            0 if match.FTHG > match.FTAG
            else 1 if match.FTHG == match.FTAG
            else 2
        )

        s4 = score(p4["p"], actual)
        s3 = score(p3["p"], actual)
        sb = score(baseline, actual)

        actual_over = int(match.FTHG + match.FTAG > 2.5)
        actual_btts = int(match.FTHG > 0 and match.FTAG > 0)

        row = {
            "Date": date,
            "Home": match.HomeTeam,
            "Away": match.AwayTeam,
            "Score": f"{int(match.FTHG)}-{int(match.FTAG)}",
            "Actual": ["H", "D", "A"][actual],
            "Actual index": actual,
            "V4 prediction": ["H", "D", "A"][
                max(range(3), key=lambda k: p4["p"][k])
            ],
            "V4 accuracy": s4["Accuracy"],
            "V4 Brier": s4["Brier"],
            "V4 log loss": s4["Log loss"],
            "V3 accuracy": s3["Accuracy"],
            "V3 Brier": s3["Brier"],
            "V3 log loss": s3["Log loss"],
            "Baseline accuracy": sb["Accuracy"],
            "Baseline Brier": sb["Brier"],
            "Baseline log loss": sb["Log loss"],
            "Over25 correct": int(
                (p4["over25"] >= 0.5) == actual_over
            ),
            "BTTS correct": int(
                (p4["btts"] >= 0.5) == actual_btts
            ),
            "P home": p4["p"][0],
            "P draw": p4["p"][1],
            "P away": p4["p"][2],
            "Odds available": False,
            "Market accuracy": None,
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
            sm = score(mp, actual)

            row["Odds available"] = True
            row["Market accuracy"] = sm["Accuracy"]
            row["Market Brier"] = sm["Brier"]
            row["Market log loss"] = sm["Log loss"]

            evs = [
                p4["p"][k]*hist_odds[k]-1
                for k in range(3)
            ]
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
        st.warning("Not enough historical matches.")
        st.stop()

    bt = pd.DataFrame(records)
    st.write(f"Tested: **{len(bt)}** | Skipped: **{skipped}**")

    c1, c2, c3 = st.columns(3)
    c1.metric("V4 accuracy", f"{bt['V4 accuracy'].mean():.1%}")
    c2.metric("V4 Brier", f"{bt['V4 Brier'].mean():.3f}")
    c3.metric("V4 log loss", f"{bt['V4 log loss'].mean():.3f}")

    c1, c2, c3 = st.columns(3)
    c1.metric("Over 2.5 accuracy", f"{bt['Over25 correct'].mean():.1%}")
    c2.metric("BTTS accuracy", f"{bt['BTTS correct'].mean():.1%}")
    c3.metric("V3 accuracy", f"{bt['V3 accuracy'].mean():.1%}")

    # ======================================
    # FAIR MODEL COMPARISON
    # ======================================

    st.subheader("V3 vs V4 — all tested matches")

    def comparison_row(name, data, prefix):
        return {
            "Method": name,
            "Accuracy": data[f"{prefix} accuracy"].mean(),
            "Brier": data[f"{prefix} Brier"].mean(),
            "Log loss": data[f"{prefix} log loss"].mean()
        }

    comparison = pd.DataFrame([
        comparison_row("V4", bt, "V4"),
        comparison_row("V3", bt, "V3"),
        comparison_row("League baseline", bt, "Baseline")
    ])

    st.dataframe(comparison, use_container_width=True)

    st.subheader(f"Model vs {book}")
    matched = bt[bt["Odds available"]].copy()

    st.write(f"Comparable matches with odds: **{len(matched)}**")

    if len(matched):
        comparison = pd.DataFrame([
            comparison_row("V4", matched, "V4"),
            comparison_row("V3", matched, "V3"),
            comparison_row(book, matched, "Market"),
            comparison_row("League baseline", matched, "Baseline")
        ])

        st.dataframe(comparison, use_container_width=True)

        st.caption(
            "Higher accuracy is better. Lower Brier and log loss are better. "
            "All four methods use the same matches."
        )

        # ==================================
        # HISTORICAL RETURN SIMULATION
        # ==================================

        st.subheader("Historical return simulation")
        selections = matched[matched.Selection != ""].copy()

        n = len(selections)
        profit = selections["Simulated profit"].sum()

        c1, c2, c3 = st.columns(3)
        c1.metric("Selections", n)
        c2.metric("Net units", f"{profit:.2f}")
        c3.metric("ROI", f"{profit/n:.1%}" if n else "N/A")

        if n:
            selections["Cumulative profit"] = (
                selections["Simulated profit"].cumsum()
            )
            curve = pd.Series(
                [0.0] + selections["Cumulative profit"].tolist()
            )
            drawdown = curve.cummax() - curve

            st.metric(
                "Maximum drawdown (units)",
                f"{drawdown.max():.2f}"
            )

            st.line_chart(
                selections.set_index("Date")[["Cumulative profit"]]
            )

            st.dataframe(selections, use_container_width=True)
        else:
            st.info("No selections passed the threshold.")

        st.caption(
            "Hypothetical results only. Historical prices may not have "
            "been available at the intended decision time. "
            "No execution costs or limits are included."
        )
    else:
        st.info("No valid historical odds found.")

    # ======================================
    # CALIBRATION DIAGNOSTICS
    # ======================================

    st.subheader("V4 probability calibration")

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
        bins=np.linspace(0, 1, 11),
        include_lowest=True
    )

    calibration = cal.groupby(
        "Probability band", observed=True
    ).agg(
        Count=("Occurred", "size"),
        Mean_probability=("Probability", "mean"),
        Actual_frequency=("Occurred", "mean")
    ).reset_index()

    calibration["Probability band"] = (
        calibration["Probability band"].astype(str)
    )

    st.dataframe(calibration, use_container_width=True)
    st.line_chart(
        calibration.set_index("Probability band")[
            ["Mean_probability", "Actual_frequency"]
        ]
    )

    st.caption(
        "Good calibration means predicted probability and observed "
        "frequency are close. This is a diagnostic, not fitted calibration."
    )

    st.subheader("Match-by-match results")
    st.dataframe(bt, use_container_width=True)

    st.download_button(
        "Download V4 backtest CSV",
        bt.to_csv(index=False).encode("utf-8"),
        file_name="backtest_v4.csv",
        mime="text/csv"
    )

st.caption(
    "V4 research model • No live odds • "
    "No guaranteed accuracy or profitability"
)
