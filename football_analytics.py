import csv
import io
import json
import math
import os
import re
import random
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlencode, urlunparse
from xml.sax.saxutils import escape as xml_escape

import streamlit as st
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

APP_BUILD_ID = "MODEL-CAL-20270101-R7-H2H"

st.set_page_config(page_title="Analysis Room | Global Match Analytics", page_icon="⚽", layout="centered")

# ==========================================
# 1. ENDPOINT ROOTS & GLOBAL LEAGUES
# ==========================================
ESPN_BASE = "https://site.api.espn.com/apis/site/v2/sports/soccer"
FDUK_BASE = "https://www.football-data.co.uk"
MACKOLIK_BASE = "https://arsiv.mackolik.com/Program/Program.aspx?st=1"
MACKOLIK_LIVE_DATA = "https://goapi.mackolik.com/livedata"
MACKOLIK_MATCH_URL = "https://arsiv.mackolik.com/Match/Default.aspx?id={}"
SOCCERSTATS_BASE = "https://www.soccerstats.com"
SOFASCORE_BASE = "https://www.sofascore.com/api/v1"
TRANSFERMARKT_BASE = "https://www.transfermarkt.com"

SEASONS = ["2627", "2526", "2425", "2324", "2223"]
# Older seasons are fetched only when recent head-to-head history is insufficient.
# Keeping this separate avoids silently expanding the live-form/backtest training window.
H2H_ARCHIVE_SEASONS = ["2122", "2021", "1920", "1819", "1718"]

# Format: "Display Name": ("espn_slug", "fduk_code_or_None", "source_type", "soccerstats_code_or_None")
LEAGUES = {
    "England - Premier League": ("eng.1", "E0", "euro", "england"),
    "England - Championship": ("eng.2", "E1", "euro", "england2"),
    "England - League One": ("eng.3", "E2", "euro", "england3"),
    "England - League Two": ("eng.4", "E3", "euro", "england4"),
    "England - National League": ("eng.5", "EC", "euro", "england5"),
    "Scotland - Premiership": ("sco.1", "SC0", "euro", "scotland"),
    "Scotland - Championship": ("sco.2", "SC1", "euro", "scotland2"),
    "Scotland - League One": ("sco.3", "SC2", "euro", "scotland3"),
    "Scotland - League Two": ("sco.4", "SC3", "euro", "scotland4"),
    "Spain - La Liga": ("esp.1", "SP1", "euro", "spain"),
    "Spain - Segunda Division": ("esp.2", "SP2", "euro", "spain2"),
    "Italy - Serie A": ("ita.1", "I1", "euro", "italy"),
    "Italy - Serie B": ("ita.2", "I2", "euro", "italy2"),
    "Germany - Bundesliga": ("ger.1", "D1", "euro", "germany"),
    "Germany - 2. Bundesliga": ("ger.2", "D2", "euro", "germany2"),
    "France - Ligue 1": ("fra.1", "F1", "euro", "france"),
    "France - Ligue 2": ("fra.2", "F2", "euro", "france2"),
    "Netherlands - Eredivisie": ("ned.1", "N1", "euro", "netherlands"),
    "Netherlands - Eerste Divisie": ("ned.2", None, "espn", "netherlands2"),
    "Portugal - Primeira Liga": ("por.1", "P1", "euro", "portugal"),
    "Portugal - Liga Portugal 2": ("por.2", None, "espn", "portugal2"),
    "Belgium - Pro League": ("bel.1", "B1", "euro", "belgium"),
    "Belgium - Challenger Pro League": ("bel.2", None, "espn", "belgium2"),
    "Turkey - Super Lig": ("tur.1", "T1", "euro", "turkey"),
    "Turkey - 1. Lig": ("tur.2", None, "espn", "turkey2"),
    "Greece - Super League": ("gre.1", "G1", "euro", "greece"),
    "Greece - Super League 2": ("gre.2", None, "espn", None),
    "Austria - Bundesliga": ("aut.1", "AUT", "extra", "austria"),
    "Austria - 2. Liga": ("aut.2", None, "espn", "austria2"),
    "Switzerland - Super League": ("sui.1", "SWZ", "extra", "switzerland"),
    "Switzerland - Challenge League": ("sui.2", None, "espn", "switzerland2"),
    "Denmark - Superliga": ("den.1", "DNK", "extra", "denmark"),
    "Denmark - 1st Division": ("den.2", None, "espn", "denmark2"),
    "Norway - Eliteserien": ("nor.1", "NOR", "extra", "norway"),
    "Norway - 1. Divisjon": ("nor.2", None, "espn", "norway2"),
    "Sweden - Allsvenskan": ("swe.1", "SWE", "extra", "sweden"),
    "Sweden - Superettan": ("swe.2", None, "espn", "sweden2"),
    "Poland - Ekstraklasa": ("pol.1", "POL", "extra", "poland"),
    "Poland - I Liga": ("pol.2", None, "espn", "poland2"),
    "Romania - Liga 1": ("rou.1", "ROU", "extra", "romania"),
    "Romania - Liga 2": ("rou.2", None, "espn", None),
    "Russia - Premier League": ("rus.1", "RUS", "extra", "russia"),
    "Russia - First League": ("rus.2", None, "espn", None),
    "Japan - J1 League": ("jpn.1", "JPN", "extra", "japan"),
    "Japan - J2 League": ("jpn.2", None, "espn", "japan2"),
    "South Korea - K League 1": ("kor.1", None, "espn", "southkorea"),
    "South Korea - K League 2": ("kor.2", None, "espn", "southkorea2"),
    "China - Super League": ("chn.1", "CHN", "extra", "china"),
    "China - League One": ("chn.2", None, "espn", None),
    "Saudi Arabia - Pro League": ("ksa.1", None, "espn", "saudiarabia"),
    "Saudi Arabia - First Division": ("ksa.2", None, "espn", None),
    "Australia - A-League Men": ("aus.1", None, "espn", "australia"),
    "USA - MLS": ("usa.1", "USA", "extra", "usa"),
    "USA - USL Championship": ("usa.2", None, "espn", "usa2"),
    "Mexico - Liga MX": ("mex.1", "MEX", "extra", "mexico"),
    "Mexico - Liga de Expansion MX": ("mex.2", None, "espn", None),
    "Brazil - Serie A": ("bra.1", "BRA", "extra", "brazil"),
    "Brazil - Serie B": ("bra.2", None, "espn", "brazil2"),
    "Argentina - Liga Profesional": ("arg.1", "ARG", "extra", "argentina"),
    "Argentina - Primera Nacional": ("arg.2", None, "espn", "argentina2"),
    "Colombia - Primera A": ("col.1", None, "espn", "colombia"),
    "Colombia - Primera B": ("col.2", None, "espn", None),
    "Chile - Primera Division": ("chi.1", None, "espn", "chile"),
    "Chile - Primera B": ("chi.2", None, "espn", None),
}

# No synthetic/example matches are used as historical evidence.


TEAM_ALIASES = {
    "man united": "manchester united", "man utd": "manchester united", "manchester utd": "manchester united",
    "man city": "manchester city", "nottm forest": "nottingham forest",
    "sheff utd": "sheffield united", "sheffield utd": "sheffield united",
    "sheff wed": "sheffield wednesday", "sheffield wed": "sheffield wednesday", "wolves": "wolverhampton wanderers",
    "spurs": "tottenham hotspur", "newcastle": "newcastle united", "west ham": "west ham united",
    "brighton": "brighton and hove albion", "leicester": "leicester city", "leeds": "leeds united",
    "qpr": "queens park rangers", "west brom": "west bromwich albion", "preston": "preston north end",
    "newcastle utd": "newcastle united", "norwich": "norwich city", "ipswich": "ipswich town",
    "cardiff": "cardiff city", "stoke": "stoke city", "swansea": "swansea city",
    "blackburn": "blackburn rovers", "bolton": "bolton wanderers", "peterboro": "peterborough united",
    "derby": "derby county", "luton": "luton town", "hull": "hull city",
    "coventry": "coventry city", "charlton": "charlton athletic", "wycombe": "wycombe wanderers",
    "burton": "burton albion", "wigan": "wigan athletic", "crewe": "crewe alexandra",
    "shrewsbury": "shrewsbury town", "doncaster": "doncaster rovers", "exeter": "exeter city",
    "fleetwood": "fleetwood town", "carlisle": "carlisle united", "bristol city": "bristol city",
    "mk dons": "milton keynes dons", "afc wimbledon": "wimbledon", "bristol rvs": "bristol rovers",
    "hearts": "heart of midlothian", "hibs": "hibernian", "dundee utd": "dundee united",
    "ath madrid": "atletico madrid", "atletico de madrid": "atletico madrid",
    "ath bilbao": "athletic club", "athletic bilbao": "athletic club", "betis": "real betis",
    "sociedad": "real sociedad", "espanol": "espanyol", "vallecano": "rayo vallecano",
    "inter": "internazionale", "inter milan": "internazionale", "milan": "ac milan", "verona": "hellas verona",
    "bayern munich": "bayern munchen", "dortmund": "borussia dortmund", "mgladbach": "borussia monchengladbach",
    "leverkusen": "bayer leverkusen", "ein frankfurt": "eintracht frankfurt", "rb leipzig": "leipzig",
    "paris sg": "paris saint germain", "psg": "paris saint germain", "st etienne": "saint etienne",
    "sp lisbon": "sporting cp", "sporting lisbon": "sporting cp", "sporting": "sporting cp",
    "porto": "fc porto", "benfica": "sl benfica",
    "guimaraes": "vitoria guimaraes", "az alkmaar": "az", "psv eindhoven": "psv",
    "st gillis": "union saint gilloise", "union sg": "union saint gilloise",
    "bodo glimt": "bodoglimt", "fc copenhagen": "kobenhavn", "copenhagen": "kobenhavn",
    "malmo ff": "malmo", "djurgarden": "djurgardens", "atletico mg": "atletico mineiro",
    "athletico pr": "athletico paranaense", "vasco": "vasco da gama", "rb bragantino": "red bull bragantino",
}


def _norm_name(name: str) -> str:
    if not name:
        return ""
    char_map = {
        "ø": "o", "ö": "o", "ó": "o", "ò": "o", "ô": "o",
        "å": "a", "ä": "a", "á": "a", "à": "a", "â": "a",
        "ü": "u", "ú": "u", "ù": "u", "é": "e", "è": "e", "ê": "e",
        "í": "i", "ì": "i", "ñ": "n", "ç": "c", "ş": "s", "ğ": "g", "ı": "i",
    }
    low = name.lower()
    for k, v in char_map.items():
        low = low.replace(k, v)
    clean = re.sub(r"[^a-z0-9\s]", "", low).strip()
    clean = re.sub(r"\b(fc|cf|sc|ac|afc|fk|sk|sv|vfb|vfl|tsg|fsv|rc|rcd|cd|ud|sd|ca|ec|bk|if|ik|club)\b", "", clean)
    clean = re.sub(r"\s+", " ", clean).strip()
    return TEAM_ALIASES.get(clean, clean)


def _teams_equal(a: str, b: str) -> bool:
    """Compare normalized team identities exactly; never merge reserves/women's teams by substring."""
    na, nb = _norm_name(a), _norm_name(b)
    return bool(na and nb and na == nb)


def _ml_to_decimal(ml):
    try:
        val = float(str(ml).replace("+", "").strip())
        if val == 0 or not math.isfinite(val):
            return None
        decimal = 1.0 + (val / 100.0) if val > 0 else 1.0 + (100.0 / abs(val))
        return round(decimal, 2) if math.isfinite(decimal) and 1.01 <= decimal <= 100.0 else None
    except Exception:
        return None


def _parse_score(value):
    """Convert provider score values to integers when available."""
    try:
        if isinstance(value, dict):
            value = value.get("displayValue", value.get("value"))
        if value is None or str(value).strip() == "":
            return None
        return int(float(value))
    except (TypeError, ValueError):
        return None


def _match_is_completed(status_value):
    """Recognize completed/final match status labels from common providers."""
    if isinstance(status_value, dict):
        if status_value.get("completed") is True:
            return True
        status_value = " ".join(str(status_value.get(k, "")) for k in ("state", "type", "name", "description", "detail"))
    status_text = re.sub(r"[^a-z0-9]+", " ", str(status_value or "").strip().lower())
    if any(phrase in status_text for phrase in ("not finished", "not complete", "incomplete", "not final", "postponed", "cancelled", "abandoned")):
        return False
    return bool(re.search(r"(?:^| )(?:finished|complete|final|ft|full time|aet|after extra time|after penalties)(?:$| )", status_text))


def _match_is_in_progress(status_value):
    """Recognize live/in-play states so pre-match probabilities are not mislabelled."""
    if isinstance(status_value, dict):
        if status_value.get("completed") is True:
            return False
        status_value = " ".join(
            str(status_value.get(k, ""))
            for k in ("state", "type", "name", "description", "detail", "shortDetail")
        )
    status_text = re.sub(r"[^a-z0-9]+", " ", str(status_value or "").strip().lower())
    if any(term in status_text for term in ("postponed", "cancelled", "abandoned", "suspended")):
        return False
    live_terms = (
        "in progress", "inprogress", "live", "half time", "halftime",
        "1st half", "first half", "2nd half", "second half", "extra time",
        "penalty shootout", "shootout", "break time",
    )
    return any(term in status_text for term in live_terms)


def _actual_match_summary(home_goals, away_goals):
    """Return actual result labels for a completed football match."""
    if home_goals > away_goals:
        result = "HOME WIN"
    elif home_goals < away_goals:
        result = "AWAY WIN"
    else:
        result = "DRAW"
    total = home_goals + away_goals
    goal_result = "OVER 2.5 GOALS" if total >= 3 else "UNDER 2.5 GOALS"
    return result, goal_result, total

# ==========================================
# 2. MULTI-SOURCE FETCHERS & AUTOMATIC FALLBACKS
# ==========================================
@st.cache_data(ttl=900)
def fetch_url_content(url: str, timeout: int = 4) -> str:
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/125.0 Safari/537.36",
        "Accept": "application/json,text/plain,text/html,*/*",
        "Accept-Language": "en-US,en;q=0.9",
    }
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
    for enc in ("utf-8", "windows-1254", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="ignore")


@st.cache_data(ttl=900)
def check_primary_sources():
    """Check that the SofaScore scheduled-events endpoint returns a valid events array."""
    status = {"Sofascore": False}
    try:
        today_iso = datetime.now(timezone.utc).date().strftime("%Y-%m-%d")
        txt = fetch_url_content(f"{SOFASCORE_BASE}/sport/football/scheduled-events/{today_iso}", timeout=3)
        payload = json.loads(txt)
        status["Sofascore"] = isinstance(payload, dict) and isinstance(payload.get("events"), list)
    except Exception:
        status["Sofascore"] = False
    return status


@st.cache_data(ttl=900)
def fetch_sofascore_events(date_iso: str):
    """Fetch fixtures from SofaScore, retaining event IDs for a separate odds lookup."""
    events_map = {}
    try:
        url = f"{SOFASCORE_BASE}/sport/football/scheduled-events/{date_iso}"
        data = json.loads(fetch_url_content(url, timeout=5))
        for ev in data.get("events", []):
            h = ev.get("homeTeam", {}).get("name", "")
            a = ev.get("awayTeam", {}).get("name", "")
            if not (h and a):
                continue
            tournament = ev.get("tournament", {}).get("name", "")
            category = ev.get("tournament", {}).get("category", {}).get("name", "")
            unique = ev.get("tournament", {}).get("uniqueTournament", {}).get("name", "")
            raw_ts = ev.get("startTimestamp")
            kickoff = datetime.fromtimestamp(raw_ts, tz=timezone.utc).strftime("%H:%M UTC") if raw_ts else "Scheduled"
            status_obj = ev.get("status", {}) or {}
            home_score = _parse_score((ev.get("homeScore") or {}).get("current"))
            away_score = _parse_score((ev.get("awayScore") or {}).get("current"))
            completed = _match_is_completed(status_obj)
            events_map[(_norm_name(h), _norm_name(a))] = {
                "id": ev.get("id"), "home": h, "away": a,
                "tournament": unique or tournament, "category": category,
                "kickoff": kickoff, "status": status_obj.get("description", status_obj.get("type", "")),
                "completed": completed, "in_progress": _match_is_in_progress(status_obj),
                "home_score": home_score, "away_score": away_score,
            }
    except Exception:
        pass
    return events_map


def _sofascore_odds_for_event(event_id):
    """Return decimal 1X2 and O/U 2.5 prices when SofaScore exposes them."""
    if not event_id:
        return None
    urls = (
        f"{SOFASCORE_BASE}/event/{event_id}/odds/1",
        f"{SOFASCORE_BASE}/event/{event_id}/odds/1/all",
    )
    for url in urls:
        try:
            data = json.loads(fetch_url_content(url, timeout=4))
            markets = data.get("markets", [])
            for market in markets:
                market_name = str(market.get("marketName", market.get("name", ""))).lower()
                choices = market.get("choices", [])
                if not choices:
                    continue
                vals = {}
                for choice in choices:
                    name = str(choice.get("name", "")).strip().lower()
                    raw = choice.get("decimalValue") or choice.get("odds") or choice.get("fractionalValue")
                    try:
                        value = float(raw)
                        if value > 1.0:
                            vals[name] = value
                    except (TypeError, ValueError):
                        continue
                if any(k in market_name for k in ("full time", "1x2", "match winner", "winner")):
                    one = vals.get("1") or vals.get("home")
                    draw = vals.get("x") or vals.get("draw")
                    two = vals.get("2") or vals.get("away")
                    if one and draw and two:
                        result = {"ms1": one, "ms0": draw, "ms2": two,
                                  "u25": None, "o25": None, "provider": "SofaScore"}
                        for m2 in markets:
                            nm = str(m2.get("marketName", m2.get("name", ""))).lower()
                            if "over/under" in nm or "total goals" in nm:
                                for c in m2.get("choices", []):
                                    cn = str(c.get("name", "")).lower()
                                    try:
                                        v = float(c.get("decimalValue") or c.get("odds"))
                                    except (TypeError, ValueError):
                                        continue
                                    if v > 1 and "2.5" in cn:
                                        if "over" in cn: result["o25"] = v
                                        if "under" in cn: result["u25"] = v
                        return result
        except Exception:
            continue
    return None


def _sofa_event_matches_league(event, league_name):
    """Conservative country + competition filter; generic words like 'league' never suffice."""
    country, _, competition = league_name.partition(" - ")
    category = re.sub(r"[^a-z0-9]+", " ", str(event.get("category", "")).lower()).strip()
    tournament = re.sub(r"[^a-z0-9]+", " ", str(event.get("tournament", "")).lower()).strip()
    country_norm = re.sub(r"[^a-z0-9]+", " ", country.lower()).strip()
    country_aliases = {
        "usa": ("usa", "united states", "united states of america"),
        "south korea": ("south korea", "korea republic", "korea"),
        "netherlands": ("netherlands", "holland"),
    }
    country_terms = country_aliases.get(country.lower(), (country_norm,))
    country_ok = any(term and (term in category or term in tournament) for term in country_terms)

    comp_norm = re.sub(r"[^a-z0-9]+", " ", competition.lower()).strip()
    stop_words = {"league", "division", "football", "the", "of", "cup", "men", "women"}
    comp_terms = [word for word in comp_norm.split() if word not in stop_words and len(word) >= 3]
    if comp_terms:
        # Require every competition-specific token to be present in the tournament
        # label. Do not let the generic word 'league' match a different division.
        comp_ok = all(term in tournament for term in comp_terms)
    else:
        comp_ok = bool(comp_norm and comp_norm in tournament)
    return country_ok and comp_ok


@st.cache_data(ttl=900)
def fetch_transfermarkt_fixtures():
    tm_fixtures = set()
    try:
        html = fetch_url_content(TRANSFERMARKT_BASE, timeout=3)
        pairs = re.findall(
            r'title="([^"]+)"[^>]*>[^<]*</a>\s*</td>\s*<td[^>]*>[^<]*</td>\s*<td[^>]*>\s*<a[^>]*title="([^"]+)"',
            html,
        )
        for h, a in pairs:
            tm_fixtures.add((_norm_name(h), _norm_name(a)))
    except Exception:
        pass
    return tm_fixtures


