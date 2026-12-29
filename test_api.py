import streamlit as st
import requests

st.title("TheStatsAPI Connection Test")

try:
    api_key = st.secrets["STATS_API_KEY"].strip()

    url = "https://api.thestatsapi.com/api/football/matches"

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json"
    }

    response = requests.get(
        url,
        headers=headers,
        params={"status": "scheduled", "per_page": 5},
        timeout=30
    )

    if response.status_code == 200:
        st.success("API connected successfully!")
        st.json(response.json())

    elif response.status_code == 401:
        st.error("Authentication failed. Check your API key and account status.")

    else:
        st.error(f"API returned status: {response.status_code}")
        st.code(response.text[:1000])

except KeyError:
    st.error("STATS_API_KEY is missing from Streamlit Secrets.")

except Exception as e:
    st.error(f"Error: {e}")
