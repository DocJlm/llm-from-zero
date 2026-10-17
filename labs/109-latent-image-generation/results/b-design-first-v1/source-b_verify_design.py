"""Validate fixed B designs and finite arithmetic; no Torch/model/training use."""
from pathlib import Path
from datetime import datetime, timezone
from collections import Counter
from itertools import product
import argparse
import hashlib
import json
import math
import platform
import shutil
import traceback
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
FREEZE=ROOT/'research/latent-image-b-design-freeze-v1.json'


def identity(p):
    b=p.read_bytes();name=p.relative_to(ROOT).as_posix() if p.is_relative_to(ROOT) else p.as_posix()
    return dict(path=name,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def load(p): return json.loads(p.read_bytes())


def dump(p,data):
    with p.open('x',encoding='utf-8') as f:
        json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')


def seed(text): return int.from_bytes(hashlib.sha256(text.encode('utf-8')).digest()[:8],'big')%(2**63)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',required=True);args=parser.parse_args()
    out=Path(args.out).resolve()
    if out.exists():parser.error('output exists; use a new directory')
    freeze=load(FREEZE)
    for r in freeze['files']:
        if identity(ROOT/r['path'])!=r:parser.error('frozen source changed: '+r['path'])
    out.mkdir(parents=True)
    checks=[]
    report=dict(started_at=datetime.now(timezone.utc).isoformat(),source_freeze=identity(FREEZE),checks=checks,passed=False,
        environment=dict(python=platform.python_version(),numpy=np.__version__),model_constructed=False,
        optimizer_steps=0,model_sampling=False,network_access=False,previous_material_checks_rerun=False)
    def check(name,value,**evidence):
        checks.append(dict(name=name,passed=bool(value),**evidence))
        if not value:raise AssertionError(name)
    try:
        d=load(HERE/'b-design-v1.json');plan=load(HERE/'b-plan-v1.json');layout=load(HERE/'b-layout-v1.json')['models']
        jobs=plan['jobs'];lookup={j['id']:j for j in jobs};groups=Counter(j['group'] for j in jobs)
        check('complete163 job groups and truthful execution state',len(lookup)==163 and groups==dict(G=5,AT=9,X=9,AR=9,DT=12,DE=12,S=96,Z=4,R=7)
            and all(j['status']=='not_started' and j['actual_results'] is None for j in jobs)
            and not plan['training_runner_implemented'] and d['actual_results'] is None,groups=dict(groups))
        remaining={j['id']:set(j['depends_on']) for j in jobs};order=[]
        for id,deps in remaining.items():assert deps<=lookup.keys() and id not in deps
        while remaining:
            ready=sorted(k for k,v in remaining.items() if not v)
            if not ready:break
            order.extend(ready)
            for id in ready:del remaining[id]
            for deps in remaining.values():deps.difference_update(ready)
        check('all dependencies exist and full graph is acyclic',len(order)==163,topological_order=order)
        latent_jobs=[j for j in jobs if j['group'] in ['DT','DE','S','Z'] and j['route']!='PIX']
        check('latent jobs bind their same-route same-seed frozen cache',all(j['cache']==f"X-{j['route']}-{j['seed']}" for j in latent_jobs)
            and all(f"X-{j['route']}-{j['seed']}" in j['depends_on'] for j in latent_jobs if j['group']=='DT'),latent_jobs=len(latent_jobs))
        check('full training depends on recovery without circular first-stage dependency',all(
            ('R-'+j['route']+('-diff' if j['group']=='DT' else '')) in j['depends_on'] for j in jobs if j['group'] in ['AT','DT']) and
            all(j['depends_on']==['G-'+j['route']] for j in jobs if j['group']=='R' and not j['id'].endswith('-diff')))
        expected_grid=set(product(d['routes'],d['training_seeds'],[16,64],[1,3],[11,22]))
        actual_grid={(j['route'],j['seed'],j['steps'],j['cfg_scale'],j['sampling_seed']) for j in jobs if j['group']=='S'}
        check('exact96 generation grid plus4 step0 controls',actual_grid==expected_grid and len(actual_grid)==96 and
            all(j['seed']==101 and j['steps']==64 and j['cfg_scale']==1 and j['sampling_seed']==11 and j['checkpoint'].endswith('/raw-0') for j in jobs if j['group']=='Z'))
        totals={k:sum(j.get(k,0) for j in jobs) for k in ['optimizer_updates','presentations','diagnostic_optimizer_updates','slots',
            'reconstructed_slots','branch_example_evals','forward_API_calls','final_decoder_examples']}
        expected_totals=dict(optimizer_updates=9*3000+12*6000,presentations=(9*3000+12*6000)*24,
            diagnostic_optimizer_updates=7*(20+7+13),slots=(96+4)*24*128,reconstructed_slots=6*384+3*384*5,
            branch_example_evals=12*2*(1+2)*(16+64)*3072+4*64*3072,
            forward_API_calls=12*2*2*(16+64)*96+4*64*96,final_decoder_examples=(72+3)*3072)
        check('independent aggregate update/slot/branch/call/decode arithmetic',totals==expected_totals,totals=totals)
        check('every sampling row distinguishes batch API calls and branch examples',all(
            j['branch_example_evals']==j['slots']*j['steps']*(1 if j['cfg_scale']==1 else 2) and
            j['forward_API_calls']==math.ceil(j['slots']/j['batch'])*j['steps'] and
            j['final_decoder_examples']==(0 if j['route']=='PIX' else j['slots']) for j in jobs if j['group'] in ['S','Z']))
        expected_params={'AE':449095,'KL':449355,'VQ':449351,'PIX-denoiser':267523,'LAT-denoiser':268100}
        actual={k:sum(math.prod(v['shape']) for v in m['variables']) for k,m in layout.items()}
        check('variable tables match independently hand-derived model totals',actual==expected_params and all(
            len({v['name'] for v in m['variables']})==len(m['variables']) and m['parameters']==actual[k] for k,m in layout.items()),parameters=actual)
        enc={k:sum(v['parameters'] for v in m['variables'] if v['name'].startswith('encoder.')) for k,m in layout.items() if k in ['AE','KL','VQ']}
        dec={k:sum(v['parameters'] for v in m['variables'] if v['name'].startswith('decoder.')) for k,m in layout.items() if k in ['AE','KL','VQ']}
        check('first-stage encoder/decoder/codebook accounting',enc==dict(AE=223556,KL=223816,VQ=223556) and set(dec.values())=={225539}
            and actual['VQ']-actual['AE']==64*4 and actual['KL']-actual['AE']==4*(64+1),encoders=enc,decoders=dec)
        for kind in ['PIX-denoiser','LAT-denoiser']:
            variables={v['name']:v for v in layout[kind]['variables']}
            assert all(variables[n]['initialization']=='zeros' for n in ['attention.out.weight','attention.out.bias','out.conv.weight','out.conv.bias'])
            assert sum(v['parameters'] for n,v in variables.items() if n.startswith('condition.'))==480
            assert sum(v['parameters'] for n,v in variables.items() if n.startswith('attention.'))==12672
        check('conditional tables include null/type and zero outputs are explicit',True,
            condition_parameters=480,attention_parameters=12672,latent_minus_pixel_parameters=actual['LAT-denoiser']-actual['PIX-denoiser'])
        down=lambda n:(n+2-3)//2+1
        shape_table=dict(AE=dict(input=[3,32,32],encoded=[4,down(down(32)),down(down(32))],decoded=[3,8*4,8*4]),
            PIX=dict(input=[3,32,32],queries=down(32)**2,attention_scores_per_example=4*down(32)**2*3),
            LAT=dict(input=[4,8,8],queries=down(8)**2,attention_scores_per_example=4*down(8)**2*3))
        check('spatial paths and cross-attention dimensions',shape_table['AE']['encoded']==[4,8,8] and
            shape_table['PIX']['queries']==256 and shape_table['LAT']['queries']==16,
            shapes=shape_table,scalar_compression=3072/256,spatial_compression=1024/64)
        beta=[.0001+.0999*k/255 for k in range(256)];abar=[1.]
        for b in beta:abar.append(abar[-1]*(1-b))
        check('new short-chain schedule has valid positive coefficients',len(abar)==257 and all(0<b<1 for b in beta)
            and all(0<abar[t]<abar[t-1] for t in range(1,257)),terminal_abar=abar[-1])
        raw=np.load(HERE/'results/materials-first-v1/train.npy',allow_pickle=False)
        x=(raw.astype(np.float32)/np.float32(127.5)-np.float32(1)).astype(np.float64)
        norm=float(np.mean(np.sum(x*x,axis=(1,2,3))));a=abar[-1]
        kl=.5*(a*norm+3072*(-a-math.log1p(-a)))
        worst=.5*(a*3072+3072*(-a-math.log1p(-a)))
        check('pixel terminal conditional-KL gate on saved training images only',raw.shape==(216,32,32,3) and kl<=.01 and worst<=.01,
            mean_squared_norm=norm,terminal_kl=kl,bounded_pixel_worst_kl=worst,
            boundary='Gaussian protocol arithmetic with float64 schedule and FP32-normalized data; no diffusion execution',latent_gates='pending actual trained caches')
        tables={str(s):list(reversed([1+(i*255)//(s-1) for i in range(s)]))+[0] for s in [16,64]}
        check('DDIM tables have exact NFE, endpoints and no repeated time',all(len(tables[str(s)])==s+1 and
            tables[str(s)][0]==256 and tables[str(s)][-2:]==[1,0] and len(set(tables[str(s)]))==s+1 and
            all(tables[str(s)][i]>tables[str(s)][i+1] for i in range(s)) for s in [16,64]),steps=tables)
        mu=np.array([1.,3.]);var=np.array([1.,9.]);m=float(mu.mean());second=float(np.mean(mu*mu+var));pooled=second-m*m
        scale32=float(np.float32(1/math.sqrt(pooled)));scaled_var=scale32*scale32*pooled
        check('KL scale includes posterior variance and preserves nonzero mean',m==2 and second==10 and pooled==6 and
            abs(scaled_var-1)<1e-7 and scale32*m!=0 and np.var(mu)==1,
            authored_mu=mu.tolist(),authored_variance=var.tolist(),pooled_variance=pooled,mode_only_variance=1,
            scale32=scale32,scaled_pooled_variance=scaled_var,scaled_mean=scale32*m,
            boundary='two authored scalar posterior components, not learned encoder outputs')
        metadata=[json.loads(s) for s in (HERE/'results/materials-first-v1/evaluation-library.jsonl').read_text(encoding='utf-8').splitlines()]
        targets=[]
        for cid in sorted({r['condition_id'] for r in metadata}):
            allrows=[r for r in metadata if r['condition_id']==cid];seen=any(r['split']=='train' for r in allrows)
            chosen=[r for r in allrows if r['split']=='train'] if seen else allrows
            targets.append(dict(condition_id=cid,condition=allrows[0]['condition'],seen=seen,
                primary_mode_ids=[r['id'] for r in chosen],probability_each=1/len(chosen),
                failure_category='invalid, wrong condition or outside target support',failure_target_probability=0,
                all16_diagnostic_ids=[r['id'] for r in allrows],planned_slots=128))
        check('per-condition primary targets separate12 training modes from16 heldout modes',sum(t['seen'] for t in targets)==18 and
            all(len(t['primary_mode_ids'])==(12 if t['seen'] else 16) and len(t['all16_diagnostic_ids'])==16 for t in targets) and
            sum(t['planned_slots'] for t in targets)==3072,seen_conditions=18,heldout_conditions=6)
        streams={f'{stage}/{s}/{name}':seed(f'Lab109/v1|stream|{stage}|{s}|{name}') for stage,s,name in product(
            ['AE','KL','VQ','PIX-diff','AE-diff','KL-diff','VQ-diff'],[101,202,303],['indices','time','noise','drop','posterior'])}
        check('defined training stream seeds have no collisions in this plan',len(streams)==105 and len(set(streams.values()))==105,
            streams=105,boundary='seed mapping only; no random arrays or models generated')
        resource=dict(first_stage_dense_bytes={k:16*actual[k] for k in ['AE','KL','VQ']},
            denoiser_dense_bytes={k:20*actual[k] for k in ['PIX-denoiser','LAT-denoiser']},
            frozen_first_stage_weight_bytes={k:4*actual[k] for k in ['AE','KL','VQ']},
            cache_array_bytes=dict(AE=216*4*8*8*4,KL=2*216*4*8*8*4,VQ_continuous=216*4*8*8*4,VQ_indices=216*8*8),
            measured_peak_memory=None,measured_training_seconds=None)
        check('resource arithmetic counts stage-specific state and retains unmeasured nulls',resource['first_stage_dense_bytes']==
            dict(AE=7185520,KL=7189680,VQ=7189616) and resource['denoiser_dense_bytes']=={'PIX-denoiser':5350460,'LAT-denoiser':5362000},resource=resource)
        dump(out/'schedule.json',dict(beta=beta,abar=abar,ddim_descending_with_clean_endpoint=tables))
        dump(out/'evaluation-targets.json',dict(scope='evaluation only; not training conditioning or image input',conditions=targets))
        dump(out/'stream-seeds.json',dict(derivation=d['random']['seed_derivation'],training_streams=streams))
        dump(out/'resource-and-budget.json',dict(resources=resource,budgets=totals))
        for p in [HERE/'B_SPEC_V1.md',HERE/'b-design-v1.json',HERE/'b-plan-v1.json',HERE/'b-layout-v1.json',HERE/'b_verify_design.py',FREEZE]:
            shutil.copyfile(p,out/('source-'+p.name))
        report.update(passed=True,check_count=len(checks),jobs_remain_not_started=163,
                      artifacts=[identity(p) for p in sorted(out.iterdir()) if p.is_file()])
    except Exception:
        report['failure']=traceback.format_exc();raise
    finally:
        report['finished_at']=datetime.now(timezone.utc).isoformat();report['check_count']=len(checks)
        dump(out/'report.json',report)
    print(json.dumps(dict(passed=report['passed'],checks=len(checks),model_runs=0,jobs_not_started=163,
                         pixel_terminal_kl=kl,output=str(out))))


if __name__=='__main__': main()
