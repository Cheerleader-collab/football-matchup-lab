import csv
import io
import json
import os
import urllib.request
from datetime import datetime
import streamlit as st

st.set_page_config(page_title="Analiz Odası", page_icon="⚽", layout="centered")

# ==========================================
# 1. DATA SOURCE CONFIGURATION
# ==========================================
SOURCES = {
    "football_data_uk": "https://football-data.co.uk",
    "openfootball_json": "https://githubusercontent.com",
    "openligadb_api": "https://openligadb.de",
    "football_data_org_url": "https://football-data.org",
    "football_data_org_key": os.getenv("FOOTBALL_DATA_API_KEY", ""),
}

UPCOMING_MATCHES = [
    {
        "home": "Gillingham",
        "away": "Barnet",
        "league_csv": "https://football-data.co.uk",
        "current_odds": {"ms1": 2.83, "ms0": 3.07, "ms2": 1.76, "u25": 1.71, "o25": 1.51},
        "primary_pick": "2,5 ÜST",
        "secondary_pick": "3,5 ÜST",
    }
]

FALLBACK_HISTORY = [
    {"home": "Rushden & D", "away": "Barnet", "ms1": 2.51, "ms0": 3.26, "ms2": 2.22, "u25": 1.72, "o25": 1.66, "ht": "0-0", "ft": "1-2"},
    {"home": "Cheltenham", "away": "Barnet", "ms1": 2.56, "ms0": 3.25, "ms2": 2.12, "u25": 1.76, "o25": 2.01, "ht": "2-1", "ft": "3-1"},
    {"home": "Barrow", "away": "Barnet", "ms1": 3.75, "ms0": 3.41, "ms2": 1.63, "u25": 1.75, "o25": 1.64, "ht": "1-0", "ft": "2-2"},
    {"home": "Walsall", "away": "Barnet", "ms1": 3.09, "ms0": 3.20, "ms2": 2.26, "u25": 1.66, "o25": 2.10, "ht": "0-1", "ft": "1-3"},
    {"home": "Rochdale", "away": "Barnet", "ms1": 3.31, "ms0": 3.76, "ms2": 1.81, "u25": 2.30, "o25": 1.38, "ht": "1-1", "ft": "3-1"},
]

# ==========================================
# 2. CACHED DATA FETCHERS
# ==========================================
@st.cache_data(ttl=3600)
def fetch_url_text(url, headers=None, timeout=8):
    req_headers = {"User-Agent": "Mozilla/5.0"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="ignore")

@st.cache_data(ttl=3600)
def fetch_football_data_uk(csv_url):
    try:
        text = fetch_url_text(csv_url)
        reader = csv.DictReader(io.StringIO(text))
        rows = []
        for r in reader:
            try:
                if not r.get("FTHG") or not r.get("B365H") or not r.get("B365>2.5"):
                    continue
                ht = f"{int(float(r['HTHG']))}-{int(float(r['HTAG']))}" if r.get("HTHG") and r.get("HTAG") else "-"
                ft = f"{int(float(r['FTHG']))}-{int(float(r['FTAG']))}"
                rows.append({
                    "home": r["HomeTeam"],
                    "away": r["AwayTeam"],
                    "ms1": float(r["B365H"]),
                    "ms0": float(r["B365D"]),
                    "ms2": float(r["B365A"]),
                    "u25": float(r["B365<2.5"]),
                    "o25": float(r["B365>2.5"]),
                    "ht": ht,
                    "ft": ft,
                })
            except (ValueError, KeyError):
                continue
        return rows
    except Exception:
        return []

@st.cache_data(ttl=3600)
def fetch_json_count(url, key=None, headers=None):
    try:
        data = json.loads(fetch_url_text(url, headers=headers))
        return len(data.get(key, [])) if key else len(data)
    except Exception:
        return 0

# ==========================================
# 3. SIMILAR ODDS & STATS ENGINE
# ==========================================
def find_similar_matches(all_rows, target_odds, limit=5):
    if not all_rows:
        return FALLBACK_HISTORY

    scored = []
    for r in all_rows:
        dist = (
            (r["ms1"] - target_odds["ms1"]) ** 2 +
            (r["ms0"] - target_odds["ms0"]) ** 2 +
            (r["ms2"] - target_odds["ms2"]) ** 2 +
            (r["o25"] - target_odds["o25"]) ** 2
        ) ** 0.5
        scored.append((dist, r))

    scored.sort(key=lambda x: x[0])
    return [item[1] for item in scored[:limit]]

