"""Save bounded author code at a verified commit; acquisition is not reading."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
COMMIT='dfca49dd460ee7cc8e4a5a162c876a7fd6993b87'
DEST=ROOT/'.references/drgrpo-primary/code'
DEST.mkdir(parents=True,exist_ok=True)
records=[]
for name in ('README.md','train_zero_math.py','pyproject.toml','LICENSE.txt'):
    url=f'https://raw.githubusercontent.com/sail-sg/understand-r1-zero/{COMMIT}/{name}'
    with urllib.request.urlopen(url,timeout=45) as response:raw=response.read()
    path=DEST/name
    with path.open('xb') as f:f.write(raw)
    records.append({'path':path.relative_to(ROOT).as_posix(),'url':url,'sha256':sha256(raw).hexdigest(),'bytes':len(raw),'status':'acquired_not_yet_read'})
manifest={'retrieved_utc':datetime.now(timezone.utc).isoformat(),'repository':'https://github.com/sail-sg/understand-r1-zero','commit':COMMIT,'basis':'git ls-remote official refs/heads/main; author repository linked from arxiv abstract','files':records,'limits':['Current pinned author code is not proved identical to paper experiment version.','No installation, import or upstream execution.','Only four initial files acquired; implementation dependencies may require separate bounded reading.']}
with (ROOT/'research/manifests/drgrpo-primary-code-acquisition.json').open('x',encoding='utf-8') as f:json.dump(manifest,f,ensure_ascii=False,indent=2)
print(json.dumps({'files':len(records),'commit':COMMIT}))
