"""Freeze Lab110 D profiles, job graph, phase-specific bindings and resource formulas.

No torch import, device probing, model construction or training.
"""
from pathlib import Path
from datetime import datetime,timezone
from collections import Counter
import hashlib,json

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def ident(p):
    b=p.read_bytes();return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def dump(p,data):p.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')

def main():
    outputs=[HERE/f'd-{name}-v1.json' for name in ['profiles','plan','bindings','resources']]
    assert not any(p.exists() for p in outputs)
    bplan=read(HERE/'b-plan-v1.json');layout=read(HERE/'b-layout-v1.json');cplan=read(HERE/'c-plan-v1.json')
    models=[{'id':'AE','stage':'first_stage','representation':'RGB','parameters':layout['first_stage']['trainable_parameters'],
             'fixed_values':0,'principal_MACs':layout['first_stage']['principal_forward_macs_per_sample']}]
    for m in layout['models']:
        models.append({'id':m['id'],'stage':'denoiser','representation':m['representation'],
          'parameters':m['layout']['trainable_parameters'],'fixed_values':m['layout']['fixed_state_values'],
          'principal_MACs':m['layout']['principal_forward_macs_per_sample'],'architecture':m['config']})
    bymodel={m['id']:m for m in models}
    env=[]
    for name,W,m,A in [('cpu-full',1,24,1),('cpu-accum',1,2,12),('cpu2',2,2,6),('gpu1',1,3,8),('gpu2',2,3,4),('gpu4',4,3,2)]:
        env.append({'id':'B-'+name,'role':'B_training','world_size':W,'microbatch':m,'accumulation':A,
                    'backend':'gloo' if name=='cpu2' else ('nccl' if name.startswith('gpu') and W>1 else None),
                    'GPU':name.startswith('gpu'),'runtime_available':None})
        assert W*m*A==24
    for name,W in [('cpu1',1),('gpu1',1),('gpu2',2),('gpu4',4)]:
        env.append({'id':'C-'+name,'role':'C_generation','world_size':W,'GPU':name.startswith('gpu'),
                    'H_coordination_backend':'nccl' if name.startswith('gpu') else None,
                    'P_gradient_process_group':False,'H_supported':name.startswith('gpu'),'runtime_available':None})
    env.append({'id':'E-cpu1','role':'C_evaluation','world_size':1,'GPU':False,'runtime_available':None})
    byenv={e['id']:e for e in env};configs=[]
    def cfgid(mid,e,precision):return mid+'--'+e+'--'+precision
    for model in models:
        for e in env[:6]:
            configs.append({'id':cfgid(model['id'],e['id'],'fp32'),'model':model['id'],'environment':e['id'],
                            'precision':'fp32','global_batch':24,'stage':model['stage']})
    mixed=['AE','D64-L4-P2','U32-LAT','D64-L4-P4-PIX','U32-PIX']
    for mid in mixed:
        for e in ['B-gpu1','B-gpu2','B-gpu4']:
            for p in ['bf16','fp16']:
                configs.append({'id':cfgid(mid,e,p),'model':mid,'environment':e,'precision':p,'global_batch':24,'stage':bymodel[mid]['stage']})
    assert len(env)==11 and len(configs)==126
    bycfg={c['id']:c for c in configs};jobs=[]
    def add(key,group,kind,deps,**data):
        row={'id':key,'group':group,'kind':kind,'depends_on':deps,'status':'not_started','actual_results':None,**data}
        jobs.append(row);return row
    for e in env:add('D01-'+e['id'],'D01','environment',['source_contract'],environment=e['id'],model_weights_loaded=False)
    for c in configs:
        key=c['id'];environment=c['environment'];common={'config':key,'model':c['model'],'environment':environment}
        if c['precision']=='fp32':
            add('D02-'+key,'D02','gradient_equivalence',['D01-'+environment],**common,
                reference_updates=4,candidate_updates=4,optimizer_updates=8,padded_valid_slots=17,padded_gradient_only=True)
        else:
            add('D04-'+key,'D04','mixed_precision',['D02-'+cfgid(c['model'],environment,'fp32')],**common,
                reference_updates=4,candidate_updates=4,optimizer_updates=8,nonfinite_injections_not_successes=True)
        prerequisite=('D02-' if c['precision']=='fp32' else 'D04-')+key
        add('D03-'+key,'D03','training_resume',[prerequisite],**common,
            continuous=20,interrupted=[7,13],optimizer_updates=40,commit_fault_checks=['missing_rank','bad_hash','partial_window','wrong_identity'])
        add('D05-'+key,'D05','training_profile',['D03-'+key],**common,
            repetitions=3,warmup_updates=10,measured_updates=50,optimizer_updates=180)
    for seed in [101,202,303]:
        add(f'D08-canonical-{seed}','D08','cache_parity',[f'B:ae-{seed}',f'B:cache-{seed}','D01-B-cpu-full'],
            seed=seed,images=512,statistics_images=288,cache_policy='B CPU FP32 batch1, no recentering')
    aliases=[]
    for b in bplan['jobs']:
        if b['kind'] in ('first_stage_train','denoiser_train'):
            mid='AE' if b['kind']=='first_stage_train' else b['model']
            aliases.append({'id':'D-B-alias-'+b['id'],'target':'B:'+b['id'],
              'config':cfgid(mid,'B-cpu-full','fp32'),'updates':b['updates'],
              'reason':'same canonical CPU FP32 full-batch24 B protocol, executed only once'})
    assert len(aliases)==66 and sum(a['updates'] for a in aliases)==338301
    fits=[]
    def full_fit(c,cohort,key=None,cache=None):
        model=bymodel[c['model']];key=key or ('D06-'+c['id'])
        deps=['D05-'+c['id']]
        if model['representation']=='LAT':
            cache=cache or 'B:cache-101';deps.append(cache)
            if cache.startswith('B:'):deps.append('D08-canonical-101')
        row=add(key,'D06','full_train',deps,config=c['id'],model=c['model'],environment=c['environment'],
                seed=101,cohort=cohort,stage=model['stage'],representation=model['representation'],cache=cache,
                updates=3000 if model['stage']=='first_stage' else 4000,global_batch=24)
        fits.append(row);return row
    for mid in bymodel:
        for e in ['B-gpu1','B-gpu2','B-gpu4']:full_fit(bycfg[cfgid(mid,e,'fp32')],'canonical_cache')
    for mid in mixed:
        for p in ['bf16','fp16']:full_fit(bycfg[cfgid(mid,'B-gpu1',p)],'canonical_cache')
    for device in ['gpu1','gpu4']:
        ae='D06-'+cfgid('AE','B-'+device,'fp32');cache='D08-e2e-cache-'+device
        add(cache,'D08','cache_export',[ae,'D01-B-cpu-full'],first_stage_job=ae,images=512,statistics_images=288,
            encoding_environment='B-cpu-full',encoding_batch=1,terminal_KL_required=True)
        for mid in ['D64-L4-P2','U32-LAT']:
            full_fit(bycfg[cfgid(mid,'B-'+device,'fp32')],'own_GPU_AE',key='D06-e2e-'+device+'-'+mid,cache=cache)
    assert len(fits)==62 and sum(j['updates'] for j in fits)==243000
    for fit in fits:
        key=fit['id']
        if fit['stage']=='first_stage':
            add('D07-recon-'+key,'D07','reconstruct',[key,'D01-B-cpu-full'],model=fit['model'],images=512,
                evaluation_environment='B-cpu-full',evaluation_batch=1)
        else:
            deps=[key,'D09-'+fit['model']+'-cpu1']
            add('D07-diagnose-'+key,'D07','denoising_diagnostic',deps,model=fit['model'],cache=fit['cache'],
                evaluation_environment='B-cpu-full',images=512,times=8,weight_sets=2,condition_modes=2,batch=32,
                sample_forwards=16384,network_calls=512)
            add('D07-sample-'+key,'D07','quality_sample',deps,model=fit['model'],cache=fit['cache'],
                evaluation_environment='B-cpu-full',images=1024,batch=32,steps=64,cfg=3,sampling_seed=11,
                decoder_from='matching first-stage cache identity')
    inference=[]
    for model in models[1:]:
        for device,W in [('cpu1',1),('gpu1',1),('gpu2',2),('gpu4',4)]:
            eid='B-cpu-full' if device=='cpu1' else 'B-'+device
            deps=['D01-'+eid,'B:train-fixed-'+model['id']+'-101']
            if model['representation']=='LAT':deps.extend(['B:cache-101','D08-canonical-101'])
            row=add('D09-'+model['id']+'-'+device,'D09','B_inference_profile',deps,
              model=model['id'],environment=eid,world_size=W,images_per_repeat=1024,batch=32,steps=64,
              branches=2,repetitions=3,canonical_batch_ownership='batch_id % W',
              warmup_model_branches=[1,2],warmup_model_calls_per_signature_rank=10,
              warmup_decoder_variants=1 if model['representation']=='LAT' else 0,warmup_decoder_calls_per_variant_rank=10,
              latent_decode=model['representation']=='LAT')
            inference.append(row)
    cprofiles=[]
    def cperf(key,family,device,W,res,N,S,protocol=None):
        eid='C-'+device;gate='C:G02' if res==256 else 'C:G03'
        deps=['D01-'+eid,gate]
        if family=='P':deps.append('C:G06')
        warm=[1,2] if family=='P' and res==256 and device!='cpu1' else [2]
        row=add(key,'D10','C_inference_profile',deps,family=family,protocol=protocol,environment=eid,
          world_size=W,resolution=res,images_per_repeat=N,batch=8,steps=S,branches=2,repetitions=3,
          warmup_model_branches=warm,warmup_model_calls_per_signature_rank=10,
          warmup_decoder_variants=2,warmup_decoder_calls_per_variant_rank=10,
          input_identity_invariant_across_W=family=='P',real_peak_or_time=None)
        cprofiles.append(row)
    for res,pid in [(256,'P00'),(512,'P08')]:
        for device,W in [('gpu1',1),('gpu2',2),('gpu4',4)]:
            cperf(f'D10-P-{res}-{device}','P',device,W,res,32,250,pid)
    cperf('D10-P-256-cpu1','P','cpu1',1,256,8,50,'P04')
    for res in [256,512]:
        for device,W in [('gpu1',1),('gpu2',2),('gpu4',4)]:
            cperf(f'D10-H-{res}-{device}','H',device,W,res,64,250)
    for res in [256,512]:
        for block in [10000,1024]:
            add(f'D11-E{block}-{res}','D11','evaluation_resource',['D01-E-cpu1','C:G01','C:G04','C:G07' if res==256 else 'C:G08'],
                resolution=res,row_block=block,col_block=block,sample_count=50000,reference_count=None,
                reference_count_from=f'C:G{7 if res==256 else 8:02d}',spatial_dim=None,spatial_dim_from='C:G04',
                phases=['feature_batch64','feature_concatenation','max_sample_row_and_partition','max_reference_row_and_partition','small_FP16_fallback'],
                synthetic_features=True,full_PR_executed=False,actual_peak_bytes=None)
    for mid in ['D64-L4-P1','D128-L4-P2','D64-L4-P4-PIX']:
        for device in ['gpu1','gpu4']:
            c=cfgid(mid,'B-'+device,'fp32')
            add('D12-'+mid+'-'+device,'D12','activation_checkpoint',['D05-'+c],config=c,model=mid,
                environment='B-'+device,blocks='all Transformer blocks only',use_reentrant=False,preserve_rng_state=True,
                off_on_updates=[4,4],resource_updates=180,resume_updates=40,optimizer_updates=228)
    for res in [256,512]:
        add(f'D13-PR-block-equivalence-{res}','D13','full_PR_block_equivalence',
            [f'C:metric-H-full-{res}-seed0',f'D11-E10000-{res}',f'D11-E1024-{res}'],resolution=res,
            same_saved_sample_and_reference_features=True,booleans_exact=True,radii_atol=1e-6,radii_rtol=1e-4,
            original_row_block=10000,candidate_row_block=1024,sample_count=50000,reference_count=None)
    counts=dict(Counter(j['group'] for j in jobs))
    expected={'D01':11,'D02':96,'D03':126,'D04':30,'D05':126,'D06':62,'D07':119,'D08':5,
              'D09':60,'D10':13,'D11':4,'D12':6,'D13':2}
    assert counts==expected and len(jobs)==660
    diagnostic_updates=sum(j.get('optimizer_updates',0) for j in jobs)
    assert diagnostic_updates==30096
    allperf=inference+cprofiles
    def perfsum(field):
        total=0
        for j in allperf:
            n=j['images_per_repeat']*j['repetitions']
            total+=n if field=='outputs' else (n*j['steps']*j['branches'] if field=='branches' else n//j['batch']*j['steps'])
        return total
    warm_calls=sum(j['world_size']*10*len(j['warmup_model_branches']) for j in allperf)
    warm_samples=sum(j['world_size']*10*j['batch']*sum(j['warmup_model_branches']) for j in allperf)
    warm_decode_calls=sum(j['world_size']*10*j['warmup_decoder_variants'] for j in allperf)
    warm_decode_images=sum(j['world_size']*10*j['warmup_decoder_variants']*j['batch'] for j in allperf)
    assert (perfsum('outputs'),perfsum('branches'),perfsum('calls'))==(186072,24459360,422790)
    assert (warm_calls,warm_samples,warm_decode_calls,warm_decode_images)==(2760,120400,1620,37920)
    totals={'new_full_trainings':62,'new_full_updates':243000,'B_train_aliases':66,'B_alias_updates':338301,
      'unique_B_plus_D_full_updates':581301,'diagnostic_optimizer_updates':diagnostic_updates,
      'new_AE_reconstruction_images':5*512,'new_denoising_diagnostic_sample_forwards':57*16384,
      'new_quality_sample_images':57*1024,'generation_profile_output_slots':perfsum('outputs'),
      'generation_profile_branch_samples':perfsum('branches'),'generation_profile_network_calls':perfsum('calls'),
      'model_warmup_calls':warm_calls,'model_warmup_branch_samples':warm_samples,
      'decoder_warmup_calls':warm_decode_calls,'decoder_warmup_images':warm_decode_images,
      'actual_optimizer_updates':0,'actual_model_images':0,'actual_GPU_runs':0}
    # Static additional dependencies represent the canonical B cpu-full and C gpu1 evaluation release paths.
    # Bootstrap nodes never require profiling that itself needs the loaded/trained model.
    edges={}
    for b in bplan['jobs']:
        key='B:'+b['id'];deps=[]
        if b['kind'] in ('first_stage_train','denoiser_train'):
            mid='AE' if b['kind']=='first_stage_train' else b['model'];cfg=cfgid(mid,'B-cpu-full','fp32')
            deps=['D05-'+cfg]
            if b.get('representation')=='LAT':deps.append(f"D08-canonical-{b['seed']}")
        elif b['kind']=='latent_cache' or b['kind']=='first_stage_reconstruct':deps=['D01-B-cpu-full']
        elif b['kind'] in ('sample','denoising_diagnostic'):
            deps=['D09-'+b['model']+'-cpu1']
        else:deps=['D01-B-cpu-full']
        edges[key]=deps
    for c in cplan['jobs']:
        key='C:'+c['id'];kind=c['kind']
        if kind=='gate':
            deps=['D01-E-cpu1'] if c['id'] in ['G01','G04','G07','G08'] else ['D01-C-gpu1']
            if c['id']=='G05':deps.append('D01-C-cpu1')
        elif kind=='metric':deps=[f"D11-E10000-{c['resolution']}"]
        elif kind=='human_review':deps=[]
        else:
            family=c.get('family','P');res=c.get('resolution',256)
            deps=[f'D10-{family}-{res}-gpu1']
        edges[key]=deps
    profiles={'version':'lab110-d-profiles-v1','created_at':datetime.now(timezone.utc).isoformat(),
      'models':models,'environments':env,'training_configs':configs,'runtime_verified':False}
    plan={'version':'lab110-d-plan-v1','created_at':datetime.now(timezone.utc).isoformat(),'jobs':jobs,'aliases':aliases,
      'counts_by_group':counts,'totals':totals,'all_status_not_started':True,'actual_results':None}
    bindings={'version':'lab110-d-bindings-v1','created_at':datetime.now(timezone.utc).isoformat(),
      'sources':[ident(HERE/name) for name in ['D_SPEC_V1.md','B_SPEC_V1.md','B_NUMERIC_DETAILS_V1.md','b-plan-v1.json',
        'b-layout-v1.json','b-artifact-contract-v1.json','C_SPEC_V1.md','C_INPUT_DETAILS_V1.md','c-plan-v1.json','c-contract-v1.json','d_design.py']],
      'B_gate':{'id':'D_resource_envelope','definition_resolved':True,'runtime_satisfied':False,
        'phases':{'train':'D05 selected config and relevant real cache parity','cache_export':'CPU bootstrap capacity then export; parity follows',
                  'step0_control':'bootstrap finite same-shape inference capacity; no trained-weight profile dependency',
                  'trained_inference':'D09 selected model/environment; raw/EMA streamed one model at a time'}},
      'C_gates':[
        {'id':'D-C-inference-resource-preflight','definition_resolved':True,'runtime_satisfied':False,
         'bootstrap':'selected D01 and explicit memory/wall/disk admission, then C load gates',
         'release':'selected D10 report plus exact source/asset identities and live resource limits'},
        {'id':'D-C-evaluation-resource-preflight','definition_resolved':True,'runtime_satisfied':False,
         'bootstrap':'E D01 and C G01/G04/G07 or G08 metadata/shape gates',
         'release':'D11 E10000 selected resolution and disk/RAM admission; continue live monitoring',
         'alternative':'E1024 separately requires D13 full-feature membership equivalence'}],
      'additional_dependencies_canonical_paths':edges,
      'canonical_C_environment':'C-gpu1',
      'C_bootstrap_environment_instances':{'replace_for_selected_environment':['G00','G02','G03','G06'],
        'CPU_P_environment':'C-cpu1','CPU_P_requires_GPU':False,'G05_always_requires':['C-cpu1','C-gpu1'],
        'H_requires_CUDA_NCCL':True,'environment_hash_is_part_of_gate_identity':True},
      'all_other_profiles':'same phase separation with selected environment; no bootstrap waits for its own future profiling',
      'D07_evaluation_environment':'B-cpu-full','old_B_C_files_modified':False,
      'reference_feature_cache':'keyed by reference NPZ/graph/environment/batch, explicit reference-pool.npy and reference-spatial.npy',
      'deadline_seconds_default':3600,'runtime_executor_present':False}
    state=[]
    for m in models:
        P=m['parameters'];F=m['fixed_values'];is_ae=m['stage']=='first_stage'
        state.append({'model':m['id'],'trainable_parameters':P,'fixed_values':F,
          'training_state_tensor_lower_bytes':16*P if is_ae else 20*P+8*F,
          'checkpoint_tensor_payload_lower_bytes':12*P if is_ae else 16*P+8*F,
          'gradient_payload_bytes':4*P,
          'ring_sent_bytes_per_rank':{str(W):2*(W-1)*4*P//W for W in (1,2,4)},'actual_peak_bytes':None})
    cstorage=[]
    for R in (256,512):
        N=50000;latent=N*4*(R//8)**2*4;rgb=N*R*R*3
        # Polynomial in actual spatial feature dimension K; 512MiB explicit metadata reserve.
        constant=2*latent+2*rgb+N*2048*4+8*(2048**2+2048)+512*1024**2
        cstorage.append({'resolution':R,'sample_count':N,'initial_noise_raw_bytes':latent,'final_latent_raw_bytes':latent,
          'PNG_raw_pixel_budget_bytes':rgb,'NPZ_pixel_payload_bytes':rgb,'pool_feature_bytes':N*2048*4,
          'sample_and_metric_payload_plus_metadata_polynomial':{'constant':constant,'K':N*4+8,'K_squared':8},
          'redecode_and_metric_constant':constant-2*latent,'actual_spatial_dimension':None,
          'reservation_policy':'ceil(5/4*polynomial)+2GiB; not a proven file-size or peak-memory upper bound',
          'observed_PNG_bytes':None,'actual_free_space_verified':False})
    resources={'version':'lab110-d-resources-v1','B_states':state,'C_storage':cstorage,
      'attention_formula':'microbatch*heads*T*T*element_bytes per one attention matrix; context T+5, cross T*5',
      'PR_distance_buffer_formula':'4*row_block*max(sample_count,reference_count)',
      'PR_partition_copy_can_add_same_bytes':True,'feature_dimension_K_and_reference_M_known':False,
      'C_DiT_inference_weight_tensor_lower_bytes':{str(R):4*(674834720+1152*(R//16)**2) for R in (256,512)},
      'VAE_actual_parameter_count':None,'bootstrap_VAE_parameter_ceiling_assumption':100000000,
      'bootstrap_policy':'ceiling is an admission planning assumption, verified by actual load; no peak inferred from weight file size',
      'measured_CPU_RSS':None,'measured_CUDA_allocated':None,'measured_CUDA_reserved':None,'hardware_time':None,'cloud_cost':None}
    for path,obj in zip(outputs,[profiles,plan,bindings,resources]):dump(path,obj)
    print(json.dumps({'environments':len(env),'training_configs':len(configs),'jobs':len(jobs),'aliases':len(aliases),
                      'counts':counts,'totals':totals},ensure_ascii=False),flush=True)

if __name__=='__main__':main()
