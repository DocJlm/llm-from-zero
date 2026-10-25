from pathlib import Path
from collections import Counter
import copy,hashlib,json,shutil,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation';sys.path.insert(0,str(L))
from reservation_io import read_jsonl
from reservation_backend_queue import run_backend_queue
from reservation_backend_report import backend_report,aggregate_backend_seeds
from reservation_queue import Lease,QueueBusy
root=L/'runs/ptq-evaluation-v1';root.mkdir(exist_ok=False)
def save(path,x):path.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
truth=read_jsonl(L/'data-v2/diagnostic/test/truth.jsonl')+read_jsonl(L/'data-v2/diagnostic/ood/truth.jsonl')
with (root/'truth.jsonl').open('x',encoding='utf8',newline='\n') as f:
    for row in truth:f.write(json.dumps(row,ensure_ascii=False,sort_keys=True)+'\n')
inputs=L/'runs/fusion-eval-v1/inputs.jsonl';candidates=L/'runs/fusion-eval-v1/neural-candidates.jsonl'
checks=[];results={};new_calls=Counter();probe_calls=Counter()
def check(name,value):assert value,name;checks.append(name)
def rejects(name,fn):
    try:fn()
    except (ValueError,QueueBusy):checks.append(name)
    else:raise AssertionError(name)
plan=json.loads((D/'probe-plan.json').read_text('utf8'))
for item in plan:
    name=item['name'];backend=item['backend'];model=L/item['model'];base=L/'runs/ptq-probes-v1'/name
    assert json.loads((D/('probe-'+name+'-v1.status.json')).read_text('utf8'))['exit_code']==0
    measurement=json.loads((base/'measurement.json').read_text('utf8'));probe_calls.update(measurement['queue']['summary']['calls_committed'])
    report=backend_report(inputs,root/'truth.jsonl',base/'queue/responses.jsonl',base/'queue');save(root/(name+'-report.json'),report)
    cp=candidates if backend.endswith('fusion') else None
    partial=run_backend_queue(backend,model,inputs,root/(name+'-resume'),cp,max_batches=1);new_calls.update(partial['new_calls'])
    check(name+'_partial_keeps_pending_rows',partial['summary']['pending_rows']==12)
    (root/(name+'-resume')/'cursor.json').write_text('invalid cursor cache\n',encoding='utf8',newline='\n')
    resumed=run_backend_queue(backend,model,inputs,root/(name+'-resume'),cp);new_calls.update(resumed['new_calls'])
    check(name+'_resumed_bytes_match_fresh_probe',(root/(name+'-resume')/'responses.jsonl').read_bytes()==(base/'queue/responses.jsonl').read_bytes())
    noop=run_backend_queue(backend,model,inputs,root/(name+'-resume'),cp)
    check(name+'_complete_reopen_no_load_or_inference',noop['new_calls']=={} and not noop['model_loaded'] and noop['new_rows']==0)
    seeds=aggregate_backend_seeds([report]);save(root/(name+'-seeds.json'),seeds)
    check(name+'_missing_seeds_leave_mean_null',seeds['missing']==[29,43] and seeds['mean_joint_rate'] is None)
    values=read_jsonl(base/'queue/responses.jsonl');fp_name='fusion-fp32' if backend.endswith('fusion') else 'base-fp32'
    reference=read_jsonl(L/'runs/ptq-probes-v1'/fp_name/'queue/responses.jsonl')
    results[name]={'summary':report['summary'],'execution_counts':report['execution_counts'],
                   'changed_raw_output_rows_vs_FP32':sum(a['raw_response']!=b['raw_response'] for a,b in zip(values,reference)),
                   'process_peak_working_set_bytes':measurement['after_inference']['peak_working_set_bytes'],
                   'driver_seconds_after_imports':measurement['driver_seconds_after_imports'],'queue_model_calls':measurement['queue']['summary']['calls_committed'],
                   'quantization':report['quantization'],'missing_seeds':seeds['missing']}
check('base_adapter_matches_legacy_queue_bytes',(L/'runs/ptq-probes-v1/base-fp32/queue/responses.jsonl').read_bytes()==(L/'runs/queue-v2/continuous/responses.jsonl').read_bytes())
check('fusion_adapter_matches_original_inference_bytes',(L/'runs/ptq-probes-v1/fusion-fp32/queue/responses.jsonl').read_bytes()==(L/'runs/fusion-eval-v1/fusion_neural-responses.jsonl').read_bytes())
fusion_model=L/'ptq-v1/fusion/int4/selected.qpack';queue=root/'fusion-int4-resume'
changed=read_jsonl(candidates);changed[0]['candidates'][0]['provider']='changed metadata'
with (root/'changed-candidates.jsonl').open('x',encoding='utf8',newline='\n') as f:
    for row in changed:f.write(json.dumps(row,ensure_ascii=False,sort_keys=True)+'\n')
