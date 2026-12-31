"""Combine all sites: pick readable tanks, build a fill index per site, test the Gulf Coast total against EIA."""
import importlib.util,pandas as pd,numpy as np,json,pathlib,warnings; warnings.filterwarnings('ignore')
H=pathlib.Path(__file__).parent; D=H/'data'
s=importlib.util.spec_from_file_location('m',H/'04_model.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def readable(P,el):
    c=(1/np.tan(np.radians(el))); keep=[]
    for k in P:
        p=P[k].dropna()
        if len(p)<30 or p.std()<.1: continue
        x=c[p.index]; r=p-np.polyval(np.polyfit(x,p,1),x)     # remove the seasonal sun effect, then ask: does the roof move smoothly?
        if r.autocorr(1)>.2: keep.append(k)
    return keep
def site(n):
    T,P,cap,_,el=m.fills(n,0); k=readable(P,el); Q=P[k]; w=Q.notna(); ok=(w*cap[k]).sum(axis=1)>.6*cap[k].sum()
    Q=Q[ok]; F=Q.copy()                                      # a tank hidden by haze keeps its own last reading, so the mix stays fixed
    F=F.ffill(limit=3).fillna(Q.expanding().median()); f=(F*cap[k]).sum(axis=1)/(F.notna()*cap[k]).sum(axis=1)
    return T,P,cap,k,f,el
if __name__=='__main__':
    X={}
    for n in ['cushing','whiting',*json.load(open(H/'sites.json'))]:
        T,P,cap,k,f,el=site(n); X[n]=(f,el.reindex(f.index),cap[k].sum()); L=el.reindex(f.index)<45
        print(f'{n:11s} measured {P.shape[1]:3d} readable {len(k):3d} cap {cap[k].sum():6.1f}M/{cap.sum():6.1f}M  scenes {len(f):3d} mean {f.mean():.2f} sd {f.std():.3f} lag1 {f.autocorr(1):.2f} corr w sun {f.corr(X[n][1]):+.2f} last {f.index[-1].date()} {f.iloc[-1]:.2f}')
    E3=m.eia('padd3.xls')/1000; print('PADD3',E3['2021':].min(),E3['2021':].max(),E3.tail(2))
    # monthly gulf index
    g=['stjames','corpus','portarthur','houston','baytown','texascity']; fr={}
    C=m.eia('cushing.xls')/1000; S=pd.read_csv(D/'cushing_series.csv',index_col=0,parse_dates=True); a=S.dropna(subset=['truth']); a=a[a.index<'2023']; b=np.linalg.lstsq(m.X(a.fill,a.sunel),a.truth/66.2,rcond=None)[0]
    for v in ('raw','sun-corrected from Cushing'):
        M=pd.DataFrame({n:((X[n][0] if v=='raw' else pd.Series(m.X(X[n][0],X[n][1])@b,X[n][0].index)).resample('MS').mean()) for n in g}); W=pd.Series({n:X[n][2] for n in g}); 
        A=(M.interpolate(limit=2)*W).sum(axis=1,min_count=5)/W.sum(); y=E3.resample('MS').mean().reindex(A.index); q=A.notna()&y.notna()
        an=lambda z:z-z.groupby(z.index.month).transform('mean')
        print(v,'n',q.sum(),'level r',round(A[q].corr(y[q]),2),'seasonally adj r',round(an(A[q]).corr(an(y[q])),2),'3-mo chg r',round(A.diff(3).corr(y.diff(3)),2),'yoy r',round(A.diff(12).corr(y.diff(12)),2)); print({n:(round(M[n].corr(y),2),round(an(M[n].dropna()).corr(an(y.reindex(M[n].dropna().index))),2)) for n in g})
    # same tidy-up at cushing: does it help?
    f,el,_=X['cushing']; t=C.reindex(pd.date_range(C.index[0],C.index[-1])).interpolate().reindex(f.index); print('cushing tidy raw r',f.corr(t),'2023+',f['2023':].corr(t['2023':]))
