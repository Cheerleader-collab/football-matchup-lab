import csv
import io
import json
import os
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime
import streamlit as st

st.set_page_config(page_title="Analysis Room | Match Analysis & Source Citations", page_icon="⚽", layout="centered")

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

LEAGUE_TO_ESPN_SLUG = {
    "England - Premier League (E0)": "eng.1",
    "England - Championship (E1)": "eng.2",
    "England - League One (E2)": "eng.3",
    "England - League Two (E3)": "eng.4",
    "Scotland - Premiership (SC0)": "sco.1",
    "Scotland - Championship (SC1)": "sco.2",
    "Spain - La Liga (SP1)": "esp.1",
    "Spain - Segunda División (SP2)": "esp.2",
    "Italy - Serie A (I1)": "ita.1",
    "Italy - Serie B (I2)": "ita.2",
    "Germany - Bundesliga (D1)": "ger.1",
    "Germany - 2. Bundesliga (D2)": "ger.2",
    "France - Ligue 1 (F1)": "fra.1",
    "France - Ligue 2 (F2)": "fra.2",
    "Turkey - Süper Lig (T1)": "tur.1",
    "Netherlands - Eredivisie (N1)": "ned.1",
    "Belgium - Pro League (B1)": "bel.1",
    "Portugal - Primeira Liga (P1)": "por.1",
    "Greece - Super League (G1)": "gre.1",
    "Russia - Premier League": "rus.1",
    "Japan - J1 League": "jpn.1",
    "China - Super League": "chn.1",
    "Austria - Bundesliga": "aut.1",
    "Denmark - Superliga": "den.1",
    "Switzerland - Super League": "sui.1",
    "Poland - Ekstraklasa": "pol.1",
    "Romania - Liga 1": "rou.1",
    "Norway - Eliteserien": "nor.1",
    "Sweden - Allsvenskan": "swe.1",
    "USA - MLS": "usa.1",
    "Brazil - Serie A": "bra.1",
    "Argentina - Primera División": "arg.1",
    "Australia - A-League": "aus.1",
    "Saudi Arabia - Pro League": "ksa.1",
    "Israel - Premier League": "isr.1",
}

LIVE_ENDPOINTS = {
    "espn_base": "https://espn.com",
    "the_odds_api": "https://the-odds-api.com",
    "the_odds_api_key": os.getenv("THE_ODDS_API_KEY", ""),
}

FALLBACK_HISTORY = [
    {"home": "Rushden & D", "away": "Barnet", "league": "Fallback Sample", "ms1": 2.51, "ms0": 3.26, "ms2": 2.22, "u25": 1.72, "o25": 1.66, "ht": "0-0", "ft": "1-2"},
    {"home": "Cheltenham", "away": "Barnet", "league": "Fallback Sample", "ms1": 2.56, "ms0": 3.25, "ms2": 2.12, "u25": 1.76, "o25": 2.01, "ht": "2-1", "ft": "3-1"},
    {"home": "Barrow", "away": "Barnet", "league": "Fallback Sample", "ms1": 3.75, "ms0": 3.41, "ms2": 1.63, "u25": 1.75, "o25": 1.64, "ht": "1-0", "ft": "2-2"},
    {"home": "Walsall", "away": "Barnet", "league": "Fallback Sample", "ms1": 3.09, "ms0": 3.20, "ms2": 2.26, "u25": 1.66, "o25": 2.10, "ht": "0-1", "ft": "1-3"},
    {"home": "Rochdale", "away": "Barnet", "league": "Fallback Sample", "ms1": 3.31, "ms0": 3.76, "ms2": 1.81, "u25": 2.30, "o25": 1.38, "ht": "1-1", "ft": "3-1"},
]

# ==========================================
# 2. CACHED DATA & DATE-SPECIFIC FETCHERS
# ==========================================
@st.cache_data(ttl=900)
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

