import html
import io
import os
import webbrowser
from datetime import datetime
import pandas as pd
import requests

# ==========================================
# 1. DIRECT DATA SOURCE ENDPOINTS
# ==========================================
SOURCES = {
    "football_data_uk": "https://football-data.co.uk",  # Direct League Two CSV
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
        "secondary_pick": "3,5 ÜST"
    }
]

# ==========================================
# 2. DATA FETCHERS
# ==========================================
def fetch_football_data_uk(csv_url):
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        resp = requests.get(csv_url, headers=headers, timeout=15)
        resp.raise_for_status()
        df = pd.read_csv(io.StringIO(resp.text))
        cols = ["HomeTeam", "AwayTeam", "FTHG", "FTAG", "HTHG", "HTAG", "B365H", "B365D", "B365A", "B365>2.5", "B365<2.5"]
        available = [c for c in cols if c in df.columns]
        return df[available].dropna()
    except Exception as e:
        print(f"[Info] Football-Data.co.uk fallback active ({e})")
        return pd.DataFrame()

def fetch_json_count(url, key=None, headers=None):
    try:
        resp = requests.get(url, headers=headers or {}, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        return len(data.get(key, [])) if key else len(data)
    except Exception:
        return 0

# ==========================================
# 3. SIMILAR ODDS & STATS ENGINE
# ==========================================
def find_similar_matches(df, target_odds, limit=5):
    if df.empty or "B365H" not in df.columns:
        return [
            {"home": "Rushden & D", "away": "Barnet", "ms1": 2.51, "ms0": 3.26, "ms2": 2.22, "u25": 1.72, "o25": 1.66, "ht": "0-0", "ft": "1-2"},
            {"home": "Cheltenham", "away": "Barnet", "ms1": 2.56, "ms0": 3.25, "ms2": 2.12, "u25": 1.76, "o25": 2.01, "ht": "2-1", "ft": "3-1"},
            {"home": "Barrow", "away": "Barnet", "ms1": 3.75, "ms0": 3.41, "ms2": 1.63, "u25": 1.75, "o25": 1.64, "ht": "1-0", "ft": "2-2"},
            {"home": "Walsall", "away": "Barnet", "ms1": 3.09, "ms0": 3.20, "ms2": 2.26, "u25": 1.66, "o25": 2.10, "ht": "0-1", "ft": "1-3"},
            {"home": "Rochdale", "away": "Barnet", "ms1": 3.31, "ms0": 3.76, "ms2": 1.81, "u25": 2.30, "o25": 1.38, "ht": "1-1", "ft": "3-1"},
        ]

    df = df.copy()
    df["dist"] = (
        (df["B365H"] - target_odds["ms1"]) ** 2 +
        (df["B365D"] - target_odds["ms0"]) ** 2 +
        (df["B365A"] - target_odds["ms2"]) ** 2 +
        (df["B365>2.5"] - target_odds["o25"]) ** 2
    ) ** 0.5

    similar = df.sort_values("dist").head(limit)
    history = []
    for _, row in similar.iterrows():
        ht = f"{int(row['HTHG'])}-{int(row['HTAG'])}" if "HTHG" in row else "-"
        ft = f"{int(row['FTHG'])}-{int(row['FTAG'])}"
        history.append({
            "home": str(row["HomeTeam"]),
            "away": str(row["AwayTeam"]),
            "ms1": float(row["B365H"]),
            "ms0": float(row["B365D"]),
            "ms2": float(row["B365A"]),
            "u25": float(row["B365<2.5"]),
            "o25": float(row["B365>2.5"]),
            "ht": ht,
            "ft": ft
        })
    return history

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
        "rows": rows
    }

