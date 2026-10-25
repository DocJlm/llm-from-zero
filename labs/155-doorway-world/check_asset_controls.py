import argparse,copy,json,shutil
from pathlib import Path
import numpy as np
from doorway_world.io import read_json,write_json,save_arrays,digest
from doorway_assets.decode import export,write_ply
from doorway_assets.reader import load
from doorway_assets.render import run
from doorway_assets.score import grade,grade_pixels,checked_truth,image_metrics,reprojection

def rewrite(asset,kind):
    a=load(asset);mesh=a['mesh'];vertices=mesh['vertices'].copy();colors=mesh['linear_rgb'].copy();faces=mesh['faces'];ids=mesh['component'];tags=mesh['category']
    collision=a['collision']
    if kind=='scale':
        vertices*=3
        for b in collision['boxes']:b['lo']=(np.array(b['lo'])*3).tolist();b['hi']=(np.array(b['hi'])*3).tolist()
    elif kind=='black':colors[:]=0
    elif kind=='empty':
        vertices=vertices[:0];colors=colors[:0];faces=faces[:0];ids=ids[:0];tags=tags[:0];collision['boxes']=[]
    else:raise ValueError(kind)
    write_ply(asset/'mesh.ply',vertices,colors,faces,ids,tags);write_json(asset/'collision.json',collision)
    meta=a['scene'];meta['mesh']['sha256']=digest(asset/'mesh.ply');meta['collision']['sha256']=digest(asset/'collision.json');meta['control_transform']=kind
    write_json(asset/'scene.json',meta)

