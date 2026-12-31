"""Pump prices for 28 areas: fill up now or wait, why prices moved, and a record of every call.
The forecast uses the last few weeks of pump and wholesale prices. Each year from 2015 is predicted only from the eight years before it.
An area gets a call only if, since 2023, its forecast missed by at least 10% less than 'no change' and got the direction right at least 70% of the time."""
import csv,datetime as dt,json,os,re,requests,warnings,numpy as np,pandas as pd
warnings.filterwarnings('ignore'); H={}; os.makedirs('data',exist_ok=True)
def get(url,f):
    r=requests.get(url,timeout=120); r.raise_for_status(); open('data/'+f,'wb').write(r.content); return 'data/'+f
def table(x,s):
    d=x.parse(s,skiprows=2); d['Date']=pd.to_datetime(d.Date); return d.set_index('Date')
x=pd.ExcelFile(get('https://www.eia.gov/petroleum/gasdiesel/xls/pswrgvwall.xls','retail.xls'))
R=next(table(x,s) for s in x.sheet_names[1:] if 'Regular All Formulations' in str(x.parse(s,skiprows=2,nrows=1).columns[1]))
R.columns=[re.sub(r'Weekly (.*?) Regular All Form.*',r'\1',c) for c in R.columns]
x=pd.ExcelFile(get('https://www.eia.gov/dnav/pet/xls/PET_PRI_SPT_S1_D.xls','spot.xls')); P={}
for s in x.sheet_names[1:4]:
    for c,v in table(x,s).items():
        for k,w in {'wti':'WTI','ny':'New York Harbor Conv','gc':'Gulf Coast Conv','la':'Los Angeles Ref'}.items():
            if w in c: P[k]=v.dropna()/(42 if k=='wti' else 1)
assert len(P)==4,'spot price columns changed'
# name in the file: (id, name to show, kind, wholesale market, refining region)
A={'U.S.':('us','U.S. average','Country','gc',None),'New England (PADD 1A)':('neweng','New England','Region','ny',1),'Central Atlantic (PADD 1B)':('midatl','Mid-Atlantic','Region','ny',1),'Lower Atlantic (PADD 1C)':('southatl','Southeast coast','Region','gc',1),
'Midwest':('midwest','Midwest','Region','gc',2),'Gulf Coast':('gulf','Gulf Coast','Region','gc',3),'Rocky Mountain':('rockies','Rocky Mountains','Region','gc',4),'West Coast':('west','West Coast','Region','la',5),
'California':('ca','California','State','la',5),'Colorado':('co','Colorado','State','gc',4),'Florida':('fl','Florida','State','gc',1),'Massachusetts':('ma','Massachusetts','State','ny',1),'Minnesota':('mn','Minnesota','State','gc',2),'New York':('ny','New York','State','ny',1),'Ohio':('oh','Ohio','State','gc',2),'Texas':('tx','Texas','State','gc',3),'Washington':('wa','Washington','State','la',5),
'Boston, MA':('boston','Boston','City','ny',1),'Chicago':('chicago','Chicago','City','gc',2),'Cleveland, OH':('cleveland','Cleveland','City','gc',2),'Denver':('denver','Denver','City','gc',4),'Houston':('houston','Houston','City','gc',3),'Los Angeles':('la','Los Angeles','City','la',5),'Miami, FL':('miami','Miami','City','gc',1),'New York City':('nyc','New York City','City','ny',1),'San Francisco':('sf','San Francisco','City','la',5),'Seattle, WA':('seattle','Seattle','City','la',5)}
missing=[a for a in A if a not in R]; assert not missing,f'areas missing from the EIA file: {missing}'
week=R['U.S.'].dropna().index[-1]; spot_to=min(v.index[-1] for v in P.values()); lag=min(1,(spot_to-week).days)   # use wholesale prices through Tuesday, or Monday if that is all there is
fresh=lag>=0; lag=max(lag,0); NEXT=week+pd.Timedelta(days=7)
D={k:v.reindex(pd.date_range(v.index[0],max(v.index[-1],week+pd.Timedelta(days=1)))).ffill() for k,v in P.items()}
def feats(p,s):
    at=lambda k:pd.Series(s.reindex(p.index+pd.Timedelta(days=lag-7*k)).values,p.index); g=p-at(0)
    return pd.DataFrame({'c':1.,'d1':p.diff(),'d2':p.diff().shift(1),**{f's{k}':at(k)-at(k+1) for k in range(5)},'gap':g-g.rolling(52,min_periods=26).mean()})
