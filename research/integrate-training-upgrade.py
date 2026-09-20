"""Integrate the reviewed frozen 703/704 delivery; source snapshots stay unchanged."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
path = ROOT / 'research/reading/training-upgrade-delivery-sha256.json'
assert hashlib.sha256(path.read_bytes()).hexdigest() == '5c39c9dff2969524b6f0d7e93acb49525e45254c6e500cfd98aaa600680617f4'
manifest = json.loads(path.read_text(encoding='utf-8'))
for row in manifest['files']:
    data = (ROOT / row['path']).read_bytes()
    assert len(data) == row['bytes'] and hashlib.sha256(data).hexdigest() == row['sha256'], row['path']
names = ['designing-controlled-experiments.md', 'moving-training-to-gpu.md']
for name in names:
    text = (ROOT / 'research/reading/training-upgrade-drafts' / name).read_text(encoding='utf-8')
    text = text.replace('先解决表示合同，才有资格做这一比较。', '先说明表示方案是否保留了完整原文，再确定能比较什么。')
    text = text.replace('等这些合同说清楚', '等这些比较条件说清楚')
    text = text.replace('合同', '约定')
    target = ROOT / 'docs/zh-cn/course/07-first-training' / name
    assert not target.exists(), target
    target.write_text(text, encoding='utf-8', newline='\n')
previous = ROOT / 'docs/zh-cn/course/07-first-training/reading-training-results.md'
text = previous.read_text(encoding='utf-8')
assert 'related:\n' in text and '  - course-training-controlled-experiments\n' not in text
text = text.replace('related:\n', 'related:\n  - course-training-controlled-experiments\n', 1)
previous.write_text(text, encoding='utf-8', newline='\n')
print(f'{len(manifest["files"])} frozen files checked; two pages integrated with plain-language edits and 702 related link.')
