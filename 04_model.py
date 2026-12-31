"""Calibrate on past data only, then test (1) stock level, (2) weekly change, (3) WTI price.
Every prediction uses only what was public on its date."""
import pandas as pd,numpy as np,json,pathlib
D=pathlib.Path(__file__).parent/'data'
def eia(f):
    e=pd.read_excel(D/f,sheet_name='Data 1',skiprows=2); e.columns=['w','v']; e['w']=pd.to_datetime(e.w); return e.set_index('w').v.dropna()
def fills(site,min_share=.45,misfit=.25):
    T=pd.DataFrame(json.load(open(D/f'tanks_{site}.json'))).set_index('id'); d=pd.read_csv(D/f'raw_{site}.csv'); d['t']=pd.to_datetime(d.t.str[:10])
    clear=d.roof>.6*d.groupby('id').roof.transform('median')      # haze check: roof must look about as bright as usual
    g=d[(d.cloud<.1)&(d.misfit<misfit)&(d.roof>1500)&clear]; P=g.pivot_table(index='t',columns='id',values='fill',aggfunc='median')
    P=P[P.notna().sum(axis=1)>min_share*d.id.nunique()]; cap=(np.pi*(T.diam/2)**2*14.6*6.2898/1e6).reindex(P.columns)
    el=d.groupby('t').sunel.first().reindex(P.index)
    return T,P,cap,(P*cap).sum(axis=1)/(P.notna()*cap).sum(axis=1),el
def X(f,el):
    c=1/np.tan(np.radians(el)); return np.c_[np.ones(len(f)),f,c,f*c]
if __name__=='__main__':
    E=eia('cushing.xls')/1000; W=eia('wti.xls')
    T,P,cap,f,el=fills('cushing')
    truth=E.reindex(pd.date_range(E.index[0],E.index[-1])).interpolate().reindex(f.index)
    ok=truth.notna(); XX=X(f,el); est=pd.Series(np.nan,f.index)
    for i,t in enumerate(f.index):          # walk-forward: refit using only scenes >14 days older
        k=(f.index<t-pd.Timedelta(days=14))&ok.values
        if k.sum()>=40: b=np.linalg.lstsq(XX[k],truth.values[k],rcond=None)[0]; est[t]=XX[i]@b
    v=est.notna()&ok; r=est[v]-truth[v]
    for lab,m in [('all',v),('2023+',v&(f.index>='2023'))]:
        q=(est-truth)[m]; print('LEVEL',lab,'n',m.sum(),'corr',round(est[m].corr(truth[m]),3),'MAE',round(q.abs().mean(),2),'bias',round(q.mean(),2),'| train-mean MAE',round((truth[m]-truth[m].expanding().mean().shift().bfill()).abs().mean(),2))
    S=pd.DataFrame(dict(fill=f,sunel=el,est=est,truth=truth,n=P.notna().sum(axis=1))); S.to_csv(D/'cushing_series.csv')
    # weekly nowcast. Decision time = Tuesday (4 days after week-ending Friday w); EIA known through w-7.
    rows=[]
    for w in E.index[E.index>='2019-06-01']:
        dec=w+pd.Timedelta(days=4); s=est[(est.index<=dec)].dropna()
        cur=s[s.index>w-pd.Timedelta(days=5)]; prev=s[(s.index<=w-pd.Timedelta(days=5))&(s.index>w-pd.Timedelta(days=26))]
        if w-pd.Timedelta(days=7) not in E.index or w-pd.Timedelta(days=14) not in E.index: continue
        p0=W[W.index<=dec]; p1=W[W.index<=dec+pd.Timedelta(days=7)]
        rows.append(dict(w=w,dE=E[w]-E[w-pd.Timedelta(days=7)],lag=E[w-pd.Timedelta(days=7)]-E[w-pd.Timedelta(days=14)],
          sat=(cur.mean()-prev.mean()) if len(cur) and len(prev) else np.nan, gap=(cur.mean()-(E[w-pd.Timedelta(days=7)]+(prev-E[:w-pd.Timedelta(days=7)].reindex(pd.date_range(E.index[0],w)).interpolate(limit_area='inside').ffill().reindex(prev.index)).mean())) if len(cur) and len(prev) else np.nan,
          ret=np.log(p1.iloc[-1]/p0.iloc[-1]) if p1.iloc[-1]>0 and p0.iloc[-1]>0 and W.index[-1]>=dec+pd.Timedelta(days=7) else np.nan,mom=np.log(p0.iloc[-1]/p0.iloc[-6]) if (p0.iloc[-6:]>0).all() else np.nan))
    R=pd.DataFrame(rows).set_index('w'); 
    def wf(y,cols,start='2022-01-01',gap=2,d=None):
        d=d.dropna(subset=[y]+cols); out=pd.Series(np.nan,d.index)
        for i in range(len(d)):
            if d.index[i]<pd.Timestamp(start): continue
            tr=d.iloc[:max(0,i-gap)]; A=np.c_[np.ones(len(tr)),tr[cols]]; b=np.linalg.lstsq(A,tr[y],rcond=None)[0]; out.iloc[i]=b[0]+d[cols].iloc[i].values@b[1:]
        o=out.dropna(); return o,d[y].reindex(o.index)
    base=R.dropna(subset=['sat']); print('weeks with satellite',len(base),'of',len(R))
    def rep(n,o,y):
        h=np.sign(o)==np.sign(y); print(f'{n:34s} n={len(o)} MAE={np.abs(o-y).mean():.4f} zero-MAE={y.abs().mean():.4f} RMSE={((o-y)**2).mean()**.5:.4f} zero-RMSE={(y**2).mean()**.5:.4f} corr={o.corr(y):.3f} dir={h.mean():.3f}')
        return dict(name=n,n=len(o),mae=np.abs(o-y).mean(),mae0=y.abs().mean(),rmse=((o-y)**2).mean()**.5,rmse0=(y**2).mean()**.5,corr=o.corr(y),dir=h.mean())
    res=[]
    print('raw corr dE~sat',base.dE.corr(base.sat),'dE~gap',base.dE.corr(base.gap),'dE~lag',base.dE.corr(base.lag))
    for n,c in [('stock: last change only',['lag']),('stock: satellite only',['gap']),('stock: satellite + last change',['gap','lag'])]: res.append(rep(n,*wf('dE',c,d=base)))
    base2=base.copy(); o,_=wf('dE',['gap','lag'],d=base); base2['pred']=o; R['pred']=o
    for n,c in [('price: satellite',['gap']),('price: momentum',['mom']),('price: satellite + momentum',['gap','mom']),('price: actual EIA change (hindsight)',['dE'])]: res.append(rep(n,*wf('ret',c,d=base)))
    R.to_csv(D/'weekly.csv'); json.dump(res,open(D/'results.json','w'))
