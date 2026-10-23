from pathlib import Path
import subprocess,sys,json
import torch
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/142-music-hierarchy';T=R/'.references/lab142-cli-smoke'
for stage in ([] if '--verify-only' in sys.argv else ['AR','Flow']):
    out=T/(stage+'-continuous');args=['--data',str(L/'data-v1'),'--codebooks',str(L/'codebooks-v1'),'--stage',stage,'--steps','2','--batch','2','--seed','142','--frame-cap','8','--dev-limit','1','--output',str(out)]
    if stage=='Flow':args+=['--ar-checkpoint',str(T/'AR2/checkpoint.pt')]
    r=subprocess.run([sys.executable,'-B','-X','utf8',str(D/'run-command.py'),'train-'+stage+'-continuous',sys.executable,'-B','-X','utf8',str(L/'train.py'),*args],cwd=R)
    if r.returncode:raise SystemExit(r.returncode)
def equal(a,b):
    if isinstance(a,torch.Tensor):return isinstance(b,torch.Tensor) and torch.equal(a,b)
    if isinstance(a,dict):return type(a) is type(b) and set(a)==set(b) and all(equal(a[k],b[k]) for k in a)
    if isinstance(a,(list,tuple)):return type(a) is type(b) and len(a)==len(b) and all(equal(x,y) for x,y in zip(a,b))
    return type(a) is type(b) and a==b
rows=[]
for stage in ['AR','Flow']:
    one=json.loads((T/(stage+'1/training.json')).read_bytes());two=json.loads((T/(stage+'2/training.json')).read_bytes());full=json.loads((T/(stage+'-continuous/training.json')).read_bytes())
    assert full['trace']==one['trace']+two['trace'] and full['weights_sha256']==two['weights_sha256']
    assert equal(torch.load(T/(stage+'-continuous/checkpoint.pt'),weights_only=True,map_location='cpu'),torch.load(T/(stage+'2/checkpoint.pt'),weights_only=True,map_location='cpu'))
    (L/'smoke-evidence'/(stage+'-continuous.json')).write_bytes((T/(stage+'-continuous/training.json')).read_bytes())
    rows.append({'stage':stage,'trace_equal':True,'weights_optimizer_RNG_context_equal':True,'continuous_calls':full['calls'],'updates':2,'extra_evaluation_at_split_does_not_change_training':True})
report={'passed':True,'stages':rows,'scope':'Two-step tiny CPU CLI control-flow check;not full training or quality'}
(D/'cli-resume-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
