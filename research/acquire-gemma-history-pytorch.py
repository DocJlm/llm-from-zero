"""Acquire selected official files at a fixed commit; acquisition is not reading."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import json
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
COMMIT = '014acb7ac4563a5f77c76d7ff98f31b568c16508'
BASE = ROOT / '.references/google-primary/gemma-history-pytorch' / COMMIT
FILES = ['gemma/config.py', 'gemma/model.py', 'gemma/gemma3_model.py',
         'gemma/gemma3_preprocessor.py', 'gemma/siglip_vision/config.py',
         'gemma/siglip_vision/pan_and_scan.py', 'gemma/siglip_vision/preprocessor.py',
         'gemma/siglip_vision/siglip_vision_model.py', 'LICENSE', 'README.md']
def acquire(path):
    url = f'https://raw.githubusercontent.com/google/gemma_pytorch/{COMMIT}/{path}'
    target = BASE / path
    if not target.exists():
        data = urllib.request.urlopen(url, timeout=50).read()
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    data = target.read_bytes()
    return {'path': target.relative_to(ROOT).as_posix(), 'upstream_path': path, 'url': url,
            'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'state': 'acquired_not_read'}
with ThreadPoolExecutor(max_workers=5) as pool:
    rows = list(pool.map(acquire, FILES))
result = {'acquired_at': '2026-09-20', 'repository': 'https://github.com/google/gemma_pytorch',
          'commit': COMMIT, 'scope': 'Selected official implementation only; no weights.', 'files': rows}
(ROOT / 'research/manifests/gemma-history-pytorch.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print(json.dumps(rows, ensure_ascii=False, indent=2))
