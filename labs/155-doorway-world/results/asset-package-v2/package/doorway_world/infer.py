"""Inference-only execution: observation files plus exported weights.

The package assembler includes no data generator, truth or training engine.
"""
import hashlib
import sys
from pathlib import Path
import numpy as np
import torch
from .io import read_json,digest,json_bytes,write_json,save_arrays
from .inputs import load
from .cameras import validate_camera,features,pixel_features
from .model import create

def model_signature():
    folder=Path(__file__).parent
    return hashlib.sha256(json_bytes({n:digest(folder/n) for n in ['model.py','inputs.py','cameras.py','io.py']})).hexdigest()
def predict(weights,observations,out,mode='argmax',draw_index=0,targets=None,chunk_size=1024):
    out=Path(out)
    if out.exists():raise FileExistsError(out)
    if mode not in {'argmax','sample'} or type(draw_index) is not int or not 0<=draw_index<16:raise ValueError('Branch draw contract')
    if not 1<=chunk_size<=6144:raise ValueError('Chunk size')
    if Path(str(weights)+'.sha256').read_text('ascii').strip()!=digest(weights):raise ValueError('Weights checksum')
    w=torch.load(weights,map_location='cpu',weights_only=True)
    if set(w)!={'format','model_kind','state','source','selected_step','seed'} or w['format']!='doorway-weights-v1' or w['source']!=model_signature():raise ValueError('Weights contract')
    c=load(observations)
    if w['model_kind']=='S' and len(c['images'])!=1:raise ValueError('S requires C0 only')
    torch.set_num_threads(2);torch.use_deterministic_algorithms(True)
    net=create(w['model_kind']);net.load_state_dict(w['state']);net.eval()
    if any(not torch.isfinite(v).all() for v in net.state_dict().values()):raise ValueError('Nonfinite weight')
    result={'format':'doorway-prediction-v1','kind':w['model_kind'],'input_hash':c['input_hash'],
            'weights_sha256':digest(weights),'selected_step':w['selected_step'],'units':'metres',
            'input_images':len(c['images']),'neural_encoder_calls':1,'neural_query_calls':0}
    with torch.no_grad():
        if w['model_kind']!='V':
            p=net([c]);prob=float(p['branch_logit'].sigmoid()[0]);params=p['parameters'][0].tolist()
            if not np.isfinite(params).all() or not np.isfinite(prob):raise ValueError('Nonfinite prediction')
            branch=int(prob>.5) if mode=='argmax' else int((draw_index+.5)/16<prob)
            result.update(parameters=params,shelf_probability=prob,branch=branch,branch_mode=mode,
                          draw_index=draw_index if mode=='sample' else None,assets='not_yet_exported')
            out.mkdir(parents=True)
        else:
            if targets is None:raise ValueError('V needs requested target cameras')
            t=read_json(targets)
            if set(t)!={'format','size','units','views'} or t['format']!='doorway-target-cameras-v1' or t['size']!=[96,64] or t['units']!='metres':raise ValueError('Target camera contract')
            ids=set()
            for v in t['views']:
                if set(v)!={'id','K','c2w'} or not isinstance(v['id'],str) or not v['id'].isalnum() or v['id'] in ids:raise ValueError('Target id')
                ids.add(v['id']);validate_camera(v['K'],v['c2w'])
            if not ids:raise ValueError('Empty targets')
            z=net.encoder([c]);out.mkdir(parents=True);outputs=[]
            for v in t['views']:
                rgb=[];depth=[];hit=[];camera=torch.tensor(features(v['K'],v['c2w']))[None]
                for start in range(0,6144,chunk_size):
                    pixels=torch.tensor(pixel_features(np.arange(start,min(start+chunk_size,6144))))[None]
                    p=net.decode(z,camera,pixels);rgb.append(p['rgb'][0].numpy());depth.append(p['depth'][0].numpy());hit.append(p['hit_logit'][0].sigmoid().numpy());result['neural_query_calls']+=1
                arrays={'linear_rgb':np.concatenate(rgb).reshape(64,96,3),'depth':np.concatenate(depth).reshape(64,96),
                        'hit_probability':np.concatenate(hit).reshape(64,96)}
                if any(not np.isfinite(a).all() for a in arrays.values()):raise ValueError('Nonfinite pixel output')
                name=v['id']+'.npz';save_arrays(out/name,arrays);outputs.append({'id':v['id'],'file':name,'sha256':digest(out/name),'K':v['K'],'c2w':v['c2w']})
            result.update(outputs=outputs,mesh=None,collision=None)
    if 'doorway_world.data' in sys.modules or 'doorway_world.geometry' in sys.modules or 'doorway_world.learning' in sys.modules:raise AssertionError('Training or truth generator imported by inference')
    write_json(out/'prediction.json',result);return result
