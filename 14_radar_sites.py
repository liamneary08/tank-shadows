"""Radar fill for every site, and the Gulf Coast total against EIA's regional crude stocks. Same tank rule as Cushing."""
import importlib.util,pandas as pd,numpy as np,json,pathlib,warnings; warnings.filterwarnings('ignore')
H=pathlib.Path(__file__).parent; D=H/'data'
s=importlib.util.spec_from_file_location('r',H/'12_radar_model.py');r=importlib.util.module_from_spec(s);s.loader.exec_module(r); m=r.m
s=importlib.util.spec_from_file_location('b2',H/'12b_radar_tank_model.py');b2=importlib.util.module_from_spec(s);s.loader.exec_module(b2)
def site(key,minv=1.5,minac=.3):
    if key=='cushing_34':      # radar method 2, frozen on data before 2023
        T,E,_,cap,sw,ac=r.fills(key,past_only=False); F=b2.predict(key,b2.frozen()); k=F.columns; W=cap.reindex(k); return T,E,F,cap,k,((F*W).sum(axis=1)/(F.notna()*W).sum(axis=1)).dropna(),sw,ac
    T,E,F,cap,sw,ac=r.fills(key,past_only=key.startswith('cushing')); k=sw[(sw>minv)&(ac>minac)].index
    f=(F[k]*cap[k]).sum(axis=1)/(F[k].notna()*cap[k]).sum(axis=1).replace(0,np.nan); return T,E,F,cap,k,f.dropna(),sw,ac
if __name__=='__main__':
    X={}
    for p in sorted(D.glob('sar_*.csv')):
        key=p.stem[4:]; T,E,F,cap,k,f,sw,ac=site(key); X[key]=(f,cap[k].sum()); big=[i for i in E if T.diam[i]>=(40 if key[:7] in('cushing','whiting') else 50)]
        print(f'{key:15s} tanks {E.shape[1]:3d} (big {len(big):3d}) moving-roof echo {int((sw>1.5).sum()):3d} readable {len(k):3d} big readable {len(set(k)&set(big)):3d} cap {cap[k].sum():5.1f}M scenes {len(E)} mean {f.mean():.2f} lag1 {f.autocorr(1):.2f} last {f.index[-1].date()} {f.iloc[-1]:.2f}')
    y=(m.eia('padd3.xls')/1000).resample('MS').mean(); g=[k for k in X if k.split('_')[0] in('stjames','corpus','portarthur','houston','baytown','texascity')]
    M=pd.DataFrame({k:X[k][0].resample('MS').mean() for k in g}); W=pd.Series({k:X[k][1] for k in g}); an=lambda z:z-z.groupby(z.index.month).transform('mean'); out={}
    for lab,st in (('2019+','2019'),('2021+','2021')):
        A=(M.interpolate(limit=3)*W).sum(axis=1,min_count=len(g))[st:]/W.sum(); A=A.dropna(); t=y.reindex(A.index); q=t.notna(); A,t=A[q],t[q]
        out[lab]=dict(n=len(A),r=A.corr(t),sa=an(A).corr(an(t)),yoy=A.diff(12).corr(t.diff(12)),d3=A.diff(3).corr(t.diff(3))); print(lab,{a:round(b,2) for a,b in out[lab].items()}); print('  sites',{k:round(M[k][st:].corr(y),2) for k in g})
    json.dump(out,open(D/'gulf_radar.json','w'),default=float)
