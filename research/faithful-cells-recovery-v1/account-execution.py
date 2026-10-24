from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/150-faithful-cells'
def read(p):return json.loads(p.read_bytes())
portable=read(D/'portable-verification-v1.json');assert portable['passed'];P=Path(portable['directory'])/'workflow-new'
train=[f'{stage}-{mode}-v1' for stage in ['target','draft'] for mode in ['full','pause','resume']]
gen=['greedy-ar-v1','greedy-draft-v1','random-full-v1','random-ar-v1','random-reverse-v1','random-prefix9-v1','random-resume7-to9-v1']+[f'random-{kind}{n}-v1' for n in [0,1,7,13] for kind in ['pause','resume']]
parents={f'{stage}-resume-v1':f'{stage}-pause-v1' for stage in ['target','draft']}
parents.update({f'random-resume{n}-v1':f'random-pause{n}-v1' for n in [0,1,7,13]});parents['random-resume7-to9-v1']='random-pause7-v1'
def account(root):
    total={'target_calls':0,'draft_calls':0,'nested_vision_calls':0,'backward_calls':0,'optimizer_updates':0,'generated_committed_tokens':0,'discarded_verified_tokens':0,'restore_replay_target_calls':0};rows=[]
    for name in train+gen:
        key='cumulative_counters' if name in train else 'counters';now=read(root/name/'result.json')[key];before=read(root/parents[name]/'result.json')[key] if name in parents else {k:0 for k in now};delta={k:now[k]-before[k] for k in now};assert all(v>=0 for v in delta.values()),name
        if name in train:
            for k in ['target_calls','draft_calls','nested_vision_calls','backward_calls','optimizer_updates']:total[k]+=delta[k]
        else:
            assert delta['target_attempts']==delta['target_completed'] and delta['draft_attempts']==delta['draft_completed']
            for a,b in [('target_calls','target_completed'),('draft_calls','draft_completed'),('nested_vision_calls','vision_calls'),('generated_committed_tokens','committed_tokens'),('discarded_verified_tokens','discarded_verified_tokens'),('restore_replay_target_calls','replay_target_calls')]:total[a]+=delta[b]
        rows.append({'run':name,'resume_parent':parents.get(name),'actual_increment':delta})
    checks=read(root/'generation-check-v1/result.json');total['target_calls']+=checks['restore_validation_target_calls'];total['nested_vision_calls']+=checks['restore_validation_vision_calls'];total['restore_replay_target_calls']+=checks['restore_validation_target_calls']
    return {'totals':total,'runs':rows,'additional_generation_validator_target_calls':checks['restore_validation_target_calls'],'transparent_fixtures_not_in_neural_totals':read(root/'generation-rules-v1/result.json')['transparent_fixture_counts']}
main=account(L);outside=account(P);total={k:main['totals'][k]+outside['totals'][k] for k in main['totals']};assert total['optimizer_updates']==48 and total['backward_calls']==48
result={'main':main,'portable':outside,'combined':total,'resume_deltas_subtract_saved_parent_counts':True,'nested_vision_calls_are_already_inside_target_calls':True,'longest_target_training':6,'longest_draft_training':6,'GPU_runs':0,'external_inference_calls':0,'cloud_GPU_fees':0}
with (D/'execution-accounting-v1.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(total)
