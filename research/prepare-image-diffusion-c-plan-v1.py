"""Register complete C experimental jobs without running them."""
from pathlib import Path
import json,math
ROOT=Path(__file__).resolve().parents[1]
jobs=[]
def add(group,suffix,depends=None,**kw):
    jid=group+('-'+suffix if suffix else '')
    jobs.append({'id':jid,'group':group,'depends_on':depends or [],**kw,'status':'not_started','actual_results':None})
    return jid
add('C01','assets',gate='local_assets_environment_dataset_identity')
for sampler,steps in [('ddpm1000',1000),('ddim100',100),('ddim50',50)]:
    gate=add('C02',sampler,['C01-assets'],sampler=sampler,sampling_seed=11,sample_count=4,batch=1,nfe_per_sample=steps)
    if sampler!='ddim100':
        for seed in [11,22,33]:
            add('C03',f'{sampler}-{seed}',[gate],sampler=sampler,sampling_seed=seed,sample_count=50000,batch=64,nfe_per_sample=steps,
                state='public_pretrained',metrics=['FID_official_test10000','FID_original_train50000'])
for seed in [101,202,303]:
    train=add('C04',str(seed),['C01-assets'],training_seed=seed,updates=100000,global_batch=128,microbatch=16,accumulation=8,
              external_gate='D_accumulation_and_exact_resume_before_full_training')
    add('C05',str(seed),[train],training_seed=seed,states=['step0','final_raw','final_EMA'],splits=['dev','official_test'],
        code_times=[0,9,49,99,249,499,749,999],sample_count=None)
    for draw in [11,22,33]:
        add('C06',f'{seed}-{draw}',[train],training_seed=seed,sampling_seed=draw,sampler='ddim50',sample_count=50000,batch=64,nfe_per_sample=50,
            state='final_EMA',metrics=['FID_official_test10000','FID_original_train50000'])
add('C07','initial',['C04-101'],training_seed=101,source_state='C04-101 step0 identity',sampling_seed=11,sampler='ddim50',sample_count=50000,batch=64,nfe_per_sample=50,
    metrics=['FID_official_test10000','FID_original_train50000'])
for variant in ['leading','clip-rederive']:
    add('C08',variant,['C02-ddim50'],sampling_seed=11,sampler='ddim50',variant=variant,sample_count=1024,batch=64,nfe_per_sample=50,
        metrics=['paired_raw_tensor_difference','pixel_statistics','fixed_contact_sheet'],FID_reported=False)
jobs.sort(key=lambda j:j['id']);assert len(jobs)==28
samples=[j for j in jobs if j.get('sample_count') is not None]
totals={'jobs':len(jobs),'training_updates':sum(j.get('updates',0) for j in jobs),
        'training_example_presentations':sum(j.get('updates',0)*j.get('global_batch',0) for j in jobs),
        'sample_slots':sum(j['sample_count'] for j in samples),
        'sample_equivalent_network_evaluations':sum(j['sample_count']*j['nfe_per_sample'] for j in samples),
        'network_batch_calls':sum(math.ceil(j['sample_count']/j['batch'])*j['nfe_per_sample'] for j in samples)}
assert totals=={'jobs':28,'training_updates':300000,'training_example_presentations':38400000,'sample_slots':802060,
               'sample_equivalent_network_evaluations':182607000,'network_batch_calls':2860500}
plan={'version':'C-plan-v1','actual_results':None,'complete_executor_implemented':False,
      'library_probe_is_separate':'results/c-library-first-v1/report.json',
      'assets':{'diffusers_commit':'b71269675ec1b85193107a691dd35c308e46f0a5',
                'model_revision':'267b167dc01f0e4e61923ea244e8b988f84deb80','model_weight_local_verified':False,
                'dataset_archive_sha256':None,'actual_train_dev_counts':None,'inception_weight_sha256':None},
      'external_gates_pending':['D_accumulation_and_exact_resume_before_full_training'],
      'totals':totals,'jobs':jobs}
with (ROOT/'labs/108-image-diffusion/c-plan-v1.json').open('x',encoding='utf-8') as f:json.dump(plan,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(totals))
