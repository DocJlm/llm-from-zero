"""Read only the config.yaml attached to public named checkpoints; no weight download."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
SOURCES = [
    ('olmo2-1b-stage1-step1907359', 'https://olmo-checkpoints.org/ai2-llm/peteish1/step1907359-unsharded/config.yaml'),
    ('olmo2-7b-stage1-step928646', 'https://olmo-checkpoints.org/ai2-llm/peteish7/step928646-unsharded/config.yaml'),
    ('olmo2-13b-stage1-step596057', 'https://olmo-checkpoints.org/ai2-llm/peteish13/step596057-unsharded/config.yaml'),
]

def acquire(item):
    name, url = item
    target = ROOT/'.references/olmo-family/run-configs'/f'{name}.yaml'
    assert not target.exists()
    try:
        with urlopen(Request(url, headers={'User-Agent':'llm-from-zero source comparison'}), timeout=45) as r:
            data = r.read(2_000_001)
            assert len(data) < 2_000_001, 'Config unexpectedly large'
            final = r.url
        data.decode('utf-8')
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as f:
            f.write(data)
        return dict(id=name, url=url, final_url=final, path=str(target.relative_to(ROOT)),
                    bytes=len(data), sha256=sha256(data).hexdigest(),
                    acquired_utc=datetime.now(timezone.utc).isoformat(), reading_status='acquired_not_read')
    except Exception as e:
        return dict(id=name, url=url, acquisition_error=str(e), reading_status='not_acquired')

with ThreadPoolExecutor(max_workers=3) as pool:
    results = list(pool.map(acquire, SOURCES))
with (ROOT/'research/manifests/olmo-run-configs.json').open('x', encoding='utf-8') as f:
    json.dump({'scope':'Public checkpoint config only; neither trainer state nor weights read', 'sources':results}, f, ensure_ascii=False, indent=2)
print(json.dumps(results, ensure_ascii=False, indent=2))
