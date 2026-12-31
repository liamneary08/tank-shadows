"""Weekly summary: a share picture (app/card.png), the email text (weekly.md) and a news feed (app/feed.xml)."""
import json,pathlib,datetime as dt,html
from PIL import Image,ImageDraw,ImageFont
H=pathlib.Path(__file__).parent; A=H/'app'; SITE='https://liamneary08.github.io/tank-shadows/'
G=json.load(open(A/'gas.json')); D=json.load(open(A/'data.json')); W=json.load(open(A/'watch.json')); us=next(a for a in G['areas'] if a['id']=='us')
day=lambda s:dt.date.fromisoformat(s); fmt=lambda s:f'{day(s):%B} {day(s).day}'; c4=round(100*us['why']['4'][1]); ch=f"{'up' if c4>0 else 'down'} {abs(c4)} cents in four weeks" if c4 else 'the same as four weeks ago'
HEAD={'now':'Fill up now','wait':'Wait if you can','either':'No rush either way','none':'No call this week'}[us['call']]
pick=lambda k:[a for a in G['areas'] if a['call']==k and a['kind']!='Region']; nm=lambda L:', '.join(a['name'].replace('U.S. average','the U.S. average') for a in L)
now,wait=pick('now'),pick('wait'); un=[c for c in W['checks'] if c['unusual']]
# ---- picture
f=lambda w,s:ImageFont.truetype(str(H/f'fonts/archivo-{w}.ttf'),s); I=Image.new('RGB',(1200,630),'#0c3b44'); d=ImageDraw.Draw(I)
n=(dt.date.today()-day('2026-12-31')).days; T=json.load(open(A/'daily.json'))['list']; pic=Image.open(A/f'daily/{max(0,n)%len(T)+1:03d}.jpg').resize((630,630)); I.paste(pic,(660,0))
d.text((60,62),'Tank Shadows',font=f(700,34),fill='#cfe6e7'); d.text((60,150),'Gas prices this week',font=f(500,30),fill='#b5d3d6'); y=196
for line in ([HEAD] if d.textlength(HEAD,font=f(700,66))<560 else [' '.join(HEAD.split()[:2]),' '.join(HEAD.split()[2:])]): d.text((60,y),line,font=f(700,66),fill='#ff9a4d'); y+=74
d.text((60,y+24),f"U.S. average ${us['price']:.2f}, {ch.split(' in ')[0]}",font=f(500,31),fill='#fff'); d.text((60,y+64),'in four weeks' if c4 else '',font=f(500,31),fill='#fff')
d.text((60,540),'And how full is this oil tank?',font=f(700,31),fill='#cfe6e7'); I.save(A/'card.png',optimize=True)
# ---- email
L=[f'![Gas prices this week: {HEAD.lower()}]({SITE}card.png?w={G["week"]})','',f"**U.S. regular averaged ${us['price']:.2f} on {fmt(G['week'])}, {ch}.**",'']
if now: L.append(f"- **Fill up now:** {nm(now)}. Prices will likely rise 3 cents or more by {fmt(G['next'])}.")
if wait: L.append(f"- **Wait if you can:** {nm(wait)}. Prices will likely fall 3 cents or more by {fmt(G['next'])}.")
if not now and not wait: L.append(f"- No area is likely to move much by {fmt(G['next'])}.")
L+=[f"- **Cushing’s tanks:** {D['now']['cushing']:.1f} million barrels at the last official count. The latest radar pass says {D['radar'][-1][1]:.1f}.",f"- **Watch list:** "+('; '.join(f"{c['name']} looks unusual" for c in un)+'.' if un else 'nothing unusual.'),'',f'[See your area]({SITE}#fill) or [play Tank of the day]({SITE}#daily).','',
 'These are forecasts for area averages, and they are sometimes wrong. Not investment advice.']
(H/'weekly.md').write_text('\n'.join(L)); title=f"Week of {fmt(G['week'])}: gas at ${us['price']:.2f}"; (H/'weekly_title.txt').write_text(title)
# ---- feed: newest first, one entry per week
F=A/'feed.json'; E=[e for e in (json.load(open(F)) if F.exists() else []) if e['week']!=G['week']]; E=[dict(week=G['week'],title=title,made=dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),text=' '.join(x.lstrip('- ').replace('**','') for x in L[2:-4] if x))]+E; E=E[:52]; json.dump(E,open(F,'w'),ensure_ascii=False,indent=0)
e=html.escape; (A/'feed.xml').write_text('<?xml version="1.0" encoding="utf-8"?>\n<feed xmlns="http://www.w3.org/2005/Atom"><title>Tank Shadows</title><id>'+SITE+'</id><link href="'+SITE+'"/><link rel="self" href="'+SITE+'feed.xml"/><updated>'+E[0]['made']+'</updated><author><name>Tank Shadows</name></author>'+''.join(f"<entry><title>{e(x['title'])}</title><id>{SITE}#week-{x['week']}</id><link href=\"{SITE}#fill\"/><updated>{x['made']}</updated><content type=\"text\">{e(x['text'])}</content></entry>" for x in E)+'</feed>\n')
print(title,'|',HEAD)
