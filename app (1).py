import csv
import io
import json
import os
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
import streamlit as st

st.set_page_config(page_title="Analysis Room | Global Leagues", page_icon="⚽", layout="centered")

# ==========================================
# 1. GLOBAL LEAGUE & SOURCE CONFIGURATION
# ==========================================
SEASONS = ["2627", "2526", "2425", "2324", "2223", "2122", "2021"]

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

# Individual ESPN Scoreboard Slugs for dedicated league-level live fixtures & odds
ESPN_LEAGUE_SLUGS = {
    "eng.1": "England - Premier League (E0)",
    "eng.2": "England - Championship (E1)",
    "eng.3": "England - League One (E2)",
    "eng.4": "England - League Two (E3)",
    "sco.1": "Scotland - Premiership (SC0)",
    "esp.1": "Spain - La Liga (SP1)",
    "ita.1": "Italy - Serie A (I1)",
    "ger.1": "Germany - Bundesliga (D1)",
    "fra.1": "France - Ligue 1 (F1)",
    "tur.1": "Turkey - Süper Lig (T1)",
    "ned.1": "Netherlands - Eredivisie (N1)",
    "bel.1": "Belgium - Pro League (B1)",
    "por.1": "Portugal - Primeira Liga (P1)",
    "gre.1": "Greece - Super League (G1)",
    "rus.1": "Russia - Premier League",
    "jpn.1": "Japan - J1 League",
    "chn.1": "China - Super League",
    "aus.1": "Australia - A-League",
    "sau.1": "Saudi Arabia - Pro League",
    "isr.1": "Israel - Premier League",
    "usa.1": "USA - MLS",
    "bra.1": "Brazil - Serie A",
    "arg.1": "Argentina - Primera División",
    "uefa.champions": "UEFA Champions League",
}

LIVE_ENDPOINTS = {
    "espn_base": "https://espn.com",
    "the_odds_api": "https://the-odds-api.com",
    "the_odds_api_key": os.getenv("THE_ODDS_API_KEY", ""),
    "oddstake": "https://oddstake.com",
    "mackolik": "https://mackolik.com",
}

FALLBACK_HISTORY = [
    {"home": "Rushden & D", "away": "Barnet", "ms1": 2.51, "ms0": 3.26, "ms2": 2.22, "u25": 1.72, "o25": 1.66, "ht": "0-0", "ft": "1-2"},
    {"home": "Cheltenham", "away": "Barnet", "ms1": 2.56, "ms0": 3.25, "ms2": 2.12, "u25": 1.76, "o25": 2.01, "ht": "2-1", "ft": "3-1"},
    {"home": "Barrow", "away": "Barnet", "ms1": 3.75, "ms0": 3.41, "ms2": 1.63, "u25": 1.75, "o25": 1.64, "ht": "1-0", "ft": "2-2"},
    {"home": "Walsall", "away": "Barnet", "ms1": 3.09, "ms0": 3.20, "ms2": 2.26, "u25": 1.66, "o25": 2.10, "ht": "0-1", "ft": "1-3"},
    {"home": "Rochdale", "away": "Barnet", "ms1": 3.31, "ms0": 3.76, "ms2": 1.81, "u25": 2.30, "o25": 1.38, "ht": "1-1", "ft": "3-1"},
]

