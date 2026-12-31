"""Images for the extra sites: only pixels near tanks at least 50 m wide are kept, to save space."""
import pandas as pd,os,json,pathlib,sys,numpy as np,rasterio,collections
from rasterio.windows import from_bounds
from pyproj import Transformer
from pystac_client import Client
from concurrent.futures import ThreadPoolExecutor
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_MAX_RETRY='4',GDAL_HTTP_RETRY_DELAY='1',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif')
H=pathlib.Path(__file__).parent; D=H/'data'
def run(site,cloud=60):
    start=str((pd.Timestamp.now()-pd.Timedelta(days=45)).date()); seen=set(pd.read_csv(D/f'raw_{site}.csv',usecols=['t']).t); info=json.load(open(D/f'img/{site}/info.json'))
    T=[t for t in json.load(open(D/f'tanks_{site}.json')) if t['diam']>=50 and t['round']>.9]
    lon=np.array([t['lon'] for t in T]); lat=np.array([t['lat'] for t in T]); c=Client.open('https://earth-search.aws.element84.com/v1')
    its=list(c.search(collections=['sentinel-2-l2a'],intersects={'type':'Point','coordinates':(float(np.median(lon)),float(np.median(lat)))},datetime=f'{start}/..',query={'eo:cloud_cover':{'lt':cloud}}).items())
    best,epsg=info['tile'],info['epsg']; its=[i for i in its if i.id.split('_')[1]==best]      # same tile and grid as the saved history
    tr=Transformer.from_crs(4326,epsg,always_xy=True); x,y=tr.transform(lon,lat); b=[np.floor((x.min()-300)/60)*60,np.floor((y.min()-300)/60)*60,np.ceil((x.max()+300)/60)*60,np.ceil((y.max()+300)/60)*60]
    out=D/'img'/site; out.mkdir(parents=True,exist_ok=True); json.dump(b,open(out/'bounds.json','w')); pass
    h,w=int((b[3]-b[1])/10),int((b[2]-b[0])/10); M=np.zeros((h,w),bool); cx,cy=((x-b[0])/10).astype(int),((b[3]-y)/10).astype(int)
    for a,q,t in zip(cx,cy,T): k=int(t['diam']/20+10); M[max(0,q-k):q+k+1,max(0,a-k):a+k+1]=True
    j=np.argmax([np.hypot(cx-a,cy-q).__lt__(200).sum() for a,q in zip(cx,cy)]); r0,c0=max(0,min(h-512,cy[j]-256)),max(0,min(w-512,cx[j]-256))
    print(site,best,f'{w/100:.0f}x{h/100:.0f} km tanks {len(T)} scenes {len(its)}',flush=True)
    def get(i):
        f=out/(i.id+'.npz')
        if f.exists() or i.properties['datetime'] in seen: return 0
        try:
            A={}
            for k in ['blue','green','red','nir','scl']:
                with rasterio.open(i.assets[k].href) as s: A[k]=s.read(1,window=from_bounds(*b,s.transform),boundless=True,fill_value=0)
            I=(A['blue'].astype(float)+A['green']+A['red'])/3; p=i.properties
            if (I[M]==0).mean()>.4: return 1
            S=np.kron(A['scl'],np.ones((2,2),np.uint8))[:h,:w]
            np.savez_compressed(f,I=np.where(M,I,0).astype('uint16'),nir=A['nir'][r0:r0+512,c0:c0+512],scl=np.where(M,S,0),meta=json.dumps({k:p.get(k) for k in ['datetime','view:sun_azimuth','view:sun_elevation','eo:cloud_cover','s2:processing_baseline','earthsearch:boa_offset_applied']})); return 0
        except Exception as e: print(i.id,repr(e)[:90],flush=True); return 2
    with ThreadPoolExecutor(12) as ex: r=list(ex.map(get,its))
    print(site,'ok',r.count(0),'edge',r.count(1),'fail',r.count(2),flush=True)
for s in sys.argv[1:] or json.load(open(H/'sites.json')): run(s)
