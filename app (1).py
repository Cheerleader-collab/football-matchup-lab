import streamlit as st
import pandas as pd
import numpy as np
import math

st.set_page_config(page_title='Football Matchup Lab V7', layout='wide')
st.title('⚽ Football Matchup Lab V7')
st.caption('Research only • pre-match probabilities • no live betting')
CODES = {'Premier League':'E0','La Liga':'SP1','Bundesliga':'D1','Serie A':'I1','Ligue 1':'F1'}

@st.cache_data(ttl=3600)
def fetch(code, season):
    return pd.read_csv(f'https://www.football-data.co.uk/mmz4281/{season}/{code}.csv', encoding='latin1')

st.sidebar.header('Data source')
source = st.sidebar.radio('Choose data source', ['Football-Data','Automatic GitHub','Manual CSV'])
if source == 'Football-Data':
    league = st.sidebar.selectbox('League', list(CODES))
    seasons = st.sidebar.multiselect('Seasons', ['2627','2526','2425','2324','2223','2122'], default=['2627','2526','2425'])
    frames = []
    for season in seasons:
        try:
            f = fetch(CODES[league], season).copy(); f['Season'] = season; frames.append(f)
        except Exception as exc: st.warning(f'{season}: {exc}')
    if not frames: st.stop()
    df = pd.concat(frames, ignore_index=True)
elif source == 'Automatic GitHub':
    try:
        from data_loader import LEAGUES, load_results
        league = st.sidebar.selectbox('League', list(LEAGUES))
        df = load_results(league).copy()
    except Exception as exc: st.error(str(exc)); st.stop()
else:
    file = st.file_uploader('Historical CSV (one league only)', type='csv')
    if file is None: st.stop()
    try:
        try: df = pd.read_csv(file, encoding='utf-8-sig')
        except UnicodeDecodeError:
            file.seek(0); df = pd.read_csv(file, encoding='latin1')
    except Exception as exc: st.error(str(exc)); st.stop()

required = ['Date','HomeTeam','AwayTeam','FTHG','FTAG']
if not set(required).issubset(df.columns):
    st.error('Missing columns: ' + ', '.join(sorted(set(required)-set(df.columns)))); st.stop()
df = df.copy()
df['Date'] = pd.to_datetime(df.Date, dayfirst=True, errors='coerce', format='mixed').dt.normalize()
for c in ['FTHG','FTAG']:
    df[c] = pd.to_numeric(df[c], errors='coerce')
df = df.dropna(subset=required)
df = df[(df.FTHG >= 0) & (df.FTAG >= 0) & (df.FTHG % 1 == 0) & (df.FTAG % 1 == 0)]
df = df[df.HomeTeam != df.AwayTeam].drop_duplicates(['Date','HomeTeam','AwayTeam']).sort_values('Date').reset_index(drop=True)
cutoff = st.sidebar.date_input('Research cutoff (exclusive)', value=pd.Timestamp.today().date())
df = df[df.Date < pd.Timestamp(cutoff)].reset_index(drop=True)
if len(df) < 100: st.warning('At least 100 completed matches are required.'); st.stop()
st.write(f'Completed matches: {len(df)}')
book = st.sidebar.selectbox('Historical bookmaker', ['Bet365','Pinnacle'])
cols = ['B365H','B365D','B365A'] if book == 'Bet365' else ['PSH','PSD','PSA']
# Only standard odds columns; never silently substitute closing prices.
for c in cols:
    df[c] = pd.to_numeric(df[c], errors='coerce') if c in df else np.nan

def market(row):
    o = np.array([row[c] for c in cols], dtype=float)
    if not np.all(np.isfinite(o)) or np.any(o <= 1): return None, None
    q = 1/o
    return q/q.sum(), o

