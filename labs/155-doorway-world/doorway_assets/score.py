import math
from pathlib import Path
import numpy as np
from doorway_world.io import read_json,write_json,confined,digest
from doorway_world.geometry import scene,collision_paths,segment_box_distance2
from .reader import load
from .surface import geometry_score
from .collision import box_hits,mesh_hits

def checked_truth(data,world):
    root=Path(data);manifest=read_json(root/'manifest.json');records={r['path']:r for r in manifest['files']}
    def path(rel):
        p=confined(root,rel);r=records[rel]
        if digest(p)!=r['sha256'] or p.stat().st_size!=r['bytes']:raise ValueError('Truth file changed')
        return p
    index=read_json(path('truth/index.json'));rows=[r for r in index['worlds'] if r['world']==world]
    if len(rows)!=1:raise ValueError('Unknown truth world')
    row=rows[0];peer=next(r for r in index['worlds'] if r['group']==row['group'] and r['branch']!=row['branch'])
    with np.load(path(row['target']),allow_pickle=False) as z:truth={k:z[k] for k in z.files}
    with np.load(path(peer['target']),allow_pickle=False) as z:
        roi=np.any(abs(truth['linear_rgb']-z['linear_rgb'])>1e-6,axis=-1)|(abs(truth['depth']-z['depth'])>1e-5)
    return index,row,truth,roi,digest(root/'manifest.json')
def image_metrics(pred,true,roi=None):
    rgb=np.asarray(pred['linear_rgb']);depth=np.asarray(pred['depth']);valid=np.asarray(pred['valid'])
    if valid.dtype!=np.bool_:raise ValueError('Boolean validity mask required')
    if rgb.shape!=(64,96,3) or depth.shape!=(64,96) or valid.shape!=(64,96) or not np.isfinite(rgb).all() or not np.isfinite(depth).all():raise ValueError('Bad rendered image arrays')
    target=np.asarray(true['valid'],bool);mask=target if roi is None else target&roi
    n=int(mask.sum())
    if not n:return {'pixels':0,'rgb_MAE':None,'Z_MAE_m':None,'valid_coverage':None}
    rgb_error=np.where(valid,np.mean(abs(rgb-true['linear_rgb']),axis=-1),1.)
    depth_error=np.where(valid,abs(depth-true['depth']),10.)
    return {'pixels':n,'rgb_MAE':float(rgb_error[mask].mean()),'Z_MAE_m':float(depth_error[mask].mean()),'valid_coverage':float(valid[mask].mean())}
def reprojection(views,cameras):
    n=64*96;yy,xx=np.meshgrid(np.arange(64),np.arange(96),indexing='ij');pixel=np.stack([xx.ravel(),yy.ravel(),np.ones(n)],-1)
    world={};total=0;source_valid=0;in_bounds=0;matched=0;depth_sum=0.;rgb_sum=0.
    for name,p in views.items():
        c=cameras[name];k=np.array(c['K']);t=np.array(c['c2w']);ray=pixel@np.linalg.inv(k).T
        world[name]=(ray*p['depth'].reshape(-1,1))@t[:3,:3].T+t[:3,3]
    for a in views:
        for b in views:
            if a==b:continue
            av=views[a]['valid'].ravel();total+=n;source_valid+=int(av.sum())
            c=cameras[b];t=np.array(c['c2w']);xyz=(world[a]-t[:3,3])@t[:3,:3];z=xyz[:,2]
            q=xyz@np.array(c['K']).T;uv=np.divide(q[:,:2],z[:,None],out=np.zeros((n,2)),where=abs(z[:,None])>1e-12)
            ij=np.floor(uv+.5).astype(np.int64);inside=av&(z>0)&(ij[:,0]>=0)&(ij[:,0]<96)&(ij[:,1]>=0)&(ij[:,1]<64)
            ids=np.flatnonzero(inside);in_bounds+=len(ids)
            if not len(ids):continue
            x,y=ij[ids,0],ij[ids,1];ok=views[b]['valid'][y,x]&(abs(views[b]['depth'][y,x]-z[ids])<=.05)
            ids=ids[ok];x=x[ok];y=y[ok];matched+=len(ids)
            depth_sum+=float(np.abs(views[b]['depth'][y,x]-z[ids]).sum())
            rgb_sum+=float(np.abs(views[a]['linear_rgb'].reshape(-1,3)[ids]-views[b]['linear_rgb'][y,x]).mean(-1).sum())
    return {'ordered_view_pairs':len(views)*(len(views)-1),'queries':total,'source_valid_queries':source_valid,'in_frame_queries':in_bounds,
            'matched_queries':matched,'common_fraction_of_all_queries':matched/total if total else 0.,
            'rejected_fraction_of_in_frame':1-matched/in_bounds if in_bounds else None,
            'Z_MAE_m_on_matches':depth_sum/matched if matched else None,'rgb_MAE_on_matches':rgb_sum/matched if matched else None,
            'occlusion_threshold_m':.05,'standalone_quality_pass':None}
