from pathlib import Path
import json
D=Path(__file__).resolve().parent;p=D/'browser-interactions.js';s=p.read_text('utf-8');at=s.index('caches=')+len('caches=');data,n=json.JSONDecoder().raw_decode(s[at:])
for x in data:
    if not (x['prompt_length']==5 and x['steps']==8):x.pop('events',None)
t=s[:at]+json.dumps(data)+s[at+n:];p.write_text(t,encoding='utf-8',newline='\n')
assert len(t)<24000
for name in ['start-preview.ps1','close-preview.ps1']:
    old=(D.parent/'seed-code-formal-v1'/name).read_text('utf-8');(D/name).write_text(old.replace('seed-code-formal-v1','stable-diffcoder-formal-v1').replace('4221','4222').replace("'seedcode'","'stableblock'"),encoding='utf-8',newline='\n')
print('Browser argument chars',len(s),'->',len(t))
