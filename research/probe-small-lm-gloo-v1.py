from pathlib import Path
import json,os,subprocess
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/small-lm-project-public-intake-v1'
PY=ROOT/'.venv-dense/Scripts/python.exe'
code="""import torch,torch.distributed as d,json,os
result={'torch':str(torch.__version__),'torch_git':torch.version.git_version,'gloo_available':d.is_gloo_available(),'transport':os.environ.get('GLOO_DEVICE_TRANSPORT')}
try:
    device=d.ProcessGroupGloo.create_device(hostname='127.0.0.1')
    result['device_created']=True
except Exception as e:
    result.update(device_created=False,error_type=type(e).__name__,error=str(e))
print(json.dumps(result))
"""
probes=[]
for transport in ['UV','TCP']:
    env=os.environ.copy();env['GLOO_DEVICE_TRANSPORT']=transport
    r=subprocess.run([str(PY),'-X','utf8','-c',code],env=env,capture_output=True,text=True,encoding='utf-8',timeout=45)
    entry={'transport_override_child_only':transport,'exit_code':r.returncode,'stdout':r.stdout,'stderr':r.stderr}
    probes.append(entry)
    print(json.dumps(entry),flush=True)
    if r.returncode==0 and json.loads(r.stdout)['device_created']:break
with (OUT/'gloo-device-probes.json').open('x',encoding='utf-8') as f:
    json.dump({'scope':'loopback device construction only; no distributed training, global environment changes or installed package modifications','probes':probes},f,indent=2);f.write('\n')
