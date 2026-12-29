import streamlit as st
import pandas as pd
import numpy as np
import math
from data_loader import LEAGUES, load_results

st.set_page_config(page_title="Football Matchup Lab V6", layout="wide")
st.title("⚽ Football Matchup Lab V6")
st.caption("Chronological research model • Historical simulation only")

CODES = {"Premier League":"E0", "La Liga":"SP1", "Bundesliga":"D1", "Serie A":"I1", "Ligue 1":"F1"}
ODDS = {"Pinnacle":["PSH","PSD","PSA"], "Bet365":["B365H","B365D","B365A"], "Average":["AvgH","AvgD","AvgA"]}

@st.cache_data(ttl=3600)
def load_fd(code, season):
    return pd.read_csv(f"https://www.football-data.co.uk/mmz4281/{season}/{code}.csv", encoding="latin1")

st.sidebar.header("Data source")
source = st.sidebar.radio("Choose data source", ["Football-Data","Automatic GitHub","Manual CSV"])
if source == "Football-Data":
    league = st.sidebar.selectbox("League", list(CODES))
    seasons = st.sidebar.multiselect("Seasons", ["2627","2526","2425","2324","2223"], default=["2627","2526","2425"])
    frames = []
    for season in seasons:
        try:
            f = load_fd(CODES[league], season).copy()
            f["Season"] = season
            frames.append(f)
        except Exception as exc:
            st.warning(f"Could not load {season}: {exc}")
    if not frames:
        st.error("No seasons loaded.")
        st.stop()
    df = pd.concat(frames, ignore_index=True)
elif source == "Automatic GitHub":
    league = st.sidebar.selectbox("League", list(LEAGUES))
    try:
        df = load_results(league).copy()
    except Exception as exc:
        st.error(f"Data loading error: {exc}")
        st.stop()
else:
    file = st.file_uploader("Upload historical CSV", type="csv")
    if file is None:
        st.stop()
    try:
        df = pd.read_csv(file, encoding="utf-8-sig")
    except UnicodeDecodeError:
        file.seek(0)
        df = pd.read_csv(file, encoding="latin1")

required = ["Date","HomeTeam","AwayTeam","FTHG","FTAG"]
missing = [c for c in required if c not in df]
if missing:
    st.error("Missing columns: " + ", ".join(missing))
    st.stop()
df = df.copy()
df["Date"] = pd.to_datetime(df["Date"], dayfirst=True, errors="coerce", format="mixed").dt.normalize()
for c in ["FTHG","FTAG"]:
    df[c] = pd.to_numeric(df[c], errors="coerce")
df = df.dropna(subset=required)
df = df[(df.FTHG >= 0) & (df.FTAG >= 0) & (df.HomeTeam != df.AwayTeam)]
df = df[(df.FTHG % 1 == 0) & (df.FTAG % 1 == 0)]
df = df.drop_duplicates(["Date","HomeTeam","AwayTeam"]).sort_values("Date").reset_index(drop=True)
cutoff = st.date_input("Prediction date (earlier results only)", value=pd.Timestamp.today().date())
df = df[df.Date < pd.Timestamp(cutoff)].reset_index(drop=True)
if len(df) < 100:
    st.warning("At least 100 completed matches are needed.")
    st.stop()
st.write(f"Completed matches: **{len(df)}**")

def outcome(row):
    return 0 if row.FTHG > row.FTAG else 1 if row.FTHG == row.FTAG else 2

def probs(lh, la):
    lh, la = np.clip([lh, la], 0.05, 8.0)
    h = np.array([math.exp(-lh)*lh**i/math.factorial(i) for i in range(25)])
    a = np.array([math.exp(-la)*la**i/math.factorial(i) for i in range(25)])
    grid = np.outer(h,a)
    grid /= grid.sum()
    return np.array([np.tril(grid,-1).sum(), np.trace(grid), np.triu(grid,1).sum()]), grid

def metrics(p, y):
    p = np.asarray(p)
    y = np.asarray(y, dtype=int)
    return {"Accuracy":float((p.argmax(axis=1)==y).mean()),
            "Brier":float(((p-np.eye(3)[y])**2).sum(axis=1).mean()),
            "Log loss":float(-np.log(np.clip(p[np.arange(len(y)),y],1e-15,1)).mean())}

def calibrate(p, temperature):
    q = np.maximum(np.asarray(p),1e-15)**(1/temperature)
    return q / q.sum(axis=-1,keepdims=True)

