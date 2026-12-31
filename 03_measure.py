"""Measure roof-shadow depth for each tank in each usable scene.
Forward model: draw the tank (sunlit roof, inner shadow of length L, outer ground shadow, ground)
at 2 m, blur to Sentinel-2 sharpness, and keep the L that best matches the pixels."""
import numpy as np,json,glob,pathlib,sys
import pandas as pd
from pyproj import Transformer
from scipy.ndimage import gaussian_filter
from skimage.registration import phase_cross_correlation
from multiprocessing import Pool
D=pathlib.Path(__file__).parent/'data'; H=14.6   # assumed shell height, m (48 ft, a common size)
STEP=2.0
def load(f):
    z=np.load(f); m=json.loads(str(z['meta'])); off=1000 if (m['s2:processing_baseline'] or '0')>='04.00' and not m['earthsearch:boa_offset_applied'] else 0
    if 'I' in z: return m,np.clip(z['I'].astype(float)-off,1,None),np.clip(z['nir'].astype(float)-off,1,None),z['scl']
    A={k:np.clip(z[k].astype(float)-off,1,None) for k in ['blue','green','red','nir']}
    return m,np.mean([A['blue'],A['green'],A['red']],0),A['nir'],np.kron(z['scl'],np.ones((2,2)))[:A['red'].shape[0],:A['red'].shape[1]]
def setup(site):
    b=json.load(open(D/f'img/{site}/bounds.json')); info=D/f'img/{site}/info.json'; new=info.exists(); epsg=json.load(open(info))['epsg'] if new else {'cushing':32614,'whiting':32616}[site]; tr=Transformer.from_crs(4326,epsg,always_xy=True)
    T=[t for t in json.load(open(D/f'tanks_{site}.json')) if t['diam']>=(50 if new else 40) and t['round']>.9]
    for t in T:
        x,y=tr.transform(t['lon'],t['lat']); t['c']=(x-b[0])/10; t['r']=(b[3]-y)/10
    return T
def scene(a):
    f,T,ref=a; m,I,N,scl=load(f)
    if scl.shape!=I.shape: scl=np.pad(scl,((0,I.shape[0]-scl.shape[0]),(0,I.shape[1]-scl.shape[1])),mode='edge')
    bad=np.isin(scl,[0,1,3,8,9,10])
    try: sh=phase_cross_correlation(ref,np.log(N),upsample_factor=20)[0]
    except Exception: sh=np.zeros(2)
    if np.abs(sh).max()>2: sh=np.zeros(2)
    az,el=np.radians(m['view:sun_azimuth']),np.radians(m['view:sun_elevation']); sx,sy=np.sin(az),np.cos(az); out=[]
    for t in T:
        R=t['diam']/2; c,r=t['c']-sh[1],t['r']-sh[0]; w=int(R/10+4); c0,r0=int(c)-w,int(r)-w; n=2*w+1
        if c0<0 or r0<0 or c0+n>I.shape[1] or r0+n>I.shape[0]: continue
        # cloud test: SCL calls bright roofs cloud, so look only at the ring round the tank
        pr,pc=np.mgrid[r0:r0+n,c0:c0+n]; X=(pc+.5-c)*10; Y=-(pr+.5-r)*10; rr=np.hypot(X,Y)
        ring=(rr>R+15)&(rr<R+45); P=I[r0:r0+n,c0:c0+n]
        cl=bad[r0:r0+n,c0:c0+n][ring].mean() if ring.any() else 1
        use=rr<R+14; k=int(10/STEP); g=(np.arange(n*k)+.5)*STEP
        gx=c0*10+g-c*10; gy=-(r0*10+g-r*10); GX,GY=np.meshgrid(gx,gy); disc=np.hypot(GX,GY)<R
        def px(M): return gaussian_filter(M.astype(float),4.5/STEP).reshape(n,k,n,k).mean((1,3))[use]
        Lx=H/np.tan(el); ext=(~disc)&(np.minimum.reduce([np.hypot(GX+q*Lx*sx,GY+q*Lx*sy) for q in np.linspace(0.1,1,8)])<R)
        E=px(ext);Gd=px(~disc&~ext);y=P[use]; best=None; errs=[]
        Ls=np.linspace(0,Lx,16)
        for L in Ls:
            lit=disc&(np.hypot(GX+L*sx,GY+L*sy)<R); S=px(disc&~lit)
            A=np.c_[px(lit)+.22*S,E,Gd]; co,_,_,_=np.linalg.lstsq(A,y,rcond=None); e=((A@co-y)**2).mean(); errs.append(e)
            if best is None or e<best[0]: best=(e,L,co)
        i=int(np.argmin(errs)); L=Ls[i]
        if 0<i<15:
            a_,b_,c_=errs[i-1:i+2]; den=a_-2*b_+c_
            if den>0: L+=.5*(a_-c_)/den*(Ls[1]-Ls[0])
        out.append((t['id'],m['datetime'],1-L/Lx,best[0]/max(y.var(),1),cl,best[2][0],np.degrees(el),*sh))
    return out
if __name__=='__main__':
    for s in sys.argv[1:] or ['cushing','whiting']:
        T=setup(s); fs=sorted(glob.glob(str(D/f'img/{s}/*.npz')),key=lambda f:f.split('_')[-4])
        M=[json.loads(str(np.load(f)['meta'])) for f in fs]
        ref=np.load(D/f'ref_{s}.npz')['ref']      # saved alignment picture
        old=pd.read_csv(D/f'raw_{s}.csv',float_precision='round_trip') if (D/f'raw_{s}.csv').exists() else None      # measure only images not seen before
        if old is not None: seen=set(old.t); fs=[f for f,q in zip(fs,M) if q['datetime'] not in seen]
        with Pool() as p: res=[x for o in p.imap_unordered(scene,[(f,T,ref) for f in fs],chunksize=4) for x in o]
        d=pd.DataFrame(res,columns=['id','t','fill','misfit','cloud','roof','sunel','shr','shc']); print(s,'new images',len(fs)); d=d if old is None else pd.concat([old,d],ignore_index=True); d.to_csv(D/f'raw_{s}.csv',index=False); print(s,len(T),len(d),d.describe().round(3).to_string())
