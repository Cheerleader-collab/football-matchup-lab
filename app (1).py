from __future__ import annotations

import csv
import gzip
import io
import json
import logging
import math
import os
import random
import re
import unicodedata
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from urllib.parse import urlencode
from xml.sax.saxutils import escape as xml_escape

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
import pandas as pd
import streamlit as st
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

logger = logging.getLogger("odds_matcher")

st.set_page_config(
    page_title="Match Odds Filter | Historical Comparison",
    page_icon="⚽",
    layout="wide",
)

ESPN_BASE = "https://site.api.espn.com/apis/site/v2/sports/soccer"
FDUK_BASE = "https://www.football-data.co.uk"
MACKOLIK_LIVE_DATA = "https://goapi.mackolik.com/livedata"
MACKOLIK_MATCH_URL = "https://arsiv.mackolik.com/Match/Default.aspx?id={}"
ODDSTAKE_TIPS_URL = "https://oddstake.com/tips/"
SOFASCORE_BASE = "https://www.sofascore.com/api/v1"
THE_ODDS_API_BASE = "https://api.the-odds-api.com/v4/sports"
API_FOOTBALL_BASE = "https://v3.football.api-sports.io"

# Small alias map for API-Football /leagues matching (avoids hardcoded stale IDs)
API_FOOTBALL_COUNTRY_MAP = {
    "South Korea": "South-Korea",
    "Saudi Arabia": "Saudi-Arabia",
}
API_FOOTBALL_NAME_ALIASES = {
    "mls": ("major league soccer",),
    "la liga": ("la liga", "primera division"),
    "segunda division": ("segunda division", "laliga 2", "la liga 2"),
    "pro league": ("jupiler pro league", "pro league"),
    "challenger pro league": ("challenger pro league", "first division b"),
    "a-league men": ("a-league", "a-league men"),
    "liga profesional": ("liga profesional argentina", "liga profesional"),
    "primera nacional": ("primera nacional", "primera b nacional"),
    "serie a": ("serie a",),
    "serie b": ("serie b",),
    "super lig": ("super lig",),
    "super league": ("super league 1", "super league"),
    "1. lig": ("1. lig", "tff 1. lig"),
    "j1 league": ("j1 league",),
    "j2 league": ("j2 league",),
    "k league 1": ("k league 1",),
    "k league 2": ("k league 2",),
    "liga 1": ("liga i", "liga 1"),
    "liga 2": ("liga ii", "liga 2"),
    "liga de expansion mx": ("liga de expansion mx",),
    "ekstraklasa": ("ekstraklasa",),
    "i liga": ("i liga",),
    "first league": ("first league", "fnl"),
}

# Verified The Odds API v4 soccer sport keys (used when ODDS_API_KEY is supplied)
THE_ODDS_API_KEYS = {
    "England - Premier League": "soccer_epl",
    "England - Championship": "soccer_efl_champ",
    "England - League One": "soccer_england_league1",
    "England - League Two": "soccer_england_league2",
    "Scotland - Premiership": "soccer_spl",
    "Spain - La Liga": "soccer_spain_la_liga",
    "Spain - Segunda Division": "soccer_spain_segunda_division",
    "Italy - Serie A": "soccer_italy_serie_a",
    "Italy - Serie B": "soccer_italy_serie_b",
    "Germany - Bundesliga": "soccer_germany_bundesliga",
    "Germany - 2. Bundesliga": "soccer_germany_bundesliga2",
    "France - Ligue 1": "soccer_france_ligue_one",
    "France - Ligue 2": "soccer_france_ligue_two",
    "Netherlands - Eredivisie": "soccer_netherlands_eredivisie",
    "Portugal - Primeira Liga": "soccer_portugal_primeira_liga",
    "Belgium - Pro League": "soccer_belgium_first_div",
    "Turkey - Super Lig": "soccer_turkey_super_league",
    "USA - MLS": "soccer_usa_mls",
    "Brazil - Serie A": "soccer_brazil_campeonato",
    "Brazil - Serie B": "soccer_brazil_serie_b",
}

ALL_SEASONS = ["2627", "2526", "2425", "2324", "2223", "2122", "2021", "1920", "1819", "1718"]

LEAGUES = {
    "England - Premier League": ("eng.1", "E0", "euro"),
    "England - Championship": ("eng.2", "E1", "euro"),
    "England - League One": ("eng.3", "E2", "euro"),
    "England - League Two": ("eng.4", "E3", "euro"),
    "England - National League": ("eng.5", "EC", "euro"),
    "Scotland - Premiership": ("sco.1", "SC0", "euro"),
    "Scotland - Championship": ("sco.2", "SC1", "euro"),
    "Scotland - League One": ("sco.3", "SC2", "euro"),
    "Scotland - League Two": ("sco.4", "SC3", "euro"),
    "Spain - La Liga": ("esp.1", "SP1", "euro"),
    "Spain - Segunda Division": ("esp.2", "SP2", "euro"),
    "Italy - Serie A": ("ita.1", "I1", "euro"),
    "Italy - Serie B": ("ita.2", "I2", "euro"),
    "Germany - Bundesliga": ("ger.1", "D1", "euro"),
    "Germany - 2. Bundesliga": ("ger.2", "D2", "euro"),
    "France - Ligue 1": ("fra.1", "F1", "euro"),
    "France - Ligue 2": ("fra.2", "F2", "euro"),
    "Netherlands - Eredivisie": ("ned.1", "N1", "euro"),
    "Netherlands - Eerste Divisie": ("ned.2", None, "espn"),
    "Portugal - Primeira Liga": ("por.1", "P1", "euro"),
    "Portugal - Liga Portugal 2": ("por.2", None, "espn"),
    "Belgium - Pro League": ("bel.1", "B1", "euro"),
    "Belgium - Challenger Pro League": ("bel.2", None, "espn"),
    "Turkey - Super Lig": ("tur.1", "T1", "euro"),
    "Turkey - 1. Lig": ("tur.2", None, "espn"),
    "Greece - Super League": ("gre.1", "G1", "euro"),
    "Greece - Super League 2": ("gre.2", None, "espn"),
    "Austria - Bundesliga": ("aut.1", "AUT", "extra"),
    "Austria - 2. Liga": ("aut.2", None, "espn"),
    "Switzerland - Super League": ("sui.1", "SWZ", "extra"),
    "Switzerland - Challenge League": ("sui.2", None, "espn"),
    "Denmark - Superliga": ("den.1", "DNK", "extra"),
    "Denmark - 1st Division": ("den.2", None, "espn"),
    "Norway - Eliteserien": ("nor.1", "NOR", "extra"),
    "Norway - 1. Divisjon": ("nor.2", None, "espn"),
    "Sweden - Allsvenskan": ("swe.1", "SWE", "extra"),
    "Sweden - Superettan": ("swe.2", None, "espn"),
    "Poland - Ekstraklasa": ("pol.1", "POL", "extra"),
    "Poland - I Liga": ("pol.2", None, "espn"),
    "Romania - Liga 1": ("rou.1", "ROU", "extra"),
    "Romania - Liga 2": ("rou.2", None, "espn"),
    "Russia - Premier League": ("rus.1", "RUS", "extra"),
    "Russia - First League": ("rus.2", None, "espn"),
    "Japan - J1 League": ("jpn.1", "JPN", "extra"),
    "Japan - J2 League": ("jpn.2", None, "espn"),
    "South Korea - K League 1": ("kor.1", None, "espn"),
    "South Korea - K League 2": ("kor.2", None, "espn"),
    "China - Super League": ("chn.1", "CHN", "extra"),
    "China - League One": ("chn.2", None, "espn"),
    "Saudi Arabia - Pro League": ("ksa.1", None, "espn"),
    "Saudi Arabia - First Division": ("ksa.2", None, "espn"),
    "Australia - A-League Men": ("aus.1", None, "espn"),
    "USA - MLS": ("usa.1", "USA", "extra"),
    "USA - USL Championship": ("usa.2", None, "espn"),
    "Mexico - Liga MX": ("mex.1", "MEX", "extra"),
    "Mexico - Liga de Expansion MX": ("mex.2", None, "espn"),
    "Brazil - Serie A": ("bra.1", "BRA", "extra"),
    "Brazil - Serie B": ("bra.2", None, "espn"),
    "Argentina - Liga Profesional": ("arg.1", "ARG", "extra"),
    "Argentina - Primera Nacional": ("arg.2", None, "espn"),
    "Colombia - Primera A": ("col.1", None, "espn"),
    "Colombia - Primera B": ("col.2", None, "espn"),
    "Chile - Primera Division": ("chi.1", None, "espn"),
    "Chile - Primera B": ("chi.2", None, "espn"),
}

TEAM_ALIASES = {
    "man united": "manchester united", "man utd": "manchester united", "manchester utd": "manchester united",
    "man city": "manchester city", "nottm forest": "nottingham forest",
    "sheff utd": "sheffield united", "sheffield utd": "sheffield united",
    "sheff wed": "sheffield wednesday", "sheffield wed": "sheffield wednesday",
    "wolves": "wolverhampton wanderers", "spurs": "tottenham hotspur",
    "newcastle": "newcastle united", "newcastle utd": "newcastle united",
    "west ham": "west ham united", "brighton": "brighton and hove albion",
    "leicester": "leicester city", "leeds": "leeds united",
    "qpr": "queens park rangers", "west brom": "west bromwich albion",
    "preston": "preston north end", "norwich": "norwich city", "ipswich": "ipswich town",
    "cardiff": "cardiff city", "stoke": "stoke city", "swansea": "swansea city",
    "blackburn": "blackburn rovers", "bolton": "bolton wanderers",
    "peterboro": "peterborough united", "derby": "derby county", "luton": "luton town",
    "hull": "hull city", "coventry": "coventry city", "charlton": "charlton athletic",
    "wycombe": "wycombe wanderers", "burton": "burton albion", "wigan": "wigan athletic",
    "hearts": "heart of midlothian", "hibs": "hibernian", "dundee utd": "dundee united",
    "ath madrid": "atletico madrid", "atletico de madrid": "atletico madrid",
    "ath bilbao": "athletic club", "athletic bilbao": "athletic club",
    "betis": "real betis", "sociedad": "real sociedad", "espanol": "espanyol",
    "vallecano": "rayo vallecano", "inter": "internazionale", "inter milan": "internazionale",
    "milan": "ac milan", "verona": "hellas verona", "bayern munich": "bayern munchen",
    "dortmund": "borussia dortmund", "mgladbach": "borussia monchengladbach",
    "leverkusen": "bayer leverkusen", "ein frankfurt": "eintracht frankfurt",
    "rb leipzig": "leipzig", "paris sg": "paris saint germain", "psg": "paris saint germain",
    "st etienne": "saint etienne", "sp lisbon": "sporting cp", "sporting lisbon": "sporting cp",
    "sporting": "sporting cp", "porto": "fc porto", "benfica": "sl benfica",
    "guimaraes": "vitoria guimaraes", "az alkmaar": "az", "psv eindhoven": "psv",
    "st gillis": "union saint gilloise", "union sg": "union saint gilloise",
    "bodo glimt": "bodoglimt", "fc copenhagen": "kobenhavn", "copenhagen": "kobenhavn",
    "malmo ff": "malmo", "djurgarden": "djurgardens",
}


def _clean_name(name: str) -> str:
    low = str(name or "").lower()
    for k, v in {"ø": "o", "ı": "i", "ß": "ss"}.items():
        low = low.replace(k, v)
    low = unicodedata.normalize("NFKD", low).encode("ascii", "ignore").decode()
    low = re.sub(r"[-/&]", " ", low)
    clean = re.sub(r"[^a-z0-9\s]", "", low)
    clean = re.sub(
        r"\b(and|fc|cf|sc|ac|afc|fk|sk|sv|vfb|vfl|tsg|fsv|rc|rcd|cd|ud|sd|ca|ec|bk|if|ik|club)\b",
        "",
        clean,
    )
    return re.sub(r"\s+", " ", clean).strip()


_CLEAN_ALIASES = {_clean_name(k): _clean_name(v) for k, v in TEAM_ALIASES.items()}


@lru_cache(maxsize=25000)
def norm_name(name: str) -> str:
    if not name:
        return ""
    clean = _clean_name(name)
    return _CLEAN_ALIASES.get(clean, clean)


def teams_equal(a: str, b: str) -> bool:
    na, nb = norm_name(a), norm_name(b)
    return bool(na and nb and na == nb)


def parse_price(raw) -> float | None:
    try:
        if raw is None or str(raw).strip() == "":
            return None
        val = float(str(raw).replace(",", ".").strip())
        return val if math.isfinite(val) and 1.01 <= val <= 100.0 else None
    except (TypeError, ValueError):
        return None


