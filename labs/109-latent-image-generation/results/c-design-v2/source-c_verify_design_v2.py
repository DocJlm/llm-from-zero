"""Finite C recipe/source-interface checks; never load a checkpoint or full LDM."""
from pathlib import Path
from datetime import datetime,timezone
from functools import wraps
from itertools import product
from collections import Counter
import argparse
import ast
import hashlib
import json
import math
import platform
import shutil
import traceback
import numpy as np
import torch
import cv2
import yaml

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
FREEZE=ROOT/'research/latent-image-c-design-freeze-v2.json'


def identity(p):
    b=p.read_bytes();name=p.relative_to(ROOT).as_posix() if p.is_relative_to(ROOT) else p.as_posix()
    return dict(path=name,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def read(p):return json.loads(p.read_bytes())


def dump(p,obj):
    with p.open('x',encoding='utf-8') as f:
        json.dump(obj,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')


def extract(p,names,namespace):
    tree=ast.parse(p.read_text(encoding='utf-8'))
    nodes=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in names]
    assert {n.name for n in nodes}==set(names)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(p),'exec'),namespace)
    return dict(source=identity(p),definitions=[dict(name=n.name,start=min([n.lineno]+[x.lineno for x in n.decorator_list]),end=n.end_lineno) for n in nodes])


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',required=True);args=parser.parse_args()
    out=Path(args.out).resolve()
    if out.exists():parser.error('output exists; use a new directory')
    freeze=read(FREEZE)
    for r in freeze['files']:
        if identity(ROOT/r['path'])!=r:parser.error('source changed: '+r['path'])
    out.mkdir(parents=True);checks=[];loaded=[]
    report=dict(started_at=datetime.now(timezone.utc).isoformat(),source_freeze=identity(FREEZE),checks=checks,loaded_definitions=loaded,
        environment=dict(python=platform.python_version(),torch=torch.__version__,numpy=np.__version__,opencv=cv2.__version__,device='cpu'),
        full_LDM_constructed=False,weights_downloaded=False,checkpoint_loaded=False,image_datasets_downloaded=False,
        original_legacy_environment_reproduced=False,optimizer_updates=0,model_sampling=False,passed=False)
    def check(name,passed,**evidence):
        checks.append(dict(name=name,passed=bool(passed),**evidence))
        if not passed:raise AssertionError(name)
    try:
        d=read(HERE/'c-design-v1.json');plan=read(HERE/'c-plan-v1.json');bindings=read(HERE/'c-bindings-v1.json')
        jobs=plan['jobs'];by_id={j['id']:j for j in jobs};groups=Counter(j['group'] for j in jobs)
        expected_groups=dict(assets=1,reference=1,model_gate=1,notebook=1,diagnostic=18,full=6,reconstruction=2,rfid=1,resume=1,CPU_port=1,endpoint=1,human=1)
        check('35 explicit jobs retain unstarted states and external runtime gates',len(by_id)==35 and groups==expected_groups and
            all(j['status']=='not_started' and j['actual_results'] is None for j in jobs) and not bindings['runtime_satisfied'] and
            not bindings['weight_content_obtained'] and bindings['environment_lock'] is None,groups=dict(groups),external_gates=bindings['external_gates'])
        remaining={j['id']:set(j['depends_on']) for j in jobs};order=[]
        assert all(v<=by_id.keys() for v in remaining.values())
        while remaining:
            ready=sorted(k for k,v in remaining.items() if not v)
            if not ready:break
            order+=ready
            for k in ready:del remaining[k]
            for v in remaining.values():v.difference_update(ready)
        check('internal job DAG has no cycle',len(order)==35,topological_order=order)
        actual={(j['steps'],j['cfg'],j['seed']) for j in jobs if j['group']=='diagnostic'}
        full={(j['cfg'],j['seed']) for j in jobs if j['group']=='full'}
        check('complete diagnostic and full-generation grids',actual==set(product([20,50,250],[0,1,3],[11,22])) and full==set(product([1,3],[11,22,33])))
        totals={k:sum(j.get(k,0) for j in jobs) for k in ['generation_slots','reconstruction_slots','decode_examples','branch_example_evals','forward_API_calls']}
        expected=dict(generation_slots=24+18*64+6*50000+2*64+2*4+64,reconstruction_slots=2*200+50000,
            decode_examples=351776,branch_example_evals=24*20*2+64*2*(20+50+250)*5+50000*250*3*3+64*2*50*2+4*2*20*2+64*50*2,
            forward_API_calls=4*20+16*2*3*(20+50+250)+1000*13*250*6+16*50*2+4*2*20+16*50)
        check('independent full output/NFE/class-tail/API budget arithmetic',totals==expected,totals=totals)
        check('human audit retains every planned item and both raters',d['evaluation']['human_review_slots']==6*1000+18*16+24==6312 and
            by_id['C11']['annotations']==2*6312,annotations=12624,people_contacted=False)
        cfg_path=ROOT/'.references/multimodal-latent-image/implementation-v1/ldm/configs/latent-diffusion/cin256-v2.yaml'
        p=yaml.safe_load(cfg_path.read_text(encoding='utf-8'))['model']['params']
        check('adopted config is f4/VQ3/8192/class1001, not f8 or text model',p['channels']==3 and p['image_size']==64 and
            p['first_stage_config']['params']['embed_dim']==3 and p['first_stage_config']['params']['n_embed']==8192 and
            p['cond_stage_config']['params']['n_classes']==1001 and p['cond_stage_config']['params']['embed_dim']==512 and
            p['use_ema'] is False and 'scale_factor' not in p and p['conditioning_key']=='crossattn',config=identity(cfg_path))
        head=d['published_model']['head_observation']
        check('HEAD identity remains separate from an unknown weight digest',head['http_status']==200 and int(head['headers']['Content-Length'])==1827378153 and
            head['body_bytes_read']==0 and d['published_model']['local_weight_sha256'] is None and
            d['published_model']['empty_condition_training_probability'] is None,weight_bytes_advertised=1827378153,weight_bytes_read=0)
        source=ROOT/'.references/multimodal-latent-image/implementation-v1/ldm/ldm/modules/diffusionmodules/util.py'
        ns=dict(torch=torch,np=np)
        loaded.append(extract(source,['make_beta_schedule','make_ddim_timesteps','make_ddim_sampling_parameters'],ns))
        beta=ns['make_beta_schedule']('linear',1000,linear_start=.0015,linear_end=.0195)
        manual=np.array([(math.sqrt(.0015)+(math.sqrt(.0195)-math.sqrt(.0015))*i/999)**2 for i in range(1000)])
        difference=np.abs(beta-manual)
        tolerance=8*np.finfo(np.float64).eps*np.maximum(np.abs(beta),np.abs(manual))
        wrong_linear=np.linspace(.0015,.0195,1000)
        wrong_schedule_rejected=not np.all(np.abs(beta-wrong_linear)<=tolerance)
        check('source schedule bound to actual C values',beta.shape==(1000,) and np.all(beta>0) and np.all(beta<1) and
            np.all(difference<=tolerance) and wrong_schedule_rejected,
            beta0=float(beta[0]),beta_last=float(beta[-1]),maximum_absolute_error=float(difference.max()),
            tolerance='8*float64_epsilon*max(abs(source),abs(independent_formula)) per element',
            wrong_uniform_beta_schedule_rejected=wrong_schedule_rejected,
            correction='v1 used absolute1e-17 and failed at1.0408340855860843e-17; source and experimental protocol unchanged')
        abar=torch.tensor(np.cumprod(1-beta),dtype=torch.float32);tables={}
        for steps in [20,50,250]:
            indices=ns['make_ddim_timesteps']('uniform',steps,1000,verbose=False)
            sigmas,selected,previous=ns['make_ddim_sampling_parameters'](abar,indices,0,verbose=False)
            a=np.asarray(selected);prev=np.asarray(previous);sig=np.asarray(sigmas)
            assert len(indices)==steps and indices[0]==1 and indices[-1]==1001-1000//steps
            assert prev[0]==float(abar[0]) and prev[0]!=1 and np.all(sig==0)
            tables[str(steps)]=dict(indices_ascending=indices.tolist(),first_previous_alpha=float(prev[0]),
                first_previous_is_clean=False,max_model_index=int(indices[-1]),dtype_selected=str(a.dtype),dtype_previous=str(prev.dtype))
        check('original chosen DDIM tables preserve noisy final previous alpha',True,tables=tables)
        class_path=ROOT/'.references/multimodal-latent-image/implementation-v1/ldm/ldm/modules/encoders/modules.py'
        namespace=dict(torch=torch,nn=torch.nn)
        loaded.append(extract(class_path,['ClassEmbedder'],namespace))
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(109003)
            embed=namespace['ClassEmbedder'](embed_dim=512,n_classes=1001,key='class_label')
            with torch.no_grad():
                embed.embedding.weight.zero_()
                for label,value in [(25,.25),(187,.5),(448,.75),(992,1.),(1000,-1.)]:embed.embedding.weight[label].fill_(value)
                values=embed({'class_label':torch.tensor([25,187,448,992,1000],dtype=torch.long)})
            expected_values=torch.tensor([.25,.5,.75,1.,-1.]).reshape(5,1,1).expand(5,1,512)
            check('original ClassEmbedder preserves IDs and null row using manual weights',torch.equal(values,expected_values) and
                sum(v.numel() for v in embed.parameters())==512512,output_shape=list(values.shape),parameters=512512,
                boundary='one manually filled ClassEmbedder, no released weights or full model, no backward')
            rejected=False
            try:embed({'class_label':torch.tensor([1001],dtype=torch.long)})
            except IndexError:rejected=True
            check('original class lookup rejects index1001',rejected)
        func_path=ROOT/'.references/multimodal-latent-image/c-deps-v1/albumentations/albumentations/augmentations/functional.py'
        funcs=['preserve_channel_dim','get_num_channels','_maybe_process_in_chunks','resize','get_center_crop_coords','center_crop','_func_max_size','smallest_max_size','py3round']
        ns=dict(np=np,cv2=cv2,wraps=wraps)
        loaded.append(extract(func_path,funcs,ns))
        yy,xx=np.indices((4,6));fixture=np.stack([xx*40,yy*70,(xx+yy)*20],axis=-1).astype(np.uint8)
        resized=ns['smallest_max_size'](fixture,2,cv2.INTER_LINEAR)
        result=ns['center_crop'](resized,2,2)
        reference=np.array([[[20,35,20],[100,35,60]],[[20,175,60],[100,175,100]]],dtype=np.uint8)
        check('selected old preprocessing functions match an independent bilinear/crop fixture',resized.shape==(2,3,3) and np.array_equal(result,reference),
            input_shape=[4,6,3],resized_shape=list(resized.shape),output=result.tolist(),
            boundary='Albumentations0.4.3 function bodies with current OpenCV4.12; not full historical environment or real-image preprocessing')
        other=ns['smallest_max_size'](ns['center_crop'](fixture,4,4),2,cv2.INTER_LINEAR)
        check('crop-before-resize gives different pixels on the same fixture',not np.array_equal(result,other),alternative=other.tolist())
        round_values=[ns['py3round'](x) for x in [2.5,3.5,4.5]]
        check('old rounding and odd crop offset are explicit',round_values==[2,4,4] and ns['get_center_crop_coords'](2,3,2,2)==(0,0,2,2),
            tie_rounding=round_values,crop_coords=[0,0,2,2])
        disk=dict(raw_float32_50000=50000*3*256*256*4,uint8_50000=50000*3*256*256,features_float32_50000=50000*2048*4,
                  latent_float32_50000=50000*3*64*64*4,measured_peak_memory=None,measured_seconds=None)
        check('full-output disk arithmetic is not a runtime measurement',disk['raw_float32_50000']==39321600000 and disk['uint8_50000']==9830400000,disk=disk)
        dump(out/'schedule.json',dict(beta_float64=beta.tolist(),model_abar_float32=abar.tolist(),tables=tables))
        dump(out/'budget-and-storage.json',dict(totals=totals,storage=disk))
        np.save(out/'preprocess-input.npy',fixture,allow_pickle=False);np.save(out/'preprocess-output.npy',result,allow_pickle=False)
        dump(out/'preprocess-reference.json',dict(reference=reference.tolist(),crop_then_resize=other.tolist(),source_functions=loaded[-1]))
        for p in [HERE/'C_SPEC_V1.md',HERE/'c-design-v1.json',HERE/'c-plan-v1.json',HERE/'c-bindings-v1.json',Path(__file__),FREEZE]:
            shutil.copyfile(p,out/('source-'+p.name))
        report.update(passed=True,jobs_not_started=35,ClassEmbedder_constructed=True,ClassEmbedder_weight_source='manual fixture',
            runtime_satisfied=False,artifacts=[identity(p) for p in sorted(out.iterdir()) if p.is_file()])
    except Exception:
        report['failure']=traceback.format_exc();raise
    finally:
        report['check_count']=len(checks);report['finished_at']=datetime.now(timezone.utc).isoformat();dump(out/'report.json',report)
    print(json.dumps(dict(passed=True,checks=len(checks),jobs_not_started=35,full_model_runs=0,output=str(out))))


if __name__=='__main__':main()
