"""
FOOTBALL MATCHUP LAB — consolidated, worldwide free-source edition
Single-file Streamlit application.

Install:
  pip install streamlit pandas numpy requests scipy scikit-learn plotly curl-cffi
Run:
  streamlit run football_matchup_lab.py

Sources (automatically checked; no single primary source):
- OpenFootball JSON (CC0) for broad historical/current fixture and result coverage.
- OpenLigaDB (ODbL; credit required) for German fixtures/results.
- football-data.org (optional free token; competition limits apply).
- Mackolik public fixtures/live-data feed as an additional/fallback source.
- CSV import for other lawful datasets and your own collected match statistics.

Important:
- No source is treated as guaranteed. Source Diagnostics shows fetch success/failure.
- Source selection is automatic: enabled sources are checked, matching fixtures are merged, and the most complete available record is retained. Mackolik is not the primary source.
- Corners/cards, first-half markets and Asian handicap are only data-supported
  when corresponding historical fields exist; otherwise explicitly modelled/
  unavailable. Never treat missing statistics as zero.
- Football-Data.co.uk has restrictions against AI/data-training products. This
  app does not scrape or automatically download it. Manual use/import is your
  responsibility and only where your use is permitted.
- Predictions are research estimates, not betting advice.
"""

from __future__ import annotations
import hashlib, json, math, re, time
from datetime import date, datetime, timedelta, timezone
from typing import Any
from urllib.parse import quote

import numpy as np
import pandas as pd
import requests
import streamlit as st

APP_TITLE = "Football Matchup Lab"
MODEL_VERSION = "F16-form-diagnostics-reliability"
MACKOLIK_PROGRAM = "https://arsiv.mackolik.com/Program/Program.aspx?st=1"
MACKOLIK_FEED = "https://vd.mackolik.com/livedata"
OPENFOOTBALL_RAW = "https://raw.githubusercontent.com/openfootball/football.json/master"
OPENLIGADB_API = "https://www.openligadb.de/api"
FOOTBALL_DATA_ORG = "https://api.football-data.org/v4"
ARCHIVE_COLS = [
 "prediction_id","match_id","prediction_time_utc","match_date","kickoff","country","league",
 "home_team","away_team","model_version","p1_raw","px_raw","p2_raw","p1_cal","px_cal","p2_cal",
 "xg_home","xg_away","predicted_1x2","p_over_15","p_under_15","p_over_25","p_under_25",
 "p_over_35","p_under_35","data_quality","actual_home_goals","actual_away_goals",
 "actual_result","result_status"
]
MATCH_COLS = [
 "match_id","match_date","kickoff","country","league","home_team","away_team","status","odds_flag",
 "home_goals","away_goals","ht_home_goals","ht_away_goals","odds_home","odds_draw","odds_away",
 "home_corners","away_corners","home_yellow","away_yellow","home_red","away_red",
 "source","source_url"
]
RESULT_COLS = MATCH_COLS.copy()

st.set_page_config(page_title=APP_TITLE,page_icon="⚽",layout="wide")
st.title("⚽ Football Matchup Lab")
st.caption("Worldwide fixtures · free data sources · 1X2 and full-time goals probabilities · archive · backtest")

# ------------------------------- utilities ---------------------------------

def http_session():
    try:
        from curl_cffi import requests as curl_requests
        s = curl_requests.Session(impersonate="chrome120")
    except Exception:
        s = requests.Session()
    s.headers.update({"User-Agent":"Mozilla/5.0 (compatible; FootballMatchupLab/2.0)",
                      "Accept":"application/json,text/plain,*/*"})
    return s

def get_json(url, params=None, headers=None, timeout=10):
    s=http_session()
    if headers: s.headers.update(headers)
    r=s.get(url,params=params,timeout=timeout)
    r.raise_for_status()
    return r.json()

def num(v):
    try:
        if v is None or str(v).strip() in ("","-","None","nan"): return np.nan
        return float(str(v).replace(",","."))
    except Exception: return np.nan

def iso_date(v, fallback=""):
    if v is None: return fallback
    if isinstance(v,(datetime,date)): return v.date().isoformat() if isinstance(v,datetime) else v.isoformat()
    s=str(v).strip()
    for fmt in ("%Y-%m-%d","%d/%m/%Y","%d.%m.%Y","%Y/%m/%d","%d/%m/%y"):
        try: return datetime.strptime(s[:10],fmt).date().isoformat()
        except Exception: pass
    try: return pd.to_datetime(s,utc=True).date().isoformat()
    except Exception: return fallback

def score_pair(v):
    if isinstance(v,(list,tuple)) and len(v)>=2: return num(v[0]),num(v[1])
    m=re.search(r"(\d+)\s*[-:]\s*(\d+)",str(v or ""))
    return (float(m.group(1)),float(m.group(2))) if m else (np.nan,np.nan)

def empty_matches(): return pd.DataFrame(columns=MATCH_COLS)
def empty_archive(): return pd.DataFrame(columns=ARCHIVE_COLS)

def normalize(df, source_fallback="Imported CSV"):
    if df is None or df.empty: return empty_matches()
    x=df.copy()
    aliases={
      "Date":"match_date","date":"match_date","Tarih":"match_date","Div":"league","Country":"country",
      "HomeTeam":"home_team","AwayTeam":"away_team","FTHG":"home_goals","FTAG":"away_goals",
      "HTHG":"ht_home_goals","HTAG":"ht_away_goals","FTR":"result","HTR":"ht_result",
      "HS":"home_shots","AS":"away_shots","HST":"home_shots_target","AST":"away_shots_target",
      "HC":"home_corners","AC":"away_corners","HY":"home_yellow","AY":"away_yellow",
      "HR":"home_red","AR":"away_red","B365H":"odds_home","B365D":"odds_draw","B365A":"odds_away",
      "MS1":"odds_home","MSX":"odds_draw","MS2":"odds_away","Maç ID":"match_id",
      "Ev Sahibi":"home_team","Deplasman":"away_team","Lig":"league","Ülke":"country","Saat":"kickoff"
    }
    x=x.rename(columns={k:v for k,v in aliases.items() if k in x.columns})
    if "FT" in x.columns:
        pairs=x["FT"].apply(score_pair)
        if "home_goals" not in x: x["home_goals"]=[p[0] for p in pairs]
        if "away_goals" not in x: x["away_goals"]=[p[1] for p in pairs]
    for c in MATCH_COLS:
        if c not in x: x[c]=np.nan if c in ["home_goals","away_goals","ht_home_goals","ht_away_goals",
          "odds_home","odds_draw","odds_away","home_corners","away_corners","home_yellow","away_yellow","home_red","away_red"] else ""
    x["match_date"]=x.match_date.apply(iso_date)
    for c in ["match_id","kickoff","country","league","home_team","away_team","status","source","source_url"]:
        x[c]=x[c].fillna("").astype(str)
    for c in MATCH_COLS:
        if c not in ["match_id","match_date","kickoff","country","league","home_team","away_team","status","odds_flag","source","source_url"]:
            x[c]=pd.to_numeric(x[c],errors="coerce")
    x["source"]=x.source.replace("","Imported CSV")
    x=x[(x.home_team!="")&(x.away_team!="")&(x.match_date!="")]
    return x.reset_index(drop=True)

def parse_mackolik_row(row, day):
    """Conservative Mackolik decoder. Dict rows fully decoded; array rows only
    use team/id slots corroborated by legacy public decoder examples. Unknown
    odds/stat columns are intentionally not guessed."""
    if isinstance(row,dict):
        d={str(k).lower():v for k,v in row.items()}
        home=d.get("home_team") or d.get("hometeam") or d.get("home") or d.get("ev")
        away=d.get("away_team") or d.get("awayteam") or d.get("away") or d.get("dep")
        if not home or not away: return None
        hg,ag=score_pair(d.get("score") or d.get("ft") or d.get("full_time_score"))
        hh,ha=score_pair(d.get("half_time") or d.get("ht"))
        return dict(match_id=str(d.get("match_id") or d.get("id") or d.get("mid") or ""),
          match_date=iso_date(d.get("date") or d.get("match_date"),day),
          kickoff=str(d.get("time") or d.get("kickoff") or ""),country=str(d.get("country") or ""),
          league=str(d.get("league") or d.get("competition") or ""),home_team=str(home),away_team=str(away),
          status=str(d.get("status") or d.get("status_text") or ""),home_goals=hg,away_goals=ag,
          ht_home_goals=hh,ht_away_goals=ha,odds_home=num(d.get("odds_1") or d.get("odds_home")),
          odds_draw=num(d.get("odds_x") or d.get("odds_draw")),odds_away=num(d.get("odds_2") or d.get("odds_away")),
          odds_flag="1" if any(k in d for k in ("odds_1","odds_home","odds_x","odds_draw","odds_2","odds_away")) else "0",
          source="Mackolik",source_url=str(d.get("url") or ""))
    if isinstance(row,(list,tuple)) and len(row)>4:
        # Legacy Mackolik decoder uses row 0=id, row 2=home, row 4=away.
        home,away=row[2],row[4]
        if not home or not away: return None
        # These positions are documented by a public historical Mackolik decoder.
        # Current feed variants can differ, so each optional field is guarded.
        ht_h,ht_a=score_pair(row[7] if len(row)>7 else None)
        ft_h=num(row[29]) if len(row)>29 else np.nan
        ft_a=num(row[30]) if len(row)>30 else np.nan
        raw_date=row[35] if len(row)>35 else day
        group=row[36] if len(row)>36 else []
        country=str(group[0]) if isinstance(group,(list,tuple)) and len(group)>0 else ""
        league=str(group[9]) if isinstance(group,(list,tuple)) and len(group)>9 else ""
        if len(row)>23 and str(row[23]) not in ("1","True","true"): return None
        return dict(match_id=str(row[0]),match_date=iso_date(raw_date,day),
                    kickoff=str(row[16]) if len(row)>16 else "",country=country,league=league,
                    home_team=str(home),away_team=str(away),status="",
                    home_goals=ft_h,away_goals=ft_a,ht_home_goals=ht_h,ht_away_goals=ht_a,
                    odds_flag="1" if len(row)>14 and str(row[14]) not in ("0","","None") else "0",
                    source="Mackolik",source_url=f"https://arsiv.mackolik.com/Match/Default.aspx?id={row[0]}")
    return None


