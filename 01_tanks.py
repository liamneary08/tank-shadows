"""Pull storage-tank outlines from OpenStreetMap for every site."""
import requests,json,math,pathlib,time
from shapely.geometry import Polygon
H=pathlib.Path(__file__).parent; D=H/'data'; D.mkdir(exist_ok=True)
HOSTS=['https://overpass.private.coffee/api/interpreter','https://overpass-api.de/api/interpreter','https://maps.mail.ru/osm/tools/overpass/api/interpreter','https://overpass.kumi.systems/api/interpreter']
SITES={'cushing':[35.90,-96.80,36.00,-96.70],'whiting':[41.62,-87.53,41.69,-87.42],**{k:v['box'] for k,v in json.load(open(H/'sites.json')).items()}}
for s,b in SITES.items():
    if (D/f'tanks_{s}.json').exists(): continue
    B=f'({b[0]},{b[1]},{b[2]},{b[3]})'; q=f'[out:json][timeout:50];(way["man_made"="storage_tank"]{B};way["building"="storage_tank"]{B};);out geom tags;'
    for a in range(8):
        try: r=requests.post(HOSTS[a%len(HOSTS)],data={'data':q},headers={'User-Agent':'student-oil-storage-project/0.2'},timeout=60)
        except requests.RequestException as e: print(s,'retry',type(e).__name__,flush=True); continue
        if r.ok: break
        time.sleep(5)
    r.raise_for_status(); out=[]
    for w in r.json()['elements']:
        g=w['geometry']
        if len(g)<4: continue
        la=sum(p['lat'] for p in g[:-1])/(len(g)-1); lo=sum(p['lon'] for p in g[:-1])/(len(g)-1); k=111320; cs=math.cos(math.radians(la))
        P=Polygon([((p['lon']-lo)*k*cs,(p['lat']-la)*k) for p in g]); c=P.centroid
        if P.area<50: continue
        out.append(dict(id=w['id'],lat=la+c.y/k,lon=lo+c.x/(k*cs),diam=2*math.sqrt(P.area/math.pi),round=4*math.pi*P.area/P.length**2,tags=w.get('tags',{})))
    json.dump(out,open(D/f'tanks_{s}.json','w')); d=[t['diam'] for t in out if t['round']>.9]; print(f"{s:11s} all {len(out):4d}  >=40m {sum(x>=40 for x in d):4d}  >=55m {sum(x>=55 for x in d):4d}",flush=True); time.sleep(3)
