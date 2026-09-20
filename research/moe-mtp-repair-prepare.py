"""Archive exact frozen v1 Lab49 source bytes before changing source identity."""
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/reading/moe-mtp-repair-before'
if OUT.exists():raise FileExistsError(OUT)
freeze=json.loads((ROOT/'research/reading/moe-mtp-lab-freeze.json').read_text(encoding='utf8'))
for entry in freeze['files']:
    raw=(ROOT/entry['path']).read_bytes()
    assert len(raw)==entry['bytes'] and hashlib.sha256(raw).hexdigest()==entry['sha256'],entry['path']
items=[]
for entry in freeze['files']:
    if entry['path'].startswith('labs/49-moe-mtp/') and '/runs/' not in entry['path']:
        raw=(ROOT/entry['path']).read_bytes()
        target=OUT/entry['path']
        target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('xb') as handle:handle.write(raw)
        assert target.read_bytes()==raw
        items.append({**entry,'archive':str(target.relative_to(ROOT)).replace('\\','/')})
assert len(items)==10
with (OUT/'manifest.json').open('x',encoding='utf8') as handle:
    json.dump({'scope':'Exact bytes of all10 v1 Lab sources/config/README/requirements before authorized alpha repair; old report stays in its original path.',
               'original_freeze_sha256':hashlib.sha256((ROOT/'research/reading/moe-mtp-lab-freeze.json').read_bytes()).hexdigest(),
               'files':items},handle,ensure_ascii=False,indent=2)
    handle.write('\n')
print(json.dumps({'archived':len(items),'path':str(OUT.relative_to(ROOT))},ensure_ascii=False))
