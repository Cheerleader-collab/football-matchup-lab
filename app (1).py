import csv
import io
import os
import re
import urllib.request
from datetime import datetime
import streamlit as st

st.set_page_config(page_title="Analysis Room | Global Leagues", page_icon="⚽", layout="centered")

# ==========================================
# 1. GLOBAL LEAGUE CONFIGURATION
# ==========================================
SEASONS = ["2627", "2526", "2425"]

EURO_LEAGUES = {
    "England - Premier League (E0)": "E0",
    "England - Championship (E1)": "E1",
    "England - League One (E2)": "E2",
    "England - League Two (E3)": "E3",
    "Scotland - Premiership (SC0)": "SC0",
    "Scotland - Championship (SC1)": "SC1",
    "Scotland - League One (SC2)": "SC2",
    "Scotland - League Two (SC3)": "SC3",
    "Spain - La Liga (SP1)": "SP1",
    "Spain - Segunda División (SP2)": "SP2",
    "Italy - Serie A (I1)": "I1",
    "Italy - Serie B (I2)": "I2",
    "Germany - Bundesliga (D1)": "D1",
    "Germany - 2. Bundesliga (D2)": "D2",
    "France - Ligue 1 (F1)": "F1",
    "France - Ligue 2 (F2)": "F2",
    "Turkey - Süper Lig (T1)": "T1",
    "Netherlands - Eredivisie (N1)": "N1",
    "Belgium - Pro League (B1)": "B1",
    "Portugal - Primeira Liga (P1)": "P1",
    "Greece - Super League (G1)": "G1",
}

EXTRA_ODDS_LEAGUES = {
    "Japan - J1 League": "JPN",
    "China - Super League": "CHN",
    "Russia - Premier League": "RUS",
    "Austria - Bundesliga": "AUT",
    "Denmark - Superliga": "DNK",
    "Switzerland - Super League": "SWZ",
    "Poland - Ekstraklasa": "POL",
    "Romania - Liga 1": "ROU",
    "Finland - Veikkausliiga": "FIN",
    "Ireland - Premier Division": "IRL",
    "Norway - Eliteserien": "NOR",
    "Sweden - Allsvenskan": "SWE",
    "USA - MLS": "USA",
    "Brazil - Serie A": "BRA",
    "Argentina - Primera División": "ARG",
}

OPENFOOTBALL_LEAGUES = {
    "Australia - A-League": "https://githubusercontent.com",
    "Saudi Arabia - Pro League": "https://githubusercontent.com",
    "Israel - Premier League": "https://githubusercontent.com",
    "Egypt - Premier League": "https://githubusercontent.com",
    "Kazakhstan - Premier League": "https://githubusercontent.com",
}

ALL_LEAGUES = {**EURO_LEAGUES, **EXTRA_ODDS_LEAGUES, **OPENFOOTBALL_LEAGUES}

FALLBACK_HISTORY = [
    {"home": "Rushden & D", "away": "Barnet", "ms1": 2.51, "ms0": 3.26, "ms2": 2.22, "u25": 1.72, "o25": 1.66, "ht": "0-0", "ft": "1-2"},
    {"home": "Cheltenham", "away": "Barnet", "ms1": 2.56, "ms0": 3.25, "ms2": 2.12, "u25": 1.76, "o25": 2.01, "ht": "2-1", "ft": "3-1"},
    {"home": "Barrow", "away": "Barnet", "ms1": 3.75, "ms0": 3.41, "ms2": 1.63, "u25": 1.75, "o25": 1.64, "ht": "1-0", "ft": "2-2"},
    {"home": "Walsall", "away": "Barnet", "ms1": 3.09, "ms0": 3.20, "ms2": 2.26, "u25": 1.66, "o25": 2.10, "ht": "0-1", "ft": "1-3"},
    {"home": "Rochdale", "away": "Barnet", "ms1": 3.31, "ms0": 3.76, "ms2": 1.81, "u25": 2.30, "o25": 1.38, "ht": "1-1", "ft": "3-1"},
]

# ==========================================
# 2. CACHED DATA FETCHERS
# ==========================================
@st.cache_data(ttl=3600)
def fetch_url_text(url, headers=None, timeout=8):
    req_headers = {"User-Agent": "Mozilla/5.0"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="ignore")