@st.cache_data(ttl=180,show_spinner=False)
def fetch_mackolik(day_iso):
    d=datetime.strptime(day_iso,"%Y-%m-%d").strftime("%d/%m/%Y")
    payload=get_json(MACKOLIK_FEED,{"date":d})
    rows=payload.get("m",[]) if isinstance(payload,dict) else payload if isinstance(payload,list) else []
    out=[x for row in rows if (x:=parse_mackolik_row(row,day_iso))]
    return normalize(pd.DataFrame(out),"Mackolik")

# ----------------------------- free sources --------------------------------

def _of_team_name(value):
    """OpenFootball commonly stores team1/team2 as strings; tolerate object variants."""
    if isinstance(value,str):
        return value.strip()
    if isinstance(value,dict):
        return str(value.get("name") or value.get("team") or value.get("title") or "").strip()
    return ""

def _of_score_pair(score, key):
    # Some feeds store the score as [home, away] rather than {"ft": [...]}.
    if isinstance(score,(list,tuple)) and len(score)>=2:
        return (num(score[0]),num(score[1])) if key=="ft" else (np.nan,np.nan)
    if not isinstance(score,dict):
        return (np.nan,np.nan)
    value=score.get(key)
    if isinstance(value,(list,tuple)) and len(value)>=2:
        return num(value[0]),num(value[1])
    if isinstance(value,dict):
        return num(value.get("team1",value.get("home"))),num(value.get("team2",value.get("away")))
    return score_pair(value)

@st.cache_data(ttl=3600,show_spinner=False)
def fetch_openfootball(code,season):
    url=f"{OPENFOOTBALL_RAW}/{season}/{code}.json"
    payload=get_json(url)
    if not isinstance(payload,dict):
        raise ValueError(f"OpenFootball returned an unexpected payload for {season}/{code}")
    matches=payload.get("matches",[])
    if not isinstance(matches,list):
        raise ValueError(f"OpenFootball matches field is not a list for {season}/{code}")
    country_by_prefix={
        "en":"England", "sco":"Scotland", "es":"Spain", "fr":"France",
        "pt":"Portugal", "de":"Germany", "it":"Italy", "nl":"Netherlands",
        "be":"Belgium", "tr":"Türkiye", "gr":"Greece", "br":"Brazil",
        "ar":"Argentina", "mx":"Mexico", "uy":"Uruguay", "pr":"Puerto Rico",
        "ve":"Venezuela", "cl":"Chile", "co":"Colombia", "cn":"China",
        "mls":"USA"
    }
    country=country_by_prefix.get(code.split(".",1)[0], "")
    rows=[]
    for m in matches:
        if not isinstance(m,dict):
            continue
        score=m.get("score",{})
        hg,ag=_of_score_pair(score,"ft")
        hh,ha=_of_score_pair(score,"ht")
        home=_of_team_name(m.get("team1"))
        away=_of_team_name(m.get("team2"))
        match_day=iso_date(m.get("date"))
        if not home or not away or not match_day:
            continue
        rows.append(dict(match_id=m.get("match_id") or "",match_date=match_day,
          kickoff=m.get("time") or "",country=country,league=code,home_team=home,
          away_team=away,home_goals=hg,away_goals=ag,ht_home_goals=hh,
          ht_away_goals=ha,status="finished" if pd.notna(hg) and pd.notna(ag) else "scheduled",
          source="OpenFootball CC0",source_url=url))
    result=normalize(pd.DataFrame(rows),"OpenFootball CC0")
    if not result.empty:
        result["league_name"]=str(payload.get("name") or code)
    return result

def openfootball_season_for_code(code, season):
    """Map calendar-year competitions to their calendar folders."""
    calendar_codes={"ar.1","br.1","br.2","cn.1","co.1","mls"}
    if code in calendar_codes:
        match=re.match(r"(20\d{2})",str(season))
        if match:
            return match.group(1)
    return str(season)

@st.cache_data(ttl=1800,show_spinner=False)
def fetch_openligadb(day_iso):
    """Fetch German league seasons using OpenLigaDB's documented route, then date-filter."""
    target=datetime.strptime(day_iso,"%Y-%m-%d").date()
    season=target.year if target.month>=7 else target.year-1
    rows=[]
    for shortcut,canonical in (("bl1","Germany — Bundesliga"),("bl2","Germany — Bundesliga 2")):
        url=f"{OPENLIGADB_API}/getmatchdata/{shortcut}/{season}"
        payload=get_json(url)
        for m in payload if isinstance(payload,list) else []:
            dt=iso_date(m.get("matchDateTimeUTC") or m.get("matchDateTime"))
            if dt != day_iso:
                continue
            results=m.get("matchResults") or []
            final=[r for r in results if str(r.get("resultTypeID","")) in ("2","3") or
                   str(r.get("resultName","")).lower() in ("end result","final result")]
            score=(final[-1] if final else (results[-1] if results else {}))
            hg=num(score.get("pointsTeam1")); ag=num(score.get("pointsTeam2"))
            rows.append(dict(match_id=str(m.get("matchID","")),match_date=dt,
              kickoff=str(m.get("matchDateTime",""))[-5:],country="Germany",league=canonical,
              home_team=(m.get("team1") or {}).get("teamName",""),
              away_team=(m.get("team2") or {}).get("teamName",""),
              home_goals=hg,away_goals=ag,status="finished" if pd.notna(hg) and pd.notna(ag) else "scheduled",
              source="OpenLigaDB (ODbL)",source_url=url))
    return normalize(pd.DataFrame(rows),"OpenLigaDB")

def fetch_football_data_org(day_iso,token):
    headers={"X-Auth-Token":token}
    payload=get_json(f"{FOOTBALL_DATA_ORG}/matches",{"dateFrom":day_iso,"dateTo":day_iso},headers=headers)
    rows=[]
    for m in payload.get("matches",[]):
        ft=m.get("score",{}).get("fullTime",{}); ht=m.get("score",{}).get("halfTime",{})
        rows.append(dict(match_id=str(m.get("id","")),match_date=iso_date(m.get("utcDate")),
          kickoff=str(m.get("utcDate",""))[11:16],country=(m.get("area") or {}).get("name",""),
          league=(m.get("competition") or {}).get("name",""),
          home_team=(m.get("homeTeam") or {}).get("name",""),away_team=(m.get("awayTeam") or {}).get("name",""),
          home_goals=num(ft.get("home")),away_goals=num(ft.get("away")),
          ht_home_goals=num(ht.get("home")),ht_away_goals=num(ht.get("away")),
          status=m.get("status",""),source="football-data.org",source_url=""))
    return normalize(pd.DataFrame(rows),"football-data.org")



@st.cache_data(ttl=21600,show_spinner=False)
def fetch_openfootball_history(code, seasons):
    """Fetch season files concurrently and cache the merged completed results."""
    from concurrent.futures import ThreadPoolExecutor, as_completed
    def load_one(season):
        actual_season=openfootball_season_for_code(code,season)
        frame=fetch_openfootball(code,actual_season)
        if frame.empty:
            return season, empty_matches(), "dataset returned no matches"
        frame=normalize(frame,"OpenFootball CC0")
        frame=frame[pd.to_numeric(frame.home_goals,errors="coerce").notna() &
                    pd.to_numeric(frame.away_goals,errors="coerce").notna()].copy()
        if frame.empty:
            return season, empty_matches(), "no completed score records"
        frame["history_season"]=season
        return season,frame,""
    frames=[];errors=[]
    with ThreadPoolExecutor(max_workers=min(4,max(1,len(seasons)))) as pool:
        futures={pool.submit(load_one,season):season for season in seasons}
        for future in as_completed(futures):
            season=futures[future]
            try:
                _,frame,error=future.result()
                if not frame.empty: frames.append(frame)
                if error: errors.append(f"{season}: {error}")
            except Exception as exc:
                errors.append(f"{season}: {str(exc)[:120]}")
    if not frames:return empty_matches(),sorted(errors)
    result=pd.concat(frames,ignore_index=True,sort=False)
    result=result.drop_duplicates(subset=["match_date","home_team","away_team"])
    return result,sorted(errors)

def text_key(value):
    import unicodedata
    value=unicodedata.normalize("NFKD",str(value or "")).encode("ascii","ignore").decode().casefold()
    return re.sub(r"[^a-z0-9]+"," ",value).strip()

def selected_competition_filter(frame, selected_names):
    """Exact competition allow-list. Never infer a competition from a partial label."""
    if frame is None or frame.empty or not selected_names:
        return empty_matches()
    aliases={
      "England — Premier League":["premier league","england premier league"],
      "England — Championship":["championship","england championship"],
      "England — League One":["league one","england league one"],
      "England — League Two":["league two","england league two"],
      "Scotland — Premiership":["scottish premiership","scotland premiership"],
      "Scotland — Championship":["scottish championship","scotland championship"],
      "Scotland — League One":["scottish league one","scotland league one"],
      "Scotland — League Two":["scottish league two","scotland league two"],
      "Spain — LaLiga":["laliga","la liga"],
      "Spain — LaLiga 2":["laliga 2","la liga 2","segunda division"],
      "France — Ligue 1":["ligue 1"],"France — Ligue 2":["ligue 2"],
      "Portugal — Liga Portugal Betclic":["primeira liga","liga portugal","liga portugal betclic"],
      "Germany — Bundesliga":["bundesliga","1 bundesliga","1 bundesliga","1. bundesliga","bundesliga 1"],
      "Germany — Bundesliga 2":["2 bundesliga","bundesliga 2","2 bundesliga","2. bundesliga"],
      "Italy — Serie A":["serie a"],"Italy — Serie B":["serie b"],
      "Netherlands — Eredivisie":["eredivisie"],
      "Belgium — Pro League":["pro league","jupiler pro league","jupiler league"],
      "Turkey — Süper Lig":["super lig","turkish super lig"],
      "Greece — Super League":["super league greece","greek super league"],
      "Brazil — Série A (Top Division)":["serie a brazil","brasileirao","campeonato brasileiro serie a"],
      "Argentina — Primera División":["primera division argentina","liga profesional","liga profesional argentina"],
      "USA — Major League Soccer":["major league soccer","mls"],
      "Mexico — Liga MX":["liga mx"],
      "Uruguay — Primera División":["primera division uruguay","uruguay primera division"],
      "Puerto Rico — Liga Puerto Rico":["liga puerto rico"],
      "Venezuela — Primera División":["primera division venezuela","liga futve"],
      "Chile — Primera División":["primera division chile","chilean primera division"],
      "Colombia — Primera A":["primera a","liga betplay","categoria primera a"],
      "China — Super League":["chinese super league","super league china"]
    }
    accepted=set()
    for name in selected_names:
        accepted.add(text_key(name))
        accepted.update(text_key(a) for a in aliases.get(name,[]))
    x=normalize(frame)
    labels=x.league.map(text_key)
    # Exact equality only: abbreviations such as GAL and broad labels such as
    # "Primera Division" are intentionally rejected unless explicitly listed.
    return x[labels.isin(accepted)].copy().reset_index(drop=True)

