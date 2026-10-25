"""Public restricted-scene decoder. No truth, sampling or data generator import."""
import itertools
from pathlib import Path
import numpy as np
from doorway_world.io import read_json,write_json,digest,atomic

def components(parameters,branch):
    p=np.asarray(parameters,dtype=np.float64)
    if p.shape!=(6,) or not np.isfinite(p).all() or type(branch) is not int or branch not in [0,1]:raise ValueError('Parameter/branch contract')
    px,pw,pz=p[:3];rgb=p[3:]
    if not .05<=pw<=2 or not -5.5<pz<-.5 or abs(px)>2 or np.any((rgb<0)|(rgb>1)):raise ValueError('Out of decoder domain')
    specs=[((-3.05,1.5,-3),(.05,1.6,3.1),rgb,0),((3.05,1.5,-3),(.05,1.6,3.1),rgb,0),
           ((0,-.05,-3),(3.1,.05,3.1),rgb,0),((0,3.05,-3),(3.1,.05,3.1),rgb,0),
           ((0,1.5,-6.05),(3.1,1.6,.05),rgb,0),((0,1.5,.05),(3.1,1.6,.05),rgb,0),
           ((px,1.5,pz),(pw,1.5,.1),[.55,.32,.16],1)]
    if branch:
        specs.extend([((x,.9,-4.7),(.04,.9,.2),[.08,.25,.65],2) for x in [-.46,.46]])
        specs.extend([((0,y,-4.7),(.42,.04,.2),[.08,.25,.65],2) for y in [.08,.9,1.72]])
        specs.append(((0,.9,-4.88),(.42,.9,.02),[.08,.25,.65],2))
    return [{'id':i,'lo':(np.asarray(c)-h).tolist(),'hi':(np.asarray(c)+h).tolist(),'linear_rgb':list(map(float,col)),'category':tag}
            for i,(c,h,col,tag) in enumerate(specs)]
def mesh_arrays(boxes):
    vertices=[];colors=[];faces=[];component=[];category=[]
    for b in boxes:
        lo=np.asarray(b['lo']);hi=np.asarray(b['hi'])
        for axis in range(3):
            uv=[k for k in range(3) if k!=axis]
            for side in [0,1]:
                q=np.empty((4,3));q[:,axis]=(lo if side==0 else hi)[axis]
                for i,(u,v) in enumerate([(0,0),(1,0),(1,1),(0,1)]):
                    q[i,uv[0]]=(lo if u==0 else hi)[uv[0]];q[i,uv[1]]=(lo if v==0 else hi)[uv[1]]
                n=np.cross(q[1]-q[0],q[2]-q[0]);sign=-1 if side==0 else 1
                if n[axis]*sign<0:q=q[[0,3,2,1]]
                start=len(vertices);vertices.extend(q.tolist());colors.extend([b['linear_rgb']]*4)
                faces.extend([[start,start+1,start+2],[start,start+2,start+3]])
                component.extend([b['id']]*2);category.extend([b['category']]*2)
    return np.asarray(vertices,dtype=float).reshape(-1,3),np.asarray(colors,dtype=float).reshape(-1,3),np.asarray(faces,dtype=np.int64).reshape(-1,3),np.asarray(component,dtype=np.int64),np.asarray(category,dtype=np.int64)
def write_ply(path,vertices,linear,faces,component,category):
    srgb=np.where(linear<=.0031308,12.92*linear,1.055*np.maximum(linear,0)**(1/2.4)-.055)
    display=np.clip(np.floor(srgb*255+.5),0,255).astype(int)
    lines=['ply','format ascii 1.0','comment Lab155 metres; linear_* are unlit linear albedo; RGB is sRGB display',f'element vertex {len(vertices)}',
           'property double x','property double y','property double z','property uchar red','property uchar green','property uchar blue',
           'property double linear_red','property double linear_green','property double linear_blue',f'element face {len(faces)}',
           'property list uchar int vertex_indices','property uint component','property uchar category','end_header']
    for xyz,dis,col in zip(vertices,display,linear):lines.append(' '.join([*(format(float(v),'.17g') for v in xyz),*(str(int(v)) for v in dis),*(format(float(v),'.17g') for v in col)]))
    for tri,c,tag in zip(faces,component,category):lines.append(' '.join(['3',*(str(int(v)) for v in tri),str(int(c)),str(int(tag))]))
    atomic(path,('\n'.join(lines)+'\n').encode('ascii'))
def export(prediction,out):
    p=read_json(prediction);out=Path(out)
    if out.exists():raise FileExistsError(out)
    if p.get('format')!='doorway-prediction-v1' or p.get('kind') not in ['M','S','analytic_control'] or p.get('units')!='metres':raise ValueError('Only parameter predictions can export assets')
    probability=p.get('shelf_probability')
    if type(probability) not in [int,float] or not np.isfinite(probability) or not 0<=probability<=1:raise ValueError('Branch probability')
    boxes=components(p['parameters'],p['branch']);out.mkdir(parents=True)
    write_ply(out/'mesh.ply',*mesh_arrays(boxes))
    write_json(out/'collision.json',{'format':'doorway-collision-v1','units':'metres','boxes':[{k:b[k] for k in ['id','lo','hi','category']} for b in boxes]})
    write_json(out/'scene.json',{'format':'doorway-scene-v1','units':'metres','model_prediction':p,'prediction_sha256':digest(prediction),
        'representation':'collection of closed boxes; not a Boolean-union manifold',
        'mesh':{'file':'mesh.ply','sha256':digest(out/'mesh.ply')},'collision':{'file':'collision.json','sha256':digest(out/'collision.json')},
        'color':'PLY linear_* is unlit albedo, RGB uchar is display sRGB; no transparency'})
    return {'components':len(boxes),'vertices':len(boxes)*24,'triangles':len(boxes)*12,'scene_sha256':digest(out/'scene.json')}
