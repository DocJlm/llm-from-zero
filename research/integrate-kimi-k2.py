"""Integrate reviewed K2 drafts without modifying the author freeze."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
manifest = json.loads((ROOT / 'research/reading/kimi-k2-topic-freeze.json').read_text(encoding='utf-8'))
for row in manifest['files']:
    assert hashlib.sha256((ROOT / row['path']).read_bytes()).hexdigest() == row['sha256'], row['path']
for page in manifest['pages']:
    text = (ROOT / page['path']).read_text(encoding='utf-8')
    if page['id'] == 'lab-kimi-k2':
        text = text.replace('代码没有执行上游Muon文件，也没有读取用户硬件来编造训练预算。', '')
    target = ROOT / page['intendedPath']
    assert not target.exists(), target
    target.write_text(text, encoding='utf-8', newline='\n')
print('Integrated three reviewed K2 pages; removed one reader-irrelevant maintenance sentence.')
