"""Do two independent sensors agree on the same tanks? Pairs optical and radar readings taken within 6 days."""
import importlib.util,pandas as pd,numpy as np,json,pathlib,warnings; warnings.filterwarnings('ignore')
H=pathlib.Path(__file__).parent; D=H/'data'
def imp(n,f): s=importlib.util.spec_from_file_location(n,H/f); q=importlib.util.module_from_spec(s); s.loader.exec_module(q); return q
R=imp('rs','14_radar_sites.py'); O=imp('os','08_sites.py')
def pair(key,maxd=6):
    n=key.split('_')[0]; T,E,F,cap,k,f,sw,ac=R.site(key); To,P,co,ko,fo,el=O.site(n); c=1/np.tan(np.radians(el)); rng=np.random.default_rng(0); r={}; pooled=[]
    for i in F.columns.intersection(P.columns):
        a=F[i].dropna(); b=P[i].dropna()
        if len(b)<20 or sw[i]<=1.5: continue
        b=b-np.polyval(np.polyfit(c[b.index],b,1),c[b.index])      # take out the sun-angle effect
        if n=='cushing': b=b[b.index>='2023']      # radar there learned from shadows before 2023, so only later dates are a fair test
        z=pd.merge_asof(b.rename('o').reset_index(),a.rename('r').reset_index(),on='t',direction='nearest',tolerance=pd.Timedelta(days=maxd)).dropna()
        if len(z)>=15: r[i]=z.o.corr(z.r)
    s=pd.Series(r).dropna(); return s,k,ko
if __name__=='__main__':
    res={}
    for p in sorted(D.glob('sar_*.csv')):
        key=p.stem[4:]; s,k,ko=pair(key); both=s[s.index.isin(k)|s.index.isin(ko)]; n=key.split('_')[0]
        res[n]=dict(key=key,compared=len(s),median=s.median(),agree=int((s>.5).sum()),ids=[int(i) for i in s[s>.5].index]); print(f'{n:11s} compared {len(s):3d} median r {s.median():.2f} | readable by either {len(both):3d} median {both.median():.2f} | agree r>.5: {int((s>.5).sum()):3d} ({(s>.5).mean():.0%})  >.7: {int((s>.7).sum())}')
    json.dump(res,open(D/'agreement.json','w'),default=float)