def merge_source_records(frames):
    """Merge overlapping provider rows field-by-field, preferring populated values."""
    frames=[f for f in frames if f is not None and not f.empty]
    if not frames:
        return empty_matches()
    x=pd.concat([normalize(f) for f in frames],ignore_index=True,sort=False)
    def key(r):
        return f"{r.match_date}|{text_key(r.league)}|{text_key(r.home_team)}|{text_key(r.away_team)}"
    x["_key"]=x.apply(key,axis=1)
    source_priority={"football-data.org":4,"OpenLigaDB (ODbL)":3,"OpenLigaDB":3,
                     "OpenFootball CC0":2,"Mackolik":1}
    def rank(r):
        populated=sum(pd.notna(r.get(c)) and str(r.get(c)).strip() not in ("","nan")
                      for c in MATCH_COLS if c not in ("home_goals","away_goals"))
        populated+=3*int(pd.notna(r.get("home_goals")) and pd.notna(r.get("away_goals")))
        populated+=2*int(all(pd.notna(r.get(c)) for c in ("odds_home","odds_draw","odds_away")))
        return populated,source_priority.get(str(r.get("source","")),0)
    out=[]
    for _,group in x.groupby("_key",sort=False):
        group=group.copy()
        group["_rank"]=group.apply(rank,axis=1)
        group=group.sort_values("_rank",ascending=False)
        best=group.iloc[0].drop(labels=["_key","_rank"],errors="ignore").to_dict()
        # Fill blanks in the best row from other providers, without overwriting it.
        for _,candidate in group.iloc[1:].iterrows():
            for col in MATCH_COLS:
                cur=best.get(col)
                missing=pd.isna(cur) or str(cur).strip() in ("","nan")
                val=candidate.get(col)
                if missing and pd.notna(val) and str(val).strip() not in ("","nan"):
                    best[col]=val
        out.append(best)
    return normalize(pd.DataFrame(out)).reset_index(drop=True)

# --------------------------- histories / features --------------------------

def result_code(h,a):
    if pd.isna(h) or pd.isna(a): return ""
    return "1" if h>a else "X" if h==a else "2"

def build_history(*frames):
    valid=[]
    for frame in frames:
        if frame is None or frame.empty: continue
        x=normalize(frame)
        x=x[pd.to_numeric(x.home_goals,errors="coerce").notna() & pd.to_numeric(x.away_goals,errors="coerce").notna()].copy()
        if not x.empty: valid.append(x)
    if not valid: return empty_matches()
    h=merge_source_records(valid)
    h["date_dt"]=pd.to_datetime(h.match_date,errors="coerce")
    return h.dropna(subset=["date_dt"]).sort_values("date_dt").reset_index(drop=True)

def team_form(history,team,before,n=8,league=None):
    if history.empty:return None
    cut=pd.to_datetime(before,errors="coerce")
    tk=text_key(team)
    mask=(history.date_dt<cut)&((history.home_team.map(text_key)==tk)|(history.away_team.map(text_key)==tk))
    if league:
        lk=text_key(league)
        mask &= history.league.map(text_key).eq(lk)
    x=history.loc[mask].sort_values("date_dt",kind="stable").tail(n)
    if x.empty:return None
    pts=gf=ga=w=d=l=0
    for _,r in x.iterrows():
        is_home=text_key(r.home_team)==tk
        f=float(r.home_goals if is_home else r.away_goals)
        a=float(r.away_goals if is_home else r.home_goals)
        gf+=f;ga+=a
        if f>a:pts+=3;w+=1
        elif f==a:pts+=1;d+=1
        else:l+=1
    return {"games":len(x),"points":pts,"ppg":pts/len(x),"gf_pg":gf/len(x),"ga_pg":ga/len(x),
            "wins":w,"draws":d,"losses":l}

def h2h_form(history,home,away,before,n=10,league=None):
    if history.empty:return None
    cut=pd.to_datetime(before,errors="coerce")
    hk,ak=text_key(home),text_key(away)
    mask=(history.date_dt<cut)&(((history.home_team.map(text_key)==hk)&(history.away_team.map(text_key)==ak))|
      ((history.home_team.map(text_key)==ak)&(history.away_team.map(text_key)==hk)))
    if league:
        mask &= history.league.map(text_key).eq(text_key(league))
    x=history.loc[mask].sort_values("date_dt",kind="stable").tail(n)
    if x.empty:return None
    hw=dr=aw=0
    for _,r in x.iterrows():
        c=result_code(r.home_goals,r.away_goals)
        if c=="X":dr+=1
        elif (c=="1" and text_key(r.home_team)==hk) or (c=="2" and text_key(r.away_team)==hk):hw+=1
        else:aw+=1
    return {"games":len(x),"home_team_wins":hw,"draws":dr,"away_team_wins":aw}

def h2h_match_rows(history,home,away,before,n=5,league=None):
    """Return the latest completed meetings between two teams before the fixture."""
    if history.empty:
        return history.copy()
    cut=pd.to_datetime(before,errors="coerce")
    hk,ak=text_key(home),text_key(away)
    mask=(history.date_dt<cut)&(
        ((history.home_team.map(text_key)==hk)&(history.away_team.map(text_key)==ak))|
        ((history.home_team.map(text_key)==ak)&(history.away_team.map(text_key)==hk)))
    if league:
        mask &= history.league.map(text_key).eq(text_key(league))
    return history[mask].sort_values("date_dt",ascending=False).head(n).copy()

def poisson_pmf(lam,k):
    lam=max(float(lam),0.01)
    return math.exp(-lam)*lam**k/math.factorial(k)

def score_matrix(lh,la,max_goals=12):
    ph=np.array([poisson_pmf(lh,k) for k in range(max_goals+1)])
    pa=np.array([poisson_pmf(la,k) for k in range(max_goals+1)])
    mat=np.outer(ph,pa)
    return mat/mat.sum()

def derive_lambdas(match,history):
    home=team_form(history,match.home_team,match.match_date,league=match.league)
    away=team_form(history,match.away_team,match.match_date,league=match.league)
    league=history[(history.league.map(text_key)==text_key(match.league))&(history.date_dt<pd.to_datetime(match.match_date))] if not history.empty else history
    prior=history[history.date_dt<pd.to_datetime(match.match_date)] if not history.empty else history
    base_h=float(league.home_goals.mean()) if len(league)>=25 else (float(prior.home_goals.mean()) if len(prior)>=40 else 1.42)
    base_a=float(league.away_goals.mean()) if len(league)>=25 else (float(prior.away_goals.mean()) if len(prior)>=40 else 1.12)
    h=home or {"games":0,"gf_pg":base_h,"ga_pg":base_a}
    a=away or {"games":0,"gf_pg":base_a,"ga_pg":base_h}
    # shrink small samples towards broad league prior
    hgf=(h["games"]*h["gf_pg"]+5*base_h)/(h["games"]+5)
    hga=(h["games"]*h["ga_pg"]+5*base_a)/(h["games"]+5)
    agf=(a["games"]*a["gf_pg"]+5*base_a)/(a["games"]+5)
    aga=(a["games"]*a["ga_pg"]+5*base_h)/(a["games"]+5)
    lh=max(.15,.5*(hgf+aga)*1.06); la=max(.15,.5*(agf+hga)*.94)
    h2h=h2h_form(history,match.home_team,match.away_team,match.match_date,league=match.league)
    if h2h and h2h["games"]>=4:
        edge=(h2h["home_team_wins"]-h2h["away_team_wins"])/h2h["games"]
        lh*=float(np.clip(1+.05*edge,.95,1.05));la*=float(np.clip(1-.05*edge,.95,1.05))
    return lh,la,home,away,h2h,base_h,base_a

def market_probabilities(mat):
    n=mat.shape[0]
    p1=float(sum(mat[i,j] for i in range(n) for j in range(n) if i>j))
    px=float(np.trace(mat));p2=float(sum(mat[i,j] for i in range(n) for j in range(n) if i<j))
    p1,px,p2=np.array([p1,px,p2]);return (p1/(p1+px+p2),px/(p1+px+p2),p2/(p1+px+p2))

def poisson_tail_over(lam,line):
    # P(total goals > line), exact integer/half-line threshold
    threshold=int(math.floor(line))+1
    return float(np.clip(1-sum(poisson_pmf(lam,k) for k in range(threshold)),0.0,1.0))

