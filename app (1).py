
import streamlit as st
import pandas as pd
import math
from data_loader import LEAGUES, load_results

st.set_page_config(
    page_title="Football Matchup Lab",
    layout="wide"
)

st.title("⚽ Football Matchup Lab")
st.caption("Version 2 • Weighted Poisson model")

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
    url = (
        "https://www.football-data.co.uk/"
        f"mmz4281/{season}/{code}.csv"
    )
    return pd.read_csv(url, encoding="latin1")


if source == "Football-Data":

    league = st.sidebar.selectbox(
        "Select league",
        list(LEAGUES)
    )

    seasons = st.sidebar.multiselect(
        "Seasons",
        ["2627", "2526", "2425", "2324"],
        default=["2627", "2526"]
    )

    codes = {
        "Premier League": "E0",
        "La Liga": "SP1",
        "Bundesliga": "D1",
        "Serie A": "I1",
        "Ligue 1": "F1"
    }

    frames = []

    for season in seasons:
        try:
            frame = load_fd(codes[league], season)
            frames.append(frame)
        except Exception as exc:
            st.warning(
                f"Could not load {season}: {exc}"
            )

    if not frames:
        st.error("No seasons could be loaded.")
        st.stop()

    df = pd.concat(frames, ignore_index=True)

elif source == "Automatic GitHub":

    league = st.sidebar.selectbox(
        "Select league",
        list(LEAGUES)
    )

    try:
        df = load_results(league).copy()
    except Exception as exc:
        st.error(f"Data loading error: {exc}")
        st.stop()

else:

    file = st.file_uploader(
        "Upload historical match CSV",
        type="csv"
    )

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

required = [
    "Date", "HomeTeam", "AwayTeam",
    "FTHG", "FTAG"
]

missing = [c for c in required if c not in df.columns]

if missing:
    st.error("Missing columns: " + ", ".join(missing))
    st.stop()

df = df.copy()

df["Date"] = pd.to_datetime(
    df["Date"],
    dayfirst=True,
    errors="coerce",
    format="mixed"
)

for c in ["FTHG", "FTAG", "HC", "AC"]:
    if c in df.columns:
        df[c] = pd.to_numeric(df[c], errors="coerce")

df = df.dropna(subset=required)

df = df[
    (df.FTHG >= 0) &
    (df.FTAG >= 0)
]

df = df.drop_duplicates(
    subset=["Date", "HomeTeam", "AwayTeam"]
)

df = df.sort_values("Date").reset_index(drop=True)

cutoff = st.date_input(
    "Prediction date",
    value=pd.Timestamp.today().date()
)

df = df[df.Date.dt.date < cutoff].copy()

st.write(f"Completed matches loaded: {len(df)}")

teams = sorted(set(df.HomeTeam) | set(df.AwayTeam))

if len(teams) < 2:
    st.warning("Not enough historical data.")
    st.stop()

c1, c2 = st.columns(2)

home = c1.selectbox("Home team", teams)
away = c2.selectbox("Away team", teams, index=1)

if home == away:
    st.warning("Choose two different teams.")
    st.stop()


# ==========================================
# MODEL SETTINGS
# ==========================================

st.sidebar.header("Model settings")

form_weight = st.sidebar.slider(
    "Recent form influence",
    0.0, 0.8, 0.35, 0.05
)