def read_views(directory,index):
    root=Path(directory);meta=read_json(root/'renders.json');views={};cameras={}
    if meta.get('format')!='doorway-mesh-renders-v1' or meta.get('units')!='metres':raise ValueError('Render receipt')
    expected={name:i for i,name in enumerate(index['camera_ids']) if not name.startswith('T')}
    if len(meta['views'])!=len(expected):raise ValueError('Missing or extra render cameras')
    for row in meta['views']:
        name=row['id']
        if name not in expected or name in views:raise ValueError('Render camera id')
        i=expected[name]
        if not np.allclose(row['K'],index['K'],atol=1e-12,rtol=0) or not np.allclose(row['c2w'],index['c2w'][i],atol=1e-12,rtol=0):raise ValueError('Changed target camera')
        p=confined(root,row['file'])
        if digest(p)!=row['sha256']:raise ValueError('Changed render file')
        with np.load(p,allow_pickle=False) as z:views[name]={k:z[k] for k in z.files}
        cameras[name]={'K':row['K'],'c2w':row['c2w']}
    return meta,views,cameras
def summarize_images(views,index,truth,roi,mode='dual'):
    rows=[]
    for name,p in views.items():
        i=index['camera_ids'].index(name);t={k:v[i] for k,v in truth.items()}
        group='seen' if name=='C0' or (name=='C1' and mode=='dual') else ('novel' if name.startswith('N') else 'additional_unseen')
        rows.append({'id':name,'group':group,'all':image_metrics(p,t),'shared_shelf_ROI':image_metrics(p,t,roi[i])})
    result={}
    for group in ['seen','novel','additional_unseen']:
        chosen=[r for r in rows if r['group']==group]
        if not chosen:continue
        result[group]={k:float(np.mean([r['all'][k] for r in chosen])) for k in ['rgb_MAE','Z_MAE_m','valid_coverage']}
        rois=[r['shared_shelf_ROI'] for r in chosen if r['shared_shelf_ROI']['pixels']]
        result[group]['ROI_views_with_pixels']=len(rois)
        result[group]['ROI_rgb_MAE']=float(np.mean([r['rgb_MAE'] for r in rois])) if rois else None
        result[group]['ROI_Z_MAE_m']=float(np.mean([r['Z_MAE_m'] for r in rois])) if rois else None
    return {'views':rows,'summary':result}
