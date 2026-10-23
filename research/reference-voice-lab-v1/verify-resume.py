from pathlib import Path
import torch,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;O=R/'.references/reference-voice-lab-v1/runs';records=[]
def equal(a,b):
    if isinstance(a,torch.Tensor):return isinstance(b,torch.Tensor) and a.dtype==b.dtype and a.shape==b.shape and torch.equal(a,b)
    if isinstance(a,dict):return isinstance(b,dict) and a.keys()==b.keys() and all(equal(a[k],b[k]) for k in a)
    if isinstance(a,(list,tuple)):return type(a)==type(b) and len(a)==len(b) and all(equal(x,y) for x,y in zip(a,b))
    return type(a)==type(b) and a==b
for first,resumed,continuous in [('AR1','ARresume','AR3'),('Flow1','FlowResume','Flow3')]:
    f=json.loads((O/first/'training.json').read_bytes());r=json.loads((O/resumed/'training.json').read_bytes());c=json.loads((O/continuous/'training.json').read_bytes());assert f['trace']+r['trace']==c['trace'];left=torch.load(O/resumed/'checkpoint.pt',weights_only=True);right=torch.load(O/continuous/'checkpoint.pt',weights_only=True);assert equal(left,right)
    records.append({'stage':c['stage'],'steps':3,'trace_exact':True,'all_checkpoint_values_exact':True,'weights_sha256':c['weights_sha256']})
(D/'cli-resume-check.json').write_text(json.dumps({'passed':True,'records':records,'new_model_calls':0},indent=2)+'\n',encoding='utf8');print(records)
