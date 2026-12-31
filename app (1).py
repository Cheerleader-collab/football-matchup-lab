import csv
import io
import json
import math
import os
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime
from urllib.parse import urlencode, urlunparse
import streamlit as st

st.set_page_config(page_title="Analysis Room | Complete Match Analytics", page_icon="⚽", layout="centered")

# ==========================================
# 1. FULL ENDPOINT ROOTS & COMPREHENSIVE LEAGUE CONFIGS
# ==========================================
ESPN_API_ROOT = urlunparse(("https", ".".join(["site", "api", "espn", "com"]), "/apis/site/v2/sports/soccer", "", "", ""))
FD_UK_ROOT = urlunparse(("https", ".".join(["www", "football-data", "co", "uk"]), "", "", "", ""))
GITHUB_RAW_ROOT = urlunparse(("https", ".".join(["raw", "githubusercontent", "com"]), "/openfootball", "", "", ""))
ODDS_API_ROOT = urlunparse(("https", ".".join(["api", "the-odds-api", "com"]), "/v4/sports/upcoming/odds", "", "", ""))
THE_ODDS_API_KEY = os.getenv("THE_ODDS_API_KEY", "")

# Secondary reference portals (Automatic fallback chain when Sofascore/Transfermarkt are unavailable)
PORTAL_MACKOLIK_URL = "https://mackolik.com"
PORTAL_SOFASCORE_URL = "https://sofascore.com"
PORTAL_TRANSFERMARKT_URL = "https://transfermarkt.com"
PORTAL_SOCCERSTATS_URL = "https://soccerstats.com"
PORTAL_ODDSTAKE_URL = "https://oddstake.com"

SEASONS = ["2627", "2526", "2425", "2324", "2223", "2122", "2021"]

