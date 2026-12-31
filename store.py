"""Keeps past measurements small enough for GitHub.
data/history holds one compressed file per past year and one per month of the current year; data/fixed.zip holds tank outlines and grids.
unpack: rebuild the working tables. pack: write only what changed, so each week adds very little."""
import sys,gzip,pathlib,datetime,zipfile
D=pathlib.Path(__file__).parent/'data'; S=D/'history'
def pack():
    yr=str(datetime.date.today().year); m={}
    for p in sorted([*D.glob('raw_*.csv'),*D.glob('sar_*.csv')]):
        L=p.read_text().splitlines(); k=L[0].split(',').index('t')
        for l in L[1:]:
            t=l.split(',')[k]; m.setdefault(t[:7] if t[:4]>=yr else t[:4],{}).setdefault((p.stem,L[0]),[]).append(l)
    S.mkdir(exist_ok=True); n=0
    for q,T in m.items():
        b=('\n'.join(x for (name,h),r in T.items() for x in [f'#{name}|{h}',*r])+'\n').encode(); f=S/f'{q}.csv.gz'
        if f.exists() and gzip.decompress(f.read_bytes())==b: continue
        f.write_bytes(gzip.compress(b,9,mtime=0)); n+=1
    for f in S.glob('*.csv.gz'):
        if f.name[:-7] not in m: f.unlink()          # months folded into their year
    print('history files written',n)
def unpack():
    zipfile.ZipFile(D/'fixed.zip').extractall(D); T={}
    for f in sorted(S.glob('*.csv.gz'),key=lambda f:f.name[:-7]):
        for l in gzip.decompress(f.read_bytes()).decode().splitlines():
            if l[0]=='#': name,h=l[1:].split('|',1); cur=T.setdefault(name,[h])
            else: cur.append(l)
    for n,r in T.items(): (D/f'{n}.csv').write_text('\n'.join(r)+'\n')
    print('history restored',len(T),'tables')
{'pack':pack,'unpack':unpack}[sys.argv[1]]()
