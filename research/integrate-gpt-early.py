"""Verify the frozen author delivery, then integrate only its five pages."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
manifest = json.loads((ROOT/'research/reading/gpt-early-delivery-sha.json').read_text(encoding='utf-8'))
for record in manifest['files']:
    raw = (ROOT/record['path']).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == record['sha256'], record['path']
pages = ['models/gpt-early.md', 'papers/gpt-2018.md', 'papers/gpt-2.md', 'papers/gpt-3.md', 'labs/gpt-early.md']
for name in pages:
    target = ROOT/'docs/zh-cn'/name
    assert not target.exists(), target
    text = (ROOT/'research/reading/gpt-early-drafts'/name).read_text(encoding='utf-8')
    if name == 'models/gpt-early.md':
        text = text.replace('列表从第一个位置开始编号，所以第一个下标是1。', 'Python列表从第一个位置开始编号，所以第一个下标是1。')
        text = text.replace('  - model-gpt-oss\n', '  - model-gpt-oss\n  - course-decoder-block\n')
    if name == 'papers/gpt-2.md':
        text = text.replace('2018的做法可以为这些任务分别准备标签和任务头。', '如果为每项任务单独训练，就需要分别准备训练数据，并决定怎样输入、输出。')
        text = text.replace('一个高置信区间', '一个高置信度子集')
    target.write_text(text, encoding='utf-8', newline='\n')
print(f'Checked {len(manifest["files"])} frozen files; integrated {len(pages)} pages without altering frozen sources.')
