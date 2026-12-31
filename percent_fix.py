"""Correct the percent-full readings. Until December 31, 2026 they ran too high: Cushing read about 45% when official stocks were 26% of what its tanks hold.
Site totals use a line fitted to official Cushing stocks as a share of EIA shell capacity (97.7M barrels), 2019 to 2026. Single tanks use a curve that
matches 248 tanks measured in USDA aerial photos from 2021 and 2025. Both were learned at Cushing and are assumed to hold elsewhere, because every site is read the same way.
Barrel estimates at Cushing were always calibrated to official stocks and are not affected."""
import json,sys,pathlib,numpy as np
F=pathlib.Path(__file__).parent/'data/percent_fix.json'
def fix(sites):
    p=json.load(open(F)); a,b=p['site_line']; X,Y=p['tank_curve']; line=lambda v:None if v is None else int(round(min(100,max(0,a*v+b)))); tank=lambda v:None if v is None else int(round(float(np.interp(v,X,Y))))
    for s in sites:
        if s.get('pf'): continue
        s['pf']=1; s['qf']=[line(v) for v in s['qf']]
        for k in ('series','radar'): s[k]=[[r[0],line(r[1]),*r[2:]] for r in s[k]]
        for t in s['tanks']:
            if t['h']: t['h']=[tank(v) for v in t['h']]
    return sites
if __name__=='__main__':
    for f in sys.argv[1:]: S=fix(json.load(open(f))); json.dump(S,open(f,'w'),separators=(',',':'),allow_nan=False); print(f,[(s['id'],s['qf'][-1]) for s in S])
