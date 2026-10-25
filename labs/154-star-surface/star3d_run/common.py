import hashlib
import io
import json
from pathlib import Path
import torch
from star3d.io import digest,atomic_bytes,source_signature,write_json,load_json

LAB=Path(__file__).resolve().parents[1]
VARIANTS=['shared','no_consistency','single_view','independent_views']

def signature(scope):
    files=['run_cli.py','star3d/model.py','star3d/inputs.py','star3d/io.py','star3d/render.py','star3d/infer.py',
           'star3d_run/__init__.py','star3d_run/common.py','star3d_run/artifacts.py','star3d_run/predict.py']
    if scope=='training':
        files+=['star3d/data.py','star3d/geometry.py','star3d/train.py','star3d_run/config.py','star3d_run/losses.py',
                'star3d_run/engine.py','star3d_run/metrics.py','star3d_run/report.py','star3d_run/workflow.py']
        files += [p.relative_to(LAB).as_posix() for p in sorted((LAB/'star3d_assets').glob('*.py'))]
    elif scope!='prediction':raise ValueError(scope)
    bindings={x:digest(LAB/x) for x in sorted(set(files))}
    return hashlib.sha256(json.dumps(bindings,sort_keys=True).encode()).hexdigest()

def parameter_digest(state):
    h=hashlib.sha256()
    for name,tensor in sorted(state.items()):
        t=tensor.detach().cpu().contiguous();h.update(name.encode());h.update(str(t.dtype).encode());h.update(str(tuple(t.shape)).encode());h.update(t.numpy().tobytes())
    return h.hexdigest()

def save_torch(path,state):
    b=io.BytesIO();torch.save(state,b);atomic_bytes(path,b.getvalue());atomic_bytes(str(path)+'.sha256',(digest(path)+'\n').encode())

def load_torch(path):
    if digest(path)!=Path(str(path)+'.sha256').read_text().strip():raise ValueError('Checkpoint checksum mismatch')
    return torch.load(path,map_location='cpu',weights_only=True)

def write_model(path,state,variant,origin):
    if variant not in VARIANTS:raise ValueError('Variant')
    data={k:v.detach().cpu().clone() for k,v in state.items()}
    bundle={'format':2,'model':data,'variant':variant,'origin':origin,'parameter_sha256':parameter_digest(data),'prediction_signature':signature('prediction')}
    save_torch(path,bundle)
    write_json(str(path)+'.metadata.json',{k:v for k,v in bundle.items() if k!='model'}|{'weights_sha256':digest(path)})
    return bundle['parameter_sha256']

def export_checkpoint(checkpoint,output):
    if Path(output).exists():raise FileExistsError(output)
    state=load_torch(checkpoint)
    if state['format']==1:
        if state['source_signature']!=source_signature():raise ValueError('Frozen v1 checkpoint source mismatch')
    elif state['format']==2:
        if state['training_signature']!=signature('training'):raise ValueError('Training source mismatch')
    else:raise ValueError('Unsupported checkpoint')
    return write_model(output,state['model'],state['config']['variant'],{'checkpoint_sha256':digest(checkpoint),'step':state['step'],
       'seed':state['config']['seed'],'dataset_manifest_sha256':state['manifest_hash'],'source_format':state['format']})

def load_model(path):
    from star3d.model import create
    data=load_torch(path)
    descriptor=load_json(str(path)+'.metadata.json')
    if descriptor['weights_sha256']!=digest(path) or any(descriptor[k]!=data[k] for k in ['format','variant','origin','parameter_sha256','prediction_signature']):raise ValueError('Model descriptor mismatch')
    if data['format']!=2 or data['prediction_signature']!=signature('prediction'):raise ValueError('Prediction source identity mismatch')
    if parameter_digest(data['model'])!=data['parameter_sha256']:raise ValueError('Parameter identity mismatch')
    net=create(data['variant']);net.load_state_dict(data['model']);net.eval();return net,data
