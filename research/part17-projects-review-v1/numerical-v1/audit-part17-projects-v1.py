"""Cross-chapter arithmetic from retained records; no experiment-module imports."""
import ast
import hashlib
import io
import json
import math
import struct
import traceback
import zipfile
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'research/part17-projects-review-v1/numerical-v1'
OUT.mkdir(exist_ok=False)
(OUT/Path(__file__).name).write_bytes(Path(__file__).read_bytes())
inputs = {}
results = {}
def raw(path):
    b = (ROOT/path).read_bytes()
    record = dict(path=path, bytes=len(b), sha256=hashlib.sha256(b).hexdigest())
    if path in inputs: assert inputs[path] == record
    inputs[path] = record
    return b
def load(path): return json.loads(raw(path))
def lines(path): return [json.loads(s) for s in raw(path).decode().splitlines()]
def close(a,b): assert math.isclose(a,b,rel_tol=1e-12,abs_tol=1e-10),(a,b)
def save(name,obj): (OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')

try:
    # 1707: independently sum stored per-document losses, work and raw byte outputs.
    base='labs/121-small-lm-project/'
    profiles=load(base+'profiles-v1.json')['profiles']
    parameters={}
    for name,p in profiles.items():
        d,n,l=p['width'],p['layers'],p['context']
        parameters[name]=259*d+l*d+n*(12*d*d+13*d)+2*d
        assert p['targets_per_update']==p['world_size']*p['micro_batch_per_rank']*p['accumulation']*l
        assert p['target_presentations']==p['updates']*p['targets_per_update']
    assert parameters=={'cpu_mechanism':34784,'single_gpu_research':4870912,'four_gpu_research':4870912}
    runs=[]
    for name in ['continuous','prefix','resumed','dedup']:
        r=load(base+f'results/cpu-stage-v1/{name}/run.json');runs.append(r)
        assert r['parameters']==parameters['cpu_mechanism']
        assert r['new_updates']==r['completed_updates']-r['start_update']
        assert r['new_target_presentations']==r['new_updates']*128
        for filename,sha in r['identity']['sources'].items():
            assert hashlib.sha256(raw(base+filename)).hexdigest()==sha
        for h in r['history']:
            k=h['update'];lr=.0003*k/2 if k<=2 else .00003+(.0003-.00003)/2*(1+math.cos(math.pi*(k-2)/10))
            close(h['lr'],lr)
    assert sum(r['new_updates'] for r in runs)==36
    audit=load(base+'results/cpu-stage-v1/audit/audit.json')
    bpb={}
    for condition,roles in audit['scores'].items():
        for role,s in roles.items():
            docs=s['documents'];count=sum(x['bytes'] for x in docs);nll=math.fsum(x['byte_nll'] for x in docs)
            assert count==s['bytes'];close(nll,s['byte_nll']);close(nll/count/math.log(2),s['byte_bpb'])
            assert sum(x['eos'] for x in docs)==s['eos']==4
            close(math.fsum(x['eos_nll'] for x in docs)/4,s['eos_mean_nll'])
            bpb[condition+'-'+role]=nll/count/math.log(2)
    for role,s in audit['baselines'].items():
        close(s['uniform259']['byte_bpb'],math.log2(259))
        assert sum(s['estimator']['counts'])+259==s['estimator']['denominator']==3102
    bad_utf8=0
    for condition in ['retain','dedup']:
        for prompt in ['empty','tea','rain','long-note']:
            r=load(base+f'results/generation-v1/{condition}/{prompt}.json')
            b=raw(base+f'results/generation-v1/{condition}/{prompt}.bin')
            assert bytes(r['sampled_ids'])==bytes.fromhex(r['raw_hex'])==b
            assert len(b)==r['generated_byte_count']==32 and r['stop_reason']=='step_budget'
            try: b.decode('utf-8')
            except UnicodeDecodeError as e:
                assert r['utf8']['valid_utf8'] is False
                assert dict(start=e.start,end=e.end,reason=e.reason)==r['utf8']['decode_error'];bad_utf8+=1
    assert bad_utf8==8
    results['1707']=dict(parameters=parameters,new_updates_from_retained_runs=36,bpb=bpb,raw_outputs_checked=8,
        invalid_utf8=bad_utf8,weights_loaded=False,scope='arithmetic of retained losses/work and byte decoding, not new forward or restoration')

    # 1708: 35 groups, 1120 retained examples. Scores are recounted, not semantically regraded.
    base='labs/122-capability-project/results/generation-stage-v1/scored/'
    report=load(base+'report.json');correct={};total=steps=examples=0;nll_table={}
    for model,roles in report['results'].items():
        correct[model]={};nll_table[model]={}
        for role,values in roles.items():
            rows=lines(base+model+'/'+role+'.jsonl');g=values['generation'];t=values['teacher_forced']
            assert len(rows)==g['attempts'];counts=Counter(r['score']['outcome'] for r in rows)
            assert all(counts[k]==v for k,v in g['counts'].items())
            assert sum(counts.values())==len(rows)
            close(g['accuracy'],counts['correct']/len(rows))
            for r in rows:
                assert r['generated_steps']==len(r['sampled_ids'])
                assert r['score']['correct']==(r['score']['outcome']=='correct')
            total+=len(rows);steps+=sum(r['generated_steps'] for r in rows)
            correct[model][role]={r['id']:r for r in rows}
            erows=t['examples'];assert {r['id'] for r in erows}=={r['id'] for r in rows}
            c=sum(r['content_targets'] for r in erows);e=sum(r['eos_targets'] for r in erows)
            cn=math.fsum(r['content_nll_sum'] for r in erows);en=math.fsum(r['eos_nll_sum'] for r in erows)
            assert (c,e)==(t['content_targets'],t['eos_targets'])
            close(cn,t['content_nll_sum']);close(en,t['eos_nll_sum'])
            close(cn/c,t['content_mean_nll']);close(en/e,t['eos_mean_nll']);close((cn+en)/(c+e),t['mean_nll'])
            nll_table[model][role]=cn/c;examples+=len(erows)
            if 'train' not in role:assert counts['correct']==0
    assert total==report['attempts']==1120 and steps==report['greedy_generated_steps']==50565 and examples==1120
    paired=0
    for model,roles in report['old_task_retention'].items():
        for role,tasks in roles.items():
            for task,stored in tasks.items():
                before=correct['base'][role];after=correct[model][role]
                ids=[i for i,r in before.items() if r['task']==task]
                c=Counter((before[i]['score']['correct'],after[i]['score']['correct']) for i in ids)
                values=dict(kept=c[True,True],lost=c[True,False],gained=c[False,True],neither=c[False,False])
                for key,v in values.items():assert stored[key]==v
                assert stored['n']==len(ids) and stored['base_correct']==values['kept']+values['lost']
                if stored['base_correct']==0:assert stored['retained_among_base_correct'] is None
                else:close(stored['retained_among_base_correct'],values['kept']/stored['base_correct'])
                paired+=1
    a=28*8*((1024+2048)+2*(1024+1024)+(2048+1024)+3*(1024+3072))
    assert a==5046272
    assert 259*32+512*32+2*(12*32**2+13*32)+2*32==50144
    assert 12*596049920*6*3==128746782720
    results['1708']=dict(groups=35,retained_generations_recounted=total,retained_teacher_forced_examples=examples,
        stored_generated_steps=steps,paired_groups=paired,content_nll_table=nll_table,adapter_parameters=a,
        scope='per-row stored scores and NLL totals reaggregated; not a new scorer, tokenizer, model or GPU run')

    # 1709 and 1710: exact set denominators and actual saved tensor dimensions.
    base='labs/123-assistant-research/'
    rows=lines(base+'results/evidence-measurement-v1/per-question.jsonl')
    summary=load(base+'results/evidence-measurement-v1/summary.json')
    assert len(rows)==48 and summary['model_results'] is None
    metric={}
    for s in summary['metrics']:
        subset=[r for r in rows if r['policy']==s['policy'] and (s['split']=='all' or r['split']==s['split'])]
        valid=[r for r in subset if r['answerable']]
        covered=[len(set(r['required_ids'])&set(r['retained_ids'])) for r in valid]
        required=[len(set(r['required_ids'])) for r in valid]
        assert all(n>0 for n in required)
        full=sum(a==b for a,b in zip(covered,required));macro=sum((F(a,b) for a,b in zip(covered,required)),F())/len(valid)
        assert (len(valid),full,sum(covered),sum(required))==(s['answerable'],s['all_required_count'],s['covered_paragraphs'],s['required_paragraphs'])
        close(float(macro),s['coverage_macro'])
        metric[s['split']+'-'+s['policy']]=dict(n=len(valid),complete=full,covered=sum(covered),required=sum(required),macro=str(macro))
    proc=load(base+'results/processor-v1/report.json');totals=Counter();lengths={};array_count=0
    for r in proc['records']:
        path=base+'results/processor-v1/'+r['path']
        detail=load(path+'/report.json');z=zipfile.ZipFile(io.BytesIO(raw(path+'/inputs.npz')))
        for name,info in detail['input_arrays'].items():
            b=z.read(name+'.npy');assert b[:6]==b'\x93NUMPY'
            width=2 if b[6]==1 else 4
            size=int.from_bytes(b[8:8+width],'little');header=ast.literal_eval(b[8+width:8+width+size].decode('latin1'))
            assert list(header['shape'])==info['shape'] and not header['fortran_order']
            assert hashlib.sha256(b[8+width+size:]).hexdigest()==info['sha256'];array_count+=1
        n=detail['input_arrays']['input_ids']['shape'][1]
        assert n==detail['input_tokens']==r['input_tokens']
        if r['family']=='main_text':
            totals[r['policy']]+=n;lengths[r['question_id'],r['policy']]=n
    assert dict(totals)=={'atomic':17851,'adjacent':18692}
    diffs=[lengths[q,'adjacent']-lengths[q,'atomic'] for q,p in lengths if p=='atomic']
    assert (sum(d>0 for d in diffs),sum(d<0 for d in diffs),max(lengths.values()))==(10,14,878)
    resource=load(base+'results/resource-design-v2/report.json')
    tensors=load(base+'results/resource-design-v2/parameters.json')['parameters']
    assert len({t['name'] for t in tensors})==len(tensors)==729
    assert all(math.prod(t['shape'])==t['numel'] for t in tensors)
    params=sum(math.prod(t['shape']) for t in tensors);assert params==resource['parameter_count']==2208985600
    for c in resource['cases']:
        b=4 if c['dtype']=='float32' else 2
        assert c['parameter_storage_bytes']==params*b
        assert c['kv_cache_element_bytes']==2*28*c['sequence_positions']*2*128*b*c['batch']*c['beams']
    plan=load(base+'research-plan-v4/plan.json');jobs=plan['jobs']
    assert len({r['job_id'] for r in jobs})==len(jobs)==936
    counts=Counter(r['role'] for r in jobs);assert counts['warmup']==36
    assert sum(v for k,v in counts.items() if k!='warmup')==900
    results['1709']=dict(set_metrics=metric,processor_records=len(proc['records']),saved_arrays_hashed=array_count,
        text_tokens=dict(totals),token_deltas_positive=10,token_deltas_negative=14,unique_parameter_shapes=729,
        parameter_elements=params,planned_jobs=936,planned_role_counts=dict(counts),actual_model_calls=0,
        scope='saved NPZ headers/data hashes, shape multiplication, plan rows and set arithmetic; no new processor, meta construction or model execution')
    base='labs/124-research-reporting/'
    lock=load(base+'source-lock-v1.json')
    for r in lock['files']:
        b=raw(base+r['path']);assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256']
        assert b==raw(r['original'])
    report=load(base+'results/mechanical-v1/report.json');facts=report['facts']
    close(facts['all_evidence_pp']['value'],float(100*F(2,18)))
    close(facts['confirmation_evidence_pp']['value'],float(100*F(2,12)))
    close(facts['base_nll']['value'],nll_table['base']['cpu-new-validation'])
    close(facts['full_nll']['value'],nll_table['full-17081']['cpu-new-validation'])
    close(facts['fp32_bytes']['value'],params*4)
    assert facts['conditional_retention']['value'] is None and facts['model_results']['value'] is None
    statuses=Counter(r['numeric_status'] for r in report['claims'])
    assert statuses=={'matched':10,'mismatch':2,'not_checked':1}
    assert all(r['semantic_status']=='not_evaluated' for r in report['claims'])
    results['1710']=dict(frozen_sources_match_originals=9,numeric_status_counts=dict(statuses),
        arithmetic_cross_project_facts_matched=True,semantic_evaluation=False)
    for path,entry in inputs.items():
        b=(ROOT/path).read_bytes();assert len(b)==entry['bytes'] and hashlib.sha256(b).hexdigest()==entry['sha256']
    save('report.json',dict(passed=True,results=results,inputs=list(inputs.values()),original_inputs_unchanged=True,
        model_calls=0,training_updates=0,new_tokenizer_calls=0,new_external_review=False))
    print(json.dumps(dict(passed=True,source_files=len(inputs),chapters=list(results),new_model_calls=0)))
except Exception:
    save('failure.json',dict(traceback=traceback.format_exc(),completed=results,inputs=list(inputs.values())))
    raise
