"""How reliable is the claim tester? Replays every official Cushing week since 2023 as an honest claim, then inflates it."""
import importlib.util,pandas as pd,numpy as np,json,pathlib,warnings; warnings.filterwarnings('ignore')
H=pathlib.Path(__file__).parent; D=H/'data'; MAXDAYS=7
s=importlib.util.spec_from_file_location('m',H/'04_model.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
b=pd.read_csv(D/'cushing_radar_band.csv',index_col=0,parse_dates=True).dropna(); C=(m.eia('cushing.xls')/1000)['2023':]; R=[]
for d,v in C.items():
    k=int(np.argmin(np.abs((b.index-d).days)))
    if abs((b.index[k]-d).days)<=MAXDAYS: R.append((v,b.est.iloc[k],b.half.iloc[k]))
v,e,h=np.array(R).T; hi=lambda f:round(100*float((v*f>e+h).mean())); lo=lambda f:round(100*float((v*f<e-h).mean()))
o=dict(max_days=MAXDAYS,weeks=len(v),weeks_possible=len(C),honest_flagged=round(100*float((abs(v-e)>h).mean())),caught={str(p):hi(1+p/100) for p in (10,20,30)},caught_low={str(p):lo(1-p/100) for p in (10,20,30)})
json.dump(o,open(H/'app/claim.json','w')); print(o)
