"""Integrate reviewed chapters; keep author drafts immutable and record one README correction."""
from pathlib import Path
from hashlib import sha256
import json
ROOT = Path(__file__).resolve().parents[1]
freeze = json.loads((ROOT/'research/reading/attention-positions-delivery-sha.json').read_text(encoding='utf-8'))
for row in freeze['files']:
    assert sha256((ROOT/row['path']).read_bytes()).hexdigest() == row['sha256'], row['path']
destination = ROOT/'docs/zh-cn/course/09-modern-architectures'
for name in ('shared-key-values','rotary-and-long-context'):
    text = (ROOT/f'research/reading/attention-positions-drafts/{name}.md').read_text(encoding='utf-8')
    if name == 'shared-key-values':
        before = '若想进一步缩小，先改 batch 或长度，并同时修改配置中分块长度的和；'
        after = '若想进一步缩小，先把 batch 从 2 改为 1，保留七个位置。若另改长度，除了位置标签和分块长度的和，还要修改实验中取位置 3、5 做检查的固定索引；'
        assert text.count(before) == 1
        text = text.replace(before,after)
    with (destination/f'{name}.md').open('x',encoding='utf-8',newline='\n') as f:
        f.write(text)

readme = ROOT/'labs/43-attention-positions/README.md'
original = readme.read_bytes()
archive = ROOT/'research/reading/attention-positions-readme-author.md'
with archive.open('xb') as f: f.write(original)
text = original.decode('utf-8')
before = '- Hq不能整除Hkv、dk为奇数：当前实现明确拒绝，不悄悄补头或丢通道。'
after = '- `Hq % Hkv != 0`（查询头数不能被键值头数整除）、dk为奇数：当前实现明确拒绝，不悄悄补头或丢通道。'
assert text.count(before) == 1
readme.write_text(text.replace(before,after),encoding='utf-8',newline='\n')
record = {'date':'2026-09-20','original_freeze_verified_files':len(freeze['files']),
          'author_readme_archive':str(archive.relative_to(ROOT)),
          'root_changes':[{'path':str(readme.relative_to(ROOT)),
                          'before_sha256':sha256(original).hexdigest(),
                          'after_sha256':sha256(readme.read_bytes()).hexdigest(),
                          'reason':'Use explicit remainder formula to remove inverted Chinese divisibility wording; implementation unchanged.'}],
          'scope':'Author drafts and executable code unchanged; integrated low-resource advice names fixed-index constraints.'}
with (ROOT/'research/attention-positions-integration.json').open('x',encoding='utf-8') as f:
    json.dump(record,f,ensure_ascii=False,indent=2)
print(json.dumps(record,ensure_ascii=False,indent=2))
