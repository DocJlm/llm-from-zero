"""Register D profiles, jobs, external gate bindings and given arithmetic cases only."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/108-image-diffusion'
def ident(p):
    b=(ROOT/p).read_bytes();return {'path':p,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def save(name,obj):
    with (LAB/name).open('x',encoding='utf-8') as f:json.dump(obj,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
models={'B1':{'parameters':54274,'global_batch':256,'updates':3000,'shape':[2]},
        'B2':{'parameters':50929,'global_batch':32,'updates':4000,'shape':[1,16,16]},
        'C':{'parameters':35746307,'global_batch':128,'updates':100000,'shape':[3,32,32]}}
profiles=[]
def profile(id,model,route,w,m,a,precision='fp32',full_seeds=None):
    profiles.append({'id':id,'model':model,'route':route,'world_size':w,'microbatch':m,'accumulation':a,
                     'global_batch':models[model]['global_batch'],'precision':precision,
                     'full_training_seeds':full_seeds or [],'activation_checkpointing':False,
                     'actual_results':None})
profile('B1-cpu','B1','cpu',1,64,4,full_seeds=[101,202,303])
profile('B2-cpu','B2','cpu',1,4,8,full_seeds=[101,202,303])
profile('B2-cpu2','B2','cpu2',2,2,8,full_seeds=[101,202,303])
profile('C-cpu','C','cpu',1,1,128)
for w in [1,2,4]:profile(f'B2-gpu{w}','B2',f'gpu{w}',w,8,4//w,full_seeds=[101,202,303])
for precision in ['fp32','bf16','fp16']:
    for w in [1,2,4]:profile(f'C-gpu{w}-{precision}','C',f'gpu{w}',w,16,8//w,precision,full_seeds=[101,202,303] if precision=='fp32' else [101])
assert len(profiles)==16
source_paths=['labs/108-image-diffusion/B_SPEC_V1.md','labs/108-image-diffusion/b-design-v1.json','labs/108-image-diffusion/b-plan-v1.json',
              'labs/108-image-diffusion/C_SPEC_V1.md','labs/108-image-diffusion/c-plan-v1.json','labs/108-image-diffusion/ENVIRONMENT_ADDENDUM_V1.md',
              'labs/108-image-diffusion/results/c-library-first-v1/model-structure.json']
save('d-profiles-v1.json',{'version':'D-profiles-v1','actual_results':None,'models':models,'profiles':profiles,
     'source_contracts':[ident(p) for p in source_paths],
     'ddp':{'init_sync':True,'broadcast_buffers':True,'find_unused_parameters':False,'static_graph':False,
            'gradient_as_bucket_view':True,'bucket_cap_mb':25,'custom_comm_hook':False,'join':False},
     'fp16_scaler':{'init_scale':65536,'growth_factor':2,'backoff_factor':.5,'growth_interval':2000,
                   'max_attempts_per_global_batch':8,'protocol_min_scale':1},
     'fp32_tolerance':{'atol':1e-6,'rtol':1e-4,'gradient_relative_l2_max':1e-4},
     'mixed_precision_tolerance':{'loss_relative_max':.02,'gradient_relative_l2_max':.05,'denominator_floor':1e-12},
     'diagnostic_random_streams':{'base':108400000,'task_stride':10000,'correctness_variant':0,'resource_variant':1,'timing_repeat_changes_seed':False,'time_offset':100,'noise_offset':200},
     'executor_implemented':False})
jobs=[];aliases=[]
def add(group,suffix,depends=None,**kw):
    jid=group+'-'+suffix;jobs.append({'id':jid,'group':group,'depends_on':depends or [],**kw,
                                    'status':'not_started','actual_results':None});return jid
for route in ['cpu','cpu2','gpu1','gpu2','gpu4']:
    w={'cpu':1,'cpu2':2,'gpu1':1,'gpu2':2,'gpu4':4}[route]
    add('D01',route,route=route,world_size=w,backend='none' if w==1 else ('gloo' if route=='cpu2' else 'nccl'),training_updates=0)
for p in profiles:
    if p['precision']=='fp32':
        add('D02',p['id'],['D01-'+p['route']],profile=p['id'],reference_updates=2,candidate_updates=2,training_updates=4)
for p in profiles:
    if p['precision']!='fp32':
        ref='C-'+p['route']+'-fp32'
        add('D04',p['id'],['D02-'+ref],profile=p['id'],reference_profile=ref,reference_updates=2,candidate_updates=2,
            training_updates=4,injected_nonfinite_attempts=1)
for p in profiles:
    prerequisite=('D02-' if p['precision']=='fp32' else 'D04-')+p['id']
    add('D03',p['id'],[prerequisite],profile=p['id'],continuous_updates=20,before_restart_updates=7,after_restart_updates=13,
        training_updates=40,rejected_checkpoint_controls=['missing_rank','bad_hash','changed_config'])
    add('D05',p['id'],['D03-'+p['id']],profile=p['id'],repetitions=3,warmup_updates=10,measured_updates=50,training_updates=180)
    for seed in p['full_training_seeds']:
        jid=add('D06',p['id']+'-'+str(seed),['D05-'+p['id']],profile=p['id'],training_seed=seed,
                training_updates=models[p['model']]['updates'],global_batch=p['global_batch'],
                external_prerequisites=['C01-assets'] if p['model']=='C' else ['B00-'+p['model'],'B_materials_identity'],
                restart_from_task_initialization=True)
        origin=None
        if p['id'] in ['B1-cpu','B2-cpu']:origin=f'B01-{p["model"]}-{seed}'
        elif p['id']=='C-gpu1-fp32':origin=f'C04-{seed}'
        if origin:aliases.append({'D_job':jid,'original_job':origin,'same_logical_run':True,'do_not_run_twice':True,'actual_run_id':None})
inference={'B1':{'N':2048,'batch':64,'steps':16},'B2':{'N':960,'batch':16,'steps':16},'C':{'N':1024,'batch':16,'steps':50}}
for model,setting in inference.items():
    for route in ['cpu','gpu1','gpu2','gpu4']:
        w={'cpu':1,'gpu1':1,'gpu2':2,'gpu4':4}[route]
        depends=['D01-'+route]
        external=['C01-assets','C02-ddim50'] if model=='C' else []
        if model!='C':depends.append(f'D06-{model}-cpu-101')
        add('D07',model+'-'+route,depends,model=model,route=route,world_size=w,sampling_seed=11,repetitions=3,
            sample_count=setting['N'],per_replica_batch=setting['batch'],nfe_per_sample=setting['steps'],
            warmup_model_batch_calls_per_rank=10,external_prerequisites=external,training_updates=0)
for w in [2,4]:add('D08','C-gpu'+str(w),['D05-C-gpu'+str(w)+'-fp32'],profile='C-gpu'+str(w)+'-fp32',warmup_updates=10,traced_updates=2,training_updates=12)
for w in [1,4]:add('D09','C-gpu'+str(w),['D05-C-gpu'+str(w)+'-fp32'],profile='C-gpu'+str(w)+'-fp32',
                   activation_checkpointing=True,equivalence_updates=4,warmup_updates=10,measured_updates=50,training_updates=64)
jobs.sort(key=lambda j:j['id']);assert len(jobs)==102 and len(aliases)==9
totals={'jobs':102,'profiles':16,'full_training_jobs':33,'aliased_full_training_jobs':9,
        'planned_full_training_updates':1569000,'aliased_updates_already_in_B_C_plans':321000,
        'additional_full_training_updates':1248000,'full_training_sample_presentations':196224000,
        'diagnostic_trajectory_updates':3736,'inference_measured_slots':48384,
        'inference_unique_logical_input_slots':4032,'inference_sample_equivalent_calls':1191936,
        'inference_measured_model_batch_calls':56064,'inference_warmup_model_batch_calls':720}
save('d-plan-v1.json',{'version':'D-plan-v1','actual_results':None,'executor_implemented':False,'totals':totals,'jobs':jobs})
required=['D01-gpu1','D02-C-gpu1-fp32','D03-C-gpu1-fp32','D05-C-gpu1-fp32']
save('d-bindings-v1.json',{'version':'D-bindings-v1','C_plan':ident('labs/108-image-diffusion/c-plan-v1.json'),
     'B_plan':ident('labs/108-image-diffusion/b-plan-v1.json'),'definition_resolved':True,'runtime_satisfied':False,
     'gate_name':'D_accumulation_and_exact_resume_before_full_training','required_primary_profile':'C-gpu1-fp32',
     'C_training_bindings':[{'C_job':f'C04-{s}','D_run_alias':f'D06-C-gpu1-fp32-{s}','required_reports':required,
                             'gate_passed':False,'evidence':None} for s in [101,202,303]],
     'full_training_aliases':aliases,
     'rule_for_other_profiles':'Use own environment, accumulation or AMP, exact-resume and profiling reports; never reuse a different topology/precision gate.',
     'actual_results':None})
save('d-proof-input-v1.json',{'version':'D-proof-v1','actual_results':None,
     'uneven_gradient':{'theta':'1/2','x':[1,2,-1,3,0],'y':[0,1,2,-1,3],
                         'rank_microbatches':[[[0,1],[2]],[[3],[4]]],
                         'expected_per_example':['1','0','5','15','0'],'expected_global':'21/5',
                         'expected_naive_rank_mean':'19/4','expected_naive_micro_mean':'41/8','expected_all_clipped':'1'},
     'overflow_clock':{'initial_successful_update':7,'initial_scale':65536,'global_batch':128,
                       'given_overflow_flags':[True,False],'expected_successful_update':8,'expected_scale':32768,
                       'expected_attempted_sample_presentations':256,'expected_successful_sample_presentations':128},
     'memory_expectations':{'B1':[217096,1085480,868384],'B2':[203716,1018580,814864],'C':[142985228,714926140,571940912]},
     'C_ring_send_bytes_per_rank':{'2':142985228,'4':214477842},
     'expected_job_group_counts':{'D01':5,'D02':10,'D03':16,'D04':6,'D05':16,'D06':33,'D07':12,'D08':2,'D09':2}})
print(json.dumps({'profiles':len(profiles),'jobs':len(jobs),'aliases':len(aliases),'all_model_jobs_not_started':True,'runtime_gate_passed':False}))
