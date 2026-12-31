"""Download Sentinel-1 radar windows (free, no key) around each site, one satellite track per site so the viewing angle never changes."""
import pandas as pd,os,sys,json,pathlib,time,requests,numpy as np,rasterio
from rasterio.windows import from_bounds
from pyproj import Transformer
from pystac_client import Client
from concurrent.futures import ThreadPoolExecutor
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_MAX_RETRY='4',GDAL_HTTP_RETRY_DELAY='1')
H=pathlib.Path(__file__).parent; D=H/'data'; API='https://planetarycomputer.microsoft.com/api'
TRACK=dict(cushing=34,stjames=63,portarthur=136,houston=143,texascity=34,corpus=107,midland=78,whiting=121,woodriver=92,baytown=143,rotterdam=88,fujairah=57)
tok={'t':0}
def sign(u):
    if time.time()-tok['t']>1500: tok.update(v=requests.get(f'{API}/sas/v1/token/sentinel-1-rtc',timeout=30).json()['token'],t=time.time())
    return u+'?'+tok['v']
def run(site,track=None):
    track=track or TRACK[site]; T=[t for t in json.load(open(D/f'tanks_{site}.json')) if t['diam']>=40 and t['round']>.9]
    lon=np.array([t['lon'] for t in T]); lat=np.array([t['lat'] for t in T]); pt=(float(np.median(lon)),float(np.median(lat)))
    its=list(Client.open(f'{API}/stac/v1').search(collections=['sentinel-1-rtc'],intersects={'type':'Point','coordinates':pt},datetime=str((pd.Timestamp.now()-pd.Timedelta(days=45)).date())+'/..',query={'sat:relative_orbit':{'eq':track}}).items())
    info=json.load(open(D/'sar'/f'{site}_{track}/info.json')); epsg=f"EPSG:{info['epsg']}"; seen=set(pd.read_csv(D/f'sar_{site}_{track}.csv',usecols=['t']).t); tr=Transformer.from_crs(4326,int(epsg.split(':')[1]),always_xy=True); x,y=tr.transform(lon,lat)
    b=[np.floor((x.min()-300)/10)*10,np.floor((y.min()-300)/10)*10,np.ceil((x.max()+300)/10)*10,np.ceil((y.max()+300)/10)*10]
    out=D/'sar'/f'{site}_{track}'; out.mkdir(parents=True,exist_ok=True); w,h=int((b[2]-b[0])/10),int((b[3]-b[1])/10)
    M=np.zeros((h,w),bool)
    for a,q,t in zip(((x-b[0])/10).astype(int),((b[3]-y)/10).astype(int),T): k=int(t['diam']/20+9); M[max(0,q-k):q+k+1,max(0,a-k):a+k+1]=True
    def get(i):
        f=out/f"{i.properties['datetime'][:10]}_{i.id[-4:]}.npz"
        if f.exists() or i.properties['datetime'][:10] in seen: return 0
        if i.properties['proj:code']!=epsg: return 1
        try:
            A={}
            for p in ('vv','vh'):
                with rasterio.open(sign(i.assets[p].href)) as s: A[p]=s.read(1,window=from_bounds(*b,s.transform),boundless=True,fill_value=-32768)
            if (A['vv'][M]<=0).mean()>.3: return 1
            np.savez_compressed(f,**{p:np.where(M,np.sqrt(np.clip(A[p],0,None)),0).astype('float16') for p in A}); return 0
        except Exception as e: print(i.id,repr(e)[:90],flush=True); return 2
    with ThreadPoolExecutor(12) as ex: r=list(ex.map(get,its))
    print(site,track,f'{w/100:.0f}x{h/100:.0f} km',len(T),'tanks ok',r.count(0),'edge',r.count(1),'fail',r.count(2),flush=True)
if __name__=='__main__':
    for a in sys.argv[1:] or TRACK: s,_,k=a.partition(':'); run(s,int(k) if k else None)