def _valid_decimal_odds(values):
    """Return the first three plausible decimal prices, or None."""
    out = []
    for value in values:
        try:
            number = float(str(value).replace(",", ".").strip())
            if 1.01 <= number <= 100:
                out.append(number)
        except (TypeError, ValueError):
            continue
    return out[:3] if len(out) >= 3 else None


def _mackolik_match_odds(match_id):
    """Read the 1/X/2 row from a Mackolik match detail page."""
    try:
        html = fetch_url_content(MACKOLIK_MATCH_URL.format(match_id), timeout=5)
        tables = re.findall(
            r'<table[^>]*class=["\'][^"\']*iddaa-ms-h[^"\']*["\'][^>]*>(.*?)</table>',
            html, re.S | re.I,
        )
        for table in tables:
            rows = re.findall(r'<tr(.*?)>(.*?)</tr>', table, re.S | re.I)
            for attrs, row_html in rows:
                if 'iddaa-tab-alt' in attrs.lower():
                    continue
                cells = [re.sub(r'<[^>]+>', ' ', cell) for cell in re.findall(r'<td[^>]*>(.*?)</td>', row_html, re.S | re.I)]
                cells = [re.sub(r'\s+', ' ', x).strip() for x in cells]
                # Mackolik's first market is Maç Sonucu: home / draw / away.
                prices = _valid_decimal_odds(cells)
                if prices:
                    return {"ms1": prices[0], "ms0": prices[1], "ms2": prices[2],
                            "u25": None, "o25": None, "provider": "Mackolik archive"}
    except Exception:
        pass
    return None


@st.cache_data(ttl=900)
def fetch_fallback_odds_sources(date_iso: str, fixture_pairs: tuple = ()):
    """Fetch dated Mackolik 1/X/2 odds; never fabricate a full market from a tip price."""
    odds_map = {}
    target_pairs = list(fixture_pairs or ())

    # Mackolik exposes a date-specific match feed. Fetch detailed odds only for
    # fixtures already present in the selected league/date, avoiding a site-wide scrape.
    try:
        parsed_date = datetime.strptime(date_iso, "%Y-%m-%d")
        date_arg = parsed_date.strftime("%d/%m/%Y")
        feed_url = f"{MACKOLIK_LIVE_DATA}?{urlencode({'date': date_arg})}"
        payload = json.loads(fetch_url_content(feed_url, timeout=5))
        for row in payload.get("m", []) if isinstance(payload, dict) else []:
            try:
                if len(row) <= 23 or row[23] != 1 or not row[0] or not row[2] or not row[4]:
                    continue
                home, away, match_id = str(row[2]), str(row[4]), str(row[0])
                # Match orientation matters for 1/X/2. Accept normalized aliases,
                # but do not reverse home and away.
                if target_pairs and not any(
                    _teams_equal(home, pair[0]) and _teams_equal(away, pair[1])
                    for pair in target_pairs
                ):
                    continue
                prices = _mackolik_match_odds(match_id)
                if prices:
                    odds_map[(_norm_name(home), _norm_name(away))] = prices
            except Exception:
                continue
    except Exception:
        pass

    # Oddstake publishes a single recommended-tip price (not a complete 1/X/2
    # market). Do not invent the two missing outcomes from that one price.
    # It can be added later as a separate tip/signal field without contaminating
    # the bookmaker 1X2 inputs.
    return odds_map


@st.cache_data(ttl=3600)
def fetch_soccerstats_standings(ss_code: str):
    """Fallback standings & PPG scraper from SoccerSTATS when Football-Data CSV is unavailable."""
    if not ss_code:
        return []
    standings = []
    try:
        url = f"{SOCCERSTATS_BASE}/latest.asp?league={ss_code}"
        html = fetch_url_content(url, timeout=4)
        rows = re.findall(r"<tr[^>]*class=['\"][^'\"]*\b(?:odd|even)\b[^'\"]*['\"][^>]*>(.*?)</tr>", html, re.S | re.I)
        for pos, row in enumerate(rows, 1):
            cells = [re.sub(r"<[^>]+>", "", c).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S | re.I)]
            if len(cells) >= 10 and cells[1]:
                try:
                    gp = int(cells[2])
                    w, d, l = int(cells[3]), int(cells[4]), int(cells[5])
                    gf, ga, pts = int(cells[6]), int(cells[7]), int(cells[9])
                    ppg, gfg, gag = pts / max(gp, 1), gf / max(gp, 1), ga / max(gp, 1)
                    standings.append({
                        "Pos": pos, "Team": cells[1], "P": gp, "W": w, "D": d, "L": l,
                        "GF:GA": f"{gf}:{ga}", "GD": f"{gf - ga:+d}", "Pts": pts,
                        "PPG": f"{ppg:.2f}", "Home PPG": f"{ppg:.2f}",
                        "Home GF/G": f"{gfg:.2f}", "Home GA/G": f"{gag:.2f}",
                        "Away PPG": f"{ppg:.2f}", "Away GF/G": f"{gfg:.2f}",
                        "Away GA/G": f"{gag:.2f}", "Last 5": "-",
                        "Venue Split Source": "Overall stats proxy; venue split unavailable",
                    })
                except ValueError:
                    continue
    except Exception:
        pass
    return standings


@st.cache_data(ttl=900)
def fetch_fixtures_for_league(league_name: str, date_yyyymmdd: str, date_iso: str):
    """Merge ESPN and league-matched SofaScore fixtures; attach only verified market odds."""
    slug, _, _, _ = LEAGUES[league_name]
    sofa_events = fetch_sofascore_events(date_iso)
    fixtures_by_pair = {}

    # ESPN fixtures and any odds explicitly supplied by ESPN.
    try:
        url = f"{ESPN_BASE}/{slug}/scoreboard?dates={date_yyyymmdd}"
        data = json.loads(fetch_url_content(url, timeout=5))
        for ev in data.get("events", []):
            comp = ev.get("competitions", [{}])[0]
            comps = comp.get("competitors", [])
            if len(comps) < 2:
                continue
            h_obj = next((c for c in comps if c.get("homeAway") == "home"), comps[0])
            a_obj = next((c for c in comps if c.get("homeAway") == "away"), comps[1])
            home = h_obj.get("team", {}).get("displayName", "Home")
            away = a_obj.get("team", {}).get("displayName", "Away")
            raw_dt = ev.get("date", "")
            try:
                parsed_kickoff = datetime.fromisoformat(str(raw_dt).replace("Z", "+00:00"))
                if parsed_kickoff.tzinfo is None:
                    parsed_kickoff = parsed_kickoff.replace(tzinfo=timezone.utc)
                kickoff = parsed_kickoff.astimezone(timezone.utc).strftime("%H:%M UTC")
            except (TypeError, ValueError):
                kickoff = "Scheduled"
            pair = (_norm_name(home), _norm_name(away))
            event_status = ev.get("status", {}) or {}
            status_type = event_status.get("type", {}) or {}
            completed = _match_is_completed(status_type)
            home_score = _parse_score(h_obj.get("score"))
            away_score = _parse_score(a_obj.get("score"))
            odds = None
            odds_arr = comp.get("odds", [])
            if odds_arr:
                o = odds_arr[0]
                h_ml = _ml_to_decimal(o.get("homeTeamOdds", {}).get("moneyLine"))
                a_ml = _ml_to_decimal(o.get("awayTeamOdds", {}).get("moneyLine"))
                d_ml = _ml_to_decimal(o.get("drawOdds", {}).get("moneyLine"))
                if h_ml and a_ml and d_ml:
                    odds = {"ms1": h_ml, "ms0": d_ml, "ms2": a_ml,
                            "u25": _ml_to_decimal(o.get("underOdds")),
                            "o25": _ml_to_decimal(o.get("overOdds")),
                            "provider": o.get("provider", {}).get("name", "ESPN Odds")}
            fixtures_by_pair[pair] = {
                "home": home, "away": away, "kickoff": kickoff, "odds": odds,
                "status": status_type.get("detail") or status_type.get("description") or status_type.get("name", ""),
                "completed": completed, "in_progress": _match_is_in_progress(status_type),
                "home_score": home_score, "away_score": away_score,
            }
    except Exception:
        pass

    # SofaScore can supply fixtures even when ESPN has none for the selected date.
    for pair, sofa in sofa_events.items():
        if not _sofa_event_matches_league(sofa, league_name):
            continue
        existing_pair = next((existing for existing, item in fixtures_by_pair.items()
                              if _teams_equal(item.get("home", ""), sofa.get("home", ""))
                              and _teams_equal(item.get("away", ""), sofa.get("away", ""))), None)
        if existing_pair is None:
            fixtures_by_pair[pair] = {
                "home": sofa["home"], "away": sofa["away"],
                "kickoff": sofa.get("kickoff", "Scheduled"), "odds": None,
                "status": sofa.get("status", ""), "completed": sofa.get("completed", False),
                "in_progress": sofa.get("in_progress", False),
                "home_score": sofa.get("home_score"), "away_score": sofa.get("away_score"),
            }

    fallback_odds = fetch_fallback_odds_sources(
        date_iso, tuple((item["home"], item["away"]) for item in fixtures_by_pair.values())
    )

    fixtures = []
    for pair, item in fixtures_by_pair.items():
        home, away = item["home"], item["away"]
        sofa = next((candidate for candidate in sofa_events.values()
                     if _sofa_event_matches_league(candidate, league_name)
                     and _teams_equal(candidate.get("home", ""), home)
                     and _teams_equal(candidate.get("away", ""), away)), None)
        if sofa and sofa.get("completed") and sofa.get("home_score") is not None and sofa.get("away_score") is not None:
            item["completed"] = True
            item["in_progress"] = False
            item["home_score"] = sofa["home_score"]
            item["away_score"] = sofa["away_score"]
            item["status"] = sofa.get("status", "Finished")
        elif sofa and sofa.get("in_progress"):
            item["in_progress"] = True
            item["status"] = sofa.get("status", "In progress")
            item["home_score"] = sofa.get("home_score", item.get("home_score"))
            item["away_score"] = sofa.get("away_score", item.get("away_score"))
        sources = ["ESPN"] if item.get("odds") else []
        if sofa:
            sources.append("SofaScore fixture")
        odds = item.get("odds")
        # Prefer verified SofaScore odds when ESPN odds are absent.
        if not odds and sofa and sofa.get("id"):
            odds = _sofascore_odds_for_event(sofa["id"])
        # Dated Mackolik archive odds are matched to this exact fixture/date.
        if not odds:
            mackolik_pair = next((k for k in fallback_odds if _teams_equal(k[0], home) and _teams_equal(k[1], away)), None)
            if mackolik_pair:
                odds = fallback_odds[mackolik_pair]
        if odds:
            sources.append(odds.get("provider", "External odds"))
            ms1, ms0, ms2 = odds["ms1"], odds["ms0"], odds["ms2"]
            u25, o25 = odds.get("u25"), odds.get("o25")
            has_market_odds = True
            odds_source = odds.get("provider", "External odds")
        else:
            ms1, ms0, ms2, u25, o25 = 2.60, 3.25, 2.60, None, None
            has_market_odds = False
            odds_source = "Unavailable — model estimate required"
        fixtures.append({
            "home": home, "away": away, "kickoff": item.get("kickoff", "Scheduled"),
            "ms1": ms1, "ms0": ms0, "ms2": ms2, "u25": u25, "o25": o25,
            "has_live": has_market_odds, "has_live_ou": bool(u25 and o25), "odds_source": odds_source,
            "status": item.get("status", ""),
            "completed": bool(item.get("completed")) and item.get("home_score") is not None and item.get("away_score") is not None,
            "in_progress": bool(item.get("in_progress")) and not bool(item.get("completed")),
            "home_score": item.get("home_score"), "away_score": item.get("away_score"),
            "provider": " + ".join(dict.fromkeys(sources)) or "Fixture source only",
            "label": (
                f"{home} vs {away} ({item.get('kickoff', 'Scheduled')} • FT {item.get('home_score')}-{item.get('away_score')})"
                if bool(item.get("completed")) and item.get("home_score") is not None and item.get("away_score") is not None
                else (f"{home} vs {away} (LIVE • {item.get('home_score')}-{item.get('away_score')})"
                      if bool(item.get("in_progress")) and item.get("home_score") is not None and item.get("away_score") is not None
                      else (f"{home} vs {away} (LIVE • {item.get('status') or 'In progress'})" if bool(item.get("in_progress"))
                            else (f"{home} vs {away} ({item.get('kickoff', 'Scheduled')} • 1: {ms1:.2f} | X: {ms0:.2f} | 2: {ms2:.2f})" if has_market_odds else f"{home} vs {away} ({item.get('kickoff', 'Scheduled')} • market odds unavailable)")))
            ),
        })
    return sorted(fixtures, key=lambda x: x["kickoff"])


@st.cache_data(ttl=3600)
def fetch_all_teams_in_league(league_name: str):
    """Fetch complete club list for a league from ESPN Teams endpoint."""
    slug, _, _, _ = LEAGUES[league_name]
    teams = set()
    try:
        url = f"{ESPN_BASE}/{slug}/teams"
        data = json.loads(fetch_url_content(url, timeout=4))
        for sp in data.get("sports", []):
            for lg in sp.get("leagues", []):
                for t_wrap in lg.get("teams", []):
                    t_name = t_wrap.get("team", {}).get("displayName")
                    if t_name:
                        teams.add(t_name)
    except Exception:
        pass
    return sorted(teams)


def _parse_fduk_csv(text: str, league_name: str, season_tag: str):
    """Parse completed match results; odds are optional metadata, never a data gate.

    This keeps the odds-independent training/backtest sample from excluding
    matches just because a bookmaker price was unavailable. Similar-odds
    matching separately requires valid 1X2 prices.
    """
    rows = []
    for r in csv.DictReader(io.StringIO(text)):
        try:
            h = r.get("HomeTeam") or r.get("Home")
            a = r.get("AwayTeam") or r.get("Away")
            hg_raw = r.get("FTHG") if r.get("FTHG") not in (None, "") else r.get("HG")
            ag_raw = r.get("FTAG") if r.get("FTAG") not in (None, "") else r.get("AG")
            if not (h and a and hg_raw not in (None, "") and ag_raw not in (None, "")):
                continue
            hg_num, ag_num = float(hg_raw), float(ag_raw)
            if (not math.isfinite(hg_num) or not math.isfinite(ag_num)
                    or hg_num < 0 or ag_num < 0
                    or not hg_num.is_integer() or not ag_num.is_integer()):
                continue

            raw_prices = (
                r.get("B365H") or r.get("AvgH") or r.get("MaxH"),
                r.get("B365D") or r.get("AvgD") or r.get("MaxD"),
                r.get("B365A") or r.get("AvgA") or r.get("MaxA"),
            )
            parsed_prices = []
            for raw_price in raw_prices:
                try:
                    value = float(str(raw_price).replace(",", ".")) if raw_price not in (None, "") else None
                    parsed_prices.append(value if value is not None and math.isfinite(value) and 1.01 <= value <= 100.0 else None)
                except (TypeError, ValueError):
                    parsed_prices.append(None)
            if all(value is not None for value in parsed_prices):
                ms1, ms0, ms2 = parsed_prices
            else:
                ms1 = ms0 = ms2 = None

            def parse_ou(raw):
                try:
                    value = float(str(raw).replace(",", ".")) if raw not in (None, "") else None
                    return value if value is not None and math.isfinite(value) and 1.01 <= value <= 100.0 else None
                except (TypeError, ValueError):
                    return None

            ht_h, ht_a = r.get("HTHG"), r.get("HTAG")
            try:
                ht_str = f"{int(float(ht_h))}-{int(float(ht_a))}" if ht_h not in (None, "") and ht_a not in (None, "") else "-"
            except (TypeError, ValueError, OverflowError):
                ht_str = "-"
            rows.append({
                "date": r.get("Date", "-"), "season": r.get("Season") or season_tag,
                "league": league_name, "home": h.strip(), "away": a.strip(),
                "ms1": ms1, "ms0": ms0, "ms2": ms2,
                "u25": parse_ou(r.get("B365<2.5") or r.get("Avg<2.5")),
                "o25": parse_ou(r.get("B365>2.5") or r.get("Avg>2.5")),
                "ht": ht_str, "ft": f"{int(hg_num)}-{int(ag_num)}",
            })
        except (TypeError, ValueError, AttributeError, OverflowError):
            continue
    return rows


@st.cache_data(ttl=3600)
def fetch_historical_odds_for_league(league_name: str):
    _, code, kind, _ = LEAGUES[league_name]
    if not code:
        return []
    rows = []
    if kind == "euro":
        urls = [(s, f"{FDUK_BASE}/mmz4281/{s}/{code}.csv") for s in SEASONS]
        with ThreadPoolExecutor(max_workers=5) as ex:
            futs = {ex.submit(fetch_url_content, u, 4): s for s, u in urls}
            by_season = {}
            for fut in as_completed(futs):
                s = futs[fut]
                try:
                    by_season[s] = _parse_fduk_csv(fut.result(), league_name, s)
                except Exception:
                    by_season[s] = []
            for s in SEASONS:
                rows.extend(by_season.get(s, []))
    elif kind == "extra":
        try:
            rows.extend(_parse_fduk_csv(fetch_url_content(f"{FDUK_BASE}/new/{code}.csv", 4), league_name, "latest"))
        except Exception:
            pass
    return rows


def _merge_h2h_history(*row_sets):
    """Merge H2H rows from multiple league/season archives without duplicates."""
    merged = {}
    for rows in row_sets:
        for row in rows or []:
            if not isinstance(row, dict):
                continue
            match_date = _parse_match_date(row.get("date"))
            home, away = str(row.get("home") or "").strip(), str(row.get("away") or "").strip()
            score = str(row.get("ft") or "").strip()
            if not match_date or not home or not away or not re.fullmatch(r"\d+\s*-\s*\d+", score):
                continue
            key = (match_date.isoformat(), _norm_name(home), _norm_name(away), re.sub(r"\s+", "", score))
            if key not in merged:
                cleaned = dict(row)
                cleaned["date"] = match_date.isoformat()
                merged[key] = cleaned
    return sorted(merged.values(), key=lambda row: _parse_match_date(row.get("date")))


@st.cache_data(ttl=86400, show_spinner=False)
def fetch_h2h_archive_for_country(country: str):
    """Load recent plus older Football-Data league records across a country.

    This is an H2H-only archive. It is deliberately not fed into current-form,
    standings, or model-training pools. It helps find meetings from seasons in
    which a club may have been promoted/relegated into another division.
    """
    country_key = str(country or "").strip().casefold()
    competitions = [
        (name, details[1], details[2])
        for name, details in LEAGUES.items()
        if name.split(" - ", 1)[0].strip().casefold() == country_key
        and details[1] and details[2] == "euro"
    ]
    if not competitions:
        return []

    rows = []
    # Reuse the existing cached five-season feeds for each division in this country.
    for league_name, _, _ in competitions:
        try:
            rows.extend(fetch_historical_odds_for_league(league_name))
        except Exception:
            continue

    # Fetch five older seasons in parallel for every coded division.
    jobs = []
    for league_name, code, _ in competitions:
        for season in H2H_ARCHIVE_SEASONS:
            url = f"{FDUK_BASE}/mmz4281/{season}/{code}.csv"
            jobs.append((league_name, season, url))
    if jobs:
        with ThreadPoolExecutor(max_workers=8) as executor:
            futures = {executor.submit(fetch_url_content, url, 4): (league_name, season)
                       for league_name, season, url in jobs}
            for future in as_completed(futures):
                league_name, season = futures[future]
                try:
                    rows.extend(_parse_fduk_csv(future.result(), league_name, season))
                except Exception:
                    continue
    return _merge_h2h_history(rows)


@st.cache_data(ttl=3600)
def load_global_historical_pool():
    pool = []
    coded = [lg for lg, (_, code, _, _) in LEAGUES.items() if code]
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = [ex.submit(fetch_historical_odds_for_league, lg) for lg in coded]
        for fut in as_completed(futs):
            try:
                pool.extend(fut.result())
            except Exception:
                continue
    return pool