def parse_match_date(raw) -> date | None:
    if raw is None:
        return None
    if isinstance(raw, datetime):
        return raw.astimezone(timezone.utc).date() if raw.tzinfo is not None else raw.date()
    if isinstance(raw, date):
        return raw
    text = str(raw).strip()
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if parsed.tzinfo is not None:
            parsed = parsed.astimezone(timezone.utc)
        return parsed.date()
    except ValueError:
        pass
    for fmt in ("%d/%m/%y", "%d/%m/%Y", "%Y-%m-%d", "%Y%m%d", "%m/%d/%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def parse_ft(ft_val) -> tuple[int, int] | None:
    if ft_val is None:
        return None
    text = str(ft_val).strip()
    if "-" not in text:
        return None
    parts = text.split("-", 1)
    try:
        hg, ag = int(float(parts[0].strip())), int(float(parts[1].strip()))
        return (hg, ag) if hg >= 0 and ag >= 0 else None
    except (TypeError, ValueError):
        return None


def parse_score(value) -> int | None:
    try:
        if isinstance(value, dict):
            value = value.get("displayValue", value.get("value"))
        if value is None or str(value).strip() == "":
            return None
        num = float(value)
        return int(num) if math.isfinite(num) and num >= 0 else None
    except (TypeError, ValueError):
        return None


def ml_to_decimal(ml) -> float | None:
    try:
        val = float(str(ml).replace("+", "").strip())
        if val == 0 or not math.isfinite(val):
            return None
        dec = 1.0 + (val / 100.0) if val > 0 else 1.0 + (100.0 / abs(val))
        return round(dec, 2) if math.isfinite(dec) and 1.01 <= dec <= 100.0 else None
    except Exception:
        return None


def match_is_completed(status_value) -> bool:
    if isinstance(status_value, dict):
        if status_value.get("completed") is True:
            return True
        status_value = " ".join(str(status_value.get(k, "")) for k in ("state", "type", "name", "description", "detail"))
    status_text = re.sub(r"[^a-z0-9]+", " ", str(status_value or "").strip().lower())
    if any(p in status_text for p in ("not finished", "not complete", "incomplete", "not final", "postponed", "cancelled", "abandoned")):
        return False
    return bool(re.search(r"(?:^| )(?:finished|complete|final|ft|full time|aet|after extra time|after penalties)(?:$| )", status_text))


def fetch_url_content(url: str, timeout: int = 6, extra_headers: dict | None = None) -> str:
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/125.0 Safari/537.36",
        "Accept": "application/json,text/plain,text/html,*/*",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, identity",
    }
    if extra_headers:
        headers.update(extra_headers)
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
        if str(resp.headers.get("Content-Encoding", "")).lower() == "gzip":
            raw = gzip.decompress(raw)
    for enc in ("utf-8-sig", "utf-8", "windows-1254", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="ignore")


def parse_match_records(records: list[dict], default_league: str, default_season: str = "uploaded") -> list[dict]:
    def pick_val(r: dict, keys: tuple[str, ...]):
        for k in keys:
            if k in r and r[k] not in (None, "") and str(r[k]).strip().lower() != "nan":
                return r[k]
        return None

    def first_triple(r: dict, specs: list[tuple[str, tuple[str, str, str]]]):
        for label, cols in specs:
            p1, px, p2 = parse_price(pick_val(r, (cols[0],))), parse_price(pick_val(r, (cols[1],))), parse_price(pick_val(r, (cols[2],)))
            if p1 and px and p2:
                return p1, px, p2, label
        return None, None, None, "-"

    rows: list[dict] = []
    for r in records:
        try:
            home = pick_val(r, ("HomeTeam", "Home", "home", "Ev sahibi", "Ev Sahibi"))
            away = pick_val(r, ("AwayTeam", "Away", "away", "Deplasman"))
            if not (home and away):
                continue

            ft_raw = pick_val(r, ("FT", "ft", "MS skor", "MS Skor"))
            hg_raw = pick_val(r, ("FTHG", "HG", "hg"))
            ag_raw = pick_val(r, ("FTAG", "AG", "ag"))
            if hg_raw is not None and ag_raw is not None:
                hg_f, ag_f = float(hg_raw), float(ag_raw)
                if not (math.isfinite(hg_f) and math.isfinite(ag_f) and hg_f >= 0 and ag_f >= 0 and hg_f.is_integer() and ag_f.is_integer()):
                    continue
                hg, ag = int(hg_f), int(ag_f)
            elif ft_raw is not None:
                parsed_ft = parse_ft(ft_raw)
                if parsed_ft is None:
                    continue
                hg, ag = parsed_ft
            else:
                continue

            ms1, ms0, ms2, book = first_triple(r, [
                ("Pinnacle", ("PSH", "PSD", "PSA")),
                ("Pinnacle", ("PH", "PD", "PA")),
                ("Bet365", ("B365H", "B365D", "B365A")),
                ("Market Avg", ("AvgH", "AvgD", "AvgA")),
                ("Market Max", ("MaxH", "MaxD", "MaxA")),
                ("Pinnacle Close", ("PSCH", "PSCD", "PSCA")),
                ("Bet365 Close", ("B365CH", "B365CD", "B365CA")),
                ("Avg Close", ("AvgCH", "AvgCD", "AvgCA")),
                ("Custom", ("1", "X", "2")),
                ("Custom", ("MS1", "MS0", "MS2")),
            ])
            if not (ms1 and ms0 and ms2):
                continue

            u25 = parse_price(pick_val(r, ("B365<2.5", "P<2.5", "Avg<2.5", "B365C<2.5", "PC<2.5", "U 2.5", "2.5 ALT", "u25")))
            o25 = parse_price(pick_val(r, ("B365>2.5", "P>2.5", "Avg>2.5", "B365C>2.5", "PC>2.5", "O 2.5", "2.5 ÜST", "2.5 UST", "o25")))

            ht_raw = pick_val(r, ("HT", "ht", "İY skor", "IY skor"))
            ht_h, ht_a = pick_val(r, ("HTHG",)), pick_val(r, ("HTAG",))
            if ht_h is not None and ht_a is not None:
                try:
                    ht_str = f"{int(float(ht_h))}-{int(float(ht_a))}"
                except (TypeError, ValueError):
                    ht_str = "-"
            elif ht_raw is not None:
                ht_str = str(ht_raw).strip() or "-"
            else:
                ht_str = "-"

            d_obj = parse_match_date(pick_val(r, ("Date", "date", "Tarih")))
            if d_obj is None:
                continue

            goals = hg + ag
            rows.append({
                "date": d_obj,
                "date_str": d_obj.strftime("%Y-%m-%d"),
                "season": str(pick_val(r, ("Season", "season")) or default_season).strip(),
                "league": str(pick_val(r, ("League", "league", "Lig")) or default_league).strip(),
                "home": str(home).strip(),
                "away": str(away).strip(),
                "ms1": float(ms1),
                "ms0": float(ms0),
                "ms2": float(ms2),
                "u25": float(u25) if u25 else None,
                "o25": float(o25) if o25 else None,
                "book": book,
                "ht": ht_str,
                "ft": f"{hg}-{ag}",
                "hg": hg,
                "ag": ag,
                "goals": goals,
                "o25_hit": goals >= 3,
                "o35_hit": goals >= 4,
                "o45_hit": goals >= 5,
                "btts_hit": hg > 0 and ag > 0,
                "result": 0 if hg > ag else (1 if hg == ag else 2),
            })
        except (TypeError, ValueError, AttributeError):
            continue
    rows.sort(key=lambda x: (x["date"], norm_name(x["home"]), norm_name(x["away"])))
    return rows


def parse_csv_text(text: str, league_name: str, season_tag: str = "csv") -> list[dict]:
    if not text:
        return []
    return parse_match_records(list(csv.DictReader(io.StringIO(text))), league_name, season_tag)


@st.cache_data(ttl=3600, show_spinner=False)
def load_uploaded_file(raw_bytes: bytes, file_name: str, default_league: str) -> list[dict]:
    low = file_name.lower()
    if low.endswith(".xlsx") or low.endswith(".xls"):
        df = pd.read_excel(io.BytesIO(raw_bytes))
        df.columns = [str(c).strip() for c in df.columns]
        return parse_match_records(df.to_dict(orient="records"), default_league, "uploaded")
    text = raw_bytes.decode("utf-8-sig", errors="replace")
    return parse_csv_text(text, default_league, "uploaded")


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_league_history(league_name: str, n_seasons: int = 10) -> tuple[list[dict], list[str]]:
    if league_name not in LEAGUES:
        return [], []
    _, code, kind = LEAGUES[league_name]
    if not code:
        return [], []
    rows: list[dict] = []
    failed: list[str] = []
    if kind == "euro":
        seasons = ALL_SEASONS[:max(1, min(len(ALL_SEASONS), int(n_seasons)))]
        urls = [(s, f"{FDUK_BASE}/mmz4281/{s}/{code}.csv") for s in seasons]
        with ThreadPoolExecutor(max_workers=6) as ex:
            futs = {ex.submit(fetch_url_content, u, 6): s for s, u in urls}
            by_season: dict[str, list[dict]] = {}
            for fut in as_completed(futs):
                s = futs[fut]
                try:
                    parsed = parse_csv_text(fut.result(), league_name, s)
                    by_season[s] = parsed
                    if not parsed:
                        failed.append(s)
                except Exception:
                    by_season[s] = []
                    failed.append(s)
            for s in seasons:
                rows.extend(by_season.get(s, []))
    elif kind == "extra":
        try:
            parsed = parse_csv_text(fetch_url_content(f"{FDUK_BASE}/new/{code}.csv", 8), league_name, "latest")
            rows.extend(parsed)
            if not parsed:
                failed.append("latest")
        except Exception:
            failed.append("latest")
    # Deduplicate safely
    dedup: dict[tuple, dict] = {}
    for r in rows:
        key = (r["date_str"], norm_name(r["home"]), norm_name(r["away"]), r["ft"])
        if key not in dedup:
            dedup[key] = r
    out = sorted(dedup.values(), key=lambda x: (x["date"], norm_name(x["home"]), norm_name(x["away"])))
    return out, sorted(failed)


@st.cache_data(ttl=900, show_spinner=False)
def fetch_sofascore_events(date_iso: str) -> dict:
    events_map = {}
    try:
        data = json.loads(fetch_url_content(f"{SOFASCORE_BASE}/sport/football/scheduled-events/{date_iso}", timeout=5))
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
            events_map[(norm_name(h), norm_name(a))] = {
                "id": ev.get("id"), "home": h, "away": a,
                "tournament": unique or tournament, "category": category,
                "kickoff": kickoff, "status": status_obj.get("description", status_obj.get("type", "")),
                "completed": match_is_completed(status_obj),
                "home_score": parse_score((ev.get("homeScore") or {}).get("current")),
                "away_score": parse_score((ev.get("awayScore") or {}).get("current")),
            }
    except Exception:
        pass
    return events_map


def _sofascore_odds_for_event(event_id) -> dict | None:
    if not event_id:
        return None
    for url in (f"{SOFASCORE_BASE}/event/{event_id}/odds/1", f"{SOFASCORE_BASE}/event/{event_id}/odds/1/all"):
        try:
            data = json.loads(fetch_url_content(url, timeout=4))
            markets = data.get("markets", [])
            for market in markets:
                nm = str(market.get("marketName", market.get("name", ""))).lower()
                if not any(k in nm for k in ("full time", "1x2", "match winner", "winner")):
                    continue
                vals = {}
                for c in market.get("choices", []):
                    cn = str(c.get("name", "")).strip().lower()
                    raw = c.get("decimalValue") or c.get("odds") or c.get("fractionalValue")
                    try:
                        if isinstance(raw, str) and "/" in raw:
                            num, den = raw.split("/", 1)
                            v = round(1.0 + float(num) / float(den), 2)
                        else:
                            v = float(raw)
                        if v > 1.0:
                            vals[cn] = v
                    except (TypeError, ValueError, ZeroDivisionError):
                        continue
                one, draw, two = vals.get("1") or vals.get("home"), vals.get("x") or vals.get("draw"), vals.get("2") or vals.get("away")
                if one and draw and two:
                    res = {"ms1": one, "ms0": draw, "ms2": two, "u25": None, "o25": None, "provider": "SofaScore"}
                    for m2 in markets:
                        nm2 = str(m2.get("marketName", m2.get("name", ""))).lower()
                        if "over/under" in nm2 or "total goals" in nm2:
                            for c2 in m2.get("choices", []):
                                cn2 = str(c2.get("name", "")).lower()
                                try:
                                    v2 = float(c2.get("decimalValue") or c2.get("odds"))
                                except (TypeError, ValueError):
                                    continue
                                if v2 > 1.0 and "2.5" in cn2:
                                    if "over" in cn2:
                                        res["o25"] = v2
                                    if "under" in cn2:
                                        res["u25"] = v2
                    return res
        except Exception:
            continue
    return None


def _sofa_event_matches_league(event: dict, league_name: str) -> bool:
    country, _, comp = league_name.partition(" - ")
    category = re.sub(r"[^a-z0-9]+", " ", str(event.get("category", "")).lower()).strip()
    tournament = re.sub(r"[^a-z0-9]+", " ", str(event.get("tournament", "")).lower()).strip()
    country_norm = re.sub(r"[^a-z0-9]+", " ", country.lower()).strip()
    aliases = {
        "usa": ("usa", "united states", "united states of america"),
        "south korea": ("south korea", "korea republic", "korea"),
        "netherlands": ("netherlands", "holland"),
    }
    country_ok = any(t and (t in category or t in tournament) for t in aliases.get(country.lower(), (country_norm,)))

    def tokens(txt: str):
        txt = unicodedata.normalize("NFKD", str(txt).lower()).encode("ascii", "ignore").decode()
        return set(re.findall(r"[a-z0-9]+", txt.replace("laliga", "la liga")))

    stop = {"league", "division", "football", "the", "of", "cup", "men"}
    wanted = tokens(comp) - stop
    found = tokens(event.get("tournament", ""))
    extra = (found - wanted) & {"2", "b", "ii", "women", "u19", "u21", "u23", "youth", "reserve", "reserves"}
    return country_ok and bool(wanted) and wanted <= found and not extra


