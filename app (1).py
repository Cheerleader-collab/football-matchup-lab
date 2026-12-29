import streamlit as st
import pandas as pd
import numpy as np
import math
from collections import defaultdict

st.set_page_config(page_title="Football Matchup Lab V9", layout="wide")
st.title("⚽ Football Matchup Lab V9")
st.caption("Research and paper tracking only. Historical odds may not have been available at prediction time.")

CODES = {"Premier League":"E0", "La Liga":"SP1", "Bundesliga":"D1", "Serie A":"I1", "Ligue 1":"F1"}
@st.cache_data(ttl=3600)
def load(code, season):
    url = f"https://www.football-data.co.uk/mmz4281/{season}/{code}.csv"
    return pd.read_csv(url, encoding="latin1")

def clean(raw):
    required = ["Date","HomeTeam","AwayTeam","FTHG","FTAG"]
    missing = [c for c in required if c not in raw]
    if missing:
        raise ValueError("Missing columns: " + ", ".join(missing))
    d = raw.copy()
    d["Date"] = pd.to_datetime(d.Date, dayfirst=True, errors="coerce", format="mixed").dt.normalize()
    for c in ["FTHG","FTAG","B365H","B365D","B365A","PSH","PSD","PSA","PSCH","PSCD","PSCA"]:
        if c in d:
            d[c] = pd.to_numeric(d[c], errors="coerce")
    d = d.dropna(subset=required)
    d = d[(d.FTHG >= 0) & (d.FTAG >= 0) & (d.FTHG % 1 == 0) & (d.FTAG % 1 == 0)]
    return d.drop_duplicates(["Date","HomeTeam","AwayTeam"]).sort_values("Date").reset_index(drop=True)

def odds_cols(d, book):
    choices = [["B365H","B365D","B365A"]] if book == "Bet365" else [["PSH","PSD","PSA"],["PSCH","PSCD","PSCA"]]
    return next((c for c in choices if all(x in d for x in c)), None)

def odds_for(row, cols):
    if cols is None:
        return None
    a = np.array([row[c] for c in cols], dtype=float)
    return a if np.isfinite(a).all() and (a > 1).all() else None

def market(odds):
    p = 1 / odds
    return p / p.sum()

def poisson(lam, n=12):
    p = np.array([math.exp(-lam) * lam**k / math.factorial(k) for k in range(n+1)])
    return p / p.sum()

def probs(lh, la):
    grid = np.outer(poisson(lh), poisson(la))
    return np.array([np.tril(grid,-1).sum(), np.trace(grid), np.triu(grid,1).sum()])

class Model:
    def __init__(self):
        self.elo = defaultdict(lambda: 1500.)
        self.home = defaultdict(lambda: np.zeros(3))
        self.away = defaultdict(lambda: np.zeros(3))
        self.total = np.zeros(3)
    def predict(self, h, a):
        # Shrink venue goal rates towards league averages (five pseudo-matches).
        n, gh, ga = self.total
        mh, ma = (gh+10)/(n+8), (ga+8)/(n+8)
        hn, hf, hc = self.home[h]
        an, af, ac = self.away[a]
        h_attack = (hf + 5*mh)/(hn+5)
        a_def = (ac + 5*mh)/(an+5)
        a_attack = (af + 5*ma)/(an+5)
        h_def = (hc + 5*ma)/(hn+5)
        edge = np.clip((self.elo[h]-self.elo[a])/800, -0.6, 0.6)
        lh = float(np.clip((h_attack+a_def)/2 * math.exp(edge), .15, 5))
        la = float(np.clip((a_attack+h_def)/2 * math.exp(-edge), .15, 5))
        return probs(lh, la)
    def update(self, row):
        h,a,x,y = row.HomeTeam,row.AwayTeam,row.FTHG,row.FTAG
        self.home[h] += [1,x,y]
        self.away[a] += [1,y,x]
        self.total += [1,x,y]
        expected = 1/(1+10**((self.elo[a]-self.elo[h]-60)/400))
        actual = 1 if x>y else 0 if x<y else .5
        change = 20*(actual-expected)
        self.elo[h] += change
        self.elo[a] -= change

