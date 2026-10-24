"""Check the frozen experiment budget, geometry and parameter accounting; no training."""
from pathlib import Path
import argparse,itertools
from protocol import ROOT,SPEC,read_json,jsonl,write_json,file_sha

def run(data,out):
    data=Path(data);out=Path(out);out.mkdir(parents=True,exist_ok=False)
    plan=read_json(ROOT/'plan-v1.json');model=read_json(ROOT/'model-spec-v1.json');checks=[]
    def check(name,ok):assert bool(ok),name;checks.append(name)
    jobs=plan['jobs'];check('nine_unique_full_jobs',len(jobs)==9 and len({x['id'] for x in jobs})==9)
    check('three_arms_three_seeds', {(x['arm'],x['seed']) for x in jobs}==set(itertools.product(['text','replace','concat'],[152,167,179])))
    check('no_full_run_claim',all(x['status']=='not_started' and all(x[k] is None for k in ['completed_updates','selected_step','validation_strict_success','test_strict_success','wall_seconds','GPU_cost']) for x in jobs))
    check('same_budget',all(x['updates']==2000 and x['global_batch']==8 for x in jobs))
    check('nine_selection_points',plan['validation_steps']==list(range(0,2001,250)))
    check('complete_validation_and_test_splits',plan['full_validation_requests']==plan['full_test_requests_per_condition']==256)
    check('paired_test_conditions',plan['conditions']==['correct','mirror'])
    check('one_velocity_per_Euler_step',plan['sampler']=={'name':'Euler','steps':16,'shift':1.0,'CFG_scale':1.0,'model_evaluations_per_step':1})
    check('diagnostic_budget',plan['diagnostic']['continuous_vs_resume']==[6,[2,4]] and plan['diagnostic']['micro_batch']*plan['diagnostic']['accumulation']==8)
    check('runtime_still_pending',plan['phase']=='design_and_core' and not plan['full_runtime_implemented'] and plan['diagnostic']['status']=='not_started')
    check('no_default_cloud_GPU',not plan['cloud_GPU_authorized_for_default_run'])
    check('four_color_split_balance',SPEC['expected_splits']=={'train':1536,'val':256,'test':256})
    tasks=[]
    for split in ['train','val','test']:tasks+=jsonl(data/'private'/f'targets-{split}.jsonl')
    centers=[(x,y) for row in tasks for x,y in row['centers']]
    check('all_boat_pixels_on_canvas',all(3<=x<=28 and 3<=y<=29 for x,y in centers))
    check('boat_cannot_overlap_marker_row',min(y-2 for x,y in centers)>0)
    check('turn_markers_on_canvas',all(1<=r['marker_x']<=30 for r in tasks))
    check('family_world_task_counts',len({tuple(r['family']) for r in tasks})==32 and len({r['world_id'] for r in tasks})==256 and len(tasks)==2048)
    glyph_pixels=sum(row.count('#') for row in SPEC['boat_rows']);den=12*3*(32*32+31*glyph_pixels)
    check('future_loss_denominator',glyph_pixels==19 and den==58068)
    # Independently add each affine/normalization layer's trainable scalars.
    d=48;components={'input_projection':(7*8*8+1)*d,'text_embedding':12*d,'noise_MLP':2*(d+1)*d,'two_blocks':2*(4*d+(d+1)*3*d+(d+1)*d+(d+1)*96+(96+1)*d),'final_norm':2*d,'output_projection':(d+1)*3*8*8}
    check('independent_parameter_formula',sum(components.values())==74256)
    check('configured_architecture', all(model[k]==v for k,v in {'height':32,'width':32,'frames':13,'patch':8,'width_dim':48,'layers':2,'heads':4,'ff_dim':96,'vocab_size':12,'text_tokens':9}.items()))
    selection=read_json(ROOT/'diagnostic-requests-v1.json')
    for split in ['val','test']:
        rows={r['id']:r for r in tasks if r['id'] in selection[split]};check(split+'_diagnostic_8_unique',len(selection[split])==len(set(selection[split]))==len(rows)==8)
        check(split+'_diagnostic_four_colors_two_turns',{(r['color'],r['turn_frame']) for r in rows.values()}==set(itertools.product(range(4),[4,8])))
        public_ids={r['id'] for r in jsonl(data/'public'/f'{split}.jsonl')};check(split+'_diagnostic_ids_stay_in_split',set(rows)<=public_ids)
    report={'passed':True,'checks':len(checks),'check_names':checks,'parameter_components':components,'planned_full_jobs':9,'planned_optimizer_updates':9*2000,'planned_train_clip_presentations':9*2000*8,'planned_validation_clips':9*9*256,'planned_test_clips':9*2*256,'planned_Euler_sample_evaluations':(9*9*256+9*2*256)*16,'sample_evaluations_are_not_batched_forward_call_counts':True,'planned_diagnostic_test_clips':3*2*8,'current_optimizer_updates':0,'full_execution':False,'source_files':[{'path':n,'sha256':file_sha(ROOT/n)} for n in ['plan-v1.json','diagnostic-requests-v1.json','training-design.md','model-spec-v1.json']]}
    write_json(out/'report.json',report);print({k:v for k,v in report.items() if k not in ['check_names','source_files','parameter_components']})
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--out',required=True);a=p.parse_args();run(a.data,a.out)