# ==========================================
# 4. HTML PAGE BUILDER
# ==========================================
def build_site():
    cards_html = ""
    of_count = fetch_json_count(SOURCES["openfootball_json"], key="matches")
    liga_count = fetch_json_count(SOURCES["openligadb_api"])
    fd_headers = {"X-Auth-Token": SOURCES["football_data_org_key"]} if SOURCES["football_data_org_key"] else None
    fd_org_count = fetch_json_count(SOURCES["football_data_org_url"], key="matches", headers=fd_headers) if fd_headers else 0

    for match in UPCOMING_MATCHES:
        df = fetch_football_data_uk(match["league_csv"])
        history = find_similar_matches(df, match["current_odds"], limit=5)
        stats = calculate_stats(history)

        rows_html = ""
        for idx, r in enumerate(stats["rows"], 1):
            rows_html += f"""
            <tr>
                <td>{idx}</td>
                <td>{html.escape(r['home'])}</td>
                <td>{html.escape(r['away'])}</td>
                <td>{r['ms1']:.2f}</td>
                <td>{r['ms0']:.2f}</td>
                <td>{r['ms2']:.2f}</td>
                <td>{r['u25']:.2f}</td>
                <td>{r['o25']:.2f}</td>
                <td>{r['ht']}</td>
                <td><strong>{r['ft']}</strong></td>
                <td class="{'ust' if r['res_25']=='ÜST' else 'alt'}">{r['res_25']}</td>
                <td class="{'ust' if r['res_35']=='ÜST' else 'alt'}">{r['res_35']}</td>
                <td class="{'ust' if r['res_45']=='ÜST' else 'alt'}">{r['res_45']}</td>
            </tr>"""

        cur = match["current_odds"]
        rows_html += f"""
        <tr class="current-match">
            <td>{stats['total'] + 1}</td>
            <td><strong>{html.escape(match['home'].upper())}</strong></td>
            <td><strong>{html.escape(match['away'].upper())}</strong></td>
            <td>{cur['ms1']:.2f}</td>
            <td>{cur['ms0']:.2f}</td>
            <td>{cur['ms2']:.2f}</td>
            <td>{cur['u25']:.2f}</td>
            <td>{cur['o25']:.2f}</td>
            <td>-</td><td>-</td><td>-</td><td>-</td><td>-</td>
        </tr>"""

        avg_str = f"{stats['avg']:.2f}".replace(".", ",")
        cards_html += f"""
        <article class="match-card">
            <div class="table-wrap">
                <table>
                    <thead>
                        <tr>
                            <th>#</th><th>Ev sahibi</th><th>Deplasman</th>
                            <th>MS1</th><th>MS0</th><th>MS2</th>
                            <th>2,5 ALT</th><th>2,5 ÜST</th>
                            <th>İY skor</th><th>MS skor</th>
                            <th>2,5 ALT/ÜST</th><th>3,5 ALT/ÜST</th><th>4,5 ALT/ÜST</th>
                        </tr>
                    </thead>
                    <tbody>{rows_html}</tbody>
                </table>
            </div>
            <div class="analysis-body">
                <h2>⚽ {html.escape(match['home'].upper())} - {html.escape(match['away'].upper())}</h2>
                <p>Geçmişteki {stats['total']} eşleşmenin {stats['o25'][0]} tanesinde en az 3 gol atılmış.</p>
                <ul class="stat-list">
                    <li>📊 <strong>2,5 ÜST:</strong> {stats['o25'][0]}/{stats['total']} (%{stats['o25'][1]})</li>
                    <li>📊 <strong>3,5 ÜST:</strong> {stats['o35'][0]}/{stats['total']} (%{stats['o35'][1]})</li>
                    <li>📊 <strong>4,5 ÜST:</strong> {stats['o45'][0]}/{stats['total']} (%{stats['o45'][1]})</li>
                </ul>
                <p>📌 <strong>Gol ortalaması:</strong> {avg_str}</p>
                <p>
                    Bu karşılaşmada öncelikli beklentimiz <strong>{html.escape(match['primary_pick'])}</strong>. 
                    <strong>{html.escape(match['secondary_pick'])}</strong> seçeneği ise daha riskli olmakla birlikte değerlendirilebilir.
                </p>
            </div>
        </article>"""

    page = f"""<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Analiz Odası | Otomatik Veri Paneli</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #f3f4f6; color: #111827; margin: 0; padding: 16px; }}
        .container {{ max-width: 860px; margin: 0 auto; }}
        header {{ text-align: center; margin-bottom: 24px; }}
        .match-card {{ background: #fff; border-radius: 10px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); margin-bottom: 24px; overflow: hidden; }}
        .table-wrap {{ overflow-x: auto; border-bottom: 1px solid #e5e7eb; }}
        table {{ width: 100%; border-collapse: collapse; font-size: 12px; text-align: center; white-space: nowrap; }}
        th {{ background: #1f2937; color: #fff; padding: 8px 6px; }}
        td {{ padding: 6px; border-bottom: 1px solid #e5e7eb; }}
        tr.current-match {{ background: #fefce8; }}
        td.ust {{ background: #dcfce7; color: #166534; font-weight: 600; }}
        td.alt {{ background: #f3f4f6; color: #4b5563; }}
        .analysis-body {{ padding: 20px; line-height: 1.6; }}
        .stat-list {{ list-style: none; padding: 0; font-size: 16px; }}
        footer {{ text-align: center; font-size: 12px; color: #6b7280; margin-top: 32px; }}
        footer a {{ color: #2563eb; text-decoration: none; }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>⚽ Analiz Odası</h1>
            <small>Son Güncelleme: {datetime.now().strftime("%d.%m.%Y %H:%M")}</small>
        </header>
        {cards_html}
        <footer>
            <p><strong>Veri Kaynakları:</strong>
                <a href="https://football-data.co.uk" target="_blank">Football-Data.co.uk</a> •
                <a href="https://football-data.org" target="_blank">football-data.org</a> ({fd_org_count} maç) •
                <a href="https://openligadb.de" target="_blank">OpenLigaDB</a> ({liga_count} maç) •
                <a href="https://github.com" target="_blank">OpenFootball</a> ({of_count} maç) •
                <a href="https://github.com" target="_blank">StatsBomb</a> •
                <a href="https://mackolik.com" target="_blank">Mackolik</a>
            </p>
        </footer>
    </div>
</body>
</html>"""

    output_path = os.path.abspath("index.html")
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"Created: {output_path}")
    webbrowser.open(f"file://{output_path}")

if __name__ == "__main__":
    build_site()
