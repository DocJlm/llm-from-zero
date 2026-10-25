import argparse
import copy
from pathlib import Path
import json
import math
import numpy as np
import torch
from star3d_run.report import summarize,wilson,aggregate,selection_key
from star3d_run.config import make,validate
from star3d_run.metrics import compare_frames,views_to_frames
from star3d.render import render_object,camera,shade,EVAL_CAMERAS,EVAL_LIGHTS
from star3d_assets.controls import OBJECT
from star3d.io import write_json,digest

def main(output):
    out=Path(output)
    if out.exists():raise FileExistsError(out)
    out.mkdir(parents=True);checks=[]
    def check(name,condition,detail=None):
        assert bool(condition),(name,detail);checks.append({'name':name,'passed':True,'detail':detail})
    def reject(name,fn):
        try:fn()
        except ValueError:check(name,True)
        else:raise AssertionError(name)
    ids=['fixture-a','fixture-b','fixture-c'];records=[{'object_id':ids[0],'status':'scored','joint_success':True,'material_error':.1},
                                                   {'object_id':ids[1],'status':'no_surface','joint_success':False,'material_error':None}]
    summary=summarize(ids,records,'field',17,'val','f'*64)
    summary.update(variant='shared',complete=False)
    check('missing_and_no_surface_keep_denominator',summary['successes']==1 and summary['total']==3 and summary['missing_or_failed']==2)
    check('Wilson_zero_and_full',abs(wilson(0,10)[1]-.2775328)<1e-6 and abs(wilson(10,10)[0]-.7224672)<1e-6)
    check('Wilson_small_sample_contains_rate',summary['wilson_95'][0]<1/3<summary['wilson_95'][1])
    reject('duplicate_objects_rejected',lambda:summarize(ids,records+[records[0]],'field',17,'val','f'*64))
    reject('unexpected_objects_rejected',lambda:summarize(ids,[{'object_id':'unknown','status':'scored'}],'field',17,'val','f'*64))
    wrong=copy.deepcopy(summary);wrong['split']='test';reject('test_selection_rejected',lambda:selection_key(wrong,3))
    check('earlier_checkpoint_breaks_exact_tie',selection_key(summary,3)>selection_key(summary,6))
    check('missing_seed_is_incomplete',aggregate([summary])['mean_rate'] is None and aggregate([summary])['missing_seeds']==[29,43])
    reports=[]
    for seed,k in [(17,1),(29,2),(43,3)]:
        rr=[{'object_id':oid,'status':'scored','joint_success':i<k,'material_error':.1} for i,oid in enumerate(ids)]
        reports.append(summarize(ids,rr,'field',seed,'val','f'*64)|{'variant':'shared','complete':True})
    combined=aggregate(reports)
    check('seed_mean_std_not_pooled_independence',math.isclose(combined['mean_rate'],2/3) and math.isclose(combined['sample_std_rate'],1/3) and combined['pooled_wilson'] is None)
    other=copy.deepcopy(reports[1]);other['cohort_sha256']='0'*64;reject('different_cohorts_rejected',lambda:aggregate([reports[0],other,reports[2]]))
    other=copy.deepcopy(reports[1]);other['variant']='single_view';reject('different_variants_rejected',lambda:aggregate([reports[0],other,reports[2]]))
    other=copy.deepcopy(reports[1]);other['complete']=False;partial=aggregate([reports[0],other,reports[2]])
    check('all_seeds_present_but_queue_incomplete',not partial['complete'] and partial['incomplete_seeds']==[29] and partial['mean_rate'] is None)
    c=summarize(ids,[{'object_id':x,'status':'scored','common_pixel_success':True,'material_error':.1} for x in ids],'views',17,'test','f'*64)
    check('view_model_never_gets_asset_rate',c['success_rate']==1 and c['joint_asset_success_rate'] is None)
    for profile,batch,updates,q in [('cpu',4,5000,512),('gpu',16,20000,2048)]:
        cfg=make(profile,'shared',world_size=1,micro_batch=1);check(profile+'_fixed_budget',cfg['global_batch']==batch and cfg['updates']==updates and cfg['queries']==q)
    cfg=make('cpu','shared');cfg['updates']=12;reject('full_budget_not_silently_shortened',lambda:validate(cfg))
    reject('global_batch_must_divide_world',lambda:make('diagnostic','shared',world_size=4))
    # Independent derivation: unequal valid counts require a globally weighted mean.
    w=torch.tensor(1.,dtype=torch.float64,requires_grad=True);full=(w*torch.tensor([1.,2.,3.],dtype=torch.float64)).square().mean();g=torch.autograd.grad(full,w)[0]
    grads=[]
    for x in [[1.,2.],[3.]]:
        z=torch.tensor(1.,dtype=torch.float64,requires_grad=True);local=(z*torch.tensor(x,dtype=torch.float64)).square().sum()*2/3
        grads.append(torch.autograd.grad(local,z)[0])
    check('global_mask_denominator_derivation',torch.allclose(sum(grads)/2,g),{'global_gradient':float(g),'averaged_rank_gradient':float(sum(grads)/2),'tensor_autograd_calls':3})
    frames=[]
    for az,el in EVAL_CAMERAS:
        ref=render_object(OBJECT,az,el,lights=EVAL_LIGHTS)
        frames.append({'mask':ref['mask'],'depth':ref['depth'],'values':np.concatenate([ref['material'],ref['star'][...,None]],-1),'hdr':ref['hdr']})
    oracle=compare_frames(frames,OBJECT,frames);check('common_pixel_oracle',oracle['common_pixel_success'] and oracle['HDR_normalized_MAE']==0)
    folder=out/'flat-depth-fixture';folder.mkdir();rows=[]
    for i in range(10):
        p=folder/f'view-{i:02}.npz';material=np.zeros((64,64,5),dtype='float32');material[...,:3]=.2;material[...,4]=.5
        np.savez_compressed(p,mask=np.ones((64,64),dtype='float32'),depth=np.full((64,64),3.,dtype='float32'),material=material,star=np.zeros((64,64),dtype='float32'))
        rows.append({'start':i,'end':i+1,'path':p.name,'sha256':digest(p)})
    write_json(folder/'progress.json',{'fixture':'analytic_flat_depth_not_a_model_result','kind':'views','identity':{'resolution':16,'chunk_size':4096,
        'input_sha256':'0'*64,'weights_sha256':'0'*64,'inference_signature':'0'*64},'status':'complete','next_offset':10,'chunks':rows})
    derived=views_to_frames(folder);errors=[]
    for i,(az,el) in enumerate(EVAL_CAMERAS):
        normal=camera(az,el)[:3,2][None]
        for li,light in enumerate(EVAL_LIGHTS):
            expected=shade(normal,normal,light,np.full((1,3),.2,dtype='float32'),np.zeros(1,dtype='float32'),np.full(1,.5,dtype='float32'))
            errors.append(float(abs(derived[i]['hdr'][li]-expected).max()))
    check('depth_only_normals_match_calibrated_plane',max(errors)<1e-10 and all(x['normal_valid'].all() for x in derived),{'max_error':max(errors)})
    write_json(out/'checks.json',{'passed':True,'checks':checks,'scope':'analytic/arithmetic protocol fixtures, not trained scores',
        'neural_forwards':0,'tensor_autograd_calls':3,'optimizer_updates':0})
    print(json.dumps({'passed':True,'checks':len(checks)}))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);main(p.parse_args().output)
