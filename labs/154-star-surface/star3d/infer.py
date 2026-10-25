"""Input-only field inference with content-verified chunk recovery. No truth imports."""
import hashlib
import io
import json
from pathlib import Path
import numpy as np
import torch
from .model import create
from .inputs import load_conditions
from .io import load_json,write_json,atomic_bytes,digest,confined

def signature():
    folder=Path(__file__).parent
    hashes={n:digest(folder/n) for n in ['__init__.py','model.py','inputs.py','io.py','infer.py']}
    return hashlib.sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest()

def input_hash(folder):
    folder=Path(folder);meta=load_json(folder/'input.json');names=['input.json']
    for view in meta['views']:names.extend([view['image'],view['mask']])
    if set(p.name for p in folder.iterdir())!=set(names):raise ValueError('Input directory must contain only declared condition files')
    rows={n:digest(confined(folder,n)) for n in sorted(names)}
    return hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()

def export_weights(checkpoint,output):
    checkpoint=Path(checkpoint);output=Path(output)
    if output.exists():raise FileExistsError(output)
    if digest(checkpoint)!=Path(str(checkpoint)+'.sha256').read_text().strip():raise ValueError('Invalid training checkpoint')
    state=torch.load(checkpoint,map_location='cpu',weights_only=True)
    bundle={'format':1,'variant':state['config']['variant'],'model':state['model'],'training_steps':state['step'],
            'source_checkpoint_sha256':digest(checkpoint),'inference_signature':signature()}
    buf=io.BytesIO();torch.save(bundle,buf);atomic_bytes(output,buf.getvalue());atomic_bytes(str(output)+'.sha256',(digest(output)+'\n').encode())
    return {'model_sha256':digest(output),'variant':bundle['variant'],'training_steps':bundle['training_steps']}

def run(input_folder,weights,output,resolution=64,chunk_size=4096,max_chunks=None):
    torch.set_num_threads(2);torch.use_deterministic_algorithms(True)
    weights=Path(weights);out=Path(output);ih=input_hash(input_folder)
    if digest(weights)!=Path(str(weights)+'.sha256').read_text().strip():raise ValueError('Model checksum mismatch')
    state=torch.load(weights,map_location='cpu',weights_only=True)
    if state['inference_signature']!=signature():raise ValueError('Inference code differs from exported model contract')
    if state['variant']=='independent_views':raise ValueError('View baseline has no shared field; use pixel prediction, never invent a mesh field')
    if resolution<4 or resolution>96 or chunk_size<1:raise ValueError('Grid resource bound')
    net=create(state['variant']);net.load_state_dict(state['model']);net.eval()
    imgs,poses=load_conditions(input_folder)
    identity={'input_sha256':ih,'weights_sha256':digest(weights),'resolution':resolution,'chunk_size':chunk_size,'inference_signature':signature()}
    if out.exists():
        progress=load_json(out/'progress.json')
        if progress['identity']!=identity:raise ValueError('Cannot resume a different inference job')
        for item in progress['chunks']:
            if digest(confined(out,item['path']))!=item['sha256']:raise ValueError('Corrupt completed query chunk')
    else:
        out.mkdir(parents=True);progress={'identity':identity,'chunks':[],'next_offset':0,'status':'running'};write_json(out/'progress.json',progress)
    indices=np.arange(resolution**3);axis=np.linspace(-1,1,resolution,dtype='float32')
    xyz=np.stack([axis[indices//(resolution*resolution)],axis[(indices//resolution)%resolution],axis[indices%resolution]],-1)
    executed=0
    with torch.inference_mode():
        condition=net.encode(torch.from_numpy(imgs[None]),torch.from_numpy(poses[None]))
        while progress['next_offset']<len(xyz):
            if max_chunks is not None and executed>=max_chunks:break
            start=progress['next_offset'];end=min(start+chunk_size,len(xyz));pred=net.query(condition,torch.from_numpy(xyz[None,start:end]))
            arrays={k:v[0].numpy() for k,v in pred.items()}
            if not all(np.isfinite(v).all() for v in arrays.values()):raise FloatingPointError('Nonfinite prediction')
            buf=io.BytesIO();np.savez_compressed(buf,xyz=xyz[start:end],**arrays)
            name=f'chunk-{start:08}.npz';atomic_bytes(out/name,buf.getvalue())
            progress['chunks'].append({'path':name,'sha256':digest(out/name),'start':start,'end':end});progress['next_offset']=end;executed+=1
            write_json(out/'progress.json',progress)
    progress['status']='complete' if progress['next_offset']==len(xyz) else 'interrupted_at_requested_chunk'
    write_json(out/'progress.json',progress)
    return {'status':progress['status'],'new_query_chunks':executed,'encoder_calls_this_process':1,'next_offset':progress['next_offset'],
            'model_training_steps':state['training_steps'],'mesh_or_asset_exported':False}

def read_field(folder):
    folder=Path(folder);state=load_json(folder/'progress.json')
    if state['status']!='complete':raise ValueError('Incomplete query output')
    parts=[];offset=0
    for row in state['chunks']:
        if row['start']!=offset or digest(confined(folder,row['path']))!=row['sha256']:raise ValueError('Broken field sequence')
        with np.load(confined(folder,row['path']),allow_pickle=False) as f:parts.append({k:f[k] for k in f.files})
        offset=row['end']
    if offset!=state['identity']['resolution']**3:raise ValueError('Incomplete grid')
    return {k:np.concatenate([p[k] for p in parts]) for k in parts[0]}