def calc_prediction(match,history):
    lh,la,hf,af,h2h,bh,ba=derive_lambdas(match,history)
    prior_n=len(history[history.date_dt<pd.to_datetime(match.match_date)]) if not history.empty else 0
    league_n=int((history.league.map(text_key).eq(text_key(match.league)) &
                  (history.date_dt<pd.to_datetime(match.match_date))).sum()) if not history.empty else 0
    # A large history from unrelated leagues is not a valid substitute for this
    # competition's baseline or either team's own recent form.
    if not hf and not af and league_n<25:
        return {"probs":np.array([np.nan,np.nan,np.nan]),"p1":np.nan,"px":np.nan,"p2":np.nan,
          "xgh":np.nan,"xga":np.nan,"form_home":hf,"form_away":af,"h2h":h2h,
          "over15":np.nan,"under15":np.nan,"over25":np.nan,"under25":np.nan,
          "over35":np.nan,"under35":np.nan,"quality":f"INSUFFICIENT HISTORY — no team form and only {league_n} prior results in this competition",
          "market_used":False,"eligible":False}
    mat=score_matrix(lh,la)
    p1,px,p2=market_probabilities(mat)
    odds=np.array([match.odds_home,match.odds_draw,match.odds_away],dtype=float)
    if np.isfinite(odds).all() and (odds>1).all():
        market=1/odds;market=market/market.sum()
        raw=np.array([p1,px,p2])*.82+market*.18
        raw=raw/raw.sum()
    else:
        raw=np.array([p1,px,p2])
    total=lh+la
    over15=poisson_tail_over(total,1.5)
    over25=poisson_tail_over(total,2.5)
    over35=poisson_tail_over(total,3.5)
    quality=[]
    if hf:quality.append("home recent form")
    if af:quality.append("away recent form")
    if h2h:quality.append("H2H")
    if np.isfinite(odds).all() and (odds>1).all():quality.append("1X2 odds")
    if not hf or not af:quality.append("limited team history")
    return {"probs":raw,"p1":float(raw[0]),"px":float(raw[1]),"p2":float(raw[2]),
      "xgh":lh,"xga":la,"form_home":hf,"form_away":af,"h2h":h2h,
      "over15":over15,"under15":1-over15,"over25":over25,"under25":1-over25,
      "over35":over35,"under35":1-over35,"quality":", ".join(quality) or "baseline only",
      "market_used":bool(np.isfinite(odds).all() and (odds>1).all()),"eligible":True}

# ------------------------------- calibration -------------------------------

def calibrate(prob,archive,asof=None):
    if archive is None or archive.empty:return np.array(prob),"Uncalibrated: no archive"
    x=archive[archive.result_status.eq("final")].copy()
    if asof:
        x=x[pd.to_datetime(x.match_date,errors="coerce")<pd.to_datetime(asof)]
    if len(x)<80:return np.array(prob),f"Uncalibrated: requires 80 earlier settled predictions (n={len(x)})"
    try:
        from sklearn.linear_model import LogisticRegression
        xx=np.log(np.clip(x[["p1_raw","px_raw","p2_raw"]].astype(float).values,1e-5,1))
        yy=x.actual_result.map({"1":0,"X":1,"2":2}).astype(int).values
        model=LogisticRegression(max_iter=1500)
        model.fit(xx,yy)
        z=np.log(np.clip(np.array(prob).reshape(1,-1),1e-5,1))
        out=np.zeros(3);out[model.classes_.astype(int)]=model.predict_proba(z)[0]
        out=out/out.sum()
        return out,f"Calibrated using {len(x)} earlier settled predictions"
    except Exception as e:return np.array(prob),f"Calibration unavailable: {e}"

# -------------------------------- archive -----------------------------------

def pred_id(m):
    key="|".join([str(m.match_id),str(m.match_date),str(m.home_team),str(m.away_team),MODEL_VERSION])
    return hashlib.sha256(key.encode()).hexdigest()[:24]

def archive_row(m,p,cal,note):
    probs=p["probs"]
    return {"prediction_id":pred_id(m),"match_id":m.match_id,
      "prediction_time_utc":datetime.now(timezone.utc).isoformat(),"match_date":m.match_date,
      "kickoff":m.kickoff,"country":m.country,"league":m.league,"home_team":m.home_team,
      "away_team":m.away_team,"model_version":MODEL_VERSION,
      "p1_raw":probs[0],"px_raw":probs[1],"p2_raw":probs[2],
      "p1_cal":cal[0],"px_cal":cal[1],"p2_cal":cal[2],
      "xg_home":p["xgh"],"xg_away":p["xga"],
      "predicted_1x2":["1","X","2"][int(np.argmax(cal))],
      "p_over_15":p["over15"],"p_under_15":p["under15"],
      "p_over_25":p["over25"],"p_under_25":p["under25"],
      "p_over_35":p["over35"],"p_under_35":p["under35"],
      "data_quality":note,"actual_home_goals":np.nan,"actual_away_goals":np.nan,
      "actual_result":"","result_status":"pending"}

def archive_refresh(archive,results):
    if archive.empty or results.empty:return archive
    x=archive.copy();r=normalize(results)
    for i,row in x.iterrows():
        hit=r.iloc[0:0]
        if str(row.match_id) not in ("","nan","None"):
            hit=r[r.match_id.astype(str).eq(str(row.match_id))]
        if hit.empty:
            same=(r.match_date==str(row.match_date))
            # Team/date alone can collide across competitions; require league
            # agreement when both archive and result rows identify a league.
            archived_league=text_key(row.league)
            if archived_league:
                same &= r.league.map(text_key).eq(archived_league)
            direct=same&(r.home_team.map(text_key)==text_key(row.home_team))&(r.away_team.map(text_key)==text_key(row.away_team))
            reverse=same&(r.home_team.map(text_key)==text_key(row.away_team))&(r.away_team.map(text_key)==text_key(row.home_team))
            hit=r[direct|reverse]
        if not hit.empty:
            z=hit.iloc[-1]
            if pd.notna(z.home_goals) and pd.notna(z.away_goals):
                reversed_order=(text_key(z.home_team)==text_key(row.away_team) and
                                text_key(z.away_team)==text_key(row.home_team))
                hg,ag=(z.away_goals,z.home_goals) if reversed_order else (z.home_goals,z.away_goals)
                x.at[i,"actual_home_goals"]=hg;x.at[i,"actual_away_goals"]=ag
                x.at[i,"actual_result"]=result_code(hg,ag);x.at[i,"result_status"]="final"
    return x

def archive_metrics(df):
    x=df[df.result_status.eq("final")].copy()
    if x.empty:return None
    y=x.actual_result.map({"1":0,"X":1,"2":2}).astype(int).values
    out={}
    for label,cols in [("Raw",["p1_raw","px_raw","p2_raw"]),("Calibrated",["p1_cal","px_cal","p2_cal"])]:
        p=x[cols].astype(float).values;one=np.eye(3)[y]
        out[label]={"accuracy":float((p.argmax(1)==y).mean()),"brier":float(np.mean(np.sum((p-one)**2,axis=1))),
          "logloss":float(-np.mean(np.log(np.clip(p[np.arange(len(y)),y],1e-9,1))))}
    out["n"]=len(x);return out


# -------------------------- Oddstake offline integration --------------------
def _oddstake_norm(value):
    import unicodedata
    value=unicodedata.normalize("NFKD",str(value or "")).encode("ascii","ignore").decode("ascii").casefold()
    return re.sub(r"[^a-z0-9]+"," ",value).strip()

def _oddstake_valid_price(value):
    try:
        v=float(value)
        return math.isfinite(v) and 1.0 < v < 1000
    except (TypeError,ValueError):
        return False

def _oddstake_identity(row):
    day=str(row.get("match_date","") or "")[:10]
    league=_oddstake_norm(row.get("league",row.get("competition","")))
    return day,league,_oddstake_norm(row.get("home_team","")),_oddstake_norm(row.get("away_team",""))

def apply_oddstake_csv(base, records, league_map):
    """Exact identity only; complete existing 1X2 odds are never overwritten."""
    out=base.copy().reset_index(drop=True)
    audit=[]
    idx={}
    for i,row in out.iterrows():
        idx.setdefault(_oddstake_identity(row),[]).append(i)
    seen=set()
    for r in records:
        comp=str(r.get("competition","") or "").strip()
        league=league_map.get(comp)
        basic={"match_date":r.get("match_date"),"competition":comp,
               "home_team":r.get("home_team"),"away_team":r.get("away_team")}
        if not league:
            audit.append({**basic,"status":"UNMAPPED_COMPETITION"}); continue
        key=(iso_date(r.get("match_date","")),_oddstake_norm(league),
             _oddstake_norm(r.get("home_team")),_oddstake_norm(r.get("away_team")))
        if key in seen:
            audit.append({**basic,"status":"DUPLICATE_ODDSTAKE_ROW"}); continue
        seen.add(key)
        prices=[r.get("home_odds"),r.get("draw_odds"),r.get("away_odds")]
        if not all(_oddstake_valid_price(x) for x in prices):
            audit.append({**basic,"status":"INVALID_OR_INCOMPLETE_1X2"}); continue
        hits=idx.get(key,[])
        if len(hits)!=1:
            audit.append({**basic,"status":"NO_EXACT_FIXTURE_MATCH" if not hits else "AMBIGUOUS_BASE_FIXTURE"}); continue
        i=hits[0]
        old=[out.at[i,c] if c in out.columns else np.nan for c in ("odds_home","odds_draw","odds_away")]
        if all(_oddstake_valid_price(x) for x in old):
            audit.append({**basic,"status":"EXISTING_COMPLETE_ODDS_PRESERVED"}); continue
        for c,v in zip(("odds_home","odds_draw","odds_away"),prices): out.at[i,c]=float(v)
        out.at[i,"odds_flag"]="1"
        out.at[i,"odds_source"]="Oddstake"
        out.at[i,"odds_bookmakers"]=" / ".join(str(r.get(k) or "Unknown") for k in ("home_bookmaker","draw_bookmaker","away_bookmaker"))
        out.at[i,"odds_source_url"]=r.get("match_url","")
        audit.append({**basic,"status":"ODDSTAKE_FALLBACK_APPLIED"})
    return out,pd.DataFrame(audit)

