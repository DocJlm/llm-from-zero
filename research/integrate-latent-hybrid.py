from hashlib import sha256
import json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
freeze=json.loads((root/'research/reading/latent-hybrid-delivery-sha.json').read_text(encoding='utf8'))
for row in freeze['files']:
    assert sha256((root/row['path']).read_bytes()).hexdigest()==row['sha256'],row['path']
sources=json.loads((root/'research/reading/latent-hybrid-sources.json').read_text(encoding='utf8'))['sources']
for source in sources:
    assert sha256((root/source['path']).read_bytes()).hexdigest()==source['sha256'],source['path']
rows=[]
for name in ['latent-attention','hybrid-attention']:
    original=root/f'research/reading/latent-hybrid-drafts/{name}.md'
    target=root/f'docs/zh-cn/course/09-modern-architectures/{name}.md'
    with target.open('xb') as output: output.write(original.read_bytes())
    rows.append(dict(source=str(original.relative_to(root)),target=str(target.relative_to(root)),sha256=sha256(target.read_bytes()).hexdigest()))
with (root/'research/latent-hybrid-integration.json').open('x',encoding='utf8') as out:
    json.dump(dict(date='2026-09-20',author_files_verified=len(freeze['files']),source_hashes_verified=len(sources),pages=rows,scope='Initial byte-identical integration after root prose/code/independent numerical review; browser pending.'),out,ensure_ascii=False,indent=2)
print(json.dumps(dict(integrated=2,author_files_verified=len(freeze['files']),source_hashes_verified=len(sources))))