def _fetch_espn_by_slug_and_date(slug, date_yyyymmdd, mapped_league):
    items = []
    url = f"{LIVE_ENDPOINTS['espn_base']}/{slug}/scoreboard?dates={date_yyyymmdd}"
    try:
        data = json.loads(fetch_url_text(url, timeout=6))
        league_title = data.get("leagues", [{}])[0].get("name", mapped_league)
        for ev in data.get("events", []):
            comp = ev.get("competitions", [{}])[0]
            competitors = comp.get("competitors", [])
            if len(competitors) < 2:
                continue
            home_obj = next((c for c in competitors if c.get("homeAway") == "home"), competitors[0])
            away_obj = next((c for c in competitors if c.get("homeAway") == "away"), competitors[1])
            home = home_obj.get("team", {}).get("displayName", "Home")
            away = away_obj.get("team", {}).get("displayName", "Away")

            status_detail = ev.get("status", {}).get("type", {}).get("shortDetail", "")
            raw_date = ev.get("date", "")
            time_str = raw_date.split("T")[1][:5] + " UTC" if "T" in raw_date else ""

            ms1, ms0, ms2, u25, o25 = 2.40, 3.30, 2.85, 1.85, 1.85
            has_live_odds = False
            odds_provider = "ESPN Schedule"
            odds_list = comp.get("odds", [])
            if odds_list:
                o = odds_list[0]
                provider_name = o.get("provider", {}).get("name", "ESPN Odds")
                h_ml = _american_to_decimal(o.get("homeTeamOdds", {}).get("moneyLine"))
                a_ml = _american_to_decimal(o.get("awayTeamOdds", {}).get("moneyLine"))
                d_ml = _american_to_decimal(o.get("drawOdds", {}).get("moneyLine"))
                if h_ml and a_ml:
                    has_live_odds = True
                    odds_provider = f"ESPN Scoreboard API ({provider_name})"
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

            tag = f"1: {ms1:.2f} | X: {ms0:.2f} | 2: {ms2:.2f}" if has_live_odds else (status_detail or time_str)
            items.append({
                "time": time_str or status_detail or "-",
                "league_title": league_title,
                "label": f"{home} vs {away} ({time_str} • {tag})" if time_str else f"{home} vs {away} ({tag})",
                "full_label": f"[{league_title}] {home} vs {away} ({tag})",
                "source": f"ESPN Scoreboard API (`{slug}`)",
                "source_url": url,
                "odds_provider": odds_provider,
                "mapped_league": mapped_league,
                "has_live_odds": has_live_odds,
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

@st.cache_data(ttl=900)
def fetch_matches_for_league_and_date(selected_league, date_yyyymmdd):
    slug = LEAGUE_TO_ESPN_SLUG.get(selected_league)
    if slug:
        return _fetch_espn_by_slug_and_date(slug, date_yyyymmdd, selected_league)
    return []

@st.cache_data(ttl=900)
def fetch_all_leagues_matches_for_date(date_yyyymmdd):
    fixtures = []
    seen = set()
    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = {
            executor.submit(_fetch_espn_by_slug_and_date, slug, date_yyyymmdd, lg_name): lg_name
            for lg_name, slug in LEAGUE_TO_ESPN_SLUG.items()
        }
        for fut in as_completed(futures):
            for item in fut.result():
                key = (item["home"].lower(), item["away"].lower())
                if key not in seen:
                    seen.add(key)
                    fixtures.append(item)
    fixtures.sort(key=lambda x: x["full_label"])
    return fixtures

def _parse_csv_rows(text, league_label, season_tag, source_url):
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
                "source_url": source_url,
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
                rows.extend(_parse_csv_rows(fetch_url_text(url), league_label, s, url))
            except Exception:
                continue
    else:
        url = f"https://football-data.co.uk{code}.csv"
        try:
            rows.extend(_parse_csv_rows(fetch_url_text(url), league_label, "latest", url))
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
                    "source_url": txt_url,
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
# 3. STANDINGS (VENUE PPG & GF/GA), H2H & ODDS
# ==========================================
def build_league_standings(season_matches):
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
                    "HP": 0, "HW": 0, "HD": 0, "HL": 0, "HPts": 0, "HGF": 0, "HGA": 0,
                    "AP": 0, "AW": 0, "AD": 0, "AL": 0, "APts": 0, "AGF": 0, "AGA": 0,
                    "form_list": [],
                }

        table[h]["P"] += 1
        table[a]["P"] += 1
        table[h]["HP"] += 1
        table[a]["AP"] += 1

        table[h]["GF"] += hg
        table[h]["GA"] += ag
        table[h]["HGF"] += hg
        table[h]["HGA"] += ag

        table[a]["GF"] += ag
        table[a]["GA"] += hg
        table[a]["AGF"] += ag
        table[a]["AGA"] += hg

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

        h_gfg = row["HGF"] / row["HP"] if row["HP"] > 0 else 0.0
        h_gag = row["HGA"] / row["HP"] if row["HP"] > 0 else 0.0
        a_gfg = row["AGF"] / row["AP"] if row["AP"] > 0 else 0.0
        a_gag = row["AGA"] / row["AP"] if row["AP"] > 0 else 0.0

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
            "Home GF/G": f"{h_gfg:.2f}",
            "Home GA/G": f"{h_gag:.2f}",
            "Away PPG": f"{a_ppg:.2f}",
            "Away GF/G": f"{a_gfg:.2f}",
            "Away GA/G": f"{a_gag:.2f}",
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

def build_batch_slate_summary(day_matches, global_pool, sample_size=180):
    batch_rows = []
    for fx in day_matches:
        t_odds = {
            "ms1": fx["ms1"],
            "ms0": fx["ms0"],
            "ms2": fx["ms2"],
            "u25": fx["u25"],
            "o25": fx["o25"],
        }
        hist = find_similar_matches(global_pool, t_odds, limit=sample_size)
        st_res = calculate_stats(hist, t_odds)

        best_1x2_lbl, best_1x2_pct = max(
            [("1", st_res["w1"][3]), ("X", st_res["wx"][3]), ("2", st_res["w2"][3])],
            key=lambda x: x[1]
        )
        o25_pct = st_res["o25"][1]
        btts_pct = st_res["btts"][1]
        goal_lean = "Over 2.5" if o25_pct >= 60 else "Under 2.5"

        batch_rows.append({
            "Time": fx["time"],
            "League": fx["league_title"],
            "Fixture": f"{fx['home']} vs {fx['away']}",
            "Odds (1/X/2)": f"{fx['ms1']:.2f} / {fx['ms0']:.2f} / {fx['ms2']:.2f}" if fx["has_live_odds"] else "Default",
            "1 %": f"{st_res['w1'][3]}%",
            "X %": f"{st_res['wx'][3]}%",
            "2 %": f"{st_res['w2'][3]}%",
            "O 2.5 %": f"{o25_pct}%",
            "BTTS %": f"{btts_pct}%",
            "Avg Goals": f"{st_res['avg']:.2f}",
            "Top Lean": f"1X2: {best_1x2_lbl} ({best_1x2_pct}%) • {goal_lean}",
            "Sources Used": f"{fx['source']} + Football-Data.co.uk ({st_res['total']} matches)",
            "_sort_score": max(best_1x2_pct, o25_pct),
        })

    batch_rows.sort(key=lambda x: x["_sort_score"], reverse=True)
    for r in batch_rows:
        del r["_sort_score"]
    return batch_rows

def convert_rows_to_csv(table_rows):
    output = io.StringIO()
    if not table_rows:
        return ""
    writer = csv.DictWriter(output, fieldnames=list(table_rows[0].keys()))
    writer.writeheader()
    writer.writerows(table_rows)
    return output.getvalue()

# ==========================================
# 4. MAIN PAGE HEADER & DATE / LEAGUE CONTROLS
# ==========================================
st.title("⚽ Analysis Room")
st.caption(f"Multi-Source Match Analysis & Citation Engine • Last Updated: {datetime.now().strftime('%d %b %Y, %H:%M')}")

with st.container(border=True):
    st.subheader("1. Select Match Date & League")

    d_col1, d_col2, d_col3 = st.columns([1.2, 2, 1.3])
    selected_date = d_col1.date_input("Match Date", value=date.today())
    date_str = selected_date.strftime("%Y%m%d")
    formatted_date_display = selected_date.strftime("%d %b %Y")

    league_options = ["🌐 All Leagues on Selected Date"] + list(ALL_LEAGUES.keys())
    league_choice = d_col2.selectbox("League", league_options, index=0)

    search_scope = d_col3.selectbox(
        "Odds Pool",
        ["Auto (League -> Global)", "Global Pool (All Leagues)"],
        index=0
    )

    if league_choice == "🌐 All Leagues on Selected Date":
        day_matches = fetch_all_leagues_matches_for_date(date_str)
        match_labels = [m["full_label"] for m in day_matches]
    else:
        day_matches = fetch_matches_for_league_and_date(league_choice, date_str)
        match_labels = [m["label"] for m in day_matches]

    st.subheader(f"2. Select Fixture ({formatted_date_display})")

    selected_fixture = None
    if day_matches:
        selection_options = match_labels + ["✍️ Custom / Manual Team Selection"]
        chosen_match_label = st.selectbox(
            f"Available Matches on {formatted_date_display} ({len(day_matches)} found)",
            selection_options,
            index=0
        )
        if chosen_match_label != "✍️ Custom / Manual Team Selection":
            idx = match_labels.index(chosen_match_label)
            selected_fixture = day_matches[idx]
    else:
        st.info(f"No scheduled fixtures listed for **{league_choice}** on **{formatted_date_display}**. Pick any teams manually below.")

    if selected_fixture and selected_fixture.get("mapped_league") in ALL_LEAGUES:
        active_league = selected_fixture["mapped_league"]
    elif league_choice in ALL_LEAGUES:
        active_league = league_choice
    else:
        active_league = "England - Premier League (E0)"

    league_val = ALL_LEAGUES[active_league]
    league_teams = extract_league_teams(active_league, league_val)

    if selected_fixture:
        for t in (selected_fixture["home"], selected_fixture["away"]):
            if t not in league_teams:
                league_teams = [t] + league_teams
        home_idx = league_teams.index(selected_fixture["home"])
        away_idx = league_teams.index(selected_fixture["away"])
        def_ms1, def_ms0, def_ms2 = selected_fixture["ms1"], selected_fixture["ms0"], selected_fixture["ms2"]
        def_u25, def_o25 = selected_fixture["u25"], selected_fixture["o25"]
    else:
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
# 5. DATA RESOLUTION & CITATION TRACKING
# ==========================================
is_openfootball_only = active_league in OPENFOOTBALL_LEAGUES
of_league_matches = []
selected_league_rows = []

if is_openfootball_only:
    of_league_matches = fetch_openfootball_scores(league_val)
    current_season_matches = of_league_matches
    standings_source_citation = f"[OpenFootball (`{active_league}`)]({league_val}) — {len(current_season_matches)} current-season matches"
else:
    selected_league_rows = fetch_odds_league(active_league, league_val)
    current_season_matches = get_current_season_matches(selected_league_rows, active_league in EURO_LEAGUES)
    sample_url = current_season_matches[0]["source_url"] if current_season_matches else "https://football-data.co.uk"
    standings_source_citation = f"[Football-Data.co.uk (`{active_league}`)]({sample_url}) — {len(current_season_matches)} current-season matches"

global_pool = load_global_odds_pool()

if search_scope == "Global Pool (All Leagues)" or len(selected_league_rows) < sample_size:
    all_rows = global_pool
    pool_source_citation = (
        f"[Football-Data.co.uk Global Multi-League Pool](https://football-data.co.uk) "
        f"({len(all_rows):,} historical matches across {len(EURO_LEAGUES) + len(EXTRA_ODDS_LEAGUES)} leagues, 2020–2027)"
    )
else:
    all_rows = selected_league_rows
    pool_source_citation = (
        f"[Football-Data.co.uk (`{active_league}`)](https://football-data.co.uk) "
        f"({len(all_rows):,} historical matches across 7 seasons)"
    )

if selected_fixture:
    if selected_fixture["has_live_odds"]:
        odds_source_citation = (
            f"[{selected_fixture['source']}]({selected_fixture['source_url']}) — "
            f"Live market odds via **{selected_fixture['odds_provider']}** (`1: {ms1:.2f} | X: {ms0:.2f} | 2: {ms2:.2f}`)"
        )
    else:
        odds_source_citation = (
            f"[{selected_fixture['source']}]({selected_fixture['source_url']}) for fixture schedule + "
            f"**Manual Odds Input** (`1: {ms1:.2f} | X: {ms0:.2f} | 2: {ms2:.2f}`)"
        )
else:
    odds_source_citation = f"**Manual Fixture & Odds Input** (`1: {ms1:.2f} | X: {ms0:.2f} | 2: {ms2:.2f}`)"

# Calculate H2H, Standings & Similar-Odds Stats
standings_data = build_league_standings(current_season_matches)
h2h_source = of_league_matches if is_openfootball_only else selected_league_rows
h2h_matches = find_h2h_matches(h2h_source, home_team, away_team)
h2h_source_citation = (
    f"{'OpenFootball' if is_openfootball_only else 'Football-Data.co.uk'} (`{active_league}`) — "
    f"**{len(h2h_matches)}** past head-to-head meetings found"
)

target_odds = {"ms1": ms1, "ms0": ms0, "ms2": ms2, "u25": u25, "o25": o25}
history = find_similar_matches(all_rows, target_odds, limit=sample_size)
stats = calculate_stats(history, target_odds)

# Count distinct leagues represented in the matched sample
matched_leagues_used = sorted({r.get("league", active_league) for r in history})

# ==========================================
# 6. TABBED OUTPUT (MATCH ANALYSIS / BATCH / STANDINGS)
# ==========================================
tab_analysis, tab_batch, tab_standings = st.tabs([
    f"🔍 Match Analysis ({home_team} vs {away_team})",
    f"⚡ Daily Batch Slate ({len(day_matches)})",
    f"🏆 League Standings & Form ({active_league})"
])

# ------------------------------------------
# TAB 1: MATCH ANALYSIS & SOURCE CITATIONS
# ------------------------------------------
with tab_analysis:
    st.subheader(f"⚽ {home_team.upper()} vs {away_team.upper()} ({formatted_date_display})")

    # Per-Match Source Citations Card
    with st.container(border=True):
        st.markdown("#### 📚 Sources Cited for This Match Analysis")
        st.markdown(f"""
- **Fixture & Opening Odds:** {odds_source_citation}
- **Standings & Venue Form:** {standings_source_citation}
- **Head-to-Head (H2H) History:** {h2h_source_citation}
- **Similar-Odds Historical Model ({stats['total']} matches):** {pool_source_citation}
- **Matched Sample Leagues ({len(matched_leagues_used)}):** {', '.join(matched_leagues_used[:8])}{'...' if len(matched_leagues_used) > 8 else ''}
        """)

    # Venue PPG & Goal Splits Comparison
    if standings_data:
        home_row = next((s for s in standings_data if s["Team"].lower() in home_team.lower() or home_team.lower() in s["Team"].lower()), None)
        away_row = next((s for s in standings_data if s["Team"].lower() in away_team.lower() or away_team.lower() in s["Team"].lower()), None)

        if home_row and away_row:
            st.markdown(f"#### 📋 Current Season Form, Venue PPG & Goal Splits")
            fc1, fc2 = st.columns(2)
            fc1.info(
                f"**#{home_row['Pos']} {home_row['Team']}** (Overall: **{home_row['PPG']} PPG**)  \n"
                f"🏠 **Home PPG:** **{home_row['Home PPG']}** | Goals: **{home_row['Home GF/G']}** scored / **{home_row['Home GA/G']}** conceded per game  \n"
                f"Pts: **{home_row['Pts']}** ({home_row['P']} GP) • Last 5: `{home_row['Last 5']}`"
            )
            fc2.info(
                f"**#{away_row['Pos']} {away_row['Team']}** (Overall: **{away_row['PPG']} PPG**)  \n"
                f"✈️ **Away PPG:** **{away_row['Away PPG']}** | Goals: **{away_row['Away GF/G']}** scored / **{away_row['Away GA/G']}** conceded per game  \n"
                f"Pts: **{away_row['Pts']}** ({away_row['P']} GP) • Last 5: `{away_row['Last 5']}`"
            )

    # Head-to-Head (H2H) Section
    if h2h_matches:
        with st.expander(f"🤝 Head-to-Head History: {home_team} vs {away_team} ({len(h2h_matches)} meetings)", expanded=True):
            st.dataframe(h2h_matches, use_container_width=True, hide_index=True)

    # 1X2 Winning Percentages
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

    # Goals & BTTS Breakdown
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

    # Similar Historical Matches Table
    st.markdown(f"#### 📊 {stats['total']} Closest Historical Matches by Opening Odds")
    table_data = []
    for idx, r in enumerate(stats["rows"], 1):
        table_data.append({
            "#": idx,
            "League": r.get("league", "-"),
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
        "League": active_league,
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
        label=f"📥 Download {stats['total']} Matched Games for {home_team} vs {away_team} (CSV)",
        data=csv_bytes,
        file_name=f"{date_str}_{home_team}_vs_{away_team}_analysis.csv".replace(" ", "_"),
        mime="text/csv",
        key="match_download"
    )

# ------------------------------------------
# TAB 2: DAILY BATCH SLATE
# ------------------------------------------
with tab_batch:
    st.subheader(f"⚡ All Matches on {formatted_date_display} (Ranked by Probability)")
    if day_matches:
        st.caption(f"Sources: ESPN League Scoreboard APIs (`{date_str}`) + Football-Data.co.uk Historical Pool ({len(global_pool):,} matches)")
        batch_table = build_batch_slate_summary(day_matches, global_pool, sample_size=sample_size)
        st.dataframe(batch_table, use_container_width=True, hide_index=True)
        batch_csv = convert_rows_to_csv(batch_table).encode("utf-8")
        st.download_button(
            label=f"📥 Download Full {formatted_date_display} Slate Summary (CSV)",
            data=batch_csv,
            file_name=f"batch_slate_{date_str}.csv",
            mime="text/csv",
            key="batch_download"
        )
    else:
        st.info(f"No scheduled fixtures found for **{league_choice}** on **{formatted_date_display}**. Try selecting **🌐 All Leagues on Selected Date** or another date.")

# ------------------------------------------
# TAB 3: LEAGUE STANDINGS & VENUE FORM
# ------------------------------------------
with tab_standings:
    st.subheader(f"🏆 Current Season Standings, Venue PPG & Goal Splits — {active_league}")
    st.caption(f"Source Cited: {standings_source_citation}")
    if standings_data:
        st.dataframe(standings_data, use_container_width=True, hide_index=True)
    else:
        st.info("No current-season match results available to generate standings for this league.")

st.divider()
st.caption(
    "**All Integrated Data Sources:** "
    "[ESPN League Scoreboard APIs](https://sportsapis.dev) • "
    "[The Odds API](https://the-odds-api.com) • "
    "[Football-Data.co.uk](https://football-data.co.uk) • "
    "[OpenFootball](https://github.com)"
)
