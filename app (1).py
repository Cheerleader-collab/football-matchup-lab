
import streamlit as st
import pandas as pd
import math
from data_loader import LEAGUES, load_results

st.set_page_config(
    page_title="Football Matchup Lab",
    layout="wide"
)

st.title("⚽ Football Matchup Lab")
st.caption(
    "Starter model • 90 minutes plus stoppage time • "
    "Not guaranteed predictions"
)

# AUTOMATIC DATA LOADING
st.sidebar.header("Data Source")

source = st.sidebar.radio(
    "Choose data source",
    ["Automatic GitHub", "Manual CSV"]
)

if source == "Automatic GitHub":
    league = st.sidebar.selectbox(
        "Select League",
        list(LEAGUES.keys())
    )

    try:
        df = load_results(league)
        st.success(f"{league} loaded successfully!")
    except Exception as exc:
        st.error(f"Could not load data: {exc}")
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
    except Exception as exc:
        st.error(f"Could not read CSV: {exc}")
        st.stop()

# VALIDATE DATA
required = [
    "Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"
]

missing = [c for c in required if c not in df.columns]

if missing:
    st.error("Missing columns: " + ", ".join(missing))
    st.stop()

df["Date"] = pd.to_datetime(
    df["Date"],
    dayfirst=True,
    errors="coerce",
    format="mixed"
)

for c in ["FTHG", "FTAG", "HC", "AC"]:
    if c in df:
        df[c] = pd.to_numeric(df[c], errors="coerce")

df = df.dropna(subset=required)
df = df[(df.FTHG >= 0) & (df.FTAG >= 0)]
df = df.sort_values("Date")

if df.empty:
    st.error("No valid completed matches found.")
    st.stop()

st.write(f"Matches loaded: {len(df)}")

# PREDICTION DATE
cutoff = st.date_input(
    "Prediction date (uses only earlier matches)",
    value=pd.Timestamp.today().date()
)

df = df[df.Date.dt.date < cutoff].copy()

teams = sorted(set(df.HomeTeam) | set(df.AwayTeam))

if len(teams) < 2:
    st.warning("Not enough teams before the selected date.")
    st.stop()

a, b = st.columns(2)
home = a.selectbox("Home team", teams)
away = b.selectbox("Away team", teams, index=1)

if home == away:
    st.warning("Choose two different teams.")
    st.stop()

# TEAM STATISTICS
def team_stats(team):
    h = df[df.HomeTeam == team].copy()
    a = df[df.AwayTeam == team].copy()

    def points(gf, ga):
        return 3 if gf > ga else 1 if gf == ga else 0

    h["points"] = [
        points(x, y) for x, y in zip(h.FTHG, h.FTAG)
    ]

    a["points"] = [
        points(x, y) for x, y in zip(a.FTAG, a.FTHG)
    ]

    allgames = pd.concat([h, a]).sort_values("Date")

    def ppg(g):
        return round(g.points.mean(), 2) if len(g) else None

    return {
        "Overall PPG": ppg(allgames),
        "Home PPG": ppg(h),
        "Away PPG": ppg(a),
        "Last 5 PPG": ppg(allgames.tail(5)),
        "Last 10 PPG": ppg(allgames.tail(10)),
        "Matches": len(allgames)
    }

st.subheader("Team form")

st.dataframe(
    pd.DataFrame({
        home: team_stats(home),
        away: team_stats(away)
    }),
    use_container_width=True
)

# GOAL PREDICTIONS
h = df[df.HomeTeam == home]
a = df[df.AwayTeam == away]

if len(h) < 3 or len(a) < 3:
    st.warning(
        "At least three home and three away matches "
        "are needed for this basic model."
    )
    st.stop()

lh = float((h.FTHG.mean() + a.FTHG.mean()) / 2)
la = float((a.FTAG.mean() + h.FTAG.mean()) / 2)

def poisson(k, lam):
    return math.exp(-lam) * lam**k / math.factorial(k)

grid = [
    (i, j, poisson(i, lh) * poisson(j, la))
    for i in range(25)
    for j in range(25)
]

mass = sum(p for i, j, p in grid)

hw = sum(p for i, j, p in grid if i > j) / mass
dr = sum(p for i, j, p in grid if i == j) / mass
aw = sum(p for i, j, p in grid if i < j) / mass

st.subheader("Full-time prediction")

cols = st.columns(3)

for col, label, p in zip(
    cols,
    ["Home win", "Draw", "Away win"],
    [hw, dr, aw]
):
    col.metric(label, f"{p:.1%}")

cols = st.columns(3)

for col, label, v in zip(
    cols,
    ["Home goals", "Away goals", "Total goals"],
    [lh, la, lh + la]
):
    col.metric(label, f"{v:.2f}")

# OVER / UNDER
line = st.selectbox(
    "Total goals line",
    [0.5, 1.5, 2.5, 3.5, 4.5, 5.5],
    index=2
)

over = sum(
    p for i, j, p in grid if i + j > line
) / mass

btts = sum(
    p for i, j, p in grid if i > 0 and j > 0
) / mass

st.write(
    f"Over {line}: **{over:.1%}** | "
    f"Under {line}: **{1-over:.1%}**"
)

st.write(f"Both teams to score: **{btts:.1%}**")

# CORNER PREDICTIONS
st.subheader("Corners")

if "HC" in df and "AC" in df:
    vals = [
        h.HC.mean(),
        a.HC.mean(),
        a.AC.mean(),
        h.AC.mean()
    ]

    if all(pd.notna(v) for v in vals):
        ch = (vals[0] + vals[1]) / 2
        ca = (vals[2] + vals[3]) / 2

        c = st.columns(3)

        for col, label, v in zip(
            c,
            ["Home corners", "Away corners", "Total corners"],
            [ch, ca, ch + ca]
        ):
            col.metric(label, f"{v:.2f}")
    else:
        st.write("Insufficient corner data.")
else:
    st.write("Corner data unavailable.")

st.caption(
    "Baseline estimates, not calibrated or backtested. "
    "Market values and live fixtures are not connected yet."
)
