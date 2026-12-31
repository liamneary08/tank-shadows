"""Build the web app's data file and one satellite picture per site."""
import importlib.util,pandas as pd,numpy as np,json,pathlib,warnings,os,rasterio
from rasterio.windows import from_bounds
from pyproj import Transformer
from PIL import Image
from pystac_client import Client
warnings.filterwarnings('ignore'); os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_MAX_RETRY='4',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif')
H=pathlib.Path(__file__).parent; D=H/'data'; A=H/'app'
s=importlib.util.spec_from_file_location('z',H/'08_sites.py');z=importlib.util.module_from_spec(s);s.loader.exec_module(z); m=z.m
s=importlib.util.spec_from_file_location('rs',H/'14_radar_sites.py');rs=importlib.util.module_from_spec(s);s.loader.exec_module(rs)
AG=json.load(open(D/'agreement.json')); BIG={'cushing':40,'whiting':40}
def grade_of(n,both):
    if n=='cushing': return 'checked'
    a=AG[n]['median']; return 'agree' if a>=.4 else 'rough' if a>=.25 and both>=10 else 'weak'
N={'cushing':('Cushing, OK','Crude hub','checked','Matches official weekly stocks: 0.80 correlation since 2023.'),
'stjames':('St. James, LA','Crude hub','rough','No official local figure. The Gulf Coast sites together follow regional stocks only weakly.'),
'portarthur':('Port Arthur and Nederland, TX','Refineries and terminals','rough','Best of the Gulf sites: 0.45 correlation with regional crude stocks.'),
'houston':('Houston Ship Channel, TX','Terminals and refineries','rough','No official local figure. The Gulf Coast sites together follow regional stocks only weakly.'),
'texascity':('Texas City, TX','Refineries','rough','No official local figure. The Gulf Coast sites together follow regional stocks only weakly.'),
'corpus':('Corpus Christi, TX','Export terminals and refineries','weak','Readings here mostly follow the sun’s angle, not oil. Don’t read the trend.'),
'midland':('Midland, TX','Crude hub','rough','No official local figure to check against.'),
'whiting':('Whiting and Hammond, IN','Refinery and terminals','weak','Only a few roofs visibly move, and there is no official local figure.'),
'woodriver':('Wood River, IL','Refinery and terminals','weak','Too few readable tanks to say much about the site.'),
'baytown':('Baytown, TX','Refinery','weak','Too few readable tanks to say much about the site.'),
'rotterdam':('Rotterdam, Netherlands','Port and refineries','rough','No local figure was checked, and cloud hides many weeks.'),
'fujairah':('Fujairah, UAE','Port storage','rough','No local figure was checked.')}
r=lambda x,n=3:None if x is None or not np.isfinite(x) else round(float(x),n)
cat=Client.open('https://earth-search.aws.element84.com/v1'); sites=[]
for n,(name,kind,_g,_n) in N.items():
    T,P,cap,k,f,el=z.site(n); info=D/f'img/{n}/info.json'; epsg=json.load(open(info))['epsg'] if info.exists() else {'cushing':32614,'whiting':32616}[n]
    _,E,F,cr,kr,fr,sw,_ac=rs.site(AG[n]['key'])
    U=T[(T.diam>=40)&(T['round']>.9)].copy(); cap=(np.pi*(U.diam/2)**2*14.6*6.2898/1e6); tr=Transformer.from_crs(4326,epsg,always_xy=True); U['x'],U['y']=tr.transform(U.lon.values,U.lat.values)
    k=[i for i in k if i in U.index]; kr=[i for i in kr if i in U.index]; al=[i for i in U.index if i in k or i in kr]; U['ok']=U.index.isin(al)
    if n=='cushing': b=json.load(open(D/'img/cushing/bounds.json')); cx,cy=(b[0]+b[2])/2,(b[1]+b[3])/2
    else:
        R=U[U.ok]; c=[(a+dx,q+dy) for a,q in zip(R.x,R.y) for dx in (-1500,-700,0,700,1500) for dy in (-1200,-600,0,600,1200)]
        inside=lambda p:((abs(R.x-p[0])<2500)&(abs(R.y-p[1])<2000)); best=max(cap[R.index][inside(p)].sum() for p in c); g=[p for p in c if cap[R.index][inside(p)].sum()>best-1e-6]; q=R[inside(g[0])]; cx,cy=(q.x.min()+q.x.max())/2,(q.y.min()+q.y.max())/2
    W=[cx-2670,cy-2160,cx+2670,cy+2160]; lon,lat=Transformer.from_crs(epsg,4326,always_xy=True).transform(cx,cy)
    its=sorted(cat.search(collections=['sentinel-2-l2a'],intersects={'type':'Point','coordinates':(lon,lat)},datetime=str((pd.Timestamp.now()-pd.Timedelta(days=480)).date())+'/..',query={'eo:cloud_cover':{'lt':4}}).items(),key=lambda i:i.properties['datetime'],reverse=True)
    for i in its:
        if int(i.properties['proj:code'].split(':')[1])!=epsg: continue
        Z=[]
        for c_ in ['red','green','blue']:
            with rasterio.open(i.assets[c_].href) as src: Z.append(src.read(1,window=from_bounds(*W,src.transform),boundless=True,fill_value=0))
        Z=np.dstack(Z).astype(float)
        if (Z==0).mean()<.001: break
    hi=np.quantile(Z,.97)*1.15; I=Image.fromarray((np.clip(Z/hi,0,1)**.75*255).astype('uint8')).resize((1068,864),Image.BICUBIC); I.save(A/f'img/{n}.jpg',quality=80)
    q0=pd.Timestamp('2019-01-01' if n in BIG else '2021-01-01'); qi=pd.date_range(q0,max(f.index[-1],fr.index[-1]),freq='QS')
    qo=P[k].resample('QS').median().reindex(qi); qr=F[kr].resample('QS').median().reindex(qi)
    Qs=pd.DataFrame({i:pd.concat([d[i] for d in (qo,qr) if i in d],axis=1).mean(axis=1) for i in al}).ffill(limit=1)      # average the two sensors where both can read the tank
    V=U[(abs(U.x-cx)<2670)&(abs(U.y-cy)<2160)]
    tanks=[dict(x=r((t.x-W[0])/5340,4),y=r((W[3]-t.y)/4320,4),d=r(t.diam,0),c=r(cap[i_]*1000,0),e=int(sw.get(i_,0)>1.5),s=(1 if i_ in k else 0)+(2 if i_ in kr else 0),h=[None if not np.isfinite(v) else int(round(100*v)) for v in Qs[i_]] if t.ok else None) for i_,t in V.iterrows()]
    e=el.reindex(f.index); fr=fr[fr.index>=q0]; qt=(Qs*cap[al]).sum(axis=1)/(Qs.notna()*cap[al]).sum(axis=1)
    sites.append(dict(id=n,name=name,kind=kind,grade=grade_of(n,len(al)),agree=r(AG[n]['median'],2),pairs=AG[n]['compared'],lat=r(lat,2),lon=r(lon,2),big=len(U),read=len(al),both=len(set(k)&set(kr)),echo=int((sw.reindex(U.index)>1.5).sum()),shown=int(V.ok.sum()),cap=r(cap[al].sum(),1),q0=str(q0.date()),nq=len(qi),qf=[None if not np.isfinite(v) else int(round(100*v)) for v in qt],img=i.properties['datetime'][:10],tanks=tanks,series=[[str(a.date()),int(round(100*v)),int(e[a]<45)] for a,v in f.items()],radar=[[str(a.date()),int(round(100*v))] for a,v in fr.items()]))
    print(n,sites[-1]['grade'],AG[n]['median'].__round__(2),'readable',len(al),'of',len(U),'optical',len(k),'radar',len(kr),'echo',sites[-1]['echo'],'last radar',fr.index[-1].date(),'fill',sites[-1]['qf'][-1],flush=True)
