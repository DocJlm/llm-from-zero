"""Integrate reviewed Gemma4 drafts only after verifying the author freeze."""
from pathlib import Path
from hashlib import sha256
import json
ROOT=Path(__file__).resolve().parents[1]
freeze=json.loads((ROOT/'research/reading/gemma4-topic-freeze.json').read_text(encoding='utf-8'))
for row in freeze['files']:
    assert sha256((ROOT/row['path']).read_bytes()).hexdigest()==row['sha256'],row['path']
assert json.loads((ROOT/'labs/40-gemma4/results/root-review.json').read_text(encoding='utf-8'))==json.loads((ROOT/'labs/40-gemma4/results/observed.json').read_text(encoding='utf-8'))
for name,dest in [('model','models'),('paper','papers'),('lab','labs')]:
    source=ROOT/f'research/reading/gemma4-topic-drafts/{name}.md'
    target=ROOT/f'docs/zh-cn/{dest}/gemma-4.md'
    assert not target.exists(),target
    with target.open('x',encoding='utf-8',newline='\n') as f:
        f.write(source.read_text(encoding='utf-8'))
print(f'Verified {len(freeze["files"])} frozen artifacts, identical root execution; copied 3 original drafts. No publication.')