def build(data, date, half, prior):
    if data.empty:
        return None
    w = np.power(0.5, (date-data.Date).dt.days.clip(lower=0).to_numpy()/half)
    if w.sum() < 1e-12:
        return None
    lh = max(0.1, np.average(data.FTHG,weights=w))
    la = max(0.1, np.average(data.FTAG,weights=w))
    # Weighted venue totals; shrink each team's rates toward league averages.
    sums = {}
    for row, weight in zip(data.itertuples(index=False),w):
        for team, venue, gf, ga in [(row.HomeTeam,"H",row.FTHG,row.FTAG),(row.AwayTeam,"A",row.FTAG,row.FTHG)]:
            key = (team,venue)
            n,f,a = sums.get(key,(0.,0.,0.))
            sums[key] = (n+weight,f+weight*gf,a+weight*ga)
    def rate(team, venue, avgf, avga):
        n,f,a = sums.get((team,venue),(0.,0.,0.))
        return (f+prior*avgf)/(n+prior)/avgf, (a+prior*avga)/(n+prior)/avga
    return lh, la, rate

def predict(model, home, away):
    lh,la,rate = model
    ha,hd = rate(home,"H",lh,la)
    aa,ad = rate(away,"A",la,lh)
    return probs(lh*ha*ad,la*aa*hd)

def v3(history, home, away):
    h = history[history.HomeTeam == home]
    a = history[history.AwayTeam == away]
    if len(h)<3 or len(a)<3:
        return None
    def form(team, gf):
        g = history[(history.HomeTeam==team)|(history.AwayTeam==team)].tail(5).iloc[::-1]
        vals = np.where(g.HomeTeam==team, g.FTHG if gf else g.FTAG, g.FTAG if gf else g.FTHG)
        weights = np.array([.30,.25,.20,.15,.10])[:len(g)]
        return np.average(vals,weights=weights) if len(g) else 0.
    if len(history[(history.HomeTeam==home)|(history.AwayTeam==home)])<5 or len(history[(history.HomeTeam==away)|(history.AwayTeam==away)])<5:
        return None
    meetings = history[((history.HomeTeam==home)&(history.AwayTeam==away))|((history.HomeTeam==away)&(history.AwayTeam==home))].tail(10)
    hw = .10 if len(meetings) else 0.
    lh = (1-.35-hw)*(h.FTHG.mean()+a.FTHG.mean())/2 + .35*(form(home,True)+form(away,False))/2
    la = (1-.35-hw)*(a.FTAG.mean()+h.FTAG.mean())/2 + .35*(form(away,True)+form(home,False))/2
    if hw:
        lh += hw*np.where(meetings.HomeTeam==home,meetings.FTHG,meetings.FTAG).mean()
        la += hw*np.where(meetings.HomeTeam==home,meetings.FTAG,meetings.FTHG).mean()
    return probs(lh,la)[0]

def market(row, cols):
    try:
        odds = np.array([float(row[c]) for c in cols])
        if not np.isfinite(odds).all() or (odds<=1).any():
            return None,None
        raw = 1/odds
        return odds, raw/raw.sum()
    except (KeyError,ValueError,TypeError):
        return None,None

# Split on whole dates to prevent same-day leakage.
dates = df.Date.drop_duplicates().tolist()
if len(dates)<15:
    st.error("Not enough distinct match dates for a chronological split.")
    st.stop()
val_start = dates[int(len(dates)*.60)]
test_start = dates[int(len(dates)*.80)]
train = df[df.Date < val_start]
val = df[(df.Date >= val_start)&(df.Date < test_start)]
test = df[df.Date >= test_start]
st.subheader("Chronological split")
for col, name, part in zip(st.columns(3),["Training","Validation","Final test"],[train,val,test]):
    col.metric(name,len(part))
    col.caption(f"{part.Date.min().date()} to {part.Date.max().date()}")

st.sidebar.header("V6 simulation")
book = st.sidebar.selectbox("Historical bookmaker odds", list(ODDS))
threshold = st.sidebar.slider("Minimum estimated EV",0.,.30,.05,.01,format="%.2f")
st.sidebar.caption("0.05 = 5% estimated EV; hypothetical only.")
st.caption("V5 selects parameters on validation data only. Final test results are not used for tuning.")

# Walk forward: only earlier dates enter each rating and benchmark.
def walk(part, half, prior, include_v3=False):
    rows = []
    for date, group in part.groupby("Date",sort=True):
        history = df[df.Date < date]
        model = build(history,date,half,prior)
        if model is None:
            continue
        counts = np.array([(history.FTHG>history.FTAG).sum(),(history.FTHG==history.FTAG).sum(),(history.FTHG<history.FTAG).sum()])+1
        baseline = counts/counts.sum()
        for idx,row in group.iterrows():
            p,_ = predict(model,row.HomeTeam,row.AwayTeam)
            rec = {"index":idx,"p":p,"y":outcome(row),"baseline":baseline}
            if include_v3:
                rec["v3"] = v3(history,row.HomeTeam,row.AwayTeam)
            rows.append(rec)
    return rows

