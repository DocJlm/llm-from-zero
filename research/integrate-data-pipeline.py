"""Copy reviewed data-engineering chapters; retain the frozen author package."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
manifest = json.loads((ROOT / 'research/reading/data-pipeline-delivery-sha256.json').read_text(encoding='utf-8'))
for row in manifest['files']:
    assert hashlib.sha256((ROOT / row['path']).read_bytes()).hexdigest() == row['sha256'], row['path']
target = ROOT / 'docs/zh-cn/course/08-data-pretraining'
target.mkdir(parents=True, exist_ok=True)
for name in ['data-provenance.md', 'data-cleaning-dedup.md']:
    path = target / name
    assert not path.exists(), path
    path.write_text((ROOT / 'research/reading/data-pipeline-drafts' / name).read_text(encoding='utf-8'), encoding='utf-8', newline='\n')
print('Integrated two reviewed data-engineering chapters.')