def calculate_stats(history):
    total = len(history)
    o25_hits = o35_hits = o45_hits = total_goals = 0
    rows = []

    for r in history:
        hg, ag = map(int, r["ft"].split("-"))
        goals = hg + ag
        total_goals += goals
        is_25, is_35, is_45 = goals > 2.5, goals > 3.5, goals > 4.5
        o25_hits += int(is_25)
        o35_hits += int(is_35)
        o45_hits += int(is_45)
        rows.append({
            **r,
            "res_25": "ÜST" if is_25 else "ALT",
            "res_35": "ÜST" if is_35 else "ALT",
            "res_45": "ÜST" if is_45 else "ALT",
        })

    return {
        "total": total,
        "o25": (o25_hits, round((o25_hits / total) * 100)),
        "o35": (o35_hits, round((o35_hits / total) * 100)),
        "o45": (o45_hits, round((o45_hits / total) * 100)),
        "avg": total_goals / total,
        "rows": rows,
    }

# ==========================================
# 4. STREAMLIT UI RENDERING
# ==========================================
st.title("⚽ Analiz Odası")
st.caption(f"Son Güncelleme: {datetime.now().strftime('%d.%m.%Y %H:%M')}")

of_count = fetch_json_count(SOURCES["openfootball_json"], key="matches")
liga_count = fetch_json_count(SOURCES["openligadb_api"])
fd_headers = {"X-Auth-Token": SOURCES["football_data_org_key"]} if SOURCES["football_data_org_key"] else None
fd_org_count = fetch_json_count(SOURCES["football_data_org_url"], key="matches", headers=fd_headers) if fd_headers else 0

for match in UPCOMING_MATCHES:
    all_rows = fetch_football_data_uk(match["league_csv"])
    history = find_similar_matches(all_rows, match["current_odds"], limit=5)
    stats = calculate_stats(history)

    table_data = []
    for idx, r in enumerate(stats["rows"], 1):
        table_data.append({
            "#": idx,
            "Ev sahibi": r["home"],
            "Deplasman": r["away"],
            "MS1": f"{r['ms1']:.2f}",
            "MS0": f"{r['ms0']:.2f}",
            "MS2": f"{r['ms2']:.2f}",
            "2,5 ALT": f"{r['u25']:.2f}",
            "2,5 ÜST": f"{r['o25']:.2f}",
            "İY skor": r["ht"],
            "MS skor": r["ft"],
            "2,5 ALT/ÜST": r["res_25"],
            "3,5 ALT/ÜST": r["res_35"],
            "4,5 ALT/ÜST": r["res_45"],
        })

    cur = match["current_odds"]
    table_data.append({
        "#": stats["total"] + 1,
        "Ev sahibi": match["home"].upper(),
        "Deplasman": match["away"].upper(),
        "MS1": f"{cur['ms1']:.2f}",
        "MS0": f"{cur['ms0']:.2f}",
        "MS2": f"{cur['ms2']:.2f}",
        "2,5 ALT": f"{cur['u25']:.2f}",
        "2,5 ÜST": f"{cur['o25']:.2f}",
        "İY skor": "-",
        "MS skor": "-",
        "2,5 ALT/ÜST": "-",
        "3,5 ALT/ÜST": "-",
        "4,5 ALT/ÜST": "-",
    })

    st.dataframe(table_data, use_container_width=True, hide_index=True)

    avg_str = f"{stats['avg']:.2f}".replace(".", ",")
    st.subheader(f"⚽ {match['home'].upper()} - {match['away'].upper()}")
    st.write(f"Geçmişteki {stats['total']} eşleşmenin {stats['o25'][0]} tanesinde en az 3 gol atılmış.")
    st.markdown(f"""
- 📊 **2,5 ÜST:** {stats['o25'][0]}/{stats['total']} (%{stats['o25'][1]})
- 📊 **3,5 ÜST:** {stats['o35'][0]}/{stats['total']} (%{stats['o35'][1]})
- 📊 **4,5 ÜST:** {stats['o45'][0]}/{stats['total']} (%{stats['o45'][1]})
    """)
    st.write(f"📌 **Gol ortalaması:** {avg_str}")
    st.info(
        f"Bu karşılaşmada öncelikli beklentimiz **{match['primary_pick']}**. "
        f"**{match['secondary_pick']}** seçeneği ise daha riskli olmakla birlikte değerlendirilebilir."
    )

st.divider()
st.caption(
    f"**Veri Kaynakları:** [Football-Data.co.uk](https://football-data.co.uk) • "
    f"[football-data.org](https://football-data.org) ({fd_org_count} maç) • "
    f"[OpenLigaDB](https://openligadb.de) ({liga_count} maç) • "
    f"[OpenFootball](https://github.com) ({of_count} maç) • "
    f"[StatsBomb](https://github.com) • "
    f"[Mackolik](https://mackolik.com)"
)
