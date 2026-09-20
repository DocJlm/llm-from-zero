"""Copy reviewed 901/902 after verifying the immutable delivery and source PDFs."""
from pathlib import Path
from hashlib import sha256
import json
ROOT=Path(__file__).resolve().parents[1]
freeze=json.loads((ROOT/'research/reading/architecture-scaling-delivery-sha.json').read_text(encoding='utf-8'))
for row in freeze['files']:
    assert sha256((ROOT/row['path']).read_bytes()).hexdigest()==row['sha256'],row['path']
sources=json.loads((ROOT/'research/reading/architecture-scaling-source-manifest.json').read_text(encoding='utf-8'))['sources']
for row in sources:
    assert sha256((ROOT/row['path']).read_bytes()).hexdigest()==row['sha256'],row['path']
dest=ROOT/'docs/zh-cn/course/09-modern-architectures'
dest.mkdir(parents=True,exist_ok=True)
for name in ('architecture-budgets','scaling-laws'):
    target=dest/f'{name}.md'
    assert not target.exists(),target
    text=(ROOT/f'research/reading/architecture-scaling-drafts/{name}.md').read_text(encoding='utf-8')
    if name=='scaling-laws':
        anchor='独立校验器没有调用上面的解析求解函数'
        assert text.count(anchor)==1
        text=text.replace(anchor,'![固定计算预算下的预设规模函数，非模型训练实测](/images/architecture-scaling/fixed-compute-v2.svg)\n\n'+anchor)
    with target.open('x',encoding='utf-8',newline='\n') as f:f.write(text)
print(f'Copied 2 reviewed chapters; {len(freeze["files"])} frozen artifacts and {len(sources)} source PDFs verified. No publication.')