# ==========================================
# 2. CACHED DATA & LIVE ODDS FETCHERS
# ==========================================
@st.cache_data(ttl=1800)
def fetch_url_text(url, timeout=7):
    req_headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36",
        "Accept": "application/json,text/html,*/*",
    }
    req = urllib.request.Request(url, headers=req_headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
        for enc in ("utf-8", "windows-1254", "latin-1"):
            try:
                return raw.decode(enc)
            except UnicodeDecodeError:
                continue
        return raw.decode("utf-8", errors="ignore")

def _american_to_decimal(odds_val):
    try:
        val = float(odds_val)
        if 1.01 <= val <= 50.0:
            return round(val, 2)
        if val >= 100:
            return round((val / 100.0) + 1.0, 2)
        if val <= -100:
            return round((100.0 / abs(val)) + 1.0, 2)
    except (ValueError, TypeError):
        pass
    return None

def _fetch_single_espn_slug(slug, mapped_league):
    """Fetches scheduled/live events and odds for one specific ESPN league slug."""
    items = []
    url = f"{LIVE_ENDPOINTS['espn_base']}/{slug}/scoreboard"
    try:
        data = json.loads(fetch_url_text(url, timeout=6))
        league_title = data.get("leagues", [{}])[0].get("name", mapped_league)
        for ev in data.get("events", []):
            status_state = ev.get("status", {}).get("type", {}).get("state", "pre")
            if status_state == "post":
                continue  # Skip already completed matches
            comp = ev.get("competitions", [{}])[0]
            competitors = comp.get("competitors", [])
            if len(competitors) < 2:
                continue
            home_obj = next((c for c in competitors if c.get("homeAway") == "home"), competitors[0])
            away_obj = next((c for c in competitors if c.get("homeAway") == "away"), competitors[1])
            home = home_obj.get("team", {}).get("displayName", "Home")
            away = away_obj.get("team", {}).get("displayName", "Away")

            ms1, ms0, ms2, u25, o25 = 2.40, 3.30, 2.85, 1.85, 1.85
            has_live_odds = False
            odds_list = comp.get("odds", [])
            if odds_list:
                o = odds_list[0]
                h_ml = _american_to_decimal(o.get("homeTeamOdds", {}).get("moneyLine"))
                a_ml = _american_to_decimal(o.get("awayTeamOdds", {}).get("moneyLine"))
                d_ml = _american_to_decimal(o.get("drawOdds", {}).get("moneyLine"))
                if h_ml and a_ml:
                    has_live_odds = True
                    ms1 = h_ml
                    ms2 = a_ml
                    if d_ml:
                        ms0 = d_ml
                over_ml = _american_to_decimal(o.get("overOdds"))
                under_ml = _american_to_decimal(o.get("underOdds"))
                if over_ml:
                    o25 = over_ml
                if under_ml:
                    u25 = under_ml

            odds_tag = f"1: {ms1:.2f} | X: {ms0:.2f} | 2: {ms2:.2f}" if has_live_odds else "Fixture Ready"
            items.append({
                "label": f"[ESPN • {league_title}] {home} vs {away} ({odds_tag})",
                "source": f"ESPN ({slug})",
                "mapped_league": mapped_league if mapped_league in ALL_LEAGUES else None,
                "home": home,
                "away": away,
                "ms1": ms1,
                "ms0": ms0,
                "ms2": ms2,
                "u25": u25,
                "o25": o25,
            })
    except Exception:
        pass
    return items

@st.cache_data(ttl=1800)
def fetch_live_fixtures_multi_source():
    """Fetches today's fixtures & odds across 24 individual ESPN league endpoints, The Odds API, Oddstake & Mackolik."""
    fixtures = []
    seen_pairs = set()

    # 1. Parallel League-Specific ESPN Scoreboards
    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = {
            executor.submit(_fetch_single_espn_slug, slug, mapped): slug
            for slug, mapped in ESPN_LEAGUE_SLUGS.items()
        }
        for fut in as_completed(futures):
            for item in fut.result():
                key = (item["home"].lower(), item["away"].lower())
                if key not in seen_pairs:
                    seen_pairs.add(key)
                    fixtures.append(item)

    # 2. The Odds API (Optional Free API Key)
    odds_key = LIVE_ENDPOINTS["the_odds_api_key"]
    if odds_key:
        try:
            url = f"{LIVE_ENDPOINTS['the_odds_api']}?regions=eu,uk&markets=h2h,totals&oddsFormat=decimal&apiKey={odds_key}"
            games = json.loads(fetch_url_text(url))
            for g in games:
                if "soccer" not in g.get("sport_key", ""):
                    continue
                home, away = g.get("home_team", ""), g.get("away_team", "")
                key = (home.lower(), away.lower())
                if key in seen_pairs:
                    continue
                seen_pairs.add(key)
                league_name = g.get("sport_title", "Soccer")
                ms1, ms0, ms2, u25, o25 = 2.40, 3.30, 2.85, 1.85, 1.85
                bms = g.get("bookmakers", [])
                if bms:
                    for mkt in bms[0].get("markets", []):
                        if mkt.get("key") == "h2h":
                            for out in mkt.get("outcomes", []):
                                if out["name"] == home:
                                    ms1 = float(out["price"])
                                elif out["name"] == away:
                                    ms2 = float(out["price"])
                                elif out["name"].lower() == "draw":
                                    ms0 = float(out["price"])
                        elif mkt.get("key") == "totals":
                            for out in mkt.get("outcomes", []):
                                if out.get("point") == 2.5:
                                    if out["name"].lower() == "over":
                                        o25 = float(out["price"])
                                    elif out["name"].lower() == "under":
                                        u25 = float(out["price"])
                fixtures.append({
                    "label": f"[The Odds API • {league_name}] {home} vs {away} (1: {ms1:.2f} | X: {ms0:.2f} | 2: {ms2:.2f})",
                    "source": "The Odds API",
                    "mapped_league": None,
                    "home": home,
                    "away": away,
                    "ms1": ms1,
                    "ms0": ms0,
                    "ms2": ms2,
                    "u25": u25,
                    "o25": o25,
                })
        except Exception:
            pass

    # 3. Oddstake Tips Fallback
    try:
        html_text = fetch_url_text(LIVE_ENDPOINTS["oddstake"])
        clean = re.sub(r"<[^>]+>", "\n", html_text)
        lines = [ln.strip() for ln in clean.splitlines() if ln.strip()]
        for i in range(len(lines) - 6):
            if re.match(r"^\d{1,2}:\d{2}\s*GMT$", lines[i + 2]):
                fav, opp = lines[i], lines[i + 1]
                league, win_pct = lines[i + 3], lines[i + 4]
                odds_val = float(lines[i + 5])
                tip = lines[i + 6]
                if tip == "2":
                    home, away = opp, fav
                    ms1, ms0, ms2 = 3.60, 3.40, odds_val
                else:
                    home, away = fav, opp
                    ms1, ms0, ms2 = odds_val, 3.40, 3.60
                key = (home.lower(), away.lower())
                if key not in seen_pairs:
                    seen_pairs.add(key)
                    fixtures.append({
                        "label": f"[Oddstake] {home} vs {away} ({league} • {win_pct})",
                        "source": "Oddstake",
                        "mapped_league": None,
                        "home": home,
                        "away": away,
                        "ms1": ms1,
                        "ms0": ms0,
                        "ms2": ms2,
                        "u25": 1.85,
                        "o25": 1.85,
                    })
    except Exception:
        pass

    # 4. Mackolik Program Fallback
    try:
        mk_html = fetch_url_text(LIVE_ENDPOINTS["mackolik"])
        clean_mk = re.sub(r"<[^>]+>", "\n", mk_html)
        mk_lines = [ln.strip() for ln in clean_mk.splitlines() if ln.strip()]
        for i in range(len(mk_lines) - 8):
            if " - " in mk_lines[i] and len(mk_lines[i]) < 55:
                parts = mk_lines[i].split(" - ", 1)
                window = mk_lines[i + 1 : i + 12]
                decimals = [float(x) for x in window if re.match(r"^\d+\.\d{2}$", x)]
                if len(decimals) >= 5:
                    home, away = parts[0].strip(), parts[1].strip()
                    key = (home.lower(), away.lower())
                    if key not in seen_pairs:
                        seen_pairs.add(key)
                        fixtures.append({
                            "label": f"[Mackolik] {home} vs {away} (1: {decimals[0]:.2f} | X: {decimals[1]:.2f} | 2: {decimals[2]:.2f})",
                            "source": "Mackolik",
                            "mapped_league": None,
                            "home": home,
                            "away": away,
                            "ms1": decimals[0],
                            "ms0": decimals[1],
                            "ms2": decimals[2],
                            "u25": decimals[3],
                            "o25": decimals[4],
                        })
    except Exception:
        pass

    return fixtures

def _parse_csv_rows(text, league_label, season_tag):
    rows = []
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
                "date": r.get("Date", "-"),
                "season": r.get("Season") or season_tag,
                "league": league_label,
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
    return rows

@st.cache_data(ttl=3600)
def fetch_odds_league(league_label, code):
    rows = []
    if league_label in EURO_LEAGUES:
        for s in SEASONS:
            url = f"https://football-data.co.uk{s}/{code}.csv"
            try:
                rows.extend(_parse_csv_rows(fetch_url_text(url), league_label, s))
            except Exception:
                continue
    else:
        url = f"https://football-data.co.uk{code}.csv"
        try:
            rows.extend(_parse_csv_rows(fetch_url_text(url), league_label, "latest"))
        except Exception:
            pass
    return rows

@st.cache_data(ttl=3600)
def fetch_openfootball_scores(txt_url):
    matches = []
    try:
        text = fetch_url_text(txt_url)
        pattern = re.compile(r"^\s*(?:[\d.:]+\s+)?(.+?)\s+(\d+)-(\d+)\s+(.+?)\s*$")
        for line in text.splitlines():
            m = pattern.match(line)
            if m and not line.strip().startswith("#"):
                matches.append({
                    "date": "-",
                    "season": "current",
                    "home": m.group(1).strip(),
                    "away": m.group(4).strip(),
                    "ft": f"{m.group(2)}-{m.group(3)}",
                })
    except Exception:
        pass
    return matches

@st.cache_data(ttl=3600)
def load_global_odds_pool():
    pool = []
    for lbl, code in {**EURO_LEAGUES, **EXTRA_ODDS_LEAGUES}.items():
        pool.extend(fetch_odds_league(lbl, code))
    return pool

def get_current_season_matches(league_rows, is_euro):
    if not league_rows:
        return []
    if is_euro:
        latest_season = league_rows[0]["season"]
        return [r for r in league_rows if r["season"] == latest_season]
    seasons_present = [str(r.get("season", "")) for r in league_rows if r.get("season")]
    if seasons_present and seasons_present[-1] != "latest":
        latest_val = seasons_present[-1]
        return [r for r in league_rows if str(r.get("season", "")) == latest_val]
    return league_rows[-306:]

def extract_league_teams(selected_league, league_val):
    teams = set()
    if selected_league in OPENFOOTBALL_LEAGUES:
        for m in fetch_openfootball_scores(league_val):
            teams.add(m["home"])
            teams.add(m["away"])
    else:
        rows = fetch_odds_league(selected_league, league_val)
        current_rows = get_current_season_matches(rows, selected_league in EURO_LEAGUES)
        for r in current_rows:
            teams.add(r["home"])
            teams.add(r["away"])

    if not teams:
        return ["Home Team", "Away Team"]
    return sorted(teams)

# ==========================================
# 3. STANDINGS (WITH HOME/AWAY PPG), H2H & ODDS
# ==========================================
def build_league_standings(season_matches):
    """Calculates league standings with Overall PPG, Home PPG, Away PPG, and Last-5 Form."""
    table = {}
    for m in season_matches:
        try:
            hg, ag = map(int, m["ft"].split("-"))
        except Exception:
            continue
        h, a = m["home"], m["away"]
        for t in (h, a):
            if t not in table:
                table[t] = {
                    "Team": t,
                    "P": 0, "W": 0, "D": 0, "L": 0, "GF": 0, "GA": 0, "Pts": 0,
                    "HP": 0, "HW": 0, "HD": 0, "HL": 0, "HPts": 0,
                    "AP": 0, "AW": 0, "AD": 0, "AL": 0, "APts": 0,
                    "form_list": [],
                }

        table[h]["P"] += 1
        table[a]["P"] += 1
        table[h]["HP"] += 1
        table[a]["AP"] += 1
        table[h]["GF"] += hg
        table[h]["GA"] += ag
        table[a]["GF"] += ag
        table[a]["GA"] += hg

        if hg > ag:
            table[h]["W"] += 1
            table[h]["HW"] += 1
            table[h]["Pts"] += 3
            table[h]["HPts"] += 3
            table[a]["L"] += 1
            table[a]["AL"] += 1
            table[h]["form_list"].append("W")
            table[a]["form_list"].append("L")
        elif hg < ag:
            table[a]["W"] += 1
            table[a]["AW"] += 1
            table[a]["Pts"] += 3
            table[a]["APts"] += 3
            table[h]["L"] += 1
            table[h]["HL"] += 1
            table[a]["form_list"].append("W")
            table[h]["form_list"].append("L")
        else:
            table[h]["D"] += 1
            table[a]["D"] += 1
            table[h]["HD"] += 1
            table[a]["AD"] += 1
            table[h]["Pts"] += 1
            table[a]["Pts"] += 1
            table[h]["HPts"] += 1
            table[a]["APts"] += 1
            table[h]["form_list"].append("D")
            table[a]["form_list"].append("D")

    standings = list(table.values())
    standings.sort(key=lambda x: (x["Pts"], x["GF"] - x["GA"], x["GF"]), reverse=True)

    formatted = []
    for pos, row in enumerate(standings, 1):
        gd = row["GF"] - row["GA"]
        ppg = row["Pts"] / row["P"] if row["P"] > 0 else 0.0
        h_ppg = row["HPts"] / row["HP"] if row["HP"] > 0 else 0.0
        a_ppg = row["APts"] / row["AP"] if row["AP"] > 0 else 0.0
        last5 = " ".join(row["form_list"][-5:])
        formatted.append({
            "Pos": pos,
            "Team": row["Team"],
            "P": row["P"],
            "W": row["W"],
            "D": row["D"],
            "L": row["L"],
            "GF:GA": f"{row['GF']}:{row['GA']}",
            "GD": f"{gd:+d}",
            "Pts": row["Pts"],
            "PPG": f"{ppg:.2f}",
            "Home PPG": f"{h_ppg:.2f}",
            "Away PPG": f"{a_ppg:.2f}",
            "Home W-D-L": f"{row['HW']}-{row['HD']}-{row['HL']}",
            "Away W-D-L": f"{row['AW']}-{row['AD']}-{row['AL']}",
            "Last 5": last5,
        })
    return formatted

def find_h2h_matches(league_rows, home_team, away_team):
    h2h = []
    target_pair = {home_team.lower(), away_team.lower()}
    for r in league_rows:
        if {r["home"].lower(), r["away"].lower()} == target_pair:
            h2h.append({
                "Date": r.get("date", "-"),
                "Home": r["home"],
                "Away": r["away"],
                "HT": r.get("ht", "-"),
                "FT": r["ft"],
                "1": f"{r['ms1']:.2f}" if "ms1" in r else "-",
                "X": f"{r['ms0']:.2f}" if "ms0" in r else "-",
                "2": f"{r['ms2']:.2f}" if "ms2" in r else "-",
            })
    return h2h

def find_similar_matches(all_rows, target_odds, limit=180):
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

def calculate_stats(history, current_odds):
    total = len(history)
    o25_hits = o35_hits = o45_hits = btts_hits = total_goals = 0
    w1_hits = wx_hits = w2_hits = 0
    rows = []

    for r in history:
        hg, ag = map(int, r["ft"].split("-"))
        goals = hg + ag
        total_goals += goals

        is_25, is_35, is_45 = goals > 2.5, goals > 3.5, goals > 4.5
        is_btts = hg > 0 and ag > 0
        o25_hits += int(is_25)
        o35_hits += int(is_35)
        o45_hits += int(is_45)
        btts_hits += int(is_btts)

        if hg > ag:
            res_1x2 = "1"
            w1_hits += 1
        elif hg == ag:
            res_1x2 = "X"
            wx_hits += 1
        else:
            res_1x2 = "2"
            w2_hits += 1

        rows.append({
            **r,
            "res_1x2": res_1x2,
            "res_btts": "YES" if is_btts else "NO",
            "res_25": "OVER" if is_25 else "UNDER",
            "res_35": "OVER" if is_35 else "UNDER",
            "res_45": "OVER" if is_45 else "UNDER",
        })

    raw_1 = 1.0 / current_odds["ms1"]
    raw_x = 1.0 / current_odds["ms0"]
    raw_2 = 1.0 / current_odds["ms2"]
    overround = raw_1 + raw_x + raw_2

    imp_1 = round((raw_1 / overround) * 100)
    imp_x = round((raw_x / overround) * 100)
    imp_2 = round((raw_2 / overround) * 100)

    hist_1 = round((w1_hits / total) * 100)
    hist_x = round((wx_hits / total) * 100)
    hist_2 = round((w2_hits / total) * 100)

    blend_1 = round((hist_1 + imp_1) / 2)
    blend_x = round((hist_x + imp_x) / 2)
    blend_2 = round((hist_2 + imp_2) / 2)

    return {
        "total": total,
        "w1": (w1_hits, hist_1, imp_1, blend_1),
        "wx": (wx_hits, hist_x, imp_x, blend_x),
        "w2": (w2_hits, hist_2, imp_2, blend_2),
        "btts": (btts_hits, round((btts_hits / total) * 100)),
        "o25": (o25_hits, round((o25_hits / total) * 100)),
        "o35": (o35_hits, round((o35_hits / total) * 100)),
        "o45": (o45_hits, round((o45_hits / total) * 100)),
        "avg": total_goals / total,
        "rows": rows,
    }

def convert_rows_to_csv(table_rows):
    output = io.StringIO()
    if not table_rows:
        return ""
    writer = csv.DictWriter(output, fieldnames=list(table_rows[0].keys()))
    writer.writeheader()
    writer.writerows(table_rows)
    return output.getvalue()

# ==========================================
# 4. MAIN PAGE HEADER & CONTROLS
# ==========================================
st.title("⚽ Analysis Room")
st.caption(f"Auto Multi-Source Engine • Last Updated: {datetime.now().strftime('%d %b %Y, %H:%M')}")

live_fixtures = fetch_live_fixtures_multi_source()

with st.container(border=True):
    st.subheader("Fixture & Opening Odds")

    mode = st.radio(
        "Input Mode",
        ["Auto-Load Today's Live Odds (24 ESPN Leagues / Odds API)", "Manual League & Team Selector"],
        horizontal=True
    )

    selected_live = None
    if mode.startswith("Auto-Load"):
        if live_fixtures:
            live_labels = [f["label"] for f in live_fixtures]
            chosen_lbl = st.selectbox(f"Select Today's Live Fixture ({len(live_fixtures)} available)", live_labels)
            selected_live = next(f for f in live_fixtures if f["label"] == chosen_lbl)
        else:
            st.warning("No live fixtures scheduled right now; switched to Manual League & Team Selector.")
            mode = "Manual League & Team Selector"

    league_list = list(ALL_LEAGUES.keys())
    default_league_idx = 4
    if selected_live and selected_live.get("mapped_league") in league_list:
        default_league_idx = league_list.index(selected_live["mapped_league"])

    top_c1, top_c2 = st.columns([2, 1])
    selected_league = top_c1.selectbox("League (for Standings & Historical Pool)", league_list, index=default_league_idx)
    league_val = ALL_LEAGUES[selected_league]
    search_scope = top_c2.selectbox(
        "Source Fallback Mode",
        ["Auto (League -> Global Fallback)", "Global Pool (All Odds Leagues)"],
        index=0
    )

    if selected_live:
        default_home = selected_live["home"]
        default_away = selected_live["away"]
        def_ms1, def_ms0, def_ms2 = selected_live["ms1"], selected_live["ms0"], selected_live["ms2"]
        def_u25, def_o25 = selected_live["u25"], selected_live["o25"]
        league_teams = [default_home, default_away]
        home_idx, away_idx = 0, 1
    else:
        league_teams = extract_league_teams(selected_league, league_val)
        home_idx = 0
        away_idx = 1 if len(league_teams) > 1 else 0
        def_ms1, def_ms0, def_ms2 = 2.40, 3.30, 2.85
        def_u25, def_o25 = 1.80, 1.95

    with st.form("match_analysis_form"):
        team_c1, team_c2 = st.columns(2)
        home_team = team_c1.selectbox("Home Team", league_teams, index=home_idx)
        away_team = team_c2.selectbox("Away Team", league_teams, index=away_idx)

        o1, o2, o3, o4, o5 = st.columns(5)
        ms1 = o1.number_input("1 (Home)", min_value=1.01, value=float(def_ms1), step=0.05)
        ms0 = o2.number_input("X (Draw)", min_value=1.01, value=float(def_ms0), step=0.05)
        ms2 = o3.number_input("2 (Away)", min_value=1.01, value=float(def_ms2), step=0.05)
        u25 = o4.number_input("Under 2.5", min_value=1.01, value=float(def_u25), step=0.05)
        o25 = o5.number_input("Over 2.5", min_value=1.01, value=float(def_o25), step=0.05)

        sample_size = st.slider("Similar Matches to Compare", min_value=5, max_value=180, value=180, step=5)
        st.form_submit_button("🔍 Analyze / Calculate Match", type="primary", use_container_width=True)

# ==========================================
# 5. AUTOMATIC MULTI-SOURCE & STANDINGS ENGINE
# ==========================================
is_openfootball_only = selected_league in OPENFOOTBALL_LEAGUES
of_league_matches = []
selected_league_rows = []
active_source_log = []

if selected_live:
    active_source_log.append(f"Live Fixture: **{selected_live['source']}**")

if is_openfootball_only:
    of_league_matches = fetch_openfootball_scores(league_val)
    current_season_matches = of_league_matches
    active_source_log.append(f"League Results: **OpenFootball** ({len(of_league_matches)} matches)")
else:
    selected_league_rows = fetch_odds_league(selected_league, league_val)
    current_season_matches = get_current_season_matches(selected_league_rows, selected_league in EURO_LEAGUES)
    if selected_league_rows:
        active_source_log.append(f"Primary Odds History: **Football-Data.co.uk ({selected_league})** ({len(selected_league_rows)} matches)")

if search_scope == "Global Pool (All Odds Leagues)" or selected_live is not None or len(selected_league_rows) < sample_size:
    all_rows = load_global_odds_pool()
    if len(selected_league_rows) < sample_size:
        active_source_log.append(f"Auto-Fallback: **Global Multi-League Odds Pool** ({len(all_rows):,} matches)")
    else:
        active_source_log.append(f"Pool: **Global Multi-League Odds Pool** ({len(all_rows):,} matches)")
else:
    all_rows = selected_league_rows

st.caption(" • ".join(active_source_log))

# Build Current-Season Standings & Home/Away PPG Splits
standings_data = build_league_standings(current_season_matches)
if standings_data:
    home_row = next((s for s in standings_data if s["Team"].lower() in home_team.lower() or home_team.lower() in s["Team"].lower()), None)
    away_row = next((s for s in standings_data if s["Team"].lower() in away_team.lower() or away_team.lower() in s["Team"].lower()), None)

    if home_row and away_row:
        st.markdown(f"#### 📋 Current Season Table, Form & Venue PPG ({selected_league})")
        fc1, fc2 = st.columns(2)
        fc1.info(
            f"**#{home_row['Pos']} {home_row['Team']}** (Overall: **{home_row['PPG']} PPG**)  \n"
            f"🏠 **Home PPG:** **{home_row['Home PPG']}** (W-D-L: `{home_row['Home W-D-L']}`)  \n"
            f"Pts: **{home_row['Pts']}** ({home_row['P']} GP) • Last 5: `{home_row['Last 5']}`"
        )
        fc2.info(
            f"**#{away_row['Pos']} {away_row['Team']}** (Overall: **{away_row['PPG']} PPG**)  \n"
            f"✈️ **Away PPG:** **{away_row['Away PPG']}** (W-D-L: `{away_row['Away W-D-L']}`)  \n"
            f"Pts: **{away_row['Pts']}** ({away_row['P']} GP) • Last 5: `{away_row['Last 5']}`"
        )

    with st.expander(f"🏆 Full League Standings, Home/Away PPG & Form — {selected_league}", expanded=False):
        st.dataframe(standings_data, use_container_width=True, hide_index=True)

# Head-to-Head (H2H) Section
h2h_source = of_league_matches if is_openfootball_only else selected_league_rows
h2h_matches = find_h2h_matches(h2h_source, home_team, away_team)
if h2h_matches:
    with st.expander(f"🤝 Head-to-Head History: {home_team} vs {away_team} ({len(h2h_matches)} meetings)", expanded=True):
        st.dataframe(h2h_matches, use_container_width=True, hide_index=True)

# Similar Odds Calculation & Table
target_odds = {"ms1": ms1, "ms0": ms0, "ms2": ms2, "u25": u25, "o25": o25}
history = find_similar_matches(all_rows, target_odds, limit=sample_size)
stats = calculate_stats(history, target_odds)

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
        "1X2": r["res_1x2"],
        "BTTS": r["res_btts"],
        "O/U 2.5": r["res_25"],
        "O/U 3.5": r["res_35"],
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
    "1X2": "-",
    "BTTS": "-",
    "O/U 2.5": "-",
    "O/U 3.5": "-",
})