def _mackolik_match_odds(match_id: str) -> dict | None:
    try:
        html = fetch_url_content(MACKOLIK_MATCH_URL.format(match_id), timeout=5)
        for table in re.findall(r'<table[^>]*class=["\'][^"\']*iddaa-ms-h[^"\']*["\'][^>]*>(.*?)</table>', html, re.S | re.I):
            for attrs, row_html in re.findall(r'<tr(.*?)>(.*?)</tr>', table, re.S | re.I):
                if "iddaa-tab-alt" in attrs.lower():
                    continue
                cells = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", c)).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", row_html, re.S | re.I)]
                prices = [p for c in cells if (p := parse_price(c)) is not None]
                if len(prices) >= 3:
                    return {"ms1": prices[0], "ms0": prices[1], "ms2": prices[2], "u25": None, "o25": None, "provider": "Mackolik"}
    except Exception:
        pass
    return None


@st.cache_data(ttl=900, show_spinner=False)
def fetch_mackolik_odds(date_iso: str, pairs: tuple) -> dict:
    odds_map = {}
    try:
        date_arg = datetime.strptime(date_iso, "%Y-%m-%d").strftime("%d/%m/%Y")
        payload = json.loads(fetch_url_content(f"{MACKOLIK_LIVE_DATA}?{urlencode({'date': date_arg})}", timeout=5))
        for row in payload.get("m", []) if isinstance(payload, dict) else []:
            if len(row) <= 23 or row[23] != 1 or not row[0] or not row[2] or not row[4]:
                continue
            home, away, match_id = str(row[2]), str(row[4]), str(row[0])
            if pairs and not any(teams_equal(home, p[0]) and teams_equal(away, p[1]) for p in pairs):
                continue
            prices = _mackolik_match_odds(match_id)
            if prices:
                odds_map[(norm_name(home), norm_name(away))] = prices
    except Exception:
        pass
    return odds_map


def _strip_tags(fragment: str) -> str:
    txt = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", " ", fragment, flags=re.I)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = txt.replace("&nbsp;", " ").replace("&amp;", "&").replace("&#39;", "'").replace("&quot;", '"')
    return re.sub(r"\s+", " ", txt).strip()


def _split_match_pair(text: str) -> tuple[str, str] | None:
    for sep in (" vs ", " vs. ", " - ", " – ", " — "):
        if sep in text:
            left, right = text.split(sep, 1)
            left, right = left.strip(" .:-"), right.strip(" .:-")
            if left and right and len(left) <= 60 and len(right) <= 60:
                return left, right
    return None


@st.cache_data(ttl=900, show_spinner=False)
def fetch_oddstake_tips(date_iso: str) -> dict:
    """Fetch https://oddstake.com/tips/ as primary odds/tip source.

    Extracts complete 1/X/2 (and optional U/O 2.5) odds ONLY when all three
    outcomes are explicitly present. Never fabricates missing 1/X/2 outcomes
    from a single recommended tip price; single tips are stored separately
    under 'tip_label' / 'tip_odds' for display.
    """
    out: dict[tuple[str, str], dict] = {}
    urls = (f"{ODDSTAKE_TIPS_URL}?date={date_iso}", ODDSTAKE_TIPS_URL)
    for url in urls:
        try:
            html = fetch_url_content(url, timeout=6)
        except Exception:
            continue
        if not html or len(html) <= 200:
            continue

        # Header-aware HTML table parsing
        for table in re.findall(r"<table[^>]*>([\s\S]*?)</table>", html, flags=re.I):
            trs = re.findall(r"<tr[^>]*>([\s\S]*?)</tr>", table, flags=re.I)
            if len(trs) < 2:
                continue
            header_cells = [_strip_tags(c).lower() for c in re.findall(r"<t[hd][^>]*>([\s\S]*?)</t[hd]>", trs[0], flags=re.I)]
            col_1 = next((i for i, h in enumerate(header_cells) if h in ("1", "1 (home)", "ms1")), None)
            col_x = next((i for i, h in enumerate(header_cells) if h in ("x", "x (draw)", "ms0", "0")), None)
            col_2 = next((i for i, h in enumerate(header_cells) if h in ("2", "2 (away)", "ms2")), None)
            if col_1 is None:
                col_1 = next((i for i, h in enumerate(header_cells) if h == "home"), None)
            if col_x is None:
                col_x = next((i for i, h in enumerate(header_cells) if h == "draw"), None)
            if col_2 is None:
                col_2 = next((i for i, h in enumerate(header_cells) if h == "away"), None)
            col_u = next((i for i, h in enumerate(header_cells) if "under 2.5" in h or "u2.5" in h or "u 2.5" in h), None)
            col_o = next((i for i, h in enumerate(header_cells) if "over 2.5" in h or "o2.5" in h or "o 2.5" in h), None)
            col_tip = next((i for i, h in enumerate(header_cells) if "tip" in h or "pick" in h or "prediction" in h), None)
            col_odd = next((i for i, h in enumerate(header_cells) if h in ("odd", "odds", "price")), None)
            col_match = next((i for i, h in enumerate(header_cells) if "match" in h or "fixture" in h or "game" in h), None)
            col_home = next((i for i, h in enumerate(header_cells) if h in ("home", "home team") and i != col_1), None)
            col_away = next((i for i, h in enumerate(header_cells) if h in ("away", "away team") and i != col_2), None)

            for tr in trs[1:]:
                cells = [_strip_tags(c) for c in re.findall(r"<td[^>]*>([\s\S]*?)</td>", tr, flags=re.I)]
                if len(cells) < 2:
                    continue
                pair = None
                if col_home is not None and col_away is not None and max(col_home, col_away) < len(cells):
                    pair = (cells[col_home], cells[col_away])
                elif col_match is not None and col_match < len(cells):
                    pair = _split_match_pair(cells[col_match])
                else:
                    for cell in cells:
                        pair = _split_match_pair(cell)
                        if pair:
                            break
                if not pair:
                    continue
                home, away = pair
                key = (norm_name(home), norm_name(away))
                if not key[0] or not key[1]:
                    continue

                entry = {
                    "home": home, "away": away,
                    "ms1": None, "ms0": None, "ms2": None,
                    "u25": None, "o25": None,
                    "tip_label": None, "tip_odds": None,
                    "provider": "Oddstake",
                }
                if col_1 is not None and col_x is not None and col_2 is not None and max(col_1, col_x, col_2) < len(cells):
                    p1, px, p2 = parse_price(cells[col_1]), parse_price(cells[col_x]), parse_price(cells[col_2])
                    if p1 and px and p2:
                        entry["ms1"], entry["ms0"], entry["ms2"] = p1, px, p2
                if col_u is not None and col_u < len(cells):
                    entry["u25"] = parse_price(cells[col_u])
                if col_o is not None and col_o < len(cells):
                    entry["o25"] = parse_price(cells[col_o])
                if col_tip is not None and col_tip < len(cells) and cells[col_tip]:
                    entry["tip_label"] = cells[col_tip]
                if col_odd is not None and col_odd < len(cells):
                    entry["tip_odds"] = parse_price(cells[col_odd])

                if (entry["ms1"] and entry["ms0"] and entry["ms2"]) or entry["u25"] or entry["o25"] or entry["tip_label"]:
                    out[key] = entry
        if out:
            break
    return out


@st.cache_data(ttl=21600, show_spinner=False)
def fetch_the_odds_api_league(league_name: str, api_key: str) -> dict:
    """Fetch upcoming pre-match 1X2 + O/U 2.5 odds from The Odds API v4.

    One cached call covers ALL upcoming fixtures for the league (6h TTL) so
    browsing match dates does not burn extra free-tier credits (2 credits/call:
    h2h + totals in region=eu). Never fabricates missing outcomes.
    """
    out: dict[tuple[str, str, str], dict] = {}
    sport_key = THE_ODDS_API_KEYS.get(league_name)
    key = (api_key or "").strip()
    if not sport_key or not key:
        return out
    params = urlencode({
        "apiKey": key,
        "regions": "eu",
        "markets": "h2h,totals",
        "oddsFormat": "decimal",
    })
    url = f"{THE_ODDS_API_BASE}/{sport_key}/odds/?{params}"
    try:
        payload = json.loads(fetch_url_content(url, timeout=8))
    except Exception:
        return out
    if not isinstance(payload, list):
        return out

    preferred_books = ("pinnacle", "betfair_ex_eu", "marathonbet", "onexbet", "unibet_eu")
    for ev in payload:
        home = str(ev.get("home_team") or "").strip()
        away = str(ev.get("away_team") or "").strip()
        commence = str(ev.get("commence_time") or "").strip()
        if not home or not away or len(commence) < 10:
            continue
        ev_date = commence[:10]
        try:
            dt = datetime.fromisoformat(commence.replace("Z", "+00:00"))
            dt = dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)
            kickoff = dt.strftime("%H:%M UTC")
        except (TypeError, ValueError):
            kickoff = "Scheduled"
        books = ev.get("bookmakers") or []
        if not isinstance(books, list) or not books:
            continue
        books_sorted = sorted(
            books,
            key=lambda b: preferred_books.index(b.get("key", "")) if b.get("key", "") in preferred_books else len(preferred_books),
        )
        ms1 = ms0 = ms2 = u25 = o25 = None
        provider_name = None
        for bk in books_sorted:
            mkts = bk.get("markets") or []
            b_title = str(bk.get("title") or bk.get("key") or "The Odds API")
            if ms1 is None:
                h2h = next((m for m in mkts if m.get("key") == "h2h"), None)
                if h2h:
                    outs = h2h.get("outcomes") or []
                    p1 = px = p2 = None
                    for o in outs:
                        nm = str(o.get("name") or "").strip()
                        pr = parse_price(o.get("price"))
                        if not pr:
                            continue
                        if nm.lower() == "draw":
                            px = pr
                        elif teams_equal(nm, home):
                            p1 = pr
                        elif teams_equal(nm, away):
                            p2 = pr
                    if p1 and px and p2:
                        ms1, ms0, ms2 = p1, px, p2
                        provider_name = f"{b_title} (The Odds API)"
            if u25 is None or o25 is None:
                tot = next((m for m in mkts if m.get("key") == "totals"), None)
                if tot:
                    bu = bo = None
                    for o in tot.get("outcomes") or []:
                        try:
                            pt = float(o.get("point"))
                        except (TypeError, ValueError):
                            continue
                        if abs(pt - 2.5) > 1e-6:
                            continue
                        nm = str(o.get("name") or "").strip().lower()
                        pr = parse_price(o.get("price"))
                        if not pr:
                            continue
                        if nm == "under":
                            bu = pr
                        elif nm == "over":
                            bo = pr
                    if bu and bo:
                        u25, o25 = bu, bo
            if ms1 is not None and u25 is not None and o25 is not None:
                break
        if (ms1 and ms0 and ms2) or (u25 and o25):
            out[(ev_date, norm_name(home), norm_name(away))] = {
                "home": home, "away": away, "kickoff": kickoff,
                "ms1": ms1, "ms0": ms0, "ms2": ms2,
                "u25": u25, "o25": o25,
                "provider": provider_name or "The Odds API",
            }
    return out


@st.cache_data(ttl=604800, show_spinner=False)
def _api_football_resolve_league(league_name: str, api_key: str) -> tuple[int | None, int | None]:
    """Resolve current API-Football (league_id, season) dynamically (7-day cache).

    Avoids stale hardcoded IDs and covers all 64 global & lower-tier leagues.
    Uses 1 request per country/league per week.
    """
    key = (api_key or "").strip()
    if not key or " - " not in league_name:
        return None, None
    country_raw, target_raw = [p.strip() for p in league_name.split(" - ", 1)]
    country_q = API_FOOTBALL_COUNTRY_MAP.get(country_raw, country_raw)
    headers = {"x-apisports-key": key}
    url = f"{API_FOOTBALL_BASE}/leagues?{urlencode({'country': country_q, 'current': 'true'})}"
    try:
        payload = json.loads(fetch_url_content(url, timeout=8, extra_headers=headers))
    except Exception:
        return None, None
    items = payload.get("response") if isinstance(payload, dict) else None
    if not isinstance(items, list) or not items:
        return None, None

    t_norm = norm_name(target_raw)
    alias_norms = tuple(norm_name(a) for a in API_FOOTBALL_NAME_ALIASES.get(target_raw.lower(), ()))
    best_score = -1
    best_pair: tuple[int | None, int | None] = (None, None)
    for item in items:
        lg = item.get("league") or {}
        if str(lg.get("type") or "").lower() != "league":
            continue
        lid = lg.get("id")
        a_name = str(lg.get("name") or "")
        a_norm = norm_name(a_name)
        if not lid or not a_norm:
            continue
        seasons = item.get("seasons") or []
        cur_season = next((s.get("year") for s in seasons if s.get("current") is True and s.get("year")), None)
        if cur_season is None and seasons:
            cur_season = max((int(s.get("year")) for s in seasons if s.get("year")), default=None)
        if cur_season is None:
            continue

        score = -1
        if a_norm == t_norm:
            score = 100
        elif a_norm in alias_norms:
            score = 95
        elif t_norm and t_norm in a_norm:
            score = 80 - min(40, abs(len(a_norm) - len(t_norm)))
        elif alias_norms and any(al in a_norm for al in alias_norms):
            score = 70 - min(30, abs(len(a_norm) - len(t_norm)))

        if score > best_score:
            best_score = score
            best_pair = (int(lid), int(cur_season))
    return best_pair


