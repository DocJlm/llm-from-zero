from pathlib import Path
import hashlib,json
D=Path(__file__).resolve().parent;R=D.parents[1]
paths=['docs/.vitepress/theme/components/mistral-general-lab.css','research/mistral-general-formal-v1/check-content.mjs']
changes=[]
for rel in paths:
 p=R/rel;old=p.read_bytes();backup=D/'before-contrast'/rel;backup.parent.mkdir(parents=True,exist_ok=True)
 with backup.open('xb') as f:f.write(old)
 if rel.endswith('.css'):
  before=b'.mg-events li>span{font-size:.8em;flex-shrink:0;color:var(--vp-c-text-2)}'
  after=b'.mg-events li>span{font-size:.8em;flex-shrink:0;color:var(--mg-ink)}'
 else:
  before=b"D+'build-v1-source-snapshot.json'"
  after=b"D+output.replace('content-check','build').replace('.json','-source-snapshot.json')"
 assert old.count(before)==1
 new=old.replace(before,after);p.write_bytes(new)
 changes.append({'path':rel,'before_sha256':hashlib.sha256(old).hexdigest(),'after_sha256':hashlib.sha256(new).hexdigest(),'saved_before':backup.relative_to(R).as_posix()})
with (D/'contrast-amendment.json').open('x',encoding='utf8',newline='\n') as f:json.dump({'reason':'Stable dark-mode seen-event label contrast was 4.42534426242284 on green background; use existing high-contrast mg-ink. Production rebuild required. Content checker snapshot now follows explicit version argument.','changes':changes},f,ensure_ascii=False,indent=2);f.write('\n')
print('Changed one local label color; preserved prior CSS and checker bytes.')
