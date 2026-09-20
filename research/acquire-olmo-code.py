"""Fixed, bounded official source snapshots; no upstream code execution."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import Request,urlopen
ROOT=Path(__file__).resolve().parents[1]
COMMIT='090253dac6688f2532509daa7aa2eb5fae50e956'
FILES=['README.md','LICENSE','olmo/model.py','olmo/config.py','olmo/tokenizer.py',
       'olmo/data/iterable_dataset.py','olmo/data/memmap_dataset.py','olmo/data/__init__.py',
       'configs/official-0724/OLMo-1B.yaml','configs/official-0724/OLMo-7B.yaml',
       'configs/official-0724/OLMo-7B-0424.yaml','configs/official-0724/OLMo-7B-0724.yaml',
       'evaluation/README.md']
def acquire(path):
    url=f'https://raw.githubusercontent.com/allenai/OLMo/{COMMIT}/{path}'
    target=ROOT/'.references/olmo-family/olmo-code'/path
    target.parent.mkdir(parents=True,exist_ok=True)
    assert not target.exists(),target
    with urlopen(Request(url,headers={'User-Agent':'llm-from-zero research source snapshot'}),timeout=60) as response:
        data=response.read()
    with target.open('xb') as f:f.write(data)
    text=data.decode('utf-8')
    return {'id':'olmo-code/'+path,'url':url,'commit':COMMIT,'path':str(target.relative_to(ROOT)),
            'bytes':len(data),'lines':len(text.splitlines()),'sha256':sha256(data).hexdigest(),
            'acquired_utc':datetime.now(timezone.utc).isoformat(),'reading_status':'acquired_not_read'}
with ThreadPoolExecutor(max_workers=4) as pool:records=list(pool.map(acquire,FILES))
with (ROOT/'research/manifests/olmo-code.json').open('x',encoding='utf-8') as f:json.dump({'sources':records},f,ensure_ascii=False,indent=2)
print(json.dumps([{k:s[k] for k in ('id','lines','sha256')} for s in records],indent=2))
