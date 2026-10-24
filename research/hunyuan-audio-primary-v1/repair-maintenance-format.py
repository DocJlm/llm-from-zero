from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
p=R/'research/model-source-inbox.json';b=p.read_bytes();old=(D/'before/research/model-source-inbox.json').read_bytes()
assert b'\r\n' in old and b'\r\n' not in b
p.write_bytes(b.replace(b'\n',b'\r\n'))
p=R/'research/implementation-log.md';b=p.read_bytes();prefix=(D/'before/research/implementation-log.md').read_bytes();assert b.startswith(prefix)
p.write_bytes(prefix+b[len(prefix):].rstrip(b'\r\n')+b'\n')
rows=[]
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 rows.append({'path':name,'before_sha256':hashlib.sha256((D/'before'/name).read_bytes()).hexdigest(),'after_sha256':hashlib.sha256((R/name).read_bytes()).hexdigest()})
with (D/'maintenance-update-v2.json').open('x',encoding='utf8') as f:json.dump({'changes':rows,'repair':'retain original CRLF for inbox; remove only new log EOF blank lines; semantic JSON unchanged'},f,ensure_ascii=False,indent=2);f.write('\n')
print('four maintenance hashes recorded; original inbox CRLF retained')