st.dataframe(table_data, use_container_width=True, hide_index=True)

csv_bytes = convert_rows_to_csv(table_data).encode("utf-8")
st.download_button(
    label=f"📥 Download {stats['total']} Matched Games (CSV)",
    data=csv_bytes,
    file_name=f"{home_team}_vs_{away_team}_odds_analysis.csv".replace(" ", "_"),
    mime="text/csv",
)

# Match Header & 1X2 Win Probabilities
st.subheader(f"⚽ {home_team.upper()} vs {away_team.upper()}")
st.write(
    f"Analyzed **{len(all_rows):,}** historical matches. Showing the **{stats['total']}** closest historical matches by opening odds:"
)

st.markdown("#### 🏆 Match Result (1X2) Winning Percentages")
m1, m2, m3 = st.columns(3)
m1.metric(
    label=f"1 ({home_team})",
    value=f"{stats['w1'][3]}% Combined",
    delta=f"Hist: {stats['w1'][1]}% ({stats['w1'][0]}/{stats['total']}) | Odds: {stats['w1'][2]}%",
    delta_color="off"
)
m2.metric(
    label="X (Draw)",
    value=f"{stats['wx'][3]}% Combined",
    delta=f"Hist: {stats['wx'][1]}% ({stats['wx'][0]}/{stats['total']}) | Odds: {stats['wx'][2]}%",
    delta_color="off"
)
m3.metric(
    label=f"2 ({away_team})",
    value=f"{stats['w2'][3]}% Combined",
    delta=f"Hist: {stats['w2'][1]}% ({stats['w2'][0]}/{stats['total']}) | Odds: {stats['w2'][2]}%",
    delta_color="off"
)

