"""Bind the original cin256-v2 recipe and author35 unstarted C jobs."""
from pathlib import Path
from itertools import product
import json
import ast
import hashlib
import math
import yaml

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
LDM='.references/multimodal-latent-image/implementation-v1/ldm/'
IDS=[25,187,448,992]


def ident(p):
    b=(ROOT/p).read_bytes();return dict(path=p,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def read(p):return json.loads((ROOT/p).read_bytes())


def dump(name,obj):
    with (HERE/name).open('x',encoding='utf-8') as f:
        json.dump(obj,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')


def main():
    assert all(not (HERE/p).exists() for p in ['c-design-v1.json','c-plan-v1.json','c-bindings-v1.json'])
    config=LDM+'configs/latent-diffusion/cin256-v2.yaml'
    cfg=yaml.safe_load((ROOT/config).read_text(encoding='utf-8'))
    p=cfg['model']['params']
    maps='.references/multimodal-latent-image/c-inputs-v1/ldm/data/'
    syn=yaml.safe_load((ROOT/maps/'index_synset.yaml').read_text(encoding='utf-8'))
    labels=ast.literal_eval('{'+(ROOT/maps/'imagenet_clsidx_to_label.txt').read_text(encoding='utf-8')+'}')
    source_paths=[config,LDM+'environment.yaml',LDM+'LICENSE',LDM+'ldm/models/diffusion/ddpm.py',
        LDM+'ldm/models/diffusion/ddim.py',LDM+'ldm/modules/diffusionmodules/util.py',LDM+'ldm/models/autoencoder.py',
        LDM+'ldm/modules/encoders/modules.py','.references/multimodal-latent-image/guidance-v1/ldm/scripts/latent_imagenet_diffusion.ipynb',
        '.references/multimodal-latent-image/execution-deps-v1/taming/taming/data/base.py',maps+'index_synset.yaml',maps+'imagenet_clsidx_to_label.txt',
        '.references/multimodal-latent-image/c-deps-v1/albumentations/albumentations/augmentations/transforms.py',
        '.references/multimodal-latent-image/c-deps-v1/albumentations/albumentations/augmentations/functional.py']
    head=read('research/manifests/multimodal-latent-image-c-open-v1.json')['http_heads'][0]
    design=dict(version='lab109-c-original-ldm-v1',spec='C_SPEC_V1.md',actual_results=None,
        source=dict(ldm_revision='a506df5756472e2ebaf9078affdde2c4f1502cd4',taming_revision='3ba01b241669f5ade541ce990f7650a3b8f65318',
            identities=[ident(x) for x in source_paths],original_config=cfg,notebook_is_not_training_provenance=True),
        published_model=dict(name='cin256-v2',weight_url=head['url'],head_observation=head,local_weight_sha256=None,
            local_weight_bytes=None,weight_downloaded=False,independent_weight_license='not established in adopted source',
            missing_or_unexpected_keys=None,model_constructed=False,full_runtime_satisfied=False,
            image_shape=[3,256,256],latent_shape=[3,64,64],vq_codes=8192,embedding_dimension=512,
            class_count_including_null=1001,null_id=1000,scale_factor=1,scale_by_std=False,use_ema=False,
            exported_weights_prior_EMA_history=None,empty_condition_training_probability=None),
        selected_classes=[dict(id=i,synset=syn[i],label=labels[i]) for i in IDS],class_map_records=1000,
        classes_actually_human_read=IDS,
        runtime=dict(reference='isolated Linux x86_64 historical source recipe, actual complete lock required',
            target_base=dict(python='3.8.5',torch='1.7.0',torchvision='0.8.1',numpy='1.19.2',lightning='1.4.2',
                albumentations='0.4.3',opencv='4.1.2.30',omegaconf='2.1.1',einops='0.3.0'),
            complete_environment_lock_sha256=None,dependency_resolution_satisfied=False,
            safe_inspection_runtime='separate modern Torch reader, CPU weights_only=True',unsafe_pickle_fallback=False,
            device_reference='cuda',CPU_port='model.device buffer routing only, separate patch and comparison',
            load_all_forward_parameters=True,unknown_or_missing_parameters='fail and report',
            network_during_model_run=False),
        data=dict(source='official ILSVRC2012 validation and official labels',expected_images=50000,expected_per_class=50,
            selected_reconstruction_images=200,downloaded=False,manifest_sha256=None,automatic_download=False,
            preserve_duplicate_groups=True,subset_reindexing=False,
            preprocess=dict(decode='PIL open, convert non-RGB to RGB',exif_transpose=False,uint8=True,
                shortest_side=256,resize='Albumentations0.4.3 SmallestMaxSize / OpenCV INTER_LINEAR',
                rounding='py3round nearest-even',crop='256 center using floor offsets',flip=False,
                normalization='(uint8/127.5 -1).astype(float32)',tensor_layout='NCHW')),
        sampling=dict(parameterization='eps',T=1000,beta_start=.0015,beta_end=.0195,
            beta_formula='linspace(sqrt(start),sqrt(end),1000,float64)^2',scale_factor=1,
            steps=[20,50,250],original_indices='arange(0,1000,1000//S)+1',original_final_previous_alpha='abar[0], not1',
            eta=0,temperature=1,noise_dropout=0,repeat_noise=False,quantize_denoised=False,
            cfg_scales=[0,1,3],branch_counts={'0':2,'1':1,'3':2},CFG_order=['unconditional','conditional'],
            seed_string='Lab109-C-v1|sampling_seed|class_id|slot_in_class',seed_hash='first8 SHA256 bytes big endian modulo2**63',
            initial_noise='per slot CPU Torch float32(1,3,64,64), explicit x_T',
            eta0_still_consumes_device_noise=True,classes_per_diagnostic=4,diagnostic_per_class=16,full_per_class=50,
            main_batch_per_class=4,notebook_batch_per_class=6,
            save_unclipped_float_output=True,display='uint8(255*clip((x+1)/2,0,1)); truncation',
            full_sampler_implemented=False),
        evaluation=dict(reference_images=50000,clean_fid_revision='e88c4d6269a4bbf04c04deeb578475b57719acee',mode='clean',
            name='Lab109-C-ImageNet-val-clean-v1',feature_dimension=2048,feature_weights_url='https://nvlabs-fi-cdn.nvidia.com/stylegan2-ada-pytorch/pretrained/metrics/inception-2015-12-05.pt',
            feature_weights_sha256=None,feature_weights_downloaded=False,reference_stats_sha256=None,
            target_feature_environment=dict(python='3.13.7',torch='2.9.1',numpy='1.26.4',pillow='12.0.0',scipy='1.16.3'),
            real_and_generated='canonical uint8 RGB to per-channel float PIL bicubic299; (x-128)/128',
            stats_dtype='float64',covariance_denominator='n-1',require_complete_slots=True,compare_to_paper3_6=False,
            reconstruction_data_range=2,raw_and_display_mse_separate=True,small200_reconstruction_fid=False,
            human_review_slots=6312,reviewers=2,planned_annotations=12624,people_contacted=False,
            human_questions=['target confirmed / not confirmed / uncertain','realism1-5'],
            primary_condition_success='both reviewers confirm; all planned slots remain in denominator',
            annotation_order='hash of slot_id; sampler settings hidden'),
        comparisons=dict(resume=dict(samples=64,steps=50,split=[17,33],cfg=3,seed=11,two_trajectories=True,
                    same_environment_requirement='bitwise latent/output/RNG equality'),
            CPU_port=dict(samples_per_device=4,devices=['reference_cuda','adapted_cpu'],steps=20,cfg=3,batch=1,
                first_forward_atol=1e-4,first_forward_rtol=1e-4,full_chain='report max/mean numerical error, not bitwise claim'),
            endpoint=dict(samples=64,steps=50,cfg=3,seed=11,only_change='last a_prev=1; all selected indices unchanged',
                paired_reference='C04-n50-s3-r11')),
        expected=dict(jobs=35,generation_slots=301376,reconstruction_slots=50400,total_image_outputs=351776,
            branch_example_evals=112725280,forward_API_calls=19533360,human_slots=6312,annotations=12624),
        execution=dict(default_start=False,optimizer_updates=0,explicit_job_and_budget_required=True,
            complete_runner_implemented=False,default_wall_time_limit_seconds=3600,
            model_or_reference_images_committed=False,auto_cloud_spending=False))
    jobs=[]
    def job(id,group,needs=(),**kw):jobs.append(dict(id=id,group=group,depends_on=list(needs),status='not_started',actual_results=None,**kw))
    job('C00','assets',required=['code and weight identities','complete historical runtime lock','load inspection','licence record'])
    job('C01','reference',required=['official50000 images/labels','preprocessing identity','feature weights/runtime','reference stats'])
    job('C02','model_gate',['C00'],required=['construct full model','complete state inventory','finite firststage/condition/denoiser forwards'],
        inputs=['normalized zero tensor','authored uint8 RGB: R=x,G=y,B=(x+y)%256, x/y0..255; then normalize'],real_dataset_required=False)
    def generation(id,group,classes,n,steps,scale,seed,batch,needs=('C02',),trajectories=1,**extra):
        slots=len(classes)*n*trajectories;branches=1 if scale==1 else 2
        job(id,group,needs,classes=classes,samples_per_class=n,steps=steps,cfg=scale,seed=seed,batch_per_class=batch,
            trajectories=trajectories,generation_slots=slots,branch_example_evals=slots*steps*branches,
            forward_API_calls=len(classes)*math.ceil(n/batch)*steps*trajectories,decode_examples=slots,**extra)
    generation('C03','notebook',IDS,6,20,3,11,6)
    for steps,scale,seed in product([20,50,250],[0,1,3],[11,22]):
        generation(f'C04-n{steps}-s{scale}-r{seed}','diagnostic',IDS,16,steps,scale,seed,4)
    for scale,seed in product([1,3],[11,22,33]):
        generation(f'C05-s{scale}-r{seed}','full',list(range(1000)),50,250,scale,seed,4,
            needs=('C01','C02','C08'),fid=True,external_gate='D-C-inference-resource-preflight')
    for quantized in [True,False]:
        job('C06-'+('quantized' if quantized else 'continuous'),'reconstruction',['C01','C02'],classes=IDS,
            samples=200,reconstruction_slots=200,decode_examples=200,force_not_quantize=not quantized,fid=False)
    job('C07','rfid',['C01','C02'],samples=50000,reconstruction_slots=50000,decode_examples=50000,force_not_quantize=False,fid=True)
    generation('C08','resume',IDS,16,50,3,11,4,trajectories=2,resume_after=17,remaining_steps=33)
    generation('C09','CPU_port',IDS,1,20,3,11,1,trajectories=2,devices=['reference_cuda','adapted_cpu'])
    generation('C10','endpoint',IDS,16,50,3,11,4,needs=('C02','C04-n50-s3-r11'),only_change='last a_prev=1')
    human_deps=['C03']+[j['id'] for j in jobs if j['group'] in ['diagnostic','full']]
    job('C11','human',human_deps,slots=6312,reviewers=2,annotations=12624,settings_blinded=True)
    bindings=dict(version='lab109-c-bindings-v1',runtime_satisfied=False,metadata_observation=ident('research/manifests/multimodal-latent-image-c-open-v1.json'),
        known_code_and_config=True,weight_header_observed=True,weight_content_obtained=False,weight_sha256=None,
        weight_specific_license_text=None,environment_lock=None,full_model_constructed=False,
        actual_data_manifest=None,actual_feature_weight_sha256=None,actual_reference_stats=None,
        external_gates=[dict(id='D-C-inference-resource-preflight',definition_pending=True,satisfied=False)],
        all_model_jobs_not_started=True,actual_results=None)
    dump('c-design-v1.json',design);dump('c-plan-v1.json',dict(jobs=jobs,job_count=len(jobs),runner_implemented=False,actual_results=None))
    dump('c-bindings-v1.json',bindings)
    print(json.dumps(dict(jobs=len(jobs),totals={k:sum(j.get(k,0) for j in jobs) for k in ['generation_slots','reconstruction_slots','decode_examples','branch_example_evals','forward_API_calls']},runtime_satisfied=False)))


if __name__=='__main__':main()