@st.cache_data(ttl=21600, show_spinner=False)
def fetch_api_football_date(league_name: str, date_iso: str, api_key: str) -> dict:
    """Fetch fixtures + pre-match 1X2 & O/U 2.5 odds from API-Football v3.

    Uses ~2 requests per league/date (1 /fixtures + 1 /odds for the whole
    league slate), cached 6h to preserve the 100 req/day free tier.
    Joins odds strictly by fixture_id and never fabricates missing outcomes.
    """
    out: dict[tuple[str, str], dict] = {}
    key = (api_key or "").strip()
    if not key:
        return out
    lid, season = _api_football_resolve_league(league_name, key)
    if lid is None or season is None:
        return out
    headers = {"x-apisports-key": key}

    # 1. Fixtures for league + season + date
    fx_url = f"{API_FOOTBALL_BASE}/fixtures?{urlencode({'league': lid, 'season': season, 'date': date_iso})}"
    try:
        fx_payload = json.loads(fetch_url_content(fx_url, timeout=8, extra_headers=headers))
    except Exception:
        return out
    fx_list = fx_payload.get("response") if isinstance(fx_payload, dict) else None
    if not isinstance(fx_list, list) or not fx_list:
        return out

    by_id: dict[int, dict] = {}
    for row in fx_list:
        fx = row.get("fixture") or {}
        fid = fx.get("id")
        teams = row.get("teams") or {}
        home = str((teams.get("home") or {}).get("name") or "").strip()
        away = str((teams.get("away") or {}).get("name") or "").strip()
        if not fid or not home or not away:
            continue
        date_str = str(fx.get("date") or "")
        try:
            dt = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            dt = dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)
            kickoff = dt.strftime("%H:%M UTC")
        except (TypeError, ValueError):
            kickoff = "Scheduled"
        st_short = str((fx.get("status") or {}).get("short") or "").upper()
        goals = row.get("goals") or {}
        done = st_short in ("FT", "AET", "PEN")
        by_id[int(fid)] = {
            "home": home, "away": away, "kickoff": kickoff,
            "completed": done,
            "home_score": parse_score(goals.get("home")) if done else None,
            "away_score": parse_score(goals.get("away")) if done else None,
            "ms1": None, "ms0": None, "ms2": None,
            "u25": None, "o25": None,
            "provider": None,
        }
    if not by_id:
        return out

    # 2. Pre-match odds for the whole league date in ONE request
    odds_url = f"{API_FOOTBALL_BASE}/odds?{urlencode({'league': lid, 'season': season, 'date': date_iso})}"
    try:
        odds_payload = json.loads(fetch_url_content(odds_url, timeout=8, extra_headers=headers))
    except Exception:
        odds_payload = {}
    odds_list = odds_payload.get("response") if isinstance(odds_payload, dict) else []
    preferred_books = ("pinnacle", "bet365", "1xbet", "marathonbet", "unibet", "bwin")
    if isinstance(odds_list, list):
        for o_row in odds_list:
            fid = (o_row.get("fixture") or {}).get("id")
            if fid is None or int(fid) not in by_id:
                continue
            entry = by_id[int(fid)]
            books = o_row.get("bookmakers") or []
            if not isinstance(books, list):
                continue
            books_sorted = sorted(
                books,
                key=lambda b: next(
                    (idx for idx, pb in enumerate(preferred_books) if pb in str(b.get("name") or "").lower()),
                    len(preferred_books),
                ),
            )
            for bk in books_sorted:
                b_name = str(bk.get("name") or "API-Football")
                for bet in bk.get("bets") or []:
                    bid = bet.get("id")
                    bname = str(bet.get("name") or "").strip().lower()
                    vals = bet.get("values") or []
                    if entry["ms1"] is None and (bid == 1 or bname == "match winner"):
                        p1 = px = p2 = None
                        for v in vals:
                            vl = str(v.get("value") or "").strip().lower()
                            pr = parse_price(v.get("odd"))
                            if not pr:
                                continue
                            if vl in ("home", "1"):
                                p1 = pr
                            elif vl in ("draw", "x", "0"):
                                px = pr
                            elif vl in ("away", "2"):
                                p2 = pr
                        if p1 and px and p2:
                            entry["ms1"], entry["ms0"], entry["ms2"] = p1, px, p2
                            entry["provider"] = f"{b_name} (API-Football)"
                    elif (entry["u25"] is None or entry["o25"] is None) and (bid == 5 or bname == "goals over/under"):
                        bu = bo = None
                        for v in vals:
                            vl = str(v.get("value") or "").strip().lower()
                            hc = str(v.get("handicap") or "").strip()
                            pr = parse_price(v.get("odd"))
                            if not pr:
                                continue
                            if vl == "over 2.5" or (vl == "over" and hc in ("2.5", "2.50")):
                                bo = pr
                            elif vl == "under 2.5" or (vl == "under" and hc in ("2.5", "2.50")):
                                bu = pr
                        if bu and bo:
                            entry["u25"], entry["o25"] = bu, bo
                if entry["ms1"] is not None and entry["u25"] is not None and entry["o25"] is not None:
                    break

    for entry in by_id.values():
        out[(norm_name(entry["home"]), norm_name(entry["away"]))] = entry
    return out


@st.cache_data(ttl=900, show_spinner=False)
def fetch_fixtures_for_league(
    league_name: str,
    date_yyyymmdd: str,
    date_iso: str,
    odds_api_key: str = "",
    api_football_key: str = "",
) -> list[dict]:
    slug, _, _ = LEAGUES[league_name]
    odds_api_map = fetch_the_odds_api_league(league_name, odds_api_key) if odds_api_key else {}
    has_oa_for_date = any(ev_d == date_iso for (ev_d, _, _) in odds_api_map)
    # Conserve API-Football 100/day quota: call it for lower/unmapped leagues or when The Odds API returned nothing for this date
    api_fb_map = (
        fetch_api_football_date(league_name, date_iso, api_football_key)
        if (api_football_key and not has_oa_for_date)
        else {}
    )
    sofa_events = fetch_sofascore_events(date_iso)
    oddstake_map = fetch_oddstake_tips(date_iso)
    by_pair: dict[tuple, dict] = {}
    try:
        data = json.loads(fetch_url_content(f"{ESPN_BASE}/{slug}/scoreboard?dates={date_yyyymmdd}", timeout=5))
        for ev in data.get("events", []):
            comp = ev.get("competitions", [{}])[0]
            comps = comp.get("competitors", [])
            if len(comps) < 2:
                continue
            h_obj = next((c for c in comps if c.get("homeAway") == "home"), comps[0])
            a_obj = next((c for c in comps if c.get("homeAway") == "away"), comps[1])
            home = h_obj.get("team", {}).get("displayName", "Home")
            away = a_obj.get("team", {}).get("displayName", "Away")
            try:
                dt = datetime.fromisoformat(str(ev.get("date", "")).replace("Z", "+00:00"))
                dt = dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)
                kickoff = dt.strftime("%H:%M UTC")
            except (TypeError, ValueError):
                kickoff = "Scheduled"
            status_type = (ev.get("status", {}) or {}).get("type", {}) or {}
            odds = None
            odds_arr = comp.get("odds", [])
            if odds_arr:
                o = odds_arr[0]
                h_ml = ml_to_decimal(o.get("homeTeamOdds", {}).get("moneyLine"))
                d_ml = ml_to_decimal(o.get("drawOdds", {}).get("moneyLine"))
                a_ml = ml_to_decimal(o.get("awayTeamOdds", {}).get("moneyLine"))
                if h_ml and d_ml and a_ml:
                    odds = {
                        "ms1": h_ml, "ms0": d_ml, "ms2": a_ml,
                        "u25": ml_to_decimal(o.get("underOdds")),
                        "o25": ml_to_decimal(o.get("overOdds")),
                        "provider": o.get("provider", {}).get("name", "ESPN Odds"),
                    }
            by_pair[(norm_name(home), norm_name(away))] = {
                "home": home, "away": away, "kickoff": kickoff, "odds": odds,
                "completed": match_is_completed(status_type),
                "home_score": parse_score(h_obj.get("score")),
                "away_score": parse_score(a_obj.get("score")),
            }
    except Exception:
        pass

    for pair, sofa in sofa_events.items():
        if not _sofa_event_matches_league(sofa, league_name):
            continue
        existing = next((k for k, v in by_pair.items() if teams_equal(v["home"], sofa["home"]) and teams_equal(v["away"], sofa["away"])), None)
        if existing is None:
            by_pair[pair] = {
                "home": sofa["home"], "away": sofa["away"], "kickoff": sofa.get("kickoff", "Scheduled"),
                "odds": None, "completed": sofa.get("completed", False),
                "home_score": sofa.get("home_score"), "away_score": sofa.get("away_score"),
            }

    for (ev_date, _, _), oa in odds_api_map.items():
        if ev_date != date_iso:
            continue
        existing = next((k for k, v in by_pair.items() if teams_equal(v["home"], oa["home"]) and teams_equal(v["away"], oa["away"])), None)
        if existing is None:
            by_pair[(norm_name(oa["home"]), norm_name(oa["away"]))] = {
                "home": oa["home"], "away": oa["away"], "kickoff": oa.get("kickoff", "Scheduled"),
                "odds": None, "completed": False,
                "home_score": None, "away_score": None,
            }

    for _, af in api_fb_map.items():
        existing = next((k for k, v in by_pair.items() if teams_equal(v["home"], af["home"]) and teams_equal(v["away"], af["away"])), None)
        if existing is None:
            by_pair[(norm_name(af["home"]), norm_name(af["away"]))] = {
                "home": af["home"], "away": af["away"], "kickoff": af.get("kickoff", "Scheduled"),
                "odds": None, "completed": af.get("completed", False),
                "home_score": af.get("home_score"), "away_score": af.get("away_score"),
            }

    fallback = fetch_mackolik_odds(date_iso, tuple((v["home"], v["away"]) for v in by_pair.values()))
    fixtures = []
    for item in by_pair.values():
        home, away = item["home"], item["away"]
        sofa = next((c for c in sofa_events.values() if _sofa_event_matches_league(c, league_name) and teams_equal(c["home"], home) and teams_equal(c["away"], away)), None)
        if sofa and sofa.get("completed") and sofa.get("home_score") is not None and sofa.get("away_score") is not None:
            item["completed"] = True
            item["home_score"] = sofa["home_score"]
            item["away_score"] = sofa["away_score"]
        # Priority: 1. The Odds API, 2. API-Football (all 64 / lower leagues), 3. Oddstake, 4. ESPN, 5. SofaScore, 6. Mackolik
        oa_entry = next(
            (v for (ev_d, h_k, a_k), v in odds_api_map.items() if ev_d == date_iso and teams_equal(h_k, home) and teams_equal(a_k, away)),
            None,
        )
        af_entry = next(
            (v for (h_k, a_k), v in api_fb_map.items() if teams_equal(h_k, home) and teams_equal(a_k, away)),
            None,
        )
        if af_entry and af_entry.get("completed") and af_entry.get("home_score") is not None and af_entry.get("away_score") is not None:
            item["completed"] = True
            item["home_score"] = af_entry["home_score"]
            item["away_score"] = af_entry["away_score"]
        os_key = next((k for k in oddstake_map if teams_equal(k[0], home) and teams_equal(k[1], away)), None)
        os_entry = oddstake_map[os_key] if os_key else None
        odds = None
        if oa_entry and oa_entry.get("ms1") and oa_entry.get("ms0") and oa_entry.get("ms2"):
            odds = {
                "ms1": oa_entry["ms1"], "ms0": oa_entry["ms0"], "ms2": oa_entry["ms2"],
                "u25": oa_entry.get("u25"), "o25": oa_entry.get("o25"),
                "provider": oa_entry.get("provider", "The Odds API"),
            }
        if not odds and af_entry and af_entry.get("ms1") and af_entry.get("ms0") and af_entry.get("ms2"):
            odds = {
                "ms1": af_entry["ms1"], "ms0": af_entry["ms0"], "ms2": af_entry["ms2"],
                "u25": af_entry.get("u25"), "o25": af_entry.get("o25"),
                "provider": af_entry.get("provider") or "API-Football",
            }
        if not odds and os_entry and os_entry.get("ms1") and os_entry.get("ms0") and os_entry.get("ms2"):
            odds = {
                "ms1": os_entry["ms1"], "ms0": os_entry["ms0"], "ms2": os_entry["ms2"],
                "u25": os_entry.get("u25"), "o25": os_entry.get("o25"),
                "provider": "Oddstake",
            }
        if not odds:
            odds = item.get("odds")
        if not odds and sofa and sofa.get("id"):
            odds = _sofascore_odds_for_event(sofa["id"])
        if not odds:
            mk = next((k for k in fallback if teams_equal(k[0], home) and teams_equal(k[1], away)), None)
            if mk:
                odds = fallback[mk]
        # Fill missing O/U 2.5 from any higher-priority source that supplied it separately
        for extra in (oa_entry, af_entry, os_entry):
            if odds and extra:
                if not odds.get("u25") and extra.get("u25"):
                    odds["u25"] = extra["u25"]
                if not odds.get("o25") and extra.get("o25"):
                    odds["o25"] = extra["o25"]
        if odds:
            ms1, ms0, ms2, u25, o25 = odds["ms1"], odds["ms0"], odds["ms2"], odds.get("u25"), odds.get("o25")
            has_live, src = True, odds.get("provider", "Live odds")
        else:
            ms1 = ms0 = ms2 = None
            u25 = (
                (oa_entry.get("u25") if oa_entry else None)
                or (af_entry.get("u25") if af_entry else None)
                or (os_entry.get("u25") if os_entry else None)
            )
            o25 = (
                (oa_entry.get("o25") if oa_entry else None)
                or (af_entry.get("o25") if af_entry else None)
                or (os_entry.get("o25") if os_entry else None)
            )
            has_live, src = False, "Manual / unavailable"
        ft_label = f" • FT {item['home_score']}-{item['away_score']}" if item.get("completed") and item.get("home_score") is not None and item.get("away_score") is not None else ""
        odds_label = f" • 1:{ms1:.2f} | X:{ms0:.2f} | 2:{ms2:.2f}" if has_live else " • odds unavailable"
        tip_str = ""
        if os_entry and os_entry.get("tip_label"):
            tip_str = f"{os_entry['tip_label']}" + (f" @ {os_entry['tip_odds']:.2f}" if os_entry.get("tip_odds") else "")
        fixtures.append({
            "home": home, "away": away, "kickoff": item["kickoff"],
            "ms1": ms1, "ms0": ms0, "ms2": ms2, "u25": u25, "o25": o25,
            "has_live": has_live, "has_live_ou": bool(u25 and o25), "odds_source": src,
            "oddstake_tip": tip_str or None,
            "completed": bool(item.get("completed")) and item.get("home_score") is not None and item.get("away_score") is not None,
            "home_score": item.get("home_score"), "away_score": item.get("away_score"),
            "label": f"{home} vs {away} ({item['kickoff']}{ft_label}{odds_label})",
        })
    return sorted(fixtures, key=lambda x: x["kickoff"])


