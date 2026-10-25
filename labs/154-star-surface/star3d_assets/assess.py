"""Assessment reads the exported asset; analytic truth is confined to this grader."""
import numpy as np
from .gltf import load,query
from .mesh import topology
from .spatial import TriangleIndex
from star3d.geometry import field,sample_surface,materials
from star3d.render import camera,rays,render_object,shade,EVAL_CAMERAS,EVAL_LIGHTS

def mesh_view(asset,index,az,el,size=64):
    o,d=rays(camera(az,el),size);hit,depth,faces,bary=index.rays(o,d,cull=True)
    values=np.zeros((size*size,6));normal=np.zeros((size*size,3))
    values[hit],normal[hit]=query(asset,faces[hit],bary[hit]);hdr=[]
    for light in EVAL_LIGHTS:
        img=np.zeros((size*size,3));v=values[hit];img[hit]=shade(normal[hit],-d[hit],light,v[:,:3],v[:,3],v[:,4]);hdr.append(img.reshape(size,size,3))
    return {'mask':hit.reshape(size,size),'depth':depth.reshape(size,size),'values':values.reshape(size,size,6),'hdr':np.array(hdr)}

def score(asset_path,obj,paired_path=None):
    asset=load(asset_path);topo=topology(asset['vertices'],asset['faces']);index=TriangleIndex(asset['vertices'],asset['faces'])
    rng=np.random.default_rng(314159);points=rng.uniform(-1,1,(32768,3));gt=field(points,obj);valid=abs(gt)>=1e-4
    inside=index.contains(points[valid]);target=gt[valid]<0;union=(inside|target).sum();volume_iou=float((inside&target).sum()/max(1,union))
    view_rows=[];previews={};front_iou=None;back_fp=None
    for vi,(az,el) in enumerate(EVAL_CAMERAS):
        ref=render_object(obj,az,el,lights=EVAL_LIGHTS);pred=mesh_view(asset,index,az,el);rm=ref['mask'];pm=pred['mask'];inter=rm&pm;both=rm|pm
        matched=inter&(abs(ref['depth']-pred['depth'])<=.03)
        coverage=float(matched.sum()/max(1,rm.sum()));sil=float(inter.sum()/max(1,both.sum()))
        depth=float(np.mean(abs(ref['depth'][inter]-pred['depth'][inter]))) if inter.any() else None
        errors=[]
        for li in range(4):
            error=np.mean(abs(ref['hdr'][li]-pred['hdr'][li]),axis=-1);error[rm^pm]=1
            errors.append(float(error[both].mean()/(ref['hdr'][li][rm].mean()+.05)))
        predicted_star=pm&(pred['values'][...,5]>=.5)
        if vi==0:
            gtstar=ref['star'];front_iou=float((predicted_star&gtstar).sum()/max(1,(predicted_star|gtstar).sum()))
        if az==180:back_fp=float((predicted_star&matched).sum()/max(1,matched.sum()))
        view_rows.append({'azimuth':az,'elevation':el,'unseen_camera':vi>=2,'silhouette_iou':sil,'depth_mae':depth,'matched_coverage':coverage,'normalized_HDR_MAE_by_light':errors})
        if vi in [0,2,4]:previews[str(az)]={'truth':ref['hdr'][0],'prediction':pred['hdr'][0],'truth_star':ref['star'],'prediction_star':predicted_star}
    surf=sample_surface(obj,10000,np.random.default_rng(314160));dist,face,bary=index.nearest(surf);observed,_=query(asset,face,bary)
    color,metal,rough,star=materials(surf,obj);truth=np.concatenate([color,metal[:,None],rough[:,None]],-1);match=dist<=.03
    groups={'all':np.ones(len(surf),bool),'star':star,'body':~star,'back':np.abs(surf[:,2]+obj['c'])<1e-6};material_rows={}
    for name,sel in groups.items():
        selected=sel&match
        errs=np.mean(abs(observed[selected,:5]-truth[selected]),axis=0) if selected.any() else np.full(5,np.nan)
        material_rows[name]={'points':int(sel.sum()),'coverage':float(selected.sum()/max(1,sel.sum())),
          'albedo_mae':float(errs[:3].mean()) if selected.any() else None,'metal_mae':float(errs[3]) if selected.any() else None,'rough_mae':float(errs[4]) if selected.any() else None}
    consistency=None
    if paired_path is not None:
        other=load(paired_path);otherindex=TriangleIndex(other['vertices'],other['faces']);od,of,ob=otherindex.nearest(surf);ov,_=query(other,of,ob);common=match&(od<=.03)
        consistency={'matched_coverage':float(common.mean()),'material_mae':float(abs(observed[common,:5]-ov[common,:5]).mean()) if common.any() else None}
    unseen=[x for x in view_rows if x['unseen_camera']];mean_sil=float(np.mean([x['silhouette_iou'] for x in unseen]));depths=[x['depth_mae'] for x in unseen]
    mean_depth=float(np.mean(depths)) if all(x is not None for x in depths) else None
    coverage=float(np.mean([x['matched_coverage'] for x in view_rows]));mincoverage=min(x['matched_coverage'] for x in view_rows)
    light=float(np.mean([x['normalized_HDR_MAE_by_light'] for x in view_rows]));m=material_rows['all']
    geometry=volume_iou>=.9 and mean_sil>=.9 and mean_depth is not None and mean_depth<=.03 and all(topo[k]==0 for k in ['boundary_edges','nonmanifold_edges','orientation_conflicts','degenerate_faces']) and topo['signed_volume']>0
    label=front_iou>=.7 and back_fp<=.02 and coverage>=.9 and mincoverage>=.9
    mat=m['coverage']>=.9 and all(m[k] is not None and m[k]<=.1 for k in ['albedo_mae','metal_mae','rough_mae'])
    lighting=light<=.15
    pairpass=consistency is not None and consistency['matched_coverage']>=.9 and consistency['material_mae'] is not None and consistency['material_mae']<=.05
    result={'scope':'reloaded_asset_against_analytic_truth','format_loaded':True,'topology':topo,'volume_iou':volume_iou,
       'unseen_silhouette_iou':mean_sil,'unseen_depth_mae':mean_depth,'front_star_iou':front_iou,'back_star_false_positive':back_fp,
       'view_coverage_mean':coverage,'view_coverage_min':mincoverage,'materials':material_rows,'HDR_normalized_MAE':light,'input_light_pair':consistency,
       'views':view_rows,'gates':{'geometry':bool(geometry),'labels':bool(label),'material':bool(mat),'lighting':bool(lighting),'input_light_consistency':bool(pairpass)},
       'joint_success':bool(geometry and label and mat and lighting and pairpass) if consistency is not None else None,
       'paired_asset_required_for_full_joint_gate':True,'trained_model_quality_claim':False}
    return result,previews