rejects('candidate_bytes_change_refuses_reuse',lambda:run_backend_queue('ptq-fusion',fusion_model,inputs,queue,root/'changed-candidates.jsonl'))
rejects('decode_budget_change_refuses_reuse',lambda:run_backend_queue('ptq-fusion',fusion_model,inputs,queue,candidates,max_new_tokens=126))
rejects('fusion_requires_candidates',lambda:run_backend_queue('fusion',L/'runs/fusion-v1/continuous/model.pt',inputs,root/'missing-candidates'))
rejects('base_rejects_candidate_path',lambda:run_backend_queue('base',L/'runs/core-v2/sft-continuous/model.pt',inputs,root/'unexpected-candidates',candidates))
rejects('corrupt_pack_refused',lambda:run_backend_queue('ptq-base',L/'runs/ptq-controls-v1/bad_declared_hash.qpack',inputs,root/'bad-pack'))
rejects('wrong_packed_model_kind_refused',lambda:run_backend_queue('ptq-base',fusion_model,inputs,root/'wrong-kind'))
shutil.copytree(queue,root/'tampered-shard');path=root/'tampered-shard/shards/000000.json';blob=json.loads(path.read_text('utf8'));blob['payload']['responses'][0]['response']='tampered';save(path,blob)
rejects('modified_shard_refused',lambda:run_backend_queue('ptq-fusion',fusion_model,inputs,root/'tampered-shard',candidates))
with Lease(queue/'queue.lock'):
    command=[sys.executable,'-B','-X','utf8',str(L/'backend_queue_cli.py'),'--backend','ptq-fusion','--model',str(fusion_model),'--inputs',str(inputs),'--candidates',str(candidates),'--out',str(queue)]
    proc=subprocess.run(command,cwd=R,capture_output=True);(D/'backend-overlap-rejection.log').write_bytes(proc.stdout+proc.stderr)
    check('actual_overlapping_process_refused',proc.returncode!=0 and b'live OS lease holder' in proc.stderr)
one=json.loads((root/'base-int4-report.json').read_text('utf8'))
rejects('duplicate_seed_not_pooled',lambda:aggregate_backend_seeds([one,one]))
fake=copy.deepcopy(one);fake['metadata']['model']['training_signature']['seed']=29;fake['metadata']['model']['quantization']['bits']=8
rejects('mixed_bit_width_metadata_not_pooled',lambda:aggregate_backend_seeds([one,fake]))
selected={}
for kind in ['base','fusion']:
    calibration=json.loads((L/'ptq-v1'/kind/'calibration-results.json').read_text('utf8'))
    train=read_jsonl(L/'data-v2/diagnostic/train/inputs.jsonl')[:8]
    check(kind+'_calibration_ids_are_training_first8',calibration['contract']['identities']==[{k:r[k] for k in ['id','instruction_lang']} for r in train] and not calibration['contract']['test_or_validation_used'])
    for bits in [4,8]:
        best=min([t for t in calibration['trials'] if t['bits']==bits],key=lambda t:(t['calibration_logit_mse'],-t['clip_factor']))
        choice=calibration['selected'][str(bits)];check(kind+str(bits)+'_selected_only_by_registered_calibration_MSE',choice['clip_factor']==best['clip_factor'] and Path(choice['path']).read_bytes()==Path(best['pack']['path']).read_bytes())
    selected[kind]=calibration['selected']
result={'passed':True,'checks':len(checks),'cases':checks,'results':results,'selected_storage':selected,'fresh_probe_calls':dict(probe_calls),'new_recovery_queue_calls':dict(new_calls),
        'fresh_probe_input_rows':96,'recovery_input_rows':96,'neural_backward_calls':0,'updates':0,
        'scope':'six fresh processes and six partial-resume comparisons, test8 plus condition-only OOD8; no native low-bit execution, no multi-seed or general quality claim',
        'mock_metadata_seed_test_only':True}
save(D/'queue-evaluation-checks.json',result);print(json.dumps({'passed':True,'checks':len(checks),'joint':{k:v['summary']['joint_rate'] for k,v in results.items()},'peak_bytes':{k:v['process_peak_working_set_bytes'] for k,v in results.items()}}))
