from pathlib import Path
import copy,json,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation';sys.path.insert(0,str(L))
from reservation_report import build_report,aggregate_seeds
from reservation_io import read_jsonl
root=L/'runs/report-controls-v1';root.mkdir(parents=True,exist_ok=False)
def lines(path,rows):
    with path.open('x',encoding='utf8',newline='\n') as f:
        for row in rows:f.write(json.dumps(row,ensure_ascii=False,sort_keys=True)+'\n')
def write(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
checks=[]
def check(name,value):assert value,name;checks.append(name)
def rejects(name,fn):
    try:fn()
    except ValueError:checks.append(name)
    else:raise AssertionError(name)
base=L/'data-v2/full/ood';truth=read_jsonl(base/'truth.jsonl')
positive=[{'id':t['id'],'instruction_lang':t['instruction_lang'],'response':t['reference']} for t in truth]
lines(root/'references.jsonl',positive)
report=build_report(base/'inputs.jsonl',base/'truth.jsonl',root/'references.jsonl');write(root/'reference-report.json',report)
check('all512_reference_controls_retained',report['summary']['total']==512 and report['summary']['joint_rate']==1)
check('direction_denominators_partition_all_inputs',sum(v['summary']['total'] for v in report['by_direction'].values())==512)
check('contract_mode_denominators_partition_all_inputs',set(report['by_mode'])=={'basic','terms','placeholders','structured'} and sum(v['summary']['total'] for v in report['by_mode'].values())==512)
check('all_three_OOD_slices_present',set(report['by_ood_slice'])=={'condition','object','both'} and sum(v['summary']['total'] for v in report['by_ood_slice'].values())==512)
check('bootstrap_uses_semantic_groups',report['bootstrap']['groups']<512 and report['bootstrap']['interval']==[1.,1.])
lines(root/'missing.jsonl',[]);missing=build_report(base/'inputs.jsonl',base/'truth.jsonl',root/'missing.jsonl')
check('no_responses_keep512_failures',missing['summary']['total']==512 and missing['execution_counts']=={'missing':512} and missing['summary']['joint_rate']==0)
bad=copy.deepcopy(positive);bad[0]['generation_status']='budget_exhausted';lines(root/'invalid-completion.jsonl',bad)
rejects('nonempty_truncated_response_rejected',lambda:build_report(base/'inputs.jsonl',base/'truth.jsonl',root/'invalid-completion.jsonl'))
base=L/'interventions-v1';truth=read_jsonl(base/'truth.jsonl');pairs=read_jsonl(base/'pairs.jsonl')
responses=[{'id':t['id'],'instruction_lang':t['instruction_lang'],'response':t['reference']} for t in truth];lines(root/'pair-positive.jsonl',responses)
good=build_report(base/'inputs.jsonl',base/'truth.jsonl',root/'pair-positive.jsonl',pairs_path=base/'pairs.jsonl');write(root/'pair-positive-report.json',good)
check('pair_positive_joint16of16',good['pairs']['pairs']==16 and good['pairs']['both_joint_rate']==1 and good['pairs']['unchanged_slots_correct_both_rate']==1)
stale=copy.deepcopy(responses)
for i in range(1,len(stale),2):stale[i]['response']=stale[i-1]['response']
lines(root/'pair-stale.jsonl',stale);bad=build_report(base/'inputs.jsonl',base/'truth.jsonl',root/'pair-stale.jsonl',pairs_path=base/'pairs.jsonl');write(root/'pair-stale-report.json',bad)
check('stale_translation_fails_changed_slot_both',bad['pairs']['changed_slot_correct_both_rate']==0 and bad['pairs']['both_joint_rate']==0)
check('stale_translation_retains_unchanged_slots',bad['pairs']['unchanged_slots_correct_both_rate']==1 and bad['pairs']['unchanged_prediction_slots_equal_rate']==1)
lines(root/'pair-partial.jsonl',responses[::2]);partial=build_report(base/'inputs.jsonl',base/'truth.jsonl',root/'pair-partial.jsonl',pairs_path=base/'pairs.jsonl')
check('pair_missing_arm_not_dropped',partial['pairs']['pairs']==16 and partial['pairs']['both_joint_rate']==0)
lines(root/'duplicate-pairs.jsonl',pairs+[pairs[0]])
rejects('duplicate_pair_rejected',lambda:build_report(base/'inputs.jsonl',base/'truth.jsonl',root/'pair-positive.jsonl',pairs_path=root/'duplicate-pairs.jsonl'))
# Metadata-only fixtures exercise aggregation; these are NOT three trained seed results.
training=json.loads((L/'runs/core-v2/sft-continuous/config.json').read_text('utf8'))
fixture=copy.deepcopy(report);fixture['metadata']={'model':{'training_signature':training},'queue_signature':{'max_new_tokens':127,'batch_size':4}}
one=aggregate_seeds([fixture]);check('missing_seeds_keep_mean_unavailable',one['missing']==[29,43] and one['mean_joint_rate'] is None)
fixtures=[]
for seed,value in [(17,0.),(29,.5),(43,1.)]:
    item=copy.deepcopy(fixture);item['metadata']['model']['training_signature']['seed']=seed;item['summary']['joint_rate']=value;fixtures.append(item)
check('three_mock_seed_arithmetic',aggregate_seeds(fixtures)['mean_joint_rate']==.5)
rejects('duplicate_seed_rejected',lambda:aggregate_seeds([fixture,fixture]))
wrong=copy.deepcopy(fixtures);wrong[1]['metadata']['model']['training_signature']['total_steps']=999
rejects('unequal_training_budget_not_pooled',lambda:aggregate_seeds(wrong))
wrong=copy.deepcopy(fixtures);wrong[1]['input_sha256']='0'*64
rejects('different_evaluation_inputs_not_pooled',lambda:aggregate_seeds(wrong))
write(D/'report-checks.json',{'passed':True,'checks':len(checks),'cases':checks,'reference_rows':512,'pair_positive_rows':32,'stale_pair_rows':32,
                            'mock_seed_metadata_only':True,'model_forward':0,'neural_backward_calls':0,'updates':0,
                            'scope':'reporter arithmetic/denominator controls, not model performance'})
print(json.dumps({'passed':True,'checks':len(checks),'model_forward':0,'updates':0}))
