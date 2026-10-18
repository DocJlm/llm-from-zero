"""Fetch only selected continuous-flow sources at the frozen Guide repository SHA."""
from pathlib import Path
from datetime import datetime, timezone
from urllib.request import Request, urlopen
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.references/multimodal-flow/primary-v1'
MAN=ROOT/'research/manifests/multimodal-flow-code-v1.json'
assert not MAN.exists()
base=json.loads((ROOT/'research/manifests/multimodal-flow-primary-v1.json').read_bytes())
tree=json.loads((OUT/'tree.json').read_bytes())
entries={r['path']:r for r in tree['tree'] if r['type']=='blob'}
paths=['README.md','LICENSE','setup.py','environment.yml','examples/2d_flow_matching.ipynb',
       'flow_matching/path/affine.py','flow_matching/path/path.py','flow_matching/path/path_sample.py',
       'flow_matching/path/scheduler/scheduler.py','flow_matching/solver/ode_solver.py',
       'flow_matching/solver/solver.py','flow_matching/utils/model_wrapper.py','flow_matching/utils/utils.py']
m={'started_at':datetime.now(timezone.utc).isoformat(),'commit':base['commit'],'repository':base['repository'],
   'scope':'selected current Guide code, not the original2023 experiment repository or whole library',
   'files':[],'failures':[],'complete':False,'model_runs':0}
def save():MAN.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode())
for name in paths:
    assert name in entries
    p=OUT/'repo'/name;assert not p.exists();p.parent.mkdir(parents=True,exist_ok=True)
    url=f'https://raw.githubusercontent.com/{base["repository"]}/{base["commit"]}/{name}'
    try:
        with urlopen(Request(url,headers={'User-Agent':'llm-from-zero-research/1.0'}),timeout=45) as r:
            b=r.read(12000001)
        assert len(b)<=12000000
        blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
        assert blob==entries[name]['sha']
        p.write_bytes(b)
        row=dict(path=p.relative_to(ROOT).as_posix(),upstream_path=name,url=url,bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),blob_sha=blob,reading_state='acquired_not_read')
        if name.endswith('.ipynb'):
            nb=json.loads(b);row['cells']=[{'index':i,'kind':c['cell_type'],'source_lines':len(''.join(c['source']).splitlines()),'saved_outputs':len(c.get('outputs',[]))} for i,c in enumerate(nb['cells'])]
        else:row['lines']=len(b.decode().splitlines())
        m['files'].append(row);save();print(json.dumps({'file':name,'bytes':len(b),'lines':row.get('lines'),'cells':len(row.get('cells',[]))}),flush=True)
    except Exception as e:
        m['failures'].append({'path':name,'error':str(e)});save();raise
m['complete']=True;m['finished_at']=datetime.now(timezone.utc).isoformat();save()
