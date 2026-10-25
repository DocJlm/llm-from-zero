import argparse
import copy
import json
from pathlib import Path
import shutil
import time
import numpy as np
from star3d_assets.mesh import extract,box_mesh,topology
from star3d_assets.spatial import TriangleIndex
from star3d_assets.gltf import export,load,query,bilinear
from star3d.geometry import box_field
from star3d.render import from_srgb
from star3d.io import write_json,load_json

def main(output):
    output=Path(output)
    if output.exists():raise FileExistsError(output)
    output.mkdir(parents=True);rows=[];start=time.perf_counter()
    def check(name,condition,detail=None):
        assert bool(condition),(name,detail)
        rows.append({'name':name,'passed':True,'detail':detail})
    axis=np.linspace(-1,1,32);points=np.stack(np.meshgrid(axis,axis,axis,indexing='ij'),-1)
    for name,fn,exact_volume in [('sphere',lambda p:np.linalg.norm(p,axis=-1)-.45,4/3*np.pi*.45**3),
                               ('box',lambda p:box_field(p,[.4,.3,.2]),.8*.6*.4),
                               ('torus',lambda p:np.sqrt((np.linalg.norm(p[...,:2],axis=-1)-.5)**2+p[...,2]**2)-.13,2*np.pi**2*.5*.13**2)]:
        vertices,faces=extract(fn(points));topo=topology(vertices,faces)
        check(name+'_closed_oriented',all(topo[k]==0 for k in ['boundary_edges','nonmanifold_edges','orientation_conflicts','degenerate_faces']),topo)
        check(name+'_volume',abs(topo['signed_volume']/exact_volume-1)<.06,{'mesh':topo['signed_volume'],'analytic':exact_volume})
        index=TriangleIndex(vertices,faces);samples=np.random.default_rng(88).uniform(-.8,.8,(1000,3));truth=fn(samples);away=abs(truth)>.02
        check(name+'_parity_sign',np.array_equal(index.contains(samples[away]),truth[away]<0))
    try:extract(np.full((16,16,16),-.1))
    except ValueError as e:check('all_inside_rejected','No zero crossing' in str(e))
    else:raise AssertionError('Invented mesh from constant field')
    vertices,faces=box_mesh([.4,.3,.2]);index=TriangleIndex(vertices,faces)
    origins=np.array([[0.,0.,3.],[.7,0,3.],[0,0,0.]])
    hit,depth,ids,bary=index.rays(origins,np.tile([0,0,-1],(3,1)))
    check('ray_box_independent',hit.tolist()==[True,False,True] and np.allclose(depth[[0,2]],[2.8,.2]))
    dist,ids,bary=index.nearest(np.array([[.6,0,0],[.6,.5,.4],[0,0,0]]))
    check('closest_box_independent',np.allclose(dist,[.2,np.sqrt(.12),.2]))
    def constant(p):return np.tile([.25,.5,.75,.8,.2,.3],(len(p),1))
    def normal(p):
        n=np.zeros_like(p);n[:,2]=1;return n
    path=export(output/'constant',vertices,faces,constant,normal,'constant-format-fixture',max_atlas=64);asset=load(path)
    values,_=query(asset,np.arange(len(faces)),np.tile([.2,.3,.5],(len(faces),1)))
    check('material_color_roundtrip',np.max(abs(values[:,:3]-[.25,.5,.75]))<.004)
    check('linear_MR_channel_order',np.allclose(values[:,3:5],[.8,.2]))
    check('star_sidecar_roundtrip',np.max(abs(values[:,5]-.3))<=1/255)
    check('export_scale_roundtrip',np.max(abs(asset['vertices'].min(0)-vertices.min(0)))<1e-7)
    check('UV_seams_not_geometry_cracks',topology(asset['vertices'],asset['faces'])['vertices_after_exact_weld']==8)
    check('sRGB_decode_before_filter',np.allclose(bilinear(from_srgb(np.array([[[0.,0.,0.],[1.,1.,1.]]])),np.array([[.5,.5]])),.5))
    # Force several atlas groups with a bounded 64px fixture.
    many=np.tile(faces,(12,1));path2=export(output/'multiple',vertices,many,constant,normal,'multi-atlas-format-fixture',max_atlas=64);multi=load(path2)
    check('multiple_atlas_groups',len(multi['materials'])==3 and len(multi['faces'])==144)
    check('multiple_atlas_sampling',np.allclose(query(multi,np.array([0,70,140]),np.tile([1/3]*3,(3,1)))[0][:,3:5],[.8,.2]))
    broken=output/'malformed';shutil.copytree(output/'constant',broken);original=load_json(broken/'asset.gltf')
    mutations={
      'negative_accessor_index':lambda x:x['meshes'][0]['primitives'][0]['attributes'].update(POSITION=-1),
      'unaligned_accessor':lambda x:x['accessors'][0].update(byteOffset=1),
      'overrun_accessor':lambda x:x['accessors'][0].update(count=999999),
      'wrong_bounds':lambda x:x['accessors'][0].update(min=[0,0,0]),
      'factor_changes':lambda x:x['materials'][0]['pbrMetallicRoughness'].update(metallicFactor=.1),
      'unimplemented_normal_map':lambda x:x['materials'][0].update(normalTexture={'index':0}),
      'wrong_texture_coordinates':lambda x:x['materials'][0]['pbrMetallicRoughness']['baseColorTexture'].update(texCoord=1),
      'nonlocal_buffer':lambda x:x['buffers'][0].update(uri='../escape.bin'),
      'unexpected_transform':lambda x:x['nodes'][0].update(scale=[-1,1,1])}
    for name,mutate in mutations.items():
        doc=copy.deepcopy(original);mutate(doc);write_json(broken/'asset.gltf',doc)
        try:load(broken/'asset.gltf',verify_manifest=False)
        except (ValueError,FileNotFoundError):check(name+'_rejected',True)
        else:raise AssertionError(name)
    write_json(broken/'asset.gltf',original)
    with (broken/'mesh.bin').open('ab') as f:f.write(b'broken')
    try:load(broken/'asset.gltf')
    except ValueError:check('content_corruption_rejected',True)
    else:raise AssertionError('Corruption accepted')
    write_json(output/'checks.json',{'passed':True,'checks':rows,'seconds':time.perf_counter()-start,'model_execution':0,'scope':'mesh/glTF/BVH mechanics, not neural quality'})
    print(json.dumps({'passed':True,'checks':len(rows)}))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);main(p.parse_args().output)
