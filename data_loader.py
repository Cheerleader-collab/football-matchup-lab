import pandas as pd
import streamlit as st

BASE_URL = (
    "https://raw.githubusercontent.com/"
    "oladeeayo/open-matchday/master/data"
)

LEAGUES = {
    "Premier League": "ENG_1_premier-league",
    "La Liga": "ESP_1_la-liga",
    "Bundesliga": "GER_1_bundesliga",
    "Serie A": "ITA_1_serie-a",
    "Ligue 1": "FRA_1_ligue-1",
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

    df["Date"] = pd.to_datetime(
        df["Date"], errors="coerce"
    )

    return df
