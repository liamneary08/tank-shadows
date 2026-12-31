// Pages and interactive tools. Shared helpers and data come from index.html through window.TS.
{
const TS=window.TS,{$,el,T,day,sg,ramp,qlab,G,note}=TS,SITE=TS.local||/^(localhost|127\.)/.test(location.hostname)?'https://liamneary08.github.io/tank-shadows/':location.origin+location.pathname,DAY=864e5;
const store={get(k,d){try{return JSON.parse(localStorage.getItem(k))??d}catch{return d}},set(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch{}}};
const copy=(t,m,ok)=>navigator.clipboard.writeText(t).then(()=>{$(m).textContent=ok}).catch(()=>{$(m).textContent='Your browser blocked copying.'});
const iso=t=>new Date(t).toISOString().slice(0,10),f1=v=>v.toFixed(1),make=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const closest=(A,t)=>A.reduce((a,b)=>Math.abs(T(b[0])-t)<Math.abs(T(a[0])-t)?b:a);

// ---- pages: each tab is its own page with its own address
const ALIAS={tools:'claims',accuracy:'record',shadow:'how',radar:'how',limits:'how',near:'gas',list:'claims'};let page='home',seen='';
const parse=()=>{const[a,b]=location.hash.slice(1).split('?'),k=ALIAS[a]||a;return[$('pg-'+k)?k:'home',new URLSearchParams(b||'')]};
function route(first){const[k,args]=parse();page=k;document.querySelectorAll('.pg').forEach(p=>p.classList.toggle('on',p.id==='pg-'+k));
 document.querySelectorAll('nav a[data-p]').forEach(a=>{const on=a.dataset.p===k;if(on)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current')});
 document.title=k==='home'?'Tank Shadows':`${$('pg-'+k).dataset.t}, Tank Shadows`;menu(false);scrollTo(0,0);TS.onroute?.(k);if(TS.D)open_(args)}
function open_(args){TS.redraw?.();extra();const key=location.hash;if(key===seen)return;
 if(page==='claims'&&args.get('date')&&TS.CR){seen=key;if(/^\d{4}-\d\d-\d\d$/.test(args.get('date'))&&Number.isFinite(+args.get('stocks')))TS.setClaim(args.get('date'),+args.get('stocks'))}
 if(page==='fraud'&&/^\d{1,9}$/.test(args.get('round')||'')&&TS.CR){seen=key;round(+args.get('round'))}}
const extra=TS.extra=()=>{if(!TS.D)return;if(page==='fraud')fdraw();if(page==='beat')pdraw()};TS.page=()=>page;
const menu=o=>{$('nav').classList.toggle('open',o);$('menu').setAttribute('aria-expanded',o);$('menu').textContent=o?'Close':'Menu'};
$('menu').addEventListener('click',()=>menu(!$('nav').classList.contains('open')));addEventListener('keydown',e=>{if(e.key==='Escape'&&$('nav').classList.contains('open')){menu(false);$('menu').focus()}});
$('nav').addEventListener('click',e=>{if(e.target.closest('a'))menu(false)});addEventListener('hashchange',()=>route());

// ---- one claim against the radar
function judge(ds,v){const P=TS.D.radar.filter(d=>d[2]!=null),t=T(ds),n=closest(P,t),gap=Math.round(Math.abs(T(n[0])-t)/DAY),o=closest(TS.D.official,t),off=Math.abs(T(o[0])-t)<=4*DAY?o:null;
 if(!(gap<=TS.CR.max_days))return{r:'Can’t tell',k:'none',pass:n[0],gap,off};const lo=n[1]-n[2],hi=n[1]+n[2];
 return{r:v>hi+1e-9?'Higher than the evidence supports':v<lo-1e-9?'Lower than the evidence supports':'Consistent',k:v>hi+1e-9?'high':v<lo-1e-9?'low':'ok',pass:n[0],lo,hi,est:n[1],off}}
$('clink').addEventListener('click',()=>{const d=$('cdate').value,v=parseFloat($('cval').value);if(!d||!Number.isFinite(v)){$('cmsg').textContent='Enter a date and a number first.';return}copy(`${SITE}#claims?date=${d}&stocks=${v}`,'cmsg','Link copied. It opens the public site with this claim filled in.')});

// ---- a list of claims
function cells(line,sep){const o=[];let c='',q=false;for(let i=0;i<line.length;i++){const x=line[i];if(q){if(x==='"'){if(line[i+1]==='"'){c+='"';i++}else q=false}else c+=x}else if(x==='"')q=true;else if(x===sep){o.push(c.trim());c=''}else c+=x}o.push(c.trim());return o}
function toDate(s){let m;const ok=(y,mo,d)=>{const t=Date.UTC(y,mo-1,d),x=new Date(t);return x.getUTCMonth()===mo-1&&x.getUTCDate()===d&&y>1980&&y<2100?iso(t):null};
 if(m=s.match(/^(\d{4})-(\d{1,2})-(\d{1,2})(?:[T ].*)?$/))return ok(+m[1],+m[2],+m[3]);if(m=s.match(/^(\d{1,2})\/(\d{1,2})\/(\d{2}|\d{4})$/))return ok(+m[3]+(m[3].length===2?2000:0),+m[1],+m[2]);
 if(/^[A-Za-z]{3,9}\.? \d{1,2},? \d{4}$/.test(s)){const t=Date.parse(s+' UTC');return Number.isFinite(t)?iso(t):null}return null}
const toNum=s=>{const x=s.replace(/[$,\s]/g,'');return /^-?\d*\.?\d+(e\d+)?$/i.test(x)?parseFloat(x):null};
function readList(text){const L=text.split(/\r?\n/).filter(l=>l.trim()),sep=['\t',';',','].find(s=>L.some(l=>l.includes(s)))||',',R=L.map(l=>cells(l,sep)),w=Math.max(0,...R.map(r=>r.length)),count=(c,f)=>R.filter(r=>r[c]!=null&&r[c]!==''&&f(r[c])!=null).length;
 let dc=-1,vc=-1,b=0;for(let c=0;c<w;c++){const n=count(c,toDate);if(n>b){b=n;dc=c}}b=0;for(let c=0;c<w;c++)if(c!==dc){const n=count(c,toNum);if(n>b){b=n;vc=c}}
 if(dc<0||vc<0)return null;const nc=[...Array(w).keys()].find(c=>c!==dc&&c!==vc&&R.some(r=>r[c]&&toNum(r[c])==null)),rows=[],bad=[];
 R.forEach((r,i)=>{const d=toDate(r[dc]||''),v=toNum(r[vc]||'');if(d&&v!=null&&v>=0)rows.push({name:nc!=null?r[nc]||'':'',d,v});else if(!(i===0&&!d))bad.push(i+1)});return{rows,bad}}
let LR=null;
function runList(){const p=readList($('ltext').value),tb=$('ltab');tb.replaceChildren();LR=null;$('lmsg').textContent='';const say=(a,b,c)=>{$('lsum').textContent=a;$('lwhy').textContent=b||'';$('lnote').textContent=c||''};
 if(!p||!p.rows.length){say('Nothing to test yet','Add rows with a date and a stock level, such as 2026-12-25, 25.4.');outs();return}
 const all=p.rows.length,rows=p.rows.slice(0,500),u=$('lunit').value,s=[...rows.map(r=>r.v)].sort((a,b)=>a-b),mid=s[s.length>>1],k=u!=='auto'?+u:mid>1e5?1e-6:mid>200?1e-3:1,un={1:'million barrels',0.001:'thousand barrels',0.000001:'barrels'}[k];
 rows.forEach(r=>{r.m=r.v*k;Object.assign(r,judge(r.d,r.m))});const n=x=>rows.filter(r=>r.k===x).length,hi=n('high'),lo=n('low'),no=n('none'),t=rows.length-no,ex=t*TS.CR.honest_flagged/100;
 LR={rows,un,hi,lo,no,t,ex,bad:p.bad};say(hi?`${hi} of ${t} claim${t===1?'':'s'} look${hi===1?'s':''} too high`:t?'No claims look too high':'None of these can be tested',
  `${n('ok')} consistent, ${hi} higher than the evidence supports, ${lo} lower, ${no} can’t tell.`,(t?`Even if every claim were honest, this test would question about ${ex<1?'5% of them':Math.round(ex)+' of '+t}. Claims near the same radar pass share the same evidence. `:'')+`Read as ${un}.`+(p.bad.length?` Skipped ${p.bad.length} line${p.bad.length===1?'':'s'} I couldn’t read: ${p.bad.slice(0,8).join(', ')}${p.bad.length>8?' and more':''}.`:'')+(all>500?` Only the first 500 of ${all} rows were tested.`:''));
 rows.forEach(r=>{const tr=make('tr');[r.name,day(r.d),f1(r.m),day(r.pass),r.lo!=null?`${f1(r.lo)} to ${f1(r.hi)}`:`None within ${TS.CR.max_days} days`,r.off?f1(r.off[1]):'None',r.r].forEach((v,i)=>tr.append(make('td',i===6&&(r.k==='high'||r.k==='low')?'flag':'',v)));tb.append(tr)});
 $('wphead').replaceChildren(...head().map(([a,b])=>{const q=make('p');q.append(make('b','',a+': '),b);return q}));outs()}
const outs=()=>['ldown','lprint','lcopy'].forEach(i=>$(i).disabled=!LR);
const head=()=>[['Workpaper','Comparison of claimed Cushing crude stocks with satellite radar evidence'],['Prepared by','____________________'],['Reviewed by','____________________'],['Date prepared',day(iso(Date.now()-new Date().getTimezoneOffset()*6e4))],
 ['Purpose','Test whether claimed stock levels are consistent with independent radar evidence'],['Evidence',`Tank Shadows radar method ${TS.D.method}, from Copernicus Sentinel-1, calibrated on earlier EIA figures, through ${day(TS.D.radar.at(-1)[0])}`],
 ['Procedure',`Each claim was compared with the likely range from the nearest radar pass within ${TS.CR.max_days} days`],['Track record',`On ${TS.CR.weeks} past weeks, the test questioned ${TS.CR.honest_flagged}% of official figures and caught ${TS.CR.caught['10']}%, ${TS.CR.caught['20']}% and ${TS.CR.caught['30']}% of claims inflated by 10%, 20% and 30%`],
 ['Results',`${LR.rows.length} claims: ${LR.rows.length-LR.hi-LR.lo-LR.no} consistent, ${LR.hi} higher, ${LR.lo} lower, ${LR.no} can’t tell. Entered in ${LR.un}`],['Limits','Radar speaks to whether the oil appears to be there. It says nothing about ownership, quality or value. An exception is a reason to follow up, not proof of error or fraud']];
const safe=v=>{v=String(v);if(/^[=+\-@\t]/.test(v)&&toNum(v)==null)v="'"+v;return /[",\n]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v};
const sheet=()=>[...head().map(r=>r.map(safe).join(',')),'',['Name','Date','Claim (million barrels)','Radar pass','Range low','Range high','Official figure','Result'].join(','),...LR.rows.map(r=>[r.name,r.d,r.m.toFixed(2),r.pass,r.lo!=null?f1(r.lo):'',r.hi!=null?f1(r.hi):'',r.off?r.off[1].toFixed(2):'',r.r].map(safe).join(','))].join('\r\n');
function example(){const O=TS.D.official,n=O.length,X=[[2,1],[7,1],[13,1.28],[20,1],[26,.99],[33,1.35],[41,1],[50,1.12]];$('ltext').value='Name,Date,Claimed stocks\n'+X.map(([b,k],i)=>{const o=O[n-1-b];return`Report ${'ABCDEFGH'[i]},${o[0]},${f1(o[1]*k)}`}).join('\n');$('lunit').value='auto';runList();$('lmsg').textContent='This is a made-up example: three of these eight were inflated.'}
$('lrun').addEventListener('click',runList);$('lex').addEventListener('click',example);$('lclr').addEventListener('click',()=>{$('ltext').value='';$('lfile').value='';runList();$('ltext').focus()});
$('lfile').addEventListener('change',e=>{const f=e.target.files[0];if(!f)return;if(f.size>2e6){$('lmsg').textContent='That file is over 2 MB. Try a smaller one.';return}f.text().then(t=>{if(/^PK/.test(t)){$('lmsg').textContent='That looks like an Excel file. In Excel, use Save As and pick CSV, then open that.';return}$('ltext').value=t.replace(/^\ufeff/,'').trim();runList()})});
$('lcopy').addEventListener('click',()=>copy(sheet(),'lmsg','Copied. Paste it into a text file or spreadsheet.'));$('lprint').addEventListener('click',()=>print());
$('ldown').addEventListener('click',()=>{const a=make('a');a.href=URL.createObjectURL(new Blob(['\ufeff'+sheet()],{type:'text/csv'}));a.download='tank-shadows-workpaper.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5e3)});

// ---- then and now
function csetup(){$('csite').replaceChildren(...TS.S.map(s=>new Option(s.name,s.id)));csel()}
function csel(){const s=TS.S.find(x=>x.id===$('csite').value),o=()=>s.qf.map((v,i)=>new Option(qlab(s,i),i)).filter((x,i)=>s.qf[i]!=null).reverse();$('cfrom').replaceChildren(...o());$('cto').replaceChildren(...o());const last=+$('cto').options[0].value;$('cto').value=last;$('cfrom').value=[...$('cfrom').options].some(x=>+x.value===last-4)?last-4:$('cfrom').options[$('cfrom').options.length-1].value;['cimg1','cimg2'].forEach(i=>{$(i).src=`img/${s.id}.jpg`;$(i).alt='Satellite view of '+s.name});cmp()}
function cmp(){const s=TS.S.find(x=>x.id===$('csite').value),a=+$('cfrom').value,b=+$('cto').value,M=s.tanks.map((t,i)=>({t,i,d:t.h&&t.h[a]!=null&&t.h[b]!=null?t.h[b]-t.h[a]:null})).filter(x=>x.d!=null);
 M.forEach(x=>x.k=x.d/100*x.t.c);const up=M.filter(x=>x.k>0).sort((x,y)=>y.k-x.k).slice(0,5),dn=M.filter(x=>x.k<0).sort((x,y)=>x.k-y.k).slice(0,5),num=new Map([...up.map((x,i)=>[x.i,i+1]),...dn.map((x,i)=>[x.i,up.length+i+1])]);
 const d=s.qf[b]-s.qf[a];$('csum').textContent=a===b?'Pick two different quarters':d===0?`About as full as in ${qlab(s,a)}`:`${Math.abs(d)} points ${d>0?'fuller':'emptier'} than in ${qlab(s,a)}`;$('cgrade').textContent=`Readable tanks went from ${s.qf[a]}% to ${s.qf[b]}% full. ${G[s.grade]}. ${note(s)}`;
 [['csvg1',a,'ca'],['csvg2',b,'cb']].forEach(([id,q,c])=>{$(c).textContent=`${qlab(s,q)}: ${s.qf[q]}% full`;const v=$(id);v.replaceChildren();s.tanks.forEach((t,i)=>{const n=num.get(i),x=t.x*534,y=t.y*432,r=t.h?Math.max(4.2,t.d/20):2.4;el(v,'circle',{cx:x,cy:y,r,fill:t.h&&t.h[q]!=null?ramp(t.h[q]):'transparent',stroke:n?'#ff8a1f':t.h?'#fff':'rgba(255,255,255,.6)','stroke-width':n?2.5:1})});
  s.tanks.forEach((t,i)=>{const n=num.get(i);if(n){const x=Math.min(520,t.x*534+9),y=Math.max(14,t.y*432-6);el(v,'text',{x,y,style:'font-size:17px;font-weight:700;fill:#fff;stroke:#04161b;stroke-width:4px;paint-order:stroke'},n)}})});
 const list=(id,A,o)=>{$(id).start=o+1;$(id).replaceChildren(...(A.length?A.map(x=>make('li','',`${x.t.h[a]}% to ${x.t.h[b]}%, about ${sg(x.k)} thousand barrels (${x.t.d} m wide)`)):[make('li','','None')]))};list('cup',up,0);list('cdn',dn,up.length)}
$('csite').addEventListener('change',csel);['cfrom','cto'].forEach(i=>$(i).addEventListener('change',cmp));

// ---- find the fraud
let FR=null;const rng=s=>()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
function deal(seed){const r=rng(seed),O=TS.D.official.filter(o=>o[0]>='2023'&&o[0]<'2027'),i0=Math.floor(r()*(O.length-46)),n=3+Math.floor(r()*4),bad=new Map();
 if(r()<.5){const s=2+Math.floor(r()*(15-n));for(let i=0;i<n;i++)bad.set(s+i,.1+.27*(i+1)/n)}else while(bad.size<n)bad.set(Math.floor(r()*16),.13+r()*.24);
 return{n,rep:[...Array(16)].map((_,i)=>{const o=O[i0+3*i],x=bad.get(i)||0;return{d:o[0],true:o[1],v:+(o[1]*(1+x)).toFixed(1),x,j:null,on:false}})}}
function round(seed){FR={seed,left:6,done:false,...deal(seed)};$('fres').hidden=true;$('fmsg').textContent='';fpaint()}
function fpaint(){$('fleft').textContent=`${FR.left} radar check${FR.left===1?'':'s'} left`;const c=FR.rep.filter(x=>x.on).length;$('fch').textContent=`${c} challenged`;$('fsub').disabled=FR.done;
 $('freps').replaceChildren(...FR.rep.map((x,i)=>{const li=make('li','rep'+(x.on?' on':'')),b=make('div','btns');li.append(make('span','small',day(x.d)),make('b','',`${f1(x.v)}M barrels`));
  li.append(make('p','',FR.done?(x.x?`Inflated by ${Math.round(100*x.x)}%. True figure ${f1(x.true)}M`:'Honest'):x.j?(x.j.k==='none'?'No radar pass close enough':`Radar says ${f1(x.j.lo)} to ${f1(x.j.hi)}M`):' '));
  if(FR.done)li.append(make('p',x.x&&!x.on||!x.x&&x.on?'flag':'',x.x?(x.on?'You caught it':'You missed it'):(x.on?'Wrongly challenged':'Rightly left alone')));
  else{const k=make('button','','Check radar'),g=make('button','',x.on?'Challenged':'Challenge');k.type=g.type='button';k.disabled=!!x.j||!FR.left;k.setAttribute('aria-label',`Check radar for ${day(x.d)}`);g.setAttribute('aria-pressed',x.on);g.setAttribute('aria-label',`Challenge the ${day(x.d)} report`);k.dataset.a='k'+i;g.dataset.a='g'+i;
   k.addEventListener('click',()=>{x.j=judge(x.d,x.v);FR.left--;again('g'+i)});g.addEventListener('click',()=>{x.on=!x.on;again('g'+i)});b.append(k,g);li.append(b)}return li}));fdraw();ftally()}
const again=a=>{fpaint();document.querySelector(`#freps [data-a="${a}"]`)?.focus({preventScroll:true})};
function fdraw(){const s=$('fsvg'),W=s.clientWidth,H=230;if(!W||!FR)return;s.replaceChildren();const R=FR.rep,all=R.flatMap(x=>[x.v,x.true,x.j?.hi??x.v]),top=Math.ceil(Math.max(...all)/10)*10,tk=[];for(let k=0;k<=top;k+=top>40?20:10)tk.push(k);const a=T(R[0].d),b=T(R[15].d),[x,y]=TS.axes(s,W,H,{l:34,r:14,t:10,b:28},a,b,0,top,tk,v=>v);
 R.forEach(r=>{if(r.j&&r.j.k!=='none')el(s,'rect',{x:x(T(r.d))-7,y:y(r.j.hi),width:14,height:y(r.j.lo)-y(r.j.hi),fill:'var(--rad)','fill-opacity':.35})});el(s,'path',{d:'M'+R.map(r=>x(T(r.d))+' '+y(r.v)).join('L'),fill:'none',stroke:'var(--dim)','stroke-width':1.5});
 if(FR.done)el(s,'path',{d:'M'+R.map(r=>x(T(r.d))+' '+y(r.true)).join('L'),fill:'none',stroke:'var(--blue)','stroke-width':2,'stroke-dasharray':'5 4'});R.forEach(r=>el(s,'circle',{cx:x(T(r.d)),cy:y(r.v),r:r.on?7:5.5,fill:r.on?'var(--bg)':'var(--ink)',stroke:'var(--ink)','stroke-width':r.on?3.5:0}));el(s,'text',{x:34,y:H-6},day(R[0].d));el(s,'text',{x:W-14,y:H-6,'text-anchor':'end'},day(R[15].d))}
function fscore(){const R=FR.rep,hit=R.filter(x=>x.x&&x.on).length,wrong=R.filter(x=>!x.x&&x.on).length,s=Math.max(0,Math.round(100*hit/FR.n-15*wrong)),J=R.map(x=>judge(x.d,x.v).k==='high'),jh=R.filter((x,i)=>x.x&&J[i]).length,jw=R.filter((x,i)=>!x.x&&J[i]).length;FR.done=true;
 $('fres').hidden=false;$('fver').textContent=`You scored ${s} of 100`;$('fwhy').textContent=`You caught ${hit} of ${FR.n} inflated reports and wrongly challenged ${wrong} honest one${wrong===1?'':'s'}. Each wrong challenge costs 15 points. Checking all 16 against the radar and challenging only what it flags would have caught ${jh} and wrongly challenged ${jw}. The dashed line shows the true figures.`;
 const t=store.get('ts-fraud',{n:0,best:0,sum:0});store.set('ts-fraud',{n:t.n+1,best:Math.max(t.best,s),sum:t.sum+s});fpaint();$('fres').scrollIntoView({block:'nearest'})}
function ftally(){const t=store.get('ts-fraud',{n:0});$('ftally').textContent=(t.n?`Rounds played: ${t.n}. Best score: ${t.best}. Average: ${Math.round(t.sum/t.n)}. `:'')+'Tip: a sudden jump that doesn’t fit the trend is worth a check. So is a slow climb.'}
$('fsub').addEventListener('click',fscore);$('fnew').addEventListener('click',()=>round(1+Math.floor(Math.random()*999999)));$('fshare').addEventListener('click',()=>copy(`${SITE}#fraud?round=${FR.seed}`,'fmsg','Link copied. A friend will get the same 16 reports.'));

// ---- beat the radar
let PR=null;const lastPass=t=>TS.D.radar.filter(d=>T(d[0])<=t).at(-1);
function bset(){const O=TS.D.official,o=O.at(-1),w=iso(T(o[0])+7*DAY),shut=T(w)+5*DAY+14.5*36e5,G_=store.get('ts-guess',{}),late=Date.now()>shut,ps=lastPass(Date.now());
 $('bq').textContent=late?`The figure for the week ending ${day(w)} should be out by now. It appears here after the next Thursday refresh, and then you can guess the next one.`:`What will the EIA report for the week ending ${day(w)}? The last figure was ${f1(o[1])}, and the latest radar pass on ${day(ps[0])} says ${f1(ps[1])}. Guesses close Wednesday, ${new Date(shut).toLocaleString('en-US',{month:'short',day:'numeric',hour:'numeric',minute:'2-digit',timeZoneName:'short'})}.`;
 $('bform').hidden=late;if(!late&&$('bg').value==='')$('bg').value=G_[w]?G_[w].g:f1(o[1]);$('bmsg').textContent=G_[w]?`Your saved guess: ${f1(G_[w].g)}`:'';
 const H=Object.entries(G_).map(([k,g])=>({k,...g,a:O.find(x=>x[0]===k)?.[1]})).filter(x=>x.a!=null).sort((a,b)=>a.k<b.k?1:-1),box=$('bhist');box.replaceChildren();if(H.length){let y=0;H.forEach(x=>{x.y=Math.abs(x.g-x.a);x.r=Math.abs(x.radar-x.a);x.l=Math.abs(x.last-x.a);if(x.y<=Math.min(x.r,x.l))y++});box.append(make('p','',`You were closest in ${y} of ${H.length} scored week${H.length===1?'':'s'}.`));const u=make('ul','mov');H.slice(0,10).forEach(x=>u.append(make('li','',`${day(x.k)}: official ${f1(x.a)}. You missed by ${f1(x.y)}, radar by ${f1(x.r)}, last figure by ${f1(x.l)}.`)));box.append(u)}
 $('bsave').onclick=()=>{const v=parseFloat($('bg').value);if(!Number.isFinite(v)||v<0||v>100){$('bmsg').textContent='Enter a number between 0 and 100.';return}if(Date.now()>shut){bset();return}const g=store.get('ts-guess',{});g[w]={g:v,last:o[1],radar:ps[1],made:iso(Date.now())};store.set('ts-guess',g);$('bmsg').textContent=store.get('ts-guess',{})[w]?`Saved: ${f1(v)}. You can change it until guesses close.`:'Your browser wouldn’t save it.'}}
function pnew(){const O=TS.D.official;let i,p,n=0;do{i=O.findIndex(o=>o[0]>='2023')+Math.floor(Math.random()*(O.length-O.findIndex(o=>o[0]>='2023')));p=TS.D.radar.filter(d=>T(d[0])<=T(O[i][0])+4*DAY&&T(d[0])>=T(O[i-10][0]))}while((!p.length||T(p.at(-1)[0])<T(O[i][0])-6*DAY)&&n++<60);
 PR={i,p,done:false};$('pg').value=f1(O[i-1][1]);$('pq').textContent=`What was the official figure for the week ending ${day(O[i][0])}? The week before was ${f1(O[i-1][1])}.`;$('pver').textContent='';$('pwhy').textContent='';$('pgo').disabled=false;pdraw();ptally()}
function pdraw(){const s=$('psvg'),W=s.clientWidth,H=200;if(!W||!PR)return;s.replaceChildren();const O=TS.D.official.slice(PR.i-10,PR.i+(PR.done?1:0)),V=[...O.map(o=>o[1]),...PR.p.flatMap(d=>[d[1]-(d[2]||0),d[1]+(d[2]||0)])],lo=Math.max(0,Math.floor(Math.min(...V)/5)*5),hi=Math.ceil(Math.max(...V)/5)*5,tk=[];for(let k=lo;k<=hi;k+=hi-lo>20?10:5)tk.push(k);const a=T(TS.D.official[PR.i-10][0]),b=T(TS.D.official[PR.i][0])+4*DAY,[x,y]=TS.axes(s,W,H,{l:32,r:12,t:10,b:28},a,b,lo,hi,tk,v=>v);
 PR.p.forEach(d=>{if(d[2])el(s,'line',{x1:x(T(d[0])),x2:x(T(d[0])),y1:y(d[1]-d[2]),y2:y(d[1]+d[2]),stroke:'var(--rad)','stroke-opacity':.35,'stroke-width':8});el(s,'circle',{cx:x(T(d[0])),cy:y(d[1]),r:4,fill:'var(--rad)'})});el(s,'path',{d:'M'+O.map(o=>x(T(o[0]))+' '+y(o[1])).join('L'),fill:'none',stroke:'var(--ink)','stroke-width':2});O.forEach((o,k)=>el(s,'circle',{cx:x(T(o[0])),cy:y(o[1]),r:PR.done&&k===O.length-1?7:3.5,fill:'var(--ink)'}));el(s,'text',{x:32,y:H-6},day(O[0][0]));el(s,'text',{x:W-12,y:H-6,'text-anchor':'end'},day(TS.D.official[PR.i][0]))}
function ptally(){const t=store.get('ts-practice',{n:0});$('ptally').textContent=t.n?`Closest so far: you ${t.y}, radar ${t.r}, last week’s figure ${t.l}, over ${t.n} round${t.n===1?'':'s'}. Ties count for everyone tied.`:''}
$('pgo').addEventListener('click',()=>{const v=parseFloat($('pg').value);if(!Number.isFinite(v)){$('pwhy').textContent='Enter a number first.';return}const O=TS.D.official,a=O[PR.i][1],y=Math.abs(v-a),r=Math.abs(PR.p.at(-1)[1]-a),l=Math.abs(O[PR.i-1][1]-a),m=Math.min(y,r,l)+.05;PR.done=true;$('pgo').disabled=true;
 const w=[y<=m&&'you',r<=m&&'the radar',l<=m&&'last week’s figure'].filter(Boolean);$('pver').textContent=`It was ${f1(a)}`;$('pwhy').textContent=`You missed by ${f1(y)}, the radar by ${f1(r)}, and repeating last week’s figure by ${f1(l)}. Closest: ${w.join(' and ')}.`;const t=store.get('ts-practice',{n:0,y:0,r:0,l:0});store.set('ts-practice',{n:t.n+1,y:t.y+(y<=m),r:t.r+(r<=m),l:t.l+(l<=m)});pdraw();ptally()});
$('pnew').addEventListener('click',pnew);

// ---- 2027 scorecard, from the permanent record
function card(txt){const O=TS.D.official,done=new Set(),R=[];TS.csv(txt).slice(1).forEach(r=>{if(r[2]!=='cushing'||!r[3].startsWith('stocks')||r[1]!=='2'||r[4]<'2027'||done.has(r[4])||r[6]==='')return;const t=T(r[4]),o=closest(O,t);if(Math.abs(T(o[0])-t)>4*DAY)return;done.add(r[4]);const l=O.filter(x=>T(x[0])<=t-5*DAY).at(-1);R.push({d:r[4],v:+r[5],lo:+r[6],hi:+r[7],o:o[1],l:l[1]})});
 const n=R.length,av=f=>R.reduce((a,x)=>a+f(x),0)/n;$('s1').textContent=n;if(!n){$('sv').textContent='Waiting for the first 2027 pass';$('sw').textContent='The first score should appear after the January 7, 2027 refresh.';return}
 const m=av(x=>Math.abs(x.v-x.o)),i=100*av(x=>+(x.o>=x.lo&&x.o<=x.hi));$('s2').textContent=f1(m);$('s3').textContent=Math.round(i)+'%';$('s4').textContent=f1(av(x=>Math.abs(x.l-x.o)));const F=R.slice(0,20),good=F.reduce((a,x)=>a+Math.abs(x.v-x.o),0)/F.length<2&&F.filter(x=>x.o>=x.lo&&x.o<=x.hi).length/F.length>=.8;
 $('sv').textContent=n<20?(good?'On track so far':'Behind so far'):good?'The method passed':'The method failed';$('sw').textContent=n<20?`Too early to call. It takes 20 passes, and ${20-n} more are needed.`:'Judged on the first 20 passes. Later passes keep adding to the averages above.';$('stb').hidden=false;[...R].reverse().forEach(x=>{const tr=make('tr');[day(x.d),f1(x.v),`${f1(x.lo)} to ${f1(x.hi)}`,f1(x.o),f1(Math.abs(x.v-x.o)),x.o>=x.lo&&x.o<=x.hi?'Yes':'No'].forEach((v,k)=>tr.append(make('td',k===5&&v==='No'?'flag':'',v)));$('srows').append(tr)})}

Object.assign(TS,{util:{store,copy,make,iso,f1,SITE,judge,deal,DAY}});
let up=false;TS.go=()=>{if(up)return;up=true;csetup();example();round(1+Math.floor(Math.random()*999999));bset();pnew();TS.ready?.();fetch('archive.csv').then(r=>r.text()).then(card).catch(()=>{$('sv').textContent='The record didn’t load'});route()};
route();if(TS.D&&TS.CR)TS.go();
}