# Each day is predicted before any results from that day are incorporated.
# Elo updates and goal statistics are computed from past matches only.
def snapshots(data):
    elo = {}; played = {}; hist = {}; league_h = 1.45; league_a = 1.15
    total_h = 0.; total_a = 0.; n = 0; out = []
    for date, day in data.groupby('Date', sort=True):
        updates = []
        for idx, r in day.iterrows():
            h,a = r.HomeTeam,r.AwayTeam
            eh,ea = elo.get(h,1500.),elo.get(a,1500.)
            # Per-team venue goal records: scored and conceded, shrunk to league average.
            mh = (total_h+30*1.45)/(n+30); ma = (total_a+30*1.15)/(n+30)
            def rate(team, venue, gf, ga):
                rec = hist.get((team,venue), [])
                return (sum(x[0] for x in rec)+10*gf)/(len(rec)+10), (sum(x[1] for x in rec)+10*ga)/(len(rec)+10)
            hf,hc = rate(h,'H',mh,ma); af,ac = rate(a,'A',ma,mh)
            # Combine venue attack and opponent defence; Elo adjusts relative strength.
            diff = max(-400.,min(400.,eh-ea))
            lh = max(.15,min(4.5, math.sqrt(hf*ac)*math.exp(diff/900)))
            la = max(.15,min(4.5, math.sqrt(af*hc)*math.exp(-diff/900)))
            mp, odds = market(r)
            out.append((idx,lh,la,mp,odds))
            expected = 1/(1+10**(-(eh-ea+65)/400))
            actual = 1. if r.FTHG>r.FTAG else 0. if r.FTHG<r.FTAG else .5
            delta = 20*(actual-expected)
            updates.append((h,a,delta,float(r.FTHG),float(r.FTAG)))
        for h,a,d,x,y in updates:
            elo[h] = elo.get(h,1500.)+d; elo[a] = elo.get(a,1500.)-d
            hist.setdefault((h,'H'),[]).append((x,y)); hist.setdefault((a,'A'),[]).append((y,x))
            total_h += x; total_a += y; n += 1
    return out

def probs(lh, la, rho):
    k = np.arange(18)
    ph = np.array([math.exp(-lh)*lh**int(i)/math.factorial(int(i)) for i in k])
    pa = np.array([math.exp(-la)*la**int(i)/math.factorial(int(i)) for i in k])
    g = np.outer(ph,pa)
    # Dixon–Coles low-score adjustment; clip rho to keep all cells positive.
    rho = max(-.95/max(lh,la), min(rho,.95/max(lh*la,1.)))
    g[0,0] *= 1-lh*la*rho; g[0,1] *= 1+lh*rho
    g[1,0] *= 1+la*rho; g[1,1] *= 1-rho
    g /= g.sum()
    return np.array([np.tril(g,-1).sum(),np.trace(g),np.triu(g,1).sum()]), g

def outcome(r): return 0 if r.FTHG>r.FTAG else 2 if r.FTHG<r.FTAG else 1

def metrics(ps, ys):
    p=np.array(ps); y=np.array(ys); one=np.eye(3)[y]
    return {'Accuracy':float((p.argmax(axis=1)==y).mean()), 'Brier':float(((p-one)**2).sum(axis=1).mean()), 'Log loss':float(-np.log(np.clip(p[np.arange(len(y)),y],1e-12,1)).mean())}

def temp(p,t):
    q=np.maximum(p,1e-12)**(1/t); return q/q.sum()

