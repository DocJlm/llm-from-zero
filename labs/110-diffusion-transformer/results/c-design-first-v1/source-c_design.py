"""Freeze the complete C protocol/job/artifact design, with no model execution."""
from pathlib import Path
from datetime import datetime,timezone
from collections import Counter
import hashlib,json,math

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def ident(p):
    b=p.read_bytes();return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def dump(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')

def main():
    plan_path=HERE/'c-plan-v1.json';contract_path=HERE/'c-contract-v1.json'
    assert not plan_path.exists() and not contract_path.exists()
    protocols=[]
    definitions=[
      ('P00',256,'ddpm','250',1.5,3,'ema','Q0','sample'),
      ('P01',256,'ddpm','250',1,0,'ema','Q0','sample'),
      ('P02',256,'ddpm','250',1.5,4,'ema','Q0','sample'),
      ('P03',256,'ddpm','250',1.375,4,'ema','Q0','sample'),
      ('P04',256,'ddpm','50',1.5,3,'ema','Q0','sample'),
      ('P05',256,'ddim','250',1.5,3,'ema','Q0','sample'),
      ('P06',256,'ddim','ddim250',1.5,3,'ema','Q0','sample'),
      ('P07',256,'ddpm','1000',1.5,3,'ema','Q0','sample'),
      ('P08',512,'ddpm','250',1.5,3,'ema','Q0','sample'),
      ('P09',256,None,None,1.5,3,'mse','Q0','decode'),
      ('P10',256,None,None,1.5,3,'ema','Q1','requantize')]
    for key,res,update,spacing,cfg,channels,vae,quant,kind in definitions:
        protocols.append({'id':key,'resolution':res,'updater':update,'respacing':spacing,
                          'steps':int(spacing.replace('ddim','')) if spacing else 0,
                          'eta':0 if update=='ddim' else None,'cfg_scale':cfg,'guided_epsilon_channels':channels,
                          'branches':1 if cfg==1 else 2,'decoder':vae,'quantization':quant,'kind':kind})
    jobs=[]
    def add(key,kind,deps,**data):
        row={'id':key,'kind':kind,'depends_on':deps,'status':'not_started','actual_results':None,**data}
        jobs.append(row);return row
    gates=[
      ('G00',[],'generation_source_environment_and_input_contract',None),
      ('G01',[],'evaluation_environment_and_Inception_graph',None),
      ('G02',['G00'],'weights_load_shape_and_both_decoders',256),
      ('G03',['G00'],'weights_load_shape_and_both_decoders',512),
      ('G04',['G01'],'evaluation_feature_and_reader_sanity',None),
      ('G05',['G02'],'CPU_GPU_same_input_full_model_forward',256),
      ('G06',['G02'],'paired_adapter_one_step_against_author',256),
      ('G07',['G01'],'reference_NPZ_identity_and_schema',256),
      ('G08',['G01'],'reference_NPZ_identity_and_schema',512)]
    for key,deps,purpose,res in gates:add(key,'gate',deps,purpose=purpose,resolution=res)
    def cost(row,n,res,steps,branches,kind):
        row.update(images=n,resolution=res,batch=8,denoised_slots=n if kind=='sample' else 0,
                   decoded_slots=n if kind in ('sample','decode') else 0,output_slots=n,
                   branch_sample_evaluations=n*steps*branches if kind=='sample' else 0,
                   network_api_calls=math.ceil(n/8)*steps if kind=='sample' else 0)
    for res in (256,512):
        row=add(f'H-demo-{res}','sample',['G02' if res==256 else 'G03'],family='H',pool='demo',
                sampling_seed=0,steps=250,respacing='250',updater='ddpm',cfg_scale=4,guided_epsilon_channels=3,
                decoder='mse',quantization='torchvision_save_image_grid',world_size=1,branches=2)
        cost(row,8,res,250,2,'sample')
    full=[]
    for res,seed in [(256,0),(256,1),(256,2),(512,0)]:
        key=f'H-full-{res}-seed{seed}'
        row=add(key,'sample',[f'H-demo-{res}','G04','G07' if res==256 else 'G08'],family='H',pool='full',
                sampling_seed=seed,steps=250,respacing='250',updater='ddpm',cfg_scale=1.5,guided_epsilon_channels=3,
                decoder='ema',quantization='Q0',world_size=1,branches=2,
                label_policy='author CUDA uniform randint per batch after initial noise')
        cost(row,50000,res,250,2,'sample');full.append(row)
    for p in protocols:
        for seed in (11,22):
            key=f"{p['id']}-diag-seed{seed}"
            deps=['G02' if p['resolution']==256 else 'G03','G06'] if p['kind']=='sample' else [f'P00-diag-seed{seed}']
            row=add(key,p['kind'],deps,family='P',pool='diag',protocol=p['id'],sampling_seed=seed,
                    **{k:v for k,v in p.items() if k not in ('id','kind','resolution')})
            cost(row,32,p['resolution'],p['steps'],p['branches'],p['kind'])
            if p['kind']!='sample':row['reuse']=f'P00-diag-seed{seed}'
    for key in ['P00','P01','P02','P03','P09']:
        p=next(p for p in protocols if p['id']==key)
        deps=[f'{key}-diag-seed11','G04','G07'] if p['kind']=='sample' else ['P00-full-seed11','P09-diag-seed11']
        row=add(f'{key}-full-seed11',p['kind'],deps,family='P',pool='full',protocol=key,sampling_seed=11,
                **{k:v for k,v in p.items() if k not in ('id','kind','resolution')})
        cost(row,50000,256,p['steps'],p['branches'],p['kind']);full.append(row)
        if p['kind']=='decode':row['reuse']='P00-full-seed11'
    for run in full:
        add('metric-'+run['id'],'metric',[run['id'],'G04','G07' if run['resolution']==256 else 'G08'],
            sample_job=run['id'],resolution=run['resolution'],sample_images=50000,
            reference_images=None,reference_count_source='actual verified NPZ schema',
            metrics=['FID','sFID','IS','precision','recall'],feature_batch=64,softmax_batch=512,
            manifold_row_batch=10000,manifold_col_batch=10000,nhood=3)
    diag=[j['id'] for j in jobs if j.get('family')=='P' and j.get('pool')=='diag']
    add('human-condition-review','human_review',diag,images=704,raters=2,planned_records=1408,
        review_seed=707,blind_to_protocol=True,dispatch_performed=False)
    for res,pid in [(256,'P00'),(512,'P08')]:
        row=add(f'resume-{res}','resume',[f'{pid}-diag-seed11'],family='P',pool='diag',protocol=pid,
                sampling_seed=11,paths=2,images_per_path=8,steps=250,branches=2,
                interrupted_steps=[100,150],comparison='bitwise semantic tensors in identical resolved device environment')
        cost(row,16,res,250,2,'sample')
    assert len(jobs)==54 and len(full)==9 and len(diag)==22
    names={j['id'] for j in jobs};assert len(names)==len(jobs) and all(d in names for j in jobs for d in j['depends_on'])
    measured=[j for j in jobs if j['kind'] in ('sample','decode','requantize','resume')]
    totals={k:sum(j[k] for j in measured) for k in ['denoised_slots','decoded_slots','output_slots','branch_sample_evaluations','network_api_calls']}
    totals.update(full_metric_batches=9,full_metric_sample_images=450000,planned_human_records=1408,
                  full_rgb_uint8_raw_bytes=sum(j['images']*j['resolution']**2*3 for j in full),
                  excluded_from_compute_counts=['gate model/feature forwards','all metric feature extraction and PR','human review'])
    assert totals['denoised_slots']==400624 and totals['decoded_slots']==450688 and totals['output_slots']==450752
    assert totals['branch_sample_evaluations']==187866400 and totals['network_api_calls']==12523900
    assert totals['full_rgb_uint8_raw_bytes']==117964800000
    plan={'version':'lab110-c-plan-v1','created_at':datetime.now(timezone.utc).isoformat(),
          'scope':'complete C experimental design; execution not started',
          'spec':ident(HERE/'C_SPEC_V1.md'),'sources':ident(HERE/'c-sources-v1.json'),
          'protocols':protocols,'jobs':jobs,'job_counts_by_kind':dict(Counter(j['kind'] for j in jobs)),
          'totals':totals,'runtime_gate_satisfied':False,'actual_model_results':None}
    dump(plan_path,plan)
    contract={'version':'lab110-c-contract-v1','created_at':datetime.now(timezone.utc).isoformat(),
      'bindings':[ident(HERE/x) for x in ['C_SPEC_V1.md','C_SOURCES_V1.md','c-sources-v1.json','c-plan-v1.json','c_design.py']],
      'definition_complete_within_C':True,'runtime_satisfied':False,'full_runner_present':False,
      'cross_D_gates':[
        {'id':'D-C-inference-resource-preflight','definition_complete':False,'runtime_satisfied':False},
        {'id':'D-C-evaluation-resource-preflight','definition_complete':False,'runtime_satisfied':False}],
      'environment_targets':{
        'generation':{'python':'3.12.x unresolved patch','torch':'2.9.1','torchvision':'0.24.1','timm':'1.0.22',
                      'diffusers':'0.35.2','numpy':'1.26.4','complete_transitive_lock':None,'validated':False},
        'evaluation':{'platform':'Linux x86_64','python':'3.10.x unresolved patch','tensorflow-cpu':'2.12.0',
                      'numpy':'1.23.5','scipy':'1.10.1','complete_transitive_lock':None,'validated':False}},
      'required_before_execution':['source and actual asset hashes','complete environment locks',
        'specified dependency gates','selected D resource gate','full implementation and failure recording'],
      'generation_settings':{'dtype':'float32','tf32_matmul':False,'tf32_cudnn':False,'cudnn_benchmark':False,
        'timm_fused_attention':False,'VAE_processor':'AttnProcessor','VAE_slicing':False,'VAE_tiling':False,
        'VAE_scale_inverse':0.18215,'VAE_output_tanh':False,'compile':False,'autocast':False},
      'class_ids':[207,360,387,974,88,979,417,279],
      'paired_noise':{'seed_rule':'SHA256 UTF-8 first 8 bytes big-endian mod 2**63',
        'key':'Lab110/C/v1|pool|sampling_seed|resolution|global_id|purpose',
        'purposes':['label','initial','step:<original_t>:conditional','step:<original_t>:null'],
        'generator':'torch.Generator CPU, one sample per draw, locked environment',
        'normal_shape':'[4,resolution/8,resolution/8] float32','label_shape':'[1] int64 randint[0,1000)',
        'model_or_CFG_in_seed':False,'t0_and_eta0_noise_named':True},
      'sample_archive':{'required_keys':['arr_0'],'dtype':'uint8','order':'C','shape':'[50000,R,R,3]',
        'forbidden_keys':['mu','sigma','mu_s','sigma_s'],'incomplete_batches_have_metrics':False,
        'display_placeholders_in_metrics':False,'best_of_filter':False},
      'reference_archive':{'required_keys':['arr_0','mu','sigma','mu_s','sigma_s'],
        'actual_image_count':None,'actual_feature_dimensions':None,'actual_sha256':None,
        'missing_statistics_fallback_to_subset':False},
      'artifacts_by_kind':{
        'gate':['manifest.json','resolved-environment.json','input-identities.json','gate-result.json','original-log.txt'],
        'sample':['manifest.json','config.json','input-slots.jsonl','initial-noise-f32.npy','final-latents-f32.npy',
                  'step-noise-digests.jsonl','slots.jsonl','png/{global_id}.png','sample.npz'],
        'decode':['manifest.json','source-latents-ref.json','slots.jsonl','png/{global_id}.png','sample.npz'],
        'requantize':['manifest.json','source-float-RGB-ref.json','pixel-differences.jsonl','slots.jsonl','png/{global_id}.png'],
        'metric':['manifest.json','schema.json','features-pool.npy','features-spatial.npy','statistics.npz','metrics.json','original-log.txt'],
        'human_review':['manifest.json','blinded-order.json','rater-1.jsonl','rater-2.jsonl','agreement-and-disagreements.json'],
        'resume':['manifest.json','continuous/','interrupted/','checkpoint-after-100.pt','COMMITTED.json','comparison.json']},
      'sample_artifact_exceptions':{
        'H_demo':'grid.png follows author save_image; per-image raw/float evidence and slots retained; no FID NPZ required',
        'P_diag':'decoded-float-RGB-f32.npy and contact.png additionally mandatory; no 50K metric claim'},
      'attempt_policy':'results/c-runs-v1/{job_id}/{attempt_id}, immutable separate attempts; retain failures',
      'manifest_fields':['job_id','attempt_id','source_hashes','environment_hashes','asset_hashes','dependency_artifact_hashes',
                         'settings','started_at','ended_at','status','error','planned_counts','actual_counts','output_hashes'],
      'checkpoint_fields':['next_compressed_index','next_original_t','given_and_null_latents','input_ids',
                           'noise_key_rules_and_step_digests','source_model_decoder_environment_hashes','RNG_states','numeric_settings'],
      'metric_protocol':{'guided_diffusion_commit':'22e0df8183507e13a7813f8d38d51b072ca1e67c',
        'pool':'pool_3:0','spatial':'mixed_6/conv:0 first 7 channels','IS_split_size':5000,'manifold_k':3,
        'distance_precision':'FP16 first; nonfinite -> FP32, original code','clamp_percentile':None},
      'actual_results':None,'model_jobs_executed':0,'default_weight_dataset_download':False,'default_cloud_GPU_cost':False}
    dump(contract_path,contract)
    print(json.dumps({'jobs':len(jobs),'kinds':plan['job_counts_by_kind'],'totals':totals,'runtime_satisfied':False},ensure_ascii=False))

if __name__=='__main__':main()