def score(p, actual):
    target = np.eye(3)[actual]
    return float(np.argmax(p)==actual), float(np.sum((p-target)**2)), float(-np.log(max(p[actual],1e-12)))

def run(d, book, weight, ev, warmup, league):
    model = Model()
    cols = odds_cols(d,book)
    records = []
    for date, day in d.groupby("Date",sort=True):
        # All fixtures on a date are predicted before any results that day.
        for _,r in day.iterrows():
            if model.total[0] < warmup:
                continue
            p = model.predict(r.HomeTeam,r.AwayTeam)
            actual = 0 if r.FTHG>r.FTAG else 2 if r.FTHG<r.FTAG else 1
            odds = odds_for(r,cols)
            rec = {"Date":date,"League":league,"Home":r.HomeTeam,"Away":r.AwayTeam,
                   "Actual":actual,"P_H":p[0],"P_D":p[1],"P_A":p[2]}
            acc,brier,ll = score(p,actual)
            rec.update(Model_accuracy=acc,Model_brier=brier,Model_logloss=ll)
            if odds is not None:
                m = market(odds)
                blend = (1-weight)*p + weight*m
                for name,pr in [("Market",m),("Blend",blend)]:
                    ac,br,lo = score(pr,actual)
                    rec.update({name+"_accuracy":ac,name+"_brier":br,name+"_logloss":lo})
                # Use the same blended probabilities for the simulated selection.
                edges = blend*odds-1
                pick = int(np.argmax(edges))
                rec.update({"Best_EV":float(edges[pick]),"Selection":"HDA"[pick],
                            "Price":float(odds[pick]),"Selected":bool(edges[pick]>=ev),
                            "Profit":float((odds[pick]-1 if pick==actual else -1) if edges[pick]>=ev else 0)})
            records.append(rec)
        for _,r in day.iterrows():
            model.update(r)
    return pd.DataFrame(records)

def metrics(d, names):
    rows=[]
    for name in names:
        cols=[name+"_accuracy",name+"_brier",name+"_logloss"]
        if not all(c in d for c in cols):
            continue
        s=d.dropna(subset=cols)
        if len(s):
            rows.append({"Method":name,"Matches":len(s),"Accuracy":s[cols[0]].mean(),
                         "Brier":s[cols[1]].mean(),"Log loss":s[cols[2]].mean()})
    return pd.DataFrame(rows)

def paired_ci(d, method, reps):
    a=d.dropna(subset=[method+"_logloss","Market_logloss"]).copy()
    if a.empty: return None
    a["diff"]=a[method+"_logloss"]-a["Market_logloss"]
    # Resample calendar months, keeping fixtures within each month together.
    groups=a.groupby(a.Date.dt.to_period("M")).agg(total=("diff","sum"),n=("diff","size"))
    if len(groups)<3: return None
    rng=np.random.default_rng(42)
    idx=rng.integers(0,len(groups),size=(reps,len(groups)))
    vals=groups.total.to_numpy()[idx].sum(axis=1)/groups.n.to_numpy()[idx].sum(axis=1)
    return float(a["diff"].mean()), *np.quantile(vals,[.025,.975])