def main(data,core,out):
    data=Path(data);core=Path(core);out=Path(out);out.mkdir(parents=True,exist_ok=False)
    index=read_json(data/'truth/index.json');test=[r for r in index['worlds'] if r['split']=='test'];group=test[0]['group']
    pair=sorted([r for r in test if r['group']==group],key=lambda r:r['branch']);targets=core/'package/targets.json'
    cases=[('positive0',0,0,None),('positive1',1,1,None),('wrong_absent',0,1,None),('wrong_present',1,0,None),
           ('triple_scale',1,1,'scale'),('black_opaque',1,1,'black'),('empty_asset',1,1,'empty')]
    controls=[];render_calls=0
    for name,branch,truth_branch,transform in cases:
        prediction=out/f'{name}-prediction.json';write_json(prediction,{'format':'doorway-prediction-v1','kind':'analytic_control','parameters':pair[0]['parameters'],
            'branch':branch,'shelf_probability':float(branch),'units':'metres','control_role':name})
        asset=out/'assets'/name;export(prediction,asset)
        if transform:rewrite(asset,transform)
        renders=out/'renders'/name;r=run(asset,targets,renders);render_calls+=r['triangle_render_calls']
        report=grade(asset,renders,data,pair[truth_branch]['world'],out/'scores'/f'{name}.json')
        assert report['status']=='scored',(name,report)
        if name.startswith('positive'):assert report['joint_success'],(name,report['gates'])
        else:assert not report['joint_success'],name
        assert all(v==0 for v in report['revisit_max_difference'].values())
        controls.append({'name':name,'joint_success':report['joint_success'],'gates':report['gates'],'geometry_F1':report['geometry_targets']['F1'],
                         'seen':report['images']['summary']['seen'],'novel':report['images']['summary']['novel']})
        print('Scored control '+name,flush=True)
    byname={r['name']:r for r in controls}
    assert not byname['wrong_absent']['gates']['hidden_branch'] and not byname['wrong_present']['gates']['hidden_branch']
    assert not byname['triple_scale']['gates']['geometry']
    assert byname['black_opaque']['gates']['geometry'] and byname['black_opaque']['gates']['valid_coverage'] and not byname['black_opaque']['gates']['seen_rgb']
    assert byname['empty_asset']['geometry_F1']==0 and not byname['empty_asset']['gates']['valid_coverage']
    # A stable incorrect single-view completion can satisfy the actual observed C0.
    single=grade(out/'assets/wrong_present',out/'renders/wrong_present',data,pair[0]['world'],out/'scores/wrong_present_single.json','single')
    assert single['joint_success'] is None and single['single_view_observed_constraint_pass'] and not single['branch']['correct']
    # Controlled post-render missingness exercises the fixed-truth denominator.
    masked=out/'renders/dropped_ROI';shutil.copytree(out/'renders/positive1',masked);meta=read_json(masked/'renders.json')
    idx,row,truth,roi,_=checked_truth(data,pair[1]['world']);removed=0
    for v in meta['views']:
        i=idx['camera_ids'].index(v['id']);file=masked/v['file']
        with np.load(file,allow_pickle=False) as z:arrays={k:z[k] for k in z.files}
        removed+=int(roi[i].sum());arrays['valid'][roi[i]]=False;save_arrays(file,arrays);v['sha256']=digest(file)
    meta['revisit_max_difference']={};meta['control_fixture']='ROI validity removed after triangle rendering; revisit not rerun';write_json(masked/'renders.json',meta)
    missing=grade(out/'assets/positive1',masked,data,pair[1]['world'],out/'scores/dropped_ROI.json')
    assert removed>0 and missing['status']=='scored' and not missing['joint_success'] and not missing['gates']['valid_coverage']
    assert missing['images']['summary']['novel']['rgb_MAE']>0 and missing['images']['summary']['novel']['Z_MAE_m']>0
    controls.append({'name':'dropped_ROI','joint_success':False,'removed_pixels_across_views':removed,'gates':missing['gates']})
    # Reuse actual exported diagnostic predictions; no new neural call here.
    models=[]
    for case,name,truths,mode in [(0,'M_single',[0,1],'single'),(1,'M_dual0',[0],'dual'),(2,'M_dual1',[1],'dual'),(3,'S_single',[0,1],'single')]:
        prediction=core/f'package/outputs/case-{case:02d}/prediction.json';asset=out/'assets'/name;export(prediction,asset)
        renders=out/'renders'/name;r=run(asset,targets,renders);render_calls+=r['triangle_render_calls']
        for branch in truths:
            result=grade(asset,renders,data,pair[branch]['world'],out/'scores'/f'{name}-truth{branch}.json',mode)
            assert result['status']=='scored',(name,result)
            models.append({'name':name,'truth_branch':branch,'joint_success':result['joint_success'],'gates':result['gates'],
                           'geometry_F1':result['geometry_targets']['F1'],'branch':result['branch'],'images':result['images']['summary']})
        print('Scored model '+name,flush=True)
    pixel=[]
    for case,branch in [(4,0),(5,1)]:
        r=grade_pixels(core/f'package/outputs/case-{case:02d}',data,pair[branch]['world'],out/'scores'/f'V_dual{branch}.json')
        assert r['joint_success'] is None and r['geometry_targets'] is None
        pixel.append({'name':f'V_dual{branch}','status':r['status'],'images':r['images']['summary'],'missing_outputs':r['missing_outputs']})
    # No common pixels yields undefined error, not a perfect zero.
    dummy={'linear_rgb':np.zeros((64,96,3)),'depth':np.zeros((64,96)),'valid':np.zeros((64,96),bool)}
    cameras={v['id']:{k:v[k] for k in ['K','c2w']} for v in read_json(targets)['views'][:2]}
    consistency=reprojection({n:dummy for n in cameras},cameras)
    assert consistency['matched_queries']==0 and consistency['Z_MAE_m_on_matches'] is None
    result={'passed':True,'controls':controls,'single_view_wrong_completion_observed_pass':True,'models':models,'pixel_models':pixel,
            'triangle_render_calls':render_calls,'scored_asset_worlds':len(cases)+1+1+len(models),'scored_pixel_worlds':2,
            'zero_common_error_is_null':True,'new_neural_calls':0,'optimizer_updates':0,
            'scope':'one diagnostic held-out layout pair; not the full CPU test/OOD queue or a full training result'}
    write_json(out/'checks.json',result);print(json.dumps({k:v for k,v in result.items() if k not in ['controls','models','pixel_models']}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--core-package',required=True);p.add_argument('--out',required=True);a=p.parse_args();main(a.data,a.core_package,a.out)
