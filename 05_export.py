"""Turn results into the small files the dashboard reads."""
import importlib.util,pandas as pd,numpy as np,json,pathlib,glob
from pyproj import Transformer
from PIL import Image
H=pathlib.Path(__file__).parent; D=H/'data'; O=H/'out'; O.mkdir(exist_ok=True)
s=importlib.util.spec_from_file_location('m',H/'04_model.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def code(n): return dict(label=n,value=(H/n).read_text(),type='code',lang='python')
def dump(n,rows,files):
    def cl(v):
        if isinstance(v,(float,np.floating)): return None if not np.isfinite(v) else round(float(v),4)
        return v.item() if isinstance(v,np.generic) else v
    json.dump(dict(rows=[{k:cl(v) for k,v in r.items()} for r in rows],meta=[code(f) for f in files]),open(O/n,'w'),allow_nan=False)
E=m.eia('cushing.xls')/1000; W=m.eia('wti.xls')
S=pd.read_csv(D/'cushing_series.csv',index_col=0,parse_dates=True); v=S.dropna(subset=['est','truth'])
last=pd.Series([E[E.index<=t-pd.Timedelta(days=5)].iloc[-1] for t in v.index],v.index)
def met(x): 
    q=x.est-x.truth; return dict(n=len(x),corr=x.est.corr(x.truth),mae=q.abs().mean(),bias=q.mean(),persist=(last[x.index]-x.truth).abs().mean())
A,B,LO=met(v),met(v[v.index>='2023']),met(v[(v.index>='2023')&(v.sunel<45)]); HI=met(v[(v.index>='2023')&(v.sunel>=45)]); print(A,B,LO,HI,sep='\n')
wk=E[E.index>='2019-01-01']; dump('cushing_official.json',[dict(date=str(i.date()),mmbbl=x) for i,x in wk.items()],['04_model.py'])
dump('cushing_satellite.json',[dict(date=str(i.date()),satellite=r.est,official=r.truth,error=r.est-r.truth,tanks_read=int(r.n),sun=r.sunel) for i,r in S.dropna(subset=['est']).iterrows()],['03_measure.py','04_model.py'])
# --- Whiting/Hammond: keep only tanks whose roof visibly moves
T,P,cap,f,el=m.fills('whiting',0); Q=P[el<45]; ac=Q.apply(lambda x:x.dropna().autocorr(1)); keep=[k for k in P if ac[k]>.3 and Q[k].std()>.1 and P[k].notna().sum()>100]
w=P[keep]; ok=w.notna().sum(axis=1)>=len(keep)-2; w=w[ok]; ff=(w*cap[keep]).sum(axis=1)/(w.notna()*cap[keep]).sum(axis=1); print('whiting keep',len(keep),cap[keep].sum(),'of',cap.sum(),len(T[T.diam>=40]),len(ff),ff.index[-1]); print(T.loc[keep,['diam','lat','lon']])
dump('whiting_satellite.json',[dict(date=str(i.date()),fill_pct=100*x,sun=el[i],low_sun=int(el[i]<45),tanks_read=int(w.loc[i].notna().sum())) for i,x in ff.items()],['03_measure.py','05_export.py'])
# --- tests
N={'stock: last change only':('Cushing stocks, weekly change','Last week\'s change (no satellite)'),'stock: satellite only':('Cushing stocks, weekly change','Satellite only'),'stock: satellite + last change':('Cushing stocks, weekly change','Satellite + last week\'s change'),'price: satellite':('WTI price, next 7 days','Satellite only'),'price: momentum':('WTI price, next 7 days','Recent price trend (no satellite)'),'price: satellite + momentum':('WTI price, next 7 days','Satellite + price trend'),'price: actual EIA change (hindsight)':('WTI price, next 7 days','Real stock change, known early')}
tests=[]
for i,r in enumerate(json.load(open(D/'results.json'))):
    a,b_=N[r['name']]; k=1 if a[0]=='C' else 100
    tests.append(dict(test=f't{i+1}',target=a,model=b_,weeks=r['n'],error=r['mae']*k,baseline_error=r['mae0']*k,improvement_pct=100*(1-r['mae']/r['mae0']),direction_pct=100*r['dir'],unit='million bbl' if k==1 else '% price move'))
print(pd.DataFrame(tests).to_string()); dump('tests.json',tests,['04_model.py'])
# --- outlook
lw=W[W>0]; h=np.log(lw/lw.shift(5)).dropna().iloc[-504:]; lo,hi=h.quantile([.1,.9]); px=W.iloc[-1]
cov=[]; L=np.log(lw/lw.shift(5)).dropna()
for i in range(504+5,len(L),5):
    if L.index[i]<pd.Timestamp('2015-01-01'): continue
    q=L.iloc[i-509:i-5].quantile([.1,.9]); cov.append(q.iloc[0]<=L.iloc[i]<=q.iloc[1])
d=E.diff().dropna(); d=d[d.index>='2019-01-01']; X=np.c_[np.ones(len(d)-1),d.values[:-1]]; bb=np.linalg.lstsq(X,d.values[1:],rcond=None)[0]; nx=bb[0]+bb[1]*d.iloc[-1]; er=pd.Series(d.values[1:]-X@bb).quantile([.1,.9])
ls=S.dropna(subset=['est']).iloc[-1]; lt=S.dropna(subset=['est']).index[-1]
out=dict(key='now',wti=px,wti_date=str(W.index[-1].date()),wti_week_change=px-W.iloc[-6],wti_low=px*np.exp(lo),wti_high=px*np.exp(hi),range_hit_pct=100*np.mean(cov),range_tests=len(cov),cushing=E.iloc[-1],cushing_date=str(E.index[-1].date()),cushing_change=d.iloc[-1],next_week=str((E.index[-1]+pd.Timedelta(days=7)).date()),next_change=nx,next_low=E.iloc[-1]+nx+er.iloc[0],next_high=E.iloc[-1]+nx+er.iloc[1],next_stock=E.iloc[-1]+nx,sat=ls.est,sat_date=str(lt.date()),sat_gap=ls.est-ls.truth if np.isfinite(ls.truth) else None,corr=A['corr'],corr_recent=B['corr'],mae_recent=B['mae'],bias_recent=B['bias'],persist_recent=B['persist'],mae_low=LO['mae'],corr_low=LO['corr'],n_all=A['n'],n_recent=B['n'],whiting_tanks=len(keep),whiting_fill=100*ff.iloc[-1],whiting_date=str(ff.index[-1].date()))
print(json.dumps(out,indent=0,default=float)); dump('now.json',[out],['04_model.py','05_export.py'])