# ==========================================
# 2B. AUTOMATED TEAM NEWS & STARTING XI DATA
# ==========================================
FOOTYFERRET_API = "https://footyferret.com/api/v1"
# Footy Ferret's free API licence excludes betting analysis. Because this app
# is used for betting-related analysis, do not request or use that feed unless
# the operator has obtained an appropriate licence and explicitly opts in.
FOOTYFERRET_BETTING_LICENSE = os.getenv("FOOTYFERRET_BETTING_LICENSE", "").strip().lower() in ("1", "true", "yes", "licensed")


@st.cache_data(ttl=300, show_spinner=False)
def _footyferret_json(path: str):
    """Read Footy Ferret's public, read-only API (personal, non-commercial use)."""
    try:
        raw = fetch_url_content(f"{FOOTYFERRET_API}/{path.lstrip('/')}", timeout=6)
        payload = json.loads(raw)
        if isinstance(payload, dict) and payload.get("error"):
            return {}
        return payload if isinstance(payload, dict) else {}
    except Exception:
        return {}


def _ff_player_names(lineup):
    """Extract named starters while tolerating incomplete/malformed provider rows."""
    players = lineup.get("players", []) if isinstance(lineup, dict) else []
    if not isinstance(players, list):
        return []
    names = []
    for player in players:
        if not isinstance(player, dict):
            continue
        role = str(player.get("role", player.get("status", ""))).strip().lower()
        player_obj = player.get("player", {})
        player_obj = player_obj if isinstance(player_obj, dict) else {}
        if role in ("starter", "starting", "xi", "start") or player.get("started") is True:
            name = player.get("name") or player_obj.get("name")
            if name and str(name).strip():
                names.append(str(name).strip())
    # Some feeds provide only the XI in the players list, without a role field.
    if not names and len(players) == 11 and all(isinstance(x, dict) for x in players):
        names = []
        for player in players:
            player_obj = player.get("player", {})
            player_obj = player_obj if isinstance(player_obj, dict) else {}
            name = player.get("name") or player_obj.get("name")
            if name and str(name).strip():
                names.append(str(name).strip())
    return names


def _is_complete_starting_xi(names):
    """A provider lineup is confirmed only with 11 distinct, non-empty players."""
    if not isinstance(names, (list, tuple)) or len(names) != 11:
        return False
    normalized = [_norm_name(name) for name in names]
    return all(normalized) and len(set(normalized)) == 11


def _is_pre_kickoff_timestamp(published_utc, kickoff_utc):
    """Require timezone-aware, timestamped lineup evidence published before kickoff."""
    if not published_utc or not kickoff_utc:
        return False
    try:
        published = datetime.fromisoformat(str(published_utc).replace("Z", "+00:00"))
        kickoff = datetime.fromisoformat(str(kickoff_utc).replace("Z", "+00:00"))
        if published.tzinfo is None or kickoff.tzinfo is None:
            return False
        return published.astimezone(timezone.utc) < kickoff.astimezone(timezone.utc)
    except (TypeError, ValueError):
        return False


def _ff_team_label(value):
    """Normalize provider team fields, which may be strings or nested objects."""
    if isinstance(value, dict):
        return str(value.get("name") or value.get("display_name") or value.get("short_name") or "")
    return str(value or "")


def _ff_lineup_for_team(team_data, before_utc=None):
    data = team_data.get("data", {}) if isinstance(team_data, dict) else {}
    sheet = data.get("sheet") or data.get("lineup")
    if not isinstance(sheet, dict):
        return []
    kickoff = sheet.get("kickoff_utc")
    if before_utc:
        # A previous lineup is valid only when its timestamp is known and is
        # strictly earlier than the selected fixture. Unknown timestamps are
        # not silently treated as pre-match evidence.
        if not kickoff:
            return []
        try:
            prior_dt = datetime.fromisoformat(str(kickoff).replace("Z", "+00:00"))
            fixture_dt = datetime.fromisoformat(str(before_utc).replace("Z", "+00:00"))
            if prior_dt.tzinfo is None or fixture_dt.tzinfo is None or prior_dt >= fixture_dt:
                return []
        except (TypeError, ValueError):
            return []
    return _ff_player_names(sheet)


@st.cache_data(ttl=300, show_spinner=False)
def fetch_automated_team_intelligence(match_date_iso: str, home_team: str, away_team: str):
    """Find the exact fixture, retrieve team news and compare prior vs confirmed XIs.

    Disabled by default in this betting-analysis application because the
    provider's free licence expressly excludes betting analysis. Enable only
    after obtaining a suitable licence and setting FOOTYFERRET_BETTING_LICENSE=1.
    """
    result = {
        "available": False, "provider": "Footy Ferret", "updated_utc": None,
        "match_url": None, "home": {"predicted": [], "confirmed": [], "news": [], "missing": []},
        "away": {"predicted": [], "confirmed": [], "news": [], "missing": []},
        "status": "No matching team-news record found", "lineups_confirmed": False,
    }
    if not FOOTYFERRET_BETTING_LICENSE:
        result["status"] = "Feed disabled: provider licence does not permit betting analysis on the free tier"
        result["licence_required"] = True
        return result

    day_payload = _footyferret_json(f"days/{match_date_iso}.json")
    day = day_payload.get("data", {})
    match_row = None
    for group in day.get("groups", []):
        for candidate in group.get("matches", []):
            h = candidate.get("home", {})
            a = candidate.get("away", {})
            hn = h.get("name", "") if isinstance(h, dict) else str(h)
            an = a.get("name", "") if isinstance(a, dict) else str(a)
            if _teams_equal(hn, home_team) and _teams_equal(an, away_team):
                match_row = candidate
                break
        if match_row:
            break
    if not match_row or not match_row.get("slug"):
        return result

    match_payload = _footyferret_json(f"matches/{match_row['slug']}.json")
    data = match_payload.get("data", {})
    if not data:
        return result
    result["available"] = True
    result["match_url"] = match_payload.get("url") or f"https://footyferret.com/matches/{match_row['slug']}"
    result["updated_utc"] = match_payload.get("updated_utc")
    result["status"] = str((data.get("match") or {}).get("state", match_row.get("state", "Fixture found")))

    # Confirmed XI is taken only from this fixture's own match record, must
    # contain 11 unique starters, and must have a reliable pre-kickoff timestamp.
    fixture_kickoff_utc = (data.get("match") or {}).get("kickoff_utc") or match_row.get("kickoff_utc")
    sheets = data.get("sheets", []) or []
    if not isinstance(sheets, list):
        sheets = []
    for sheet in sheets:
        if not isinstance(sheet, dict):
            continue
        team_name = _ff_team_label(sheet.get("team", ""))
        key = "home" if _teams_equal(team_name, home_team) else ("away" if _teams_equal(team_name, away_team) else None)
        if key:
            candidate_xi = _ff_player_names(sheet)
            published_at = sheet.get("we_had_it_utc") or sheet.get("source_published_utc")
            result[key]["lineup_candidate_count"] = len(candidate_xi)
            result[key]["lineup_candidate_timestamp_valid"] = _is_pre_kickoff_timestamp(
                published_at, fixture_kickoff_utc
            )
            if (_is_complete_starting_xi(candidate_xi)
                    and result[key]["lineup_candidate_timestamp_valid"]):
                result[key]["confirmed"] = candidate_xi
                result[key]["lineup_timestamp"] = published_at

    # Team-news reads identify regular starters missing from the latest team selection.
    reads = data.get("reads", []) or []
    if not isinstance(reads, list):
        reads = []
    for read in reads:
        if not isinstance(read, dict):
            continue
        team_name = _ff_team_label(read.get("team", ""))
        key = "home" if _teams_equal(team_name, home_team) else ("away" if _teams_equal(team_name, away_team) else None)
        if key:
            missing_items = read.get("missing", [])
            facts = read.get("facts", [])
            result[key]["missing"] = [x.get("name", "") for x in missing_items
                                       if isinstance(x, dict) and x.get("name")] if isinstance(missing_items, list) else []
            result[key]["news"] = [str(x) for x in facts if str(x).strip()] if isinstance(facts, list) else []

    # Predicted XI proxy: latest team lineup strictly before the selected fixture.
    # It is explicitly labelled as a projection, never as a provider-confirmed XI.
    sides = data.get("sides", []) or []
    kickoff_utc = (data.get("match") or {}).get("kickoff_utc") or match_row.get("kickoff_utc")
    for side in sides:
        if not isinstance(side, dict):
            continue
        team_ref = side.get("team", {})
        if not isinstance(team_ref, dict):
            continue
        team_name = _ff_team_label(team_ref)
        key = "home" if _teams_equal(team_name, home_team) else ("away" if _teams_equal(team_name, away_team) else None)
        team_slug = team_ref.get("slug")
        if key and team_slug:
            team_payload = _footyferret_json(f"teams/{team_slug}.json")
            predicted = _ff_lineup_for_team(team_payload, kickoff_utc)
            if predicted:
                result[key]["predicted"] = predicted

    result["lineups_confirmed"] = bool(
        _is_complete_starting_xi(result["home"]["confirmed"])
        and _is_complete_starting_xi(result["away"]["confirmed"])
    )
    if result["lineups_confirmed"]:
        result["status"] = "Both starting XIs confirmed (11 unique players per team)"
    elif result["home"].get("lineup_candidate_count") or result["away"].get("lineup_candidate_count"):
        result["status"] = "Fixture found; lineup is incomplete or lacks a verified pre-kickoff timestamp"
    else:
        result["status"] = "Fixture found; confirmed lineups not yet available"
    return result


def _lineup_comparison(predicted, confirmed):
    pred = {_norm_name(x): x for x in predicted}
    conf = {_norm_name(x): x for x in confirmed}
    return {
        "retained": [name for key, name in pred.items() if key in conf],
        "added": [name for key, name in conf.items() if key not in pred],
        "dropped": [name for key, name in pred.items() if key not in conf],
        "changes": len(pred.keys() ^ conf.keys()) // 2 if pred and conf else None,
    }


# ==========================================
# 3. STANDINGS, H2H, POISSON xG & ODDS-INDEPENDENT 1X2 ENGINE
# ==========================================
def build_standings_from_matches(season_matches):
    """Build standings and venue-neutral Elo from completed matches.

    Venue rates with no observations fall back to the season's league average;
    venue PPG is lightly shrunk toward league average to avoid 0-game/1-game
    samples producing extreme forecasts. Callers should pass dated rows in
    chronological order and exclude the fixture date.
    """
    table = {}
    elo = {}
    league_n = 0
    league_hg = league_ag = league_hpts = league_apts = 0.0
    for m in season_matches:
        try:
            hg, ag = map(int, str(m["ft"]).split("-"))
            h, a = str(m["home"]).strip(), str(m["away"]).strip()
            if not h or not a or hg < 0 or ag < 0 or h == a:
                continue
        except (KeyError, TypeError, ValueError):
            continue
        for team in (h, a):
            if team not in table:
                table[team] = {
                    "Team": team, "P": 0, "W": 0, "D": 0, "L": 0,
                    "GF": 0, "GA": 0, "Pts": 0, "HP": 0, "HPts": 0,
                    "HGF": 0, "HGA": 0, "AP": 0, "APts": 0,
                    "AGF": 0, "AGA": 0, "form": [],
                }
                elo[team] = 1500.0
        rh, ra = elo[h], elo[a]
        expected_h = 1.0 / (1.0 + 10.0 ** ((ra - rh) / 400.0))
        expected_a = 1.0 - expected_h
        if hg > ag:
            score_h, score_a = 1.0, 0.0
            home_pts, away_pts = 3, 0
        elif hg < ag:
            score_h, score_a = 0.0, 1.0
            home_pts, away_pts = 0, 3
        else:
            score_h = score_a = 0.5
            home_pts = away_pts = 1
        margin_mult = min(1.5, 1.0 + 0.15 * max(0, abs(hg - ag) - 1))
        elo[h] += 20.0 * margin_mult * (score_h - expected_h)
        elo[a] += 20.0 * margin_mult * (score_a - expected_a)

        league_n += 1
        league_hg += hg; league_ag += ag
        league_hpts += home_pts; league_apts += away_pts
        table[h]["P"] += 1; table[a]["P"] += 1
        table[h]["HP"] += 1; table[a]["AP"] += 1
        table[h]["GF"] += hg; table[h]["GA"] += ag
        table[h]["HGF"] += hg; table[h]["HGA"] += ag
        table[a]["GF"] += ag; table[a]["GA"] += hg
        table[a]["AGF"] += ag; table[a]["AGA"] += hg
        if hg > ag:
            table[h]["W"] += 1; table[h]["Pts"] += 3; table[h]["HPts"] += 3
            table[a]["L"] += 1
            table[h]["form"].append("W"); table[a]["form"].append("L")
        elif hg < ag:
            table[a]["W"] += 1; table[a]["Pts"] += 3; table[a]["APts"] += 3
            table[h]["L"] += 1
            table[a]["form"].append("W"); table[h]["form"].append("L")
        else:
            table[h]["D"] += 1; table[a]["D"] += 1
            table[h]["Pts"] += 1; table[a]["Pts"] += 1
            table[h]["HPts"] += 1; table[a]["APts"] += 1
            table[h]["form"].append("D"); table[a]["form"].append("D")

    if not league_n:
        return []
    league_home_gpg = league_hg / league_n
    league_away_gpg = league_ag / league_n
    league_home_ppg = league_hpts / league_n
    league_away_ppg = league_apts / league_n
    ranked = sorted(table.values(), key=lambda x: (x["Pts"], x["GF"] - x["GA"], x["GF"]), reverse=True)
    out = []
    prior_venue_games = 4.0
    for pos, r in enumerate(ranked, 1):
        p = max(r["P"], 1)
        hp, ap = r["HP"], r["AP"]
        home_gf = r["HGF"] / hp if hp else league_home_gpg
        home_ga = r["HGA"] / hp if hp else league_away_gpg
        away_gf = r["AGF"] / ap if ap else league_away_gpg
        away_ga = r["AGA"] / ap if ap else league_home_gpg
        home_ppg = (r["HPts"] + prior_venue_games * league_home_ppg) / (hp + prior_venue_games)
        away_ppg = (r["APts"] + prior_venue_games * league_away_ppg) / (ap + prior_venue_games)
        out.append({
            "Pos": pos, "Team": r["Team"], "P": r["P"], "HP": hp, "AP": ap,
            "W": r["W"], "D": r["D"], "L": r["L"],
            "GF:GA": f"{r['GF']}:{r['GA']}", "GD": f"{r['GF'] - r['GA']:+d}", "Pts": r["Pts"],
            "PPG": f"{r['Pts'] / p:.2f}", "Home PPG": f"{home_ppg:.2f}",
            "Home GF/G": f"{home_gf:.2f}", "Home GA/G": f"{home_ga:.2f}",
            "Away PPG": f"{away_ppg:.2f}", "Away GF/G": f"{away_gf:.2f}",
            "Away GA/G": f"{away_ga:.2f}", "Last 5": " ".join(r["form"][-5:]),
            "Elo": round(elo[r["Team"]], 1),
        })
    return out



def _fair_round_100(p1: float, px: float, p2: float):
    """Largest-remainder rounding; invalid/negative components are safely neutralized."""
    raw = []
    for value in (p1, px, p2):
        try:
            number = float(value)
            raw.append(max(0.0, number) if math.isfinite(number) else 0.0)
        except (TypeError, ValueError):
            raw.append(0.0)
    tot = sum(raw)
    if tot <= 0.0:
        raw = [1.0, 1.0, 1.0]
        tot = 3.0
    scaled = [(x / tot) * 100.0 for x in raw]
    floors = [int(math.floor(x)) for x in scaled]
    order = sorted(range(3), key=lambda i: scaled[i] - floors[i], reverse=True)
    for idx_i in range(100 - sum(floors)):
        floors[order[idx_i]] += 1
    return floors[0], floors[1], floors[2]



def _symmetric_1x2_curve(diff: float, scale: float = 1.65, base_draw: float = 0.30):
    """Map relative strength to 1X2 probabilities with a bounded draw prior."""
    try:
        diff = float(diff)
        scale = float(scale)
        base = float(base_draw)
    except (TypeError, ValueError):
        diff, scale, base = 0.0, 1.65, 0.30
    if not math.isfinite(diff):
        diff = 0.0
    if not math.isfinite(scale):
        scale = 1.65
    if not math.isfinite(base):
        base = 0.30
    scale = max(0.05, min(5.0, scale))
    draw_p = max(0.16, min(0.42, base * math.exp(-0.30 * min(diff * diff, 100.0))))
    rem = 1.0 - draw_p
    # Bound the exponent to avoid overflow for adversarial/malformed source data.
    z = max(-50.0, min(50.0, -scale * diff))
    home_share = 1.0 / (1.0 + math.exp(z))
    return rem * home_share * 100.0, draw_p * 100.0, rem * (1.0 - home_share) * 100.0



def _logit_probability(value, eps=1e-6):
    """Stable logit for probabilities expressed on the 0..1 scale."""
    try:
        p = float(value)
        if not math.isfinite(p):
            p = 1.0 / 3.0
    except (TypeError, ValueError):
        p = 1.0 / 3.0
    p = max(eps, min(1.0 - eps, p))
    return math.log(p / (1.0 - p))


def _sigmoid_stable(value):
    """Numerically stable logistic transform."""
    z = max(-35.0, min(35.0, float(value)))
    if z >= 0:
        ez = math.exp(-z)
        return 1.0 / (1.0 + ez)
    ez = math.exp(z)
    return ez / (1.0 + ez)


def _fit_multiclass_platt_calibrator(examples, min_samples=120, ridge=0.05, max_iter=25):
    """Fit one-vs-rest Platt scalers using only already-observed prequential forecasts.

    Each example is (three probabilities in 0..1, actual class 0/1/2). The
    calibration model is intended for the *next* fixture, never the fixtures
    used to fit it. Slopes are regularized toward 1 and intercepts toward 0 so
    small samples do not produce extreme corrections.
    """
    clean = []
    for item in examples or []:
        try:
            probs, actual = item
            actual = int(actual)
            vals = [float(probs[i]) for i in range(3)]
            if actual not in (0, 1, 2) or any(not math.isfinite(v) or v < 0 for v in vals):
                continue
            total = sum(vals)
            if total <= 0:
                continue
            vals = [max(1e-6, min(1.0 - 1e-6, v / total)) for v in vals]
            clean.append((vals, actual))
        except (TypeError, ValueError, IndexError, OverflowError):
            continue
    n = len(clean)
    identity = {"calibrated": False, "intercepts": [0.0, 0.0, 0.0],
                "slopes": [1.0, 1.0, 1.0], "n": n,
                "method": "identity: insufficient prequential history"}
    if n < int(min_samples):
        return identity

    intercepts, slopes = [], []
    ridge = max(0.001, min(2.0, float(ridge)))
    iterations = max(5, min(60, int(max_iter)))
    for class_idx in range(3):
        xs = [_logit_probability(probs[class_idx]) for probs, _ in clean]
        ys = [1.0 if actual == class_idx else 0.0 for _, actual in clean]
        a, b = 0.0, 1.0
        for _ in range(iterations):
            g_a = g_b = h_aa = h_ab = h_bb = 0.0
            for x, y in zip(xs, ys):
                q = _sigmoid_stable(a + b * x)
                w = max(1e-7, q * (1.0 - q))
                err = q - y
                g_a += err
                g_b += err * x
                h_aa += w
                h_ab += w * x
                h_bb += w * x * x
            g_a = g_a / n + 2.0 * ridge * a
            g_b = g_b / n + 2.0 * ridge * (b - 1.0)
            h_aa = h_aa / n + 2.0 * ridge
            h_ab = h_ab / n
            h_bb = h_bb / n + 2.0 * ridge
            det = h_aa * h_bb - h_ab * h_ab
            if det <= 1e-12:
                break
            step_a = (g_a * h_bb - g_b * h_ab) / det
            step_b = (g_b * h_aa - g_a * h_ab) / det
            a = max(-2.0, min(2.0, a - max(-0.25, min(0.25, step_a))))
            b = max(0.35, min(2.5, b - max(-0.25, min(0.25, step_b))))
            if abs(step_a) + abs(step_b) < 1e-6:
                break
        intercepts.append(a)
        slopes.append(b)
    return {"calibrated": True, "intercepts": intercepts, "slopes": slopes,
            "n": n, "method": "prequential one-vs-rest Platt scaling"}


