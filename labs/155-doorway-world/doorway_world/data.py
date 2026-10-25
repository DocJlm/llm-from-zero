import hashlib
import io
import itertools
from pathlib import Path
import numpy as np
from PIL import Image
from .io import json_bytes,write_json,read_json,digest,lock,save_arrays
from .cameras import K,LOW,HIGH,all_cameras
from .geometry import scene,render

PROFILES={'diagnostic':{'seed':20261029,'counts':{'train':2,'validation':1,'test':1}},
          'cpu-v1':{'seed':20261026,'counts':{'train':128,'validation':32,'test':40}},
          'gpu-scaled-v1':{'seed':20261027,'counts':{'train':2048,'validation':256,'test':512}}}
def parameters(rng,n):
    # Float64 limits preserve the declared decimal bounds, not float32 roundoff.
    return rng.uniform([-.12,.75,-2.7,.25,.25,.25],[.12,.95,-2.3,.75,.75,.75],(n,6))
def plan(profile):
    cfg=PROFILES[profile];rng=np.random.Generator(np.random.PCG64(cfg['seed']))
    n=sum(cfg['counts'].values());p=parameters(rng,n);order=rng.permutation(n);rows=[];offset=0
    for split,count in cfg['counts'].items():
        for index in order[offset:offset+count]:rows.append({'group':f'g{int(index):05d}','split':split,'parameters':p[index].tolist(),'ood_factor':None})
        offset+=count
    if profile=='cpu-v1':
        r=np.random.Generator(np.random.PCG64(cfg['seed']+1000000));o=parameters(r,64)
        for i in range(64):
            if i<32:o[i,1]=r.uniform(.96,1.10);factor='panel_width'
            else:
                channel=int(r.integers(3));o[i,3+channel]=r.uniform(.76,.90);factor=f'wall_channel_{channel}'
            rows.append({'group':f'o{i:05d}','split':'OOD','parameters':o[i].tolist(),'ood_factor':factor})
    return rows
def check_pair(a,b):
    for key in a[0]:
        if not np.array_equal(a[0][key],b[0][key]):raise ValueError('C0 branches differ: '+key)
    if (a[1]['labels']==2).any() or (b[0]['labels']==2).any():raise ValueError('Unexpected shelf visibility')
    fraction=float(np.mean(b[1]['labels']==2))
    if fraction<.01:raise ValueError('Shelf not identifiable in C1')
    return fraction
def preflight():
    cams=list(all_cameras().values())[:2];rng=np.random.Generator(np.random.PCG64(20261026))
    p=[[*a,.5,.5,.5] for a in itertools.product([-.12,.12],[.75,.95],[-2.7,-2.3])]+parameters(rng,32).tolist()
    values=[]
    for params in p:
        views=[[render(scene(params,b),K,c) for c in cams] for b in [0,1]]
        values.append(check_pair(*views))
    return {'pairs':40,'analytic_renders':160,'minimum_C1_shelf_fraction':min(values),'passed':True}
def png_bytes(a):
    b=io.BytesIO();Image.fromarray(a).save(b,format='PNG');return b.getvalue()
def observation(root,views,cameras):
    blobs=[png_bytes(v['rgb']) for v in views]
    desc={'format':'doorway-observation-v1','size':[96,64],'units':'metres','pixel_centres':'integer','color_space':'sRGB',
          'views':[{'id':f'C{i}','rgb':f'image-{i}.png','sha256':hashlib.sha256(raw).hexdigest(),
                    'K':K.tolist(),'c2w':cameras[i].tolist(),'valid':True} for i,raw in enumerate(blobs)]}
    raw=json_bytes(desc);key=hashlib.sha256(raw).hexdigest();folder=root/'observations'/key
    if folder.exists():
        if (folder/'input.json').read_bytes()!=raw:raise ValueError('Observation hash collision')
        for i,b in enumerate(blobs):
            if (folder/f'image-{i}.png').read_bytes()!=b:raise ValueError('Changed cached observation')
    else:
        folder.mkdir(parents=True);(folder/'input.json').write_bytes(raw)
        for i,b in enumerate(blobs):(folder/f'image-{i}.png').write_bytes(b)
    return (folder/'input.json').relative_to(root).as_posix()
def generate(profile,out):
    root=Path(out)
    if root.exists():raise FileExistsError(root)
    rows=plan(profile);pre=preflight();root.mkdir(parents=True);(root/'truth').mkdir()
    cameras=all_cameras();names=list(cameras);mats=list(cameras.values());records=[];fractions=[]
    for gi,row in enumerate(rows):
        paired=[]
        for branch in [0,1]:
            views=[render(scene(row['parameters'],branch),K,t) for t in mats]
            if any(not v['valid'].all() for v in views):raise ValueError('Closed room unexpectedly has missing target rays')
            paired.append(views[:2]);world=f"{row['group']}-branch{branch}"
            single=observation(root,views[:1],mats[:1]);dual=observation(root,views[:2],mats[:2])
            target=root/'truth'/f'{world}.npz';save_arrays(target,{k:np.stack([v[k] for v in views]) for k in views[0]})
            records.append({**row,'world':world,'branch':branch,'single':single,'dual':dual,'target':target.relative_to(root).as_posix()})
        fractions.append(check_pair(*paired))
        if gi%32==0:print(f'Generated {gi+1}/{len(rows)} layout pairs',flush=True)
    index={'profile':profile,'seed':PROFILES[profile]['seed'],'camera_ids':names,'K':K.tolist(),
           'c2w':[t.tolist() for t in mats],'worlds':records}
    write_json(root/'truth/index.json',index)
    write_json(root/'generation.json',{'profile':profile,'pairs':len(rows),'worlds':2*len(rows),'analytic_renders':52*len(rows),
        'minimum_C1_shelf_fraction':min(fractions),'preflight':pre,'OOD_seed_offset':1000000,
        'generator_sources':{n:digest(Path(__file__).parent/n) for n in ['data.py','geometry.py','cameras.py','io.py']}})
    files=[lock(p,root) for p in sorted(root.rglob('*')) if p.is_file()]
    write_json(root/'manifest.json',{'format':'doorway-data-v1','profile':profile,'files':files,
                                    'groups':len(rows),'worlds':len(records),'splits':{s:sum(r['split']==s for r in rows) for s in sorted({r['split'] for r in rows})}})
    return {'profile':profile,'groups':len(rows),'worlds':len(records),'files':len(files)+1,'manifest_sha256':digest(root/'manifest.json')}
def verify(root):
    root=Path(root);m=read_json(root/'manifest.json');expected={x['path'] for x in m['files']}|{'manifest.json'}
    actual={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
    if expected!=actual:raise ValueError('Dataset file inventory differs')
    for row in m['files']:
        from .io import confined
        p=confined(root,row['path'])
        if not p.is_file() or p.stat().st_size!=row['bytes'] or digest(p)!=row['sha256']:raise ValueError('Dataset file changed: '+row['path'])
    return m
