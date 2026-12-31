"""Radar fill level per tank. The far inner wall and the roof form a corner that bounces radar back.
The more wall is exposed (the emptier the tank), the stronger that echo, and the further it sits from the satellite."""
import numpy as np,json,glob,pathlib,sys,pandas as pd
from pyproj import Transformer
from scipy.ndimage import map_coordinates
H=pathlib.Path(__file__).parent; D=H/'data'
def measure(key):
    site,track=key.split('_'); p=D/'sar'/key; info=json.load(open(p/'info.json')); b=info['bounds']; tr=Transformer.from_crs(4326,info['epsg'],always_xy=True)
    T=[t for t in json.load(open(D/f'tanks_{site}.json')) if t['diam']>=40 and t['round']>.9]
    lat=np.radians(np.mean([t['lat'] for t in T])); head=np.arcsin(np.clip(np.cos(np.radians(98.18))/np.cos(lat),-1,1)); az=(head+np.pi/2) if info['state']=='ascending' else (np.pi-head+np.pi/2)
    u=np.array([np.sin(az),np.cos(az)]); v=np.array([-u[1],u[0]])          # u points away from the satellite, along the ground
    G=[]
    for t in T:
        R=t['diam']/2; x,y=tr.transform(t['lon'],t['lat']); s=np.arange(-25,21,5.)
        # follow the curve of the far wall
        q=np.linspace(-.5*R,.5*R,7); e=np.sqrt(R*R-q*q); S=s[:,None]+e; X=x+S*u[0]+q*v[0]; Y=y+S*u[1]+q*v[1]
        c=np.arange(-.3*R,.31*R,5.); cx,cy=np.meshgrid(c,c)
        G.append(((b[3]-Y)/10-.5,(X-b[0])/10-.5,(b[3]-(y+cy))/10-.5,(x+cx-b[0])/10-.5))
    out=[]
    for f in sorted(glob.glob(str(p/'2*.npz'))):
        z=np.load(f); d=pathlib.Path(f).name[:10]; A={k:z[k].astype(float) for k in ('vv','vh')}
        for t,g in zip(T,G):
            r=[t['id'],d]
            for k in ('vv','vh'):
                P=map_coordinates(A[k],g[:2],order=1).mean(1); m=map_coordinates(A[k],g[2:],order=1).mean(); w=np.clip(P-m,0,None)
                r+=[P.max(),m,(w*np.arange(-25,21,5)).sum()/max(w.sum(),1e-6)]
            out.append(r)
    new=pd.DataFrame(out,columns=['id','t','vv','vv0','vvx','vh','vh0','vhx']); old=pd.read_csv(D/f'sar_{key}.csv',float_precision='round_trip'); new=new[~new.t.isin(set(old.t))]; pd.concat([old,new] if len(new) else [old],ignore_index=True).to_csv(D/f'sar_{key}.csv',index=False); print(key,len(T),len(out),'azimuth',round(np.degrees(az)))
if __name__=='__main__':
    for k in sys.argv[1:] or [p.name for p in (D/'sar').iterdir()]: measure(k)
