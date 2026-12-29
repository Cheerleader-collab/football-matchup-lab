import math
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title='Football Matchup Lab V8', layout='wide')
st.title('⚽ Football Matchup Lab V8')
st.caption('Research only • historical simulation, not live betting • prices and timing must be verified')
CODES = {'Premier League':'E0','La Liga':'SP1','Bundesliga':'D1','Serie A':'I1','Ligue 1':'F1'}
SEASONS = ['2627','2526','2425','2324','2223','2122','2021','1920']
BOOKS = {'Bet365':('B365H','B365D','B365A'), 'Pinnacle':('PSH','PSD','PSA')}
CLOSE = {'Bet365':('B365CH','B365CD','B365CA'), 'Pinnacle':('PSCH','PSCD','PSCA')}

@st.cache_data(ttl=3600)
def fetch(code, season):
    return pd.read_csv(f'https://www.football-data.co.uk/mmz4281/{season}/{code}.csv', encoding='latin1')

st.sidebar.header('Research settings')
source = st.sidebar.radio('Data source', ['Football-Data','Automatic GitHub','Manual CSV'])
book = st.sidebar.selectbox('Historical bookmaker', list(BOOKS))
price_type = st.sidebar.selectbox('Odds columns', ['Standard','Closing'])
cols = BOOKS[book] if price_type == 'Standard' else CLOSE[book]
weight = st.sidebar.slider('Market weight', 0., 1., .5, .05)
threshold = st.sidebar.slider('Minimum estimated EV (simulation only)', 0., .30, .05, .01)
cutoff = st.sidebar.date_input('Cutoff (exclusive)', value=pd.Timestamp.today().date())
reps = st.sidebar.selectbox('Bootstrap repetitions', [500,1000,2000], index=1)
frames = []
if source == 'Football-Data':
    leagues = st.sidebar.multiselect('Leagues', list(CODES), default=['Premier League'])
    seasons = st.sidebar.multiselect('Seasons', SEASONS, default=['2627','2526','2425','2324','2223'])
    if not leagues or not seasons: st.info('Select at least one league and season.'); st.stop()
    for league in leagues:
        for season in seasons:
            try:
                f=fetch(CODES[league],season).copy(); f['League']=league; f['Season']=season; frames.append(f)
            except Exception as exc: st.warning(f'{league} {season}: {exc}')
elif source == 'Automatic GitHub':
    try:
        from data_loader import LEAGUES, load_results
        league=st.sidebar.selectbox('League',list(LEAGUES))
        f=load_results(league).copy(); f['League']=league
        if 'Season' not in f: f['Season']='Unknown'
        frames.append(f)
    except Exception as exc: st.error(str(exc)); st.stop()
else:
    file=st.file_uploader('CSV (one league; optional Season column)',type='csv')
    if file is None: st.stop()
    try:
        try: f=pd.read_csv(file,encoding='utf-8-sig')
        except UnicodeDecodeError: file.seek(0); f=pd.read_csv(file,encoding='latin1')
        f['League']='Uploaded league'
        if 'Season' not in f: f['Season']='Unknown'
        frames.append(f)
    except Exception as exc: st.error(str(exc)); st.stop()
if not frames: st.error('No data loaded.'); st.stop()
df=pd.concat(frames,ignore_index=True)
required=['Date','HomeTeam','AwayTeam','FTHG','FTAG','League','Season']
if not set(required).issubset(df.columns): st.error('Missing columns: '+', '.join(sorted(set(required)-set(df.columns)))); st.stop()
df['Date']=pd.to_datetime(df.Date,dayfirst=True,errors='coerce',format='mixed').dt.normalize()
for c in ['FTHG','FTAG']+list(cols):
    df[c]=pd.to_numeric(df[c],errors='coerce') if c in df else np.nan
df=df.dropna(subset=required)
df=df[(df.FTHG>=0)&(df.FTAG>=0)&(df.FTHG%1==0)&(df.FTAG%1==0)&(df.HomeTeam!=df.AwayTeam)&(df.Date<pd.Timestamp(cutoff))]
df=df.drop_duplicates(['League','Date','HomeTeam','AwayTeam']).sort_values(['League','Date']).reset_index(drop=True)
if df.empty: st.warning('No completed matches.'); st.stop()
df['Season']=df.Season.astype(str)