def grade(asset,renders,data,world,out,mode='dual'):
    out=Path(out)
    if out.exists():raise FileExistsError(out)
    if mode not in ['single','dual']:raise ValueError('Observation mode')
    index,row,truth,roi,mh=checked_truth(data,world)
    base={'world':world,'group':row['group'],'split':row['split'],'observation_mode':mode,'truth_manifest_sha256':mh,
          'included_in_denominator':True,'neural_forwards':0,'optimizer_updates':0}
    try:
        a=load(asset);meta,views,cameras=read_views(renders,index)
        if meta['scene_sha256']!=a['scene_sha256']:raise ValueError('Render/asset identity mismatch')
        prediction=a['scene']['model_prediction'];prob=float(prediction['shelf_probability']);branch=prediction['branch']
        if not np.isfinite(prob) or not 0<=prob<=1 or type(branch) is not int or branch not in [0,1]:raise ValueError('Prediction probability/branch')
        if prediction['kind']!='analytic_control':
            expected_input=Path(data)/row['single' if mode=='single' else 'dual']
            if prediction['input_hash']!=digest(expected_input) or prediction['input_images']!=(1 if mode=='single' else 2):raise ValueError('Prediction conditioned on different observations')
        image=summarize_images(views,index,truth,roi,mode);boxes=scene(row['parameters'],row['branch']);mesh=a['mesh']
        geometry=geometry_score(mesh,boxes);walls=geometry_score(mesh,boxes,(0,))
        paths=collision_paths();true_collision=np.array([any(segment_box_distance2(x,y,b['lo'],b['hi'])<=.04+1e-12 for b in boxes) for x,y in paths])
        predictions={'boxes':box_hits(a['collision']['boxes'],paths),'mesh':mesh_hits(mesh,paths)}
        collision={k:{'false_negative':int((true_collision&~p).sum()),'false_positive':int((~true_collision&p).sum()),'predicted':p.tolist()} for k,p in predictions.items()}
        collision.update(truth=true_collision.tolist(),queries_per_representation=64,radius_m=.2)
        cb={b['id']:b for b in a['collision']['boxes']};mb={b['id']:b for b in mesh['boxes']}
        representations_match=cb.keys()==mb.keys() and all(cb[i]['category']==mb[i]['category'] and np.allclose(cb[i]['lo'],mb[i]['lo'],atol=1e-10,rtol=0)
            and np.allclose(cb[i]['hi'],mb[i]['hi'],atol=1e-10,rtol=0) for i in cb)
        panels=[b for b in mesh['boxes'] if b['category']==1]
        actual_panel=None
        if len(panels)==1:
            p=panels[0];actual_panel=[float((p['lo'][0]+p['hi'][0])/2),float((p['hi'][0]-p['lo'][0])/2),float((p['lo'][2]+p['hi'][2])/2)]
        actual_shelf=any(b['category']==2 for b in mesh['boxes'])
        seen=image['summary']['seen'];novel=image['summary']['novel']
        gates={'seen_rgb':seen['rgb_MAE']<=.05,'novel_rgb':novel['rgb_MAE']<=.08,'novel_Z':novel['Z_MAE_m']<=.10,
               'valid_coverage':min(seen['valid_coverage'],novel['valid_coverage'])>=.99,'geometry':geometry['F1']>=.90,
               'hidden_branch':branch==row['branch'] and actual_shelf==bool(row['branch']),
               'collision_boxes':collision['boxes']['false_negative']==0 and collision['boxes']['false_positive']<=1,
               'collision_mesh':collision['mesh']['false_negative']==0 and collision['mesh']['false_positive']<=1,
               'representations_agree':bool(representations_match)}
        p=np.clip(prob,1e-12,1-1e-12);y=row['branch']
        result={**base,'status':'scored','kind':prediction['kind'],'scene_sha256':a['scene_sha256'],'images':image,
                'geometry_targets':geometry,'geometry_walls_separate':walls,'panel_parameters_from_PLY':actual_panel,
                'panel_parameter_abs_error_m':np.abs(np.array(actual_panel)-row['parameters'][:3]).tolist() if actual_panel is not None else None,
                'branch':{'probability':prob,'truth':y,'selected':branch,'mesh_shelf_present':actual_shelf,'Brier':(prob-y)**2,
                          'BCE':float(-(y*math.log(p)+(1-y)*math.log1p(-p))),'BCE_clip_epsilon':1e-12,'correct':branch==y},
                'collision':collision,'consistency':reprojection(views,cameras),'revisit_max_difference':meta['revisit_max_difference'],
                'gates':gates,'joint_success':bool(all(gates.values())) if mode=='dual' else None,
                'single_view_observed_constraint_pass':seen['rgb_MAE']<=.05 and seen['valid_coverage']>=.99 if mode=='single' else None}
    except (ValueError,KeyError,OSError) as e:
        result={**base,'status':'artifact_failure','joint_success':False if mode=='dual' else None,'metrics':None,'reason':str(e)}
    write_json(out,result);return result

def grade_pixels(predictions,data,world,out,mode='dual'):
    out=Path(out)
    if out.exists():raise FileExistsError(out)
    root=Path(predictions);index,row,truth,roi,mh=checked_truth(data,world);p=read_json(root/'prediction.json')
    if p.get('format')!='doorway-prediction-v1' or p.get('kind')!='V' or p.get('units')!='metres':raise ValueError('V prediction contract')
    if p['input_hash']!=digest(Path(data)/row['single' if mode=='single' else 'dual']) or p['input_images']!=(1 if mode=='single' else 2):raise ValueError('Different input observations')
    expected={n:i for i,n in enumerate(index['camera_ids']) if not n.startswith('T')};views={};cameras={}
    if len(p['outputs'])!=len(expected):raise ValueError('V target coverage')
    for r in p['outputs']:
        n=r['id']
        if n not in expected or n in views:raise ValueError('V target id')
        i=expected[n]
        if not np.allclose(r['K'],index['K'],atol=1e-12,rtol=0) or not np.allclose(r['c2w'],index['c2w'][i],atol=1e-12,rtol=0):raise ValueError('V target camera')
        file=confined(root,r['file'])
        if digest(file)!=r['sha256']:raise ValueError('V output changed')
        with np.load(file,allow_pickle=False) as z:
            hit=z['hit_probability']
            if not np.isfinite(hit).all() or np.any((hit<0)|(hit>1)):raise ValueError('V hit probability')
            views[n]={'linear_rgb':z['linear_rgb'],'depth':z['depth'],'valid':hit>=.5}
        cameras[n]={'K':r['K'],'c2w':r['c2w']}
    result={'status':'scored_pixels_only','kind':'V','world':world,'group':row['group'],'split':row['split'],'observation_mode':mode,
            'truth_manifest_sha256':mh,'prediction_sha256':digest(root/'prediction.json'),'included_in_image_denominator':True,
            'images':summarize_images(views,index,truth,roi,mode),'consistency':reprojection(views,cameras),'hit_threshold':.5,
            'geometry_targets':None,'collision':None,'joint_success':None,'missing_outputs':['persistent mesh','collision geometry'],
            'neural_forwards':0,'optimizer_updates':0}
    write_json(out,result);return result