st.sidebar.header("Historical data")
leagues=st.sidebar.multiselect("Leagues",list
CODES = {
    # England
    "Premier League": "E0",
    "Championship": "E1",
    "League One": "E2",
    "League Two": "E3",

    # Scotland
    "Scottish Premiership": "SC0",
    "Scottish Championship": "SC1",
    "Scottish League One": "SC2",
    "Scottish League Two": "SC3",

    # Spain
    "LaLiga": "SP1",
    "LaLiga 2": "SP2",

    # France
    "Ligue 1": "F1",
    "Ligue 2": "F2",

    # Portugal
    "Liga Portugal Betclic": "P1",

    # Other leagues
    "Bundesliga": "D1",
    "2. Bundesliga": "D2",
    "Serie A": "I1",
    "Serie B": "I2",
    "Eredivisie": "N1",
    "Belgian Pro League": "B1",
    "Turkish Super Lig": "T1",
    "Greek Super League": "G1"
}

leagues = st.sidebar.multiselect(
    "Leagues",
    options=list(CODES.keys()),
    default=["Premier League"]
)
,default=["Premier League"])
seasons=st.sidebar.multiselect("Seasons",["2223","2324","2425","2526","2627"],default=["2223","2324","2425","2526","2627"])
book=st.sidebar.selectbox("Bookmaker",["Bet365","Pinnacle"])
weight=st.sidebar.slider("Market weight",0.,1.,.5,.05)
ev=st.sidebar.slider("Minimum estimated EV (simulation)",0.,.30,.05,.01)
warmup=st.sidebar.number_input("Minimum prior matches per league",min_value=20,max_value=500,value=100,step=20)
reps=st.sidebar.selectbox("Bootstrap repetitions",[500,1000,2000],index=1)
st.caption("Fixed model: Elo-adjusted independent Poisson. Not an exact reproduction of V8. No parameter fitting on the test period.")
if st.button("Run V9 backtest"):
    if not leagues or not seasons:
        st.warning("Select at least one league and season.")
        st.stop()
    all_results=[]
    coverage=[]
    for league in leagues:
        frames=[]
        for season in sorted(seasons):
            try:
                d=clean(load(CODES[league],season))
                cols=odds_cols(d,book)
                valid=sum(odds_for(r,cols) is not None for _,r in d.iterrows())
                coverage.append({"League":league,"Season":season,"Matches":len(d),"Valid odds":valid,
                                 "Odds columns":"/".join(cols) if cols else "Missing"})
                d["Season"]=season
                frames.append(d)
            except Exception as exc:
                st.warning(f"{league} {season}: {exc}")
        if not frames: continue
        d=pd.concat(frames,ignore_index=True).drop_duplicates(["Date","HomeTeam","AwayTeam"]).sort_values("Date")
        # Reserve first 80% of distinct dates as historical warmup/development.
        dates=d.Date.drop_duplicates().sort_values().tolist()
        if len(dates)<10: continue
        start=dates[int(.8*len(dates))]
        result=run(d,book,weight,ev,int(warmup),league)
        if result.empty: continue
        result=result[result.Date>=start].copy()
        if not result.empty:
            season_map=d.set_index(["Date","HomeTeam","AwayTeam"])["Season"]
            result["Season"]=[season_map.get((r.Date,r.Home,r.Away),"") for _,r in result.iterrows()]
            all_results.append(result)
    st.session_state["v9_coverage"]=pd.DataFrame(coverage)
    st.session_state["v9_results"]=pd.concat(all_results,ignore_index=True) if all_results else pd.DataFrame()
    st.session_state["v9_settings"]=f"{', '.join(leagues)} | {book} | market weight {weight:.2f} | EV {ev:.2f}"
if "v9_results" in st.session_state:
    d=st.session_state["v9_results"]
    st.subheader("Data coverage")
    st.dataframe(st.session_state["v9_coverage"],use_container_width=True)
    st.caption(st.session_state["v9_settings"])
    if d.empty:
        st.info("No test matches available.")
    else:
        st.subheader("Final chronological test")
        st.write(f"{len(d)} matches | {d.Date.min().date()} to {d.Date.max().date()}")
        st.dataframe(metrics(d,["Model","Market","Blend"]),use_container_width=True)
        st.caption("Model uses all test matches; compare methods on the same odds-covered subset below.")
        paired=d.dropna(subset=["Market_logloss"]) if "Market_logloss" in d else d.iloc[:0]
        st.dataframe(metrics(paired,["Model","Market","Blend"]),use_container_width=True)
        st.subheader("Monthly walk-forward")
        if len(paired):
            monthly=[]
            for month,g in paired.groupby(paired.Date.dt.to_period("M")):
                monthly.append({"Month":str(month),"Matches":len(g),
                                "Model log loss":g.Model_logloss.mean(),
                                "Market log loss":g.Market_logloss.mean(),
                                "Blend log loss":g.Blend_logloss.mean()})
            st.dataframe(pd.DataFrame(monthly),use_container_width=True)
            st.subheader("Paired uncertainty")
            for method in ["Model","Blend"]:
                ci=paired_ci(paired,method,reps)
                if ci:
                    st.write(f"{method} minus market log loss: {ci[0]:.4f} (95% month-block bootstrap interval {ci[1]:.4f} to {ci[2]:.4f})")
            st.caption("Negative differences favor the model. Few months and dependence across months limit these intervals.")
            st.subheader("Calibration — all 1X2 outcomes")
            p=paired[["P_H","P_D","P_A"]].to_numpy().flatten()
            actual=(paired.Actual.to_numpy()[:,None]==np.arange(3)).astype(int).flatten()
            cal=pd.DataFrame({"Probability":p,"Outcome":actual})
            cal["Bin"]=pd.cut(cal.Probability,np.linspace(0,1,11),include_lowest=True)
            tab=cal.groupby("Bin",observed=True).agg(Predicted=("Probability","mean"),Observed=("Outcome","mean"),Count=("Outcome","size"))
            st.dataframe(tab,use_container_width=True)
            chart_data = tab[["Predicted", "Observed"]].copy()
            chart_data.index = chart_data.index.astype(str)
            st.line_chart(chart_data)
            st.subheader("Historical paper simulation")
            picks=paired[paired.Selected==True].sort_values("Date")
            profit=float(picks.Profit.sum())
            st.write(f"Selections: {len(picks)} | Net units: {profit:.2f}")
            if len(picks):
                st.write(f"Flat-stake ROI: {profit/len(picks):.1%}")
                curve=picks.groupby("Date").Profit.sum().cumsum()
                peak=curve.cummax().clip(lower=0)
                st.write(f"Maximum end-of-day drawdown: {(peak-curve).max():.2f} units")
                st.line_chart(curve)
        else:
            st.info("No valid bookmaker odds in the test period.")
        st.download_button("Download test results",d.to_csv(index=False),"v9_backtest.csv","text/csv")

