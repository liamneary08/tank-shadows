"""Whiting refinery heat: flares and hot units glow in Sentinel-2's short-wave infrared bands."""
import os,json,pathlib,numpy as np,rasterio,pandas as pd
from rasterio.windows import from_bounds
from rasterio.warp import transform_bounds
from pystac_client import Client
from concurrent.futures import ThreadPoolExecutor
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_MAX_RETRY='4',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif')
D=pathlib.Path(__file__).parent/'data'; BOX=(-87.500,41.655,-87.463,41.686)   # refinery only; steel mills lie east
c=Client.open('https://earth-search.aws.element84.com/v1')
its=[i for i in c.search(collections=['sentinel-2-l2a'],intersects={'type':'Point','coordinates':(-87.48,41.67)},datetime=str((pd.Timestamp.now()-pd.Timedelta(days=45)).date())+'/..',query={'eo:cloud_cover':{'lt':80}}).items() if '16TDM' in i.id]
def get(i):
    try:
        A={}
        for k in ['swir22','swir16','nir08','scl']:
            with rasterio.open(i.assets[k].href) as s: A[k]=s.read(1,window=from_bounds(*transform_bounds(4326,s.crs,*BOX),s.transform)).astype(float)
        p=i.properties; off=1000 if (p['s2:processing_baseline'] or '0')>='04.00' and not p['earthsearch:boa_offset_applied'] else 0
        a,b,n=[np.clip(A[k]-off,1,None) for k in ('swir22','swir16','nir08')]; hot=(a>1.15*b)&(a>1.3*n)&(a>3000)
        return dict(date=p['datetime'][:10],cloud=np.isin(A['scl'],[3,8,9,10]).mean(),hot=int(hot.sum()),glow=float(np.clip(a-b,0,None)[hot].sum()),max22=float(a.max()),p999=float(np.quantile(a,.999)),zero=float((A['swir22']==0).mean()))
    except Exception as e: return None
with ThreadPoolExecutor(8) as ex: r=[x for x in ex.map(get,its) if x]
old=pd.read_csv(D/'heat_whiting.csv',float_precision='round_trip'); d=pd.DataFrame(r); d=pd.concat([old,d[~d.date.isin(set(old.date))]] if len(d) else [old]).sort_values('date'); d.to_csv(D/'heat_whiting.csv',index=False); print(len(its),len(d)); print(d.describe().round(2).to_string())
