"""Normalize only a newly appended EOF and refresh its evidence checksum."""
from pathlib import Path
import json,hashlib
root=Path(__file__).resolve().parents[2];d=Path(__file__).parent
def sha(b):return hashlib.sha256(b).hexdigest()
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
p=root/'research/implementation-log.md';raw=p.read_bytes();before=(d/'before/research/implementation-log.md').read_bytes();assert raw.startswith(before)
formatted=raw.rstrip(b'\r\n')+b'\r\n';assert formatted.startswith(before);p.write_bytes(formatted)
q=d/'maintenance-preservation.json';record=json.loads(q.read_text(encoding='utf8'))
for row in record['files']:
    current=root/row['path']
    if row['path']=='research/implementation-log.md':
        assert row['after_sha256']==sha(raw);row['after_sha256']=sha(formatted);row['new_bytes']=len(formatted)
    assert row['after_sha256']==sha(current.read_bytes())
record['post_check_formatting']='Removed the new appended EOF blank line only; historical prefix preserved byte-for-byte.';save(q,record)
a=root/'research/beat-preservation-core-acceptance-v1.json';acceptance=json.loads(a.read_text(encoding='utf8'))
for row in acceptance['evidence']:
    current=root/row['path']
    if current==q:row['sha256']=sha(q.read_bytes());row['bytes']=q.stat().st_size
    assert row['sha256']==sha(current.read_bytes())
acceptance['terminal_statuses']['finalize-evidence-v3.status.json']=0;save(a,acceptance)
print(json.dumps({'passed':True,'historical_prefix_unchanged':True,'evidence_hashes_checked':len(acceptance['evidence'])}))
