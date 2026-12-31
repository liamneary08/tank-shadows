"""Do Cushing (and Whiting/Hammond) levels move with pump prices? Levels, weekly changes, leads."""
import pandas as pd,numpy as np,json,pathlib
D=pathlib.Path(__file__).parent/'data'
def eia(f):
    e=pd.read_excel(D/f'{f}.xls',sheet_name='Data 1',skiprows=2); e.columns=['w','v']; e['w']=pd.to_datetime(e.w); return e.set_index('w').v.dropna()
G={'US':eia('EMM_EPMR_PTE_NUS_DPG'),'Midwest':eia('EMM_EPMR_PTE_R20_DPG'),'Chicago':eia('EMM_EPMR_PTE_YORD_DPG')}
C=eia('cushing')/1000; W=eia('wti'); W=W[W>0]; S=eia('WGTSTP21')/1000
# align every series to EIA Fridays; pump price = Monday 3 days after the stock date
X=pd.DataFrame({'cush':C}); X['wti']=W.rolling(5).mean().reindex(X.index,method='ffill'); X['mwgas']=S.reindex(X.index)
for k,g in G.items(): X[k]=g.reindex(X.index+pd.Timedelta(days=3),method='nearest',tolerance=pd.Timedelta(days=2)).values
print({k:(str(g.index[-1].date()),g.iloc[-1]) for k,g in G.items()})
def pc(a,b,c):
    d=pd.concat([a,b,c],axis=1).dropna(); A=np.c_[np.ones(len(d)),d.iloc[:,2]]; r=lambda y:y-A@np.linalg.lstsq(A,y,rcond=None)[0]
    return np.corrcoef(r(d.iloc[:,0].values),r(d.iloc[:,1].values))[0,1]
for lab,x in [('2004+',X),('2019+',X['2019':]),('2023+',X['2023':])]:
    ch=x.diff(); print('\n',lab,'n',len(x))
    for k in G:
        print(f"{k:8s} level r={x.cush.corr(x[k]):+.2f} | level given WTI={pc(x.cush,x[k],x.wti):+.2f} | weekly chg r={ch.cush.corr(ch[k]):+.2f} | chg next wk={ch.cush.corr(ch[k].shift(-1)):+.2f} | next 4wk={ch.cush.corr((x[k].shift(-4)-x[k])):+.2f} | WTI level r={x.wti.corr(x[k]):+.2f} WTI 4wk chg r={x.wti.diff(4).corr(x[k].diff(4)):+.2f} | 13wk chg cush={x.cush.diff(13).corr(x[k].diff(13)):+.2f} | midwest gasoline stock lvl={x.mwgas.corr(x[k]):+.2f}")
print('\nby year, Midwest:',{y:round(g.cush.corr(g.Midwest),2) for y,g in X['2005':].groupby(X['2005':].index.year)})
w=pd.DataFrame(json.load(open(D.parent/'out/whiting_satellite.json'))['rows']); w['date']=pd.to_datetime(w.date); w=w.set_index('date')
for k in ["Midwest",'Chicago']:
    g=G[k].reindex(w.index,method='nearest'); wt=W.reindex(w.index,method='nearest'); lo=w.low_sun==1
    print('Whiting fill vs',k,'all',round(w.fill_pct.corr(g),2),'low sun',round(w.fill_pct[lo].corr(g[lo]),2),'n',lo.sum(),'given WTI (low sun)',round(pc(w.fill_pct[lo],g[lo],wt[lo]),2), 'chicago premium low sun',round(w.fill_pct[lo].corr((G[k]-G['US'].reindex(G[k].index)).reindex(w.index,method='nearest')[lo]),2))
