"""Resumable input-only producer for both field and independent-view models."""
import io
from pathlib import Path
import numpy as np
import torch
from star3d.inputs import load_conditions
from star3d.infer import input_hash
from star3d.render import camera,EVAL_CAMERAS
from star3d.io import write_json,digest,atomic_bytes
from .common import load_model,signature
from .artifacts import validate_progress

def run(input_folder,weights,output,resolution=64,chunk_size=4096,max_chunks=None,device='cpu'):
    if type(resolution) is not int or not 4<=resolution<=96 or type(chunk_size) is not int or not 1<=chunk_size<=65536:raise ValueError('Inference resource bounds')
    if max_chunks is not None and (type(max_chunks) is not int or max_chunks<0):raise ValueError('Chunk budget')
    torch.set_num_threads(2);torch.use_deterministic_algorithms(True)
    out=Path(output);ident={'input_sha256':input_hash(input_folder),'weights_sha256':digest(weights),
       'inference_signature':signature('prediction'),'resolution':resolution,'chunk_size':chunk_size}
    if out.exists():
        progress=validate_progress(out,ident)
        if progress['status']=='complete':return {'status':'complete','encoder_calls':0,'query_calls':0,'new_units':0,'kind':progress['kind']}
    else:progress=None
    net,metadata=load_model(weights);net.to(device);kind='views' if metadata['variant']=='independent_views' else 'field'
    if progress is not None and progress['kind']!=kind:raise ValueError('Output kind changed')
    if progress is None:
        out.mkdir(parents=True);progress={'kind':kind,'identity':ident,'status':'running','next_offset':0,'chunks':[]};write_json(out/'progress.json',progress)
    if max_chunks==0:return {'status':progress['status'],'encoder_calls':0,'query_calls':0,'new_units':0,'kind':kind}
    images,poses=load_conditions(input_folder);total=resolution**3 if kind=='field' else 10
    calls=0;units=0
    with torch.inference_mode():
        encoded=net.encode(torch.from_numpy(images[None]).to(device),torch.from_numpy(poses[None]).to(device))
        while progress['next_offset']<total:
            if max_chunks is not None and units>=max_chunks:break
            start=progress['next_offset']
            if kind=='field':
                end=min(start+chunk_size,total);ids=np.arange(start,end);axis=np.linspace(-1,1,resolution,dtype='float32')
                xyz=np.stack([axis[ids//resolution**2],axis[(ids//resolution)%resolution],axis[ids%resolution]],-1)
                pred=net.query(encoded,torch.from_numpy(xyz[None]).to(device));calls+=1
                arrays={'xyz':xyz,**{k:v[0].cpu().numpy() for k,v in pred.items()}};name=f'chunk-{start:08}.npz'
            else:
                end=start+1;ids=np.arange(4096);y,x=np.divmod(ids,64)
                pixels=np.stack([(x+.5)/64*2-1,(y+.5)/64*2-1],-1).astype('float32')
                pose=camera(*EVAL_CAMERAS[start])[:3].reshape(12).astype('float32');parts=[]
                for begin in range(0,4096,chunk_size):
                    px=pixels[begin:begin+chunk_size];cam=np.broadcast_to(pose,(len(px),12)).copy()
                    pred=net.query(encoded,torch.from_numpy(px[None]).to(device),torch.from_numpy(cam[None]).to(device));calls+=1
                    parts.append({k:(v.sigmoid() if k in ['mask','star'] else v)[0].cpu().numpy() for k,v in pred.items()})
                arrays={k:np.concatenate([p[k] for p in parts]).reshape((64,64)+(parts[0][k].shape[1:])) for k in parts[0]};name=f'view-{start:02}.npz'
            if not all(np.isfinite(v).all() for v in arrays.values()):raise FloatingPointError('Nonfinite prediction')
            buf=io.BytesIO();np.savez_compressed(buf,**arrays);atomic_bytes(out/name,buf.getvalue())
            progress['chunks'].append({'start':start,'end':end,'path':name,'sha256':digest(out/name)});progress['next_offset']=end;units+=1
            write_json(out/'progress.json',progress)
    progress['status']='complete' if progress['next_offset']==total else 'interrupted';write_json(out/'progress.json',progress)
    validate_progress(out,ident,complete=progress['status']=='complete')
    return {'status':progress['status'],'encoder_calls':1,'query_calls':calls,'new_units':units,'kind':kind}