def fair_probs_1x2(ms1: float, ms0: float, ms2: float) -> tuple[float, float, float]:
    inv = (1.0 / ms1, 1.0 / ms0, 1.0 / ms2)
    s = sum(inv)
    return (inv[0] / s, inv[1] / s, inv[2] / s)


def fair_prob_over(u25: float | None, o25: float | None) -> float | None:
    if not (u25 and o25 and u25 > 1.0 and o25 > 1.0):
        return None
    iu, io_ = 1.0 / u25, 1.0 / o25
    return io_ / (iu + io_)


def fav_role(ms1: float, ms2: float, tol: float = 0.25) -> str:
    if ms1 < ms2 - tol:
        return "home_fav"
    if ms2 < ms1 - tol:
        return "away_fav"
    return "balanced"


def filter_historical_matches(
    pool: list[dict],
    target: dict,
    mode: str,
    sample_n: int,
    match_role: bool = True,
    use_ou_dist: bool = True,
    same_venue_h2h: bool = False,
    sort_h2h_by_date: bool = True,
    bounds: dict | None = None,
) -> list[dict]:
    if not pool:
        return []
    has_target_1x2 = (
        target.get("ms1") is not None
        and target.get("ms0") is not None
        and target.get("ms2") is not None
    )
    t_role = fav_role(target["ms1"], target["ms2"]) if has_target_1x2 else None
    t_1x2 = fair_probs_1x2(target["ms1"], target["ms0"], target["ms2"]) if has_target_1x2 else None
    t_ov = fair_prob_over(target.get("u25"), target.get("o25")) if use_ou_dist else None

    candidates = []
    for r in pool:
        is_h2h_rev = False
        if mode == "Same Home Team + Similar Odds":
            if not teams_equal(r["home"], target["home"]):
                continue
        elif mode == "Same Away Team + Similar Odds":
            if not teams_equal(r["away"], target["away"]):
                continue
        elif mode == "Head-to-Head Only":
            direct = teams_equal(r["home"], target["home"]) and teams_equal(r["away"], target["away"])
            reverse = teams_equal(r["home"], target["away"]) and teams_equal(r["away"], target["home"])
            if same_venue_h2h and not direct:
                continue
            if not (direct or reverse):
                continue
            is_h2h_rev = bool(reverse and not direct)
        elif mode == "Custom Min-Max Odds Box" and bounds:
            checks = (
                ("ms1", r["ms1"]), ("ms0", r["ms0"]), ("ms2", r["ms2"]),
                ("u25", r["u25"]), ("o25", r["o25"]),
            )
            ok = True
            for key, val in checks:
                lo, hi = bounds.get(key, (None, None))
                if lo is None and hi is None:
                    continue
                if val is None:
                    ok = False
                    break
                if (lo is not None and val < lo) or (hi is not None and val > hi):
                    ok = False
                    break
            if not ok:
                continue

        if has_target_1x2 and match_role and mode not in ("Head-to-Head Only", "Custom Min-Max Odds Box"):
            if fav_role(r["ms1"], r["ms2"]) != t_role:
                continue

        if mode == "Head-to-Head Only" and sort_h2h_by_date:
            dist = 0.0
        elif has_target_1x2 and t_1x2 is not None:
            r_1x2 = (
                fair_probs_1x2(r["ms2"], r["ms0"], r["ms1"])
                if is_h2h_rev
                else fair_probs_1x2(r["ms1"], r["ms0"], r["ms2"])
            )
            d_1x2 = sum((a - b) ** 2 for a, b in zip(r_1x2, t_1x2)) / 3.0
            if t_ov is not None:
                r_ov = fair_prob_over(r.get("u25"), r.get("o25"))
                if r_ov is not None:
                    dist = math.sqrt(0.70 * d_1x2 + 0.30 * ((r_ov - t_ov) ** 2))
                else:
                    dist = math.sqrt(d_1x2) + 0.08
            else:
                dist = math.sqrt(d_1x2)
        elif t_ov is not None:
            r_ov = fair_prob_over(r.get("u25"), r.get("o25"))
            dist = abs(r_ov - t_ov) if r_ov is not None else 1.0
        else:
            # No odds entered: sort strictly most-recent first with zero fake-odds bias
            dist = 0.0
        row_out = {**r, "_h2h_rev": is_h2h_rev} if mode == "Head-to-Head Only" else r
        candidates.append((dist, row_out))

    candidates.sort(key=lambda item: (item[0], -item[1]["date"].toordinal()))
    if mode == "Custom Min-Max Odds Box" and sample_n <= 0:
        return [r for _, r in candidates]
    return [r for _, r in candidates[:sample_n]]


def fair_round_100(p1: float, px: float, p2: float) -> tuple[int, int, int]:
    raw = [max(0.0, float(v)) if math.isfinite(float(v)) else 0.0 for v in (p1, px, p2)]
    tot = sum(raw)
    if tot <= 0.0:
        raw, tot = [1.0, 1.0, 1.0], 3.0
    scaled = [(x / tot) * 100.0 for x in raw]
    floors = [int(math.floor(x)) for x in scaled]
    order = sorted(range(3), key=lambda i: scaled[i] - floors[i], reverse=True)
    for i in range(100 - sum(floors)):
        floors[order[i]] += 1
    return floors[0], floors[1], floors[2]


def league_1x2_rates(pool: list[dict]) -> tuple[float, float, float]:
    n = len(pool)
    if n == 0:
        return (0.44, 0.26, 0.30)
    c1 = sum(1 for r in pool if r["result"] == 0) + 1.0
    cx = sum(1 for r in pool if r["result"] == 1) + 1.0
    c2 = sum(1 for r in pool if r["result"] == 2) + 1.0
    tot = c1 + cx + c2
    return (c1 / tot, cx / tot, c2 / tot)


def summarize_sample(
    matches: list[dict],
    signal_threshold: float = 0.70,
    league_1x2: tuple[float, float, float] | None = None,
    target_odds: tuple[float, float, float] | None = None,
    smooth_prior: float = 0.0,
) -> dict:
    lg_r = league_1x2 if league_1x2 is not None else (0.44, 0.26, 0.30)
    mkt_p = fair_probs_1x2(*target_odds) if target_odds is not None else None
    alpha = max(0.0, float(smooth_prior))
    n = len(matches)
    if n == 0:
        fb = fair_round_100(*lg_r)
        return {
            "n": 0, "o25_cnt": 0, "o25_pct": None, "o35_cnt": 0, "o35_pct": None,
            "o45_cnt": 0, "o45_pct": None, "btts_cnt": 0, "btts_pct": None,
            "avg_goals": None, "h_cnt": 0, "d_cnt": 0, "a_cnt": 0,
            "h2h_rev_cnt": 0, "smooth_prior": alpha,
            "h_pct": None, "d_pct": None, "a_pct": None,
            "pred_1x2_probs": lg_r, "pred_1x2_pct": fb,
            "mkt_1x2_probs": mkt_p,
            "pick_1x2_label": "No historical sample (league prior shown)",
            "pick_1x2_confidence": "Unavailable",
            "primary_expectation": "NO MATCHING HISTORICAL GAMES",
            "expectation_kind": "none",
        }
    o25_cnt = sum(1 for m in matches if m["o25_hit"])
    o35_cnt = sum(1 for m in matches if m["o35_hit"])
    o45_cnt = sum(1 for m in matches if m["o45_hit"])
    btts_cnt = sum(1 for m in matches if m["btts_hit"])
    tot_goals = sum(m["goals"] for m in matches)
    aligned_res = [(2 - int(m["result"])) if m.get("_h2h_rev") else int(m["result"]) for m in matches]
    h_cnt = sum(1 for res in aligned_res if res == 0)
    d_cnt = sum(1 for res in aligned_res if res == 1)
    a_cnt = sum(1 for res in aligned_res if res == 2)
    h2h_rev_cnt = sum(1 for m in matches if m.get("_h2h_rev"))
    o25_rate = o25_cnt / n

    # Optional Dirichlet smoothing (alpha=0 uses pure raw matched sample, sums to 100%)
    denom = n + alpha
    p1 = (h_cnt + alpha * lg_r[0]) / denom
    px = (d_cnt + alpha * lg_r[1]) / denom
    p2 = (a_cnt + alpha * lg_r[2]) / denom
    pt = p1 + px + p2
    pred_probs = (p1 / pt, px / pt, p2 / pt)
    pred_pct = fair_round_100(*pred_probs)

    ordered = sorted(zip(("Home Win (1)", "Draw (X)", "Away Win (2)"), pred_pct), key=lambda x: x[1], reverse=True)
    top_lbl, top_val = ordered[0]
    tied_leaders = [lbl for lbl, val in ordered if val == top_val]
    if len(tied_leaders) > 1:
        top_lbl = "Tie: " + " / ".join(tied_leaders)
    gap = top_val - ordered[1][1]
    if n < 10:
        conf_1x2 = f"Small sample (n={n}) — unreliable"
    elif top_val >= 58 and gap >= 12:
        conf_1x2 = "Strong lean" if n >= 20 else f"Moderate lean (limited n={n})"
    elif top_val >= 48 and gap >= 7:
        conf_1x2 = "Moderate lean"
    elif gap >= 5:
        conf_1x2 = "Slight lean"
    else:
        conf_1x2 = "Toss-up — no clear edge"

    if n < 5:
        expectation = f"SMALL SAMPLE (n={n}) — NO RELIABLE SIGNAL"
        kind = "neutral"
    elif o25_rate >= signal_threshold:
        expectation = "OVER 2.5 GOALS"
        kind = "over"
    elif o25_rate <= (1.0 - signal_threshold):
        expectation = "UNDER 2.5 GOALS"
        kind = "under"
    else:
        expectation = "NO CLEAR GOAL-LINE SIGNAL"
        kind = "neutral"

    return {
        "n": n,
        "o25_cnt": o25_cnt, "o25_pct": round(o25_rate * 100.0, 1),
        "o35_cnt": o35_cnt, "o35_pct": round(o35_cnt / n * 100.0, 1),
        "o45_cnt": o45_cnt, "o45_pct": round(o45_cnt / n * 100.0, 1),
        "btts_cnt": btts_cnt, "btts_pct": round(btts_cnt / n * 100.0, 1),
        "avg_goals": round(tot_goals / n, 2),
        "h_cnt": h_cnt, "d_cnt": d_cnt, "a_cnt": a_cnt,
        "h2h_rev_cnt": h2h_rev_cnt, "smooth_prior": alpha,
        "h_pct": round(h_cnt / n * 100.0, 1),
        "d_pct": round(d_cnt / n * 100.0, 1),
        "a_pct": round(a_cnt / n * 100.0, 1),
        "pred_1x2_probs": pred_probs,
        "pred_1x2_pct": pred_pct,
        "mkt_1x2_probs": mkt_p,
        "pick_1x2_label": top_lbl,
        "pick_1x2_pct": top_val,
        "pick_1x2_gap": gap,
        "pick_1x2_confidence": conf_1x2,
        "primary_expectation": expectation,
        "expectation_kind": kind,
    }


