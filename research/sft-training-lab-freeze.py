"""Freeze only owned Lab54/1003/research files and verify exact bytes after writing."""
from pathlib import Path
import hashlib
import json
ROOT=Path(__file__).resolve().parents[1]
READ=ROOT/'research/reading'
freeze_path=READ/'sft-training-lab-freeze.json'
verify_path=READ/'sft-training-lab-freeze-verification.json'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def row(path):return {'path':path.relative_to(ROOT).as_posix(),'bytes':path.stat().st_size,'sha256':sha(path)}
def load(path):return json.loads(path.read_text(encoding='utf-8'))
def write(path,value):
    with path.open('x',encoding='utf-8',newline='\n') as stream:json.dump(value,stream,ensure_ascii=False,indent=2);stream.write('\n')
assert not freeze_path.exists() and not verify_path.exists()
paths=set(p for p in (ROOT/'labs/54-small-sft').rglob('*') if p.is_file())
paths.add(READ/'sft-drafts/small-sft-training.md')
for pattern,base in [('sft-training-lab-*',ROOT/'research'),('sft-training-lab-*',READ)]:
    for path in base.glob(pattern):
        if path.is_file():paths.add(path)
        elif path.is_dir():paths.update(p for p in path.rglob('*') if p.is_file())
design=load(READ/'sft-training-design-freeze.json')
sources={item['path']:item for item in design['artifacts']+design['inherited_sources']}
sources['research/reading/sft-training-design-freeze.json']=row(READ/'sft-training-design-freeze.json')
for item in sources.values():assert sha(ROOT/item['path'])==item['sha256'],item['path']
chapter=READ/'sft-drafts/small-sft-training.md'
assert load(READ/'sft-training-lab-author-check.json')['chapter_sha256']==sha(chapter)
assert load(READ/'sft-training-lab-math.json')['chapter_sha256']==sha(chapter)
for path in (ROOT/'labs/54-small-sft/outputs').rglob('sha256.json'):
    for name,expected in load(path).items():assert sha(path.parent/name)==expected,str(path.parent/name)
result={'schema':'sft-training-lab-freeze-v1','date':'2026-09-20','status':'author_complete_pending_root_review_and_website_integration',
        'artifacts':[row(p) for p in sorted(paths)],'inherited_sources':list(sources.values()),
        'current_comparison':'labs/54-small-sft/outputs/comparison-v2','initial_blind_selection':'labs/54-small-sft/outputs/comparison-v1/selection-before-heldout.json',
        'scope':'Actual fixed CPU training and exact saved verification; no formal docs changes or site acceptance; known bad output retained'}
write(freeze_path,result)
check=load(freeze_path)
for item in check['artifacts']+check['inherited_sources']:
    path=ROOT/item['path']
    assert path.stat().st_size==item['bytes'] and sha(path)==item['sha256'],item['path']
verification={'passed':True,'freeze_sha256':sha(freeze_path),'artifacts_verified':len(check['artifacts']),
              'inherited_sources_verified':len(check['inherited_sources']),
              'artifact_bytes':sum(item['bytes'] for item in check['artifacts']),
              'scope':'reopened saved freeze and read every listed file to verify byte size and SHA; not model rerunning'}
write(verify_path,verification)
print(json.dumps(verification,ensure_ascii=False))