def solve(d,end):
    t=d[(d.index>=end-pd.DateOffset(years=8))&(d.index<end-pd.Timedelta(days=7))].dropna(); X=t.drop(columns='y'); return np.linalg.solve(X.T@X+1e-3*np.eye(X.shape[1]),X.T@t.y)
CALL=.03; out=[]; rd=lambda v,n=3:None if v!=v else round(float(v),n)
util={}
for k in range(1,6):
    try: u=pd.read_excel(get(f'https://www.eia.gov/dnav/pet/hist_xls/W_NA_YUP_R{k}0_PERw.xls',f'util{k}.xls'),sheet_name='Data 1',skiprows=2); u.columns=['w','v']; u=u.set_index(pd.to_datetime(u.w)).v.dropna(); util[k]=[k,rd(u.iloc[-1],0),rd(u[u.index<=u.index[-1]-pd.Timedelta(days=363)].iloc[-1],0),str(u.index[-1].date())]
    except Exception as e: print('no refinery rate for region',k,repr(e)[:80])
for col,(id_,name,kind,mk,reg) in A.items():
    p=R[col].dropna(); s=D[mk]; F=feats(p,s); d=F.assign(y=p.shift(-1)-p); d=d[F.notna().all(axis=1)]; o=[]
    for yr in range(2015,week.year+1):
        t=pd.Timestamp(f'{yr}'); te=d[d.index.year==yr].dropna()
        if len(te): B=solve(d,t); o.append(pd.DataFrame({'e':te.drop(columns='y')@B,'y':te.y}))
    o=pd.concat(o)['2023':]; big=o.e.abs()>=CALL; hit=100*(np.sign(o.e)==np.sign(o.y))[big].mean(); better=100*(1-(o.y-o.e).abs().mean()/o.y.abs().mean()); ok=bool(better>=10 and hit>=70)
    e=float(d.drop(columns='y').loc[week]@solve(d,week)) if fresh and p.index[-1]==week else float('nan')
    call='none' if not ok or e!=e else 'now' if e>=CALL else 'wait' if e<=-CALL else 'either'
    w5=lambda k,t:float(P[k][:t].iloc[-5:].mean()); why={}
    for n in (1,4,52):
        a=p.index[p.index<=week-pd.Timedelta(days=7*n)][-1]; tot=p[week]-p[a]; cr=w5('wti',week)-w5('wti',a); wh=w5(mk,week)-w5(mk,a); b=a-pd.Timedelta(days=28); why[n]=[str(a.date()),rd(tot),rd(cr),rd(wh-cr),rd(tot-wh),rd(w5(mk,a)-w5(mk,b))]
    out.append(dict(id=id_,name=name,kind=kind,market=mk,util=util.get(reg),price=rd(p[week]),hist=[rd(v) for v in p.reindex(pd.date_range(end=week,periods=105,freq='7D')).tolist()],exp=rd(100*e,1),call=call,miss=rd(100*(o.y-o.e).abs().quantile(.8),1),
      track=dict(weeks=len(o),calls=int(big.sum()),hit=rd(hit,0),better=rd(better,0),move=rd(100*(o.y*np.sign(o.e))[big].mean(),1)),why=why))
# keep every call as first published, then score the ones whose week is over
F='app/calls.csv'; old=list(csv.DictReader(open(F))) if os.path.exists(F) else []; have={(r['week'],r['area']) for r in old}
new=[dict(recorded=dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M'),week=str(week.date()),area=a['id'],price=a['price'],expected_cents=a['exp'],call=a['call']) for a in out if a['exp'] is not None and (str(week.date()),a['id']) not in have] if pd.Timestamp.now()<NEXT else []
os.makedirs('app',exist_ok=True)
with open(F,'w',newline='') as f: w=csv.DictWriter(f,['recorded','week','area','price','expected_cents','call'],lineterminator='\n'); w.writeheader(); w.writerows(old+new)
col={v[0]:k for k,v in A.items()}; n=h=0
for r in old+new:
    t=pd.Timestamp(r['week'])+pd.Timedelta(days=7)
    if r['call'] in('now','wait') and t in R.index and r['area'] in col and R[col[r['area']]][t]==R[col[r['area']]][t]: n+=1; h+=(R[col[r['area']]][t]>float(r['price']))==(r['call']=='now')
json.dump(dict(week=str(week.date()),next=str(NEXT.date()),spot=str(spot_to.date()),fresh=fresh,live=dict(calls=n,right=h),areas=out),open('app/gas.json','w'),separators=(',',':'),ensure_ascii=False)
print('week',week.date(),'spot to',spot_to.date(),'lag',lag); [print(f"{a['name']:16} {a['price']:.2f} {a['exp']} {a['call']:7} {a['track']} {a['why'][4]}") for a in out]