def build_display_df(matched: list[dict], target: dict) -> pd.DataFrame:
    rows = []
    for idx, m in enumerate(matched, start=1):
        rows.append({
            "No": idx,
            "Home": m["home"],
            "Away": m["away"],
            "League": m["league"],
            "1": round(m["ms1"], 2),
            "X": round(m["ms0"], 2),
            "2": round(m["ms2"], 2),
            "U 2.5": round(m["u25"], 2) if m.get("u25") is not None else "-",
            "O 2.5": round(m["o25"], 2) if m.get("o25") is not None else "-",
            "HT": m["ht"],
            "FT": m["ft"],
            "Goals": m["goals"],
            "2.5": "OVER" if m["o25_hit"] else "UNDER",
            "3.5": "OVER" if m["o35_hit"] else "UNDER",
            "4.5": "OVER" if m["o45_hit"] else "UNDER",
        })
    is_done = bool(target.get("completed") and target.get("home_score") is not None and target.get("away_score") is not None)
    if is_done:
        hg, ag = int(target["home_score"]), int(target["away_score"])
        g_tot = hg + ag
        ft_txt, g_txt = f"{hg}-{ag}", g_tot
        r25 = "OVER" if g_tot >= 3 else "UNDER"
        r35 = "OVER" if g_tot >= 4 else "UNDER"
        r45 = "OVER" if g_tot >= 5 else "UNDER"
    else:
        ft_txt, g_txt, r25, r35, r45 = "—", "—", "—", "—", "—"

    rows.append({
        "No": len(rows) + 1,
        "Home": target["home"],
        "Away": target["away"],
        "League": target["league"],
        "1": round(target["ms1"], 2) if target.get("ms1") is not None else "—",
        "X": round(target["ms0"], 2) if target.get("ms0") is not None else "—",
        "2": round(target["ms2"], 2) if target.get("ms2") is not None else "—",
        "U 2.5": round(target["u25"], 2) if target.get("u25") is not None else "—",
        "O 2.5": round(target["o25"], 2) if target.get("o25") is not None else "—",
        "HT": "—",
        "FT": ft_txt,
        "Goals": g_txt,
        "2.5": r25,
        "3.5": r35,
        "4.5": r45,
    })
    return pd.DataFrame(rows)


def style_comparison_df(df: pd.DataFrame):
    last_idx = len(df) - 1

    def cell_style(val):
        if val == "OVER":
            return "background-color: #bbf7d0; color: #14532d; font-weight: 700; text-align: center;"
        if val == "UNDER":
            return "background-color: #e2e8f0; color: #334155; font-weight: 600; text-align: center;"
        return "text-align: center;"

    def row_bold(row):
        if row.name == last_idx:
            return ["background-color: #fef3c7; font-weight: 700; color: #111827;" for _ in row]
        return ["" for _ in row]

    fmt = {c: (lambda v: f"{v:.2f}" if isinstance(v, (int, float)) else v) for c in ("1", "X", "2", "U 2.5", "O 2.5")}
    return df.style.apply(row_bold, axis=1).map(cell_style, subset=["2.5", "3.5", "4.5"]).format(fmt)


def export_styled_xlsx(df: pd.DataFrame, summary: dict, target: dict) -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Match Comparison"

    header_fill = PatternFill("solid", fgColor="1E293B")
    header_font = Font(color="FFFFFF", bold=True, size=10)
    over_fill = PatternFill("solid", fgColor="BBF7D0")
    over_font = Font(color="14532D", bold=True, size=10)
    under_fill = PatternFill("solid", fgColor="E2E8F0")
    under_font = Font(color="334155", bold=True, size=10)
    target_fill = PatternFill("solid", fgColor="FEF3C7")
    target_font = Font(color="111827", bold=True, size=10)
    zebra_fill = PatternFill("solid", fgColor="F8FAFC")
    thin = Side(border_style="thin", color="CBD5E1")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    center = Alignment(horizontal="center", vertical="center")

    cols = list(df.columns)
    for c_idx, col_name in enumerate(cols, start=1):
        cell = ws.cell(row=1, column=c_idx, value=col_name)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = center
        cell.border = border

    n_rows = len(df)
    for r_i, (_, row) in enumerate(df.iterrows(), start=2):
        is_target = (r_i - 2) == (n_rows - 1)
        for c_i, col_name in enumerate(cols, start=1):
            val = row[col_name]
            cell = ws.cell(row=r_i, column=c_i, value=val)
            cell.alignment = center
            cell.border = border
            if col_name in ("1", "X", "2", "U 2.5", "O 2.5") and isinstance(val, (int, float)):
                cell.number_format = "0.00"
            if is_target:
                cell.fill = target_fill
                cell.font = target_font
            elif col_name in ("2.5", "3.5", "4.5") and val == "OVER":
                cell.fill = over_fill
                cell.font = over_font
            elif col_name in ("2.5", "3.5", "4.5") and val == "UNDER":
                cell.fill = under_fill
                cell.font = under_font
            elif r_i % 2 == 1:
                cell.fill = zebra_fill

    # Summary block below the table
    sr = n_rows + 3
    ws.cell(row=sr, column=1, value=f"MATCH SUMMARY: {target['home']} - {target['away']}").font = Font(bold=True, size=11)
    if summary["n"] > 0:
        p1_i, px_i, p2_i = summary["pred_1x2_pct"]
        a_val = summary.get("smooth_prior", 0.0)
        mode_lbl = f"smoothed α={a_val:g}" if a_val > 0 else "raw sample α=0"
        lines = [
            f"1X2 PREDICTION ({mode_lbl}, sums to 100%): 1: {p1_i}% | X: {px_i}% | 2: {p2_i}% ({summary['pick_1x2_label']} - {summary['pick_1x2_confidence']})",
            f"Raw Filtered 1X2: 1={summary['h_cnt']}/{summary['n']} ({summary['h_pct']:.0f}%) | X={summary['d_cnt']}/{summary['n']} ({summary['d_pct']:.0f}%) | 2={summary['a_cnt']}/{summary['n']} ({summary['a_pct']:.0f}%)",
            f"OVER 2.5 GOALS: {summary['o25_cnt']}/{summary['n']} ({summary['o25_pct']:.0f}%)",
            f"OVER 3.5 GOALS: {summary['o35_cnt']}/{summary['n']} ({summary['o35_pct']:.0f}%)",
            f"OVER 4.5 GOALS: {summary['o45_cnt']}/{summary['n']} ({summary['o45_pct']:.0f}%)",
            f"BTTS (Both Score): {summary['btts_cnt']}/{summary['n']} ({summary['btts_pct']:.0f}%)",
            f"Goal Average: {summary['avg_goals']:.2f}",
            f"Primary Goal Expectation: {summary['primary_expectation']}",
        ]
    else:
        lines = ["No matching historical games found for the active filter."]
    for i, text in enumerate(lines, start=1):
        c = ws.cell(row=sr + i, column=1, value=text)
        c.font = Font(bold=(i == len(lines)), size=10)

    # Auto-fit column widths
    for c_i, col_name in enumerate(cols, start=1):
        max_len = max([len(str(col_name))] + [len(str(df.iloc[r][col_name])) for r in range(n_rows)])
        ws.column_dimensions[get_column_letter(c_i)].width = min(28, max(8, max_len + 3))
    ws.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{n_rows + 1}"
    ws.freeze_panes = "A2"

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _pdf_fonts():
    here = os.path.dirname(os.path.abspath(__file__))
    for folder in (here, "/usr/share/fonts/truetype/dejavu"):
        reg, bold = os.path.join(folder, "DejaVuSans.ttf"), os.path.join(folder, "DejaVuSans-Bold.ttf")
        if os.path.isfile(reg) and os.path.isfile(bold):
            try:
                pdfmetrics.registerFont(TTFont("DejaVu", reg))
                pdfmetrics.registerFont(TTFont("DejaVu-Bold", bold))
                registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVu-Bold", italic="DejaVu", boldItalic="DejaVu-Bold")
                return "DejaVu", "DejaVu-Bold"
            except Exception:
                pass
    return "Helvetica", "Helvetica-Bold"


def export_pdf(df: pd.DataFrame, summary: dict, target: dict, filter_label: str) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=20, rightMargin=20, topMargin=20, bottomMargin=20)
    styles = getSampleStyleSheet()
    font, font_bold = _pdf_fonts()
    styles["Normal"].fontName = font
    styles["Title"].fontName = font_bold

    story = [
        Paragraph(f"<b>{xml_escape(target['home'].upper())} vs {xml_escape(target['away'].upper())}</b>", styles["Title"]),
        Paragraph(f"{xml_escape(target['league'])} &nbsp;|&nbsp; Date: {xml_escape(target['date_str'])} &nbsp;|&nbsp; Filter: {xml_escape(filter_label)}", styles["Normal"]),
        Spacer(1, 10),
    ]

    cols = list(df.columns)
    small = styles["Normal"].clone("cell", fontSize=6.5, leading=8, alignment=1)
    head = small.clone("head", textColor=colors.white, fontName=font_bold)
    tbl_data = [[Paragraph(xml_escape(str(c)), head) for c in cols]]
    for _, row in df.iterrows():
        cells = []
        for c in cols:
            v = row[c]
            txt = f"{v:.2f}" if isinstance(v, (int, float)) and c in ("1", "X", "2", "U 2.5", "O 2.5") else str(v)
            cells.append(Paragraph(xml_escape(txt), small))
        tbl_data.append(cells)

    col_w = [doc.width / len(cols)] * len(cols)
    tbl = Table(tbl_data, colWidths=col_w, repeatRows=1)
    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#fef3c7")),
    ]
    for r_i, (_, row) in enumerate(df.iterrows(), start=1):
        if r_i == len(df):
            continue
        if r_i % 2 == 0:
            style_cmds.append(("BACKGROUND", (0, r_i), (-1, r_i), colors.HexColor("#f8fafc")))
        for col_name in ("2.5", "3.5", "4.5"):
            c_i = cols.index(col_name)
            if row[col_name] == "OVER":
                style_cmds.append(("BACKGROUND", (c_i, r_i), (c_i, r_i), colors.HexColor("#bbf7d0")))
            elif row[col_name] == "UNDER":
                style_cmds.append(("BACKGROUND", (c_i, r_i), (c_i, r_i), colors.HexColor("#e2e8f0")))
    tbl.setStyle(TableStyle(style_cmds))
    story.extend([tbl, Spacer(1, 12)])

    if summary["n"] > 0:
        p1_i, px_i, p2_i = summary["pred_1x2_pct"]
        a_val = summary.get("smooth_prior", 0.0)
        mode_lbl = f"smoothed α={a_val:g}" if a_val > 0 else "raw sample α=0"
        for line in (
            f"<b>1X2 PREDICTION ({mode_lbl}):</b> 1: {p1_i}% | X: {px_i}% | 2: {p2_i}% &nbsp;({xml_escape(summary['pick_1x2_label'])} — {xml_escape(summary['pick_1x2_confidence'])})",
            f"<b>RAW FILTERED 1X2:</b> 1: {summary['h_cnt']}/{summary['n']} ({summary['h_pct']:.0f}%) | X: {summary['d_cnt']}/{summary['n']} ({summary['d_pct']:.0f}%) | 2: {summary['a_cnt']}/{summary['n']} ({summary['a_pct']:.0f}%)",
            f"<b>OVER 2.5 GOALS:</b> {summary['o25_cnt']}/{summary['n']} ({summary['o25_pct']:.0f}%)",
            f"<b>OVER 3.5 GOALS:</b> {summary['o35_cnt']}/{summary['n']} ({summary['o35_pct']:.0f}%)",
            f"<b>OVER 4.5 GOALS:</b> {summary['o45_cnt']}/{summary['n']} ({summary['o45_pct']:.0f}%)",
            f"<b>BTTS:</b> {summary['btts_cnt']}/{summary['n']} ({summary['btts_pct']:.0f}%)",
            f"<b>GOAL AVERAGE:</b> {summary['avg_goals']:.2f}",
            f"<b>PRIMARY GOAL EXPECTATION:</b> {xml_escape(summary['primary_expectation'])}",
        ):
            story.extend([Paragraph(line, styles["Normal"]), Spacer(1, 4)])
    doc.build(story)
    return buf.getvalue()


