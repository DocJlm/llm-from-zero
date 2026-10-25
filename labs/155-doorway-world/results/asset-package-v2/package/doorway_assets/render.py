from pathlib import Path
import numpy as np
from PIL import Image
from doorway_world.cameras import rays,validate_camera
from doorway_world.io import read_json,write_json,save_arrays,digest
from .reader import load

def render_mesh(mesh,k,t):
    origin,dirs=rays(k,t);d=dirs.reshape(-1,3);o=np.broadcast_to(origin,d.shape)
    n=len(d);linear=np.zeros((n,3));normal=np.zeros((n,3));category=np.full(n,-1,dtype=np.int8)
    if mesh['index'] is None:valid=np.zeros(n,dtype=bool);depth=np.zeros(n);face=np.full(n,-1)
    else:
        valid,depth,face,bary=mesh['index'].rays(o,d,cull=False)
        ids=face[valid];tri=mesh['faces'][ids]
        colors=(mesh['linear_rgb'][tri]*bary[valid,:,None]).sum(1);normal[valid]=mesh['normals'][ids]
        light=np.array([1.,2.,1.]);light/=np.linalg.norm(light)
        linear[valid]=colors*(.35+.65*np.maximum(0,normal[valid]@light))[:,None]
        category[valid]=mesh['category'][ids];depth=np.where(valid,depth,0)
    return {'linear_rgb':linear.reshape(64,96,3).astype('float32'),'depth':depth.reshape(64,96).astype('float32'),
            'valid':valid.reshape(64,96),'normals':normal.reshape(64,96,3).astype('float32'),'labels':category.reshape(64,96)}
def display(rgb):
    s=np.where(rgb<=.0031308,12.92*rgb,1.055*np.maximum(rgb,0)**(1/2.4)-.055)
    return np.clip(np.floor(s*255+.5),0,255).astype('uint8')
def run(asset,targets,out):
    out=Path(out)
    if out.exists():raise FileExistsError(out)
    a=load(asset);target=read_json(targets)
    if target.get('format')!='doorway-target-cameras-v1' or target.get('size')!=[96,64] or target.get('units')!='metres':raise ValueError('Camera file contract')
    seen=set()
    for v in target['views']:
        if set(v)!={'id','K','c2w'} or not isinstance(v['id'],str) or not v['id'].isalnum() or v['id'] in seen:raise ValueError('Target id')
        seen.add(v['id']);validate_camera(v['K'],v['c2w'])
    if not seen:raise ValueError('Empty camera set')
    out.mkdir(parents=True);rows=[];cache={}
    for v in target['views']:
        result=render_mesh(a['mesh'],v['K'],v['c2w']);cache[v['id']]=result
        file=v['id']+'.npz';save_arrays(out/file,result);Image.fromarray(display(result['linear_rgb'])).save(out/(v['id']+'.png'))
        rows.append({**v,'file':file,'sha256':digest(out/file)})
    revisit={};extra=0
    for name in ['C1','C0']:
        if name in cache:
            v=next(x for x in target['views'] if x['id']==name);again=render_mesh(a['mesh'],v['K'],v['c2w']);extra+=1
            revisit[name]=max(float(np.max(abs(again[k].astype(float)-cache[name][k].astype(float)))) for k in again)
    result={'format':'doorway-mesh-renders-v1','scene_sha256':a['scene_sha256'],'units':'metres','views':rows,
            'triangle_render_calls':len(rows)+extra,'revisit_max_difference':revisit,'geometry_source':'loaded mesh.ply triangles',
            'neural_forwards':0,'optimizer_updates':0}
    write_json(out/'renders.json',result);return result