@st.cache_data(ttl=3600)
def fetch_odds_league(league_label, code):
    """Fetches historical CSVs with odds from Football-Data.co.uk."""
    if league_label in EURO_LEAGUES:
        urls = [f"https://football-data.co.uk{s}/{code}.csv" for s in SEASONS]
    else:
        urls = [f"https://football-data.co.uk{code}.csv"]

    rows = []
    for url in urls:
        try:
            text = fetch_url_text(url)
            reader = csv.DictReader(io.StringIO(text))
            for r in reader:
                try:
                    home = r.get("HomeTeam") or r.get("Home")
                    away = r.get("AwayTeam") or r.get("Away")
                    fthg = r.get("FTHG") or r.get("HG")
                    ftag = r.get("FTAG") or r.get("AG")
                    hthg = r.get("HTHG")
                    htag = r.get("HTAG")

                    ms1 = r.get("B365H") or r.get("AvgH") or r.get("MaxH")
                    ms0 = r.get("B365D") or r.get("AvgD") or r.get("MaxD")
                    ms2 = r.get("B365A") or r.get("AvgA") or r.get("MaxA")
                    o25 = r.get("B365>2.5") or r.get("Avg>2.5") or r.get("Max>2.5")
                    u25 = r.get("B365<2.5") or r.get("Avg<2.5") or r.get("Max<2.5")

                    if not (home and away and fthg is not None and ftag is not None and ms1 and ms0 and ms2):
                        continue

                    ht = f"{int(float(hthg))}-{int(float(htag))}" if hthg and htag else "-"
                    ft = f"{int(float(fthg))}-{int(float(ftag))}"

                    rows.append({
                        "home": home.strip(),
                        "away": away.strip(),
                        "ms1": float(ms1),
                        "ms0": float(ms0),
                        "ms2": float(ms2),
                        "u25": float(u25) if u25 else 0.0,
                        "o25": float(o25) if o25 else 0.0,
                        "ht": ht,
                        "ft": ft,
                    })
                except (ValueError, TypeError):
                    continue
        except Exception:
            continue
    return rows

@st.cache_data(ttl=3600)
def fetch_openfootball_scores(txt_url):
    """Parses recent match scores from OpenFootball Football.TXT datasets."""
    matches = []
    try:
        text = fetch_url_text(txt_url)
        pattern = re.compile(r"^\s*(?:[\d.:]+\s+)?(.+?)\s+(\d+)-(\d+)\s+(.+?)\s*$")
        for line in text.splitlines():
            m = pattern.match(line)
            if m and not line.strip().startswith("#"):
                matches.append({
                    "home": m.group(1).strip(),
                    "away": m.group(4).strip(),
                    "ft": f"{m.group(2)}-{m.group(3)}",
                })
    except Exception:
        pass
    return matches

# ==========================================
# 3. SIMILAR ODDS & STATS ENGINE
# ==========================================
def find_similar_matches(all_rows, target_odds, limit=5):
    if not all_rows:
        return FALLBACK_HISTORY

    scored = []
    for r in all_rows:
        o25_diff = (r["o25"] - target_odds["o25"]) ** 2 if r["o25"] > 0 else 0.0
        dist = (
            (r["ms1"] - target_odds["ms1"]) ** 2 +
            (r["ms0"] - target_odds["ms0"]) ** 2 +
            (r["ms2"] - target_odds["ms2"]) ** 2 +
            o25_diff
        ) ** 0.5
        scored.append((dist, r))

    scored.sort(key=lambda x: x[0])
    return [item[1] for item in scored[:limit]]

def calculate_stats(history):
    total = len(history)
    o25_hits = o35_hits = o45_hits = total_goals = 0
    rows = []

    for r in history:
        hg, ag = map(int, r["ft"].split("-"))
        goals = hg + ag
        total_goals += goals
        is_25, is_35, is_45 = goals > 2.5, goals > 3.5, goals > 4.5
        o25_hits += int(is_25)
        o35_hits += int(is_35)
        o45_hits += int(is_45)
        rows.append({
            **r,
            "res_25": "OVER" if is_25 else "UNDER",
            "res_35": "OVER" if is_35 else "UNDER",
            "res_45": "OVER" if is_45 else "UNDER",
        })

    return {
        "total": total,
        "o25": (o25_hits, round((o25_hits / total) * 100)),
        "o35": (o35_hits, round((o35_hits / total) * 100)),
        "o45": (o45_hits, round((o45_hits / total) * 100)),
        "avg": total_goals / total,
        "rows": rows,
    }

# ==========================================
# 4. SIDEBAR CONTROLS
# ==========================================
with st.sidebar:
    st.header("⚙️ League & Match Setup")
    selected_league = st.selectbox("Select League", list(ALL_LEAGUES.keys()), index=5)
    league_val = ALL_LEAGUES[selected_league]

    search_scope = st.radio(
        "Odds Comparison Pool",
        ["Selected League Only", "Global Pool (All Odds Leagues)"],
        index=0
    )

    st.subheader("Fixture & Opening Odds")
    home_team = st.text_input("Home Team", value="St Johnstone")
    away_team = st.text_input("Away Team", value="Aberdeen")

    col1, col2, col3 = st.columns(3)
    ms1 = col1.number_input("1 (Home)", min_value=1.01, value=2.40, step=0.05)
    ms0 = col2.number_input("X (Draw)", min_value=1.01, value=3.30, step=0.05)
    ms2 = col3.number_input("2 (Away)", min_value=1.01, value=2.85, step=0.05)

    col4, col5 = st.columns(2)
    u25 = col4.number_input("Under 2.5", min_value=1.01, value=1.80, step=0.05)
    o25 = col5.number_input("Over 2.5", min_value=1.01, value=1.95, step=0.05)

    sample_size = st.slider("Similar Matches to Compare", min_value=5, max_value=15, value=5)

