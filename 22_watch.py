"""Watch list: compares each new reading with how that measure normally moves. Trip points are the level passed only
2% of the time in its own history (about one week a year). Says what is unusual, never why."""
import importlib.util,pandas as pd,numpy as np,json,pathlib,datetime as dt,warnings; warnings.filterwarnings('ignore')
H=pathlib.Path(__file__).parent; D=H/'data'; RARE=.98
s=importlib.util.spec_from_file_location('m',H/'04_model.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def rule(x,since='2019'):                       # x: signed moves; trip point from |moves| before the latest one
    h=x[since:].iloc[:-1].abs(); return float(h.quantile(RARE))
def build():
    C=m.eia('cushing.xls')/1000; g=lambda k:m.eia(f'EMM_EPMR_PTE_{k}_DPG.xls'); gap=(100*(g('YORD')-g('NUS'))).dropna(); mg=(m.eia('WGTSTP21.xls')/1000)
    R=pd.read_csv(D/'cushing_radar_band.csv',index_col=0,parse_dates=True).dropna(); S=json.load(open(H/'app/sites.json')); h=pd.read_csv(D/'heat_whiting.csv'); h=h[h.cloud<.3].groupby('date').hot.mean(); h.index=pd.to_datetime(h.index)
    o=[]; hist={}; day=C.reindex(pd.date_range(C.index[0],C.index[-1])).interpolate()
    def add(id,name,date,val,trip,text,unusual=None): o.append(dict(id=id,name=name,date=str(pd.Timestamp(date).date()),value=round(float(val),1),trip=None if trip is None else round(float(trip),1),unusual=bool(abs(val)>=trip) if unusual is None else bool(unusual),text=text))
    sg=lambda v,n=1:(lambda z:z if not float(z) else ('+' if v>0 else '−')+z)(f'{abs(v):.{n}f}')
    # official and radar use 2022 onward: 2020-21 swings were extreme and would hide normal surprises
    d=C.diff().dropna(); t=rule(d,'2022'); hist['official']=(d.abs()>=t); add('official','Cushing official stocks, weekly change',d.index[-1],d.iloc[-1],t,f'{sg(d.iloc[-1],2)}M barrels. Unusual at {t:.1f}M or more')
    d=R.est.diff().dropna(); d=d[np.diff(R.index).astype('timedelta64[D]').astype(int)<=14]; t=rule(d,'2022'); hist['radar']=(d.abs()>=t); add('radar','Cushing radar estimate, change between passes',d.index[-1],d.iloc[-1],t,f'{sg(d.iloc[-1])}M barrels. Unusual at {t:.1f}M or more')
    x=R.iloc[-1]; ref=day.asof(R.index[-1]); miss=x.est-ref; e=(R.est-day.reindex(R.index)).dropna(); hist['match']=(e.abs()>R.half.reindex(e.index)); add('match','Official Cushing figure against radar’s likely range',R.index[-1],miss,x.half,f'Official {ref:.1f}M, radar {x.est-x.half:.1f}M to {x.est+x.half:.1f}M',abs(miss)>x.half)
    for q in S:
        if q['grade']=='weak' or q['id']=='cushing': continue
        r=pd.Series({pd.Timestamp(a):b for a,b in q['radar']}); d=(r-r.shift().rolling(4).median()).dropna(); t=rule(d); hist['site '+q['id']]=(d.abs()>=t); add('site_'+q['id'],q['name']+', how full',d.index[-1],d.iloc[-1],t,f'{sg(d.iloc[-1],0)} points against its last four readings. Unusual at {t:.0f} or more')
    d=gap.diff().dropna(); t=rule(d); hist['chicago']=(d.abs()>=t); add('chicago','Chicago gas gap to the U.S., weekly change',d.index[-1],d.iloc[-1],t,f'{sg(d.iloc[-1],0)}¢. Unusual at {t:.0f}¢ or more')
    d=mg.diff().dropna(); t=rule(d); hist['mwgas']=(d.abs()>=t); add('mwgas','Midwest gasoline stocks, weekly change',d.index[-1],d.iloc[-1],t,f'{sg(d.iloc[-1])}M barrels. Unusual at {t:.1f}M or more')
    t=float(h.iloc[:-1].quantile(RARE)); hist['heat']=(h>=t); add('heat','Whiting refinery heat, hot spots',h.index[-1],h.iloc[-1],t,f'{h.iloc[-1]:.0f} on the last clear pass. Unusual at {t:.0f} or more',h.iloc[-1]>=t)
    now=pd.Timestamp(dt.datetime.now(dt.timezone.utc).date()); old=[]
    for n,a,mx in (('Official Cushing stocks',C.index[-1],13),('Cushing radar',R.index[-1],16),('Whiting heat',h.index[-1],45)):
        if (now-a).days>mx: old.append(f'{n}: last reading is {(now-a).days} days old')
    return o,old,hist,now
if __name__=='__main__':
    o,old,hist,now=build(); F=H/'app/watch.json'; prev=json.load(open(F)) if F.exists() else {'checks':[]}; seen={(c['id'],c['date']) for c in prev['checks']}
    if prev.get('run')==str(now.date()): seen={tuple(x) for x in prev.get('seen',[])}
    for c in o: c['new']=(c['id'],c['date']) not in seen
    wk=pd.concat([v[v].rename(k) for k,v in hist.items()]).sort_index()['2023':] if hist else []; W=wk.index.to_period('W').nunique(); T=int((now-pd.Timestamp('2023-01-01')).days/7)
    json.dump(dict(run=str(now.date()),checks=o,stale=old,weeks=T,weeks_with_flag=int(W),seen=[list(x) for x in seen]),open(F,'w'),ensure_ascii=False)
    print('WATCH LIST, put this in the Thursday note:'); u=[c for c in o if c['unusual']]
    for c in u: print('  UNUSUAL',('(new)' if c['new'] else '(already reported)'),c['name'],c['date'],c['text'])
    if not u: print('  Nothing unusual in',len(o),'checks')
    for x in old: print('  OLD DATA',x)
    print(f'Replay since 2023: at least one flag in {W} of {T} weeks')
    import sys
    if 'detail' in sys.argv:
        for c in o: print(c)
        for k,v in hist.items(): print(k,[str(i.date()) for i in v[v].index if i>=pd.Timestamp('2022-06-01')])