def valid_odds(row):
    o=row[list(cols)].to_numpy(dtype=float)
    if not np.all(np.isfinite(o)) or np.any(o<=1): return None,None
    q=1/o
    return q/q.sum(),o

def outcome(row): return 0 if row.FTHG>row.FTAG else 2 if row.FTHG<row.FTAG else 1

def dc(lh,la,rho):
    k=range(18)
    h=np.array([math.exp(-lh)*lh**i/math.factorial(i) for i in k])
    a=np.array([math.exp(-la)*la**i/math.factorial(i) for i in k])
    g=np.outer(h,a)
    rho=max(-.95/max(lh,la),min(rho,.95/max(lh*la,1.)))
    g[0,0]*=1-lh*la*rho; g[0,1]*=1+lh*rho
    g[1,0]*=1+la*rho; g[1,1]*=1-rho
    p=np.array([np.tril(g,-1).sum(),np.trace(g),np.triu(g,1).sum()])
    return p/p.sum()

def temperature(p,t):
    q=np.maximum(p,1e-12)**(1/t); return q/q.sum()

def snapshots(data):
    elo={}; hist={}; total_h=total_a=0.; n=0; out=[]
    for date,day in data.groupby('Date',sort=True):
        updates=[]
        for idx,r in day.iterrows():
            h,a=r.HomeTeam,r.AwayTeam; eh=elo.get(h,1500.); ea=elo.get(a,1500.)
            mh=(total_h+30*1.45)/(n+30); ma=(total_a+30*1.15)/(n+30)
            def rate(team,venue,gf,ga):
                rec=hist.get((team,venue),(0,0.,0.))
                return (rec[1]+10*gf)/(rec[0]+10),(rec[2]+10*ga)/(rec[0]+10)
            hf,hc=rate(h,'H',mh,ma); af,ac=rate(a,'A',ma,mh)
            diff=max(-400.,min(400.,eh-ea))
            lh=max(.15,min(4.5,math.sqrt(hf*ac)*math.exp(diff/900)))
            la=max(.15,min(4.5,math.sqrt(af*hc)*math.exp(-diff/900)))
            out.append((idx,lh,la))
            expected=1/(1+10**(-(eh-ea+65)/400)); actual=1. if r.FTHG>r.FTAG else 0. if r.FTHG<r.FTAG else .5
            updates.append((h,a,20*(actual-expected),float(r.FTHG),float(r.FTAG)))
        for h,a,d,x,y in updates:
            elo[h]=elo.get(h,1500.)+d; elo[a]=elo.get(a,1500.)-d
            for key,gf,ga in [((h,'H'),x,y),((a,'A'),y,x)]:
                count,sf,sa=hist.get(key,(0,0.,0.)); hist[key]=(count+1,sf+gf,sa+ga)
            total_h+=x; total_a+=y; n+=1
    return out

def score(p,y):
    p=np.asarray(p); y=np.asarray(y,dtype=int); one=np.eye(3)[y]
    return {'Accuracy':float((p.argmax(axis=1)==y).mean()),'Brier':float(((p-one)**2).sum(axis=1).mean()),'Log loss':float(-np.log(np.clip(p[np.arange(len(y)),y],1e-12,1)).mean())}

def interval(values, dates, repetitions):
    # Resample whole match days, preserving within-day dependence. Descriptive, not a guarantee.
    x=pd.DataFrame({'v':values,'date':dates}).groupby('date').v.agg(['sum','count'])
    if len(x)<5: return (np.nan,np.nan)
    sums=x['sum'].to_numpy(); counts=x['count'].to_numpy(); rng=np.random.default_rng(42)
    means=[]
    for _ in range(repetitions):
        ix=rng.integers(0,len(x),len(x)); means.append(sums[ix].sum()/counts[ix].sum())
    return tuple(np.quantile(means,[.025,.975]))