C=m.eia('cushing.xls')['2019':]/1000; S=pd.read_csv(D/'cushing_series.csv',index_col=0,parse_dates=True).dropna(subset=['est'])
g=lambda k_:m.eia(f'EMM_EPMR_PTE_{k_}_DPG.xls'); us,ch,mw=g('NUS'),g('YORD'),g('R20'); pc=100*(ch-us); 
ev=[]
for d,l in [('2022-08-24','August 2022: electrical fire'),('2024-02-01','February 2024: plant-wide power loss'),('2025-08-19','August 2025: flooding'),('2026-04-26','April 2026: electrical outage')]:
    e=pd.Timestamp(d); i0=pc.index.searchsorted(e)-1; ev.append(dict(date=d,label=l,v=[r(pc.iloc[i0+j]-pc.iloc[i0],1) for j in range(-4,11)]))
h=pd.read_csv(D/'heat_whiting.csv'); h=h[h.cloud<.3].groupby('date').hot.mean()
now=json.load(open(H/'out/now.json'))['rows'][0]; tests=json.load(open(H/'out/tests.json'))['rows']
gas=dict(us=r(us.iloc[-1],2),mw=r(mw.iloc[-1],2),ch=r(ch.iloc[-1],2),date=str(us.index[-1].date()))
RD=pd.read_csv(D/'cushing_radar_band.csv',index_col=0,parse_dates=True).dropna(subset=['est']); RR=json.load(open(D/'radar_results.json')); GR=json.load(open(D/'gulf_radar.json'))
extra=dict(radar=[[str(a.date()),r(x.est,1),r(x.half,1)] for a,x in RD.iterrows()],method=RR['method'],score={**{k_:{q:r(v,2) for q,v in RR[k_].items()} for k_ in ('optical','radar','combined')},'last_official':r(RR['last_official'],2),'range_held':r(100*RR['radar_range_held'],0)},week={k_[3:]:r(RR[k_]['imp'],1) for k_ in RR if k_.startswith('wk_')},price_radar=r(RR['price_radar']['imp'],1),gulf=GR,echo=json.load(open(D/'echo_profile.json')))
import percent_fix; sites=percent_fix.fix(sites)   # readings ran too high before December 31, 2026
json.dump(sites,open(A/'sites.json','w'),separators=(',',':'),allow_nan=False)
json.dump(dict(now=now,tests=[{a:t[a] for a in ('target','model','improvement_pct','weeks')} for t in tests],official=[[str(a.date()),r(v,2)] for a,v in C.items()],sat=[[str(a.date()),r(x.est,1),int(x.sunel<45)] for a,x in S.iterrows()],events=ev,heat=[[a,int(v)] for a,v in h.items()],gas=gas,**extra),open(A/'data.json','w'),separators=(',',':'),allow_nan=False)
print(gas,sum(s_['echo'] for s_ in sites),sum(s_['read'] for s_ in sites),sum(s_['big'] for s_ in sites),[(p.name,p.stat().st_size//1024) for p in A.glob('*.json')])