def analyze_oddstake_movement_csv(frame):
    rows=[]
    for _,r in frame.iterrows():
        vals=[]
        for prefix in ("home","draw","away"):
            try: old=float(r.get(prefix+"_previous")); new=float(r.get(prefix+"_current"))
            except (TypeError,ValueError): old=new=float("nan")
            valid=np.isfinite(old) and np.isfinite(new) and old>1 and new>1
            direction=("SHORTENING" if new<old else "DRIFTING" if new>old else "UNCHANGED") if valid else "INVALID"
            vals.append({"outcome":prefix.upper(),"previous":old,"current":new,
                         "change_pct":((new/old)-1)*100 if valid else np.nan,
                         "movement":direction})
        rows.append({"match_date":r.get("match_date"),"competition":r.get("competition"),
                     "home_team":r.get("home_team"),"away_team":r.get("away_team"),
                     "home_movement":vals[0]["movement"],"draw_movement":vals[1]["movement"],
                     "away_movement":vals[2]["movement"],
                     "home_change_pct":vals[0]["change_pct"],"draw_change_pct":vals[1]["change_pct"],
                     "away_change_pct":vals[2]["change_pct"]})
    return pd.DataFrame(rows)

# ---------------------------------- UI --------------------------------------

if "fixtures" not in st.session_state:st.session_state.fixtures=empty_matches()
if "history" not in st.session_state:st.session_state.history=empty_matches()
if "archive" not in st.session_state:st.session_state.archive=empty_archive()
if "diagnostics" not in st.session_state:st.session_state.diagnostics=[]
if "last_source_frames" not in st.session_state:st.session_state.last_source_frames={}
if "oddstake_audit" not in st.session_state:st.session_state.oddstake_audit=pd.DataFrame()
if "oddstake_movements" not in st.session_state:st.session_state.oddstake_movements=pd.DataFrame()
if "oddstake_import_summary" not in st.session_state:st.session_state.oddstake_import_summary={"status":"Not configured","imported":0,"applied":0}

with st.sidebar:
    st.header("Data settings")
    source_mack=st.checkbox("Mackolik (additional fallback source)",True)
    source_openfootball=st.checkbox("OpenFootball CC0",True)
    source_openliga=st.checkbox("OpenLigaDB (Germany)",True)
    source_fdorg=st.checkbox("football-data.org (free token)",False)
    fd_token=st.text_input("football-data.org token",type="password") if source_fdorg else ""
    st.caption("Enabled sources are checked automatically. The app merges duplicates and keeps the most complete record; no site is permanently designated as primary. The football-data.org token is optional.")
    st.divider()
    up_archive=st.file_uploader("Import prediction archive CSV",type=["csv"])
    if up_archive:
        try:
            a=pd.read_csv(up_archive)
            for c in ARCHIVE_COLS:
                if c not in a:a[c]=np.nan
            st.session_state.archive=a[ARCHIVE_COLS]
        except Exception as e:st.error(f"Archive import: {e}")
    up_hist=st.file_uploader("Import historical match CSV",type=["csv"])
    if up_hist:
        try:
            st.session_state.history=normalize(pd.read_csv(up_hist))
            st.success(f"Imported {len(st.session_state.history)} historical rows.")
        except Exception as e:st.error(f"History import: {e}")
    st.caption(f"Frozen model identifier: `{MODEL_VERSION}`")

tabs=st.tabs(["Daily Scan","Match Analysis","Prediction Archive","Backtest","Data Explorer","Source Diagnostics"])
scan_tab,analysis_tab,archive_tab,backtest_tab,data_tab,diag_tab=tabs

def diagnostic(source,status,detail):
    st.session_state.diagnostics.append({"time_utc":datetime.now(timezone.utc).isoformat(),
      "source":source,"status":status,"detail":str(detail)[:500]})
    st.session_state.diagnostics=st.session_state.diagnostics[-200:]

