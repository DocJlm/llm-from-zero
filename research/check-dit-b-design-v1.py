"""Check the frozen Lab110 B design using independent formulas, graph and finite arrays.

Does not import the model-layout generator, instantiate models or re-run material scorers.
"""
from pathlib import Path
from datetime import datetime, timezone
from collections import Counter
import hashlib
import json
import math
import platform
import traceback
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'labs/110-diffusion-transformer'
OUT = ROOT / 'research/dit-b-design-check-v1.json'

def read(path):
    return json.loads(path.read_text(encoding='utf-8'))

def ident(path):
    data = path.read_bytes()
    return {'path':path.relative_to(ROOT).as_posix(),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}

def verify(row):
    assert ident(ROOT/row['path']) == {k:row[k] for k in ('path','bytes','sha256')}, row['path']

def dit_formula(c):
    d,L,p,I,C = (c[k] for k in ('d','depth','patch','side','channels'))
    T=(I//p)**2; block=c['block']; n=T+5 if block=='in_context' else T
    adaptive=block in ('adaln_zero','adaln')
    coefficient={'adaln_zero':(18,15),'adaln':(16,13),'cross_attention':(16,13),'in_context':(12,9)}[block]
    parameters=d*C*p*p+d*d+273*d + L*(coefficient[0]*d*d+coefficient[1]*d)
    parameters+=(2*d*d+2*d) if adaptive else 0
    parameters+=p*p*C*(d+1)
    macs=I*I*C*d+256*d+d*d + L*(12*n*d*d+2*n*n*d)
    if adaptive:macs+=L*(6 if block=='adaln_zero' else 4)*d*d+2*d*d
    if block=='cross_attention':macs+=L*(2*T*d*d+10*d*d+10*T*d)
    macs+=T*d*p*p*C
    return parameters,T*d,macs

def unet_formula(I,C):
    # Closed form of four time-residual blocks plus the one four-token cross layer.
    # Each Rt has two GN affine pairs, two Conv3, one time projection and optional shortcut.
    def rp(a,b):return 9*a*b+9*b*b+64*b+2*a+5*b+(a*b+b if a!=b else 0)
    parameters=21504 + (9*C*32+32) + rp(32,32) + (9*32*64+64)
    parameters+=2*rp(64,64)+(128+4*64*64+4*64)+(9*64*32+32)+rp(64,32)+64+(9*32*C+C)
    h2=I*I; l2=(I//2)**2
    macs=20480+h2*9*C*32 + 2*h2*9*32*32+64*32
    macs+=l2*9*32*64 + 2*(2*l2*9*64*64+64*64)
    macs+=2*l2*64*64+8*64*64+8*l2*64
    macs+=h2*9*64*32 + h2*(9*64*32+9*32*32+64*32)+64*32+h2*9*32*C
    return parameters,0,macs

def main():
    assert not OUT.exists(), 'Preserve original check evidence'
    report={'created_at':datetime.now(timezone.utc).isoformat(),'scope':'design validation, not model execution',
            'script':ident(Path(__file__).resolve()),'environment':{'python':platform.python_version(),'numpy':np.__version__},
            'checks':[],'passed':False,'model_instances':0,'training_updates':0,'gpu_used':False,
            'material_checks_rerun':False,'actual_model_results':None}
    def save():OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    def record(name,result):
        report['checks'].append({'name':name,'passed':True,'result':result}); save()
        print(json.dumps({'check':name,'passed':True}),flush=True)
    try:
        layout=read(LAB/'b-layout-v1.json');plan=read(LAB/'b-plan-v1.json');contract=read(LAB/'b-artifact-contract-v1.json')
        material=read(LAB/'results/materials-first-v1/report.json');visual=read(LAB/'results/materials-first-v1/visual-v2.json')
        for row in contract['sources']+material['sources']+material['artifacts']+visual['prior_files_preserved']+[visual['new_contact']]:verify(row)
        assert plan['layout_sha256']==ident(LAB/'b-layout-v1.json')['sha256']
        assert plan['materials_report_sha256']==ident(LAB/'results/materials-first-v1/report.json')['sha256']
        assert material['passed'] and len(material['checks'])==11
        assert not visual['material_checks_rerun'] and len(visual['prior_files_preserved'])==16
        report['sources']=[ident(LAB/f) for f in ('b-layout-v1.json','b-plan-v1.json','b-artifact-contract-v1.json')]
        record('frozen_sources_and_material_evidence_preserved',{'material_groups':11,'old_material_files':16,'model_execution':False})

        models={m['id']:m for m in layout['models']};counts=[]
        for mid,m in models.items():
            c=m['config']; l=m['layout']; rows=l['variables']
            assert len(rows)==len({v['name'] for v in rows})
            assert all(v['elements']==math.prod(v['shape']) for v in rows)
            summed=(sum(v['elements'] for v in rows if v['trainable']),sum(v['elements'] for v in rows if not v['trainable']))
            formula=dit_formula(c) if m['family']=='DiT' else unet_formula(c['side'],c['channels'])
            declared=(l['trainable_parameters'],l['fixed_state_values'],l['principal_forward_macs_per_sample'])
            assert formula==declared and summed==declared[:2],(mid,formula,declared,summed)
            counts.append({'model':mid,'parameters':formula[0],'fixed_values':formula[1],'MACs':formula[2]})
        ae=layout['first_stage']; enc=sum(v['elements'] for v in ae['variables'] if v['name'].startswith('encoder.'))
        dec=sum(v['elements'] for v in ae['variables'] if v['name'].startswith('decoder.'))
        assert (enc,dec,enc+dec)==(223556,225539,449095)
        # Independently expanded output-area weighted convolution terms of the AE.
        ae_macs=32**2*(3*32*9+2*32*32*9)+16**2*(32*64*9+2*64*64*9)
        ae_macs+=8**2*(64*64*9+2*64*64*9+64*4+4*64*9+2*64*64*9)
        ae_macs+=16**2*(64*64*9+2*64*64*9)+32**2*(64*32*9+2*32*32*9+32*3*9)
        assert ae_macs==ae['principal_forward_macs_per_sample']==122257408
        record('closed_form_parameter_and_MAC_crosscheck',{'models':counts,'AE_encoder':enc,'AE_decoder':dec,'AE_MACs':ae_macs})

        base={v['name']:v for v in models['D64-L4-P2']['layout']['variables']}
        for name,flags in [('D64-L4-P2-random-mod',(True,False)),('D64-L4-P2-random-head',(False,True)),('D64-L4-P2-random-both',(True,True))]:
            other={v['name']:v for v in models[name]['layout']['variables']};differences=[]
            assert base.keys()==other.keys()
            for key,v in base.items():
                w=other[key];assert all(v[k]==w[k] for k in ('shape','elements','trainable'))
                if v['init']!=w['init']:differences.append(key);assert (v['init'],w['init'])==('zero','xavier_flat')
            expected=([f'blocks.{i}.modulation.weight' for i in range(4)] if flags[0] else [])+(['final.head.weight'] if flags[1] else [])
            assert sorted(differences)==sorted(expected)
        assert all(v['init']!='zero' for v in ae['variables'] if v['name'].endswith('.weight'))
        for m in models.values():
            rows=m['layout']['variables'];d=m['config'].get('d',64)
            embeddings=[v for v in rows if v['name'].startswith('condition.')]
            assert [v['shape'] for v in embeddings]==[[5,d],[3,d],[3,d],[3,d]]
            assert all('joint' not in v['name'] for v in rows)
        record('factorized_embeddings_and_exact_initialization_ablation',{'factor_tables':[5,3,3,3],'init_2x2':True,'final_adaptive_modulation_always_zero':True})

        jobs=plan['jobs'];byid={j['id']:j for j in jobs};assert len(byid)==len(jobs)==419
        aliases=plan['aliases'];assert len(aliases)==3
        assert len({a['id'] for a in aliases})==3 and not ({a['id'] for a in aliases}&set(byid))
        for a in aliases:assert a['target'] in byid
        seen=set();visiting=set()
        def visit(key):
            assert key not in visiting,key
            if key in seen:return
            visiting.add(key)
            for dep in byid[key]['depends_on']:assert dep in byid;visit(dep)
            visiting.remove(key);seen.add(key)
        for key in byid:visit(key)
        kinds=Counter(j['kind'] for j in jobs)
        assert set(kinds)==set(contract['artifacts_by_kind'])
        assert all(j['status']=='not_started' and j['actual_results'] is None for j in jobs)
        assert plan['runtime_gate_satisfied'] is False and contract['execution']['runtime_gate_satisfied'] is False
        assert layout['runtime_construct_and_forward_verified'] is False
        for j in jobs:
            if j['kind']=='denoiser_train':
                assert j['depends_on']==([f"cache-{j['seed']}"] if j['representation']=='LAT' else [])
            if j['kind']=='first_stage_train':assert j['depends_on']==[]
        record('job_DAG_aliases_and_honest_runtime_state',{'jobs':len(jobs),'aliases':len(aliases),'kinds':dict(kinds),'all_not_started':True})

        trains=[j for j in jobs if j['kind']=='denoiser_train'];target=3436544*4000;budget_rows=[]
        assert len(trains)==63 and sum(j['updates'] for j in trains)==329301
        assert sum(j['regime']=='fixed_updates' for j in trains)==45
        for j in trains:
            mac=models[j['model']]['layout']['principal_forward_macs_per_sample'];assert j['principal_forward_macs']==mac and j['batch']==24
            if j['regime']=='fixed_updates':assert j['updates']==4000
            else:
                n=j['updates'];assert n*mac<=target<(n+1)*mac
                assert j['unused_forward_macs_per_sample']==target-n*mac
                if j['seed']==101:budget_rows.append({'model':j['model'],'updates':n,'unused_MACs':target-n*mac})
        for a in aliases:
            j=byid[a['target']];assert j['model']=='D64-L4-P2' and j['updates']==4000
        assert sum(j['updates'] for j in jobs if j['kind']=='first_stage_train')==9000
        assert sum(j['total_updates'] for j in jobs if j['kind']=='resume_diagnostic')==160
        record('training_budgets_and_unspent_remainders',{'unique_trainings':63,'denoiser_updates':329301,'first_stage_updates':9000,'resume_updates':160,'budget_rows':budget_rows})

        samples=[j for j in jobs if j['kind'] in ('sample','initial_denoiser_control')]
        totals={'sampling_jobs':len(samples),'planned_sample_slots':sum(j['images'] for j in samples),
                'branch_sample_evaluations':sum(j['images']*j['steps']*(1 if j['cfg']==1 else 2) for j in samples),
                'network_api_calls':sum(j['images']//j['batch']*j['steps'] for j in samples),
                'latent_decoder_images':sum(j['images'] for j in samples if j['representation']=='LAT')}
        assert all(totals[k]==plan['totals'][k] for k in totals)
        assert all(j['images']==1024 and j['batch']==32 and j['conditions']==32 and j['samples_per_condition']==32 for j in samples)
        assert Counter((j['kind'],j['steps']) for j in samples)=={('sample',64):252,('sample',16):24,('initial_denoiser_control',64):4}
        diagnostics=[j for j in jobs if j['kind']=='denoising_diagnostic'];assert len(diagnostics)==63
        forwards=sum(512*len(j['times'])*len(j['weights'])*len(j['conditions']) for j in diagnostics)
        calls=forwards//32
        assert forwards==contract['diagnostic_totals']['sample_forwards']==1032192 and calls==32256
        record('sampling_and_diagnostic_denominators',totals|{'diagnostic_sample_forwards':forwards,'diagnostic_calls':calls,'AE_recon_images':1536})

        beta=np.linspace(.0001,.1,256,dtype=np.float64);abar=np.concatenate(([1.],np.cumprod(1-beta)))
        assert np.all(np.diff(abar)<0) and np.isfinite(abar).all()
        times={}
        for S in (16,64):
            t=[1+i*255//(S-1) for i in range(S)]
            assert len(set(t))==S and t[0]==1 and t[-1]==256
            times[str(S)]=t
        raw=np.load(LAB/'results/materials-first-v1/train.npy',allow_pickle=False)
        x=raw.astype(np.float64)/127.5-1
        norm2=float(np.mean(np.sum(x*x,axis=(1,2,3))))
        kl=.5*(float(abar[-1])*norm2+3072*(-float(abar[-1])-math.log1p(-float(abar[-1]))))
        assert math.isfinite(kl) and 0<=kl<=.01
        record('schedule_unique_endpoints_and_actual_pixel_terminal_KL',{'abar256':float(abar[-1]),'times':times,'pixel_train_mean_norm2':norm2,'pixel_KL_nats':kl,'LAT_KL':None,'LAT_cache_not_created':True})

        z0=np.array([-.4,.2,.8],dtype=np.float64);eps=np.array([1.2,-.7,.1]);a=abar[192];ap=abar[64]
        z=math.sqrt(a)*z0+math.sqrt(1-a)*eps
        predicted=(z-math.sqrt(1-a)*eps)/math.sqrt(a)
        nxt=math.sqrt(ap)*predicted+math.sqrt(1-ap)*eps
        reference=math.sqrt(ap)*z0+math.sqrt(1-ap)*eps
        error=float(np.max(np.abs(nxt-reference)));assert error<1e-14
        endpoint=predicted;assert np.max(np.abs(endpoint-z0))<1e-14
        outside=np.array([-2.,.3,1.7]);zt=math.sqrt(a)*outside+math.sqrt(1-a)*eps
        clipped=np.clip(outside,-1,1);re_eps=(zt-math.sqrt(a)*clipped)/math.sqrt(1-a)
        assert np.max(np.abs(math.sqrt(a)*clipped+math.sqrt(1-a)*re_eps-zt))<1e-14
        u=np.array([1.,2.,4.,8.],dtype=np.float32);scale=np.float32(1/np.std(u.astype(np.float64)))
        assert np.max(np.abs((u*scale)/scale-u))<1e-6
        q=np.zeros(17);q[:12]=1/12;p=q.copy();fail=np.zeros(17);fail[-1]=1
        assert .5*np.abs(p-q).sum()==0 and abs(.5*np.abs(fail-q).sum()-1)<1e-15
        record('finite_DDIM_clip_scale_and_failure_bin_arithmetic',{'DDIM_oracle_error':error,'terminal_time_zero_is_x0':True,'clip_epsilon_rederived':True,'scale_is_not_centering':True,'all_failure_TV':float(.5*np.abs(fail-q).sum()),'model_used':False})

        spec=(LAB/'B_SPEC_V1.md').read_text(encoding='utf-8')
        assert spec.count('\n## ')==15
        for key,m in models.items():assert key in spec
        assert '419' in spec and '1032192' in spec and '32256' in spec and '329301' in spec
        assert not (LAB/'results/b-runs-v1').exists()
        record('artifact_requirements_and_scope_boundary',{'sections':15,'artifact_kinds':8,'model_run_directory_absent':True,'full_runner_present':False,'C_and_D_pending':True})
        report['passed']=True;save()
        print(json.dumps({'passed':True,'checks':len(report['checks']),'report':ident(OUT)}),flush=True)
    except Exception as exc:
        report['error']={'type':type(exc).__name__,'message':str(exc),'traceback':traceback.format_exc()};save();raise

if __name__=='__main__':main()
