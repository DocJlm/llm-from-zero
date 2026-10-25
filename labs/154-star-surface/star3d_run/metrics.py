"""The same per-view measurements for meshes and independent depth/material images."""
import numpy as np
from star3d.render import camera,rays,shade,EVAL_CAMERAS,EVAL_LIGHTS,render_object
from star3d_assets.gltf import load
from star3d_assets.spatial import TriangleIndex
from star3d_assets.assess import mesh_view
from .artifacts import read_views

def views_to_frames(folder):
    frames=[]
    for data,(az,el) in zip(read_views(folder),EVAL_CAMERAS):
        o,d=rays(camera(az,el),64);depth=data['depth'];mask=data['mask']>=.5
        points=o.reshape(64,64,3)+d.reshape(64,64,3)*depth[...,None]
        # Prefer forward differences, otherwise backward; never read true normals.
        dx=np.zeros_like(points);dy=np.zeros_like(points);vx=np.zeros_like(mask);vy=np.zeros_like(mask)
        valid=mask[:,1:]&mask[:,:-1]&(abs(depth[:,1:]-depth[:,:-1])<.1)
        delta=points[:,1:]-points[:,:-1];dx[:,:-1]=delta;vx[:,:-1]=valid
        use=valid&~vx[:,1:];dx[:,1:]=np.where(use[...,None],delta,dx[:,1:]);vx[:,1:]|=use
        valid=mask[1:]&mask[:-1]&(abs(depth[1:]-depth[:-1])<.1)
        delta=points[1:]-points[:-1];dy[:-1]=delta;vy[:-1]=valid
        use=valid&~vy[1:];dy[1:]=np.where(use[...,None],delta,dy[1:]);vy[1:]|=use
        normal=np.cross(dy,dx);norm=np.linalg.norm(normal,axis=-1,keepdims=True);normal/=np.maximum(norm,1e-12)
        facing=-d.reshape(64,64,3);normal=np.where((normal*facing).sum(-1,keepdims=True)<0,-normal,normal)
        normal_valid=mask&vx&vy&(norm[...,0]>1e-12)
        material=data['material'];hdr=[]
        for light in EVAL_LIGHTS:
            img=np.zeros((64,64,3));v=material[normal_valid]
            img[normal_valid]=shade(normal[normal_valid],-d.reshape(64,64,3)[normal_valid],light,v[:,:3],v[:,3],v[:,4]);hdr.append(img)
        frames.append({'mask':mask,'depth':depth,'values':np.concatenate([material,data['star'][...,None]],-1),
          'normal_valid':normal_valid,'hdr':np.array(hdr)})
    return frames

def asset_to_frames(path):
    a=load(path);index=TriangleIndex(a['vertices'],a['faces'])
    return [mesh_view(a,index,az,el) for az,el in EVAL_CAMERAS]

def compare_frames(frames,obj,paired=None):
    if len(frames)!=10 or (paired is not None and len(paired)!=10):raise ValueError('Ten fixed cameras required')
    rows=[];total_error=np.zeros(5);matched_count=0;pair_error=0.;pair_count=0;front=back=None
    for i,(pred,(az,el)) in enumerate(zip(frames,EVAL_CAMERAS)):
        ref=render_object(obj,az,el,lights=EVAL_LIGHTS);rm=ref['mask'];pm=pred['mask'];inter=rm&pm;union=rm|pm
        matched=inter&(abs(ref['depth']-pred['depth'])<=.03);coverage=float(matched.sum()/max(1,rm.sum()))
        mae=float(abs(ref['depth'][inter]-pred['depth'][inter]).mean()) if inter.any() else None
        total_error+=abs(ref['material'][matched]-pred['values'][matched,:5]).sum(0);matched_count+=int(matched.sum())
        hdr=[];normal_valid=pred.get('normal_valid',pm)
        for li in range(4):
            error=abs(ref['hdr'][li]-pred['hdr'][li]).mean(-1);error[(rm^pm)|(inter&~normal_valid)]=1
            hdr.append(float(error[union].mean()/(ref['hdr'][li][rm].mean()+.05)))
        star=pm&(pred['values'][...,5]>=.5)
        if i==0:front=float((star&ref['star']).sum()/max(1,(star|ref['star']).sum()))
        if az==180:back=float((star&matched).sum()/max(1,matched.sum()))
        if paired is not None:
            other=paired[i];both=matched&other['mask']&(abs(ref['depth']-other['depth'])<=.03)
            pair_error+=float(abs(pred['values'][both,:5]-other['values'][both,:5]).sum());pair_count+=int(both.sum())
        rows.append({'azimuth':az,'elevation':el,'unseen_camera':i>=2,'silhouette_iou':float(inter.sum()/max(1,union.sum())),
         'depth_mae':mae,'matched_coverage':coverage,'predicted_normal_coverage':float((normal_valid&rm).sum()/max(1,rm.sum())),
         'normalized_HDR_MAE_by_light':hdr})
    material=(total_error/matched_count).tolist() if matched_count else None;depths=[x['depth_mae'] for x in rows[2:]]
    depth=float(np.mean(depths)) if all(x is not None for x in depths) else None;sil=float(np.mean([x['silhouette_iou'] for x in rows[2:]]))
    coverage=min(x['matched_coverage'] for x in rows);light=float(np.mean([x['normalized_HDR_MAE_by_light'] for x in rows]))
    pair_mae=pair_error/(5*pair_count) if pair_count else None;pair_coverage=pair_count/max(1,matched_count)
    passed=(sil>=.9 and depth is not None and depth<=.03 and coverage>=.9 and front>=.7 and back<=.02 and material is not None
      and np.mean(material[:3])<=.1 and material[3]<=.1 and material[4]<=.1 and light<=.15 and pair_mae is not None and pair_mae<=.05 and pair_coverage>=.9)
    return {'common_pixel_success':bool(passed),'unseen_silhouette_iou':sil,'unseen_depth_mae':depth,'minimum_view_coverage':coverage,
      'front_star_iou':front,'back_star_false_positive':back,'linear_material_MAE_5channels':material,'matched_pixels':matched_count,
      'HDR_normalized_MAE':light,'paired_material_mae':pair_mae,'paired_matched_fraction':pair_coverage,
      'views':rows,'volume_iou':None,'topology':None,'joint_asset_success':None,
      'scope':'common pixel metrics only; no 3D asset success implied'}
