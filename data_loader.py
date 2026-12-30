import pandas as pd
import streamlit as st

BASE_URL = (
    "https://raw.githubusercontent.com/"
    "oladeeayo/open-matchday/master/data"
)

LEAGUES = {
    # Existing leagues
    "Premier League": "ENG_1_premier-league",
    "La Liga": "ESP_1_la-liga",
    "Bundesliga": "GER_1_bundesliga",
    "Serie A": "ITA_1_serie-a",
    "Ligue 1": "FRA_1_ligue-1",

    # Additional leagues - verify folders exist first
    "English Championship": "ENG_2_championship",
    "English League One": "ENG_3_league-one",
    "English League Two": "ENG_4_league-two",
    "La Liga 2": "ESP_2_la-liga-2",
    "Ligue 2": "FRA_2_ligue-2",
    "Portugal Liga": "POR_1_liga",
    "Scotland Premiership": "SCO_1_premiership",
    "Netherlands Eredivisie": "NED_1_eredivisie",
    "Belgium Pro League": "BEL_1_pro-league",
    "Turkey Super Lig": "TUR_1_super-lig",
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
