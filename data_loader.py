import pandas as pd
import streamlit as st

BASE_URL = (
    "https://raw.githubusercontent.com/"
    "oladeeayo/open-matchday/master/data"
)


LEAGUES = {
    # Main European leagues
    "Premier League": "ENG_1_premier-league",
    "La Liga": "ESP_1_la-liga",
    "Bundesliga": "GER_1_bundesliga",
    "Serie A": "ITA_1_serie-a",
    "Ligue 1": "FRA_1_ligue-1",

    # England
    "Championship": "ENG_2_championship",
    "League One": "ENG_3_league-one",
    "League Two": "ENG_4_league-two",

    # Spain and France
    "La Liga 2": "ESP_2_segunda-division",
    "Ligue 2": "FRA_2_ligue-2",

    # Portugal
    "Portugal Liga": "POR_1_primeira-liga",
    "Portugal Liga 2": "POR_2_liga-portugal-2",

    # Scotland
    "Scotland Premiership": "SCO_1_premiership",
    "Scotland Championship": "SCO_2_championship",
    "Scotland League One": "SCO_3_league-one",
    "Scotland League Two": "SCO_4_league-two",

    # Other Europe
    "Netherlands Eredivisie": "NED_1_eredivisie",
    "Belgium Pro League": "BEL_1_pro-league",
    "Turkey Super Lig": "TUR_1_super-lig",
    "Greece Super League": "GRE_1_super-league",
    "Switzerland Super League": "SUI_1_super-league",
    "Austria Bundesliga": "AUT_1_bundesliga",
    "Denmark Superliga": "DEN_1_superliga",
    "Sweden Allsvenskan": "SWE_1_allsvenskan",
    "Norway Eliteserien": "NOR_1_eliteserien",
    "Romania Liga I": "ROU_1_liga-1",
    "Poland Ekstraklasa": "POL_1_ekstraklasa",

    # International
    "Brazil Serie A": "BRA_1_serie-a",
    "Argentina Liga Profesional": "ARG_1_liga-profesional",
    "Mexico Liga MX": "MEX_1_liga-mx",
    "USA MLS": "USA_1_mls",
    "Japan J1 League": "JPN_1_j1-league",
    "Saudi Pro League": "SAU_1_pro-league",
    "Australia A-League": "AUS_1_a-league",
    "China Super League": "CHN_1_super-league",
}

@st.cache_data(ttl=3600)
def load_results(league, season="2627"):
    folder = LEAGUES[league]

    url = f"{BASE_URL}/{folder}/results_{season}.csv"

    df = pd.read_csv(url)

    df = df.rename(columns={
        "date": "Date",
        "home": "HomeTeam",
        "away": "AwayTeam",
        "ft_home": "FTHG",
        "ft_away": "FTAG",
        "home_corners": "HC",
        "away_corners": "AC"
    })

    return df
