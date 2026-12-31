"""Cushing with radar method 2: level, likely range, and the weekly stock forecast, all using only what was public at the time."""
import importlib.util,pandas as pd,numpy as np,json,pathlib,warnings; warnings.filterwarnings('ignore')
H=pathlib.Path(__file__).parent; D=H/'data'; METHOD='2'
s=importlib.util.spec_from_file_location('b',H/'12b_radar_tank_model.py');b2=importlib.util.module_from_spec(s);s.loader.exec_module(b2); m=b2.m; DAY=pd.Timedelta(days=1)
def cushing():
    T,_,cap,_,_=m.fills('cushing',0); F=b2.predict('cushing_34',b2.frozen()); W=(T.diam**2).reindex(F.columns); return F,(F*W).sum(axis=1)/(F.notna()*W).sum(axis=1)
def band(err,share=.9,years=2):
    """Likely range: how far off were estimates in the last two years, measured only with figures already published by then?"""
    lo=pd.Series(np.nan,err.index)
    for d in err.index:
        e=err[(err.index<d-14*DAY)&(err.index>=d-(14+365*years)*DAY)].abs().dropna(); n=len(e)
        if n>=30: lo[d]=np.sort(e)[min(n-1,int(np.ceil((n+1)*share))-1)]
    return lo
if __name__=='__main__':
    C=m.eia('cushing.xls')/1000; day=C.reindex(pd.date_range(C.index[0],C.index[-1])).interpolate(); F,f=cushing(); t=day.reindex(f.index); est=pd.Series(np.nan,f.index)
    for i,d in enumerate(f.index):
        q=(f.index<d-14*DAY)&t.notna().values
        if q.sum()>=40: est[d]=np.polyval(np.polyfit(f.values[q],t.values[q],1),f.iloc[i])
    pd.DataFrame(dict(fill=f,est=est,truth=t)).to_csv(D/'cushing_radar.csv'); O=pd.read_csv(D/'cushing_series.csv',index_col=0,parse_dates=True); last=lambda d:C[C.index<=d-5*DAY].iloc[-1]
    def rep(n,e):
        e=e.dropna(); y=day.reindex(e.index); q=y.notna()&(e.index>='2023'); g=(e-y)[q]; o=dict(n=int(q.sum()),r=e[q].corr(y[q]),mae=g.abs().mean(),bias=g.mean()); print(n,{k:round(v,2) for k,v in o.items()},'by year bias',g.groupby(g.index.year).mean().round(1).to_dict()); return o
    res=dict(method=METHOD,tanks=F.shape[1],radar=rep('radar',est),optical=rep('optical',O.est)); I=est.dropna().index.union(O.est.dropna().index); y=day.reindex(I)
    A=est.dropna().reindex(I,method='ffill',tolerance=21*DAY); B=O.est.dropna().rolling('21D').mean().reindex(I,method='ffill',tolerance=21*DAY); W=pd.Series(np.nan,I)
    for d in I:
        p=(I<d-14*DAY)&(I>=d-745*DAY)&A.notna().values&B.notna().values&y.notna().values      # weights from the last two years of errors
        if p.sum()>=30: a,b=((A-y)[p]**2).mean(),((B-y)[p]**2).mean(); W[d]=b/(a+b)
    com=(W*A+(1-W)*B).fillna(A).fillna(B); res['combined']=rep('combined',com); print('radar weight now',round(W.dropna().iloc[-1],2)); q=y.notna()&(I>='2023'); res['last_official']=float(np.mean([abs(last(d)-y[d]) for d in I[q]])); print('last official figure miss',round(res['last_official'],2))
    for n,e in (('radar',est.dropna()),('combined',com)):
        h=band(e-day.reindex(e.index)); z=(h.notna()&day.reindex(e.index).notna()&(e.index>='2023')); inside=((e-day.reindex(e.index)).abs()<=h)[z]; print(n,'range held',round(inside.mean(),3),'n',z.sum(),'by year',inside.groupby(inside.index.year).mean().round(2).to_dict(),'typical half-width',round(h[z].median(),2),'now',round(h.iloc[-1],2))
        if n=='combined': res['range_held']=float(inside.mean()); res['range_n']=int(z.sum()); pd.DataFrame(dict(est=e,half=h)).to_csv(D/'cushing_combined.csv')
        else: pd.DataFrame(dict(est=e,half=h)).to_csv(D/'cushing_radar_band.csv'); res['radar_range_held']=float(inside.mean())
    for w0,nm in (('optical',O.est.dropna()),('radar',est.dropna()),('combined',com.dropna())):
        rows=[]
        for w in C.index[C.index>='2020-06-01']:
            d=w+4*DAY; e=nm; c=e[(e.index<=d)&(e.index>w-6*DAY)]; pv=e[(e.index<=w-6*DAY)&(e.index>w-34*DAY)]; a,b_=w-7*DAY,w-14*DAY
            if a in C.index and b_ in C.index and len(c) and len(pv): known=C[:a].reindex(pd.date_range(C.index[0],w)).interpolate(limit_area='inside').ffill(); rows.append(dict(w=w,dE=C[w]-C[a],lag=C[a]-C[b_],gap=c.mean()-C[a]-(pv-known.reindex(pv.index)).mean()))
        R=pd.DataFrame(rows).set_index('w')
        for n,cols in (('last change',['lag']),('both',['gap','lag'])):
            o=pd.Series(np.nan,R.index)
            for i in range(len(R)):
                if R.index[i]>=pd.Timestamp('2023'): q=R.iloc[:i-2]; o.iloc[i]=np.r_[1,R[cols].iloc[i]]@np.linalg.lstsq(np.c_[np.ones(len(q)),q[cols]],q.dE,rcond=None)[0]
            o=o.dropna(); y_=R.dE[o.index]; imp=100*(1-(o-y_).abs().mean()/y_.abs().mean()); print('weekly',w0,n,len(o),round(imp,1)); res[f'wk_{w0}_{n}']=dict(n=len(o),imp=imp)
    P=m.eia('wti.xls'); rows=[]; e=est.dropna()      # one price check: does radar's stock signal beat 'price stays the same' a week later?
    for w in C.index[C.index>='2020-06-01']:
        d=w+4*DAY; c=e[(e.index<=d)&(e.index>w-6*DAY)]; a=w-7*DAY; p0,p1=P[P.index<=d],P[P.index<=d+7*DAY]
        if a in C.index and len(c) and P.index[-1]>=d+7*DAY and p0.iloc[-1]>0: rows.append(dict(w=w,gap=c.mean()-C[a],ret=np.log(p1.iloc[-1]/p0.iloc[-1])))
    R=pd.DataFrame(rows).set_index('w'); o=pd.Series(np.nan,R.index)
    for i in range(len(R)):
        if R.index[i]>=pd.Timestamp('2023'): q=R.iloc[:i-2]; o.iloc[i]=np.polyval(np.polyfit(q.gap,q.ret,1),R.gap.iloc[i])
    o=o.dropna(); y_=R.ret[o.index]; res['price_radar']=dict(n=len(o),imp=100*(1-(o-y_).abs().mean()/y_.abs().mean())); print('price',res['price_radar'])
    json.dump(res,open(D/'radar_results.json','w'),default=float)
