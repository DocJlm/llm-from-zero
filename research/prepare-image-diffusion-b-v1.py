"""Register an authored design and unexecuted jobs. Does not generate data or train."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'labs/108-image-diffusion'
design = {
    'version': 'B-v1', 'kind': 'authored_pre_execution_material', 'actual_results': None,
    'schedule': {'T': 256, 'beta_start': .0001, 'beta_end': .06, 'terminal_abar_max': .001},
    'B1': {'centers': [[x,y] for x in [-1,0,1] for y in [-1,0,1] if (x,y)!=(0,0)],
           'sigma': .1, 'splits': {'train': [1024,108101], 'dev': [256,108102], 'test': [256,108103]},
           'parameters': 54274, 'batch': 256, 'updates': 3000, 'lr': .001,
           'checkpoints': [0,300,1000,3000], 'sample_count': 2048, 'clip_x0': False,
           'radius': .35, 'quality_thresholds': {'validity_min': .95, 'coverage': 8, 'tv_max': .10, 'min_valid_per_mode': 32, 'mode_mean_distance_max': .05, 'mode_mean_axis_variance_interval': [.005,.02]}},
    'B2': {'shape': [1,16,16], 'bar_width': 2, 'modes': 30, 'contrasts': 48,
           'split_remainders': {'train': [1,2,4,5], 'dev': [0], 'test': [3]},
           'parameters': 50929, 'batch': 32, 'updates': 4000, 'lr': .0002,
           'checkpoints': [0,400,2000,4000], 'sample_count': 960, 'clip_x0': True,
           'classifier': {'rmse_max': .10, 'amplitude_interval': [.45,1.05], 'margin_min': .02},
           'quality_thresholds': {'validity_min': .90, 'coverage': 30, 'tv_max': .15, 'ecdf_max': .15}},
    'training_seeds': [101,202,303], 'sampling_seeds': [11,22],
    'evaluation_times': [1,2,8,32,64,128,192,256],
    'samplers': {'ddpm256': 256, 'ddim64': 64, 'ddim16': 16},
    'sample_batch': 64, 'ema_decay': .999,
    'optimizer': {'name': 'Adam', 'betas': [.9,.999], 'eps': 1e-8, 'weight_decay': 0,
                  'amsgrad': False, 'foreach': False, 'fused': False, 'grad_clip': 1},
    'materials': {'numpy': '1.26.4', 'pillow': '12.0.0', 'maximum_output_bytes': 8000000,
                  'expected_B1_counts': [8192,2048,2048], 'expected_B2_counts': [960,240,240]},
    'expected_controls': {'positive_images': 1440, 'negative_images': 4,
                          'B1_population_mean': [0,0], 'B1_population_covariance': [[.76,0],[0,.76]]},
    'training_runner_implemented': False, 'complete_model_execution': False
}
jobs = []
def add(group, task, suffix='', depends=None, **kw):
    jid = '-'.join(s for s in [group,task,suffix] if s)
    jobs.append({'id':jid, 'group':group, 'task':task, 'depends_on': depends or [],
                 **kw, 'status':'not_started', 'actual_results':None})
    return jid
for task in ['B1','B2']:
    gate = add('B00',task, check='forward_gradient_registration_reload', batch=2, optimizer_updates=0)
    for seed in design['training_seeds']:
        train = add('B01',task,str(seed),[gate,'B06-'+task], training_seed=seed,
                    optimizer_updates=design[task]['updates'], batch=design[task]['batch'])
        add('B02',task,str(seed),[train], training_seed=seed,
            states=['raw','EMA'], splits=['dev','test'], times=design['evaluation_times'])
        for sampler, nfe in design['samplers'].items():
            for draw in design['sampling_seeds']:
                add('B03',task,f'{seed}-{sampler}-{draw}',[train], training_seed=seed,
                    sampling_seed=draw, sampler=sampler, nfe_per_sample=nfe,
                    sample_count=design[task]['sample_count'], state='final_EMA')
    add('B05',task,depends=[gate],training_seed=101,sampling_seed=11,sampler='ddim64',
        nfe_per_sample=64,sample_count=design[task]['sample_count'],state='initial_raw')
    add('B06',task,depends=[gate],training_seed=101,continuous_updates=20,
        interrupted_updates=7,resumed_updates=13,total_diagnostic_updates=40)
for sampler,nfe in design['samplers'].items():
    for draw in design['sampling_seeds']:
        add('B04','B1',f'{sampler}-{draw}', predictor='population_oracle',sampling_seed=draw,
            sampler=sampler,nfe_per_sample=nfe,sample_count=2048)
jobs.sort(key=lambda r:r['id'])
assert len(jobs)==60 and len({j['id'] for j in jobs})==60
assert all(dep in {j['id'] for j in jobs} for j in jobs for dep in j['depends_on'])
plan = {'version':'B-plan-v1','actual_results':None,'jobs':jobs,
        'totals': {'jobs':60,'main_training_updates':21000,'diagnostic_training_updates':80,
                   'main_model_sample_slots':54144,'oracle_sample_slots':12288,
                   'untrained_sample_slots':3008,'all_sample_slots':69440,
                   'main_model_sample_equivalent_evaluations':6064128,
                   'main_model_sampling_batch_calls':94752}}
for name,value in [('b-design-v1.json',design),('b-plan-v1.json',plan)]:
    with (LAB/name).open('x',encoding='utf-8') as f:
        json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False); f.write('\n')
print(json.dumps({'files':2,'jobs':60,'all_jobs_not_started':True}))
