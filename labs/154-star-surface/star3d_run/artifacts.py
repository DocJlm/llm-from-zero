from pathlib import Path
import re
import zipfile
import numpy as np
from star3d.io import load_json,digest,confined

def validate_progress(folder,identity=None,complete=False):
    folder=Path(folder);state=load_json(folder/'progress.json');ident=state['identity']
    if identity is not None and ident!=identity:raise ValueError('Inference identity changed')
    kind=state['kind'];chunk=ident['chunk_size'];n=ident['resolution']
    if type(n) is not int or not 4<=n<=96 or type(chunk) is not int or not 1<=chunk<=65536:raise ValueError('Inference resource bounds')
    if kind not in ['field','views']:raise ValueError('Output kind')
    for key in ['input_sha256','weights_sha256','inference_signature']:
        if not re.fullmatch('[0-9a-f]{64}',ident[key]):raise ValueError('Identity hash')
    total=n**3 if kind=='field' else 10;offset=0
    if state['status'] not in ['running','interrupted','complete']:raise ValueError('Output status')
    for row in state['chunks']:
        end=min(offset+(chunk if kind=='field' else 1),total)
        name=f'chunk-{offset:08}.npz' if kind=='field' else f'view-{offset:02}.npz'
        if offset>=total or row['start']!=offset or row['end']!=end or row['path']!=name:raise ValueError('Missing/duplicated/reordered chunk')
        p=confined(folder,name)
        if digest(p)!=row['sha256']:raise ValueError('Chunk checksum mismatch')
        with zipfile.ZipFile(p) as z:
            limit=(end-offset)*40+4096 if kind=='field' else 64*64*8*4+4096
            if sum(x.file_size for x in z.infolist())>limit:raise ValueError('Archive resource bound')
        with np.load(p,allow_pickle=False) as f:a={k:f[k] for k in f.files}
        shapes=({'xyz':(end-offset,3),'sdf':(end-offset,),'material':(end-offset,5),'star':(end-offset,)} if kind=='field'
                else {'mask':(64,64),'depth':(64,64),'material':(64,64,5),'star':(64,64)})
        if set(a)!=set(shapes):raise ValueError('Unexpected arrays')
        for key,shape in shapes.items():
            if a[key].shape!=shape or a[key].dtype!=np.dtype('float32') or not np.isfinite(a[key]).all():raise ValueError('Array shape/dtype/finite contract')
        if a['material'].min()<0 or a['material'].max()>1 or a['material'][...,4].min()<.08-1e-7 or a['material'][...,4].max()>.92+1e-7:raise ValueError('Material range')
        if kind=='field':
            axis=np.linspace(-1,1,n,dtype='float32');ids=np.arange(offset,end)
            expected=np.stack([axis[ids//n**2],axis[(ids//n)%n],axis[ids%n]],-1)
            if not np.array_equal(a['xyz'],expected) or abs(a['sdf']).max()>1:raise ValueError('Field coordinates/range')
        elif a['mask'].min()<0 or a['mask'].max()>1 or a['star'].min()<0 or a['star'].max()>1 or a['depth'].min()<2 or a['depth'].max()>4:raise ValueError('View range')
        offset=end
    if type(state['next_offset']) is not int or state['next_offset']!=offset or offset>total:raise ValueError('Progress offset inconsistent')
    if state['status']=='complete' and offset!=total:raise ValueError('Incomplete marked complete')
    if complete and (offset!=total or state['status']!='complete'):raise ValueError('Output not complete')
    return state

def read_views(folder):
    state=validate_progress(folder,complete=True)
    if state['kind']!='views':raise ValueError('Expected independent views')
    result=[]
    for row in state['chunks']:
        with np.load(Path(folder)/row['path'],allow_pickle=False) as f:result.append({k:f[k] for k in f.files})
    return result
