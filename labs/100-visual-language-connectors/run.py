"""Preserve actual Lab100 execution before loading reference answers."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import platform
import sys
import time
import numpy as np
import pipeline

LAB=Path(__file__).resolve().parent
ROOT=LAB.parent.parent


def now():return datetime.now(timezone.utc).isoformat()
def read(path):return json.loads(path.read_text(encoding='utf-8'))
def save(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x',encoding='utf-8',newline='\n') as f:
        f.write(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def identity(path,base=ROOT):
    b=path.read_bytes()
    return dict(path=path.relative_to(base).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def compare(actual,expected):
    failures=[];mismatches=0;fields=0;numeric=0;max_error=0.
    def fail(path,reason):
        nonlocal mismatches
        mismatches+=1
        if len(failures)<20:failures.append(dict(path=path,reason=reason))
    def walk(a,e,path):
        nonlocal fields,numeric,max_error
        fields+=1
        if type(e) is dict:
            if type(a) is not dict:fail(path,'not an object');return
            if set(a)!=set(e):fail(path,'keys differ')
            for k in e.keys() & a.keys():walk(a[k],e[k],path+'/'+k)
        elif type(e) is list:
            if type(a) is not list or len(a)!=len(e):fail(path,'array shape differs');return
            for i,(av,ev) in enumerate(zip(a,e)):walk(av,ev,f'{path}/{i}')
        elif type(e) is float:
            numeric+=1
            if type(a) not in (int,float) or not math.isfinite(a):fail(path,'nonfinite or nonnumeric');return
            err=abs(a-e);max_error=max(max_error,err)
            if err>1e-10+1e-9*abs(e):fail(path,'numeric tolerance')
        elif type(a) is not type(e) or a!=e:fail(path,'discrete value differs')
    walk(actual,expected,'')
    return dict(passed=mismatches==0,fields_checked=fields,numeric_fields_checked=numeric,
                max_absolute_error=max_error,mismatch_count=mismatches,first_mismatches=failures)


def supplementary(traces):
    checks=[]
    def pair(name,ids,fn):
        if not all(cid in traces and traces[cid]['status']=='complete' for cid in ids):
            checks.append(dict(name=name,applicable=False,passed=None));return
        passed=bool(fn(*[traces[cid]['result'] for cid in ids]))
        checks.append(dict(name=name,applicable=True,passed=passed))
    pair('prefix keeps target count and loss',['D01','D02'],lambda a,b:a['target_count']==b['target_count']==2 and abs(a['loss']-b['loss'])<1e-12)
    pair('ITG future text does not change query or first text',['Q03','Q04'],lambda a,b:np.allclose(a['output'][:3],b['output'][:3],atol=1e-12,rtol=0))
    pair('ITM future text can change query',['Q05','Q06'],lambda a,b:not np.allclose(a['output'][0],b['output'][0]))
    pair('ITC query isolated from changed text',['Q01','Q02'],lambda a,b:a['output'][:2]==b['output'][:2])
    pair('resampler latent omission changes result',['R01','R02'],lambda a,b:not np.allclose(a['output'],b['output']))
    pair('resampler visual permutation preserves output',['R05','R06'],lambda a,b:np.allclose(a['output'],b['output'],rtol=1e-10,atol=1e-12))
    pair('zero branch grad coexists with nonzero gate grad',['G01'],lambda a:a['gradients']['theta_cross']==0 and a['gradients']['alpha_cross']!=0)
    pair('two gates have distinct gradients',['G03'],lambda a:a['gradients']['alpha_cross']!=a['gradients']['alpha_ffw'])
    pair('zero error gives zero gradients',['G06'],lambda a:all(v==0 for v in a['gradients'].values()))
    pair('old image changes history not current direct visual',['M01','M02'],lambda a,b:a['direct_values'][4:]==b['direct_values'][4:] and a['history_values'][4]!=b['history_values'][4])
    pair('no image branch exactly zero',['M04'],lambda a:all(v==0 for v in a['direct_values']+a['history_values']))
    pair('right shift is encoder decoder input only',['S01'],lambda a:a['decoder_input_ids']==[0,2,3] and [t['logit_position'] for t in a['targets']]==[0,1])
    pair('unequal rank counts expose wrong mean',['W01'],lambda a:a['global_mean']!=a['naive_nonempty_rank_mean'] and a['ddp_mean_scaled']==a['global_mean'])
    pair('empty rank keeps global token mean',['W01','W02'],lambda a,b:a['global_mean']==b['global_mean'] and b['ddp_mean_scaled']==b['global_mean'])
    return dict(checks=checks,applicable=sum(c['applicable'] for c in checks),
                passed=all(c['passed'] for c in checks if c['applicable']),
                scope='cross-case arithmetic and information-flow relations; no autodiff or real model')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',required=True);parser.add_argument('--case',action='append',dest='ids')
    args=parser.parse_args();requested=Path(args.output);out=(LAB/requested).resolve();base=(LAB/'results').resolve()
    if requested.is_absolute() or not out.is_relative_to(base) or out==base or out.exists():parser.error('output must be a new directory beneath this lab/results')
    cases=read(LAB/'cases.json')['cases'];all_ids=[c['case_id'] for c in cases]
    if args.ids and (len(set(args.ids))!=len(args.ids) or any(cid not in all_ids for cid in args.ids)):parser.error('unknown or duplicate case ID')
    selected=[c for c in cases if not args.ids or c['case_id'] in args.ids]
    freeze=read(LAB/'input-freeze.json');paths={}
    for item in freeze['files']:
        p=(ROOT/item['path']).resolve()
        if not p.is_relative_to(ROOT.resolve()) or identity(p)!=item:raise RuntimeError('frozen identity mismatch: '+item['path'])
        paths[item['path']]=p
    for c in selected:
        p=(LAB/c['input']).resolve()
        if not p.is_relative_to((LAB/'fixtures').resolve()) or p.relative_to(ROOT).as_posix() not in paths:raise RuntimeError('input outside freeze')
    out.mkdir(parents=True,exist_ok=False);start=now();begin=time.perf_counter()
    for rel,p in paths.items():
        target=out/'input-copy'/rel;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(p.read_bytes())
    fp=out/'input-copy'/ (LAB/'input-freeze.json').relative_to(ROOT);fp.write_bytes((LAB/'input-freeze.json').read_bytes())
    for name in ['pipeline.py','run.py']:
        p=out/'source-copy'/(name+'.txt');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((LAB/name).read_bytes())
    traces={}
    for c in selected:
        p=LAB/c['input'];trace=pipeline.execute(p.read_bytes());trace.update(case_id=c['case_id'],input=identity(p))
        traces[c['case_id']]=trace;save(out/f"cases/{c['case_id']}/trace.json",trace)
    completed=now()
    # This is intentionally the first parsing of expected numeric answers.
    expected=read(LAB/'expectations.json');comparisons={}
    for cid,trace in traces.items():
        if cid in expected['rejections']:
            want=expected['rejections'][cid];got={k:trace.get(k) for k in ['status','stage','error']}
            want=dict(want,history=['decode'] if want['stage']=='decode' else ['decode','validate']);got['history']=trace['history']
        else:
            want=dict(status='complete',stage='complete',history=['decode','validate','compute','complete'],result=expected['success'][cid])
            got={k:trace.get(k) for k in want}
        comparisons[cid]=compare(got,want)
    extra=supplementary(traces);save(out/'supplementary.json',extra)
    passed=all(c['passed'] for c in comparisons.values()) and extra['passed']
    report=dict(started_utc=start,computation_finished_before_reference_parse_utc=completed,finished_utc=now(),
                elapsed_seconds=time.perf_counter()-begin,python=platform.python_version(),numpy=np.__version__,
                executable=sys.executable,platform=platform.platform(),full_matrix=len(selected)==len(cases),
                selected_case_ids=[c['case_id'] for c in selected],declared_case_count=len(cases),executed_cases=len(selected),
                completed=sum(t['status']=='complete' for t in traces.values()),rejected=sum(t['status']=='rejected' for t in traces.values()),
                unexpected_errors=sum(t['status']=='error' for t in traces.values()),passed=passed,
                failed_cases=[cid for cid,c in comparisons.items() if not c['passed']],comparisons=comparisons,
                fields_checked=sum(c['fields_checked'] for c in comparisons.values()),
                numeric_fields_checked=sum(c['numeric_fields_checked'] for c in comparisons.values()),
                supplementary_applicable=extra['applicable'],input_freeze=identity(LAB/'input-freeze.json'),
                source=[identity(LAB/n) for n in ['pipeline.py','run.py']],
                scope='NumPy mechanism arithmetic and rejection routes; no autograd, pretrained model, tokenizer, processor, API, GPU or distributed runtime')
    save(out/'report.json',report)
    save(out/'manifest.json',dict(files=[identity(p,out) for p in sorted(out.rglob('*')) if p.is_file()]))
    print(json.dumps({k:report[k] for k in ['full_matrix','executed_cases','completed','rejected','unexpected_errors','passed','failed_cases','fields_checked','numeric_fields_checked','supplementary_applicable']},ensure_ascii=False))
    return 0 if passed else 1


if __name__=='__main__':raise SystemExit(main())
