import streamlit as st
import requests

st.title("Football API Test")

API_KEY = st.secrets["STATS_API_KEY"]

url = "https://api.thestatsapi.com/api/football/matches"

headers = {
    "Authorization": f"Bearer {API_KEY}"
}

params = {
    "status": "scheduled",
    "per_page": 5
}

try:
    response = requests.get(
        url,
        headers=headers,
        params=params,
        timeout=30
    )

    if response.status_code == 200:
        st.success("API connected successfully!")
        st.json(response.json())
    else:
        st.error(f"API error: {response.status_code}")

except requests.RequestException:
    st.error("Could not connect to the API.")
