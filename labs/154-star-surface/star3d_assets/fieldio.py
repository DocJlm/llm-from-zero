"""Strict consumer of the v1 field artifact, without importing the neural runtime."""
from pathlib import Path
import re
import zipfile
import numpy as np
from star3d.io import load_json,digest,confined

def read(folder):
    folder=Path(folder);state=load_json(folder/'progress.json');identity=state['identity'];n=identity['resolution'];chunk=identity['chunk_size']
    if type(n) is not int or not 4<=n<=96 or type(chunk) is not int or not 1<=chunk<=65536:raise ValueError('Invalid field resource bounds')
    if state['status']!='complete' or state['next_offset']!=n**3:raise ValueError('Incomplete field state')
    for key in ['input_sha256','weights_sha256','inference_signature']:
        if not re.fullmatch('[0-9a-f]{64}',identity[key]):raise ValueError('Invalid identity hash')
    if len(state['chunks'])!=(n**3+chunk-1)//chunk:raise ValueError('Wrong chunk count')
    parts=[];offset=0;axis=np.linspace(-1,1,n,dtype='float32')
    for row in state['chunks']:
        end=min(offset+chunk,n**3)
        if row['start']!=offset or row['end']!=end or row['path']!=f'chunk-{offset:08}.npz':raise ValueError('Missing, duplicate or unordered chunk')
        path=confined(folder,row['path'])
        if digest(path)!=row['sha256']:raise ValueError('Corrupt field chunk')
        with zipfile.ZipFile(path) as z:
            if set(z.namelist())!={'xyz.npy','sdf.npy','material.npy','star.npy'} or sum(x.file_size for x in z.infolist())>(end-offset)*40+4096:raise ValueError('Unexpected array archive')
        with np.load(path,allow_pickle=False) as f:arrays={k:f[k] for k in f.files}
        for key,shape in [('xyz',(end-offset,3)),('sdf',(end-offset,)),('material',(end-offset,5)),('star',(end-offset,))]:
            if arrays[key].shape!=shape or arrays[key].dtype!=np.dtype('float32') or not np.isfinite(arrays[key]).all():raise ValueError('Array shape/dtype/finite contract')
        ids=np.arange(offset,end);expected=np.stack([axis[ids//(n*n)],axis[(ids//n)%n],axis[ids%n]],-1)
        if not np.array_equal(expected,arrays['xyz']):raise ValueError('Query grid coordinate mismatch')
        if abs(arrays['sdf']).max()>1 or arrays['material'].min()<0 or arrays['material'].max()>1:raise ValueError('Field range')
        if arrays['material'][:,4].min()<.08-1e-7 or arrays['material'][:,4].max()>.92+1e-7:raise ValueError('Roughness range')
        parts.append(arrays);offset=end
    joined={k:np.concatenate([p[k] for p in parts]) for k in parts[0]}
    return {k:v.reshape((n,n,n)+v.shape[1:]) for k,v in joined.items()},identity