def _apply_multiclass_platt_calibrator(probabilities, calibrator):
    """Apply a fitted three-class Platt calibrator and renormalize to 100%."""
    vals = []
    for i in range(3):
        try:
            value = float(probabilities[i])
            vals.append(value if math.isfinite(value) and value >= 0 else 0.0)
        except (TypeError, ValueError, IndexError):
            vals.append(0.0)
    total = sum(vals)
    if total <= 0:
        vals = [1.0 / 3.0] * 3
    else:
        vals = [max(1e-6, min(1.0 - 1e-6, value / total)) for value in vals]
    if not isinstance(calibrator, dict) or not calibrator.get("calibrated"):
        return tuple(vals)
    intercepts = calibrator.get("intercepts", [0.0, 0.0, 0.0])
    slopes = calibrator.get("slopes", [1.0, 1.0, 1.0])
    transformed = []
    try:
        for i in range(3):
            a = float(intercepts[i]); b = float(slopes[i])
            if not math.isfinite(a) or not math.isfinite(b):
                return tuple(vals)
            transformed.append(_sigmoid_stable(a + b * _logit_probability(vals[i])))
    except (TypeError, ValueError, IndexError):
        return tuple(vals)
    norm = sum(transformed)
    return tuple(value / norm for value in transformed) if norm > 0 else tuple(vals)


def _match_specific_draw_base(draw_model, fallback=0.30):
    """Use the pre-match Dixon-Coles draw probability as the draw prior for all factors.

    This propagates the Dixon-Coles estimate into the strength factors without
    imposing an upward 30% floor that would systematically overstate draws.
    The DC component is still included separately in the final blend.
    """
    try:
        value = float(draw_model.get("px", fallback * 100.0)) / 100.0
        if not math.isfinite(value):
            value = fallback
    except (AttributeError, TypeError, ValueError):
        value = fallback
    return max(0.16, min(0.42, value))


def _poisson_pmf(k, rate):
    """Poisson probability for a non-negative goal count."""
    try:
        k = int(k)
        rate = float(rate)
        if k < 0 or not math.isfinite(rate):
            return 0.0
        rate = max(0.05, min(rate, 5.0))
        return math.exp(-rate) * (rate ** k) / math.factorial(k)
    except (TypeError, ValueError, OverflowError):
        return 0.0


def dixon_coles_1x2(h_row, a_row, rho=-0.08, max_goals=8,
                    league_home_avg=1.25, league_away_avg=1.25):
    """Estimate 1X2 probabilities from attack/defence rates with low-score DC correction.

    Rates are shrunk toward conservative league-neutral priors to reduce noise
    when a team has played only a few home/away matches. No odds or current
    fixture result is used.
    """
    if not h_row or not a_row:
        return None
    try:
        def value(row, key, default=0.0):
            try:
                number = float(row.get(key, default))
                return max(0.0, number) if math.isfinite(number) else float(default)
            except (TypeError, ValueError):
                return float(default)

        h_att = value(h_row, "Home GF/G")
        a_def = value(a_row, "Away GA/G")
        a_att = value(a_row, "Away GF/G")
        h_def = value(h_row, "Home GA/G")
        h_n = value(h_row, "HP", value(h_row, "P", 0))
        a_n = value(a_row, "AP", value(a_row, "P", 0))

        raw_home = math.sqrt(max(0.05, h_att) * max(0.05, a_def))
        raw_away = math.sqrt(max(0.05, a_att) * max(0.05, h_def))
        h_reliability = h_n / (h_n + 8.0)
        a_reliability = a_n / (a_n + 8.0)
        # Shrink sparse team samples toward the competition's observed scoring
        # environment. Neutral defaults avoid granting the home side an automatic
        # scoring advantage when league-specific history is unavailable.
        league_home_avg = float(league_home_avg)
        league_away_avg = float(league_away_avg)
        if not math.isfinite(league_home_avg):
            league_home_avg = 1.25
        if not math.isfinite(league_away_avg):
            league_away_avg = 1.25
        league_home_avg = max(0.75, min(2.25, league_home_avg))
        league_away_avg = max(0.75, min(2.25, league_away_avg))
        rho = float(rho)
        if not math.isfinite(rho):
            rho = -0.08
        rho = max(-0.20, min(0.20, rho))
        max_goals = max(4, min(12, int(max_goals)))
        lam_home = h_reliability * raw_home + (1.0 - h_reliability) * league_home_avg
        lam_away = a_reliability * raw_away + (1.0 - a_reliability) * league_away_avg
        lam_home = max(0.25, min(3.5, lam_home))
        lam_away = max(0.25, min(3.5, lam_away))

        matrix = []
        for hg in range(max_goals + 1):
            row_probs = []
            for ag in range(max_goals + 1):
                tau = 1.0
                if hg == 0 and ag == 0:
                    tau = 1.0 - lam_home * lam_away * rho
                elif hg == 0 and ag == 1:
                    tau = 1.0 + lam_home * rho
                elif hg == 1 and ag == 0:
                    tau = 1.0 + lam_away * rho
                elif hg == 1 and ag == 1:
                    tau = 1.0 - rho
                probability = _poisson_pmf(hg, lam_home) * _poisson_pmf(ag, lam_away) * max(0.05, tau)
                row_probs.append(probability)
            matrix.append(row_probs)

        total = sum(sum(row) for row in matrix) or 1.0
        p_home = sum(matrix[hg][ag] for hg in range(max_goals + 1) for ag in range(max_goals + 1) if hg > ag) / total
        p_draw = sum(matrix[g][g] for g in range(max_goals + 1)) / total
        p_away = sum(matrix[hg][ag] for hg in range(max_goals + 1) for ag in range(max_goals + 1) if hg < ag) / total
        scorelines = sorted(
            ((matrix[hg][ag] / total, hg, ag) for hg in range(4) for ag in range(4) if hg == ag),
            reverse=True,
        )[:3]
        return {
            "p1": p_home * 100.0, "px": p_draw * 100.0, "p2": p_away * 100.0,
            "lambda_home": lam_home, "lambda_away": lam_away,
            "draw_scorelines": [(f"{hg}-{ag}", round(prob * 100.0, 1)) for prob, hg, ag in scorelines],
        }
    except (TypeError, ValueError, OverflowError):
        return None


def walk_forward_elo_backtest(matches, min_train=10):
    """League-isolated, leakage-safe, venue-neutral Elo benchmark.

    Every fixture on a calendar date is predicted before any result from that
    date updates ratings. Each league has independent team ratings and its own
    warm-up count. A fixed home-advantage constant is deliberately not used.
    """
    valid = []
    for row in matches:
        try:
            parsed = _parse_match_date(row.get("date"))
            hg, ag = map(int, str(row.get("ft", "")).split("-"))
            if (parsed and row.get("home") and row.get("away")
                    and hg >= 0 and ag >= 0):
                league = str(row.get("league") or "Unknown league")
                valid.append((parsed, league, row, hg, ag))
        except (TypeError, ValueError):
            continue
    if len(valid) <= min_train:
        return None
    valid.sort(key=lambda item: (item[0], item[1], str(item[2].get("home", ""))))

    ratings = {}
    league_matches_seen = {}
    scored = []
    idx = 0
    while idx < len(valid):
        day = valid[idx][0]
        batch = []
        while idx < len(valid) and valid[idx][0] == day:
            batch.append(valid[idx])
            idx += 1

        day_predictions = []
        for _, league, row, hg, ag in batch:
            home_key = (league, _norm_name(row["home"]))
            away_key = (league, _norm_name(row["away"]))
            rh = ratings.get(home_key, 1500.0)
            ra = ratings.get(away_key, 1500.0)
            probs = tuple(x / 100.0 for x in _symmetric_1x2_curve(
                (rh - ra) / 400.0, scale=1.35, base_draw=0.30
            ))
            actual = 0 if hg > ag else (1 if hg == ag else 2)
            if league_matches_seen.get(league, 0) >= min_train:
                day_predictions.append((probs, actual))

        # All results for the date are applied only after all predictions.
        for _, league, row, hg, ag in batch:
            home_key = (league, _norm_name(row["home"]))
            away_key = (league, _norm_name(row["away"]))
            rh = ratings.get(home_key, 1500.0)
            ra = ratings.get(away_key, 1500.0)
            expected_h = 1.0 / (1.0 + 10.0 ** ((ra - rh) / 400.0))
            score_h = 1.0 if hg > ag else (0.5 if hg == ag else 0.0)
            margin_mult = min(1.5, 1.0 + 0.15 * max(0, abs(hg - ag) - 1))
            ratings[home_key] = rh + 20.0 * margin_mult * (score_h - expected_h)
            ratings[away_key] = ra + 20.0 * margin_mult * ((1.0 - score_h) - (1.0 - expected_h))
            league_matches_seen[league] = league_matches_seen.get(league, 0) + 1
        scored.extend(day_predictions)

    if not scored:
        return None
    n = len(scored)
    correct = sum(max(range(3), key=lambda i: probs[i]) == actual for probs, actual in scored)
    brier = sum(
        sum((probs[i] - (1.0 if i == actual else 0.0)) ** 2 for i in range(3))
        for probs, actual in scored
    ) / n
    log_loss = -sum(math.log(max(1e-12, probs[actual])) for probs, actual in scored) / n
    return {
        "matches": n,
        "accuracy": correct / n * 100.0,
        "brier": brier,
        "log_loss": log_loss,
        "home_advantage_points": 0.0,
        "league_isolated": True,
    }



def walk_forward_draw_backtest(matches, min_train=40, max_goals=8):
    """Leakage-safe Dixon-Coles draw calibration across dated leagues/seasons.

    Every match on a calendar date is predicted from results strictly before
    that date. Results from the date are added only after all predictions for
    that date have been generated. Team histories are isolated by league.
    """
    valid = []
    for row in matches:
        try:
            hg, ag = map(int, str(row.get("ft", "")).split("-"))
            parsed = _parse_match_date(row.get("date"))
            if parsed and row.get("home") and row.get("away") and hg >= 0 and ag >= 0:
                valid.append((parsed, row, hg, ag))
        except (TypeError, ValueError):
            continue
    if len(valid) <= min_train:
        return None
    valid.sort(key=lambda item: item[0])

    # History shape: [home matches, away matches, home GF, home GA,
    # away GF, away GA, points, played, recent outcomes].
    history = {}
    league_goal_totals = {}
    league_match_counts = {}
    scored = []
    idx = 0
    while idx < len(valid):
        match_date = valid[idx][0]
        same_day = []
        while idx < len(valid) and valid[idx][0] == match_date:
            same_day.append(valid[idx])
            idx += 1

        day_predictions = []
        for _, row, hg, ag in same_day:
            league = str(row.get("league", "Unknown league"))
            home = row["home"]
            away = row["away"]
            hkey = (league, _norm_name(home))
            akey = (league, _norm_name(away))
            hs = history.get(hkey, {"hp": 0, "ap": 0, "hgf": 0, "hga": 0,
                                    "agf": 0, "aga": 0, "pts": 0, "p": 0})
            aws = history.get(akey, {"hp": 0, "ap": 0, "hgf": 0, "hga": 0,
                                     "agf": 0, "aga": 0, "pts": 0, "p": 0})

            # League scoring priors are estimated from earlier dates only.
            gt = league_goal_totals.get(league, {"home": 0.0, "away": 0.0, "n": 0})
            prior_n = 20.0
            league_home_avg = (gt["home"] + 1.25 * prior_n) / (gt["n"] + prior_n)
            league_away_avg = (gt["away"] + 1.25 * prior_n) / (gt["n"] + prior_n)
            h_home_n, a_away_n = hs["hp"], aws["ap"]
            h_home_gf = hs["hgf"] / h_home_n if h_home_n else league_home_avg
            h_home_ga = hs["hga"] / h_home_n if h_home_n else league_away_avg
            a_away_gf = aws["agf"] / a_away_n if a_away_n else league_away_avg
            a_away_ga = aws["aga"] / a_away_n if a_away_n else league_home_avg
            hrow = {"Home GF/G": h_home_gf, "Home GA/G": h_home_ga, "HP": h_home_n}
            arow = {"Away GF/G": a_away_gf, "Away GA/G": a_away_ga, "AP": a_away_n}
            dc = dixon_coles_1x2(hrow, arow, max_goals=max_goals,
                                  league_home_avg=league_home_avg,
                                  league_away_avg=league_away_avg)
            if dc and league_match_counts.get(league, 0) >= min_train:
                p_draw = max(0.001, min(0.999, dc["px"] / 100.0))
                actual_draw = 1 if hg == ag else 0
                day_predictions.append((p_draw, actual_draw, league))

        # No same-day result enters another same-day prediction.
        for _, row, hg, ag in same_day:
            league = str(row.get("league", "Unknown league"))
            home, away = row["home"], row["away"]
            hs = history.setdefault((league, _norm_name(home)), {"hp": 0, "ap": 0, "hgf": 0,
                "hga": 0, "agf": 0, "aga": 0, "pts": 0, "p": 0})
            aws = history.setdefault((league, _norm_name(away)), {"hp": 0, "ap": 0, "hgf": 0,
                "hga": 0, "agf": 0, "aga": 0, "pts": 0, "p": 0})
            hs["hp"] += 1; hs["hgf"] += hg; hs["hga"] += ag; hs["p"] += 1
            aws["ap"] += 1; aws["agf"] += ag; aws["aga"] += hg; aws["p"] += 1
            gt = league_goal_totals.setdefault(league, {"home": 0.0, "away": 0.0, "n": 0})
            gt["home"] += hg; gt["away"] += ag; gt["n"] += 1
            league_match_counts[league] = league_match_counts.get(league, 0) + 1
        scored.extend(day_predictions)

    evaluated = scored
    if not evaluated:
        return None
    n = len(evaluated)
    brier = sum((p - y) ** 2 for p, y, _ in evaluated) / n
    eps = 1e-9
    log_loss = -sum(y * math.log(max(eps, p)) + (1-y) * math.log(max(eps, 1-p))
                    for p, y, _ in evaluated) / n
    observed = sum(y for _, y, _ in evaluated) / n
    mean_predicted = sum(p for p, _, _ in evaluated) / n
    bins = []
    for lo in (0.0, .10, .20, .30, .40, .50):
        hi = lo + .10
        bucket = [(p, y) for p, y, _ in evaluated if lo <= p < hi or (hi > .59 and p <= 1.0 and lo <= p <= hi)]
        if bucket:
            bins.append({"Draw probability band": f"{lo:.0%}–{hi:.0%}", "Matches": len(bucket),
                         "Mean predicted draw %": round(sum(p for p, _ in bucket) / len(bucket) * 100, 1),
                         "Actual draw %": round(sum(y for _, y in bucket) / len(bucket) * 100, 1)})

    league_rows = []
    for league in sorted({lg for _, _, lg in evaluated}):
        subset = [(p, y) for p, y, lg in evaluated if lg == league]
        if len(subset) < 5:
            continue
        league_rows.append({"League": league, "Matches": len(subset),
                            "Predicted draw %": round(sum(p for p, _ in subset) / len(subset) * 100, 1),
                            "Actual draw %": round(sum(y for _, y in subset) / len(subset) * 100, 1),
                            "Draw Brier": round(sum((p-y)**2 for p, y in subset) / len(subset), 4)})
    return {"matches": n, "brier": brier, "log_loss": log_loss,
            "observed_draw_pct": observed * 100, "predicted_draw_pct": mean_predicted * 100,
            "bins": bins, "leagues": league_rows}