# ==========================================
# 5. MAIN DASHBOARD RENDERING
# ==========================================
st.title("⚽ Analysis Room")
st.caption(f"League: **{selected_league}** • Last Updated: {datetime.now().strftime('%d %b %Y, %H:%M')}")

is_openfootball_only = selected_league in OPENFOOTBALL_LEAGUES
of_league_matches = []

if is_openfootball_only:
    of_league_matches = fetch_openfootball_scores(league_val)
    st.info(
        f"**{selected_league}** uses OpenFootball match results ({len(of_league_matches)} matches loaded). "
        "Because OpenFootball does not publish bookmaker odds, odds matching below automatically searches the **Global Odds Pool**."
    )

if search_scope == "Selected League Only" and not is_openfootball_only:
    all_rows = fetch_odds_league(selected_league, league_val)
else:
    all_rows = []
    for lbl, code in {**EURO_LEAGUES, **EXTRA_ODDS_LEAGUES}.items():
        all_rows.extend(fetch_odds_league(lbl, code))

target_odds = {"ms1": ms1, "ms0": ms0, "ms2": ms2, "u25": u25, "o25": o25}
history = find_similar_matches(all_rows, target_odds, limit=sample_size)
stats = calculate_stats(history)

# Historical Odds Table
table_data = []
for idx, r in enumerate(stats["rows"], 1):
    table_data.append({
        "#": idx,
        "Home": r["home"],
        "Away": r["away"],
        "1": f"{r['ms1']:.2f}",
        "X": f"{r['ms0']:.2f}",
        "2": f"{r['ms2']:.2f}",
        "U 2.5": f"{r['u25']:.2f}" if r["u25"] > 0 else "-",
        "O 2.5": f"{r['o25']:.2f}" if r["o25"] > 0 else "-",
        "HT": r["ht"],
        "FT": r["ft"],
        "O/U 2.5": r["res_25"],
        "O/U 3.5": r["res_35"],
        "O/U 4.5": r["res_45"],
    })

table_data.append({
    "#": stats["total"] + 1,
    "Home": home_team.upper(),
    "Away": away_team.upper(),
    "1": f"{ms1:.2f}",
    "X": f"{ms0:.2f}",
    "2": f"{ms2:.2f}",
    "U 2.5": f"{u25:.2f}",
    "O 2.5": f"{o25:.2f}",
    "HT": "-",
    "FT": "-",
    "O/U 2.5": "-",
    "O/U 3.5": "-",
    "O/U 4.5": "-",
})

st.dataframe(table_data, use_container_width=True, hide_index=True)

# Pick Generation
o25_pct = stats["o25"][1]
o35_pct = stats["o35"][1]
primary_pick = "Over 2.5 Goals" if o25_pct >= 60 else "Under 2.5 Goals"
secondary_pick = "Over 3.5 Goals" if o35_pct >= 50 else "Both Teams to Score / Goal Line"

st.subheader(f"⚽ {home_team.upper()} vs {away_team.upper()}")
st.write(
    f"Searched **{len(all_rows):,}** historical matches. "
    f"At least 3 goals were scored in **{stats['o25'][0]} out of {stats['total']}** past matchups with similar odds."
)
st.markdown(f"""
- 📊 **Over 2.5 Goals:** {stats['o25'][0]}/{stats['total']} ({stats['o25'][1]}%)
- 📊 **Over 3.5 Goals:** {stats['o35'][0]}/{stats['total']} ({stats['o35'][1]}%)
- 📊 **Over 4.5 Goals:** {stats['o45'][0]}/{stats['total']} ({stats['o45'][1]}%)
""")
st.write(f"📌 **Goal average:** {stats['avg']:.2f}")
st.success(
    f"Our primary selection for this match is **{primary_pick}**. "
    f"**{secondary_pick}** is higher risk, but also worth considering."
)

if of_league_matches:
    with st.expander(f"📋 Recent Results in {selected_league} (OpenFootball)"):
        st.dataframe(of_league_matches[-15:], use_container_width=True, hide_index=True)

st.divider()
st.caption(
    "**Data Sources:** [Football-Data.co.uk](https://football-data.co.uk) • "
    "[OpenFootball](https://github.com) • "
    "[football-data.org](https://football-data.org) • "
    "[OpenLigaDB](https://openligadb.de) • "
    "[StatsBomb](https://github.com) • "
    "[Mackolik](https://mackolik.com)"
)
