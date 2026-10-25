import argparse,copy,json,shutil,warnings
from pathlib import Path
import numpy as np
from doorway_world.cameras import K,all_cameras
from doorway_world.geometry import scene,render,collision_paths,segment_box_distance2
from doorway_world.io import read_json,write_json,digest
from doorway_assets.decode import export,write_ply,mesh_arrays
from doorway_assets.reader import load,read_ply
from doorway_assets.render import render_mesh
from doorway_assets.collision import segment_tri_distance2,mesh_hits,box_hits
from doorway_assets.surface import geometry_score,analytic_patches,analytic_distance,exterior_mesh_index

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=False);checks=[];warnings.simplefilter('error',RuntimeWarning)
    def check(name,condition,detail=None):
        assert bool(condition),(name,detail);checks.append({'name':name,'passed':True,'detail':detail})
    parameters=[.03,.83,-2.6,.3,.4,.6];cameras={n:t for n,t in all_cameras().items() if not n.startswith('T')}
    for branch in [0,1]:
        pred=out/f'control-{branch}.json';write_json(pred,{'format':'doorway-prediction-v1','kind':'analytic_control','parameters':parameters,
            'branch':branch,'shelf_probability':float(branch),'units':'metres'})
        export(pred,out/f'asset-{branch}');a=load(out/f'asset-{branch}');mesh=a['mesh'];true=scene(parameters,branch)
        check(f'component_counts_{branch}',len(mesh['boxes'])==(13 if branch else 7))
        max_depth=0.;max_rgb=0.;label_diff=0
        for n,t in cameras.items():
            expected=render(true,K,t);actual=render_mesh(mesh,K,t)
            max_depth=max(max_depth,float(abs(actual['depth']-expected['depth']).max()))
            max_rgb=max(max_rgb,float(abs(actual['linear_rgb']-expected['linear_rgb']).max()))
            label_diff+=int((actual['labels']!=expected['labels']).sum())
            assert np.array_equal(actual['valid'],expected['valid']),n
        check(f'independent_14_view_render_{branch}',max_depth<1e-4 and max_rgb<1e-6 and label_diff==0,
              {'max_Z_error_m':max_depth,'max_linear_RGB_error':max_rgb,'label_differences':label_diff})
        geom=geometry_score(mesh,true);check(f'exterior_geometry_positive_{branch}',geom['F1']==1 and geom['output_mean_distance']<1e-10 and geom['truth_mean_distance']<1e-10,geom)
        paths=collision_paths();truth=np.array([any(segment_box_distance2(x,y,b['lo'],b['hi'])<=.04+1e-12 for b in true) for x,y in paths])
        m=mesh_hits(mesh,paths);b=box_hits(a['collision']['boxes'],paths)
        check(f'independent_64_collision_paths_{branch}',np.array_equal(m,truth) and np.array_equal(b,truth),{'hits':int(truth.sum())})
    mesh=load(out/'asset-1')['mesh'];true=scene(parameters,1);point=np.array([[0.,.9,-4.86]])
    td=analytic_distance(point,analytic_patches([b for b in true if b['label'] in [1,2]]))[0]
    od=exterior_mesh_index(mesh,(1,2)).nearest(point)[0][0]
    check('buried_shelf_face_removed',np.isclose(td,.04,atol=1e-10) and np.isclose(od,.04,atol=1e-10),{'analytic':float(td),'loaded_clipped_triangle':float(od)})
    tri=np.array([[[0.,0,0],[2.,0,0],[0,2.,0]]])
    starts=np.array([[.2,.2,1],[2,2,0],[.2,.2,-1],[.2,.2,.2]])
    ends=np.array([[.4,.4,1],[2,2,0],[.2,.2,1],[.2,.2,.2]])
    values=segment_tri_distance2(starts,ends,tri)[:,0]
    check('segment_triangle_face_edge_cross_stationary',np.allclose(values,[1,2,0,.04],atol=1e-12),values.tolist())
    cube=[{'id':0,'lo':[-1,-1,-1],'hi':[1,1,1],'linear_rgb':[.2,.3,.4],'category':1}]
    write_ply(out/'cube.ply',*mesh_arrays(cube));cube_mesh=read_ply(out/'cube.ply')
    p=[([1.18,1.18,0],[1.18,1.18,0]),([1.1,1.1,0],[1.1,1.1,0]),([1.2,0,0],[1.2,0,0]),([2,0,0],[0,0,0]),([0,0,0],[0,0,0])]
    hits=mesh_hits(cube_mesh,p)
    check('sphere_mesh_corner_tangent_and_inside',hits.tolist()==[False,True,True,True,True],hits.tolist())
    doubled=cube+[dict(cube[0],id=1)];write_ply(out/'overlap.ply',*mesh_arrays(doubled))
    check('union_not_parity_XOR',mesh_hits(read_ply(out/'overlap.ply'),[([0,0,0],[0,0,0])]).tolist()==[True])
    black=out/'black.ply';write_ply(black,mesh['vertices'],np.zeros_like(mesh['linear_rgb']),mesh['faces'],mesh['component'],mesh['category'])
    b=render_mesh(read_ply(black),K,cameras['C1']);normal=render_mesh(mesh,K,cameras['C1'])
    check('black_still_opaque',np.all(b['linear_rgb']==0) and np.array_equal(b['valid'],normal['valid']) and np.array_equal(b['depth'],normal['depth']) and (b['labels']==2).any())
    bad=out/'bad';bad.mkdir();base=(out/'cube.ply').read_text('ascii');lines=base.splitlines();start=lines.index('end_header')+1
    variants={}
    q=lines.copy();q[start]='nan '+' '.join(q[start].split()[1:]);variants['nan_vertex']='\n'.join(q)+'\n'
    q=lines.copy();q[-1]='3 999999 1 2 0 1';variants['bad_index']='\n'.join(q)+'\n'
    variants['truncated']=base.rsplit('\n',2)[0]+'\n'
    variants['extra_body']=base+'0 0 0\n'
    variants['wrong_encoding']=base.replace('format ascii 1.0','format binary_little_endian 1.0')
    for name,raw in variants.items():
        file=bad/f'{name}.ply';file.write_text(raw,encoding='ascii')
        try:read_ply(file)
        except ValueError:check('reject_'+name,True)
        else:raise AssertionError(name)
    verts,col,faces,ids,tags=mesh_arrays(cube)
    faces[0]=faces[0,::-1];write_ply(bad/'flipped.ply',verts,col,faces,ids,tags)
    try:read_ply(bad/'flipped.ply')
    except ValueError:check('reject_flipped_face',True)
    else:raise AssertionError('flipped')
    write_ply(bad/'hole.ply',verts,col,faces[1:],ids[1:],tags[1:])
    try:read_ply(bad/'hole.ply')
    except ValueError:check('reject_missing_triangle',True)
    else:raise AssertionError('hole')
    for name in ['wrong_units','changed_collision','escaped_file']:
        target=bad/name;shutil.copytree(out/'asset-0',target);meta=read_json(target/'scene.json')
        if name=='wrong_units':meta['units']='centimetres'
        elif name=='changed_collision':(target/'collision.json').write_text('{}',encoding='utf8')
        else:meta['mesh']['file']='../outside.ply'
        write_json(target/'scene.json',meta)
        try:load(target)
        except ValueError:check('reject_'+name,True)
        else:raise AssertionError(name)
    result={'passed':True,'checks':checks,'groups':len(checks),'analytic_renders':28,'triangle_renders':30,
            'main_collision_queries_per_representation':128,'new_neural_calls':0,'optimizer_updates':0}
    write_json(out/'checks.json',result);print(json.dumps({k:v for k,v in result.items() if k!='checks'}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();main(a.out)
