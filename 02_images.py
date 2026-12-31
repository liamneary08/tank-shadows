"""Download small Sentinel-2 windows (free, no key) around each site since 2019."""
import pandas as pd,os,json,pathlib,numpy as np,rasterio
from rasterio.windows import from_bounds
from pyproj import Transformer
from pystac_client import Client
from concurrent.futures import ThreadPoolExecutor
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_MAX_RETRY='4',GDAL_HTTP_RETRY_DELAY='1',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif')
D=pathlib.Path(__file__).parent/'data'
TILE={'cushing':'14SPE','whiting':'16TDM'}
def run(site):
    T=[t for t in json.load(open(D/f'tanks_{site}.json')) if t['diam']>=40]
    zone=int(TILE[site][:2]); tr=Transformer.from_crs(4326,32600+zone,always_xy=True)
    xy=np.array([tr.transform(t['lon'],t['lat']) for t in T])
    b=[np.floor((xy[:,0].min()-300)/60)*60,np.floor((xy[:,1].min()-300)/60)*60,np.ceil((xy[:,0].max()+300)/60)*60,np.ceil((xy[:,1].max()+300)/60)*60]
    out=D/'img'/site; out.mkdir(parents=True,exist_ok=True); json.dump(b,open(out/'bounds.json','w'))
    pt=(np.mean([t['lon'] for t in T]),np.mean([t['lat'] for t in T]))
    c=Client.open('https://earth-search.aws.element84.com/v1')
    its=[i for i in c.search(collections=['sentinel-2-l2a'],intersects={'type':'Point','coordinates':pt},datetime=str((pd.Timestamp.now()-pd.Timedelta(days=45)).date())+'/..',query={'eo:cloud_cover':{'lt':50}}).items() if TILE[site] in i.id]; seen=set(pd.read_csv(D/f'raw_{site}.csv',usecols=['t']).t)      # only images not measured yet
    print(site,'window km',(b[2]-b[0])/1e3,(b[3]-b[1])/1e3,'scenes',len(its),flush=True)
    def get(i):
        f=out/(i.id+'.npz')
        if f.exists() or i.properties['datetime'] in seen: return 0
        try:
            A={}
            for k in ['blue','green','red','nir','scl']:
                with rasterio.open(i.assets[k].href) as s:
                    A[k]=s.read(1,window=from_bounds(*b,s.transform),boundless=True,fill_value=0)
            p=i.properties
            if (A['red']==0).mean()>.3: return 1
            np.savez_compressed(f,**A,meta=json.dumps({k:p.get(k) for k in ['datetime','view:sun_azimuth','view:sun_elevation','view:azimuth','view:incidence_angle','eo:cloud_cover','s2:processing_baseline','earthsearch:boa_offset_applied']}))
            return 0
        except Exception as e: print(i.id,repr(e)[:100]); return 2
    with ThreadPoolExecutor(16) as ex: r=list(ex.map(get,its))
    print(site,'ok',r.count(0),'edge',r.count(1),'fail',r.count(2),flush=True)
if __name__=='__main__':
    for s in TILE: run(s)