st.divider()
st.subheader("Paper prediction tracker")
st.caption("Record predictions before kickoff. Export your CSV before leaving; session data is not permanent. No bets are placed.")
fields=["Recorded_at_UTC","Match_date","League","Home","Away","Selection","Probability","Decimal_odds","Result"]
if "paper" not in st.session_state:
    st.session_state.paper=pd.DataFrame(columns=fields)
upload=st.file_uploader("Restore paper tracker CSV",type="csv")
if upload is not None and st.button("Load tracker"):
    try:
        imported=pd.read_csv(upload)
        if not set(fields).issubset(imported.columns): raise ValueError("Missing tracker columns")
        st.session_state.paper=imported[fields].copy()
        st.success("Tracker loaded.")
    except Exception as exc:
        st.error(str(exc))
with st.form("paper_form"):
    date=st.date_input("Match date")
    league=st.selectbox("League",list(CODES))
    home=st.text_input("Home team")
    away=st.text_input("Away team")
    selection=st.selectbox("Predicted outcome",["H","D","A"])
    probability=st.number_input("Estimated probability",min_value=0.,max_value=1.,value=.5,step=.01)
    price=st.number_input("Observed decimal odds",min_value=1.01,max_value=1000.,value=2.,step=.01)
    submit=st.form_submit_button("Record paper prediction")
if submit:
    if not home.strip() or not away.strip() or home.strip().lower()==away.strip():
        st.error("Enter two different teams.")
    else:
        stamp=pd.Timestamp.now(tz="UTC").isoformat()
        row=dict(zip(fields,[stamp,str(date),league,home.strip(),away.strip(),selection,probability,price,""]))
        st.session_state.paper=pd.concat([st.session_state.paper,pd.DataFrame([row])],ignore_index=True)
        st.success("Recorded in this session. Export to keep it.")
if not st.session_state.paper.empty:
    st.caption("Enter actual result as H, D or A after the match. This is a manual tracker, not verified pre-match evidence.")
    edited=st.data_editor(st.session_state.paper,disabled=[c for c in fields if c!="Result"],key="paper_editor")
    st.session_state.paper=edited
    settled=edited[edited.Result.isin(["H","D","A"])].copy()
    if len(settled):
        prices=pd.to_numeric(settled.Decimal_odds,errors="coerce")
        valid=prices.notna() & (prices>1)
        profit=np.where(settled.Selection==settled.Result,prices-1,-1)
        if valid.any():
            st.write(f"Settled: {int(valid.sum())} | Paper net units: {np.asarray(profit)[valid.to_numpy()].sum():.2f}")
    st.download_button("Export paper tracker",edited.to_csv(index=False),"paper_tracker.csv","text/csv")
