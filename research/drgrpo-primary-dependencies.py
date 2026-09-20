"""Acquire the author's pinned wheel and only the files needed for the loss path."""
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import urllib.request
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'.references/drgrpo-primary/code'
records=[]
def save(name,raw,url):
    path=DEST/name;path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(raw)
    records.append({'path':path.relative_to(ROOT).as_posix(),'url':url,'sha256':sha256(raw).hexdigest(),'bytes':len(raw),'status':'acquired_not_yet_read'})
def fetch(url):
    with urllib.request.urlopen(url,timeout=45) as r:return r.read()
url='https://pypi.org/pypi/oat-llm/0.1.3.post1/json'
raw=fetch(url);save('oat-pypi.json',raw,url)
metadata=json.loads(raw);wheel=metadata['urls'][0]
assert wheel['filename']=='oat_llm-0.1.3.post1-py3-none-any.whl'
raw=fetch(wheel['url']);assert sha256(raw).hexdigest()==wheel['digests']['sha256']
save(wheel['filename'],raw,wheel['url'])
with ZipFile(BytesIO(raw)) as z:
    for name in ('oat/algorithms/ppo.py','oat/utils/ops.py'):
        save(name,z.read(name),wheel['url']+'#'+name)
for name in ('understand_r1_zero/math_grader.py','evaluate_model.py'):
    url='https://raw.githubusercontent.com/sail-sg/understand-r1-zero/dfca49dd460ee7cc8e4a5a162c876a7fd6993b87/'+name
    save(name,fetch(url),url)
with (ROOT/'research/manifests/drgrpo-primary-dependencies.json').open('x',encoding='utf-8') as f:
    json.dump({'retrieved_utc':datetime.now(timezone.utc).isoformat(),'wheel_version':'0.1.3.post1','wheel_published_utc':wheel['upload_time_iso_8601'],'basis':'Fixed author README pins this exact release; read only, not installed.','records':records,'limits':['Only two wheel members extracted; no other wheel files counted as read.','Full vs partial subsequent reading recorded separately.']},f,ensure_ascii=False,indent=2)
print(json.dumps({'acquired':len(records),'wheel_sha256':wheel['digests']['sha256']}))