def _parse_match_date(raw):
    """Parse common football-data dates and ISO dates/timestamps safely."""
    if raw is None:
        return None
    if isinstance(raw, datetime):
        if raw.tzinfo is not None:
            return raw.astimezone(timezone.utc).date()
        return raw.date()
    if isinstance(raw, date):
        return raw
    text = str(raw).strip()
    if not text:
        return None
    # ISO 8601, including timestamps with Z or timezone offsets.
    iso_text = text.replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(iso_text)
        if parsed.tzinfo is not None:
            parsed = parsed.astimezone(timezone.utc)
        return parsed.date()
    except ValueError:
        pass
    for fmt in ("%d/%m/%y", "%d/%m/%Y", "%Y%m%d", "%m/%d/%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None



def _recent_h2h_matches(rows, home_team, away_team, before_date=None, limit=None):
    """Filter and chronologically sort prior H2H rows; newest meetings are last."""
    selected = []
    cutoff = _parse_match_date(before_date) if before_date is not None else None
    for row in rows or []:
        try:
            match_date = _parse_match_date(row.get("date"))
            if match_date is None or (cutoff is not None and match_date >= cutoff):
                continue
            direct = _teams_equal(home_team, row.get("home", "")) and _teams_equal(away_team, row.get("away", ""))
            reverse = _teams_equal(away_team, row.get("home", "")) and _teams_equal(home_team, row.get("away", ""))
            if direct or reverse:
                selected.append((match_date, row))
        except (AttributeError, TypeError):
            continue
    selected.sort(key=lambda item: item[0])
    result = [row for _, row in selected]
    return result[-int(limit):] if limit is not None and int(limit) > 0 else result


@st.cache_data(ttl=3600, show_spinner=False)
def walk_forward_full_model_backtest(matches, min_train=40):
    """Backtest the full odds-free 1X2 blend with strict chronological updates.

    All matches on the same date are predicted before any result from that date
    updates team histories. League histories are kept separate.
    """
    valid = []
    for row in matches:
        try:
            parsed = _parse_match_date(row.get("date"))
            hg, ag = map(int, str(row.get("ft", "")).split("-"))
            if parsed and row.get("home") and row.get("away") and hg >= 0 and ag >= 0:
                valid.append((parsed, row, hg, ag))
        except (TypeError, ValueError):
            continue
    if len(valid) <= min_train:
        return None
    valid.sort(key=lambda item: item[0])

    def new_stats():
        return {"hp": 0, "ap": 0, "hgf": 0, "hga": 0, "agf": 0, "aga": 0,
                "pts": 0, "p": 0, "hpts": 0, "apts": 0, "elo": 1500.0, "form": []}

    history, h2h, scored = {}, {}, []
    # Calibration samples contain only predictions that were made before their
    # results became known. Same-day samples are added after that date's batch.
    calibration_history = {}
    calibration_models_running = {}
    calibration_fit_sizes = {}
    raw_scored = []
    league_outcome_counts = {}
    league_goal_totals = {}
    league_match_counts = {}
    idx = 0
    while idx < len(valid):
        day = valid[idx][0]
        batch = []
        while idx < len(valid) and valid[idx][0] == day:
            batch.append(valid[idx]); idx += 1
        day_predictions = []
        day_raw_predictions = []
        day_calibration_examples = []
        for _, row, hg, ag in batch:
            league, home, away = str(row.get("league", "Unknown league")), row["home"], row["away"]
            hs = history.get((league, _norm_name(home)), new_stats())
            aws = history.get((league, _norm_name(away)), new_stats())
            hn, an = hs["hp"], aws["ap"]
            # Estimate league scoring baselines from earlier matches only. A
            # modest prior stabilizes the first few rounds without assuming
            # that home scoring must exceed away scoring by a fixed amount.
            gt = league_goal_totals.get(league, {"home": 0.0, "away": 0.0, "n": 0})
            prior_n = 20.0
            league_home_avg = (gt["home"] + 1.25 * prior_n) / (gt["n"] + prior_n)
            league_away_avg = (gt["away"] + 1.25 * prior_n) / (gt["n"] + prior_n)
            h_att0 = hs["hgf"] / hn if hn else league_home_avg
            h_def0 = hs["hga"] / hn if hn else league_away_avg
            a_att0 = aws["agf"] / an if an else league_away_avg
            a_def0 = aws["aga"] / an if an else league_home_avg
            hr, ar = hn/(hn+8.0), an/(an+8.0)
            h_att = hr*h_att0+(1-hr)*league_home_avg
            h_def = hr*h_def0+(1-hr)*league_away_avg
            a_att = ar*a_att0+(1-ar)*league_away_avg
            a_def = ar*a_def0+(1-ar)*league_home_avg
            # Equal cold-start priors prevent the home side receiving an
            # artificial points-per-game or venue-PpG head start.
            h_ppg = hs["pts"]/hs["p"] if hs["p"] else 1.35
            a_ppg = aws["pts"]/aws["p"] if aws["p"] else 1.35
            h_home_ppg = hs["hpts"]/hn if hn else 1.35
            a_away_ppg = aws["apts"]/an if an else 1.35
            prior_counts = league_outcome_counts.get(league, [1.0, 1.0, 1.0])
            outcome_total = sum(prior_counts)
            league_home_ppg = (3.0 * prior_counts[0] + prior_counts[1]) / outcome_total
            league_away_ppg = (3.0 * prior_counts[2] + prior_counts[1]) / outcome_total
            attack_strength_diff = (h_att / max(league_home_avg, .5)) - (a_att / max(league_away_avg, .5))
            defence_strength_diff = (a_def / max(league_home_avg, .5)) - (h_def / max(league_away_avg, .5))
            venue_strength_diff = (h_home_ppg / max(league_home_ppg, .5)) - (a_away_ppg / max(league_away_ppg, .5))
            hrow = {"Home GF/G":h_att,"Home GA/G":h_def,"HP":hn}
            arow = {"Away GF/G":a_att,"Away GA/G":a_def,"AP":an}
            dc = dixon_coles_1x2(
                hrow, arow, league_home_avg=league_home_avg,
                league_away_avg=league_away_avg,
            )
            match_draw_base = _match_specific_draw_base(dc, fallback=0.30)
            feature_diffs = [
                (.18, attack_strength_diff, 1.25, match_draw_base),
                (.18, defence_strength_diff, 1.25, match_draw_base),
                (.12, venue_strength_diff, 1.45, match_draw_base),
                (.20, (hs["elo"]-aws["elo"])/400.0, 1.35, match_draw_base),
                (.10, (h_ppg-a_ppg)/2.0, 1.25, match_draw_base),
            ]
            factors = [(w, _symmetric_1x2_curve(d, scale=sc, base_draw=bd)) for w,d,sc,bd in feature_diffs]
            hp_form, ap_form = hs["form"][-5:], aws["form"][-5:]
            if hp_form and ap_form:
                points = {"W":3,"D":1,"L":0}
                hform = sum(points[x] for x in hp_form)/len(hp_form)
                aform = sum(points[x] for x in ap_form)/len(ap_form)
                factors.append((.12, _symmetric_1x2_curve((hform-aform)/2, scale=1.25, base_draw=match_draw_base)))
            hkey = (league, _norm_name(home), _norm_name(away))
            akey = (league, _norm_name(away), _norm_name(home))
            meetings = (h2h.get(hkey, []) + h2h.get(akey, []))[-5:]
            if meetings:
                hw = dr = aw = 0
                for mh, ma, gh, ga in meetings:
                    if gh == ga:
                        dr += 1
                    elif mh == home:
                        hw += 1 if gh > ga else 0
                        aw += 1 if gh < ga else 0
                    else:
                        hw += 1 if gh < ga else 0
                        aw += 1 if gh > ga else 0
                den = len(meetings)+3.0
                factors.append((.02, ((hw+1)/den*100, (dr+1)/den*100, (aw+1)/den*100)))
            if dc:
                factors = list(factors)
                # Dixon-Coles receives a meaningful draw-sensitive role; with
                # the other base weights totalling 0.92 this is ~17.9% of the blend.
                factors.append((.20, (dc["p1"],dc["px"],dc["p2"])))
            tw = sum(w for w,_ in factors) or 1.0
            probs = tuple(max(1e-6, sum(w/tw * vals[i] for w,vals in factors)/100.0) for i in range(3))
            norm = sum(probs)
            probs = tuple(v/norm for v in probs)
            # Walk-forward prior calibration: blend a modest league outcome-rate
            # prior learned strictly from earlier results. Dirichlet smoothing
            # avoids extreme priors in small samples and reduces systematic
            # home/away base-rate bias without looking ahead.
            prior_counts = league_outcome_counts.get(league, [1.0, 1.0, 1.0])
            prior_total = sum(prior_counts)
            league_prior = tuple(v / prior_total for v in prior_counts)
            # Keep the league outcome prior as a light calibration anchor. It
            # must not wash out fixture-specific low-scoring draw evidence.
            calibration_strength = min(0.10, 0.10 * prior_total / (prior_total + 120.0))
            probs = tuple((1.0-calibration_strength)*probs[i] + calibration_strength*league_prior[i] for i in range(3))
            probs_total = sum(probs) or 1.0
            probs = tuple(v/probs_total for v in probs)
            raw_probs = probs
            actual = 0 if hg>ag else (1 if hg==ag else 2)
            if league_match_counts.get(league, 0) >= min_train:
                prior_calibration_rows = calibration_history.get(league, [])
                prior_n = len(prior_calibration_rows)
                last_fit_n = calibration_fit_sizes.get(league, 0)
                # Refit every 25 new prior forecasts to keep multi-season
                # backtests responsive. A fit is still based exclusively on
                # forecasts/results from dates before the current date.
                if prior_n >= 120 and (
                    league not in calibration_models_running or prior_n - last_fit_n >= 25
                ):
                    calibration_models_running[league] = _fit_multiclass_platt_calibrator(
                        prior_calibration_rows, min_samples=120
                    )
                    calibration_fit_sizes[league] = prior_n
                calibrator = calibration_models_running.get(league)
                calibrated_probs = _apply_multiclass_platt_calibrator(raw_probs, calibrator)
                day_predictions.append((calibrated_probs, actual, league))
                day_raw_predictions.append((raw_probs, actual, league))
                day_calibration_examples.append((league, raw_probs, actual))

        # Update only after all fixtures on this date have been predicted.
        for _, row, hg, ag in batch:
            league, home, away = str(row.get("league", "Unknown league")), row["home"], row["away"]
            hs = history.setdefault((league,_norm_name(home)), new_stats())
            aws = history.setdefault((league,_norm_name(away)), new_stats())
            rh, ra = hs["elo"], aws["elo"]
            eh = 1.0 / (1.0 + 10.0 ** ((ra - rh) / 400.0)); ea = 1.0 - eh
            sh = 1.0 if hg>ag else (.5 if hg==ag else 0.0); sa = 1-sh
            mult = min(1.5, 1+.15*max(0,abs(hg-ag)-1))
            hs["elo"] = rh + 20*mult*(sh-eh); aws["elo"] = ra + 20*mult*(sa-ea)
            hs["hp"] += 1; hs["hgf"] += hg; hs["hga"] += ag
            aws["ap"] += 1; aws["agf"] += ag; aws["aga"] += hg
            hs["p"] += 1; aws["p"] += 1
            if hg>ag:
                hs["pts"] += 3; hs["hpts"] += 3; hs["form"].append("W"); aws["form"].append("L")
            elif hg<ag:
                aws["pts"] += 3; aws["apts"] += 3; hs["form"].append("L"); aws["form"].append("W")
            else:
                hs["pts"] += 1; aws["pts"] += 1; hs["hpts"] += 1; aws["apts"] += 1
                hs["form"].append("D"); aws["form"].append("D")
            h2h.setdefault((league,_norm_name(home),_norm_name(away)), []).append((home,away,hg,ag))
            counts = league_outcome_counts.setdefault(league, [1.0, 1.0, 1.0])
            counts[0 if hg > ag else (1 if hg == ag else 2)] += 1.0
            gt = league_goal_totals.setdefault(league, {"home": 0.0, "away": 0.0, "n": 0})
            gt["home"] += hg
            gt["away"] += ag
            gt["n"] += 1
            league_match_counts[league] = league_match_counts.get(league, 0) + 1
        scored.extend(day_predictions)
        raw_scored.extend(day_raw_predictions)
        # Fit/update only after every fixture on this date has been predicted.
        for league, raw_probs, actual in day_calibration_examples:
            calibration_history.setdefault(league, []).append((raw_probs, actual))

    evaluated = scored
    if not evaluated:
        return None
    n = len(evaluated)
    actual_counts = [sum(actual == i for _, actual, _ in evaluated) for i in range(3)]
    actual_rates = [count / n for count in actual_counts]
    majority_baseline_accuracy = max(actual_rates) * 100.0
    majority_baseline_label = ("Home" , "Draw", "Away")[max(range(3), key=lambda i: actual_rates[i])]
    climatology_brier = 1.0 - sum(rate * rate for rate in actual_rates)
    climatology_log_loss = -sum(rate * math.log(max(rate, 1e-12)) for rate in actual_rates)
    correct = sum(max(range(3), key=lambda i: p[i]) == actual for p,actual,_ in evaluated)
    brier = sum(sum((p[i]-(1.0 if i==actual else 0.0))**2 for i in range(3)) for p,actual,_ in evaluated)/n
    eps = 1e-12
    log_loss = -sum(math.log(max(eps,p[actual])) for p,actual,_ in evaluated)/n

    # Three-way random benchmark: one reproducible, uniformly random pick
    # (Home/Draw/Away) per evaluated match. The theoretical expected accuracy
    # is 1/3; uniform-probability scoring benchmarks are also reported.
    rng = random.Random(20261231)
    random_picks = [rng.randrange(3) for _ in evaluated]
    random_correct = sum(pick == actual for pick, (_, actual, _) in zip(random_picks, evaluated))
    random_counts = [random_picks.count(i) for i in range(3)]
    random_brier_expected = 2.0 / 3.0
    random_log_loss_expected = math.log(3.0)
    outcome_rows = []
    predicted_classes = [max(range(3), key=lambda i: p[i]) for p, _, _ in evaluated]
    draw_predicted_count = sum(predicted == 1 for predicted in predicted_classes)
    actual_draw_count = sum(actual == 1 for _, actual, _ in evaluated)
    draw_true_positive = sum(predicted == 1 and actual == 1
                             for predicted, (_, actual, _) in zip(predicted_classes, evaluated))
    draw_precision = (draw_true_positive / draw_predicted_count * 100.0
                      if draw_predicted_count else 0.0)
    draw_recall = (draw_true_positive / actual_draw_count * 100.0
                   if actual_draw_count else 0.0)
    confusion = [[0, 0, 0] for _ in range(3)]  # rows=actual, columns=predicted
    for (_, actual, _), predicted_class in zip(evaluated, predicted_classes):
        confusion[actual][predicted_class] += 1
    for outcome, label in enumerate(("Home win", "Draw", "Away win")):
        actual_count = sum(confusion[outcome])
        predicted_count = sum(confusion[row][outcome] for row in range(3))
        true_positive = confusion[outcome][outcome]
        recall = true_positive / actual_count * 100.0 if actual_count else 0.0
        precision = true_positive / predicted_count * 100.0 if predicted_count else 0.0
        outcome_rows.append({"Outcome":label, "Actual matches":actual_count,
                             "Predicted as most likely":predicted_count,
                             "Predicted frequency":round(predicted_count/n*100,1),
                             "Precision":round(precision,1), "Recall":round(recall,1)})
    confusion_rows = []
    for actual_idx, actual_label in enumerate(("Actual home", "Actual draw", "Actual away")):
        confusion_rows.append({"Actual / Predicted": actual_label,
                               "Home win": confusion[actual_idx][0],
                               "Draw": confusion[actual_idx][1],
                               "Away win": confusion[actual_idx][2]})
    bins=[]
    for lo,hi in ((0,.4),(.4,.5),(.5,.6),(.6,.7),(.7,1.001)):
        bucket=[(max(p), actual==max(range(3),key=lambda i:p[i])) for p,actual,_ in evaluated if lo <= max(p) < hi]
        if bucket:
            bins.append({"Top probability band":f"{lo:.0%}–{min(hi,1):.0%}","Matches":len(bucket),
                         "Mean top probability":round(sum(x for x,_ in bucket)/len(bucket)*100,1),
                         "Top-pick hit rate":round(sum(y for _,y in bucket)/len(bucket)*100,1)})
    leagues=[]
    for league in sorted({lg for _,_,lg in evaluated}):
        sub=[(p,a) for p,a,l in evaluated if l==league]
        if len(sub)>=20:
            leagues.append({"League":league,"Matches":len(sub),
                            "Accuracy":round(sum(max(range(3),key=lambda i:p[i])==a for p,a in sub)/len(sub)*100,1),
                            "Brier":round(sum(sum((p[i]-(1.0 if i==a else 0.0))**2 for i in range(3)) for p,a in sub)/len(sub),4)})
    raw_accuracy = (sum(max(range(3), key=lambda i: p[i]) == actual
                        for p, actual, _ in raw_scored) / len(raw_scored) * 100.0
                    if raw_scored else 0.0)
    raw_brier = (sum(sum((p[i]-(1.0 if i == actual else 0.0))**2 for i in range(3))
                     for p, actual, _ in raw_scored) / len(raw_scored)
                 if raw_scored else 0.0)
    raw_log_loss = (-sum(math.log(max(eps, p[actual])) for p, actual, _ in raw_scored)
                     / len(raw_scored) if raw_scored else 0.0)
    calibration_models = {
        league: _fit_multiclass_platt_calibrator(examples, min_samples=120)
        for league, examples in calibration_history.items()
    }
    return {"matches":n,"accuracy":correct/n*100,"brier":brier,"log_loss":log_loss,
            "raw_accuracy": raw_accuracy, "raw_brier": raw_brier,
            "raw_log_loss": raw_log_loss,
            "calibration_models": calibration_models,
            "calibration_method": "prequential one-vs-rest Platt scaling",
            "random_accuracy":random_correct/n*100,
            "random_counts":random_counts,
            "random_expected_accuracy":100.0/3.0,
            "draw_predicted_count":draw_predicted_count,
            "actual_draw_count":actual_draw_count,
            "draw_prediction_precision":draw_precision,
            "draw_prediction_recall":draw_recall,
            "majority_baseline_accuracy":majority_baseline_accuracy,
            "majority_baseline_label":majority_baseline_label,
            "climatology_brier":climatology_brier,
            "climatology_log_loss":climatology_log_loss,
            "random_brier":random_brier_expected,
            "random_log_loss":random_log_loss_expected,
            "outcomes":outcome_rows,"confusion":confusion_rows,
            "confidence_bins":bins,"leagues":leagues}


def classify_prediction_confidence(probabilities):
    """Describe strength of the leading outcome without implying certainty."""
    labels = ("HOME WIN (1)", "DRAW (X)", "AWAY WIN (2)")
    ordered = sorted(enumerate(probabilities), key=lambda item: item[1], reverse=True)
    winner_idx, top = ordered[0]
    second = ordered[1][1]
    gap = top - second
    if top < 45 or gap < 7:
        level = "Highly competitive — no clear prediction"
        color = "warning"
    elif top >= 60:
        level = "Strong favourite"
        color = "success"
    elif top >= 50:
        level = "Moderate favourite"
        color = "info"
    else:
        level = "Slight favourite"
        color = "secondary"
    return {"label": labels[winner_idx], "probability": top, "gap": gap, "level": level, "color": color}

def apply_match_intelligence(probabilities, context):
    """Apply small, transparent pre-match context adjustments to 1X2 probabilities.

    Context inputs are manually verified by the user. Managerial changes reduce
    confidence (shrink toward a neutral prior); they do not automatically favour
    either team. Market prices are deliberately not used here.
    """
    eps = 1e-6
    probs = [max(eps, float(x) / 100.0) for x in probabilities]
    total = sum(probs)
    probs = [x / total for x in probs]
    logits = [math.log(x) for x in probs]

    # Signed home-v-away evidence. Effects are intentionally capped and modest.
    abs_home = max(0, min(5, int(context.get("home_key_absences", 0))))
    abs_away = max(0, min(5, int(context.get("away_key_absences", 0))))
    rest_home = max(0, min(14, float(context.get("home_rest_days", 5))))
    rest_away = max(0, min(14, float(context.get("away_rest_days", 5))))
    lineup_edge = max(-3.0, min(3.0, float(context.get("lineup_edge", 0.0))))
    xgf_h = context.get("home_xgf")
    xga_h = context.get("home_xga")
    xgf_a = context.get("away_xgf")
    xga_a = context.get("away_xga")

    shift = (abs_away - abs_home) * 0.075
    shift += (rest_home - rest_away) * 0.025
    shift += lineup_edge * 0.10
    xg_used = all(v is not None for v in (xgf_h, xga_h, xgf_a, xga_a))
    if xg_used:
        net_h = float(xgf_h) - float(xga_h)
        net_a = float(xgf_a) - float(xga_a)
        xg_edge = max(-1.5, min(1.5, net_h - net_a))
        shift += xg_edge * 0.12
        total_xg = float(xgf_h) + float(xgf_a)
        # A low combined scoring expectation modestly increases draw likelihood.
        logits[1] += max(-0.12, min(0.12, (2.35 - total_xg) * 0.10))

    shift = max(-0.65, min(0.65, shift))
    logits[0] += shift
    logits[2] -= shift

    # A new manager is not inherently positive. Treat it as uncertainty and
    # shrink toward a neutral 1X2 prior rather than inventing a directional edge.
    manager_change = bool(context.get("home_new_manager")) or bool(context.get("away_new_manager"))
    if manager_change:
        shrink = 0.12
        neutral = [1.0 / 3.0] * 3
        raw = [math.exp(x - max(logits)) for x in logits]
        z = sum(raw)
        raw = [x / z for x in raw]
        raw = [(1 - shrink) * raw[i] + shrink * neutral[i] for i in range(3)]
        logits = [math.log(max(eps, x)) for x in raw]

    exps = [math.exp(x - max(logits)) for x in logits]
    z = sum(exps)
    adjusted = [x / z * 100.0 for x in exps]
    rounded = _fair_round_100(*adjusted)
    return {
        "probabilities": rounded,
        "home_away_logit_shift": round(shift, 3),
        "manager_uncertainty_applied": manager_change,
        "xg_context_used": xg_used,
        "context_summary": {
            "home_key_absences": abs_home, "away_key_absences": abs_away,
            "home_rest_days": rest_home, "away_rest_days": rest_away,
            "lineup_edge": lineup_edge,
        },
    }


def market_probability_comparison(decimal_odds):
    """Return margin-removed 1X2 market probabilities for comparison only."""
    try:
        inv = [1.0 / max(float(decimal_odds[k]), 1.01) for k in ("ms1", "ms0", "ms2")]
        total = sum(inv)
        if total <= 0:
            return None
        return tuple(round(x / total * 100.0, 1) for x in inv)
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        return None


def estimate_odds_from_standings(h_row, a_row):
    if not (h_row and a_row):
        return 2.60, 3.25, 2.60, 1.85, 1.85
    try:
        p1, px, p2 = _symmetric_1x2_curve(float(h_row["Home PPG"]) - float(a_row["Away PPG"]))
        margin = 1.05
        est_1 = round(max(1.15, min(15.0, 1.0 / ((p1 / 100.0) * margin))), 2)
        est_x = round(max(2.50, min(7.50, 1.0 / ((px / 100.0) * margin))), 2)
        est_2 = round(max(1.15, min(15.0, 1.0 / ((p2 / 100.0) * margin))), 2)
        exp_g = (
            float(h_row["Home GF/G"]) + float(a_row["Away GA/G"]) +
            float(a_row["Away GF/G"]) + float(h_row["Home GA/G"])
        ) / 2.0
        over_p = max(0.25, min(0.75, 0.50 + (exp_g - 2.55) * 0.22))
        est_o25 = round(max(1.25, min(4.50, 1.0 / (over_p * margin))), 2)
        est_u25 = round(max(1.25, min(4.50, 1.0 / ((1.0 - over_p) * margin))), 2)
        return est_1, est_x, est_2, est_u25, est_o25
    except Exception:
        return 2.60, 3.25, 2.60, 1.85, 1.85


def find_similar_matches(pool, target_odds, limit=50):
    """Return the nearest real same-league matches by margin-removed 1X2 prices.

    Similarity is measured in implied-probability space, not raw decimal odds.
    Historical rows do not need fabricated O/U prices to qualify.
    """
    if not pool or not isinstance(target_odds, dict) or limit <= 0:
        return []

    def fair_1x2(row):
        try:
            inv = [1.0 / float(row[k]) for k in ("ms1", "ms0", "ms2")]
            if not all(math.isfinite(v) and v > 0 for v in inv):
                return None
            total = sum(inv)
            if total <= 0:
                return None
            return tuple(v / total for v in inv)
        except (KeyError, TypeError, ValueError, ZeroDivisionError):
            return None

    target = fair_1x2(target_odds)
    if target is None:
        return []
    scored = []
    for row in pool:
        values = fair_1x2(row)
        if values is None:
            continue
        distance = math.sqrt(sum((x - y) ** 2 for x, y in zip(values, target)) / 3.0)
        scored.append((distance, 1.0 / (distance + 0.01), row))
    scored.sort(key=lambda item: item[0])
    return [(weight, row) for _, weight, row in scored[:int(limit)]]



def compute_match_metrics(
    weighted_matches, current_odds, h_row=None, a_row=None, h2h_list=None,
    has_live_odds=True, custom_weights=None, league_baselines=None,
    league_outcome_counts=None, multiclass_calibration=None,
):
    """Compute odds-independent 1X2 probabilities and separate goal summaries.

    1X2 uses attack, defence, venue splits, recent form, Elo, overall record,
    recent H2H, a Dixon-Coles scoreline layer, and a smoothed league outcome
    prior based only on matches dated before the selected fixture. Bookmaker
    prices and similar-odds outcomes are never used as 1X2 inputs.
    """
    o25_hits = o35_hits = o45_hits = btts_hits = total_goals = 0
    table_rows = []
    def display_price(value):
        try:
            number = float(value)
            return f"{number:.2f}" if math.isfinite(number) and number > 1.0 else "-"
        except (TypeError, ValueError):
            return "-"
    for idx, (_, r) in enumerate(weighted_matches, start=1):
        try:
            hg, ag = map(int, r["ft"].split("-"))
        except (KeyError, TypeError, ValueError):
            continue
        goals = hg + ag
        total_goals += goals
        is_o25, is_o35, is_o45 = goals >= 3, goals >= 4, goals >= 5
        o25_hits += int(is_o25); o35_hits += int(is_o35); o45_hits += int(is_o45)
        btts_hits += int(hg > 0 and ag > 0)
        table_rows.append({
            "#": idx, "Home": r.get("home", "-"), "Away": r.get("away", "-"),
            "1": display_price(r.get("ms1")), "X": display_price(r.get("ms0")),
            "2": display_price(r.get("ms2")), "U 2.5": display_price(r.get("u25")),
            "O 2.5": display_price(r.get("o25")), "HT": r.get("ht", "-"), "FT": r.get("ft", "-"),
            "2.5 O/U": "OVER" if is_o25 else "UNDER", "3.5 O/U": "OVER" if is_o35 else "UNDER",
            "4.5 O/U": "OVER" if is_o45 else "UNDER",
        })

    # Proposed weights; H2H is deliberately small and capped to recent meetings.
    defaults = {"attack": .18, "defence": .18, "venue": .12, "form": .12,
                "elo": .20, "overall": .10, "h2h": .02}
    weights = {}
    for key, default_weight in defaults.items():
        try:
            candidate = float((custom_weights or {}).get(key, default_weight))
            weights[key] = min(1.0, max(0.0, candidate)) if math.isfinite(candidate) else default_weight
        except (TypeError, ValueError, AttributeError):
            weights[key] = default_weight

    baselines = league_baselines if isinstance(league_baselines, dict) else {}
    def safe_baseline(key, fallback):
        try:
            value = float(baselines.get(key, fallback))
            return max(0.5, min(3.5, value)) if math.isfinite(value) else fallback
        except (TypeError, ValueError):
            return fallback
    base_hg = safe_baseline("home_goals", 1.25)
    base_ag = safe_baseline("away_goals", 1.25)
    base_hppg = safe_baseline("home_ppg", 1.35)
    base_appg = safe_baseline("away_ppg", 1.35)

    # Estimate the fixture-specific low-score draw tendency before constructing
    # the strength factors, so a genuine DC draw signal is not capped at 30%.
    draw_model = dixon_coles_1x2(
        h_row, a_row, league_home_avg=base_hg, league_away_avg=base_ag
    )
    match_draw_base = _match_specific_draw_base(draw_model, fallback=0.30)

    factors = []
    if h_row and a_row:
        def num(row, key, fallback=0.0):
            try:
                value = float(row.get(key, fallback))
                return value if math.isfinite(value) else fallback
            except (TypeError, ValueError, AttributeError):
                return fallback

        # Home attack against away defence, and away attack against home defence.
        home_attack = num(h_row, "Home GF/G")
        away_attack = num(a_row, "Away GF/G")
        home_defence = num(h_row, "Home GA/G")
        away_defence = num(a_row, "Away GA/G")
        # If the competition has no usable pre-match history, start from
        # symmetric priors rather than injecting a fixed home-favourite bias.
        # Compare each team with the relevant venue baseline. This prevents
        # league-wide home advantage from being counted again as team strength.
        attack_diff = (home_attack / base_hg) - (away_attack / base_ag)
        defence_diff = (away_defence / base_hg) - (home_defence / base_ag)
        venue_is_proxy = (
            "overall stats proxy" in str(h_row.get("Venue Split Source", "")).lower()
            or "overall stats proxy" in str(a_row.get("Venue Split Source", "")).lower()
        )
        venue_diff = 0.0 if venue_is_proxy else (
            (num(h_row, "Home PPG") / base_hppg) - (num(a_row, "Away PPG") / base_appg)
        )
        overall_diff = (num(h_row, "PPG") - num(a_row, "PPG")) / 2.0
        elo_diff = (num(h_row, "Elo", 1500) - num(a_row, "Elo", 1500)) / 400.0

        feature_specs = [
            ("Attack strength", "attack", attack_diff, 1.25),
            ("Defensive strength", "defence", defence_diff, 1.25),
            ("Home/away performance", "venue", venue_diff, 1.45),
            ("Elo opponent-adjusted strength", "elo", elo_diff, 1.35),
            ("Overall season performance", "overall", overall_diff, 1.25),
        ]
        for label, key, diff, scale in feature_specs:
            if weights[key] > 0:
                probs = _symmetric_1x2_curve(diff, scale=scale, base_draw=match_draw_base)
                factors.append((label, weights[key], probs))

        hf = h_row.get("Last 5", "-").split()
        af = a_row.get("Last 5", "-").split()
        if weights["form"] > 0 and hf and af and hf != ["-"] and af != ["-"]:
            points = {"W": 3, "D": 1, "L": 0}
            h_form = sum(points.get(x, 0) for x in hf) / max(1, len(hf))
            a_form = sum(points.get(x, 0) for x in af) / max(1, len(af))
            factors.append(("Recent form (last five)", weights["form"],
                            _symmetric_1x2_curve((h_form - a_form) / 2.0, scale=1.25, base_draw=match_draw_base)))

    # Recent H2H only: at most five matches, with a low default weight.
    if h2h_list and h_row and a_row and weights["h2h"] > 0:
        recent = h2h_list[-5:]
        hw = dr = aw = 0
        for m in recent:
            try:
                hg, ag = map(int, m.get("ft", m.get("FT", "0-0")).split("-"))
                mh, ma = m.get("home", m.get("Home", "")), m.get("away", m.get("Away", ""))
                if hg == ag:
                    dr += 1
                elif (_teams_equal(h_row["Team"], mh) and hg > ag) or (_teams_equal(h_row["Team"], ma) and ag > hg):
                    hw += 1
                elif (_teams_equal(a_row["Team"], mh) and hg > ag) or (_teams_equal(a_row["Team"], ma) and ag > hg):
                    aw += 1
            except (TypeError, ValueError):
                continue
        meetings = hw + dr + aw
        if meetings:
            denom = meetings + 3.0
            factors.append(("Recent head-to-head (max five)", weights["h2h"],
                            ((hw + 1) / denom * 100, (dr + 1) / denom * 100, (aw + 1) / denom * 100)))

    # Dedicated low-score draw layer. It is independent of bookmaker odds and
    # historical similar-odds outcomes; its evidence comes from attack/defence rates.
    if draw_model:
        # Give the scoreline model a meaningful draw-sensitive contribution.
        # Since the base factor weights total 0.92, 0.20 here is ~17.9% after
        # normalization; empirical holdout calibration should govern later tuning.
        factors = list(factors)
        factors.append(("Dixon-Coles low-score model", 0.20,
                        (draw_model["p1"], draw_model["px"], draw_model["p2"])))

    if factors:
        total_weight = sum(w for _, w, _ in factors) or 1.0
        p_raw = [sum((w / total_weight) * probs[i] for _, w, probs in factors) for i in range(3)]
        p1, px, p2 = _fair_round_100(*p_raw)
        breakdown = []
        for label, weight, probs in factors:
            b1, bx, b2 = _fair_round_100(*probs)
            breakdown.append({"Factor": label, "Weight": f"{weight / total_weight * 100:.1f}%",
                              "1": f"{b1}%", "X": f"{bx}%", "2": f"{b2}%"})
    else:
        p1, px, p2 = 34, 33, 33
        breakdown = [{"Factor": "Insufficient team-performance data", "Weight": "100%", "1": "34%", "X": "33%", "2": "33%"}]

    outcome_prior = None
    outcome_prior_strength = 0.0
    if league_outcome_counts is not None:
        try:
            counts = [max(1.0, float(league_outcome_counts[i])) for i in range(3)]
            if all(math.isfinite(x) for x in counts):
                counts_total = sum(counts)
                outcome_prior = [x / counts_total * 100.0 for x in counts]
                # Light league-rate shrinkage calibrates the overall base rate
                # without suppressing a match-specific DC draw signal.
                outcome_prior_strength = min(0.10, 0.10 * counts_total / (counts_total + 120.0))
                base_probs = [p1 / 100.0, px / 100.0, p2 / 100.0]
                blended = [
                    (1.0 - outcome_prior_strength) * base_probs[i]
                    + outcome_prior_strength * (outcome_prior[i] / 100.0)
                    for i in range(3)
                ]
                p1, px, p2 = _fair_round_100(*blended)
                # Report the final effective contribution rather than leaving
                # the performance factors summing to 100% after a prior blend.
                for row in breakdown:
                    try:
                        old_weight = float(str(row["Weight"]).rstrip("%"))
                        row["Weight"] = f"{old_weight * (1.0 - outcome_prior_strength):.1f}%"
                    except (TypeError, ValueError, KeyError):
                        continue
                reported_base_weight = sum(
                    float(str(row["Weight"]).rstrip("%")) for row in breakdown
                )
                reported_prior_weight = max(0.0, 100.0 - reported_base_weight)
                prior_1, prior_x, prior_2 = _fair_round_100(*outcome_prior)
                breakdown.append({
                    "Factor": "League outcome prior (past results only)",
                    "Weight": f"{reported_prior_weight:.1f}%",
                    "1": f"{prior_1}%", "X": f"{prior_x}%", "2": f"{prior_2}%",
                })
        except (TypeError, ValueError, IndexError, OverflowError):
            outcome_prior = None
            outcome_prior_strength = 0.0

    pre_calibration = (p1 / 100.0, px / 100.0, p2 / 100.0)
    calibrated_probs = _apply_multiclass_platt_calibrator(
        pre_calibration, multiclass_calibration
    )
    p1, px, p2 = _fair_round_100(*(value * 100.0 for value in calibrated_probs))
    calibration_applied = bool(
        isinstance(multiclass_calibration, dict)
        and multiclass_calibration.get("calibrated")
    )
    if calibration_applied:
        breakdown.append({
            "Factor": "Prequential probability calibration",
            "Weight": "Post-process",
            "1": f"{p1}%", "X": f"{px}%", "2": f"{p2}%",
        })

    valid_n = len(table_rows)
    goal_rate = lambda hits: (hits, round(hits / valid_n * 100)) if valid_n else (0, None)
    return {
        "total": valid_n, "p1": p1, "px": px, "p2": p2,
        "o25": goal_rate(o25_hits),
        "o35": goal_rate(o35_hits),
        "o45": goal_rate(o45_hits),
        "btts": goal_rate(btts_hits),
        "goal_stats_available": valid_n > 0,
        "avg_goals": (total_goals / valid_n) if valid_n else None,
        "table_rows": table_rows, "breakdown": breakdown,
        "draw_model": draw_model,
        "similarity_basis": "verified market 1X2 prices" if has_live_odds else "estimated/manual 1X2 price profile",
        "outcome_prior": outcome_prior,
        "outcome_prior_strength": outcome_prior_strength,
        "multiclass_calibration": multiclass_calibration,
        "calibration_applied": calibration_applied,
        "calibration_training_examples": (multiclass_calibration or {}).get("n", 0),
        "draw_level": ("Strong draw candidate" if px >= 30 else ("Draw possibility" if px >= 25 else "Lower draw expectation")),
    }

# ==========================================
# 4. EXPORT HELPERS & DATE / LEAGUE / TEAM SEARCH UI
# ==========================================
def convert_to_csv(rows):
    """Export rows with potentially different schemas without dropping columns."""
    buf = io.StringIO()
    if not rows:
        return ""

    # Some historical rows and the current-match row may contain different
    # fields (for example, source/provenance metadata). Build a stable union
    # of keys across every row so DictWriter never raises extrasaction errors.
    fieldnames = []
    seen = set()
    for row in rows:
        for key in row.keys():
            if key not in seen:
                seen.add(key)
                fieldnames.append(key)

    writer = csv.DictWriter(buf, fieldnames=fieldnames, extrasaction="ignore", restval="-")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def generate_match_pdf(home_team, away_team, league_name, match_date_str, display_rows, res, primary_pick, secondary_note):
    """Build a landscape A4 PDF report matching the comparison table and English summary card."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=24, rightMargin=24, topMargin=24, bottomMargin=24)
    styles = getSampleStyleSheet()
    safe_home = xml_escape(str(home_team).upper())
    safe_away = xml_escape(str(away_team).upper())
    safe_league = xml_escape(str(league_name))
    safe_date = xml_escape(str(match_date_str))
    safe_primary = xml_escape(str(primary_pick))
    safe_secondary = xml_escape(str(secondary_note))
    story = [
        Paragraph(f"<b>Analysis Room | {safe_home} vs {safe_away}</b>", styles["Title"]),
        Paragraph(f"Competition: {safe_league} &nbsp;|&nbsp; Date: {safe_date}", styles["Normal"]),
        Spacer(1, 12),
    ]
    if display_rows:
        headers = list(dict.fromkeys(key for row in display_rows for key in row.keys()))
        table_data = [headers] + [[str(row.get(h, "-")) for h in headers] for row in display_rows]
        tbl = Table(table_data, repeatRows=1)
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2937")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, colors.HexColor("#f8fafc")]),
            ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#fef3c7")),
            ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ]))
        story.extend([tbl, Spacer(1, 14)])
    o25_cnt, o25_pct = res["o25"]
    o35_cnt, o35_pct = res["o35"]
    o45_cnt, o45_pct = res["o45"]
    tot = res["total"]
    summary_lines = [f"<b>MATCH SUMMARY: {safe_home} - {safe_away}</b>"]
    if tot:
        summary_lines.extend([
            f"• <b>OVER 2.5 GOALS:</b> {o25_cnt}/{tot} ({o25_pct}%)",
            f"• <b>OVER 3.5 GOALS:</b> {o35_cnt}/{tot} ({o35_pct}%)",
            f"• <b>OVER 4.5 GOALS:</b> {o45_cnt}/{tot} ({o45_pct}%)",
            f"• <b>GOAL AVERAGE:</b> {res['avg_goals']:.2f}",
        ])
    else:
        summary_lines.append("• <b>HISTORICAL GOAL COMPARISON:</b> Not available — no valid same-league matches in the selected historical sample.")
    if str(primary_pick).startswith("LIVE MATCH"):
        summary_lines.append("• <b>1X2 FORECAST:</b> Withheld — no in-play model is configured.")
    else:
        summary_lines.append(
            f"• <b>ODDS-INDEPENDENT 1X2 SPLIT:</b> 1: {res['p1']}% &nbsp;|&nbsp; X: {res['px']}% &nbsp;|&nbsp; 2: {res['p2']}%"
        )
    summary_lines.append(f"• <b>PRIMARY EXPECTATION:</b> {safe_primary} — {safe_secondary}")
    for line in summary_lines:
        story.extend([Paragraph(line, styles["Normal"]), Spacer(1, 5)])
    if res.get("breakdown"):
        story.extend([Spacer(1, 10), Paragraph("<b>1X2 Model Weight Breakdown</b>", styles["Heading3"])])
        b_headers = list(res["breakdown"][0].keys())
        b_data = [b_headers] + [[str(r.get(h, "-")) for h in b_headers] for r in res["breakdown"]]
        b_tbl = Table(b_data, repeatRows=1)
        b_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#334155")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("ALIGN", (1, 0), (-1, -1), "CENTER"),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
        ]))
        story.append(b_tbl)
    doc.build(story)
    return buf.getvalue()


st.title("⚽ Analysis Room")
st.caption(f"Model build: {APP_BUILD_ID} · Extended multi-division H2H archive · Dixon–Coles draw probability propagated without an artificial 30% floor · League-outcome shrinkage capped at 10%")
refresh_col, _ = st.columns([1, 5])
if refresh_col.button("↻ Refresh provider data", key="refresh_provider_data"):
    st.cache_data.clear()
    st.rerun()
# Apply navigation changes BEFORE creating the date_input widget.
# Streamlit does not allow changing a widget's keyed session_state after
# that widget has already been instantiated during the current run.
_pending_match_date = st.session_state.pop("_pending_match_date_picker", None)
if _pending_match_date is not None:
    st.session_state["match_date_picker"] = _pending_match_date

status = check_primary_sources()
if status["Sofascore"]:
    st.caption("🟢 SofaScore scheduled-events connectivity check passed. Fixture and odds availability is still verified separately for each league and match.")
else:
    st.caption("🟡 SofaScore connectivity check failed. The app will attempt ESPN fixtures, Football-Data.co.uk history, and dated Mackolik odds where those sources are configured and responding.")
st.caption("Provider note: Oddstake and The Odds API are not currently wired into this build. Transfermarkt is not treated as date-specific fixture or odds evidence.")

with st.container(border=True):
    col_date, col_league = st.columns([1, 2])
    selected_date = col_date.date_input("Match Date", value=datetime.now(timezone.utc).date(), key="match_date_picker")
    selected_league = col_league.selectbox("Select League (1st & 2nd Divisions Globally)", list(LEAGUES.keys()), index=0)

    # Find the next date with a scheduled fixture so users can review matches
    # without manually selecting both clubs. Search is bounded to avoid long waits.
    next_col, hint_col = st.columns([1, 2])
    if next_col.button("➡️ Review next match", use_container_width=True, key="review_next_match"):
        found_date = None
        found_fixtures = []
        with st.spinner("Searching upcoming fixtures for this league..."):
            for day_offset in range(0, 31):
                candidate_date = selected_date + timedelta(days=day_offset)
                candidate_iso = candidate_date.strftime("%Y-%m-%d")
                candidate_yyyymmdd = candidate_date.strftime("%Y%m%d")
                candidate_fixtures = fetch_fixtures_for_league(
                    selected_league, candidate_yyyymmdd, candidate_iso
                )
                if candidate_fixtures:
                    found_date = candidate_date
                    found_fixtures = candidate_fixtures
                    break
        if found_date is not None:
            # Defer the widget-key update until the next rerun, before date_input
            # is instantiated. This avoids StreamlitWidgetAlreadyInstantiatedError.
            st.session_state["_pending_match_date_picker"] = found_date
            st.session_state["next_match_notice"] = (
                f"Next available fixture found: {found_fixtures[0]['home']} vs "
                f"{found_fixtures[0]['away']} on {found_date.strftime('%d %b %Y')}."
            )
            st.rerun()
        else:
            st.session_state["next_match_notice"] = (
                "No fixtures were found for this league in the next 30 days. "
                "You can still choose teams manually."
            )
    if st.session_state.get("next_match_notice"):
        hint_col.caption(st.session_state.pop("next_match_notice"))

    date_yyyymmdd = selected_date.strftime("%Y%m%d")
    date_iso = selected_date.strftime("%Y-%m-%d")
    day_fixtures = fetch_fixtures_for_league(selected_league, date_yyyymmdd, date_iso)
    league_rows = fetch_historical_odds_for_league(selected_league)
    _, _, kind, ss_code = LEAGUES[selected_league]
    # Strict as-of-date rule: no result dated on or after the selected fixture
    # may influence its standings, form, Elo or historical comparisons.
    selected_cutoff = selected_date
    dated_prior_rows = [
        r for r in league_rows
        if _parse_match_date(r.get("date")) is not None
        and _parse_match_date(r.get("date")) < selected_cutoff
    ]
    dated_prior_rows.sort(key=lambda r: _parse_match_date(r.get("date")))
    if dated_prior_rows:
        if kind == "euro":
            asof_season = dated_prior_rows[-1].get("season", "")
            current_matches = [r for r in dated_prior_rows if r.get("season") == asof_season]
        else:
            current_matches = dated_prior_rows[-306:]
        standings = build_standings_from_matches(current_matches)
    elif selected_date > datetime.now(timezone.utc).date():
        # Current standings are acceptable only for a strictly future fixture.
        # For today's fixtures, withhold all same-day matches because kickoff
        # order may be unavailable and current tables could contain later results.
        standings = fetch_soccerstats_standings(ss_code)
    else:
        standings = []
    team_set = set(fetch_all_teams_in_league(selected_league))
    for s in standings:
        team_set.add(s["Team"])
    for fx in day_fixtures:
        team_set.add(fx["home"])
        team_set.add(fx["away"])
    all_league_teams = sorted(team_set) if team_set else ["Home Team", "Away Team"]
    fixture_options = [fx["label"] for fx in day_fixtures] + ["✍️ Search / Select Any Teams in League"]
    chosen_label = st.selectbox(
        f"Available Matches on {selected_date.strftime('%d %b %Y')} ({len(day_fixtures)} scheduled)",
        fixture_options, index=0,
    )
    selected_fx = None
    if chosen_label != "✍️ Search / Select Any Teams in League":
        selected_fx = day_fixtures[fixture_options.index(chosen_label)]
    tc1, tc2 = st.columns(2)
    def_h = all_league_teams.index(selected_fx["home"]) if (selected_fx and selected_fx["home"] in all_league_teams) else 0
    def_a = all_league_teams.index(selected_fx["away"]) if (selected_fx and selected_fx["away"] in all_league_teams) else min(1, len(all_league_teams) - 1)
    home_team = tc1.selectbox("Home Team (Search Bar)", all_league_teams, index=def_h)
    away_team = tc2.selectbox("Away Team (Search Bar)", all_league_teams, index=def_a)
    if _teams_equal(home_team, away_team):
        st.error("Choose two different teams before generating a match prediction.")
        st.stop()
    now_utc = datetime.now(timezone.utc)
    historical_or_started = selected_date < now_utc.date()
    if selected_fx and (selected_fx.get("completed") or selected_fx.get("in_progress")):
        historical_or_started = True
    if selected_fx and selected_date == now_utc.date():
        kickoff_label = str(selected_fx.get("kickoff", ""))
        try:
            kickoff_clock = datetime.strptime(kickoff_label, "%H:%M UTC").time()
            kickoff_utc = datetime.combine(selected_date, kickoff_clock, tzinfo=timezone.utc)
            if kickoff_utc <= now_utc:
                historical_or_started = True
        except ValueError:
            pass
    if historical_or_started:
        automated_team_news = {
            "available": False, "licence_required": False,
            "status": "Team news withheld for retrospective or already-started fixtures",
            "home": {"predicted": [], "confirmed": [], "news": [], "missing": []},
            "away": {"predicted": [], "confirmed": [], "news": [], "missing": []},
            "lineups_confirmed": False,
        }
    else:
        with st.spinner("Checking automated team news and starting-XI data..."):
            automated_team_news = fetch_automated_team_intelligence(date_iso, home_team, away_team)
    h_row = next((s for s in standings if _teams_equal(home_team, s["Team"])), None)
    a_row = next((s for s in standings if _teams_equal(away_team, s["Team"])), None)
    estimated_prices = estimate_odds_from_standings(h_row, a_row)
    if selected_fx and selected_fx["has_live"]:
        def_1, def_x, def_2 = selected_fx["ms1"], selected_fx["ms0"], selected_fx["ms2"]
        def_u25 = selected_fx.get("u25") or estimated_prices[3]
        def_o25 = selected_fx.get("o25") or estimated_prices[4]
        st.success(f"Verified 1X2 market odds loaded from: {selected_fx.get('odds_source', selected_fx.get('provider', 'External provider'))}")
        if not selected_fx.get("has_live_ou"):
            st.caption("The provider did not supply verified Over/Under 2.5 prices; those two starting values are model estimates.")
    else:
        def_1, def_x, def_2, def_u25, def_o25 = estimate_odds_from_standings(h_row, a_row)
        if selected_fx:
            if h_row and a_row:
                st.warning("Verified bookmaker 1X2 odds are unavailable for this match/date. The displayed starting prices are estimates from the available standings, not live market odds. You can edit them manually.")
            else:
                st.warning("Verified bookmaker 1X2 odds and reliable standings are unavailable. Neutral fallback prices are shown for manual editing; they are not model forecasts or market odds.")
        else:
            if h_row and a_row:
                st.warning("No fixture/market odds were matched. Starting prices are estimates from standings, not bookmaker odds.")
            else:
                st.warning("No fixture, verified odds, or reliable standings were matched. Neutral fallback prices are shown for manual editing; they are not forecasts or market odds.")
    oc1, oc2, oc3, oc4, oc5 = st.columns(5)
    ms1 = oc1.number_input("1", min_value=1.01, value=float(def_1), step=0.05)
    ms0 = oc2.number_input("X", min_value=1.01, value=float(def_x), step=0.05)
    ms2 = oc3.number_input("2", min_value=1.01, value=float(def_2), step=0.05)
    u25 = oc4.number_input("2.5 UNDER", min_value=1.01, value=float(def_u25), step=0.05)
    o25 = oc5.number_input("2.5 OVER", min_value=1.01, value=float(def_o25), step=0.05)
    provider_prices = None
    if selected_fx and selected_fx.get("has_live"):
        provider_prices = (selected_fx.get("ms1"), selected_fx.get("ms0"), selected_fx.get("ms2"))
    try:
        has_live = bool(provider_prices and all(
            value is not None and math.isclose(float(value), float(source_value), rel_tol=0.0, abs_tol=0.001)
            for value, source_value in zip((ms1, ms0, ms2), provider_prices)
        ))
    except (TypeError, ValueError):
        has_live = False
    if selected_fx and selected_fx.get("has_live") and not has_live:
        st.caption("The provider's 1X2 prices were edited. Current historical similarity and market comparison are treated as manual-price analysis, not verified market odds.")
    odds_input_label = (
        selected_fx.get("odds_source", "Verified market") if has_live
        else ("MANUALLY EDITED / ESTIMATED INPUT" if selected_fx and selected_fx.get("has_live")
              else "MODEL ESTIMATE / MANUAL INPUT")
    )
    sample_n = st.slider("Historical Similar-Odds Matches to Compare", min_value=5, max_value=50, value=50, step=5)
    with st.expander("🎛️ Adjust Model Weights (Optional)", expanded=False):
        use_custom_w = st.checkbox("Use custom factor weights", value=False)
        st.caption("1X2 probabilities are independent of bookmaker odds and similar-match final scores.")
        st.caption("Weights are normalized across available factors. Odds and similar-match scores never enter 1X2.")
        wc1, wc2, wc3 = st.columns(3)
        w_attack = wc1.slider("Attack strength %", 0, 100, 20, 5)
        w_defence = wc1.slider("Defensive strength %", 0, 100, 20, 5)
        w_venue = wc2.slider("Home/away performance %", 0, 100, 20, 5)
        w_form = wc2.slider("Recent form %", 0, 100, 15, 5)
        w_elo = wc3.slider("Elo team strength %", 0, 100, 15, 5)
        w_overall = wc3.slider("Overall season %", 0, 100, 5, 5)
        w_h2h = wc3.slider("Recent H2H %", 0, 100, 5, 5)

custom_weights = None
if use_custom_w:
    custom_weights = {
        "attack": w_attack / 100.0, "defence": w_defence / 100.0,
        "venue": w_venue / 100.0, "form": w_form / 100.0,
        "elo": w_elo / 100.0, "overall": w_overall / 100.0,
        "h2h": w_h2h / 100.0,
    }

# Match intelligence inputs are deliberately explicit: only enter information
# that has been checked from reliable team news. No unsupported live data is invented.
with st.expander("🧠 Match Intelligence & Team News (optional)", expanded=False):
    st.caption("Enter verified pre-match information. These inputs make small, transparent adjustments to the football model. Leave unknown values at their defaults; bookmaker odds are never used as model inputs.")
    mi1, mi2 = st.columns(2)
    home_new_manager = mi1.checkbox(f"{home_team}: new manager recently appointed", key="mi_home_manager")
    away_new_manager = mi2.checkbox(f"{away_team}: new manager recently appointed", key="mi_away_manager")
    mi3, mi4 = st.columns(2)
    home_key_absences = mi3.number_input(f"{home_team}: key players unavailable", min_value=0, max_value=5, value=0, step=1, key="mi_home_absences")
    away_key_absences = mi4.number_input(f"{away_team}: key players unavailable", min_value=0, max_value=5, value=0, step=1, key="mi_away_absences")
    mi5, mi6 = st.columns(2)
    home_rest_days = mi5.number_input(f"{home_team}: days since last match", min_value=0, max_value=14, value=5, step=1, key="mi_home_rest")
    away_rest_days = mi6.number_input(f"{away_team}: days since last match", min_value=0, max_value=14, value=5, step=1, key="mi_away_rest")
    lineup_edge = st.slider("Confirmed line-up strength advantage (home minus away)", min_value=-3.0, max_value=3.0, value=0.0, step=0.5, help="Use -3 if the away XI is substantially stronger, +3 if the home XI is substantially stronger, and 0 if unknown.", key="mi_lineup_edge")
    st.markdown("**Recent expected-goals data (optional)**")
    st.caption("Enter each team's average xG for and xG against over a consistent recent sample, ideally the last five league matches. Leave blank if you do not have reliable data.")
    xg1, xg2, xg3, xg4 = st.columns(4)
    home_xgf_raw = xg1.text_input(f"{home_team} xG for", placeholder="e.g. 1.45", key="mi_home_xgf")
    home_xga_raw = xg2.text_input(f"{home_team} xG against", placeholder="e.g. 1.10", key="mi_home_xga")
    away_xgf_raw = xg3.text_input(f"{away_team} xG for", placeholder="e.g. 1.30", key="mi_away_xgf")
    away_xga_raw = xg4.text_input(f"{away_team} xG against", placeholder="e.g. 1.35", key="mi_away_xga")


def _optional_float(value):
    try:
        if not str(value).strip():
            return None
        number = float(value)
        return number if math.isfinite(number) else None
    except (TypeError, ValueError):
        return None

# Only count provider-reported regulars missing when that side's current XI is confirmed.
# Predicted/previous XIs never trigger automatic absence penalties.
_auto_home_missing = (len(automated_team_news.get("home", {}).get("missing", []))
                       if automated_team_news.get("home", {}).get("confirmed") else 0)
_auto_away_missing = (len(automated_team_news.get("away", {}).get("missing", []))
                       if automated_team_news.get("away", {}).get("confirmed") else 0)
match_context = {
    "home_new_manager": home_new_manager,
    "away_new_manager": away_new_manager,
    "home_key_absences": max(int(home_key_absences), min(5, _auto_home_missing)),
    "away_key_absences": max(int(away_key_absences), min(5, _auto_away_missing)),
    "home_rest_days": home_rest_days,
    "away_rest_days": away_rest_days,
    "lineup_edge": lineup_edge,
    "home_xgf": _optional_float(home_xgf_raw),
    "home_xga": _optional_float(home_xga_raw),
    "away_xgf": _optional_float(away_xgf_raw),
    "away_xga": _optional_float(away_xga_raw),
}

# Automated team-news and predicted-vs-confirmed XI comparison.
with st.expander("🤖 Automated Team News & Predicted / Confirmed Starting XI", expanded=True):
    st.caption("Footy Ferret (footyferret.com) is the configured team-news source. Its free API terms exclude betting analysis, so this integration remains disabled unless a suitable licence is obtained and FOOTYFERRET_BETTING_LICENSE=1 is configured. Confirmed and projected XIs are never inferred from missing data.")
    if automated_team_news.get("available"):
        st.success(f"{automated_team_news.get('status')} · Last data update: {automated_team_news.get('updated_utc') or 'not supplied'}")
        for side_key, side_name in (("home", home_team), ("away", away_team)):
            side_data = automated_team_news.get(side_key, {})
            st.markdown(f"**{side_name}**")
            predicted = side_data.get("predicted", [])
            confirmed = side_data.get("confirmed", [])
            if predicted:
                st.write("Predicted XI (previous available team selection — projection, not a confirmed team sheet):")
                st.write(", ".join(predicted))
            else:
                st.info("Predicted XI unavailable from the automatic source.")
            if confirmed:
                st.write("Confirmed starting XI:")
                st.write(", ".join(confirmed))
            else:
                st.warning("Confirmed starting XI has not been published or is not available for this fixture.")
            if predicted and confirmed:
                comparison = _lineup_comparison(predicted, confirmed)
                st.write(f"XI changes versus previous selection: **{comparison['changes'] if comparison['changes'] is not None else 'N/A'}**")
                if comparison["added"]:
                    st.caption("New starters: " + ", ".join(comparison["added"]))
                if comparison["dropped"]:
                    st.caption("Previous starters not starting: " + ", ".join(comparison["dropped"]))
            if side_data.get("missing"):
                st.write("Regular starters not named in the available selection: " + ", ".join(side_data["missing"]))
            if side_data.get("news"):
                for fact in side_data["news"]:
                    st.caption("Team news: " + fact)
            if side_data.get("lineup_timestamp"):
                st.caption("Lineup data timestamp: " + str(side_data["lineup_timestamp"]))
        if automated_team_news.get("match_url"):
            st.markdown(f"Source record: [Footy Ferret match page]({automated_team_news['match_url']})")
    else:
        if historical_or_started:
            st.warning("Automatic team news and confirmed XIs are withheld for retrospective or already-started fixtures to prevent hindsight leakage.")
        elif automated_team_news.get("licence_required"):
            st.warning("Automatic lineup feed is disabled pending an appropriate provider licence. No lineup or absence adjustment has been applied.")
        else:
            st.warning("No matching Footy Ferret fixture/team-news record was found. The model will not assume that either squad is full strength.")
        st.markdown("Source and licence: [Footy Ferret API terms](https://footyferret.com/data-licence)")

# ==========================================
# 5. EXECUTE ANALYSIS & RENDER ENGLISH CARD LAYOUT
# ==========================================
with st.spinner("Calculating odds-independent 1X2 probabilities and separate goal summaries..."):
    # Historical comparisons are also cut off before kickoff; otherwise a
    # retrospective query could quietly use later matches as its evidence pool.
    # Historical similar-odds goal comparisons are competition-specific.
    # Do not silently pad a small league sample with unrelated competitions.
    pool = [
        r for r in league_rows
        if _parse_match_date(r.get("date")) is not None
        and _parse_match_date(r.get("date")) < selected_date
    ]
    # Start with the selected competition's loaded history. If fewer than five
    # meetings are available, broaden to all Football-Data divisions in the same
    # country and an older H2H-only archive. This archive is never used for form,
    # standings, or calibration training.
    h2h_lookup_rows = league_rows
    h2h_archive_status = "Selected-competition history"
    h2h_matches = _recent_h2h_matches(
        h2h_lookup_rows, home_team, away_team, before_date=selected_date
    )
    if len(h2h_matches) < 5 and " - " in selected_league:
        h2h_country = selected_league.split(" - ", 1)[0]
        try:
            extended_h2h_rows = fetch_h2h_archive_for_country(h2h_country)
            if extended_h2h_rows:
                h2h_lookup_rows = _merge_h2h_history(league_rows, extended_h2h_rows)
                h2h_matches = _recent_h2h_matches(
                    h2h_lookup_rows, home_team, away_team, before_date=selected_date
                )
                h2h_archive_status = f"{h2h_country} league archive (multiple divisions; up to 10 seasons)"
            else:
                h2h_archive_status = "Extended historical archive returned no usable match rows"
        except Exception as exc:
            h2h_archive_status = f"Extended H2H archive unavailable ({type(exc).__name__})"
    # Keep the user-facing table focused on the most recent 20 prior meetings.
    h2h_matches = h2h_matches[-20:]
    target_odds = {"ms1": ms1, "ms0": ms0, "ms2": ms2, "u25": u25, "o25": o25}
    similar = find_similar_matches(pool, target_odds, limit=sample_n)
    # Estimate competition venue baselines from results strictly before the
    # selected fixture. This removes the old hard-coded 1.55 vs 1.15 PPG prior
    # that could favour the home side even with equal team strength.
    prior_scores = []
    for prior_match in dated_prior_rows:
        try:
            phg, pag = map(int, str(prior_match.get("ft", "")).split("-"))
            prior_scores.append((phg, pag))
        except (TypeError, ValueError):
            continue
    league_outcome_counts = [1.0, 1.0, 1.0]  # symmetric Dirichlet smoothing
    for prior_match in dated_prior_rows:
        try:
            phg, pag = map(int, str(prior_match.get("ft", "")).split("-"))
            if phg >= 0 and pag >= 0:
                league_outcome_counts[0 if phg > pag else (1 if phg == pag else 2)] += 1.0
        except (TypeError, ValueError):
            continue
    if prior_scores:
        prior_n = len(prior_scores)
        home_ppg_base = sum(3 if hg > ag else (1 if hg == ag else 0) for hg, ag in prior_scores) / prior_n
        away_ppg_base = sum(3 if ag > hg else (1 if hg == ag else 0) for hg, ag in prior_scores) / prior_n
        league_baselines = {
            "home_goals": sum(hg for hg, _ in prior_scores) / prior_n,
            "away_goals": sum(ag for _, ag in prior_scores) / prior_n,
            "home_ppg": home_ppg_base,
            "away_ppg": away_ppg_base,
        }
    else:
        league_baselines = {"home_goals": 1.25, "away_goals": 1.25,
                           "home_ppg": 1.35, "away_ppg": 1.35}
    # Build a calibration model solely from out-of-sample forecasts whose
    # fixtures are strictly earlier than the selected date. Cached by data.
    calibration_history_bt = walk_forward_full_model_backtest(dated_prior_rows, min_train=40)
    multiclass_calibration = (
        calibration_history_bt.get("calibration_models", {}).get(selected_league)
        if calibration_history_bt else None
    )
    res = compute_match_metrics(
        similar, target_odds, h_row=h_row, a_row=a_row,
        h2h_list=h2h_matches, has_live_odds=has_live,
        custom_weights=custom_weights, league_baselines=league_baselines,
        league_outcome_counts=league_outcome_counts,
        multiclass_calibration=multiclass_calibration,
    )
    base_1x2 = (res["p1"], res["px"], res["p2"])
    context_result = apply_match_intelligence(base_1x2, match_context)
    res["base_probabilities"] = base_1x2
    res["context_adjustment"] = context_result
    res["p1"], res["px"], res["p2"] = context_result["probabilities"]
    if res.get("calibration_applied"):
        st.caption(
            "1X2 probabilities include a league-specific calibration fitted on "
            f"{res.get('calibration_training_examples', 0)} earlier out-of-sample forecasts. "
            "No results from the selected date or later are used."
        )
    else:
        st.caption(
            "Historical probability calibration is not yet available for this league "
            "(insufficient earlier out-of-sample forecasts); raw model probabilities are shown."
        )
    if context_result["home_away_logit_shift"] != 0 or context_result["manager_uncertainty_applied"] or context_result["xg_context_used"]:
        res["breakdown"].append({
            "Factor": "Verified match-context adjustment",
            "Weight": "Applied after base model",
            "1": f"{res['p1']}%", "X": f"{res['px']}%", "2": f"{res['p2']}%",
        })

display_rows = list(res["table_rows"])
display_rows.append({
    "#": len(display_rows) + 1, "Home": home_team, "Away": away_team,
    "1": f"{ms1:.2f}", "X": f"{ms0:.2f}", "2": f"{ms2:.2f}",
    "U 2.5": f"{u25:.2f}", "O 2.5": f"{o25:.2f}", "HT": "-",
    "FT": (f"{selected_fx['home_score']}-{selected_fx['away_score']}" if selected_fx and selected_fx.get("completed") else "-"),
    "2.5 O/U": ("OVER" if selected_fx and selected_fx.get("completed") and (selected_fx["home_score"] + selected_fx["away_score"]) >= 3 else ("UNDER" if selected_fx and selected_fx.get("completed") else "-")),
    "3.5 O/U": ("OVER" if selected_fx and selected_fx.get("completed") and (selected_fx["home_score"] + selected_fx["away_score"]) >= 4 else ("UNDER" if selected_fx and selected_fx.get("completed") else "-")),
    "4.5 O/U": ("OVER" if selected_fx and selected_fx.get("completed") and (selected_fx["home_score"] + selected_fx["away_score"]) >= 5 else ("UNDER" if selected_fx and selected_fx.get("completed") else "-")),
    "Match Status": ("COMPLETED" if selected_fx and selected_fx.get("completed") else (selected_fx.get("status", "Scheduled") if selected_fx else "Manual selection")),
    "Odds Source": odds_input_label,
})
st.dataframe(display_rows, use_container_width=True, hide_index=True)

with st.container(border=True):
    st.markdown(f"### ⚽ {home_team.upper()} – {away_team.upper()}")
    is_completed = bool(selected_fx and selected_fx.get("completed"))
    is_in_progress = bool(selected_fx and selected_fx.get("in_progress") and not is_completed)

    if is_completed:
        hg = int(selected_fx["home_score"])
        ag = int(selected_fx["away_score"])
        actual_result, actual_goals, total_actual_goals = _actual_match_summary(hg, ag)
        st.caption(f"Match status: {selected_fx.get('status') or 'Finished'}")
        st.markdown(f"## {home_team} **{hg} – {ag}** {away_team}")
        result_col, goals_col = st.columns(2)
        result_col.metric("Actual 1X2 result", actual_result)
        goals_col.metric("Actual goals result", actual_goals)
        st.info(
            f"This match is completed. The final score was {hg}-{ag} ({total_actual_goals} total goals). "
            "The app is showing the actual result, not a pre-match prediction."
        )
        st.caption("Historical similar-match statistics are not presented as the outcome of this completed fixture.")
    elif is_in_progress:
        live_score = ""
        if selected_fx.get("home_score") is not None and selected_fx.get("away_score") is not None:
            live_score = f" Current score: {selected_fx['home_score']}-{selected_fx['away_score']}."
        st.warning(
            f"This match is in progress ({selected_fx.get('status') or 'live'}).{live_score} "
            "The app does not have an in-play model, so it is withholding a pre-match prediction rather than presenting stale probabilities as live advice."
        )
    else:
        o25_cnt, o25_pct = res["o25"]
        o35_cnt, o35_pct = res["o35"]
        o45_cnt, o45_pct = res["o45"]
        tot = res["total"]
        if tot:
            if o25_cnt == tot:
                st.write(f"At least 3 goals were scored in all **{tot}** past same-league matches with a similar 1X2 price profile.")
            else:
                st.write(f"At least 3 goals were scored in **{o25_cnt} of the last {tot}** past same-league matches with a similar 1X2 price profile.")
            st.markdown(
                f"📊 **OVER 2.5 GOALS:** {o25_cnt}/{tot} (**{o25_pct}%**)  \n"
                f"📊 **OVER 3.5 GOALS:** {o35_cnt}/{tot} (**{o35_pct}%**)  \n"
                f"📊 **OVER 4.5 GOALS:** {o45_cnt}/{tot} (**{o45_pct}%**)  \n"
                f"⚖️ **ODDS-INDEPENDENT 1X2 SPLIT:** **1:** {res['p1']}% | **X:** {res['px']}% | **2:** {res['p2']}%"
            )
            st.markdown(f"📌 **Historical goal average (separate from 1X2):** `{res['avg_goals']:.2f}`")
        else:
            st.warning("No valid same-league historical matches are available for similar-odds goal statistics. These metrics are unavailable, not 0%. The 1X2 model is shown separately below.")
            st.markdown(f"⚖️ **ODDS-INDEPENDENT 1X2 SPLIT:** **1:** {res['p1']}% | **X:** {res['px']}% | **2:** {res['p2']}%")
        if not has_live:
            st.caption("Historical similarity above is based on an estimated or manually edited 1X2 price profile, not confirmed bookmaker odds.")
        st.markdown("#### 1X2 outcome probabilities")
        prob_cols = st.columns(3)
        for col, label, probability in zip(
            prob_cols,
            [f"{home_team} win (1)", "Draw (X)", f"{away_team} win (2)"],
            [res["p1"], res["px"], res["p2"]],
        ):
            col.metric(label, f"{probability}%")
            col.progress(probability / 100.0)
        ctx = res.get("context_adjustment", {})
        ctx_summary = ctx.get("context_summary", {})
        if ctx:
            st.markdown("#### Match intelligence adjustments")
            st.caption(
                f"Verified inputs: key absences {ctx_summary.get('home_key_absences', 0)}–{ctx_summary.get('away_key_absences', 0)}; "
                f"rest days {ctx_summary.get('home_rest_days', 5)}–{ctx_summary.get('away_rest_days', 5)}; "
                f"line-up edge {ctx_summary.get('lineup_edge', 0):+.1f} (home perspective)."
            )
            if ctx.get("manager_uncertainty_applied"):
                st.info("A recent managerial change was reported. The model reduced confidence toward a neutral prior rather than automatically favouring either team.")
            if ctx.get("xg_context_used"):
                st.caption("Recent xG for/against inputs were included as a modest attack/defence signal.")
            else:
                st.caption("No complete xG set entered; xG was not used in this prediction.")
        if has_live:
            market_probs = market_probability_comparison(target_odds)
            if market_probs:
                st.markdown("#### Market disagreement (benchmark only)")
                st.caption("Margin-removed market probabilities are shown for comparison only; they do not feed into the model prediction.")
                mc1, mc2, mc3 = st.columns(3)
                mc1.metric("Market home", f"{market_probs[0]:.1f}%", f"{res['p1']-market_probs[0]:+.1f} pp model")
                mc2.metric("Market draw", f"{market_probs[1]:.1f}%", f"{res['px']-market_probs[1]:+.1f} pp model")
                mc3.metric("Market away", f"{market_probs[2]:.1f}%", f"{res['p2']-market_probs[2]:+.1f} pp model")
        if res.get("draw_model"):
            draw_info = res["draw_model"]
            draw_pct = res["px"]
            if draw_pct >= 30:
                st.warning(f"🤝 Draw alert: {draw_pct}% draw probability — {res['draw_level']}.")
            elif draw_pct >= 25:
                st.info(f"🤝 Draw watch: {draw_pct}% draw probability — {res['draw_level']}.")
            else:
                st.caption(f"Draw assessment: {draw_pct}% — {res['draw_level']}.")
            score_text = ", ".join(f"{score} ({chance}%)" for score, chance in draw_info["draw_scorelines"])
            st.caption(f"Dixon–Coles low-score model: expected goals {draw_info['lambda_home']:.2f}–{draw_info['lambda_away']:.2f}; leading draw scorelines: {score_text}.")
        st.caption("1X2 uses team performance, opponent-adjusted strength, a Dixon–Coles low-score model and a smoothed league outcome prior from earlier matches only. Bookmaker odds and similar-match final scores are excluded. Historical similarity is based on margin-removed 1X2 probabilities; missing Over/Under markets are not replaced with dummy prices. Draw alerts are probability signals, not guarantees.")
        if has_live:
            st.caption(f"Input market odds source: {selected_fx.get('odds_source', 'External provider')}")
        elif selected_fx and selected_fx.get("has_live"):
            st.caption("Input 1X2 prices were edited after loading. The provider quote is not treated as the current input basis.")
        else:
            st.caption("Input prices are model estimates or manually entered values; no verified market odds were matched.")

        outcomes_1x2 = [
            (f"{home_team} Win (1)", res["p1"]), ("Draw (X)", res["px"]), (f"{away_team} Win (2)", res["p2"]),
        ]
        confidence = classify_prediction_confidence([res["p1"], res["px"], res["p2"]])
        top_1x2_lbl, top_1x2_pct = max(outcomes_1x2, key=lambda x: x[1])
        primary_pick = top_1x2_lbl.upper()
        over_display = f"{o25_pct}%" if o25_pct is not None else "not available"
        btts_display = f"{res['btts'][1]}%" if res['btts'][1] is not None else "not available"
        secondary_note = (
            f"Most likely outcome: **{top_1x2_lbl}** at **{top_1x2_pct}%**. "
            f"Separate historical goal indicators: Over 2.5 **{over_display}**, BTTS **{btts_display}**."
        )
        st.markdown("#### Prediction confidence")
        st.metric("Model assessment", confidence["level"], f"Top outcome {top_1x2_pct}% · lead {confidence['gap']:.0f} percentage points")
        if confidence["level"].startswith("Highly competitive"):
            st.warning(f"⚠️ No clear 1X2 prediction. {top_1x2_lbl} is only the most likely single outcome at {top_1x2_pct}%; the other outcomes remain substantial.")
        else:
            st.info(f"Most likely outcome: **{top_1x2_lbl} ({top_1x2_pct}%)**. This is a probability leader, not a guaranteed result.")
        st.write(secondary_note)

if selected_fx and selected_fx.get("completed"):
    primary_pick = f"ACTUAL RESULT: {actual_result}; {actual_goals}"
    secondary_note = f"Final score {selected_fx['home_score']}-{selected_fx['away_score']}"
elif selected_fx and selected_fx.get("in_progress"):
    primary_pick = "LIVE MATCH — NO IN-PLAY MODEL"
    secondary_note = "Pre-match probabilities withheld because the match has started."
else:
    # Ensure PDF variables exist even if summary rendering changes.
    primary_pick = locals().get("primary_pick", "MODEL PROJECTION")
    secondary_note = locals().get("secondary_note", "Model estimate only")

# Detailed Tabs & CSV / PDF Export
tab_weights, tab_table, tab_h2h, tab_export = st.tabs([
    "🎯 1X2 Factor Breakdown", "🏆 League Standings", "⚔️ Head-to-Head", "⬇️ Export CSV / PDF",
])
with tab_weights:
    st.dataframe(res["breakdown"], use_container_width=True, hide_index=True)
    st.markdown("#### Walk-forward historical model backtest")
    st.caption("Leakage-controlled historical reconstruction: every fixture is predicted before same-day results are added. A league-specific one-vs-rest calibration layer is fitted only on earlier out-of-sample forecasts. Raw and calibrated metrics are both reported. This remains a historical proxy, not an exact replay of live manual inputs, confirmed lineups, xG entries, or user-customized weights.")
    full_bt_scope = st.checkbox("Include all available leagues in full-model backtest", value=False, key="full_model_bt_all_leagues")
    full_bt_pool = load_global_historical_pool() if full_bt_scope else league_rows
    full_bt = walk_forward_full_model_backtest(full_bt_pool)
    if full_bt:
        fc1, fc2, fc3, fc4 = st.columns(4)
        fc1.metric("Matches evaluated", full_bt["matches"])
        fc2.metric("Full-model 1X2 accuracy", f"{full_bt['accuracy']:.1f}%")
        fc3.metric("Multiclass Brier", f"{full_bt['brier']:.4f}")
        fc4.metric("Log loss", f"{full_bt['log_loss']:.4f}")
        st.caption(
            f"Raw (uncalibrated) base-model scores: accuracy {full_bt['raw_accuracy']:.1f}%, "
            f"Brier {full_bt['raw_brier']:.4f}, log loss {full_bt['raw_log_loss']:.4f}. "
            "Calibrated scores use only earlier out-of-sample predictions."
        )
        st.markdown("#### Draw-pick diagnostics")
        dp1, dp2, dp3, dp4 = st.columns(4)
        dp1.metric("Predicted as draw", full_bt["draw_predicted_count"])
        dp2.metric("Actual draws", full_bt["actual_draw_count"])
        dp3.metric("Draw precision", f"{full_bt['draw_prediction_precision']:.1f}%")
        dp4.metric("Draw recall", f"{full_bt['draw_prediction_recall']:.1f}%")
        st.caption("These counts measure how often Draw was the model's single most-likely 1X2 outcome. They are distinct from the draw-probability calibration test below.")
        if full_bt["draw_predicted_count"] == 0:
            st.error("No Draw selections occurred in this walk-forward sample. This is a serious class-selection warning, but not by itself proof that every draw probability is wrong. Review Draw recall and the calibrated multiclass Brier/log loss before relying on 1X2 picks.")
        st.markdown("#### Baseline comparison")
        bl1, bl2, bl3 = st.columns(3)
        bl1.metric("Hindsight majority-class reference", f"{full_bt['majority_baseline_accuracy']:.1f}%", full_bt['majority_baseline_label'])
        bl2.metric("Climatology Brier", f"{full_bt['climatology_brier']:.4f}", f"Model {full_bt['brier']-full_bt['climatology_brier']:+.4f}")
        bl3.metric("Climatology log loss", f"{full_bt['climatology_log_loss']:.4f}", f"Model {full_bt['log_loss']-full_bt['climatology_log_loss']:+.4f}")
        st.caption("These majority/climatology values are computed from the evaluation sample itself; they are hindsight reference points, not deployable pre-match forecasts. Compare the model with a training-only walk-forward baseline before claiming predictive lift. Lower Brier and log-loss values are better.")
        st.markdown("#### Three-way random (coin-flip) benchmark")
        st.caption("A reproducible random Home / Draw / Away pick is made once per evaluated match. The theoretical chance accuracy is 33.3%; the simulated result varies with the sample.")
        rb1, rb2, rb3, rb4 = st.columns(4)
        rb1.metric("Model accuracy", f"{full_bt['accuracy']:.1f}%")
        rb2.metric("Random pick accuracy", f"{full_bt['random_accuracy']:.1f}%")
        rb3.metric("Random expected accuracy", f"{full_bt['random_expected_accuracy']:.1f}%")
        rb4.metric("Accuracy advantage", f"{full_bt['accuracy']-full_bt['random_accuracy']:+.1f} pp")
        st.caption(f"Random picks — Home: {full_bt['random_counts'][0]}, Draw: {full_bt['random_counts'][1]}, Away: {full_bt['random_counts'][2]}. Uniform-probability reference scores: Brier {full_bt['random_brier']:.4f}, log loss {full_bt['random_log_loss']:.4f}. Lower scores are better.")
        st.markdown("**Outcome performance**")
        st.dataframe(full_bt["outcomes"], use_container_width=True, hide_index=True)
        st.caption("Precision = share of predictions for an outcome that were correct. Recall = share of actual outcomes the model identified.")
        st.markdown("**Three-way confusion matrix**")
        st.dataframe(full_bt["confusion"], use_container_width=True, hide_index=True)
        st.caption("Rows are actual results; columns are the model's most-likely predictions. Diagonal cells are correct classifications.")
        st.markdown("**Confidence calibration**")
        if full_bt["confidence_bins"]:
            st.dataframe(full_bt["confidence_bins"], use_container_width=True, hide_index=True)
        if full_bt["leagues"]:
            st.markdown("**League performance (minimum 20 matches)**")
            st.dataframe(full_bt["leagues"], use_container_width=True, hide_index=True)
        st.caption("These are historical out-of-sample estimates, not guarantees. Use sample sizes and calibration alongside accuracy; do not tune weights against the same evaluation period.")
    else:
        st.info("Not enough valid dated history for the full-model backtest. At least 41 results in one competition are required; each competition is evaluated separately.")
    bt = walk_forward_elo_backtest(league_rows)
    st.markdown("#### Historical Elo baseline backtest")
    if bt:
        bc1, bc2, bc3 = st.columns(3)
        bc1.metric("Matches evaluated", bt["matches"])
        bc2.metric("1X2 accuracy", f"{bt['accuracy']:.1f}%")
        bc3.metric("Brier score", f"{bt['brier']:.3f}")
        st.caption("Walk-forward Elo baseline: each match is predicted before its result updates ratings. This evaluates the Elo component, not the full blended model. Lower Brier scores are better.")
    else:
        st.info("Not enough dated historical matches for a meaningful walk-forward Elo backtest.")

    st.markdown("#### Raw Dixon–Coles draw-probability diagnostic")
    st.caption("This is the standalone, uncalibrated Dixon–Coles draw component, not the final calibrated 1X2 draw probability. Predictions use only matches dated earlier than each fixture; same-day results are withheld. For final 1X2 evaluation, use the full-model raw-versus-calibrated Brier score and log loss above. Bookmaker odds are not used.")
    all_leagues_scope = st.checkbox("Include all available leagues (may take longer)", value=False, key="draw_bt_all_leagues")
    draw_bt_pool = load_global_historical_pool() if all_leagues_scope else league_rows
    draw_bt = walk_forward_draw_backtest(draw_bt_pool)
    if draw_bt:
        dc1, dc2, dc3, dc4 = st.columns(4)
        dc1.metric("Matches evaluated", draw_bt["matches"])
        dc2.metric("Predicted draw rate", f"{draw_bt['predicted_draw_pct']:.1f}%")
        dc3.metric("Actual draw rate", f"{draw_bt['observed_draw_pct']:.1f}%")
        dc4.metric("Draw Brier score", f"{draw_bt['brier']:.4f}")
        st.metric("Draw log loss", f"{draw_bt['log_loss']:.4f}")
        st.markdown("**Probability calibration bands**")
        if draw_bt["bins"]:
            st.dataframe(draw_bt["bins"], use_container_width=True, hide_index=True)
        if draw_bt["leagues"]:
            st.markdown("**League-by-league results (minimum five evaluated matches)**")
            st.dataframe(draw_bt["leagues"], use_container_width=True, hide_index=True)
        st.caption("Lower Brier and log-loss scores are better. Compare predicted draw rate with actual draw rate; calibration bands show whether matches assigned a given draw probability actually draw at a similar frequency. Small samples are noisy and should not be used to tune weights.")
    else:
        st.info("Not enough dated history for draw backtesting. At least 41 results in one competition are required; each competition is evaluated separately.")
with tab_table:
    if standings:
        if any("Overall stats proxy" in str(row.get("Venue Split Source", "")) for row in standings):
            st.warning("Venue-specific statistics are unavailable from the fallback source. Home/away performance is neutralized rather than treating overall figures as genuine venue splits.")
        st.dataframe(standings, use_container_width=True, hide_index=True)
    else:
        st.info("No standings table available for this competition.")
with tab_h2h:
    st.caption(f"H2H search scope: {h2h_archive_status}. Only matches dated before {selected_date.strftime('%d %b %Y')} are included.")
    if h2h_matches:
        first_date = _parse_match_date(h2h_matches[0].get("date"))
        last_date = _parse_match_date(h2h_matches[-1].get("date"))
        st.success(f"Found {len(h2h_matches)} prior meeting(s) in the available archive.")
        if first_date and last_date:
            st.caption(f"Meetings shown: {first_date:%d %b %Y} to {last_date:%d %b %Y}. H2H is supporting context, not a standalone prediction signal.")
        preferred_cols = ["date", "league", "home", "ft", "away"]
        visible_cols = [col for col in preferred_cols if any(col in row for row in h2h_matches)]
        st.dataframe([{col: row.get(col, "-") for col in visible_cols} for row in reversed(h2h_matches)],
                     use_container_width=True, hide_index=True)
    elif h2h_lookup_rows:
        st.info("No prior meetings between these teams were found in the available league archives. This does not rule out cup or friendly meetings, which may not be covered by the data provider.")
    else:
        st.warning("Head-to-head history is unavailable because no usable historical match rows were loaded. This is not evidence that the teams have never met.")
with tab_export:
    exp_c1, exp_c2 = st.columns(2)
    exp_c1.download_button(
        "⬇️ Download Comparison Table (CSV)", data=convert_to_csv(display_rows),
        file_name=f"{home_team}_vs_{away_team}_{date_yyyymmdd}.csv", mime="text/csv", use_container_width=True,
    )
    pdf_bytes = generate_match_pdf(
        home_team=home_team, away_team=away_team, league_name=selected_league,
        match_date_str=selected_date.strftime("%d %b %Y"), display_rows=display_rows,
        res=res, primary_pick=primary_pick, secondary_note=re.sub(r"\*+", "", secondary_note),
    )
    exp_c2.download_button(
        "📄 Download Match Report (PDF)", data=pdf_bytes,
        file_name=f"{home_team}_vs_{away_team}_{date_yyyymmdd}.pdf", mime="application/pdf", use_container_width=True,
    )
