"""Copy frozen reviewed drafts into the site, preserving author snapshots."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
manifest = json.loads((ROOT / 'research/reading/kimi-linear-topic-freeze.json').read_text(encoding='utf-8'))
for row in manifest['files']:
    assert hashlib.sha256((ROOT / row['path']).read_bytes()).hexdigest() == row['sha256'], row['path']
for page in manifest['pages']:
    text = (ROOT / page['path']).read_text(encoding='utf-8')
    if page['id'] == 'model-kimi-linear':
        assert r'\,operatorname{softplus}' in text
        text = text.replace(r'\,operatorname{softplus}', r'\,\operatorname{softplus}')
    target = ROOT / page['intendedPath']
    assert not target.exists(), target
    target.write_text(text, encoding='utf-8', newline='\n')
print('Three reviewed Kimi Linear pages integrated; one mathematical typesetting typo corrected only in docs.')
