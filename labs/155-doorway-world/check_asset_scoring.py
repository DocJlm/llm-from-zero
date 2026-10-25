import argparse,copy,json,shutil
from pathlib import Path
import numpy as np
from doorway_world.io import read_json,write_json,save_arrays,digest
from doorway_assets.score import grade

def main(data,controls,out):
    data=Path(data);controls=Path(controls);out=Path(out);out.mkdir(parents=True,exist_ok=False)
    positive=read_json(controls/'scores/positive1.json');world=positive['world'];checks=[]
    def check(name,ok,detail=None):assert bool(ok),(name,detail);checks.append({'name':name,'passed':True,'detail':detail})
    missing=grade(out/'absent',controls/'renders/positive1',data,world,out/'missing-asset.json')
    check('missing_asset_kept_in_denominator',missing['status']=='artifact_failure' and missing['included_in_denominator'] and missing['joint_success'] is False)
    for name in ['missing_camera','duplicate_camera','changed_camera','nonfinite_RGB']:
        path=out/name;shutil.copytree(controls/'renders/positive1',path);meta=read_json(path/'renders.json')
        if name=='missing_camera':meta['views'].pop()
        elif name=='duplicate_camera':meta['views'][1]['id']=meta['views'][0]['id']
        elif name=='changed_camera':meta['views'][0]['c2w'][0][3]+=.1
        else:
            first=meta['views'][0];f=path/first['file']
            with np.load(f,allow_pickle=False) as z:a={k:z[k] for k in z.files}
            a['linear_rgb'][0,0,0]=np.nan;save_arrays(f,a);first['sha256']=digest(f)
        write_json(path/'renders.json',meta)
        r=grade(controls/'assets/positive1',path,data,world,out/f'{name}.json')
        check('reject_'+name,r['status']=='artifact_failure' and r['included_in_denominator'] and r['joint_success'] is False,r.get('reason'))
    path=out/'collision_mismatch';shutil.copytree(controls/'assets/positive1',path)
    boxes=read_json(path/'collision.json');b=next(x for x in boxes['boxes'] if x['category']==1)
    b['lo'][0]+=20;b['hi'][0]+=20;write_json(path/'collision.json',boxes)
    meta=read_json(path/'scene.json');meta['collision']['sha256']=digest(path/'collision.json');write_json(path/'scene.json',meta)
    views=out/'collision_mismatch_views';shutil.copytree(controls/'renders/positive1',views)
    receipt=read_json(views/'renders.json');receipt['scene_sha256']=digest(path/'scene.json');write_json(views/'renders.json',receipt)
    r=grade(path,views,data,world,out/'collision_mismatch.json')
    check('collision_and_mesh_disagreement_cannot_pass',r['status']=='scored' and not r['gates']['representations_agree'] and not r['joint_success'])
    r=read_json(controls/'scores/empty_asset.json')
    check('empty_image_fixed_penalties',all(r['images']['summary'][s]['rgb_MAE']==1 and r['images']['summary'][s]['Z_MAE_m']==10 and r['images']['summary'][s]['valid_coverage']==0 for s in ['seen','novel']))
    check('empty_geometry_is_zero_not_missing_denominator',r['geometry_targets']['precision']==r['geometry_targets']['completeness']==r['geometry_targets']['F1']==0)
    a=read_json(controls/'scores/positive0.json');b=read_json(controls/'scores/positive1.json')
    check('same_hidden_ROI_for_both_truth_branches',[v['shared_shelf_ROI']['pixels'] for v in a['images']['views']]==[v['shared_shelf_ROI']['pixels'] for v in b['images']['views']])
    single=read_json(controls/'scores/wrong_present_single.json')
    check('single_seen_is_C0_not_C1_average',[v['id'] for v in single['images']['views'] if v['group']=='seen']==['C0']
          and 'additional_unseen' in single['images']['summary'] and single['single_view_observed_constraint_pass'])
    a=read_json(controls/'scores/M_single-truth0.json');b=read_json(controls/'scores/M_single-truth1.json');p=a['branch']['probability']
    check('paired_single_calibration_oracle',p==b['branch']['probability'] and np.isclose((a['branch']['Brier']+b['branch']['Brier'])/2,.25+(p-.5)**2)
          and sum(x['branch']['correct'] for x in [a,b])==1)
    v=read_json(controls/'scores/V_dual0.json')
    check('V_mesh_and_collision_are_unprovided',v['geometry_targets'] is None and v['collision'] is None and v['joint_success'] is None and v['included_in_image_denominator'])
    result={'passed':True,'groups':len(checks),'checks':checks,'additional_complete_asset_grades':1,
            'new_triangle_renders':0,'new_neural_calls':0,'optimizer_updates':0}
    write_json(out/'checks.json',result);print(json.dumps({k:v for k,v in result.items() if k!='checks'}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--controls',required=True);p.add_argument('--out',required=True);a=p.parse_args();main(a.data,a.controls,a.out)