st.subheader("Walk-forward validation and final test")
st.caption("Ratings use only earlier dates. Parameters and market blend are selected on validation dates only. Previously inspected test periods are not fresh holdouts.")

def blend(p, mp, weight):
    return (1-weight)*p + weight*mp

if st.button("Run V6 backtest", type="primary"):
    candidates = []
    with st.spinner("Validating model parameters and market blends..."):
        for half in [60,120,240]:
            for prior in [5,10,20]:
                vr = walk(val,half,prior)
                if not vr:
                    continue
                p = np.array([r["p"] for r in vr])
                y = np.array([r["y"] for r in vr])
                pairs = [(i,market(df.loc[r["index"]],ODDS[book])[1]) for i,r in enumerate(vr)]
                ix = [i for i,m in pairs if m is not None]
                mp = np.array([m for i,m in pairs if m is not None])
                for temp in [.8,1.,1.2,1.5]:
                    q = calibrate(p,temp)
                    rawloss = metrics(q,y)["Log loss"]
                    candidates.append((rawloss,half,prior,temp,0.))
                    # Compare blends on identical validation matches with valid odds.
                    if len(ix)>=30:
                        for weight in [.25,.5,.75]:
                            loss = metrics(blend(q[ix],mp,weight),y[ix])["Log loss"]
                            # Rank all candidates on the same odds subset when available.
                            candidates.append((loss,half,prior,temp,weight))
        if not candidates:
            st.error("No validation predictions available.")
            st.stop()
        # Re-score all candidates on the same validation odds subset if available.
        # Otherwise use all validation matches, with no market blend.
        val_odds = sum(market(row,ODDS[book])[1] is not None for _,row in val.iterrows())
        if val_odds >= 30:
            rescored = []
            for half in [60,120,240]:
                for prior in [5,10,20]:
                    vr = walk(val,half,prior)
                    pairs = [(r,market(df.loc[r["index"]],ODDS[book])[1]) for r in vr]
                    pairs = [(r,m) for r,m in pairs if m is not None]
                    if not pairs:
                        continue
                    p = np.array([r["p"] for r,m in pairs]); y = np.array([r["y"] for r,m in pairs]); mp = np.array([m for r,m in pairs])
                    for temp in [.8,1.,1.2,1.5]:
                        for weight in [0.,.25,.5,.75]:
                            q = blend(calibrate(p,temp),mp,weight)
                            rescored.append((metrics(q,y)["Log loss"],half,prior,temp,weight))
            candidates = rescored
        else:
            candidates = [c for c in candidates if c[4]==0]
        if not candidates:
            st.error("No eligible validation matches."); st.stop()
        candidates.sort()
        loss,half,prior,temp,weight = candidates[0]
    st.subheader("Selected validation settings")
    for col,label,v in zip(st.columns(4),["Half-life","Shrinkage","Temperature","Market weight"],[half,prior,temp,weight]):
        col.metric(label,v)
    st.caption(f"Validation log loss: {loss:.4f}. Market weight is used only when all three odds are present. Validation selection uses odds-matched matches if at least 30 are available.")
    with st.spinner("Evaluating final test period..."):
        rows = walk(test,half,prior,True)
    if not rows:
        st.error("No test predictions available."); st.stop()
    records = []
    for r in rows:
        match = df.loc[r["index"]]
        raw = calibrate(r["p"],temp)
        odds,mp = market(match,ODDS[book])
        p = blend(raw,mp,weight) if mp is not None else raw
        rec = {"Date":match.Date,"Home":match.HomeTeam,"Away":match.AwayTeam,
               "Score":f"{int(match.FTHG)}-{int(match.FTAG)}","Actual":r["y"],
               "V6":p,"Raw":raw,"Uncalibrated":r["p"],"Baseline":r["baseline"],"V3":r["v3"],
               "Market":mp,"Odds":odds,"Profit":0.,"Selection":"","EV":None}
        if odds is not None:
            ev = p*odds-1
            k = int(ev.argmax())
            if ev[k] > threshold:
                rec["Selection"] = ["H","D","A"][k]
                rec["EV"] = float(ev[k])
                rec["Profit"] = float(odds[k]-1 if k==r["y"] else -1)
        records.append(rec)
    def compare(items, methods):
        out = []
        for name,key in methods:
            valid = [r for r in items if r[key] is not None]
            if valid:
                out.append({"Method":name,"Matches":len(valid),**metrics([r[key] for r in valid],[r["Actual"] for r in valid])})
        return pd.DataFrame(out)
    st.subheader("Final test — all eligible matches")
    st.dataframe(compare(records,[("V6 blended","V6"),("V6 calibrated, no market","Raw"),("V6 uncalibrated","Uncalibrated"),("League baseline","Baseline")]),use_container_width=True)
    common = [r for r in records if r["V3"] is not None]
    if common:
        st.subheader("V3 vs V6 — same matches")
        st.dataframe(compare(common,[("V3","V3"),("V6","V6"),("V6 no market","Raw"),("Baseline","Baseline")]),use_container_width=True)
    matched = [r for r in records if r["Market"] is not None]
    st.subheader(f"Model vs {book} — identical odds matches")
    st.write(f"Valid odds: {len(matched)} / {len(records)}")
    if matched:
        st.dataframe(compare(matched,[("V6","V6"),("V6 no market","Raw"),("V6 uncalibrated","Uncalibrated"),(book,"Market"),("Baseline","Baseline")]),use_container_width=True)
        common_odds = [r for r in matched if r["V3"] is not None]
        if common_odds:
            st.caption("All methods including V3, on the same odds matches:")
            st.dataframe(compare(common_odds,[("V3","V3"),("V6","V6"),("V6 no market","Raw"),(book,"Market"),("Baseline","Baseline")]),use_container_width=True)
    else:
        st.info("No comparable odds in this test period.")
    st.caption("Higher accuracy is better; lower Brier and log loss are better. Brier sums three outcomes. Market probabilities use proportional margin removal.")
    st.subheader("Odds diagnostics")
    if matched:
        margins = [sum(1/r["Odds"])-1 for r in matched]
        st.metric("Average bookmaker overround",f"{np.mean(margins):.2%}")
        st.metric("Matches flagged",f"{sum(bool(r['Selection']) for r in matched)} / {len(matched)}")
    st.subheader("Historical return simulation")
    selected = [r for r in records if r["Selection"]]
    profit = sum(r["Profit"] for r in selected)
    c1,c2,c3 = st.columns(3)
    c1.metric("Selections",len(selected)); c2.metric("Net units",f"{profit:.2f}"); c3.metric("ROI",f"{profit/len(selected):.1%}" if selected else "N/A")
    if selected:
        curve = pd.Series([0.]+np.cumsum([r["Profit"] for r in selected]).tolist())
        st.metric("Maximum drawdown (units)",f"{(curve.cummax()-curve).max():.2f}")
        st.line_chart(curve)
    st.caption("One unit per selection, at most one per match. Historical odds may not have been available at decision time; no costs or limits included. Blending with market odds is not independent evidence of value.")
    st.subheader("Calibration diagnostics")
    cal = pd.DataFrame([{"Probability":float(p),"Occurred":int(k==r["Actual"])} for r in records for k,p in enumerate(r["V6"])])
    cal["Band"] = pd.cut(cal.Probability,np.linspace(0,1,11),include_lowest=True)
    summary = cal.groupby("Band",observed=True).agg(Count=("Occurred","size"),Mean_probability=("Probability","mean"),Actual_frequency=("Occurred","mean")).reset_index()
    summary["Band"] = summary.Band.astype(str)
    st.dataframe(summary,use_container_width=True)
    st.line_chart(summary.set_index("Band")[["Mean_probability","Actual_frequency"]])
    export = pd.DataFrame([{**{k:r[k] for k in ["Date","Home","Away","Score","Actual","Selection","EV","Profit"]},**{f"P_{label}":float(p) for label,p in zip(["H","D","A"],r["V6"])}} for r in records])
    st.download_button("Download V6 test results",export.to_csv(index=False).encode("utf-8"),"backtest_v6.csv","text/csv")
    st.warning("Do not tune against this final test period. Previously viewed periods are no longer untouched.")

st.divider()
st.subheader("Current match research")
teams = sorted(set(df.HomeTeam)|set(df.AwayTeam))
c1,c2 = st.columns(2)
home = c1.selectbox("Home team",teams)
away = c2.selectbox("Away team",teams,index=1)
st.caption("Current preview uses fixed default settings, not the tuned V5 parameters. Run the backtest above for calibrated test results.")
if home != away:
    model = build(df,pd.Timestamp(cutoff),120,10)
    p,grid = predict(model,home,away)
    for col,label,value in zip(st.columns(3),[home,"Draw",away],p):
        col.metric(label,f"{value:.1%}")
    st.metric("Over 2.5",f"{sum(grid[i,j] for i in range(25) for j in range(25) if i+j>2.5):.1%}")
    st.metric("BTTS Yes",f"{grid[1:,1:].sum():.1%}")
else:
    st.info("Choose two different teams.")
st.caption("Research only • No live odds • No proven profitable edge")