st.subheader('Data coverage')
coverage=[]
for (league,season),g in df.groupby(['League','Season']):
    o=g[list(cols)].to_numpy(dtype=float); ok=np.isfinite(o).all(axis=1)&(o>1).all(axis=1)
    coverage.append({'League':league,'Season':season,'Matches':len(g),'Valid odds':int(ok.sum()),'First date':g.Date.min(),'Last date':g.Date.max()})
st.dataframe(pd.DataFrame(coverage),hide_index=True)
st.caption(f'Using {book} {price_type.lower()} columns: {", ".join(cols)}. No automatic substitution. Historical prices may not have been available at decision time.')
st.subheader('Walk-forward evaluation')
st.write('Each league is evaluated separately. First 60% of match dates initializes ratings; next 20% selects parameters; last 20% is evaluated with parameters frozen. Ratings update only after each match day. Previously viewed periods are not fresh holdouts.')
st.caption('Fixed market weight and EV threshold are research settings, not optimized on the test set. Confidence intervals resample match days independently; they do not capture all serial dependence or selection bias.')
if st.button('Run V8 backtest',type='primary'):
    allrows=[]; summaries=[]; splits=[]
    progress=st.progress(0.)
    groups=list(df.groupby('League',sort=True))
    for n,(league,g) in enumerate(groups):
        g=g.sort_values('Date').reset_index(drop=True)
        dates=g.Date.drop_duplicates().tolist()
        if len(g)<100 or len(dates)<15:
            st.warning(f'{league}: insufficient data (need 100 matches and 15 dates).'); progress.progress((n+1)/len(groups)); continue
        t1,t2=dates[int(len(dates)*.6)],dates[int(len(dates)*.8)]
        snaps=snapshots(g)
        val=[s for s in snaps if t1<=g.iloc[s[0]].Date<t2]; test=[s for s in snaps if g.iloc[s[0]].Date>=t2]
        if not val or not test: st.warning(f'{league}: empty validation or test.'); continue
        vy=[outcome(g.iloc[s[0]]) for s in val]; best=None
        for rho in [-.15,-.1,-.05,0.,.05]:
            raw=[dc(s[1],s[2],rho) for s in val]
            for t in [.8,1.,1.2,1.5]:
                loss=score([temperature(p,t) for p in raw],vy)['Log loss']
                if best is None or loss<best[0]: best=(loss,rho,t)
        loss,rho,t=best
        # League outcome baseline estimated only from training period, with smoothing.
        train=g[g.Date<t1]; counts=np.bincount([outcome(r) for _,r in train.iterrows()],minlength=3)+1
        baseline=counts/counts.sum()
        splits.append({'League':league,'Train':len(train),'Validation':len(val),'Test':len(test),'Test start':t2,'Rho':rho,'Temperature':t,'Validation log loss':loss})
        for idx,lh,la in test:
            r=g.iloc[idx]; y=outcome(r); raw=dc(lh,la,rho); p=temperature(raw,t); mp,odds=valid_odds(r)
            blend=(1-weight)*p+weight*mp if mp is not None else None
            pick=None; profit=0.; ev=None
            if blend is not None:
                evs=blend*odds-1; j=int(evs.argmax()); ev=float(evs[j])
                if ev>=threshold: pick=j; profit=float(odds[j]-1 if j==y else -1.)
            row={'League':league,'Season':r.Season,'Date':r.Date,'Home':r.HomeTeam,'Away':r.AwayTeam,'Score':f'{int(r.FTHG)}-{int(r.FTAG)}','Actual':y,'Valid odds':mp is not None,'Selected':pick is not None,'Pick':pick,'Estimated EV':ev,'Profit':profit if pick is not None else np.nan}
            for name,arr in [('Raw',raw),('Model',p),('Market',mp),('Blend',blend),('Baseline',baseline)]:
                for j,label in enumerate(['H','D','A']): row[f'{name}_{label}']=float(arr[j]) if arr is not None else np.nan
            allrows.append(row)
        progress.progress((n+1)/len(groups))
    if not allrows: st.warning('No eligible leagues.'); st.stop()
    result=pd.DataFrame(allrows)
    st.subheader('Split and validation settings'); st.dataframe(pd.DataFrame(splits),hide_index=True)
    st.subheader('Final test — probability scores')
    def report(g,label):
        rows=[]
        for subset,sub in [('All test',g),('Odds matched',g[g['Valid odds']])]:
            if sub.empty: continue
            for name in (['Raw','Model','Baseline'] if subset=='All test' else ['Raw','Model','Market','Blend','Baseline']):
                p=sub[[f'{name}_{c}' for c in ['H','D','A']]].to_numpy(); y=sub.Actual.to_numpy(dtype=int)
                rows.append({'Group':label,'Subset':subset,'Method':name,'Matches':len(sub),**score(p,y)})
        return rows
    for league,g in result.groupby('League'): summaries+=report(g,league)
    summaries+=report(result,'All leagues (pooled)')
    st.dataframe(pd.DataFrame(summaries),hide_index=True)
    st.caption('Brier is the sum of three squared probability errors; lower Brier and log loss are better. Raw uses the validation-selected rho without temperature scaling.')
    st.subheader('Model vs market — paired uncertainty')
    matched=result[result['Valid odds']].copy(); ci=[]
    for league,g in list(matched.groupby('League'))+[('All leagues (pooled)',matched)]:
        if g.empty: continue
        y=g.Actual.to_numpy(dtype=int); one=np.eye(3)[y]
        for name in ['Model','Blend']:
            p=g[[f'{name}_{c}' for c in ['H','D','A']]].to_numpy(); m=g[['Market_H','Market_D','Market_A']].to_numpy()
            for metric,diff in [('Brier',((p-one)**2).sum(axis=1)-((m-one)**2).sum(axis=1)),('Log loss',-np.log(np.clip(p[np.arange(len(y)),y],1e-12,1))+np.log(np.clip(m[np.arange(len(y)),y],1e-12,1)))]:
                lo,hi=interval(diff,g.Date.to_numpy(),reps)
                ci.append({'League':league,'Method minus market':name,'Metric':metric,'Mean difference':diff.mean(),'95% low':lo,'95% high':hi})
    if ci: st.dataframe(pd.DataFrame(ci),hide_index=True)
    else: st.info('No comparable odds.')
    st.caption('Negative differences favor the model. Intervals are approximate and exploratory; pooled days are resampled together.')
    st.subheader('Historical simulation — flat one unit, at most one selection per match')
    def sim(g,label):
        bets=g[g.Selected].sort_values('Date'); n=len(bets)
        if not n: return {'Group':label,'Selections':0,'Net units':0.,'ROI':np.nan,'Max drawdown':0.}
        daily=bets.groupby('Date').Profit.sum().sort_index(); eq=np.r_[0.,daily.cumsum().to_numpy()]
        return {'Group':label,'Selections':n,'Net units':bets.Profit.sum(),'ROI':bets.Profit.mean(),'Max drawdown':float((np.maximum.accumulate(eq)-eq).max())}
    sims=[sim(g,league) for league,g in result.groupby('League')]+[sim(result,'All leagues')]
    st.dataframe(pd.DataFrame(sims),hide_index=True)
    daily=result[result.Selected].groupby('Date').Profit.sum().sort_index()
    if len(daily): st.line_chart(daily.cumsum().rename('Cumulative units'))
    st.caption('Drawdown uses end-of-day totals. No costs, limits or price slippage included. Simulation is not evidence of future profitability.')
    st.subheader('Season breakdown')
    seasonrows=[]
    for (league,season),g in result.groupby(['League','Season']):
        seasonrows.extend(report(g,f'{league} / {season}'))
    st.dataframe(pd.DataFrame(seasonrows),hide_index=True)
    st.download_button('Download V8 test predictions',result.to_csv(index=False).encode('utf-8'),'v8_test_predictions.csv','text/csv')
    st.download_button('Download V8 score summary',pd.DataFrame(summaries).to_csv(index=False).encode('utf-8'),'v8_scores.csv','text/csv')
    st.warning('Do not tune against these test results. Reserve future, genuinely unseen matches for confirmation. Historical odds timing is unverified.')
