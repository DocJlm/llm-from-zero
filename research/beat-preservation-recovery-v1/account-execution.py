"""Keep physical repeats separate from logical six-step trajectories."""
from pathlib import Path
import json,hashlib,fnmatch
root=Path(__file__).resolve().parents[2];d=Path(__file__).parent
def read(p):return json.loads(p.read_text(encoding='utf8'))
def write(p,x):
    assert not p.exists(),p;p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def tally(runs):
    groups={'training':[],'main_and_historical_sampling':[]}
    for p in sorted(runs.glob('*/summary.json')):
        s=read(p)
        if s.get('kind')=='train153-v1':groups['training'].append({'directory':p.parent.name,'counts':s['physical_counts'],'logical_step':s['step']})
        elif s.get('kind')=='sample153-v1':groups['main_and_historical_sampling'].append({'directory':p.parent.name,'counts':s['physical_counts'],'requested':s['requested']})
    diagnostic=read(runs/'training-check-v1/results.json')['physical_counts'];recovery=read(runs/'sampling-recovery-v1/results.json')['physical_counts'];negative=read(runs/'generation-state-check-v1/results.json')['physical_counts']
    training=[g['counts'] for g in groups['training']];sampling=[g['counts'] for g in groups['main_and_historical_sampling']]+[recovery,negative]
    result={'torch_forward_entries':sum(c['training_forwards']+c['validation_forwards'] for c in training)+diagnostic['forward_calls'],
            'explicit_encoder_entries':sum(c['encode_calls']+c['validation_encode_calls'] for c in sampling)+diagnostic['encode_calls']+sum(c['validation_encode_calls'] for c in training),
            'explicit_velocity_entries':sum(c['velocity_calls']+c['validation_velocity_calls'] for c in sampling)+diagnostic['velocity_calls']+sum(c['validation_velocity_calls'] for c in training),
            'backward_calls':sum(c['backwards'] for c in training),'optimizer_updates':sum(c['optimizer_updates'] for c in training),
            'disk_sample_rendered_requests':sum(c['rendered_requests'] for c in sampling),'copied_committed_requests':sum(c['copied_requests'] for c in sampling),
            'longest_training_trajectory':max(g['logical_step'] for g in groups['training'])}
    return {'totals':result,'groups':groups,'standalone_development_and_condition_probe':diagnostic,'sampling_recovery':recovery,'rejected_sampling_states':negative,'counting_rule':'Explicit methods exclude nested calls inside forward; every velocity entry is real small-model computation. Validation replay is included. Counts are physical repeats, not a single learned trajectory.'}
def tensor_inventory(base):
    rows=[]
    for p in sorted(base.rglob('*')):
        if p.is_file() and fnmatch.fnmatch(p.name,'*.pt*'):
            raw=p.read_bytes();rows.append({'path':p.relative_to(base).as_posix(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
    return {'files':len(rows),'includes_deliberately_invalid_containers':True,'members':rows}
assert read(d/'portable-result.json')['passed']
local=root/'labs/153-beat-preservation/results/recovery-v1';portable=root/'tmp/beat-preservation-recovery-v1/portable/fresh-workflow/runs'
a=tally(local);b=tally(portable)
assert a['totals']['optimizer_updates']==38 and b['totals']['optimizer_updates']==24
assert a['totals']['torch_forward_entries']==50 and b['totals']['torch_forward_entries']==36
assert a['totals']['explicit_velocity_entries']==5031 and b['totals']['explicit_velocity_entries']==4007
assert a['totals']['explicit_encoder_entries']==177 and b['totals']['explicit_encoder_entries']==145
write(d/'execution-accounting.json',{'local':a,'portable':b,'maximum_steps':6,'full_2000_update_learning_completed':False,'GPU_calls':0,'external_inference_calls':0,'downloaded_weights':0,'dependency_installs':0,'new_agents':0,'audio_listening':False})
write(d/'local-tensor-files.json',tensor_inventory(local));write(d/'portable-tensor-files.json',tensor_inventory(portable))
print(json.dumps({'local':a['totals'],'portable':b['totals']}))
