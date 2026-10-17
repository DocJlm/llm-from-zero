"""Read D declarations and compute finite exact arithmetic; no torch/network/process group."""
from pathlib import Path
from datetime import datetime,timezone
from fractions import Fraction as F
import argparse,hashlib,json,math,platform
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def ident(p):
    b=p.read_bytes();return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def write(p,d):
    with p.open('x',encoding='utf-8') as f:json.dump(d,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,required=True)
    out=ap.parse_args().out.resolve()
    if out.exists():ap.error('output already exists')
    if not out.parent.is_dir():ap.error('output parent must exist')
    inputs={name:read(HERE/name) for name in ['d-profiles-v1.json','d-plan-v1.json','d-bindings-v1.json','d-proof-input-v1.json']}
    profiles=inputs['d-profiles-v1.json'];plan=inputs['d-plan-v1.json'];binding=inputs['d-bindings-v1.json'];given=inputs['d-proof-input-v1.json']
    checks=[]
    def check(name,passed,**evidence):checks.append({'name':name,'passed':bool(passed),**evidence})
    identities=[]
    for record in profiles['source_contracts']:
        actual=ident(ROOT/record['path']);identities.append(actual);assert actual==record,record['path']
    check('source-contracts-match',True,files=len(identities))
    pp=profiles['profiles'];models=profiles['models'];jobs=plan['jobs'];byid={p['id']:p for p in pp};jobmap={j['id']:j for j in jobs}
    check('resource-repeat-keeps-input-seed',profiles['diagnostic_random_streams']['resource_variant']==1 and not profiles['diagnostic_random_streams']['timing_repeat_changes_seed'])
    check('sixteen-unique-profiles',len(pp)==len(byid)==16 and all(p['actual_results'] is None for p in pp))
    assignments={}
    for p in pp:
        w,m,a,g=[p[k] for k in ['world_size','microbatch','accumulation','global_batch']]
        assert all(type(v) is int and v>0 for v in [w,m,a,g])
        ranks=[[[i for i in range((step*w+rank)*m,(step*w+rank+1)*m)] for step in range(a)] for rank in range(w)]
        flat=[slot for rank in ranks for micro in rank for slot in micro]
        check('slots-'+p['id'],w*m*a==g and sorted(flat)==list(range(g)) and len(set(flat))==g,
              world=w,microbatch=m,accumulation=a,global_batch=g)
        assignments[p['id']]=ranks
    groups={g:sum(j['group']==g for j in jobs) for g in given['expected_job_group_counts']}
    check('102-jobs-by-group',len(jobmap)==len(jobs)==102 and groups==given['expected_job_group_counts'],groups=groups)
    resolved=set()
    while len(resolved)<len(jobs):
        nxt={j['id'] for j in jobs if set(j['depends_on'])<=resolved}
        assert nxt-resolved,'missing dependency or cycle';resolved|=nxt
    check('internal-dependency-DAG',len(resolved)==102)
    check('all-runtime-jobs-unexecuted',all(j['status']=='not_started' and j['actual_results'] is None for j in jobs)
          and not binding['runtime_satisfied'] and all(not b['gate_passed'] and b['evidence'] is None for b in binding['C_training_bindings']))
    bp=read(ROOT/binding['B_plan']['path']);cp=read(ROOT/binding['C_plan']['path'])
    assert ident(ROOT/binding['B_plan']['path'])==binding['B_plan'] and ident(ROOT/binding['C_plan']['path'])==binding['C_plan']
    originals={j['id']:j for j in bp['jobs']+cp['jobs']};aliases=binding['full_training_aliases'];alias_ids={r['D_job'] for r in aliases}
    check('nine-full-run-aliases',len(aliases)==len(alias_ids)==9 and all(r['original_job'] in originals and r['D_job'] in jobmap
          and r['same_logical_run'] and r['do_not_run_twice'] and r['actual_run_id'] is None for r in aliases))
    for b in binding['C_training_bindings']:
        assert originals[b['C_job']]['external_gate']==binding['gate_name']
        assert b['D_run_alias'] in alias_ids and all(x in jobmap for x in b['required_reports'])
    check('C-gate-definition-resolved-not-passed',binding['definition_resolved'] and not binding['runtime_satisfied'])
    full=[j for j in jobs if j['group']=='D06'];diag=[j for j in jobs if j['group'] not in ['D06','D07']]
    full_updates=sum(j['training_updates'] for j in full);old_updates=sum(jobmap[x]['training_updates'] for x in alias_ids)
    presentations=sum(j['training_updates']*j['global_batch'] for j in full)
    diag_updates=sum(j['training_updates'] for j in diag)
    check('full-updates-and-deduplicated-budget',full_updates==1569000 and old_updates==321000 and full_updates-old_updates==1248000,
          full_updates=full_updates,aliased_updates=old_updates,new_updates=full_updates-old_updates)
    check('full-training-presentations',presentations==196224000,presentations=presentations)
    check('diagnostic-updates',diag_updates==3736,updates=diag_updates)
    inference=[j for j in jobs if j['group']=='D07'];sample_slots=0;nfe=0;batch_calls=0;warmup=0
    inference_assignments={}
    for j in inference:
        n,w,b,s,reps=[j[k] for k in ['sample_count','world_size','per_replica_batch','nfe_per_sample','repetitions']]
        ranks=[list(range(r,n,w)) for r in range(w)]
        assert sorted(i for rank in ranks for i in rank)==list(range(n))
        sample_slots+=n*reps;nfe+=n*s*reps;batch_calls+=sum(math.ceil(len(x)/b)*s for x in ranks)*reps
        warmup+=j['warmup_model_batch_calls_per_rank']*w*reps
        inference_assignments[j['id']]={'rank_slot_counts':[len(x) for x in ranks],
          'rank_model_batch_calls_per_repeat':[math.ceil(len(x)/b)*s for x in ranks]}
    check('inference-slot-and-call-budget',sample_slots==48384 and nfe==1191936 and batch_calls==56064 and warmup==720,
          measured_slots=sample_slots,sample_equivalent_calls=nfe,model_batch_calls=batch_calls,warmup_calls=warmup)
    unique=sum(next(j['sample_count'] for j in inference if j['model']==model) for model in models)
    check('reused-logical-inference-inputs',unique==4032,logical_inputs=unique,same_sampling_seed=all(j['sampling_seed']==11 for j in inference))

    case=given['uneven_gradient'];theta=F(case['theta']);grad=[2*F(x)*(theta*F(x)-F(y)) for x,y in zip(case['x'],case['y'])]
    check('given-MSE-gradient',list(map(str,grad))==case['expected_per_example'],per_example=list(map(str,grad)))
    group=case['rank_microbatches'];w=len(group);n=len(grad)
    target=sum(grad)/n
    localsums=[sum(grad[i] for micro in rank for i in micro) for rank in group]
    weighted=sum(F(w,n)*x for x in localsums)/w
    rank_wrong=sum(x/sum(len(micro) for micro in rank) for x,rank in zip(localsums,group))/w
    micro_wrong=sum(sum(sum(grad[i] for i in micro)/len(micro) for micro in rank)/len(rank) for rank in group)/w
    check('weighted-DDP-equals-flat-target',target==weighted==F(case['expected_global']),flat=str(target),weighted=str(weighted))
    check('unweighted-rank-means-differ',rank_wrong==F(case['expected_naive_rank_mean']) and rank_wrong!=target,wrong=str(rank_wrong))
    check('unweighted-micro-means-differ',micro_wrong==F(case['expected_naive_micro_mean']) and micro_wrong!=target,wrong=str(micro_wrong))
    clipped=[min(F(1),x) for x in [target,rank_wrong,micro_wrong]]
    check('clipping-can-hide-scale-error',all(x==F(case['expected_all_clipped']) for x in clipped),clipped=list(map(str,clipped)))
    memory={}
    for model,record in models.items():
        p=record['parameters'];values=[4*p,20*p,16*p]
        check('conditional-memory-'+model,values==given['memory_expectations'][model],bytes_4P_20P_16P=values)
        memory[model]={'weights_bytes':4*p,'five_dense_states_bytes':20*p,'common_checkpoint_tensor_bytes':16*p,
                       'actual_peak_allocated':None,'actual_peak_reserved':None}
    ring={}
    for w in [2,4]:
        v=F(2*(w-1),w)*4*models['C']['parameters'];ring[str(w)]=str(v)
        check('ideal-ring-send-world'+str(w),v==given['C_ring_send_bytes_per_rank'][str(w)],send_bytes=str(v),receive_bytes=str(v))
    clock=given['overflow_clock'];u=clock['initial_successful_update'];scale=clock['initial_scale'];history=[]
    states={'optimizer_updates':u,'ema_updates':u,'lr_success_clock':u};attempted=0;successful=0
    for attempt,overflow in enumerate(clock['given_overflow_flags'],1):
        attempted+=clock['global_batch'];before=dict(states)
        if overflow:scale//=2
        else:
            states={key:value+1 for key,value in states.items()};successful+=clock['global_batch']
        history.append({'attempt':attempt,'given_overflow':overflow,'before':before,'after':dict(states),'scale':scale,
                        'same_pending_global_batch':8})
    check('given-overflow-clock-contract',all(v==clock['expected_successful_update'] for v in states.values())
          and scale==clock['expected_scale'] and attempted==clock['expected_attempted_sample_presentations']
          and successful==clock['expected_successful_sample_presentations'] and history[0]['before']==history[0]['after'],
          history=history,attempted_presentations=attempted,successful_presentations=successful)

    out.mkdir();start=datetime.now(timezone.utc).isoformat()
    for name in ['D_SPEC_V1.md','d-profiles-v1.json','d-plan-v1.json','d-bindings-v1.json','d-proof-input-v1.json','d_verify_design.py']:
        (out/name).write_bytes((HERE/name).read_bytes())
    passed=all(c['passed'] for c in checks)
    write(out/'result.json',{'checks':checks,'passed':passed,'training_slot_assignments':assignments,
          'inference_assignments':inference_assignments,'memory_formulas':memory,'ring_send_bytes':ring,
          'actual_model_GPU_DDP_AMP_resume_results':None,'C_runtime_gate_satisfied':False})
    files=[ident(p) for p in sorted(out.iterdir())]
    write(out/'report.json',{'created_at':datetime.now(timezone.utc).isoformat(),'output_started_at':start,
          'python':platform.python_version(),'checks':len(checks),'checks_passed':sum(c['passed'] for c in checks),'passed':passed,
          'model_jobs_executed':0,'torch_imported':False,'training_updates_executed':0,'network_or_process_group':False,
          'scope':'declaration identities, partitions, budgets, exact scalar arithmetic and given overflow-state contract only',
          'files':files})
    print(json.dumps({'passed':passed,'checks':len(checks),'files':len(files)+1,'model_jobs_executed':0,'C_runtime_gate_satisfied':False}))
    return 0 if passed else 1
if __name__=='__main__':raise SystemExit(main())