def run_filter_backtest(
    all_rows: list[dict],
    mode: str,
    sample_n: int,
    match_role: bool,
    use_ou_dist: bool,
    signal_threshold: float,
    same_venue_h2h: bool = False,
    sort_h2h_by_date: bool = True,
    smooth_prior: float = 0.0,
    eval_matches: int = 380,
    min_prior: int = 200,
) -> dict | None:
    if len(all_rows) <= min_prior + 20:
        return None
    start_idx = max(min_prior, len(all_rows) - int(eval_matches))
    over_signals = []
    under_signals = []
    brier_model = []
    brier_base = []
    all_actuals = []
    res_preds = []
    res_actuals = []

    # Chronological walk-forward with strict date < target_date cutoff
    i = start_idx
    while i < len(all_rows):
        day = all_rows[i]["date"]
        batch = []
        while i < len(all_rows) and all_rows[i]["date"] == day:
            batch.append(all_rows[i])
            i += 1
        prior = [r for r in all_rows[:i - len(batch)] if r["date"] < day]
        if len(prior) < min_prior:
            continue
        lg_o25_rate = sum(1 for r in prior if r["o25_hit"]) / len(prior)
        lg_1x2 = league_1x2_rates(prior)
        for m in batch:
            matched = filter_historical_matches(
                prior,
                target=m,
                mode=mode,
                sample_n=sample_n,
                match_role=match_role,
                use_ou_dist=use_ou_dist,
                same_venue_h2h=same_venue_h2h,
                sort_h2h_by_date=sort_h2h_by_date,
            )
            if len(matched) < min(5, sample_n):
                continue
            rate = sum(1 for x in matched if x["o25_hit"]) / len(matched)
            actual = 1 if m["o25_hit"] else 0
            all_actuals.append(actual)
            brier_model.append((rate - actual) ** 2)
            brier_base.append((lg_o25_rate - actual) ** 2)
            if rate >= signal_threshold:
                over_signals.append(actual)
            elif rate <= (1.0 - signal_threshold):
                under_signals.append(1 - actual)
            # 1X2 prediction evaluation (matches sidebar smoothing setting)
            sm = summarize_sample(
                matched,
                signal_threshold=signal_threshold,
                league_1x2=lg_1x2,
                smooth_prior=smooth_prior,
            )
            res_preds.append(sm["pred_1x2_probs"])
            res_actuals.append(m["result"])

    if not all_actuals:
        return None
    lg_avg = sum(all_actuals) / len(all_actuals)
    nr = len(res_actuals)
    acc_1x2 = sum(1 for p, y in zip(res_preds, res_actuals) if max(range(3), key=lambda k: p[k]) == y) / nr * 100.0
    brier_1x2 = sum(sum((p[k] - (1.0 if k == y else 0.0)) ** 2 for k in range(3)) for p, y in zip(res_preds, res_actuals)) / nr
    ll_1x2 = -sum(math.log(max(1e-9, p[y])) for p, y in zip(res_preds, res_actuals)) / nr
    bias_1x2 = [
        round((sum(p[k] for p in res_preds) / nr - sum(1 for y in res_actuals if y == k) / nr) * 100.0, 2)
        for k in range(3)
    ]
    # Reproducible three-way random (coin-flip) 1X2 benchmark
    rng = random.Random(20270102)
    rand_picks = [rng.randrange(3) for _ in res_actuals]
    rand_correct = sum(1 for pk, y in zip(rand_picks, res_actuals) if pk == y)
    rand_counts = [rand_picks.count(0), rand_picks.count(1), rand_picks.count(2)]
    return {
        "evaluated": len(all_actuals),
        "league_o25_pct": round(lg_avg * 100.0, 1),
        "over_signals": len(over_signals),
        "over_hit_pct": round(sum(over_signals) / len(over_signals) * 100.0, 1) if over_signals else None,
        "under_signals": len(under_signals),
        "under_hit_pct": round(sum(under_signals) / len(under_signals) * 100.0, 1) if under_signals else None,
        "brier_filter": round(sum(brier_model) / len(brier_model), 4),
        "brier_baseline": round(sum(brier_base) / len(brier_base), 4),
        "acc_1x2": round(acc_1x2, 1),
        "brier_1x2": round(brier_1x2, 4),
        "ll_1x2": round(ll_1x2, 4),
        "bias_1x2": bias_1x2,
        "random_acc_1x2": round(rand_correct / nr * 100.0, 1),
        "random_expected_1x2": 33.3,
        "random_counts_1x2": rand_counts,
        "random_brier_1x2": round(2.0 / 3.0, 4),
        "random_ll_1x2": round(math.log(3.0), 4),
    }


st.title("⚽ Historical Odds & Goals Matcher")
st.caption("Exact team + odds profile lookup · Green OVER / Grey UNDER comparison table · Styled Excel, CSV & PDF exports")

with st.sidebar:
    st.header("⚙️ Filter Settings")
    filter_mode = st.selectbox(
        "Filter Mode",
        [
            "Same Home Team + Similar Odds",
            "Same Away Team + Similar Odds",
            "Same League + Similar Odds",
            "Head-to-Head Only",
            "Custom Min-Max Odds Box",
        ],
        index=0,
    )
    n_seasons = st.select_slider("Historical Seasons", options=[3, 5, 10], value=10)
    sample_n = st.select_slider("Matches to Compare (Top N)", options=[5, 10, 15, 20, 30, 50], value=5)
    match_role = st.checkbox(
        "Match favourite role (Home fav / Balanced / Away fav)",
        value=True,
        help="Ensures an underdog home side is only compared against past games where it was also not the favourite.",
    )
    use_ou_dist = st.checkbox("Include U/O 2.5 odds in similarity", value=True)
    same_venue_h2h = st.checkbox("H2H: same home/away venue only", value=False)
    sort_h2h_by_date = st.checkbox(
        "H2H: sort by most recent date",
        value=True,
        help="In Head-to-Head Only mode, shows the latest meetings first instead of reordering by odds similarity.",
    )
    signal_thresh = st.slider("Primary signal threshold (%)", 60, 90, 70, 5) / 100.0
    smooth_alpha = st.slider(
        "1X2 smoothing strength (α)",
        min_value=0,
        max_value=16,
        value=0,
        step=1,
        help="0 = pure raw matched sample (no league-prior pull toward Home). Higher values blend toward the league's historical 1X2 average.",
    )

    st.divider()
    st.header("🔑 Live Odds APIs (Optional)")
    try:
        _secret_odds_key = str(st.secrets.get("ODDS_API_KEY", "") or "").strip()
    except Exception:
        _secret_odds_key = ""
    if not _secret_odds_key:
        _secret_odds_key = str(os.environ.get("ODDS_API_KEY", "") or "").strip()
    if _secret_odds_key:
        odds_api_key = _secret_odds_key
        st.caption("The Odds API key loaded from secrets/env (20 major leagues, 6h cache).")
    else:
        odds_api_key = st.text_input(
            "The Odds API Key",
            type="password",
            key="odds_api_key_input",
            help="Free tier (500 credits/mo) at the-odds-api.com. Covers 20 major leagues with 1X2 + O/U 2.5 (6h cache).",
        ).strip()

    try:
        _secret_af_key = str(st.secrets.get("API_FOOTBALL_KEY", "") or "").strip()
    except Exception:
        _secret_af_key = ""
    if not _secret_af_key:
        _secret_af_key = str(os.environ.get("API_FOOTBALL_KEY", "") or "").strip()
    if _secret_af_key:
        api_football_key = _secret_af_key
        st.caption("API-Football key loaded from secrets/env (all 64 / lower leagues, 6h cache).")
    else:
        api_football_key = st.text_input(
            "API-Football Key (lower leagues)",
            type="password",
            key="api_football_key_input",
            help="Free tier (100 req/day) at api-sports.io. Covers all 64 leagues dynamically (~2 req/league/date, 6h cache).",
        ).strip()

    if not odds_api_key and not api_football_key:
        st.caption("No API keys set — uses Oddstake / ESPN / SofaScore / Mackolik fallbacks.")

    st.divider()
    st.header("📂 Upload CSV / Excel")
    uploaded = st.file_uploader("Historical file (.csv or .xlsx)", type=["csv", "xlsx", "xls"], key="hist_upload")
    use_uploaded_only = st.checkbox("Use uploaded file instead of web download", value=False)

    if st.button("↻ Clear cache & refresh data", key="refresh_btn"):
        st.cache_data.clear()
        st.rerun()

pending_date = st.session_state.pop("_pending_date", None)
if pending_date is not None:
    st.session_state["match_date"] = pending_date

with st.container(border=True):
    c_date, c_lg, c_next = st.columns([1, 2, 1])
    st.session_state.setdefault("match_date", datetime.now(timezone.utc).date())
    selected_date = c_date.date_input("Match Date", key="match_date")
    selected_league = c_lg.selectbox("League", list(LEAGUES.keys()), index=0, key="league_sel")
    c_next.write("")
    if c_next.button("➡️ Next match date", use_container_width=True, key="next_fx_btn"):
        found = None
        with st.spinner("Searching upcoming fixtures..."):
            for off in range(1, 31):
                cand = selected_date + timedelta(days=off)
                fx_c = fetch_fixtures_for_league(selected_league, cand.strftime("%Y%m%d"), cand.strftime("%Y-%m-%d"))
                if fx_c:
                    found = (cand, fx_c[0])
                    break
        if found:
            st.session_state["_pending_date"] = found[0]
            st.session_state["_fx_notice"] = f"Next fixture: {found[1]['home']} vs {found[1]['away']} on {found[0]:%d %b %Y}."
            st.rerun()
        else:
            st.warning("No scheduled fixtures found in the next 30 days. Select teams manually below.")
    if st.session_state.get("_fx_notice"):
        st.caption(st.session_state.pop("_fx_notice"))

    date_iso = selected_date.strftime("%Y-%m-%d")
    date_ymd = selected_date.strftime("%Y%m%d")

    uploaded_rows = load_uploaded_file(uploaded.getvalue(), uploaded.name, selected_league) if uploaded is not None else []
    if uploaded is not None:
        st.info(f"Loaded **{len(uploaded_rows)}** valid rows from `{uploaded.name}`.")

    if use_uploaded_only and uploaded_rows:
        all_rows = uploaded_rows
        day_fixtures = []
        failed_seasons = []
    else:
        day_fixtures = fetch_fixtures_for_league(
            selected_league,
            date_ymd,
            date_iso,
            odds_api_key=odds_api_key,
            api_football_key=api_football_key,
        )
        all_rows, failed_seasons = fetch_league_history(selected_league, n_seasons=n_seasons)
        if failed_seasons:
            st.warning(f"Missing/empty seasons for {selected_league}: `{', '.join(failed_seasons)}`.")
        if uploaded_rows:
            merged = {(r["date_str"], norm_name(r["home"]), norm_name(r["away"]), r["ft"]): r for r in all_rows}
            for r in uploaded_rows:
                merged[(r["date_str"], norm_name(r["home"]), norm_name(r["away"]), r["ft"])] = r
            all_rows = sorted(merged.values(), key=lambda x: (x["date"], norm_name(x["home"]), norm_name(x["away"])))

    # Strict pre-match cutoff: zero future leakage
    prior_pool = [r for r in all_rows if r["date"] < selected_date]

    team_map = {}
    for fx in day_fixtures:
        team_map.setdefault(norm_name(fx["home"]), fx["home"])
        team_map.setdefault(norm_name(fx["away"]), fx["away"])
    for r in prior_pool:
        team_map.setdefault(norm_name(r["home"]), r["home"])
        team_map.setdefault(norm_name(r["away"]), r["away"])
    all_teams = sorted(team_map.values()) or ["Home Team", "Away Team"]

    fx_labels = [fx["label"] for fx in day_fixtures] + ["✍️ Manual Team & Odds Selection"]
    chosen = st.selectbox(f"Matches on {selected_date:%d %b %Y} ({len(day_fixtures)} found)", fx_labels, index=0, key="fx_sel")
    selected_fx = None if chosen == "✍️ Manual Team & Odds Selection" else day_fixtures[fx_labels.index(chosen)]

    tc1, tc2 = st.columns(2)
    def_h = all_teams.index(selected_fx["home"]) if (selected_fx and selected_fx["home"] in all_teams) else 0
    def_a = all_teams.index(selected_fx["away"]) if (selected_fx and selected_fx["away"] in all_teams) else min(1, len(all_teams) - 1)
    home_team = tc1.selectbox("Home Team", all_teams, index=def_h, key="home_sel")
    away_team = tc2.selectbox("Away Team", all_teams, index=def_a, key="away_sel")

    if teams_equal(home_team, away_team):
        st.error("Choose two different teams.")
        st.stop()
    if selected_fx and not (teams_equal(home_team, selected_fx["home"]) and teams_equal(away_team, selected_fx["away"])):
        selected_fx = None

    lg_1x2 = league_1x2_rates(prior_pool)
    has_live_1x2 = bool(selected_fx and selected_fx.get("has_live") and selected_fx.get("ms1") and selected_fx.get("ms0") and selected_fx.get("ms2"))
    has_live_ou = bool(selected_fx and selected_fx.get("u25") and selected_fx.get("o25"))
    if has_live_1x2:
        d1 = float(selected_fx["ms1"])
        dx = float(selected_fx["ms0"])
        d2 = float(selected_fx["ms2"])
        st.success(f"Live 1X2 odds loaded from **{selected_fx.get('odds_source', 'provider')}**.")
    else:
        # Leave completely blank (None) when no live odds exist — zero synthetic/fixed odds bias!
        d1 = dx = d2 = None
        st.info("No live 1X2 odds available — boxes are intentionally blank. Enter real match odds manually, or leave blank to compare the most recent matching games without odds bias.")

    if has_live_ou:
        du = float(selected_fx["u25"])
        do = float(selected_fx["o25"])
    else:
        du = do = None
        st.caption("No live O/U 2.5 odds supplied — leave blank to omit O/U filtering, or enter real U/O 2.5 odds manually.")
    if selected_fx and selected_fx.get("oddstake_tip"):
        st.info(f"Oddstake tip signal (reference only, does not invent missing 1X2 odds): **{selected_fx['oddstake_tip']}**")

    fx_key = f"{selected_league}|{date_iso}|{norm_name(home_team)}|{norm_name(away_team)}|{1 if has_live_1x2 else 0}|{1 if has_live_ou else 0}"
    oc1, oc2, oc3, oc4, oc5 = st.columns(5)
    ms1 = oc1.number_input("1 (optional)", min_value=1.01, value=d1, step=0.05, key=f"in_1_{fx_key}")
    ms0 = oc2.number_input("X (optional)", min_value=1.01, value=dx, step=0.05, key=f"in_x_{fx_key}")
    ms2 = oc3.number_input("2 (optional)", min_value=1.01, value=d2, step=0.05, key=f"in_2_{fx_key}")
    u25 = oc4.number_input("2.5 UNDER (optional)", min_value=1.01, value=du, step=0.05, key=f"in_u25_{fx_key}")
    o25 = oc5.number_input("2.5 OVER (optional)", min_value=1.01, value=do, step=0.05, key=f"in_o25_{fx_key}")

    bounds = None
    if filter_mode == "Custom Min-Max Odds Box":
        with st.expander("Exact Min–Max Odds Box (Excel-style)", expanded=True):
            b1, b2, b3, b4, b5 = st.columns(5)
            def _pair(col, lbl, val, spread, max_v, kprefix):
                lo_d = max(1.01, round(val - spread, 2)) if val is not None else None
                hi_d = round(val + spread, 2) if val is not None else None
                return (
                    col.number_input(f"{lbl} min", 1.01, max_v, lo_d, 0.05, key=f"{kprefix}l_{fx_key}"),
                    col.number_input(f"{lbl} max", 1.01, max_v, hi_d, 0.05, key=f"{kprefix}h_{fx_key}"),
                )
            bounds = {
                "ms1": _pair(b1, "1", ms1, 0.50, 50.0, "b1"),
                "ms0": _pair(b2, "X", ms0, 0.40, 50.0, "bx"),
                "ms2": _pair(b3, "2", ms2, 0.50, 50.0, "b2"),
                "u25": _pair(b4, "U2.5", u25, 0.40, 20.0, "bu"),
                "o25": _pair(b5, "O2.5", o25, 0.40, 20.0, "bo"),
            }