# Goal Lines & BTTS Breakdown
st.markdown("#### 🥅 Goals & BTTS Breakdown")
btts_no_hits = stats["total"] - stats["btts"][0]
btts_no_pct = 100 - stats["btts"][1]

st.markdown(f"""
- 📊 **Over 2.5 Goals:** {stats['o25'][0]}/{stats['total']} ({stats['o25'][1]}%)
- 📊 **Over 3.5 Goals:** {stats['o35'][0]}/{stats['total']} ({stats['o35'][1]}%)
- 📊 **Over 4.5 Goals:** {stats['o45'][0]}/{stats['total']} ({stats['o45'][1]}%)
- 🤝 **Both Teams to Score (BTTS):** Yes {stats['btts'][0]}/{stats['total']} ({stats['btts'][1]}%) | No {btts_no_hits}/{stats['total']} ({btts_no_pct}%)
- 📌 **Goal average:** {stats['avg']:.2f}
""")

# Dynamic Selection Summary
best_1x2_label, best_1x2_pct = max(
    [(f"1 ({home_team} Win)", stats["w1"][3]), ("X (Draw)", stats["wx"][3]), (f"2 ({away_team} Win)", stats["w2"][3])],
    key=lambda x: x[1]
)
o25_pct = stats["o25"][1]
goal_pick = "Over 2.5 Goals" if o25_pct >= 60 else "Under 2.5 Goals"
btts_pick = f"BTTS: Yes ({stats['btts'][1]}%)" if stats["btts"][1] >= 55 else f"BTTS: No ({btts_no_pct}%)"

st.success(
    f"**Top 1X2 Lean:** {best_1x2_label} ({best_1x2_pct}% combined probability)  \n"
    f"**Top Goal Line Lean:** {goal_pick} ({o25_pct}% Over 2.5 rate) • **{btts_pick}**"
)

st.divider()
st.caption(
    "**Integrated Sources:** "
    "[ESPN League Scoreboard APIs](https://espn.com) • "
    "[The Odds API](https://the-odds-api.com) • "
    "[Oddstake Tips](https://oddstake.com) • "
    "[Mackolik İddaa Programı](https://mackolik.com) • "
    "[Football-Data.co.uk](https://football-data.co.uk) • "
    "[OpenFootball](https://github.com)"
)
