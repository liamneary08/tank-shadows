"""Append every newly published number to app/archive.csv. Lines are never edited. Each line carries a fingerprint
(SHA-256) of itself plus the line before, so changing any old line breaks the chain."""
import csv,hashlib,json,pathlib,sys,datetime
H=pathlib.Path(__file__).parent; F=H/'app/archive.csv'; COL=['recorded_utc','method','site','measure','reading_date','value','low','high','official_then','official_date','fingerprint']
def rows(app,method):
    d=json.load(open(app/'data.json')); S=json.load(open(app/'sites.json')); o=[d['now']['cushing'],d['now']['cushing_date']]; x=d['radar'][-1]; h=x[2] if len(x)>2 else None
    out=[['cushing','stocks, million barrels',x[0],x[1],'' if h is None else round(x[1]-h,1),'' if h is None else round(x[1]+h,1),round(o[0],2),o[1]]]
    for s in S:
        y,m=int(s['q0'][:4]),3*(s['nq']-1); out.append([s['id'],f"percent full, Q{(m//3)%4+1} {y+m//12}",max(s['series'][-1][0],s['radar'][-1][0]),s['qf'][-1],'','','',''])
    return [[method if 'stocks' in r[1] else f'{method}, corrected percent',*r] for r in out]
def add(new,when=None):
    old=list(csv.reader(open(F)))[1:] if F.exists() else []; prev=old[-1][-1] if old else 'start'; last={(r[2],r[3]):r[1:-1] for r in old}; when=when or datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M'); n=0
    with open(F,'a',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        if not old: w.writerow(COL)
        for r in new:
            r=['' if v is None else str(v) for v in r]
            if last.get((r[1],r[2]))==r: continue
            line=[when,*r]; prev=hashlib.sha256((prev+'|'+'|'.join(line)).encode()).hexdigest()[:16]; w.writerow([*line,prev]); n+=1
    return n
def verify():
    prev='start'
    for i,r in enumerate(list(csv.reader(open(F)))[1:],1):
        prev=hashlib.sha256((prev+'|'+'|'.join(r[:-1])).encode()).hexdigest()[:16]
        if prev!=r[-1]: return f'chain broken at line {i}'
    return f'chain intact, {i} lines'
if __name__=='__main__':
    if len(sys.argv)>1: print('added',add(rows(pathlib.Path(sys.argv[1]),sys.argv[2])))
    else: print('added',add(rows(H/'app',json.load(open(H/'app/data.json'))['method'])))
    print(verify())