h2h_weight = st.sidebar.slider(
    "Head-to-head influence",
    0.0, 0.3, 0.10, 0.05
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
        (data.HomeTeam == team) |
        (data.AwayTeam == team)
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

    return sum(
        v * w for v, w in zip(values, weights)
    ) / sum(weights)


def team_stats(data, team):

    g = games(data, team)

    if g.empty:
        return {}

    hg = g[g.HomeTeam == team]
    ag = g[g.AwayTeam == team]

    return {
        "Matches": len(g),
        "Overall PPG": round(g.Points.mean(), 2),
        "Weighted form PPG": round(
            weighted_form(g, "Points"), 2
        ),
        "Home PPG": round(hg.Points.mean(), 2)
            if len(hg) else None,
        "Away PPG": round(ag.Points.mean(), 2)
            if len(ag) else None,
        "Goals scored per game": round(g.GF.mean(), 2),
        "Goals conceded per game": round(g.GA.mean(), 2)
    }


# ==========================================
# HEAD-TO-HEAD
# ==========================================

def head_to_head(data, home, away):

    h2h = data[
        (
            (data.HomeTeam == home) &
            (data.AwayTeam == away)
        ) |
        (
            (data.HomeTeam == away) &
            (data.AwayTeam == home)
        )
    ].tail(10).copy()

    if h2h.empty:
        return None

    home_goals = h2h.FTHG.where(
        h2h.HomeTeam == home,
        h2h.FTAG
    )

    away_goals = h2h.FTAG.where(
        h2h.HomeTeam == home,
        h2h.FTHG
    )

    return {
        "matches": len(h2h),
        "home_goals": home_goals.mean(),
        "away_goals": away_goals.mean(),
        "home_wins": int((home_goals > away_goals).sum()),
        "draws": int((home_goals == away_goals).sum()),
        "away_wins": int((home_goals < away_goals).sum()),
        "over25": (
            (home_goals + away_goals > 2.5).mean()
        ),
        "btts": (
            (home_goals > 0) & (away_goals > 0)
        ).mean()
    }


# ==========================================
# POISSON MODEL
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

    # Venue-specific goal averages
    venue_home = (
        h.FTHG.mean() + a.FTHG.mean()
    ) / 2

    venue_away = (
        a.FTAG.mean() + h.FTAG.mean()
    ) / 2

    # Weighted recent form
    recent_home = (
        weighted_form(hg, "GF")
        + weighted_form(ag, "GA")
    ) / 2

    recent_away = (
        weighted_form(ag, "GF")
        + weighted_form(hg, "GA")
    ) / 2

    # Head-to-head contribution
    h2h = head_to_head(data, home, away)

    hw = h2h_weight if h2h else 0.0
    vw = 1 - form_weight - hw

    lh = (
        vw * venue_home
        + form_weight * recent_home
    )

    la = (
        vw * venue_away
        + form_weight * recent_away
    )

    if h2h:
        lh += hw * h2h["home_goals"]
        la += hw * h2h["away_goals"]

    lh = max(0.05, lh)
    la = max(0.05, la)

    grid = [
        (i, j, poisson(i, lh) * poisson(j, la))
        for i in range(25)
        for j in range(25)
    ]

    mass = sum(p for i, j, p in grid)

    grid = [
        (i, j, p / mass)
        for i, j, p in grid
    ]

    return {
        "home": sum(p for i,j,p in grid if i > j),
        "draw": sum(p for i,j,p in grid if i == j),
        "away": sum(p for i,j,p in grid if i < j),
        "over25": sum(p for i,j,p in grid if i+j > 2.5),
        "btts": sum(p for i,j,p in grid if i > 0 and j > 0),
        "lh": lh,
        "la": la,
        "grid": grid,
        "h2h": h2h
    }


# ==========================================
# TEAM FORM
# ==========================================

st.subheader("Team form")

st.dataframe(
    pd.DataFrame({
        home: team_stats(df, home),
        away: team_stats(df, away)
    }),
    use_container_width=True
)

# ==========================================
# HEAD-TO-HEAD DISPLAY
# ==========================================

st.subheader("Head-to-head")

h2h = head_to_head(df, home, away)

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


# ==========================================
# PREDICTION
# ==========================================

result = predict(df, home, away)

if result is None:
    st.warning("Insufficient historical matches.")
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

st.subheader("Goals markets")

line = st.selectbox(
    "Total goals line",
    [0.5, 1.5, 2.5, 3.5, 4.5, 5.5],
    index=2
)

over = sum(
    p for i,j,p in result["grid"]
    if i+j > line
)

c1, c2, c3 = st.columns(3)

c1.metric(f"Over {line}", f"{over:.1%}")
c2.metric(f"Under {line}", f"{1-over:.1%}")
c3.metric("BTTS Yes", f"{result['btts']:.1%}")

# Most likely exact scores
st.subheader("Most likely scores")

top_scores = sorted(
    result["grid"],
    key=lambda x: x[2],
    reverse=True
)[:5]

st.dataframe(
    pd.DataFrame([
        {
            "Score": f"{i}-{j}",
            "Probability": f"{p:.1%}"
        }
        for i,j,p in top_scores
    ]),
    use_container_width=True
)


# ==========================================
# BOOKMAKER ODDS AND VALUE
# ==========================================

st.subheader("Bookmaker odds comparison")

st.caption(
    "Enter decimal odds manually. "
    "These are not live bookmaker prices."
)

c1, c2, c3 = st.columns(3)

oh = c1.number_input(
    f"{home} odds",
    min_value=1.01,
    value=2.00,
    step=0.01
)

od = c2.number_input(
    "Draw odds",
    min_value=1.01,
    value=3.50,
    step=0.01
)

oa = c3.number_input(
    f"{away} odds",
    min_value=1.01,
    value=3.50,
    step=0.01
)

probs = [
    result["home"],
    result["draw"],
    result["away"]
]

odds = [oh, od, oa]
labels = [home, "Draw", away]

book_total = sum(1/o for o in odds)

rows = []

for label, prob, odd in zip(labels, probs, odds):

    ev = prob * odd - 1

    rows.append({
        "Outcome": label,
        "Model probability": f"{prob:.1%}",
        "Fair odds": round(1/prob, 2) if prob > 0 else None,
        "Bookmaker odds": odd,
        "Implied probability": f"{1/odd:.1%}",
        "No-margin probability": f"{(1/odd)/book_total:.1%}",
        "Estimated EV": f"{ev:.1%}",
        "Model signal": "Positive EV" if ev > 0 else "No value"
    })

st.dataframe(
    pd.DataFrame(rows),
    use_container_width=True
)

st.write(f"Bookmaker overround: {book_total-1:.1%}")

st.caption(
    "Positive EV is a model estimate, "
    "not evidence of guaranteed profit."
)


# ==========================================
# CORNER PREDICTION
# ==========================================

st.subheader("Corners")

if "HC" in df.columns and "AC" in df.columns:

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
# HISTORICAL BACKTESTING
# ==========================================

st.divider()
st.subheader("Historical backtesting")

st.caption(
    "Each prediction uses only matches from "
    "earlier dates. Same-day results are excluded."
)

n_test = st.selectbox(
    "Number of recent matches to test",
    [25, 50, 100, 200, 500],
    index=1
)

if st.button("Run backtest", type="primary"):

    records = []

    test_matches = df.tail(n_test)

    progress = st.progress(0)

    for idx, (_, match) in enumerate(test_matches.iterrows()):

        history = df[df.Date < match.Date.normalize()]

        pred = predict(
            history,
            match.HomeTeam,
            match.AwayTeam
        )

        if pred is not None:

            actual = (
                0 if match.FTHG > match.FTAG
                else 1 if match.FTHG == match.FTAG
                else 2
            )

            p = [
                pred["home"],
                pred["draw"],
                pred["away"]
            ]

            predicted = max(range(3), key=lambda k: p[k])

            brier = sum(
                (p[k] - int(k == actual))**2
                for k in range(3)
            )

            logloss = -math.log(
                max(p[actual], 1e-15)
            )

            actual_over = int(
                match.FTHG + match.FTAG > 2.5
            )

            actual_btts = int(
                match.FTHG > 0 and match.FTAG > 0
            )

            records.append({
                "Date": match.Date,
                "Home": match.HomeTeam,
                "Away": match.AwayTeam,
                "Score": f"{int(match.FTHG)}-{int(match.FTAG)}",
                "Prediction": ["H", "D", "A"][predicted],
                "Actual": ["H", "D", "A"][actual],
                "Correct": int(predicted == actual),
                "Brier": brier,
                "Log loss": logloss,
                "Over25 correct": int(
                    (pred["over25"] >= 0.5) == actual_over
                ),
                "BTTS correct": int(
                    (pred["btts"] >= 0.5) == actual_btts
                )
            })

        progress.progress((idx+1)/len(test_matches))

    if records:

        bt = pd.DataFrame(records)

        c1, c2, c3 = st.columns(3)

        c1.metric("Matches tested", len(bt))
        c2.metric("1X2 accuracy", f"{bt.Correct.mean():.1%}")
        c3.metric("Brier score", f"{bt.Brier.mean():.3f}")

        c1, c2, c3 = st.columns(3)

        c1.metric("Log loss", f"{bt['Log loss'].mean():.3f}")
        c2.metric("Over 2.5 accuracy", f"{bt['Over25 correct'].mean():.1%}")
        c3.metric("BTTS accuracy", f"{bt['BTTS correct'].mean():.1%}")

        st.caption(
            "Lower Brier score and log loss are better. "
            "Accuracy alone does not establish profitability."
        )

        st.dataframe(bt, use_container_width=True)

        st.download_button(
            "Download backtest results",
            bt.to_csv(index=False).encode("utf-8"),
            file_name="backtest_results.csv",
            mime="text/csv"
        )

    else:
        st.warning("Not enough prior matches for backtesting.")

st.caption(
    "Heuristic model • Not calibrated • "
    "No live odds integration • Predictions are uncertain."
)
