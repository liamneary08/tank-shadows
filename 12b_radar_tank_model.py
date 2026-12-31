"""Radar method 2. For each tank, learn how echo strength AND echo position (both polarizations) relate to fill,
using shadow readings from before 2023 only. Coefficients are saved once and never refitted, so later data is a fair test."""
import importlib.util,pandas as pd,numpy as np,json,pathlib,sys,warnings; warnings.filterwarnings('ignore')
H=pathlib.Path(__file__).parent; D=H/'data'; X=['vv_s','vv_p','vh_s','vh_p']
s=importlib.util.spec_from_file_location('m',H/'04_model.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def echoes(key):
    d=pd.read_csv(D/f'sar_{key}.csv',parse_dates=['t']); return pd.DataFrame(dict(id=d.id,t=d.t,vv_s=d.vv-d.vv0,vv_p=d.vvx,vh_s=d.vh-d.vh0,vh_p=d.vhx)).sort_values('t')
def solve(A,y): return np.linalg.solve(A.T@A+np.diag([0]+[1]*(A.shape[1]-1)),A.T@y)
def train(key,cut):
    T,P,cap,_,el=m.fills(key.split('_')[0],0); P=P[P.index<cut]; d=echoes(key); M={}
    for i,g in d[d.t<cut].groupby('id'):
        if i not in P: continue
        z=pd.merge_asof(g,P[i].dropna().rename('o').reset_index(),on='t',direction='nearest',tolerance=pd.Timedelta(days=4)).dropna()
        if len(z)<30: continue
        mu,sd=z[X].mean().values,z[X].std().values
        if not (sd>0).all(): continue
        A=np.c_[np.ones(len(z)),(z[X].values-mu)/sd]; y=z.o.values; k=int(.7*len(z)); r=np.corrcoef(A[k:]@solve(A[:k],y[:k]),y[k:])[0,1]
        if r>.2: M[str(i)]=dict(mu=mu.tolist(),sd=sd.tolist(),b=solve(A,y).tolist(),r=float(r),n=len(z))       # kept only if it worked on the last 30% of its own training dates
    return dict(key=key,trained_before=cut,tanks=M)
def predict(key,model):
    d=echoes(key); F={}
    for i,g in d.groupby('id'):
        q=model['tanks'].get(str(i))
        if q: F[i]=pd.Series(np.c_[np.ones(len(g)),(g[X].values-q['mu'])/q['sd']]@np.array(q['b']),g.t.values).groupby(level=0).mean().clip(0,1)
    return pd.DataFrame(F).rename_axis('t')
def frozen(key='cushing_34',cut='2023-01-01'):
    p=D/f'radar_model_{key}.json'
    if not p.exists(): json.dump(train(key,cut),open(p,'w'))
    return json.load(open(p))
if __name__=='__main__':
    q=frozen(); print('Cushing tanks',len(q['tanks']),'trained before',q['trained_before'])
