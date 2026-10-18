"""Finite C checks with synthetic controls; never load Janus weights."""
from pathlib import Path
import argparse
import copy
import hashlib
import json
import subprocess
import sys
import traceback
import numpy as np
from PIL import Image
import torch
import c_plan_eval_v1 as p
import c_runtime_v1 as runtime
import data_eval_v1 as material

ROOT=p.HERE.parents[1]
SOURCE=ROOT/'.references/multimodal-unified/janus-c-runtime-v1'
ASSETS=ROOT/'.references/multimodal-unified/janus-original-assets/2cf2f4092e27d56c18860bb21ff910fb54cd77cb'


def run(plan,output):
    output.mkdir(parents=True,exist_ok=False);results=[]
    jobs=p.load_plan(plan)
    def record(name,function):
        try:results.append({'name':name,'passed':True,'observed':function()})
        except Exception:results.append({'name':name,'passed':False,'error':traceback.format_exc()})

    def assets():
        audited=runtime.audit_assets(SOURCE,ASSETS,False)
        assert not audited['local_weight_verified']
        r=runtime.release()
        old=json.loads((ROOT/'research/manifests/multimodal-unified-janus-code-v1.json').read_text(encoding='utf-8'))
        expected={Path(x['path']).relative_to(ROOT/'.references/multimodal-unified/janus-original-code').as_posix():x['sha256']
                  for x in []}  # Fill below with paths relative to the repository root.
        for x in old['files']:
            key=Path(x['path']).relative_to('.references/multimodal-unified/janus-original-code').as_posix()
            expected[key]=x['sha256']
        for x in r['source_files']:
            if x['file'] in expected:assert x['sha256']==expected[x['file']]
        ledger=material.read_lines(ROOT/'research/reading/multimodal-unified-janus-assets-v1.jsonl')
        for x in r['asset_files']:
            prior=next(e for e in ledger if e['revision']==r['model_revision'] and e['file']==x['file'])
            assert x['sha256']==prior['sha256']
        try:runtime.audit_assets(SOURCE,ASSETS,True)
        except FileNotFoundError as error:assert 'model.safetensors' in str(error)
        else:raise AssertionError('missing weights accepted')
        fake={'file':'config.json','bytes':(ASSETS/'config.json').stat().st_size,'sha256':'0'*64}
        try:runtime.verify_file(ASSETS,fake)
        except ValueError:pass
        else:raise AssertionError('bad asset SHA accepted')
        assert 'janus' not in sys.modules
        return {**audited,'matches_prior_fixed_manifests':True,'missing_weight_rejected':True,'bad_SHA_rejected':True,'Janus_imported':False}

    def images():
        entries=json.loads((plan/'inputs.json').read_text(encoding='utf-8'))
        scenes,_=material.load_data(p.HERE/'results/data-v1')
        count=0
        for key,entry in entries.items():
            original=np.asarray(material.render(scenes[key]),dtype=np.uint8)
            expected=np.repeat(np.repeat(original,24,axis=0),24,axis=1)
            with Image.open(plan/entry['file']) as im:actual=np.array(im)
            assert np.array_equal(expected,actual)
            assert np.array_equal(p.thumbnail(actual),original)
            assert p.pixel_sha(actual)==entry['native_pixel_sha256']
            count+=1
        assert count==98
        return {'PNG_readbacks':count,'independent_integer_repeat_match':True,'16_probe_roundtrip':True}

    def plan_contract():
        main=[j for j in jobs if j['stage']=='main'];pre=[j for j in jobs if j['stage']=='preflight']
        assert len(main)==1440 and len(pre)==6 and len({j['job_id'] for j in jobs})==1446
        assert all(j['status']=='not_started' and j['result'] is None for j in jobs)
        expected={'Q':1152,'G':192,'codec_R':96}
        assert {task:sum(j['task']==task for j in main) for task in expected}==expected
        pairs={}
        for j in main:
            if j['task']=='Q':pairs.setdefault(j['pair_id'],{})[j['condition']]=j
        for pair in pairs.values():
            a,c=pair['full'],pair['swap_color']
            assert a['input']['native_pixel_sha256']!=c['input']['native_pixel_sha256']
            assert a['prompt']==c['prompt']
            if a['attribute']=='color':assert a['expected_answer']!=c['expected_answer']
            else:assert a['expected_answer']==c['expected_answer']
        for world in [1,2,4,7]:
            parts=[[j['job_id'] for i,j in enumerate(main) if i%world==rank] for rank in range(world)]
            union=[key for part in parts for key in part]
            assert len(union)==len(set(union))==1440
        g=[j for j in main if j['task']=='G']
        for a in g:
            other=next(j for j in g if j['condition']==a['condition'] and j['seed']==a['seed'] and j['cfg']!=a['cfg'])
            assert a['rng_seed']==other['rng_seed']
        return {'main':expected,'preflight':6,'Q_pairs':len(pairs),'worker_counts_checked':[1,2,4,7],'CFG_common_RNG':True,'model_jobs_executed':0}

    def parsing():
        accepted=[(' RED. ','color','red'),('top-left','position','top_left'),(' bottom right! ','position','bottom_right'),('checker','pattern','checker')]
        for raw,attribute,target in accepted:assert p.parse_answer(raw,attribute)==target
        rejected=['not red','The square is red.','red or green','red blue','unknown']
        assert all(p.parse_answer(x,'color') is None for x in rejected)
        return {'accepted':len(accepted),'rejected':len(rejected),'keyword_contains_not_used':True}

    def sampler():
        cond=torch.tensor([[1.,0.,-1.]])
        uncond=torch.tensor([[-1.,.5,0.]])
        assert torch.allclose(runtime.guided_probabilities(cond,uncond,1,1),cond.softmax(-1))
        assert torch.allclose(runtime.guided_probabilities(cond,uncond,0,1),uncond.softmax(-1))
        for temperature in [0,-1]:
            try:runtime.guided_probabilities(cond,uncond,1,temperature)
            except ValueError:pass
            else:raise AssertionError('bad temperature accepted')
        def trial():
            traces=[]
            def predict(inputs,past):
                if past is None:assert inputs.shape==(2,4,2)
                else:
                    assert inputs.shape==(2,1,2) and torch.equal(inputs[0],inputs[1])
                traces.append({'previous_cache':past,'shape':list(inputs.shape)})
                return torch.cat([cond,uncond],0),len(traces)
            def embed(ids):
                assert ids[0]==ids[1]
                return torch.tensor([[value,value+.25] for value in ids],dtype=torch.float32)
            codes=runtime.autoregressive_codes(predict,embed,torch.zeros(2,4,2),71,count=3)
            return codes,traces
        a,ta=trial();c,tc=trial();assert a==c and ta==tc
        assert [t['previous_cache'] for t in ta]==[None,1,2]
        return {'synthetic_steps_per_trial':3,'identical_seed_codes':a,'two_branch_history_shared':True,'real_Janus_calls':0}

    def scoring():
        scene=dict(family=10,color='red',brightness='bright',position='top_left',pattern='solid')
        condition={k:scene[k] for k in ['color','position','pattern']}
        upper=p.native(material.render(scene))
        artifact=upper.copy();artifact[0,0]=[200,40,40]
        assert p.structure(upper,condition)['geometry_match']
        assert not p.structure(artifact,condition)['geometry_match']
        assert np.array_equal(p.thumbnail(artifact),p.thumbnail(upper))
        assert material.parse_square(p.thumbnail(artifact).tolist())['valid']
        wrong=p.native(material.render({**scene,'color':'blue'}))
        assert material.parse_square(p.thumbnail(wrong).tolist())['color']=='blue'
        raw=np.zeros((3,384,384),dtype=np.float32)
        image,fraction=runtime.convert_decoded(raw)
        assert np.all(image==127) and fraction==0  # upstream-style truncation, not round to 128
        controls=output/'synthetic-controls';controls.mkdir();rows=[]
        pre=[j for j in jobs if j['stage']=='preflight']
        for j in pre:
            row={'job_id':j['job_id'],'status':'ok','synthetic_control':True}
            if j['task']=='Q':row['raw_answer']=j['expected_answer']
            else:
                if j['task']=='codec_R':
                    with Image.open(plan/j['input']['file']) as im:a=np.array(im)
                else:
                    s=dict(family=8,brightness='bright',**j['condition']);a=p.native(material.render(s))
                name=hashlib.sha256(j['job_id'].encode()).hexdigest()+'.png'
                Image.fromarray(a).save(controls/name)
                row.update(image_file=name,image_file_sha256=p.digest(controls/name),native_pixel_sha256=p.pixel_sha(a))
            rows.append(row)
        material.dump_lines(controls/'records.jsonl',rows)
        report=p.evaluate(plan,[controls],'preflight')
        assert report['records_received']==6
        assert all(x['correct'] for x in report['rows'] if x['task']=='Q')
        assert all(x['thumbnail_condition_match'] and x['native']['geometry_match'] for x in report['rows'] if x['task']=='G')
        assert next(x for x in report['rows'] if x['task']=='codec_R')['native_mse_RGB']==0
        material.dump(output/'synthetic-controls-evaluation.json',report)
        missing=output/'missing-control';missing.mkdir();material.dump_lines(missing/'records.jsonl',rows[:1])
        incomplete=p.evaluate(plan,[missing],'preflight');assert incomplete['expected_requests']==6 and incomplete['records_received']==1
        duplicate=output/'duplicate-control';duplicate.mkdir();material.dump_lines(duplicate/'records.jsonl',[rows[0],rows[0]])
        try:p.evaluate(plan,[duplicate],'preflight')
        except ValueError:pass
        else:raise AssertionError('duplicate accepted')
        return {'native_artifact_lost_by_thumbnail_demonstrated':True,'synthetic_preflight_controls':6,
                'decode_zero_truncates_to':127,'missing_denominator_kept':6,'duplicate_rejected':True,'model_outputs':False}

    def gate():
        args=[sys.executable,'-X','utf8',str(p.HERE/'c_runtime_v1.py'),'audit','--source-dir',str(SOURCE),'--model-dir',str(ASSETS)]
        meta=subprocess.run([*args,'--metadata-only','--output',str(output/'metadata-audit')],capture_output=True,text=True,encoding='utf-8')
        (output/'metadata-audit.log').write_text(meta.stdout+meta.stderr,encoding='utf-8');assert meta.returncode==0,meta.stderr
        checked=json.loads((output/'metadata-audit/audit.json').read_text(encoding='utf-8'))
        assert not checked['complete_model_ready'] and not checked['local_weight_verified']
        full=subprocess.run([*args,'--output',str(output/'missing-weight-audit')],capture_output=True,text=True,encoding='utf-8')
        (output/'missing-weight-audit.log').write_text(full.stdout+full.stderr,encoding='utf-8')
        assert full.returncode!=0 and 'model.safetensors' in full.stderr
        assert 'janus' not in sys.modules
        return {'metadata_only_CLI_exit':0,'missing_weight_CLI_exit':full.returncode,'complete_model_ready':False,
                'candidate_environment_installed':False,'model_loads':0}

    for name,fn in [('C01_assets',assets),('C02_images',images),('C03_plan',plan_contract),('C04_parser',parsing),
                    ('C05_sampler',sampler),('C06_scoring',scoring),('C07_gate',gate)]:record(name,fn)
    report={'passed':all(x['passed'] for x in results),'groups':results,'scope':'finite metadata, synthetic images/logits and missing-asset gates',
            'source_identities':[material.identity(path) for path in [__file__,p.__file__,runtime.__file__,p.RELEASE,p.HERE/'C_EXPERIMENT_DESIGN_V1.md',
                               p.HERE/'c-environment-candidate-v1.txt',plan/'manifest.json']],
            'pretrained_model_runs':0,'weights_downloaded':0,'optimizer_calls':0,'GPU_used':False}
    material.dump(output/'report.json',report);print(json.dumps(report,ensure_ascii=False,indent=2))
    return report['passed']


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--plan',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();raise SystemExit(0 if run(args.plan,args.output) else 1)