target = {
    "home": home_team, "away": away_team, "league": selected_league,
    "date_str": date_iso, "ms1": ms1, "ms0": ms0, "ms2": ms2, "u25": u25, "o25": o25,
    "completed": bool(selected_fx and selected_fx.get("completed")),
    "home_score": selected_fx.get("home_score") if selected_fx else None,
    "away_score": selected_fx.get("away_score") if selected_fx else None,
}

matched = filter_historical_matches(
    prior_pool,
    target=target,
    mode=filter_mode,
    sample_n=sample_n,
    match_role=match_role,
    use_ou_dist=use_ou_dist,
    same_venue_h2h=same_venue_h2h,
    sort_h2h_by_date=sort_h2h_by_date,
    bounds=bounds,
)
target_odds_triple = (ms1, ms0, ms2) if (ms1 is not None and ms0 is not None and ms2 is not None) else None
summary = summarize_sample(
    matched,
    signal_threshold=signal_thresh,
    league_1x2=lg_1x2,
    target_odds=target_odds_triple,
    smooth_prior=float(smooth_alpha),
)
display_df = build_display_df(matched, target)

lg_o25_avg = round(sum(1 for r in prior_pool if r["o25_hit"]) / len(prior_pool) * 100.0, 1) if prior_pool else None
role_disp = fav_role(ms1, ms2).replace("_", " ").title() if (ms1 is not None and ms2 is not None) else "Not specified (no odds entered)"

st.caption(
    f"Pool: **{len(prior_pool)}** completed matches in **{selected_league}** dated before `{date_iso}` · "
    f"Active filter: **{filter_mode}** · Role: **`{role_disp}`**"
)
if 0 < len(matched) < sample_n and filter_mode != "Custom Min-Max Odds Box":
    st.warning(f"Only **{len(matched)}** matching games found (requested {sample_n}). Not padded with unrelated teams or leagues.")

st.dataframe(style_comparison_df(display_df), use_container_width=True, hide_index=True)

with st.container(border=True):
    st.markdown(f"### ⚽ {home_team.upper()} – {away_team.upper()}")
    if summary["n"] > 0:
        m1, m2, m3, m4, m5 = st.columns(5)
        delta_o25 = f"{summary['o25_pct'] - lg_o25_avg:+.1f} pp vs lg avg" if lg_o25_avg is not None else None
        m1.metric("OVER 2.5 GOALS", f"{summary['o25_cnt']}/{summary['n']} ({summary['o25_pct']:.0f}%)", delta_o25)
        m2.metric("OVER 3.5 GOALS", f"{summary['o35_cnt']}/{summary['n']} ({summary['o35_pct']:.0f}%)")
        m3.metric("OVER 4.5 GOALS", f"{summary['o45_cnt']}/{summary['n']} ({summary['o45_pct']:.0f}%)")
        m4.metric("BTTS (Both Score)", f"{summary['btts_cnt']}/{summary['n']} ({summary['btts_pct']:.0f}%)")
        m5.metric("Goal Average", f"{summary['avg_goals']:.2f}")

        hdr_mode = f"Smoothed, α={smooth_alpha}" if smooth_alpha > 0 else "Raw Sample, α=0"
        st.markdown(f"#### 1X2 Prediction ({hdr_mode}, Sums to 100%)")
        p1_i, px_i, p2_i = summary["pred_1x2_pct"]
        mkt_p = summary.get("mkt_1x2_probs")
        pcols = st.columns(3)
        for col, lbl, pct_i, exact_p, raw_c, raw_pct, mk_idx in zip(
            pcols,
            (f"{home_team} Win (1)", "Draw (X)", f"{away_team} Win (2)"),
            (p1_i, px_i, p2_i),
            summary["pred_1x2_probs"],
            (summary["h_cnt"], summary["d_cnt"], summary["a_cnt"]),
            (summary["h_pct"], summary["d_pct"], summary["a_pct"]),
            (0, 1, 2),
        ):
            delta_txt = (
                f"{exact_p * 100.0 - mkt_p[mk_idx] * 100.0:+.1f} pp vs odds ({mkt_p[mk_idx] * 100.0:.1f}%)"
                if mkt_p is not None else None
            )
            col.metric(lbl, f"{pct_i}%", delta_txt)
            col.progress(pct_i / 100.0)
            col.caption(f"Raw sample: {raw_c}/{summary['n']} ({raw_pct:.0f}%)")
        if smooth_alpha > 0:
            prior_note = (
                f"Smoothed with league prior "
                f"(`{lg_1x2[0]*100:.1f}% / {lg_1x2[1]*100:.1f}% / {lg_1x2[2]*100:.1f}%`, α={smooth_alpha}) "
                "to dampen 0%/100% swings on small samples."
            )
        else:
            prior_note = "Raw filtered sample (α=0 — no league prior smoothing applied)."
        st.caption(
            f"1X2 Leader: **{summary['pick_1x2_label']} ({summary['pick_1x2_pct']}%)** · "
            f"**{summary['pick_1x2_confidence']}** · {prior_note}"
        )
        if filter_mode == "Head-to-Head Only" and summary.get("h2h_rev_cnt", 0) > 0:
            st.caption(
                f"🔁 **{summary['h2h_rev_cnt']}** reversed H2H meeting(s) had `1 ↔ 2` flipped internally so "
                f"1X2 counts track **{home_team}** vs **{away_team}** accurately. "
                "The comparison table above keeps each match's original venue, odds, and score."
            )
        if summary["expectation_kind"] == "over":
            st.success(f"**Primary Goal Expectation: {summary['primary_expectation']}**")
        elif summary["expectation_kind"] == "under":
            st.info(f"**Primary Goal Expectation: {summary['primary_expectation']}**")
        else:
            st.warning(f"**Primary Goal Expectation: {summary['primary_expectation']}**")
    else:
        st.warning("No matching historical matches found. Try switching to **Same League + Similar Odds**, widening the odds box, or turning off favourite-role matching.")

tab_exp, tab_bt, tab_prov = st.tabs(["⬇️ Export (Excel / CSV / PDF)", "🧪 Filter Backtest", "📋 Match Dates & Books"])

with tab_exp:
    e1, e2, e3 = st.columns(3)
    xlsx_bytes = export_styled_xlsx(display_df, summary, target)
    e1.download_button(
        "📊 Download Styled Excel (.xlsx)",
        data=xlsx_bytes,
        file_name=f"{home_team}_vs_{away_team}_{date_ymd}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )
    e2.download_button(
        "⬇️ Download CSV",
        data=display_df.to_csv(index=False),
        file_name=f"{home_team}_vs_{away_team}_{date_ymd}.csv",
        mime="text/csv",
        use_container_width=True,
    )
    pdf_bytes = export_pdf(display_df, summary, target, filter_mode)
    e3.download_button(
        "📄 Download PDF Report",
        data=pdf_bytes,
        file_name=f"{home_team}_vs_{away_team}_{date_ymd}.pdf",
        mime="application/pdf",
        use_container_width=True,
    )

with tab_bt:
    st.caption("Chronological walk-forward test of your active filter rule (zero future leakage). Checks whether high-percentage historical hits actually beat the league average.")
    eval_n = st.select_slider("Matches to backtest (most recent)", options=[200, 380, 760, 1200], value=380, key="bt_eval_n")
    if st.button("▶ Run Filter Backtest", type="primary", key="run_bt_btn"):
        bt_mode = "Same League + Similar Odds" if filter_mode == "Custom Min-Max Odds Box" else filter_mode
        with st.spinner("Testing filter chronologically..."):
            bt = run_filter_backtest(
                all_rows, mode=bt_mode, sample_n=sample_n,
                match_role=match_role, use_ou_dist=use_ou_dist,
                signal_threshold=signal_thresh,
                same_venue_h2h=same_venue_h2h,
                sort_h2h_by_date=sort_h2h_by_date,
                smooth_prior=float(smooth_alpha),
                eval_matches=eval_n,
            )
        if not bt:
            st.info("Not enough dated historical matches for backtesting.")
        else:
            b1, b2, b3, b4 = st.columns(4)
            b1.metric("Matches Evaluated", bt["evaluated"])
            b2.metric("League O2.5 Avg", f"{bt['league_o25_pct']:.1f}%")
            b3.metric(
                f"OVER 2.5 Signals ({bt['over_signals']})",
                f"{bt['over_hit_pct']:.1f}%" if bt["over_hit_pct"] is not None else "—",
                f"{bt['over_hit_pct'] - bt['league_o25_pct']:+.1f} pp vs avg" if bt["over_hit_pct"] is not None else None,
            )
            b4.metric(
                f"UNDER 2.5 Signals ({bt['under_signals']})",
                f"{bt['under_hit_pct']:.1f}%" if bt["under_hit_pct"] is not None else "—",
                f"{bt['under_hit_pct'] - (100.0 - bt['league_o25_pct']):+.1f} pp vs avg" if bt["under_hit_pct"] is not None else None,
            )
            st.caption(
                f"O2.5 Brier score — Filter: **`{bt['brier_filter']:.4f}`** vs League baseline: **`{bt['brier_baseline']:.4f}`** "
                "(lower is better; small `N` like 5 is naturally noisier than `N=20–50`)."
            )
            bt_hdr = f"Smoothed α={smooth_alpha}" if smooth_alpha > 0 else "Raw Sample α=0"
            st.markdown(f"#### 1X2 Backtest ({bt_hdr})")
            x1, x2, x3, x4 = st.columns(4)
            x1.metric("1X2 Accuracy", f"{bt['acc_1x2']:.1f}%")
            x2.metric("1X2 Brier", f"{bt['brier_1x2']:.4f}")
            x3.metric("1X2 Log Loss", f"{bt['ll_1x2']:.4f}")
            x4.metric("Bias (1 / X / 2)", f"{bt['bias_1x2'][0]:+.1f} / {bt['bias_1x2'][1]:+.1f} / {bt['bias_1x2'][2]:+.1f} pp")
            st.markdown("#### Three-Way Random (Coin-Flip) 1X2 Benchmark")
            r1, r2, r3, r4 = st.columns(4)
            r1.metric("Model 1X2 Accuracy", f"{bt['acc_1x2']:.1f}%")
            r2.metric("Coin-Flip Accuracy", f"{bt['random_acc_1x2']:.1f}%")
            r3.metric("Expected Chance", f"{bt['random_expected_1x2']:.1f}%")
            r4.metric("Accuracy Advantage", f"{bt['acc_1x2'] - bt['random_acc_1x2']:+.1f} pp")
            st.caption(
                f"Random picks — Home: `{bt['random_counts_1x2'][0]}`, Draw: `{bt['random_counts_1x2'][1]}`, Away: `{bt['random_counts_1x2'][2]}` · "
                f"Uniform 1/3 reference scores: Brier `{bt['random_brier_1x2']:.4f}` (model `{bt['brier_1x2'] - bt['random_brier_1x2']:+.4f}`), "
                f"Log Loss `{bt['random_ll_1x2']:.4f}` (model `{bt['ll_1x2'] - bt['random_ll_1x2']:+.4f}`)."
            )

with tab_prov:
    if matched:
        prov = [
            {
                "No": i,
                "Date": m["date_str"],
                "Season": m["season"],
                "Home": m["home"],
                "Away": m["away"],
                "FT": m["ft"],
                "Odds Book": m["book"],
                "H2H Orientation": (
                    "Reversed (1↔2 aligned)" if m.get("_h2h_rev") else "Same venue"
                ) if filter_mode == "Head-to-Head Only" else "—",
            }
            for i, m in enumerate(matched, start=1)
        ]
        st.dataframe(prov, use_container_width=True, hide_index=True)
    else:
        st.info("No matched rows.")
