import streamlit as st
import pandas as pd
import math
from data_loader import LEAGUES, load_results

st.set_page_config(page_title="Football Matchup Lab", layout="wide")
st.title("⚽ Football Matchup Lab")
st.caption("Baseline model • 90 minutes plus stoppage time • Not guaranteed predictions")

st.sidebar.header("Data source")
source = st.sidebar.radio("Choose data source", ["Football-Data", "Automatic GitHub", "Manual CSV"])

if source == "Football-Data":
    league = st.sidebar.selectbox("Select league", list(LEAGUES))
    seasons = st.sidebar.multiselect("Seasons", ["2627", "2526", "2425", "2324"], default=["2627", "2526"])
    if not seasons:
        st.info("Select at least one season.")
        st.stop()
    codes = {"Premier League": "E0", "La Liga": "SP1", "Bundesliga": "D1", "Serie A": "I1", "Ligue 1": "F1"}
    @st.cache_data(ttl=3600)
    def load_fd(code, season):
        url = f"https://www.football-data.co.uk/mmz4281/{season}/{code}.csv"
        return pd.read_csv(url, encoding="latin1")
    frames = []
    for season in seasons:
        try:
            frames.append(load_fd(codes[league], season))
        except Exception as exc:
            st.warning(f"Could not load {season}: {exc}")
    if not frames:
        st.error("No seasons could be loaded.")
        st.stop()
    df = pd.concat(frames, ignore_index=True)
elif source == "Automatic GitHub":
    league = st.sidebar.selectbox("Select league", list(LEAGUES))
    try:
        df = load_results(league).copy()
    except Exception as exc:
        st.error(f"Could not load data: {exc}")
        st.stop()
else:
    file = st.file_uploader("Upload historical match CSV", type="csv")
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

required = ["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"]
missing = [c for c in required if c not in df.columns]
if missing:
    st.error("Missing columns: " + ", ".join(missing))
    st.stop()
df = df.copy()
df["Date"] = pd.to_datetime(df["Date"], dayfirst=True, errors="coerce", format="mixed")
for c in ["FTHG", "FTAG", "HC", "AC"]:
    if c in df:
        df[c] = pd.to_numeric(df[c], errors="coerce")
df = df.dropna(subset=required)
df = df[(df.FTHG >= 0) & (df.FTAG >= 0)]
df = df.drop_duplicates(subset=["Date", "HomeTeam", "AwayTeam"]).sort_values("Date")
cutoff = st.date_input("Prediction date (only earlier matches)", value=pd.Timestamp.today().date())
df = df[df.Date.dt.date < cutoff].copy()
st.write(f"Completed matches before prediction date: {len(df)}")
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

def games(team):
    g = df[(df.HomeTeam == team) | (df.AwayTeam == team)].copy()
    is_home = g.HomeTeam == team
    g["GF"] = g.FTHG.where(is_home, g.FTAG)
    g["GA"] = g.FTAG.where(is_home, g.FTHG)
    g["Points"] = (g.GF > g.GA).astype(int)*3 + (g.GF == g.GA).astype(int)
    return g.sort_values("Date")

def ppg(g):
    return round(g.Points.mean(), 2) if len(g) else None

def stats(team):
    g = games(team)
    return {"Matches": len(g), "Overall PPG": ppg(g),
            "Home PPG": ppg(g[g.HomeTeam == team]),
            "Away PPG": ppg(g[g.AwayTeam == team]),
            "Last 5 PPG": ppg(g.tail(5)), "Last 10 PPG": ppg(g.tail(10)),
            "Last 20 PPG": ppg(g.tail(20))}

st.subheader("Team form")
st.dataframe(pd.DataFrame({home: stats(home), away: stats(away)}), use_container_width=True)

# Blend venue-specific attack/defence with overall recent form.
# All rates use only matches before the prediction date.
h = df[df.HomeTeam == home]
a = df[df.AwayTeam == away]
hg, ag = games(home), games(away)
if len(h) < 3 or len(a) < 3:
    st.warning("At least three home matches and three away matches are needed.")
    st.stop()
venue_home = (h.FTHG.mean() + a.FTHG.mean()) / 2
venue_away = (a.FTAG.mean() + h.FTAG.mean()) / 2
recent_home = (hg.tail(10).GF.mean() + ag.tail(10).GA.mean()) / 2
recent_away = (ag.tail(10).GF.mean() + hg.tail(10).GA.mean()) / 2
# Fixed blend is a heuristic, not fitted or calibrated.
lh = max(0.05, 0.65 * venue_home + 0.35 * recent_home)
la = max(0.05, 0.65 * venue_away + 0.35 * recent_away)

def poisson(k, lam):
    return math.exp(-lam) * lam**k / math.factorial(k)

grid = [(i, j, poisson(i, lh)*poisson(j, la)) for i in range(25) for j in range(25)]
mass = sum(p for i, j, p in grid)
hw = sum(p for i, j, p in grid if i > j)/mass
dr = sum(p for i, j, p in grid if i == j)/mass
aw = sum(p for i, j, p in grid if i < j)/mass
st.subheader("Full-time prediction")
for col, label, val in zip(st.columns(3), ["Home win", "Draw", "Away win"], [hw, dr, aw]):
    col.metric(label, f"{val:.1%}")
for col, label, val in zip(st.columns(3), ["Home goals", "Away goals", "Total goals"], [lh, la, lh+la]):
    col.metric(label, f"{val:.2f}")
line = st.selectbox("Total goals line", [0.5, 1.5, 2.5, 3.5, 4.5, 5.5], index=2)
over = sum(p for i, j, p in grid if i+j > line)/mass
btts = sum(p for i, j, p in grid if i > 0 and j > 0)/mass
st.write(f"Over {line}: **{over:.1%}** | Under {line}: **{1-over:.1%}**")
st.write(f"Both teams to score: **{btts:.1%}**")
st.subheader("Corners")
if "HC" in df and "AC" in df:
    vals = [h.HC.mean(), a.HC.mean(), a.AC.mean(), h.AC.mean()]
    if all(pd.notna(v) for v in vals):
        ch, ca = (vals[0]+vals[1])/2, (vals[2]+vals[3])/2
        for col, label, val in zip(st.columns(3), ["Home corners", "Away corners", "Total corners"], [ch, ca, ch+ca]):
            col.metric(label, f"{val:.2f}")
    else:
        st.write("Insufficient corner data.")
else:
    st.write("Corner data unavailable.")
st.caption("Heuristic baseline, not calibrated or backtested. No live scores or odds integration yet.")
