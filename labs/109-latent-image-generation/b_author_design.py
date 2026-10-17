"""Author deterministic Lab109 B design/layout/job JSON; never run a model."""
from pathlib import Path
import hashlib
import json
import math

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SEEDS=[101,202,303]
ROUTES=['PIX','AE','KL','VQ']


def ident(p):
    b=p.read_bytes()
    return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def dump(name,obj):
    with (HERE/name).open('x',encoding='utf-8') as f:
        json.dump(obj,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')


def layout(kind):
    rows=[]
    def var(name,shape,init,fan=None):
        row=dict(name=name,shape=shape,parameters=math.prod(shape),initialization=init)
        if fan is not None: row['fan_in']=fan
        rows.append(row)
    def affine(name,ci,co,k=None,zero=False):
        shape=[co,ci] if k is None else [co,ci,k,k]
        fan=ci if k is None else ci*k*k
        init='zeros' if zero else 'uniform_plusminus_inverse_sqrt_fan_in'
        var(name+'.weight',shape,init,fan);var(name+'.bias',[co],init,fan)
    def gn(name,c):
        var(name+'.weight',[c],'ones');var(name+'.bias',[c],'zeros')
    def res(name,ci,co,time=False):
        gn(name+'.norm1',ci);affine(name+'.conv1',ci,co,3)
        if time: affine(name+'.time',64,co)
        gn(name+'.norm2',co);affine(name+'.conv2',co,co,3)
        if ci!=co: affine(name+'.shortcut',ci,co,1)
    if kind in ['AE','KL','VQ']:
        affine('encoder.stem',3,32,3);res('encoder.block0',32,32)
        affine('encoder.down0',32,64,3);res('encoder.block1',64,64)
        affine('encoder.down1',64,64,3);res('encoder.block2',64,64)
        gn('encoder.norm',64);affine('encoder.head',64,8 if kind=='KL' else 4,1)
        affine('decoder.stem',4,64,3);res('decoder.block0',64,64)
        affine('decoder.up0',64,64,3);res('decoder.block1',64,64)
        affine('decoder.up1',64,32,3);res('decoder.block2',32,32)
        gn('decoder.norm',32);affine('decoder.out',32,3,3)
        if kind=='VQ': var('codebook.weight',[64,4],'uniform_plusminus_1_over_64')
    else:
        c=3 if kind=='PIX-denoiser' else 4
        affine('time.fc1',32,64);affine('time.fc2',64,64)
        for name,n in [('color',4),('shape',3),('position',5),('type',3)]:
            var('condition.'+name+'.weight',[n,32],'normal_std_0.02')
        affine('stem',c,32,3);res('down',32,32,True)
        affine('downsample',32,64,3);res('mid1',64,64,True)
        gn('attention.norm',64);affine('attention.q',64,64)
        affine('attention.k',32,64);affine('attention.v',32,64);affine('attention.out',64,64,zero=True)
        res('mid2',64,64,True);affine('upsample',64,32,3);res('up',64,32,True)
        gn('out.norm',32);affine('out.conv',32,c,3,zero=True)
    return dict(kind=kind,variables=rows,parameters=sum(r['parameters'] for r in rows),
                tensors=len(rows),model_constructed=False)


def main():
    targets=['b-design-v1.json','b-layout-v1.json','b-plan-v1.json']
    assert all(not (HERE/p).exists() for p in targets)
    inputs=ident(HERE/'b-inputs-v1.json')
    material=ident(HERE/'results/materials-first-v1/report.json')
    models={k:layout(k) for k in ['AE','KL','VQ','PIX-denoiser','LAT-denoiser']}
    design=dict(version='lab109-b-design-v1',spec='B_SPEC_V1.md',input_identity=inputs,material_report=material,
        routes=ROUTES,training_seeds=SEEDS,sampling_seeds=[11,22],training_runner_implemented=False,
        all_model_jobs_status='not_started',actual_results=None,
        first_stage=dict(input_shape=[3,32,32],latent_shape=[4,8,8],gn_groups=8,gn_eps=1e-5,
            output_activation='tanh',long_encoder_decoder_skips=False,attention=False,
            reconstruction_loss='mean square error in [-1,1] across batch/CHW',
            objectives=dict(AE='reconstruction only',KL=dict(logvar_clip=[-12,4],kl_weight=1e-5,kl_reduction='sum CHW then mean batch',
                posterior='fresh sample per training occurrence'),VQ=dict(codes=64,dimension=4,commitment_beta=.25,
                reductions='both codebook and commitment losses mean over B*4*8*8',codebook_update='same Adam, no EMA or resets',
                diffusion_input='continuous prequantization encoder output',decoder_input='nearest code after dividing latent scale')),
            updates=3000,batch=24,checkpoints=[0,300,1500,3000],ema=False,adopted_checkpoint='last_raw'),
        cache=dict(rows=216,dtype='float32',layout='NCHW',AE='z_e',KL=['mu','clamped_logvar'],VQ=['z_e','uint8_indices'],
            scale='reciprocal sqrt pooled population variance including posterior variance for KL',
            center=False,per_channel=False,reject_variance_at_most=1e-12,compute_stats_dtype='float64',
            runtime_scale_dtype='float32',learnable_scale=False,cache_and_weights_identity_required=True),
        denoiser=dict(pixel_shape=[3,32,32],latent_shape=[4,8,8],base_channels=32,middle_channels=64,
            time_dimension=64,time_frequency_count=16,time_input='k=t-1, not normalized',
            condition_tables=dict(color=[4,32],shape=[3,32],position=[5,32],type=[3,32]),
            drop_probability=.1,drop_unit='all three attributes together per example',null_rows='last row in each attribute table',
            attention_heads=4,head_dimension=16,context_length=3,context_dimension=32,softmax_dtype='float32',
            attention_output_zero_init=True,epsilon_output_zero_init=True,dropout=0,
            updates=6000,batch=24,checkpoints=[0,600,3000,6000],ema_decay=.999,ema_update='after successful optimizer update'),
        diffusion=dict(T=256,beta_start=.0001,beta_end=.1,schedule='linear in k=0..255',abar_clean=1,
            target='epsilon',loss='mean squared error over B*C*H*W',time_sampling='uniform independent per sample',
            coefficient_storage_dtype='float64',runtime_coefficient_dtype='float32',terminal_conditional_kl_max=.01,
            terminal_kl_formula='0.5*(a*E_norm2 + D*(-a-log1p(-a)))'),
        optimizer=dict(name='Adam',lr=.0002,betas=[.9,.999],eps=1e-8,weight_decay=0,amsgrad=False,foreach=False,fused=False,
            gradient_clip_l2=1,record_preclip_norm=True,nonfinite='fail and preserve context',scheduler=None,amp=False,compile=False),
        random=dict(algorithm='CPU Torch Generator; exact build recorded at runtime',
            seed_derivation='first8 SHA256 bytes big endian modulo2**63',
            initialization='Lab109/v1|namespace|training_seed|variable_name',
            train='Lab109/v1|stream|stage|training_seed|stream_name',
            train_names=['indices','time','noise','drop','posterior'],replacement_indices=True,workers=0,
            reconstruction='Lab109/v1|recon|training_seed|split|draw',
            denoising_evaluation='Lab109/v1|eval|training_seed|route|split|t|noise_or_posterior',
            sampling='Lab109/v1|sample|PIX_or_LAT|sampling_seed',save_generator_states=True),
        evaluation=dict(reconstruction_splits=['train','dev','combination_holdout'],kl_mode_and_draws=4,
            denoising_times=[1,2,8,32,64,128,192,256],denoising_weights=['raw','ema'],denoising_conditions=['given','null'],
            samples_per_condition=128,conditions=24,samples_per_job=3072,batch=32,ddim_steps=[16,64],eta=0,cfg_scales=[1,3],
            slot_order='128*(8*color_index+4*shape_index+position_index)+sample_index',gallery_first_per_condition=4,
            sample_table='1+floor(i*255/(S-1)); reverse then append0',pixel_x0_clip=[-1,1],pixel_epsilon_recomputed=True,
            latent_x0_clip=None,step_noise_draws=0,all_slots_kept=True,best_of=False,
            first_stage_fixed='same-seed final raw',primary_denoiser='final ema',untrained_control='seed101 step0 DDIM64 scale1 seed11',
            seen_target_modes=12,holdout_target_modes=16,extra_failure_category=True,
            quality_thresholds=dict(reconstruction_acceptance=.9,reconstruction_condition=.9,reconstruction_detail=.9,
                reconstruction_mse_below_background=True,seen_success=.8,seen_coverage=10,seen_tv=.25,
                holdout_success=.5,holdout_coverage=8,holdout_tv=.4,ema_given_dev_noise_below_zero=True)),
        recovery=dict(seed=101,continuous_updates=20,split_updates=[7,13],equality='bitwise same environment CPU deterministic baseline',
            complete_boundary_only=True,restore_rng_last=True),
        execution=dict(default_wall_time_limit_seconds=3600,on_limit='interrupted at completed update boundary',
            target_versions=dict(python='3.13.7',torch='2.9.1',numpy='1.26.4'),versions_are_not_a_runtime_pass=True,
            CPU_threads=1,training_dtype='float32',default_training_started=False),
        expected=dict(jobs=163,main_updates=99000,main_presentations=2376000,diagnostic_updates=280,
            reconstruction_slots=8064,main_generation_slots=294912,control_generation_slots=12288,
            total_generation_slots=307200,main_branch_example_evals=17694720,control_branch_example_evals=786432,
            total_forward_API_calls=393216,final_image_decoder_examples=230400))
    jobs=[]
    def job(id,group,route,needs=(),**kwargs):
        jobs.append(dict(id=id,group=group,route=route,depends_on=list(needs),status='not_started',actual_results=None,
                         design='b-design-v1.json',**kwargs))
    for kind in ['AE','KL','VQ','PIX-denoiser','LAT-denoiser']:
        job('G-'+kind,'G',kind,optimizer_updates=0,batch=2,scope='construct/forward/backward/save-reload; no optimizer step')
    for route in ['AE','KL','VQ']:
        job('R-'+route,'R',route,['G-'+route],seed=101,diagnostic_optimizer_updates=40,continuous=20,resume=[7,13])
        for seed in SEEDS:
            at=f'AT-{route}-{seed}';x=f'X-{route}-{seed}'
            job(at,'AT',route,['G-'+route,'R-'+route],seed=seed,optimizer_updates=3000,batch=24,presentations=72000)
            job(x,'X',route,[at],seed=seed,source_checkpoint=at+'/raw-3000',rows=216,terminal_kl_gate=.01)
            job(f'AR-{route}-{seed}','AR',route,[at],seed=seed,source_checkpoint=at+'/raw-3000',
                reconstructed_slots=1920 if route=='KL' else 384,mode=True,posterior_draws=4 if route=='KL' else 0)
    for route in ROUTES:
        latent=route!='PIX';gate='G-LAT-denoiser' if latent else 'G-PIX-denoiser'
        needs=[gate]+([f'X-{route}-101'] if latent else [])
        job('R-'+route+'-diff','R',route,needs,seed=101,diagnostic_optimizer_updates=40,continuous=20,resume=[7,13],
            cache=f'X-{route}-101' if latent else None)
        for seed in SEEDS:
            dt=f'DT-{route}-{seed}';cache=f'X-{route}-{seed}' if latent else None
            needs=[gate,'R-'+route+'-diff']+([cache] if cache else [])
            job(dt,'DT',route,needs,seed=seed,optimizer_updates=6000,batch=24,presentations=144000,cache=cache)
            job(f'DE-{route}-{seed}','DE',route,[dt],seed=seed,raw_and_ema=True,given_and_null=True,
                splits=['train','dev','combination_holdout'],time_grid=[1,2,8,32,64,128,192,256],cache=cache)
            for steps in [16,64]:
                for scale in [1,3]:
                    for sampling_seed in [11,22]:
                        branches=1 if scale==1 else 2
                        job(f'S-{route}-{seed}-n{steps}-s{scale}-r{sampling_seed}','S',route,[dt],seed=seed,
                            checkpoint=dt+'/ema-6000',sampling_seed=sampling_seed,steps=steps,cfg_scale=scale,slots=3072,
                            batch=32,branch_example_evals=3072*steps*branches,forward_API_calls=96*steps,
                            final_decoder_examples=3072 if latent else 0,cache=cache)
        job('Z-'+route,'Z',route,[f'DT-{route}-101'],seed=101,checkpoint=f'DT-{route}-101/raw-0',
            sampling_seed=11,steps=64,cfg_scale=1,slots=3072,batch=32,branch_example_evals=3072*64,
            forward_API_calls=96*64,final_decoder_examples=3072 if latent else 0,cache=f'X-{route}-101' if latent else None)
    dump('b-layout-v1.json',dict(scope='semantic parameter shapes, no model construction',models=models,actual_results=None))
    dump('b-design-v1.json',design)
    dump('b-plan-v1.json',dict(version='lab109-b-plan-v1',authored_before_execution=True,
         training_runner_implemented=False,jobs=jobs,job_count=len(jobs),actual_results=None))
    print(json.dumps(dict(files=targets,jobs=len(jobs),parameters={k:r['parameters'] for k,r in models.items()},
                         model_runs=0)))


if __name__=='__main__': main()
