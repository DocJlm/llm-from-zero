"""Fetch bounded fixed official configuration/implementation evidence, without execution."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
COMMIT = '090253dac6688f2532509daa7aa2eb5fae50e956'
FILES = [
    'olmo/initialization.py', 'olmo/train.py', 'olmo/optim.py',
    'olmo/data/util.py', 'olmo/data/collator.py',
    'configs/official-1124/OLMo2-7B-stage1.yaml',
    'configs/official-1124/OLMo2-13B-stage1.yaml',
    'configs/official-1124/OLMo2-7B-stage2-seed42.yaml',
    'configs/official-1124/OLMo2-13B-stage2-seed1110-100B.yaml',
    'configs/official-1124/OLMo2-13B-stage2-seed2662-300B.yaml',
    'configs/official-0425/OLMo2-1B-stage1.yaml',
    'configs/official-0425/OLMo2-1B-stage2-seed42.yaml',
]

def acquire(path):
    url = f'https://raw.githubusercontent.com/allenai/OLMo/{COMMIT}/{path}'
    target = ROOT / '.references/olmo-family/olmo-code' / path
    assert not target.exists(), target
    with urlopen(Request(url, headers={'User-Agent': 'llm-from-zero research snapshot'}), timeout=60) as r:
        data = r.read()
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('xb') as f:
        f.write(data)
    return dict(id='olmo-code/'+path, url=url, commit=COMMIT,
                path=str(target.relative_to(ROOT)), bytes=len(data),
                lines=len(data.decode('utf-8').splitlines()), sha256=sha256(data).hexdigest(),
                acquired_utc=datetime.now(timezone.utc).isoformat(), reading_status='acquired_not_read')

with ThreadPoolExecutor(max_workers=4) as pool:
    records = list(pool.map(acquire, FILES))
with (ROOT/'research/manifests/olmo-code-stage2.json').open('x', encoding='utf-8') as f:
    json.dump({'sources': records}, f, ensure_ascii=False, indent=2)
print(json.dumps([{k:s[k] for k in ('id','lines','sha256')} for s in records], indent=2))
