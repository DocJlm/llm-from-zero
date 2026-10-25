from pathlib import Path
from collections import Counter
import copy,hashlib,json,os,shutil,subprocess,sys,time
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation';sys.path.insert(0,str(L))
from reservation_io import read_jsonl
from reservation_queue import run_queue,Lease,QueueBusy,unseal,atomic_json
from reservation_report import build_report
root=L/'runs/queue-v2';root.mkdir(parents=True,exist_ok=False)
def write(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
def lines(path,rows):
    with path.open('x',encoding='utf8',newline='\n') as f:
        for row in rows:f.write(json.dumps(row,ensure_ascii=False,sort_keys=True)+'\n')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
x=[];truth=[]
for split in ['test','ood']:
    x+=read_jsonl(L/'data-v2/diagnostic'/split/'inputs.jsonl');truth+=read_jsonl(L/'data-v2/diagnostic'/split/'truth.jsonl')
lines(root/'inputs.jsonl',x);lines(root/'truth.jsonl',truth)
model=L/'runs/core-v2/sft-continuous/model.pt';inputs=root/'inputs.jsonl';checks=[];committed_calls=Counter()
def check(name,value):assert value,name;checks.append(name)
def rejects(name,fn):
    try:fn()
    except (ValueError,QueueBusy):checks.append(name)
    else:raise AssertionError(name)
continuous=run_queue(model,inputs,root/'continuous',batch_size=4);committed_calls.update(continuous['summary']['calls_committed'])
check('continuous_complete_full_denominator',continuous['summary']['input_rows']==continuous['summary']['completed_rows']==16)
partial=run_queue(model,inputs,root/'resumed',batch_size=4,max_batches=1)
check('bounded_invocation_stops_after_committed_batch',partial['new_batches']==1 and partial['summary']['pending_rows']==12)
partial_score=build_report(inputs,root/'truth.jsonl',root/'resumed/responses.jsonl',root/'resumed');write(root/'partial-report.json',partial_score)
check('pending_inputs_remain_in_score_denominator',partial_score['summary']['total']==16 and partial_score['execution_counts']['missing']==12)
atomic_json(root/'resumed/cursor.json',{'completed_indices':[0,1,2,3],'cached_only':True})
resumed=run_queue(model,inputs,root/'resumed',batch_size=4);committed_calls.update(resumed['summary']['calls_committed'])
check('cursor_cannot_skip_uncommitted_batches',resumed['new_batches']==3 and resumed['summary']['pending_rows']==0)
check('resumed_output_bytes_equal_continuous',(root/'continuous/responses.jsonl').read_bytes()==(root/'resumed/responses.jsonl').read_bytes())
noop=run_queue(model,inputs,root/'resumed',batch_size=4)
check('completed_reopen_no_model_load_or_forward',noop['new_batches']==0 and not noop['model_loaded'] and noop['new_calls']=={})
command=[sys.executable,'-B','-X','utf8',str(L/'queue_cli.py'),'--model',str(model),'--inputs',str(inputs),'--out',str(root/'crashed'),'--batch-size','4']
log=(D/'killed-queue-v2.log').open('wb')
kill_command=command[:4]+[str(D/'kill-target.py'),str(D/'kill-target-pid.json'),*command[4:]]
proc=subprocess.Popen(kill_command,cwd=R,stdout=log,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
deadline=time.monotonic()+60
try:
    while not (root/'crashed/shards/000000.json').exists():
        if proc.poll() is not None:raise AssertionError('child exited before first committed shard')
        if time.monotonic()>deadline:raise AssertionError('no committed shard before diagnostic deadline')
        time.sleep(.02)
    live=proc.poll() is None;check('fault_injection_targets_confirmed_live_owned_process',live)
    worker=json.loads((D/'kill-target-pid.json').read_text('utf8'))
    if os.name=='nt':
        killed=subprocess.run(['taskkill','/PID',str(proc.pid),'/T','/F'],capture_output=True)
        (D/'kill-tree.log').write_bytes(killed.stdout+killed.stderr)
        assert killed.returncode==0,'owned process tree termination failed'
    else:proc.kill()
    exit_code=proc.wait(timeout=15)
finally:
    if proc.poll() is None:
        if os.name=='nt':subprocess.run(['taskkill','/PID',str(proc.pid),'/T','/F'],capture_output=True)
        else:proc.kill()
        proc.wait(timeout=15)
    log.close()
release_deadline=time.monotonic()+5
while True:
    try:
        with Lease(root/'crashed/queue.lock'):pass
        break
    except QueueBusy:
        if time.monotonic()>release_deadline:raise
        time.sleep(.02)
before={p.name:sha(p) for p in (root/'crashed/shards').glob('*.json')}
after=run_queue(model,inputs,root/'crashed',batch_size=4);committed_calls.update(after['summary']['calls_committed'])
check('OS_lease_released_after_real_process_exit',after['summary']['complete'])
check('committed_shards_not_regenerated_after_crash',all(sha(root/'crashed/shards'/name)==digest for name,digest in before.items()) and after['new_batches']==4-len(before))
check('crash_resumed_output_bytes_equal_continuous',(root/'crashed/responses.jsonl').read_bytes()==(root/'continuous/responses.jsonl').read_bytes())
shutil.copytree(root/'continuous',root/'tampered')
path=root/'tampered/shards/000000.json';item=json.loads(path.read_text('utf8'));item['payload']['responses'][0]['response']='tampered';write(path,item)
rejects('tampered_committed_shard_rejected',lambda:run_queue(model,inputs,root/'tampered',batch_size=4))
rejects('changed_decode_budget_rejected',lambda:run_queue(model,inputs,root/'continuous',batch_size=4,max_new_tokens=126))
changed=copy.deepcopy(x);changed[0]['context']+=' ';lines(root/'changed-inputs.jsonl',changed)
rejects('changed_input_rejected',lambda:run_queue(model,root/'changed-inputs.jsonl',root/'continuous',batch_size=4))
lines(root/'duplicate-inputs.jsonl',[x[0],x[0]])
rejects('duplicate_registered_input_rejected',lambda:run_queue(model,root/'duplicate-inputs.jsonl',root/'must-not-exist'))
with Lease(root/'continuous/queue.lock'):
    command[command.index('--out')+1]=str(root/'continuous')
    overlap=subprocess.run(command,cwd=R,capture_output=True)
    (D/'overlap-rejection-v2.log').write_bytes(overlap.stdout+overlap.stderr)
    check('overlapping_process_rejected_by_held_OS_lease',overlap.returncode!=0 and b'live OS lease holder' in overlap.stderr)
bad=copy.deepcopy(x[:2]);bad[1]['context']='X '*3000;lines(root/'encoding-failure-inputs.jsonl',bad);lines(root/'encoding-failure-truth.jsonl',truth[:2])
failure=run_queue(model,root/'encoding-failure-inputs.jsonl',root/'encoding-failure',batch_size=1);committed_calls.update(failure['summary']['calls_committed'])
score=build_report(root/'encoding-failure-inputs.jsonl',root/'encoding-failure-truth.jsonl',root/'encoding-failure/responses.jsonl',root/'encoding-failure');write(root/'encoding-failure-report.json',score)
check('real_encoding_failure_preserves_row_and_denominator',failure['summary']['statuses']['error']==1 and score['summary']['total']==2 and score['execution_counts']['error']==1)
check('terminal_failure_not_silently_retried',run_queue(model,root/'encoding-failure-inputs.jsonl',root/'encoding-failure',batch_size=1)['new_calls']=={})
pair=run_queue(model,L/'interventions-v1/inputs.jsonl',root/'pairs',batch_size=4);committed_calls.update(pair['summary']['calls_committed'])
pair_report=build_report(L/'interventions-v1/inputs.jsonl',L/'interventions-v1/truth.jsonl',root/'pairs/responses.jsonl',root/'pairs',L/'interventions-v1/pairs.jsonl');write(root/'pair-report.json',pair_report)
check('actual_intervention_queue_preserves_all_pairs',pair_report['summary']['total']==32 and pair_report['pairs']['pairs']==16)
final_report=build_report(inputs,root/'truth.jsonl',root/'continuous/responses.jsonl',root/'continuous');write(root/'report.json',final_report)
result={'passed':True,'checks':len(checks),'cases':checks,'continuous':continuous,'resumed':resumed,'noop':noop,
        'crash':{'pid':proc.pid,'worker_identity':worker,'confirmed_live_before_kill':live,'terminal_exit':exit_code,'retained_shards':len(before),'resumed':after,
                 'discarded_partial_batch_call_count':'not captured; committed counters are not total attempted inference cost'},
        'observed_committed_calls':dict(committed_calls),'committed_input_rows_with_repeated_runs':82,
        'actual_test_and_condition_OOD_summary':final_report['summary'],'actual_pairs_summary':{k:v for k,v in pair_report['pairs'].items() if k!='details'},
        'neural_backward_calls':0,'updates':0,'scope':'real SFT12 diagnostic model; graceful and killed-process recovery, corruption/overlap rejection, encoding failure, 16 intervention pairs'}
write(D/'queue-checks-v2.json',result);print(json.dumps({k:v for k,v in result.items() if k in ['passed','checks','observed_committed_calls','committed_input_rows_with_repeated_runs','updates']}))
