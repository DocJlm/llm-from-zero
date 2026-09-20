"""Fetch pinned, selected small metadata/source files, never model weights."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
REVISION = 'f831ab66814297da540d832a5235f8e904f29d06'
NAMES = ['config.json', 'configuration_kimi_k3.py', 'modeling_kimi_k3.py',
         'modeling_kimi_linear.py', 'encoding_k3.py', 'tokenization_kimi.py',
         'tokenizer_config.json', 'generation_config.json', 'preprocessor_config.json',
         'README.md', 'LICENSE']

records = []
for name in NAMES:
    url = f'https://huggingface.co/moonshotai/Kimi-K3/resolve/{REVISION}/{name}'
    path = ROOT / '.references/moonshot-primary/Kimi-K3-hf' / REVISION / name
    if not path.exists():
        with urlopen(Request(url, headers={'User-Agent': 'llm-from-zero-research'}), timeout=60) as response:
            data = response.read(5_000_001)
        assert len(data) <= 5_000_000, name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    data = path.read_bytes()
    records.append(dict(path=name, url=url, cache=path.relative_to(ROOT).as_posix(),
        bytes=len(data), sha256=hashlib.sha256(data).hexdigest(), status='acquired_not_read'))

manifest = dict(repository='moonshotai/Kimi-K3', revision=REVISION,
    acquired_at=datetime.now(timezone.utc).isoformat(), files=records,
    scope='Selected metadata/source only. No weights, vocabulary corpus or model execution.')
target = ROOT / 'research/manifests/kimi-k3-hf-source.json'
if not target.exists():
    target.write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print(json.dumps(dict(revision=REVISION, files=[dict(path=r['path'], bytes=r['bytes']) for r in records])))
