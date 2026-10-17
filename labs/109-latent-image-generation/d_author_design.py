"""Author D profiles, jobs, bindings and discriminator layout; no model execution."""
from pathlib import Path
from itertools import product
import hashlib,json,math

HERE=Path(__file__).resolve().parent
TASKS=[('AE-first','AE','first',449095,3000),('KL-first','KL','first',449355,3000),('VQ-first','VQ','first',449351,3000),
       ('PIX-diff','PIX','diff',267523,6000),('AE-diff','AE','diff',268100,6000),('KL-diff','KL','diff',268100,6000),('VQ-diff','VQ','diff',268100,6000)]
ENV={'cpu1':(1,2,12),'cpu2':(2,1,12),'gpu1':(1,3,8),'gpu2':(2,3,4),'gpu4':(4,3,2)}
MIXED=['KL-first','VQ-first','PIX-diff']


def read(name):return json.loads((HERE/name).read_bytes())


def ident(name):
    p=HERE/name;b=p.read_bytes();return dict(path='labs/109-latent-image-generation/'+name,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def dump(name,obj):
    with (HERE/name).open('x',encoding='utf-8') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')


def main():
    files=['d-profiles-v1.json','d-plan-v1.json','d-bindings-v1.json','d-discriminator-layout-v1.json']
    assert all(not (HERE/p).exists() for p in files)
    profiles=[]
    for task,route,stage,params,updates in TASKS:
        for env,(world,micro,accum) in ENV.items():
            precisions=['fp32']+(['bf16','fp16'] if task in MIXED and env.startswith('gpu') else [])
            for precision in precisions:
                profiles.append(dict(id=f'{task}-{env}-{precision}',task=task,route=route,stage=stage,env='B-'+env,
                    device='cpu' if env.startswith('cpu') else 'cuda',world=world,microbatch=micro,accumulation=accum,
                    global_batch=24,precision=precision,parameters=params,full_updates=updates,ema=stage=='diff',
                    canonical_cache=f'Lab109-B/X-{route}-SEED' if stage=='diff' and route!='PIX' else None,
                    full_runtime_satisfied=False,actual_results=None))
    environments=[]
    for env,(world,_,_) in ENV.items():
        environments.append(dict(id='B-'+env,world=world,device='cpu' if env.startswith('cpu') else 'cuda',
            backend='none' if world==1 else ('gloo' if env.startswith('cpu') else 'nccl'),python_series='3.12',
            actual_python_patch=None,torch='2.9.1',numpy='1.26.4',actual_lock_sha256=None,passed=False))
    for env,world in [('cpu1',1),('gpu1',1),('gpu2',2),('gpu4',4)]:
        environments.append(dict(id='C-'+env,world=world,device='cpu' if env=='cpu1' else 'cuda',backend='independent-process-manifests',
            python_target='3.8.5',torch='1.7.0',numpy='1.19.2',actual_lock_sha256=None,passed=False))
    jobs=[];aliases=[]
    def job(id,group,deps=(),external=(),**kwargs):
        jobs.append(dict(id=id,group=group,depends_on=list(deps),external_prerequisites=list(external),
                         status='not_started',actual_results=None,**kwargs))
    for e in environments:job('ENV-'+e['id'],'D01',environment=e['id'],optimizer_updates=0)
    for p in profiles:
        pid=p['id'];env='ENV-'+p['env'];fp=pid.rsplit('-',1)[0]+'-fp32'
        if p['precision']=='fp32':job('EQ-'+pid,'D02',[env],profile=pid,diagnostic_updates=4,reference_updates=2,candidate_updates=2)
        job('RES-'+pid,'D03',[env],profile=pid,diagnostic_updates=40,continuous=20,resume=[7,13])
        if p['precision']!='fp32':
            job('AMP-'+pid,'D04',[env,'EQ-'+fp],profile=pid,fp32_reference=fp,diagnostic_updates=4,injected_nonfinite_attempts=1)
        job('TIME-'+pid,'D05',[env],profile=pid,diagnostic_updates=180,repeats=3,warmup_updates=10,measured_updates=50)
    by_pid={p['id']:p for p in profiles}
    full=[]
    for task,route,stage,params,updates in TASKS:
        for seed in [101,202,303]:full.append((f'{task}-cpu1-fp32',seed,True))
        for env in ['gpu1','gpu2','gpu4']:full.append((f'{task}-{env}-fp32',101,False))
    for task in MIXED:
        for precision in ['bf16','fp16']:full.append((f'{task}-gpu1-{precision}',101,False))
    bjobs={j['id']:j for j in read('b-plan-v1.json')['jobs']}
    for pid,seed,alias in full:
        p=by_pid[pid];fp=pid.rsplit('-',1)[0]+'-fp32';id=f'FULL-{pid}-r{seed}'
        deps=['ENV-'+p['env'],'RES-'+pid,'TIME-'+pid,'EQ-'+fp]
        if p['precision']!='fp32':deps.append('AMP-'+pid)
        external=[];source=f"{'AT' if p['stage']=='first' else 'DT'}-{p['route']}-{seed}"
        if alias:
            external=['Lab109-B/'+x for x in bjobs[source]['depends_on']]
            aliases.append(dict(d_job=id,canonical_B_job=source,updates=p['full_updates'],global_batch=24,seed=seed,run_once=True))
        elif p['canonical_cache']:external=['Lab109-B/'+p['canonical_cache'].split('/')[-1].replace('SEED',str(seed))]
        recon=0 if alias or p['stage']=='diff' else (1920 if p['route']=='KL' else 384)
        gen=3072 if not alias and p['stage']=='diff' else 0
        job(id,'D06',deps,external,profile=pid,seed=seed,full_updates=p['full_updates'],presentations=24*p['full_updates'],
            alias_of=('Lab109-B/'+source) if alias else None,extra_reconstruction_slots=recon,extra_generation_slots=gen,
            quality_protocol='B AR for first; B DE plus DDIM64/s1/seed11 for diff',evaluation_model_runs=0)
    inference=[]
    for route in ['PIX','AE','KL','VQ','C']:
        for env,world in [('cpu1',1),('gpu1',1),('gpu2',2),('gpu4',4)]:
            is_c=route=='C';environment=('C-' if is_c else 'B-')+env
            n=64 if is_c else 3072;steps=50 if is_c else 64;batch=4 if is_c else 32;classes=4 if is_c else 24
            batches=16 if is_c else 96
            pid=f'INF-{route}-{env}'
            external=['Lab109-C/C00','Lab109-C/C02'] if is_c else [f'Lab109-B/DT-{route}-101']
            if is_c and env=='cpu1':external.append('Lab109-C/C09')
            if not is_c and route!='PIX':external.append(f'Lab109-B/X-{route}-101')
            inf=dict(id=pid,route=route,environment=environment,world=world,precision='fp32',slots=n,steps=steps,cfg=3,
                batch=batch,classes=classes,canonical_batches=batches,repeats=3,batch_owner='batch_id mod world',
                train_ddp=False,logical_inputs_fixed=True,actual_results=None)
            inference.append(inf)
            job(pid,'D07',['ENV-'+environment],external,inference_profile=pid,slots_per_repeat=n,repeats=3,
                measurement_slots=n*3,branch_example_evals=n*steps*2*3,forward_API_calls=batches*steps*3,
                warmup_API_calls=world*10*3,optimizer_updates=0)
    for route,seed in product(['AE','KL','VQ'],[101,202,303]):
        job(f'CACHE-{route}-r{seed}','D08',['ENV-B-cpu1'],[f'Lab109-B/X-{route}-{seed}'],route=route,seed=seed,
            canonical_device='cpu',batch=1,images=216,visits_per_KL_image=3,optimizer_updates=0)
    for env in ['cpu1','gpu1','gpu2']:
        job('DUAL-'+env,'D09',['ENV-B-'+env],profile=f'VQ-first-{env}-fp32',seed=101,
            trajectories=2,cycles_per_trajectory=24,warmup_cycles=4,continuous=24,resume=[7,17],
            G_updates=48,D_updates=40,diagnostic_updates=88,precision='fp32',full_GAN_quality_run=False)
    for env in ['gpu1','gpu4']:
        pid=f'PIX-diff-{env}-fp32'
        job('RECOMPUTE-'+env,'D10',['ENV-B-'+env,'EQ-'+pid,'RES-'+pid,'TIME-'+pid],profile=pid,
            modules=['down','mid1','mid2','up'],use_reentrant=False,preserve_rng_state=True,
            diagnostic_updates=224,equivalence_updates=4,resource_updates=180,resume_updates=40)
    discriminator=[]
    for name,ci,co in [('conv0',3,32),('conv1',32,64),('conv2',64,64),('out',64,1)]:
        discriminator.extend([dict(name=name+'.weight',shape=[co,ci,4,4],parameters=co*ci*16),dict(name=name+'.bias',shape=[co],parameters=co)])
        if name in ['conv1','conv2']:
            discriminator.extend([dict(name=name+'.norm.weight',shape=[co],parameters=co),dict(name=name+'.norm.bias',shape=[co],parameters=co)])
    external_gate=dict(id='D-C-inference-resource-preflight',definition_resolved=True,runtime_satisfied=False,
        per_execution_profile={env:dict(required_D_reports=['ENV-C-'+env,'INF-C-'+env],required_C_reports=['C00','C01','C02']+(['C09'] if env=='cpu1' else []),
            required_output_free_bytes=58294861824,weight_and_feature_identities_required=True,all_reports_passed=False) for env in ['cpu1','gpu1','gpu2','gpu4']})
    bindings=dict(version='lab109-d-bindings-v1',B_plan=ident('b-plan-v1.json'),C_plan=ident('c-plan-v1.json'),
        previous_C_bindings=ident('c-bindings-v1.json'),definition_resolved=True,runtime_satisfied=False,external_gates=[external_gate],
        aliases=aliases,canonical_cache=dict(device='cpu',dtype='float32',batch=1,train_rows=216,per_seed=True,
            source='B same-seed final raw first stage',subtract_mean=False,KL_caches_parameters_not_one_draw=True),
        target_environment_clarification=dict(document='ENVIRONMENT_ADDENDUM_V1.md',python_series='3.12',actual_patch=None,
            supersedes_proposed_fields=['b-design-v1.json execution.target_versions.python','c-design-v1.json evaluation.target_feature_environment.python'],
            historical_C_model_target_unchanged=True,old_observed_reports_unchanged=True),
        discriminator=dict(parameters=101281,output_shape=[1,6,6],G='B VQ-first',warmup_cycles=4,cycles=24,adversarial_weight=.05,
            D_loss='0.5*(mean(relu(1-D(real)))+mean(relu(1+D(updated_G_fake_detached))))',
            use_unwrapped_G_no_grad_for_D_phase=True,freeze_D_parameters_but_not_input_gradient_for_G_phase=True,
            D_real_fake_one_concatenated_forward=True,
            commit_only_after_whole_cycle=True,precision='fp32'),
        provenance_notes=['DIAG latents are authored shapes; full training requires real B cache','C original eta0 still consumes device RNG',
            'CPU model copies and any CUDA/NCCL setup remain unexecuted'],actual_results=None)
    expected=dict(profiles=53,jobs=250,aliases=21,full_registered_updates=222000,full_alias_updates=99000,
        full_additional_updates=123000,diagnostic_updates=12584,extra_reconstruction_slots=12672,extra_generation_slots=43008,
        inference_measurement_slots=148224,inference_branch_example_evals=18951168,inference_forward_API_calls=304512,inference_warmup_API_calls=1200)
    dump('d-profiles-v1.json',dict(environments=environments,training=profiles,inference=inference,global_batch=24,
        mixed_tasks=MIXED,actual_results=None,runner_implemented=False))
    dump('d-plan-v1.json',dict(jobs=jobs,expected=expected,runner_implemented=False,actual_results=None))
    dump('d-bindings-v1.json',bindings)
    dump('d-discriminator-layout-v1.json',dict(variables=discriminator,parameters=sum(v['parameters'] for v in discriminator),
        scope='authored shape arithmetic; no model construction',actual_results=None))
    print(json.dumps(dict(profiles=len(profiles),jobs=len(jobs),aliases=len(aliases),groups={g:sum(j['group']==g for j in jobs) for g in sorted({j['group'] for j in jobs})},
        full_updates=sum(j.get('full_updates',0) for j in jobs),diagnostic_updates=sum(j.get('diagnostic_updates',0) for j in jobs),runtime_satisfied=False)))


if __name__=='__main__':main()