with scan_tab:
    st.subheader("Worldwide fixture scan")
    st.caption("Automatic source discovery: the app checks enabled providers, compares overlapping records, and selects the most complete fixture data before calculating predictions. Mackolik is an additional fallback, not the primary source. The selected competitions are strictly filtered. Historical OpenFootball seasons are loaded automatically; fixtures without sufficient prior history are marked unavailable instead of receiving identical default forecasts.")
    d1,d2,d3=st.columns(3)
    scan_day=d1.date_input("Match date",date.today())
    open_season=d2.selectbox("Current OpenFootball season",["2026-27","2025-26","2024-25","2023-24"])
    history_seasons=["2025-26","2024-25","2023-24","2022-23"]
    competition_codes={
      "England — Premier League":"en.1",
      "England — Championship":"en.2",
      "England — League One":"en.3",
      "England — League Two":"en.4",
      "Scotland — Premiership":"sco.1",
      "Scotland — Championship":"sco.2",
      "Scotland — League One":"sco.3",
      "Scotland — League Two":"sco.4",
      "Spain — LaLiga":"es.1",
      "Spain — LaLiga 2":"es.2",
      "France — Ligue 1":"fr.1",
      "France — Ligue 2":"fr.2",
      "Portugal — Liga Portugal Betclic":"pt.1",
      "Germany — Bundesliga":"de.1",
      "Germany — Bundesliga 2":"de.2",
      "Italy — Serie A":"it.1",
      "Italy — Serie B":"it.2",
      "Netherlands — Eredivisie":"nl.1",
      "Belgium — Pro League":"be.1",
      "Turkey — Süper Lig":"tr.1",
      "Greece — Super League":"gr.1",
      "Brazil — Série A (Top Division)":"br.1",
      "Argentina — Primera División":"ar.1",
      "USA — Major League Soccer":"mls",
      "Mexico — Liga MX":"mx.1",
      "Uruguay — Primera División":"uy.1",
      "Puerto Rico — Liga Puerto Rico":"pr.1",
      "Venezuela — Primera División":"ve.1",
      "Chile — Primera División":"cl.1",
      "Colombia — Primera A":"co.1",
      "China — Super League":"cn.1",
    }
    selected_leagues=d3.multiselect("Leagues to scan",
      list(competition_codes.keys()),default=list(competition_codes.keys()))
    comp_codes=[competition_codes[name] for name in selected_leagues]
    if st.button("Fetch selected free sources",type="primary"):
        # Never let a previous scan's fixtures leak into a new date/league selection.
        st.session_state.fixtures=empty_matches()
        fetched=[];history_frames=[];day=scan_day.isoformat()
        bar=st.progress(0);status=st.empty();tasks=[]
        scan_started=time.monotonic()
        task_timings=[]
        if source_openfootball: tasks.extend(["OF:"+c for c in comp_codes])
        if source_openliga: tasks.append("OpenLigaDB")
        if source_fdorg and fd_token: tasks.append("football-data.org")
        total=max(len(tasks),1)
        if not tasks and not source_mack:
            st.warning("No data sources are enabled. Enable at least one source in the sidebar.")

        # Fetch independent competition feeds concurrently. Streamlit UI updates
        # remain on the main thread; workers only perform HTTP/data operations.
        from concurrent.futures import ThreadPoolExecutor, as_completed
        of_tasks=[t for t in tasks if t.startswith("OF:")]
        aux_tasks=[t for t in tasks if not t.startswith("OF:")]

        def load_openfootball_task(task):
            code=task.split(":",1)[1]
            actual_open_season=openfootball_season_for_code(code,open_season)
            code_to_name={v:k for k,v in competition_codes.items()}
            canonical=code_to_name.get(code,code)
            todays=empty_matches(); history=[]; messages=[]
            try:
                allrows=fetch_openfootball(code,actual_open_season)
                allrows["league"]=canonical
                # Strictly enforce the requested date and reject out-of-season
                # or malformed dates before adding fixtures.
                todays=allrows[allrows.match_date.eq(day)].copy()
                completed=allrows[pd.to_numeric(allrows.home_goals,errors="coerce").notna() &
                                  pd.to_numeric(allrows.away_goals,errors="coerce").notna()].copy()
                if not completed.empty: history.append(completed)
            except Exception as exc:
                messages.append(f"current season {actual_open_season}: {exc}")
            try:
                hrows,errs=fetch_openfootball_history(code,history_seasons)
                if not hrows.empty:
                    hrows["league"]=canonical
                    history.append(hrows)
                messages.extend(errs)
                historical_count=len(hrows) if not hrows.empty else 0
                season_count=len(set(hrows.get("history_season",[]))) if not hrows.empty else 0
            except Exception as exc:
                historical_count=0;season_count=0;messages.append(f"history: {exc}")
            return task,todays,history,(f"fixtures on date {len(todays)}; completed history rows {historical_count}; "
                f"historical seasons available {season_count}; issues {messages[:3]}")

        if of_tasks:
            status.write(f"Fetching {len(of_tasks)} OpenFootball competitions concurrently…")
            with ThreadPoolExecutor(max_workers=min(4,len(of_tasks))) as pool:
                futures=[pool.submit(load_openfootball_task,t) for t in of_tasks]
                for future in as_completed(futures):
                    task_started=time.monotonic()
                    try:
                        task,todays,hframes,detail=future.result()
                        fetched.append(todays);history_frames.extend(hframes)
                        diagnostic(task,"OK" if len(todays) else "NO FIXTURES",detail)
                    except Exception as exc:
                        task=f"OpenFootball worker";diagnostic(task,"ERROR",exc)
                    elapsed=time.monotonic()-task_started
                    task_timings.append(f"{task}: worker completed")
                    bar.progress(min(0.8,0.8*len(task_timings)/max(total,1)))

        for task in aux_tasks:
            task_started=time.monotonic()
            try:
                if task=="OpenLigaDB":
                    status.write("Fetching OpenLigaDB…");df=fetch_openligadb(day)
                else:
                    status.write("Fetching football-data.org…");df=fetch_football_data_org(day,fd_token)
                df=selected_competition_filter(df,selected_leagues)
                # Guard against providers returning adjacent dates/timezone drift.
                df=df[df.match_date.eq(day)].copy()
                fetched.append(df)
                diagnostic(task,"OK" if len(df) else "NO MATCHES",f"{len(df)} selected rows after league/date validation")
            except Exception as exc:
                diagnostic(task,"ERROR",exc)
                st.warning(f"{task}: {exc}")
            elapsed=time.monotonic()-task_started
            task_timings.append(f"{task}: {elapsed:.1f}s")
            bar.progress(min(0.9,0.8+0.1*len(task_timings)/max(total,1)))

        # Mackolik is a true last-resort fallback: only call it if the enabled
        # structured providers produced no selected fixtures. Its opaque array
        # competition identifiers are not guessed; strict filtering still applies.
        primary=merge_source_records(fetched)
        if source_mack and primary.empty:
            task_started=time.monotonic();status.write("Primary sources returned no selected fixtures; trying Mackolik fallback…")
            try:
                mk=selected_competition_filter(fetch_mackolik(day),selected_leagues)
                mk=mk[mk.match_date.eq(day)].copy()
                if not mk.empty: fetched.append(mk)
                diagnostic("Mackolik fallback","OK" if len(mk) else "NO MATCHES",
                           f"{len(mk)} rows after strict league/date validation; opaque competition codes are rejected")
            except Exception as exc:
                diagnostic("Mackolik fallback","ERROR",exc)
            task_timings.append(f"Mackolik fallback: {time.monotonic()-task_started:.1f}s")
        bar.progress(1.0)
        diagnostic("Total scan","INFO",
                   f"{time.monotonic()-scan_started:.1f} seconds; "+"; ".join(task_timings))
        status.empty()
        if history_frames:
            st.session_state.history=build_history(st.session_state.history,*history_frames)
        allf=merge_source_records(fetched)
        # Apply the competition allow-list after merging too, so no provider can
        # reintroduce an unselected or stale competition.
        allf=selected_competition_filter(allf,selected_leagues)
        st.session_state.fixtures=allf
        st.session_state.scan_selected_leagues=list(selected_leagues)
        if not allf.empty:
            st.success(f"Checked {len(tasks)} feeds. Selected {len(allf)} fixtures; historical database now contains {len(st.session_state.history)} completed results.")
        else:
            st.warning("No fixtures matched the selected competitions and date. Previous fixtures were cleared; historical results were still refreshed where available.")
    fixtures=normalize(st.session_state.fixtures)
    # Apply the last successful scan's allow-list on every rerun, not just at fetch time.
    last_allowed=st.session_state.get("scan_selected_leagues",[])
    if last_allowed:
        fixtures=selected_competition_filter(fixtures,last_allowed)
        st.session_state.fixtures=fixtures
    elif not fixtures.empty:
        # Legacy/session-imported fixtures have no verified competition selection.
        fixtures=empty_matches()
        st.session_state.fixtures=fixtures
    if not fixtures.empty:
        f1,f2=st.columns(2)
        league_q=f1.text_input("Filter league",key="scan_league")
        country_q=f2.text_input("Filter country",key="scan_country")
        view=fixtures.copy()
        if league_q:view=view[view.league.str.contains(league_q,case=False,na=False)]
        if country_q:view=view[view.country.str.contains(country_q,case=False,na=False)]
        hist=build_history(st.session_state.history)
        output=[]
        for _,m in view.iterrows():
            p=calc_prediction(m,hist);cal,note=calibrate(p["probs"],st.session_state.archive,m.match_date)
            hf=p.get("form_home") or {}; af=p.get("form_away") or {}
            def form_label(f):
                if not f: return "0 games —"
                return f'{int(f.get("games",0))}g | GF {f.get("gf_pg",float("nan")):.2f} | GA {f.get("ga_pg",float("nan")):.2f}'
            output.append({"Kickoff":m.kickoff,"Country":m.country,"League":m.league,"Home":m.home_team,"Away":m.away_team,
              "1 %":round(cal[0]*100,1) if np.isfinite(cal[0]) else np.nan,"X %":round(cal[1]*100,1) if np.isfinite(cal[1]) else np.nan,"2 %":round(cal[2]*100,1) if np.isfinite(cal[2]) else np.nan,
              "xG":(f'{p["xgh"]:.2f}-{p["xga"]:.2f}' if np.isfinite(p["xgh"]) and np.isfinite(p["xga"]) else "—"),
              "Home form":form_label(hf),"Away form":form_label(af),
              "Home form games":int(hf.get("games",0)),"Away form games":int(af.get("games",0)),
              "Home GF/g":hf.get("gf_pg",np.nan),"Home GA/g":hf.get("ga_pg",np.nan),
              "Away GF/g":af.get("gf_pg",np.nan),"Away GA/g":af.get("ga_pg",np.nan),
              "Odds 1":m.odds_home,"Odds X":m.odds_draw,"Odds 2":m.odds_away,
              "Over 1.5 %":round(p["over15"]*100,1) if np.isfinite(p["over15"]) else np.nan,"Under 1.5 %":round(p["under15"]*100,1) if np.isfinite(p["under15"]) else np.nan,
              "Over 2.5 %":round(p["over25"]*100,1) if np.isfinite(p["over25"]) else np.nan,"Under 2.5 %":round(p["under25"]*100,1) if np.isfinite(p["under25"]) else np.nan,
              "Over 3.5 %":round(p["over35"]*100,1) if np.isfinite(p["over35"]) else np.nan,"Under 3.5 %":round(p["under35"]*100,1) if np.isfinite(p["under35"]) else np.nan,
              "Data":p["quality"]})
        output_df=pd.DataFrame(output)
        st.dataframe(output_df,use_container_width=True,hide_index=True)
        blank_kickoffs=int(output_df["Kickoff"].fillna("").astype(str).str.strip().eq("").sum())
        blank_odds=int(output_df[["Odds 1","Odds X","Odds 2"]].isna().all(axis=1).sum())
        numeric_signature=["1 %","X %","2 %","xG","Over 1.5 %","Over 2.5 %","Over 3.5 %"]
        duplicate_mask=output_df.duplicated(subset=numeric_signature,keep=False)
        if blank_kickoffs:
            st.warning(f"{blank_kickoffs} of {len(output_df)} fixtures have no kickoff time from the selected providers. The app will not invent a time; check source diagnostics or use a provider that supplies kickoff data.")
        if blank_odds:
            st.info(f"{blank_odds} fixtures have no complete 1X2 odds. Odds remain blank until a source supplies all three valid prices or an authorised Oddstake CSV is imported.")
        if duplicate_mask.any():
            duplicate_cols=["League","Home","Away"]+numeric_signature+["Home form","Away form"]
            duplicate_rows=output_df.loc[duplicate_mask,duplicate_cols]
            st.warning("Some fixtures have identical rounded model outputs. Compare the displayed team-form counts and GF/GA rates: if those inputs also match, inspect the source history for team-name or fixture-matching errors.")
            st.dataframe(duplicate_rows,use_container_width=True,hide_index=True)
            with st.expander("Detailed form inputs for all visible fixtures"):
                form_cols=["League","Home","Away","Home form games","Home GF/g","Home GA/g","Away form games","Away GF/g","Away GA/g","Data"]
                st.dataframe(output_df[form_cols],use_container_width=True,hide_index=True)
        elif not output_df.empty:
            with st.expander("Team-form inputs used by the model"):
                form_cols=["League","Home","Away","Home form games","Home GF/g","Home GA/g","Away form games","Away GF/g","Away GA/g","Data"]
                st.dataframe(output_df[form_cols],use_container_width=True,hide_index=True)
        st.caption("Team-form columns show the exact recent sample size and per-game goals used for each side. 1X2 bookmaker odds are shown only when a source supplies verified numeric prices. The current Mackolik array feed does not expose a reliably decoded odds schema, so those fields may remain blank. Probabilities are model estimates, not bookmaker odds.")
        if st.button("Archive all visible predictions"):
            old=st.session_state.archive.copy();new=[]
            for _,m in view.iterrows():
                p=calc_prediction(m,hist)
                if not p.get("eligible",False): continue
                cal,note=calibrate(p["probs"],old,m.match_date)
                new.append(archive_row(m,p,cal,p["quality"]+" | "+note))
            if new:
                st.session_state.archive=pd.concat([old,pd.DataFrame(new)],ignore_index=True).drop_duplicates("prediction_id",keep="first").reindex(columns=ARCHIVE_COLS)
            st.success(f"Saved {len(new)} eligible predictions. Fixtures without adequate history were not archived.")
    else:
        st.info("Fetch a date above, or import a fixture file in Data Explorer.")

