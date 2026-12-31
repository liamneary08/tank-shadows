# Post a GitHub issue when the watch list has something newly unusual. People watching the repository's issues get an email.
# Each reading is reported once: what has been sent is kept in data/alerts_sent.json. Add --dry-run to print instead of post.
import json, os, subprocess, sys, tempfile
DRY='--dry-run' in sys.argv; SITE='https://liamneary08.github.io/tank-shadows/#watch'
LOG='data/alerts_sent.json'; sent=json.load(open(LOG)) if os.path.exists(LOG) else []
w=json.load(open('app/watch.json')); new=[c for c in w['checks'] if c['unusual'] and f"{c['id']} {c['date']}" not in sent]
if not new: print('Nothing new to report.'); sys.exit()
title=f"Unusual reading: {new[0]['name']}" if len(new)==1 else f"{len(new)} unusual readings"
body='\n'.join([f"The refresh on {w['run']} flagged:",'',*[f"- **{c['name']}** ({c['date']}): {c['text']}." for c in new],'',
 'Unusual means the reading moved more than it normally does. It does not say why, and it is not investment advice.','',f'[Open the watch list]({SITE})'])
if DRY: print(title,'\n\n'+body); sys.exit()
with tempfile.NamedTemporaryFile('w',suffix='.md',delete=False) as f: f.write(body)
subprocess.run(['gh','issue','create','--title',title,'--body-file',f.name],check=True)
json.dump((sent+[f"{c['id']} {c['date']}" for c in new])[-500:],open(LOG,'w'),indent=0)
