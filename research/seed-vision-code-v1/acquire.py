from pathlib import Path
from urllib.request import build_opener, ProxyHandler, Request
from concurrent.futures import ThreadPoolExecutor
import datetime
import hashlib
import json
import subprocess

R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references'/D.name
BASE='30e9713f6c3e9907f83004d89b7b069011979c4c'
REV='a2fa77dd8caeefc41e6607ae0ec17408d3f4ee9f'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==BASE
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    target=D/'before'/rel;target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('xb') as f:f.write((R/rel).read_bytes())
for name in ['run-command.py','append-reading.py']:
    with (D/name).open('xb') as f:f.write((R/'research/seed-vision-reports-v1'/name).read_bytes())
tree=json.loads((R/'.references/seed-vision-primary-v1/code/bagel/tree.json').read_bytes())
entries={x['path']:x for x in tree['tree']}
wanted=['data/data_utils.py','data/transforms.py','modeling/bagel/modeling_utils.py',
        'modeling/bagel/bagel.py','modeling/bagel/qwen2_navit.py','inferencer.py','inference.ipynb',
        'train/pretrain_unified_navit.py','data/dataset_base.py','scripts/train.sh','data/configs/example.yaml']
def fetch(rel):
    e=entries[rel];assert e['type']=='blob'
    url=f'https://raw.githubusercontent.com/ByteDance-Seed/Bagel/{REV}/{rel}'
    opener=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}))
    with opener.open(Request(url,headers={'User-Agent':'llm-from-zero-source-audit'}),timeout=55) as response:
        raw=response.read()
    blob=hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()
    assert len(raw)==e['size'] and blob==e['sha'],rel
    target=C/'code'/rel;target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('xb') as f:f.write(raw)
    return {'path':target.relative_to(R).as_posix(),'upstream_path':rel,'url':url,'git_commit':REV,
            'git_blob_sha1':blob,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'reading_at_acquisition':'unread','lines':len(raw.decode('utf-8').splitlines())}
with ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(fetch,wanted))
nb=json.loads((C/'code/inference.ipynb').read_bytes());cells=[];text=[]
for i,cell in enumerate(nb['cells']):
    body=''.join(cell['source'])
    cells.append({'cell':i,'type':cell['cell_type'],'source_lines':len(body.splitlines()),
                  'source_sha256':hashlib.sha256(body.encode()).hexdigest(),'outputs':len(cell.get('outputs',[]))})
    text.append(f'===== CELL {i} TYPE {cell["cell_type"]} =====\n{body}\n')
    for j,o in enumerate(cell.get('outputs',[])):
        text.append(f'----- SAVED UPSTREAM OUTPUT {j}: keys={list(o)} -----\n')
        if 'text' in o:text.append(''.join(o['text'])+'\n')
        if 'data' in o:
            text.append(''.join(o['data'].get('text/plain',[]))+'\n')
            text.append(f'nontext_keys={[k for k in o["data"] if k!="text/plain"]}\n')
p=C/'inference-cells.txt'
with p.open('x',encoding='utf-8',newline='\n') as f:f.write('\n'.join(text))
derived={'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'kind':'derived_notebook_text','reading_at_acquisition':'unread'}
for name,obj in [('acquisition.json',{'parent_commit':BASE,'previous_goal_turn':'progress',
    'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'files':rows,
    'derived_files':[derived],'new_full_reading_credit':0,'model_calls':0,'weight_downloads':0}),
    ('notebook-index.json',{'source':'inference.ipynb','cells':cells,'executed_here':False})]:
    with (D/name).open('x',encoding='utf-8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'acquired':len(rows),'files':[(r['upstream_path'],r['lines']) for r in rows],'notebook_cells':len(cells),'saved_outputs':sum(x['outputs'] for x in cells),'new_reading_credit':0}))