with analysis_tab:
    st.subheader("Match analysis")
    fixtures=normalize(st.session_state.fixtures)
    last_allowed=st.session_state.get("scan_selected_leagues",[])
    if last_allowed:
        fixtures=selected_competition_filter(fixtures,last_allowed)
    elif not fixtures.empty:
        fixtures=empty_matches()
    if fixtures.empty:
        st.info("Load fixtures first.")
    else:
        opts=[f'{r.home_team} vs {r.away_team} · {r.league} · {r.match_date}' for _,r in fixtures.iterrows()]
        idx=st.selectbox("Select fixture",range(len(opts)),format_func=lambda i:opts[i])
        m=fixtures.iloc[idx]
        hist=build_history(st.session_state.history)

        # Screenshot-inspired H2H goals panel. This is descriptive history,
        # separate from the model forecast and available even when the model
        # correctly refuses to forecast due to insufficient data.
        h2h5=h2h_match_rows(hist,m.home_team,m.away_team,m.match_date,n=5,league=m.league)
        st.markdown(f"### ⚽ {m.home_team} – {m.away_team}")
        st.markdown("#### Recent head-to-head goal trends")
        if h2h5.empty:
            st.info("No completed head-to-head meetings were found in the loaded history before this fixture.")
        else:
            totals=(pd.to_numeric(h2h5.home_goals,errors="coerce")+
                    pd.to_numeric(h2h5.away_goals,errors="coerce")).dropna()
            n=len(totals)
            over25=int((totals>=3).sum()); over35=int((totals>=4).sum()); over45=int((totals>=5).sum())
            avg=float(totals.mean())
            st.caption(f"Based on the {n} most recent available completed meetings in this competition.")
            st.markdown(f"**At least 3 goals in {over25}/{n} meetings ({over25/n:.0%}).**")
            g1,g2,g3,g4=st.columns(4)
            g1.metric("Over 2.5",f"{over25}/{n}",f"{over25/n:.0%}")
            g2.metric("Over 3.5",f"{over35}/{n}",f"{over35/n:.0%}")
            g3.metric("Over 4.5",f"{over45}/{n}",f"{over45/n:.0%}")
            g4.metric("Average total goals",f"{avg:.2f}")

            # Shareable, screenshot-style H2H summary. These are historical
            # frequencies, not a guarantee or a substitute for the model forecast.
            if over25/n >= 0.8:
                h2h_conclusion="The historical meetings strongly favour Over 2.5. Over 3.5 is a higher-risk option."
                h2h_pick="Over 2.5"
            elif over25/n >= 0.6:
                h2h_conclusion="The historical meetings show a moderate Over 2.5 trend. Higher goal lines carry more risk."
                h2h_pick="Over 2.5 (moderate historical lean)"
            else:
                h2h_conclusion="The historical meetings do not show a strong Over 2.5 trend. No goals-market pick is highlighted."
                h2h_pick="No clear historical goals lean"
            score_lines=[]
            for _, past in h2h5.iterrows():
                hg=int(past.home_goals); ag=int(past.away_goals)
                score_lines.append(f"{past.home_team} {hg}-{ag} {past.away_team}")
            share_text=(
                f"⚽ {m.home_team} – {m.away_team}\n\n"
                f"In the {n} most recent completed head-to-head meetings, at least 3 goals were scored in {over25}/{n}.\n\n"
                f"📊 Over 2.5: {over25}/{n} ({over25/n:.0%})\n"
                f"📊 Over 3.5: {over35}/{n} ({over35/n:.0%})\n"
                f"📊 Over 4.5: {over45}/{n} ({over45/n:.0%})\n\n"
                f"📌 Average total goals: {avg:.2f}\n\n"
                f"{h2h_conclusion}\n\n"
                f"Historical lean: {h2h_pick}\n\n"
                f"Recent meetings:\n" + "\n".join(score_lines) +
                "\n\nHistorical statistics only; not a guarantee."
            )
            with st.container(border=True):
                st.markdown(f"## ⚽ {m.home_team} – {m.away_team}")
                st.markdown(f"**In the last {n} available completed meetings, at least 3 goals were scored in {over25}/{n} ({over25/n:.0%}).**")
                st.divider()
                stat_cols=st.columns(3)
                stat_cols[0].metric("📊 Over 2.5",f"{over25}/{n}",f"{over25/n:.0%}")
                stat_cols[1].metric("📊 Over 3.5",f"{over35}/{n}",f"{over35/n:.0%}")
                stat_cols[2].metric("📊 Over 4.5",f"{over45}/{n}",f"{over45/n:.0%}")
                st.markdown(f"### 📌 Average goals: {avg:.2f}")
                st.markdown(h2h_conclusion)
                st.markdown(f"**✅ Main historical lean:** {h2h_pick}")
                if over35/n >= 0.6:
                    st.markdown(f"**⚠️ Higher-risk alternative:** Over 3.5 ({over35}/{n}, {over35/n:.0%} historically)")
                else:
                    st.caption("Over 3.5 does not have enough historical support to be highlighted as an alternative.")
                st.markdown("**Recent meetings**")
                for _, past in h2h5.iterrows():
                    hg=int(past.home_goals); ag=int(past.away_goals)
                    st.write(f"⚽ {past.match_date}: **{past.home_team} {hg}–{ag} {past.away_team}** · {hg+ag} goals")
                st.caption("Historical results describe previous meetings; they are not a forecast or guarantee.")
                st.text_area("Copy-ready H2H post",share_text,height=250,disabled=True,key=f"h2h_share_{idx}")
            display=h2h5[["match_date","home_team","away_team","home_goals","away_goals"]].copy()
            display.columns=["Date","Home","Away","Home goals","Away goals"]
            display["Total goals"]=display["Home goals"]+display["Away goals"]
            st.dataframe(display,use_container_width=True,hide_index=True)
            if n>=5:
                if over25/n>=0.8:
                    st.success("Historical H2H results strongly lean towards 3 or more total goals. This is a descriptive trend, not a guarantee.")
                elif over25/n>=0.6:
                    st.info("Historical H2H results show a moderate Over 2.5 trend. Treat higher goal lines as more uncertain.")
                else:
                    st.info("Historical H2H results do not show a strong Over 2.5 trend.")
            else:
                st.caption("Fewer than five meetings are available; treat these percentages as a small-sample snapshot.")
        st.divider()

        st.markdown("#### Model forecast")
        p=calc_prediction(m,hist)
        if not p.get("eligible",False):
            team_rows=0 if hist.empty else int(((hist.home_team.map(text_key).isin([text_key(m.home_team),text_key(m.away_team)])) |
                (hist.away_team.map(text_key).isin([text_key(m.home_team),text_key(m.away_team)]))).sum())
            st.warning(p["quality"]+". The model forecast is unavailable until sufficient completed results are loaded.")
            st.caption(f"Historical rows loaded in session: {len(hist)} · rows involving either team: {team_rows}. H2H statistics above are historical summaries only.")
        else:
            cal,cal_note=calibrate(p["probs"],st.session_state.archive,m.match_date)
            c=st.columns(3)
            c[0].metric("Home win",f"{cal[0]*100:.1f}%")
            c[1].metric("Draw",f"{cal[1]*100:.1f}%")
            c[2].metric("Away win",f"{cal[2]*100:.1f}%")
            st.write(f"**Expected goals:** {m.home_team} {p['xgh']:.2f} – {p['xga']:.2f} {m.away_team}")
            st.caption(cal_note+" · "+p["quality"])
            st.markdown("**Full-time total goals — Over / Under**")
            q1,q2,q3=st.columns(3)
            q1.metric("Over 1.5",f"{p['over15']*100:.1f}%")
            q2.metric("Over 2.5",f"{p['over25']*100:.1f}%")
            q3.metric("Over 3.5",f"{p['over35']*100:.1f}%")
            with st.expander("Team form and market details"):
                a,b=st.columns(2)
                with a:
                    st.markdown(f"**{m.home_team} recent form**");st.json(p["form_home"] or {"status":"Insufficient history"})
                    st.markdown(f"**{m.away_team} recent form**");st.json(p["form_away"] or {"status":"Insufficient history"})
                with b:
                    st.markdown("**Available 1X2 odds**");st.write({"1":m.odds_home,"X":m.odds_draw,"2":m.odds_away})
            if st.button("Archive this prediction"):
                row=archive_row(m,p,cal,p["quality"]+" | "+cal_note)
                st.session_state.archive=pd.concat([st.session_state.archive,pd.DataFrame([row])],ignore_index=True).drop_duplicates("prediction_id",keep="first")
                st.success("Prediction archived.")
with archive_tab:
    st.subheader("Prospective prediction archive")
    a=st.session_state.archive.copy()
    m=archive_metrics(a)
    c=st.columns(4)
    c[0].metric("Total predictions",len(a))
    c[1].metric("Pending",int((a.result_status=="pending").sum()) if len(a) else 0)
    c[2].metric("Completed",int((a.result_status=="final").sum()) if len(a) else 0)
    c[3].metric("Model",MODEL_VERSION)
    if m:
        st.markdown("#### Prospective performance")
        st.write(f"Completed predictions: **{m['n']}**")
        st.dataframe(pd.DataFrame(m).T,use_container_width=True)
    if not a.empty:
        st.dataframe(a.sort_values("prediction_time_utc",ascending=False),use_container_width=True,hide_index=True)
        st.download_button("Download prediction archive CSV",a.to_csv(index=False).encode("utf-8-sig"),
          "football_prediction_archive.csv","text/csv")
    st.markdown("#### Refresh results")
    r1,r2=st.columns(2)
    from_day=r1.date_input("Results from",date.today()-timedelta(days=7),key="res_from")
    to_day=r2.date_input("Results to",date.today(),key="res_to")
    if st.button("Fetch Mackolik results for selected range"):
        if to_day<from_day:st.error("End date must not precede start date.")
        else:
            rows=[];bar=st.progress(0)
            for i in range((to_day-from_day).days+1):
                day=(from_day+timedelta(days=i)).isoformat()
                try:
                    got=fetch_mackolik(day);rows.append(got);diagnostic("Mackolik results","OK",f"{day}: {len(got)}")
                except Exception as e:diagnostic("Mackolik results","ERROR",f"{day}: {e}")
                bar.progress((i+1)/((to_day-from_day).days+1));time.sleep(.65)
            if rows:
                rr=normalize(pd.concat(rows,ignore_index=True,sort=False))
                st.session_state.history=build_history(st.session_state.history,rr)
                st.session_state.archive=archive_refresh(st.session_state.archive,rr)
                st.success(f"Fetched {len(rr)} match rows; archive refreshed where matching final scores existed.")
    if st.button("Match existing historical data to archive"):
        st.session_state.archive=archive_refresh(st.session_state.archive,st.session_state.history)
        st.success("Archive matching completed.")
    if not st.session_state.history.empty:
        st.download_button("Download historical results CSV",st.session_state.history.to_csv(index=False).encode("utf-8-sig"),
          "football_historical_results.csv","text/csv")

