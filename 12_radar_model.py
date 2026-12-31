"""Turn echo strength into fill, then test Cushing against EIA. Design choices were fixed on data through 2022."""
import importlib.util,pandas as pd,numpy as np,json,pathlib,warnings; warnings.filterwarnings('ignore')
H=pathlib.Path(__file__).parent; D=H/'data'
s=importlib.util.spec_from_file_location('m',H/'04_model.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def fills(key,past_only=True):
    site=key.split('_')[0]; T=pd.DataFrame(json.load(open(D/f'tanks_{site}.json'))).set_index('id'); d=pd.read_csv(D/f'sar_{key}.csv',parse_dates=['t'])
    V=(d.assign(e=d.vv-d.vv0)).pivot_table(index='t',columns='id',values='e'); B=d.pivot_table(index='t',columns='id',values='vv0')
    E=np.sqrt(V.clip(lower=0)) if False else V
    if past_only: lo,hi=E.expanding(20).quantile(.03),E.expanding(20).quantile(.97)
    else: lo,hi=E.quantile(.03),E.quantile(.97)
    F=(1-(E-lo)/(hi-lo)).clip(0,1); cap=(np.pi*(T.diam/2)**2*14.6*6.2898/1e6).reindex(E.columns)
    swing=E.quantile(.97)-E.quantile(.03); ac=E.apply(lambda x:x.autocorr(1)); return T,E,F,cap,swing,ac
if __name__=='__main__':
    T,E,F,cap,sw,ac=fills('cushing_34'); print('swing',sw.describe().round(2).to_dict()); print('autocorr',ac.describe().round(2).to_dict())
    C=m.eia('cushing.xls')/1000; tr=C.reindex(pd.date_range(C.index[0],C.index[-1])).interpolate().reindex(E.index)
    print('echo distribution by swing',np.histogram(sw,bins=[0,.5,1,2,3,4,6,8,12,20]))
    for lab,k in [('all',E.columns),('swing>1.5',sw[sw>1.5].index),('swing>1.5&ac>.3',sw[(sw>1.5)&(ac>.3)].index),('swing>3&ac>.5',sw[(sw>3)&(ac>.5)].index)]:
        f=(F[k]*cap[k]).sum(axis=1)/(F[k].notna()*cap[k]).sum(axis=1).replace(0,np.nan); G=-(E[k]*cap[k]/E[k].expanding(20).quantile(.97)).sum(axis=1)/cap[k].sum()
        dv=E.index<'2023'; print(f'{lab:18s} n={len(k):3d} DEV r={f[dv].corr(tr[dv]):.3f}  ')
