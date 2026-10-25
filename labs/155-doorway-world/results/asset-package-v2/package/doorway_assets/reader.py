"""Read actual PLY triangles and collision files; never import the decoder or truth."""
from pathlib import Path
import numpy as np
from doorway_world.io import read_json,digest,confined
from .spatial import TriangleIndex

def read_ply(path):
    lines=Path(path).read_text('ascii').splitlines()
    if lines[:2]!=['ply','format ascii 1.0']:raise ValueError('ASCII PLY1.0 required')
    end=lines.index('end_header');header=[x for x in lines[2:end] if not x.startswith('comment ')]
    vp=['property double x','property double y','property double z','property uchar red','property uchar green','property uchar blue',
        'property double linear_red','property double linear_green','property double linear_blue']
    fp=['property list uchar int vertex_indices','property uint component','property uchar category']
    if len(header)!=14 or not header[0].startswith('element vertex ') or header[1:10]!=vp or not header[10].startswith('element face ') or header[11:]!=fp:raise ValueError('PLY property contract')
    nv,nf=int(header[0].split()[-1]),int(header[10].split()[-1])
    if not 0<=nv<=100000 or not 0<=nf<=100000 or len(lines)!=end+1+nv+nf:raise ValueError('PLY counts/trailing data')
    data=np.array([[float(v) for v in x.split()] for x in lines[end+1:end+1+nv]],dtype=np.float64).reshape(nv,9)
    faces=[];comp=[];tag=[]
    for line in lines[end+1+nv:]:
        values=list(map(int,line.split()))
        if len(values)!=6 or values[0]!=3:raise ValueError('Triangle list expected')
        faces.append(values[1:4]);comp.append(values[4]);tag.append(values[5])
    faces=np.array(faces,dtype=np.int64).reshape(nf,3);comp=np.array(comp,dtype=np.int64);tag=np.array(tag,dtype=np.int64)
    if not np.isfinite(data).all() or (nv and (abs(data[:,:3]).max()>1000 or np.any((data[:,6:]<0)|(data[:,6:]>1)))):raise ValueError('Nonfinite/out of range PLY')
    if nv and (np.any(data[:,3:6]!=np.floor(data[:,3:6])) or np.any((data[:,3:6]<0)|(data[:,3:6]>255))):raise ValueError('Invalid byte color')
    if nf and (faces.min()<0 or faces.max()>=nv or comp.min()<0 or not np.isin(tag,[0,1,2]).all()):raise ValueError('Face index/category')
    vertices=data[:,:3];normals=np.cross(vertices[faces[:,1]]-vertices[faces[:,0]],vertices[faces[:,2]]-vertices[faces[:,0]]) if nf else np.zeros((0,3))
    area=np.linalg.norm(normals,axis=1)
    if np.any(area<1e-12):raise ValueError('Degenerate triangle')
    normals=normals/area[:,None] if nf else normals
    boxes=[]
    for cid in sorted(set(comp.tolist())):
        ids=np.flatnonzero(comp==cid);pts=vertices[faces[ids]].reshape(-1,3);lo=pts.min(0);hi=pts.max(0)
        if len(ids)!=12 or np.any(hi-lo<=0) or len(set(tag[ids].tolist()))!=1:raise ValueError('Closed box component required')
        welded,inv=np.unique(pts,axis=0,return_inverse=True)
        if len(welded)!=8 or not np.all(np.isclose(welded,lo,atol=1e-10)|np.isclose(welded,hi,atol=1e-10)):raise ValueError('Component is not axis-aligned box')
        tri=inv.reshape(-1,3);edges=np.sort(np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]),axis=1)
        if not np.all(np.unique(edges,axis=0,return_counts=True)[1]==2):raise ValueError('Open/nonmanifold box')
        for axis in range(3):
            for side,sign in [(lo[axis],-1),(hi[axis],1)]:
                on=ids[np.all(abs(vertices[faces[ids],axis]-side)<1e-10,axis=1)]
                if len(on)!=2 or not np.all(normals[on,axis]*sign>1-1e-10):raise ValueError('Wrong face orientation/coverage')
        boxes.append({'id':int(cid),'lo':lo,'hi':hi,'category':int(tag[ids[0]]),'faces':ids})
    return {'vertices':vertices,'linear_rgb':data[:,6:],'faces':faces,'component':comp,'category':tag,'normals':normals,
            'boxes':boxes,'index':TriangleIndex(vertices,faces) if nf else None}
def load(asset):
    root=Path(asset);scene=read_json(root/'scene.json')
    if scene.get('format')!='doorway-scene-v1' or scene.get('units')!='metres':raise ValueError('Scene contract')
    paths={}
    for key in ['mesh','collision']:
        ref=scene[key];p=confined(root,ref['file'])
        if digest(p)!=ref['sha256']:raise ValueError('Asset bytes changed: '+key)
        paths[key]=p
    mesh=read_ply(paths['mesh']);collision=read_json(paths['collision'])
    if collision.get('format')!='doorway-collision-v1' or collision.get('units')!='metres':raise ValueError('Collision contract')
    ids=set()
    for b in collision['boxes']:
        if set(b)!={'id','lo','hi','category'} or type(b['id']) is not int or b['id'] in ids or b['category'] not in [0,1,2]:raise ValueError('Collision box fields')
        lo=np.asarray(b['lo'],dtype=float);hi=np.asarray(b['hi'],dtype=float)
        if lo.shape!=(3,) or hi.shape!=(3,) or not np.isfinite([lo,hi]).all() or np.any(hi<=lo):raise ValueError('Collision box bounds')
        ids.add(b['id'])
    return {'mesh':mesh,'collision':collision,'scene':scene,'scene_sha256':digest(root/'scene.json')}