with backtest_tab:
    st.subheader("Historical walk-forward backtest")
    st.write("Uses only matches dated before each test fixture. This avoids same-day and future-result leakage.")
    bt_upload=st.file_uploader("Upload historical results CSV",type=["csv"],key="bt_csv")
    bt_data=normalize(pd.read_csv(bt_upload)) if bt_upload else normalize(st.session_state.history)
    if not bt_data.empty:
        bt_data=bt_data[pd.to_numeric(bt_data.home_goals,errors="coerce").notna() & pd.to_numeric(bt_data.away_goals,errors="coerce").notna()].copy()
        bt_data["dt"]=pd.to_datetime(bt_data.match_date,errors="coerce");bt_data=bt_data.dropna(subset=["dt"]).sort_values("dt")
        min_prior=st.slider("Minimum earlier matches before testing",10,100,30,5)
        if st.button("Run walk-forward backtest"):
            rows=[];prog=st.progress(0)
            for i,(_,m) in enumerate(bt_data.iterrows()):
                prior=bt_data[bt_data.dt<m.dt].copy()
                if len(prior)<min_prior:continue
                prior["date_dt"]=prior["dt"]
                prior=prior.drop(columns=["dt"],errors="ignore")
                pred=calc_prediction(m,prior)
                if not pred.get("eligible",False) or not np.isfinite(pred["probs"]).all():
                    continue
                rows.append({"match_date":m.match_date,"home_team":m.home_team,"away_team":m.away_team,
                  "p1":pred["p1"],"px":pred["px"],"p2":pred["p2"],
                  "actual":result_code(m.home_goals,m.away_goals),"predicted":["1","X","2"][int(np.argmax(pred["probs"]))],
                  "xg_home":pred["xgh"],"xg_away":pred["xga"]})
                prog.progress((i+1)/max(len(bt_data),1))
            bt=pd.DataFrame(rows)
            if not bt.empty:
                y=bt.actual.map({"1":0,"X":1,"2":2}).astype(int).values
                probs=bt[["p1","px","p2"]].values;oh=np.eye(3)[y]
                c=st.columns(4)
                c[0].metric("Test matches",len(bt));c[1].metric("Accuracy",f"{(probs.argmax(1)==y).mean()*100:.1f}%")
                c[2].metric("Brier",f"{np.mean(np.sum((probs-oh)**2,axis=1)):.4f}")
                c[3].metric("Log loss",f"{-np.mean(np.log(np.clip(probs[np.arange(len(y)),y],1e-9,1))):.4f}")
                st.dataframe(bt,use_container_width=True,hide_index=True)
                st.download_button("Download backtest predictions",bt.to_csv(index=False).encode("utf-8-sig"),
                  "football_walkforward_backtest.csv","text/csv")
            else:st.warning("Not enough prior match history to evaluate.")
    else:st.info("Import or collect historical completed matches first.")

with data_tab:
    st.subheader("Data Explorer and import")
    st.markdown("#### Official/source pages")
    st.markdown(f"- [Mackolik fixtures]({MACKOLIK_PROGRAM})")
    st.markdown("- [OpenFootball CC0 datasets](https://github.com/openfootball/football.json)")
    st.markdown("- [OpenLigaDB API](https://www.openligadb.de/)")
    st.markdown("- [football-data.org API](https://www.football-data.org/documentation/quickstart)")
    st.markdown("- [Football-Data.co.uk historical CSVs](https://www.football-data.co.uk/data.php) — its site limits free files to private/non-commercial research and excludes automated AI/data-training products; do not use unless your use complies.")
    st.markdown("- [StatsBomb open data](https://github.com/statsbomb/open-data) — selected competitions, event-level data, attribution requirements.")
    st.markdown("#### Import CSV")
    upload=st.file_uploader("Import fixture/results/statistics CSV",type=["csv"],key="csv_data")
    if upload:
        try:
            raw=pd.read_csv(upload);imp=normalize(raw)
            st.write(f"Parsed {len(imp)} rows.")
            st.dataframe(imp.head(100),use_container_width=True,hide_index=True)
            if st.button("Append imported rows to historical data"):
                st.session_state.history=build_history(st.session_state.history,imp)
                st.success(f"Historical dataset now has {len(st.session_state.history)} rows.")
        except Exception as e:st.error(f"CSV import error: {e}")
    st.markdown("#### Session data")
    st.write({"fixtures":len(st.session_state.fixtures),"historical_results":len(st.session_state.history),
      "archive_rows":len(st.session_state.archive),"diagnostic_events":len(st.session_state.diagnostics)})
    if not st.session_state.history.empty:
        st.download_button("Export history CSV",st.session_state.history.to_csv(index=False).encode("utf-8-sig"),
          "football_history.csv","text/csv")
    st.caption("Streamlit Community Cloud session state is temporary. Download archive and history CSV backups after each collection session.")

with diag_tab:
    st.subheader("Source diagnostics")
    st.write("This page records each source attempt and whether it returned data. A successful HTTP response does not guarantee every field is present.")

    st.markdown("### Oddstake (offline import; live retrieval disabled)")
    st.caption("Import authorised, already-collected Oddstake CSV data. This app does not contact or scrape Oddstake. Competition names must map exactly to the app's canonical league labels.")
    with st.expander("Import Oddstake 1X2 odds", expanded=True):
        st.markdown("Required CSV columns: `match_date, competition, home_team, away_team, home_odds, draw_odds, away_odds`. Optional: `kickoff_label, home_bookmaker, draw_bookmaker, away_bookmaker, match_url`.")
        odd_file=st.file_uploader("Oddstake main odds CSV",type=["csv"],key="oddstake_main_csv")
        if odd_file is not None:
            try:
                odd_df=pd.read_csv(odd_file)
                required={"match_date","competition","home_team","away_team","home_odds","draw_odds","away_odds"}
                missing=required-set(odd_df.columns)
                if missing: st.error("Missing columns: "+", ".join(sorted(missing)))
                else:
                    comps=sorted(odd_df["competition"].dropna().astype(str).unique().tolist())
                    st.write(f"Loaded {len(odd_df)} Oddstake rows across {len(comps)} competition labels.")
                    mapping={}
                    app_leagues=sorted(set(st.session_state.fixtures.get("league",pd.Series(dtype=str)).dropna().astype(str)))
                    # Include the full canonical competition catalogue so mappings remain possible
                    # even before a fixture scan has populated the session.
                    canonical_leagues=sorted(set(app_leagues) | set(competition_codes.keys()))
                    # Explicit mapping controls: default only exact string matches.
                    for comp in comps:
                        default=comp if comp in canonical_leagues else ""
                        choices=[""]+canonical_leagues
                        mapping[comp]=st.selectbox(f"Map Oddstake competition: {comp}",choices,
                            index=choices.index(default) if default in choices else 0,key="oddmap_"+re.sub(r"\W+","_",comp))
                    if st.button("Apply Oddstake odds to current fixtures",key="apply_oddstake_csv"):
                        updated,audit=apply_oddstake_csv(normalize(st.session_state.fixtures),odd_df.to_dict("records"),mapping)
                        st.session_state.fixtures=normalize(updated)
                        st.session_state.oddstake_audit=audit
                        st.session_state.oddstake_import_summary={"status":"Imported CSV processed","imported":len(odd_df),
                            "applied":int((audit.status=="ODDSTAKE_FALLBACK_APPLIED").sum()) if not audit.empty else 0}
                        st.success(f"Processed {len(odd_df)} rows; applied {st.session_state.oddstake_import_summary['applied']} fallback odds sets.")
            except Exception as exc: st.error(f"Oddstake CSV error: {exc}")
    with st.expander("Import dropping-odds movements"):
        st.markdown("Required columns: `match_date, competition, home_team, away_team, home_previous, home_current, draw_previous, draw_current, away_previous, away_current`.")
        move_file=st.file_uploader("Oddstake dropping odds CSV",type=["csv"],key="oddstake_movement_csv")
        if move_file is not None:
            try:
                move_df=pd.read_csv(move_file)
                needed={"match_date","competition","home_team","away_team","home_previous","home_current","draw_previous","draw_current","away_previous","away_current"}
                missing=needed-set(move_df.columns)
                if missing: st.error("Missing columns: "+", ".join(sorted(missing)))
                elif st.button("Analyse dropping odds",key="analyse_oddstake_movements"):
                    st.session_state.oddstake_movements=analyze_oddstake_movement_csv(move_df)
                    st.success(f"Analysed {len(move_df)} movement rows.")
            except Exception as exc: st.error(f"Movement CSV error: {exc}")
    st.write("Oddstake import summary:",st.session_state.oddstake_import_summary)
    if not st.session_state.oddstake_audit.empty:
        st.markdown("**Oddstake odds audit**")
        st.dataframe(st.session_state.oddstake_audit,use_container_width=True,hide_index=True)
    if not st.session_state.oddstake_movements.empty:
        st.markdown("**Dropping-odds movement analysis**")
        st.dataframe(st.session_state.oddstake_movements,use_container_width=True,hide_index=True)

    if st.session_state.diagnostics:
        st.dataframe(pd.DataFrame(st.session_state.diagnostics).iloc[::-1],use_container_width=True,hide_index=True)
        if st.button("Clear diagnostics"):st.session_state.diagnostics=[]
        st.download_button("Download diagnostics CSV",pd.DataFrame(st.session_state.diagnostics).to_csv(index=False).encode("utf-8-sig"),
          "football_source_diagnostics.csv","text/csv")
    else:st.info("No source requests recorded yet.")
    st.markdown("#### Source capability and limitations")
    st.dataframe(pd.DataFrame([
      {"Source":"Mackolik","Coverage":"Worldwide fixtures/results; 1X2 odds may appear","Limitations":"Undocumented feed; may block automated requests; other markets/statistics not guaranteed."},
      {"Source":"OpenFootball","Coverage":"Many major leagues, CC0 JSON","Limitations":"Volunteer-maintained; competition/season coverage varies; no odds or match stats."},
      {"Source":"OpenLigaDB","Coverage":"Primarily German competitions","Limitations":"Community-entered; ODbL attribution/share-alike obligations."},
      {"Source":"football-data.org","Coverage":"Selected competitions","Limitations":"Free token, request/competition limits; no broad worldwide stats."},
      {"Source":"CSV imports","Coverage":"Any dataset you are licensed to use","Limitations":"Column mapping and completeness depend on supplied file."}
    ]),use_container_width=True,hide_index=True)

st.divider()
st.caption("No paid data services are called. Only full-time 1X2 and total-goals markets are modelled. No outcome is guaranteed.")