st.subheader('V7 historical backtest')
st.write('Elo + venue goal rates + Dixon–Coles low-score correction. Market-independent and blended predictions are evaluated separately.')
weight = st.slider('Market weight for blended comparison', 0., 1., .5, .05)
threshold = st.slider('Minimum estimated EV (simulation only)', 0., .30, .05, .01)
st.caption('Chronological 60/20/20 split by date. Parameters selected on validation only. Earlier test-day results may update ratings on subsequent days (walk-forward).')
if st.button('Run V7 backtest', type='primary'):
    with st.spinner('Building historical ratings and validating parameters...'):
        dates = df.Date.drop_duplicates().tolist()
        if len(dates)<15: st.error('Not enough distinct match dates.'); st.stop()
        t1,t2=dates[int(len(dates)*.6)],dates[int(len(dates)*.8)]
        snaps=snapshots(df)
        val=[s for s in snaps if t1<=df.iloc[s[0]].Date<t2]
        test=[s for s in snaps if df.iloc[s[0]].Date>=t2]
        best=None
        for rho in [-.15,-.1,-.05,0.,.05]:
            raw=[probs(s[1],s[2],rho)[0] for s in val]
            ys=[outcome(df.iloc[s[0]]) for s in val]
            for temperature in [.8,1.,1.2,1.5]:
                pp=[temp(p,temperature) for p in raw]
                loss=metrics(pp,ys)['Log loss']
                if best is None or loss<best[0]: best=(loss,rho,temperature)
        loss,rho,temperature=best
        st.write(f'Training: {(df.Date<t1).sum()} | Validation: {len(val)} | Test: {len(test)}')
        st.write(f'Validation-selected rho: {rho:.2f} | Temperature: {temperature:.2f} | Validation log loss: {loss:.4f}')
        st.caption('Training period initializes ratings; ratings continue updating with earlier results. Parameters are frozen for testing. V3–V6 are not reproduced here; compare saved versions on the same dates.')
        rows=[]; rawps=[]; modelps=[]; ys=[]; mp_list=[]; match_model=[]; blendps=[]; match_y=[]; bets=[]
        for s in test:
            idx,lh,la,mp,odds=s; r=df.iloc[idx]; y=outcome(r)
            raw,_=probs(lh,la,rho); p=temp(raw,temperature)
            rawps.append(raw); modelps.append(p); ys.append(y)
            if mp is not None:
                blend=(1-weight)*p+weight*mp
                mp_list.append(mp); match_model.append(p); blendps.append(blend); match_y.append(y)
                ev=blend*odds-1; pick=int(ev.argmax())
                if ev[pick]>=threshold: bets.append(1.*odds[pick]-1 if pick==y else -1.)
            else: blend=None
            rows.append({'Date':r.Date,'Home':r.HomeTeam,'Away':r.AwayTeam,'Score':f'{int(r.FTHG)}-{int(r.FTAG)}','Actual':['H','D','A'][y], 'P_H':p[0],'P_D':p[1],'P_A':p[2], 'Market_H':mp[0] if mp is not None else np.nan,'Market_D':mp[1] if mp is not None else np.nan,'Market_A':mp[2] if mp is not None else np.nan})
        st.subheader('Final test — market-independent')
        st.dataframe(pd.DataFrame([{'Method':'Raw DC',**metrics(rawps,ys)},{'Method':'V7 calibrated',**metrics(modelps,ys)}]),hide_index=True)
        st.subheader(f'V7 vs {book} — identical odds matches')
        st.write(f'Valid odds: {len(match_y)} / {len(test)}')
        if match_y:
            st.dataframe(pd.DataFrame([{'Method':'V7 independent',**metrics(match_model,match_y)},{'Method':book,**metrics(mp_list,match_y)},{'Method':'V7 blended',**metrics(blendps,match_y)}]),hide_index=True)
            st.subheader('Historical simulation — blended probabilities')
            st.write(f'Selections: {len(bets)}')
            if bets:
                equity=np.r_[0,np.cumsum(bets)]; dd=np.maximum.accumulate(equity)-equity
                st.write(f'Net units: {sum(bets):.2f} | ROI: {sum(bets)/len(bets):.1%} | Max drawdown: {dd.max():.2f}')
                st.line_chart(pd.DataFrame({'Cumulative units':equity}))
            else: st.write('No selections; ROI unavailable.')
        else: st.info('No valid odds in test period.')
        st.caption('Lower Brier and log loss are better. Odds timing is unverified; market blending is not independent evidence of value. Simulations exclude costs and do not establish profitability.')
        st.download_button('Download test results',pd.DataFrame(rows).to_csv(index=False).encode(), 'v7_test_results.csv','text/csv')
