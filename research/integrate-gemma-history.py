"""Integrate root-reviewed five pages, preserving the author's frozen package."""
from pathlib import Path
import hashlib
import json
ROOT = Path(__file__).resolve().parents[1]
manifest = json.loads((ROOT/'research/reading/gemma-history-topic-freeze.json').read_text(encoding='utf-8'))
for row in manifest['files']:
    assert hashlib.sha256((ROOT/row['path']).read_bytes()).hexdigest() == row['sha256'], row['path']
for page in manifest['pages']:
    target = ROOT/page['intendedPath']
    assert not target.exists(), target
    target.write_text((ROOT/page['path']).read_text(encoding='utf-8'),encoding='utf-8',newline='\n')
print('Integrated five reviewed Gemma historical pages; author freeze preserved.')
