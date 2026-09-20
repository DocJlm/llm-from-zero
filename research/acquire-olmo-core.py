"""Fixed official releases and bounded implementation evidence; no upstream execution."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT=Path(__file__).resolve().parents[1]
COMMIT='0589a034f721f13383d4c1a519df9e6880691212'
FILES=['README.md','LICENSE','src/scripts/official/README.md',
 'src/scripts/official/OLMo2/README.md',
 'src/scripts/official/OLMo2/OLMo-2-0325-32B-train.py',
 'src/scripts/official/OLMo2/OLMo-2-0325-32B-anneal.py',
 'src/scripts/official/OLMo3/README.md',
 'src/scripts/official/OLMo3/OLMo-3-1025-32B-pretrain.py',
 'src/scripts/official/OLMo3/OLMo-3-1025-32B-midtrain-ingredient-1.py',
 'src/scripts/official/OLMo3/OLMo-3-1025-32B-midtrain-ingredient-2.py',
 'src/scripts/official/OLMo3/OLMo-3-1025-32B-long-context.py',
 'src/scripts/official/OLMo3/OLMo-3-1025-7B-pretrain-1.py',
 'src/scripts/official/OLMo3/OLMo-3-1025-7B-pretrain-2.py',
 'src/scripts/official/OLMo3/OLMo-3-1025-7B-midtrain.py',
 'src/scripts/official/OLMo3/OLMo-3-1025-7B-long-context.py',
 'src/olmo_core/nn/cross_entropy_loss.py',
 'src/olmo_core/nn/functional/cross_entropy_loss.py',
 'src/olmo_core/nn/transformer/config.py',
 'src/olmo_core/nn/transformer/block.py',
 'src/olmo_core/nn/attention/__init__.py',
 'src/olmo_core/nn/attention/base.py',
 'src/olmo_core/nn/layer_norm.py',
]
def acquire(path):
 target=ROOT/'.references/olmo-family/olmo-core'/path
 assert not target.exists(),target
 url=f'https://raw.githubusercontent.com/allenai/OLMo-core/{COMMIT}/{path}'
 with urlopen(Request(url,headers={'User-Agent':'llm-from-zero primary research'}),timeout=45) as response: data=response.read()
 target.parent.mkdir(parents=True,exist_ok=True)
 with target.open('xb') as output:output.write(data)
 return dict(id='olmo-core/'+path,url=url,commit=COMMIT,path=str(target.relative_to(ROOT)),bytes=len(data),lines=len(data.splitlines()),sha256=sha256(data).hexdigest(),acquired_utc=datetime.now(timezone.utc).isoformat(),reading_status='acquired_not_read')
with ThreadPoolExecutor(max_workers=4) as pool: records=list(pool.map(acquire,FILES))
with (ROOT/'research/manifests/olmo-core.json').open('x',encoding='utf8') as output:json.dump(dict(sources=records),output,ensure_ascii=False,indent=2)
print(json.dumps([{k:r[k] for k in ['id','lines','sha256']} for r in records],ensure_ascii=False,indent=2))