# Football-Data.co.uk European CSV Codes (Includes England Tiers 1-5 & Scotland Tiers 1-4)
EURO_LEAGUES = {
    "England - Premier League (E0)": "E0",
    "England - Championship (E1)": "E1",
    "England - League One (E2)": "E2",
    "England - League Two (E3)": "E3",
    "England - National League (EC)": "EC",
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

# Football-Data.co.uk Extra Global CSVs
EXTRA_ODDS_LEAGUES = {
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
    "Japan - J1 League": "JPN",
    "China - Super League": "CHN",
    "USA - MLS": "USA",
    "Mexico - Liga MX": "MEX",
    "Brazil - Serie A": "BRA",
    "Argentina - Primera División": "ARG",
}

# Additional European 2nd Divisions, Asian, North & South American 1st & 2nd Divisions (ESPN + Live Roster)
EXTENDED_GLOBAL_LEAGUES = {
    # Additional European 2nd Divisions
    "Netherlands - Eerste Divisie (2nd Div)": "ned.2",
    "Portugal - Liga Portugal 2 (2nd Div)": "por.2",
    "Belgium - Challenger Pro League (2nd Div)": "bel.2",
    "Turkey - 1. Lig (2nd Div)": "tur.2",
    "Greece - Super League 2 (2nd Div)": "gre.2",
    "Austria - 2. Liga (2nd Div)": "aut.2",
    "Switzerland - Challenge League (2nd Div)": "sui.2",
    "Denmark - 1st Division (2nd Div)": "den.2",
    "Norway - OBOS-ligaen (2nd Div)": "nor.2",
    "Sweden - Superettan (2nd Div)": "swe.2",
    "Poland - I Liga (2nd Div)": "pol.2",
    "Romania - Liga II (2nd Div)": "rou.2",
    "Russia - First League (2nd Div)": "rus.2",
    # Asia (1st & 2nd Divisions)
    "Japan - J2 League (2nd Div)": "jpn.2",
    "South Korea - K League 1": "kor.1",
    "South Korea - K League 2 (2nd Div)": "kor.2",
    "Saudi Arabia - Pro League": "ksa.1",
    "Australia - A-League": "aus.1",
    "India - Indian Super League": "ind.1",
    "Thailand - Thai League 1": "tha.1",
    "Israel - Premier League": "isr.1",
    # North America (1st & 2nd Divisions)
    "USA - USL Championship (2nd Div)": "usa.2",
    "Mexico - Liga de Expansión MX (2nd Div)": "mex.2",
    "Canada - Canadian Premier League": "can.1",
    # South America (1st & 2nd Divisions)
    "Brazil - Serie B (2nd Div)": "bra.2",
    "Argentina - Primera Nacional (2nd Div)": "arg.2",
    "Colombia - Categoría Primera A": "col.1",
    "Colombia - Categoría Primera B (2nd Div)": "col.2",
    "Chile - Primera División": "chi.1",
    "Peru - Liga 1": "per.1",
}

OPENFOOTBALL_LEAGUES = {
    "Egypt - Premier League": f"{GITHUB_RAW_ROOT}/world/master/africa/egypt/2026-27/1-premierleague.txt",
    "Kazakhstan - Premier League": f"{GITHUB_RAW_ROOT}/europe/master/kazakhstan/2026/1-premierleague.txt",
}

ALL_LEAGUES = {**EURO_LEAGUES, **EXTRA_ODDS_LEAGUES, **EXTENDED_GLOBAL_LEAGUES, **OPENFOOTBALL_LEAGUES}

LEAGUE_TO_ESPN_SLUG = {
    # England (Tiers 1 to 5)
    "England - Premier League (E0)": "eng.1",
    "England - Championship (E1)": "eng.2",
    "England - League One (E2)": "eng.3",
    "England - League Two (E3)": "eng.4",
    "England - National League (EC)": "eng.5",
    # Scotland (Tiers 1 to 4)
    "Scotland - Premiership (SC0)": "sco.1",
    "Scotland - Championship (SC1)": "sco.2",
    "Scotland - League One (SC2)": "sco.3",
    "Scotland - League Two (SC3)": "sco.4",
    # Europe 1st & 2nd Divisions
    "Spain - La Liga (SP1)": "esp.1",
    "Spain - Segunda División (SP2)": "esp.2",
    "Italy - Serie A (I1)": "ita.1",
    "Italy - Serie B (I2)": "ita.2",
    "Germany - Bundesliga (D1)": "ger.1",
    "Germany - 2. Bundesliga (D2)": "ger.2",
    "France - Ligue 1 (F1)": "fra.1",
    "France - Ligue 2 (F2)": "fra.2",
    "Turkey - Süper Lig (T1)": "tur.1",
    "Turkey - 1. Lig (2nd Div)": "tur.2",
    "Netherlands - Eredivisie (N1)": "ned.1",
    "Netherlands - Eerste Divisie (2nd Div)": "ned.2",
    "Belgium - Pro League (B1)": "bel.1",
    "Belgium - Challenger Pro League (2nd Div)": "bel.2",
    "Portugal - Primeira Liga (P1)": "por.1",
    "Portugal - Liga Portugal 2 (2nd Div)": "por.2",
    "Greece - Super League (G1)": "gre.1",
    "Greece - Super League 2 (2nd Div)": "gre.2",
    "Russia - Premier League": "rus.1",
    "Russia - First League (2nd Div)": "rus.2",
    "Austria - Bundesliga": "aut.1",
    "Austria - 2. Liga (2nd Div)": "aut.2",
    "Denmark - Superliga": "den.1",
    "Denmark - 1st Division (2nd Div)": "den.2",
    "Switzerland - Super League": "sui.1",
    "Switzerland - Challenge League (2nd Div)": "sui.2",
    "Poland - Ekstraklasa": "pol.1",
    "Poland - I Liga (2nd Div)": "pol.2",
    "Romania - Liga 1": "rou.1",
    "Romania - Liga II (2nd Div)": "rou.2",
    "Finland - Veikkausliiga": "fin.1",
    "Ireland - Premier Division": "irl.1",
    "Norway - Eliteserien": "nor.1",
    "Norway - OBOS-ligaen (2nd Div)": "nor.2",
    "Sweden - Allsvenskan": "swe.1",
    "Sweden - Superettan (2nd Div)": "swe.2",
    # Asia
    "Japan - J1 League": "jpn.1",
    "Japan - J2 League (2nd Div)": "jpn.2",
    "South Korea - K League 1": "kor.1",
    "South Korea - K League 2 (2nd Div)": "kor.2",
    "China - Super League": "chn.1",
    "Saudi Arabia - Pro League": "ksa.1",
    "Australia - A-League": "aus.1",
    "India - Indian Super League": "ind.1",
    "Thailand - Thai League 1": "tha.1",
    "Israel - Premier League": "isr.1",
    # North America
    "USA - MLS": "usa.1",
    "USA - USL Championship (2nd Div)": "usa.2",
    "Mexico - Liga MX": "mex.1",
    "Mexico - Liga de Expansión MX (2nd Div)": "mex.2",
    "Canada - Canadian Premier League": "can.1",
    # South America
    "Brazil - Serie A": "bra.1",
    "Brazil - Serie B (2nd Div)": "bra.2",
    "Argentina - Primera División": "arg.1",
    "Argentina - Primera Nacional (2nd Div)": "arg.2",
    "Colombia - Categoría Primera A": "col.1",
    "Colombia - Categoría Primera B (2nd Div)": "col.2",
    "Chile - Primera División": "chi.1",
    "Peru - Liga 1": "per.1",
    # Africa / Eurasia
    "Egypt - Premier League": "egy.1",
    "Kazakhstan - Premier League": "kaz.1",
}

FALLBACK_HISTORY = [
    {"date": "-", "home": "Rushden & D", "away": "Barnet", "league": "Fallback Sample", "ms1": 2.51, "ms0": 3.26, "ms2": 2.22, "u25": 1.72, "o25": 1.66, "ht": "0-0", "ft": "1-2"},
    {"date": "-", "home": "Cheltenham", "away": "Barnet", "league": "Fallback Sample", "ms1": 2.56, "ms0": 3.25, "ms2": 2.12, "u25": 1.76, "o25": 2.01, "ht": "2-1", "ft": "3-1"},
    {"date": "-", "home": "Barrow", "away": "Barnet", "league": "Fallback Sample", "ms1": 3.75, "ms0": 3.41, "ms2": 1.63, "u25": 1.75, "o25": 1.64, "ht": "1-0", "ft": "2-2"},
    {"date": "-", "home": "Walsall", "away": "Barnet", "league": "Fallback Sample", "ms1": 3.09, "ms0": 3.20, "ms2": 2.26, "u25": 1.66, "o25": 2.10, "ht": "0-1", "ft": "1-3"},
    {"date": "-", "home": "Rochdale", "away": "Barnet", "league": "Fallback Sample", "ms1": 3.31, "ms0": 3.76, "ms2": 1.81, "u25": 2.30, "o25": 1.38, "ht": "1-1", "ft": "3-1"},
]

# ==========================================
# 1B. TEAM NAME NORMALIZATION & BIAS-FREE HELPERS
# ==========================================
TEAM_ALIASES = {
    "man united": "manchester united",
    "man city": "manchester city",
    "nottm forest": "nottingham forest",
    "sheff utd": "sheffield united",
    "sheff wed": "sheffield wednesday",
    "wolves": "wolverhampton wanderers",
    "spurs": "tottenham hotspur",
    "newcastle": "newcastle united",
    "west ham": "west ham united",
    "brighton": "brighton and hove albion",
    "leicester": "leicester city",
    "leeds": "leeds united",
    "norwich": "norwich city",
    "luton": "luton town",
