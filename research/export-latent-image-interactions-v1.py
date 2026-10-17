"""Export declared parameter counts and identities; do not execute prior checks."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
paths=['labs/109-latent-image-generation/b-layout-v1.json',
       'labs/109-latent-image-generation/B_SPEC_V1.md',
       'research/latent-image-answers-check-v1.json',
       'labs/109-latent-image-generation/a-evidence-v1.json']
sources=[]
for path in paths:
    b=(ROOT/path).read_bytes()
    sources.append(dict(path=path,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
layout=json.loads((ROOT/paths[0]).read_bytes())
parameters={name:model['parameters'] for name,model in layout['models'].items()}
for model in layout['models'].values():
    assert model['parameters']==sum(v['parameters'] for v in model['variables']) and not model['model_constructed']
out=ROOT/'docs/.vitepress/theme/data/latent-image-examples.json'
assert not out.exists()
out.write_text(json.dumps(dict(scope='Declared shape arithmetic; no model construction or prior reruns',
    parameters=parameters,sources=sources),ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
print(json.dumps({'path':str(out),'parameters':parameters,'source_count':len(sources)}))
