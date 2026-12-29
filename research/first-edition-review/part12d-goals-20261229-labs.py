"""Follow real BMM parent chains and recover time summaries from all archived samples."""
from contextlib import chdir,redirect_stdout
from fractions import Fraction as F
from io import StringIO
from pathlib import Path
from statistics import median,quantiles
import ast
import json
import math
import re
import sys
from part11_proof import ROOT,digest,read,save,sha,git
from part12_bundle import PIN,unpack,record,lab

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/12-training-systems/training-profiling.md'
TABLE=ROOT/'docs/.vitepress/theme/data/lab67-bmm.json'
RATES=ROOT/'docs/.vitepress/theme/data/training-rates.json'
ARCHIVES='research/first-edition-review/part12-archives.json'
FIGURE=ROOT/'docs/public/images/training-systems/profiler-t4-intervals.svg'


def near(x,y):
    assert math.isclose(x,y,rel_tol=1e-12,abs_tol=1e-7),(x,y)


def follow(label,shape):
    events=shape['diagnostic']['events']
    names=['update','zero_grad','forward','loss','backward','optimizer']
    assert all(i==r['index'] for i,r in enumerate(events))
    parents=[r for r in events if r['key']=='update']
    assert len(parents)==1 and parents[0]['index']==1
    root=parents[0]
    assert [events[i]['key'] for i in root['cpu_child_indices']]==names[1:]
    stages=[]
    for idx in [1,*root['cpu_child_indices']]:
        parent=events[idx]
        start=parent['start_us']
        cost=0
        for i in parent['cpu_child_indices']:
            child=events[i]
            assert child['cpu_parent_index']==idx and not child['is_async']
            assert parent['thread']==child['thread'] and parent['node_id']==child['node_id']
            assert start<=child['start_us']<=child['end_us']<=parent['end_us']
            cost+=child['end_us']-child['start_us']
            start=child['end_us']
        total=parent['end_us']-parent['start_us']
        near(total,parent['cpu_time_total_us'])
        near(total-cost,parent['self_cpu_time_total_us'])
        stages.append([idx,round(total,3),round(total-cost,3)])
    if label=='T4':
        assert stages==[[1,4597.704,67.015],[2,85.919,19.805],[4,1169.355,348.072],
                        [417,185.341,61.211],[486,1960.728,480.509],[1340,1129.346,19.904]]
    rows=[]
    for src in events:
        if src['key']!='aten::bmm':continue
        path=[]
        x=src
        while True:
            assert x['device_type']=='CPU' and not x['is_async'] and x['count']==1
            assert x['index'] not in [i for i,_ in path]
            path.append([x['index'],x['key']])
            if x['index']==1:break
            parent=events[x['cpu_parent_index']]
            assert parent['thread']==x['thread'] and parent['node_id']==x['node_id']
            assert parent['start_us']<=x['start_us']<=x['end_us']<=parent['end_us']
            assert x['index'] in parent['cpu_child_indices']
            x=parent
        left,right=src['input_shapes']
        rows.append(dict(id=src['index'],stage=path[-2][1],path=path,left=left,right=right,
                         us=f"{src['cpu_time_total_us']:.3f}"))
    assert len(rows)==12 and sum(r['stage']=='forward' for r in rows)==4
    assert sum(r['stage']=='backward' for r in rows)==8
    groups=[]
    for agg in shape['diagnostic']['aggregates']:
        if agg['key']!='aten::bmm':continue
        matching=[r for r in rows if [r['left'],r['right']]==agg['input_shapes']]
        values=[events[row['id']]['cpu_time_total_us'] for row in matching]
        near(sum(values),agg['cpu_time_total_us'])
        near(sum(values)/len(values),agg['cpu_time_avg_us'])
        assert len(values)==agg['count']
        groups.append([agg['input_shapes'],len(values),sum(row['stage']=='forward' for row in matching)])
    assert sorted(g[1] for g in groups)==([12] if label=='T4' else [2,4,6])
    if label=='T8':
        assert [x for x in groups if x[1]==6]==[[[[4,8,8],[4,8,4]],6,2]]
    else:near(sum(float(r['us']) for r in rows),39.008)
    return rows,stages,groups


def examples(report):
    page=(ROOT/PAGE).read_text('utf8')
    code=re.findall(r'^(`{3}|~{3})python\n(.*?)^\1$',page,re.S|re.M)
    assert len(code)==4
    checks=[]
    for index,(_,src) in enumerate(code):
        env={}
        out=StringIO()
        if index==1:
            ast.parse(src)
            checks.append(dict(sha256=sha(src.encode()),illustrative=True))
            continue
        with redirect_stdout(out):exec(compile(src,PAGE,'exec'),env)
        lines=out.getvalue().splitlines()
        if index==0:
            assert lines==['256','1024']
            changed=StringIO()
            with redirect_stdout(changed):exec(src.replace('rounds = 4','rounds = 1'),{})
            assert changed.getvalue().splitlines()==['256','256']
        if index==2:
            assert env['report']==report and len(lines)==8 and '1.9394' in lines[0]
        if index==3:
            assert env['again']==read(RATES)['replay'] and len(lines)==6
        checks.append(dict(sha256=sha(src.encode()),output=lines if index!=2 else [lines[0],lines[4]]))
    return checks


def speeds(report):
    both=read(RATES)
    other=json.loads(git(PIN,ARCHIVES))['checks']['67']['shapes']
    results={}
    for mode,data in both.items():
        rows=[]
        for label in ('T4','T8'):
            original=report['shapes'][label]
            times=data[label]
            assert times==(original if mode=='reference' else other[label])['samples_ns']
            assert len(times)==10
            q=original['targets_per_update']
            total=sum(times)
            speed=10**9*len(times)/total
            if mode=='reference':
                stats=original['summary']
                low,middle,high=quantiles(times,n=4,method='inclusive')
                near(high-low,stats['iqr_ns'])
                near(middle,stats['median_ns'])
                near(q*speed,stats['combined_targets_per_second'])
                near(median(q*10**9/n for n in times),stats['median_step_targets_per_second'])
            rows.append([f'{total/1e6:.4f}',f'{speed:.2f}',f'{q*speed:.2f}',*[f'{t/1e6:.4f}' for t in times]])
        results[mode]=rows
    assert [x[0] for x in results['replay']]==['28.8226','34.0416']
    return results


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    info,reference=record(67)
    with unpack(67) as (top,_,_),chdir(top):
        base=top/lab(67)/'results/trace-recovery-v1'
        recovered=read(base/'report.json')
        assert recovered['status']=='complete' and reference['status']=='failed'
        assert recovered['cumulative_counts']['updates']==34 and recovered['cumulative_counts']['targets']==408
        cases={}
        table={}
        for shape,run in recovered['shapes'].items():
            table[shape],stages,groups=follow(shape,run)
            cases[shape]=dict(stages=stages,groups=groups,calls=table[shape])
        snippets=examples(reference)
    if '--export' in sys.argv and not TABLE.exists():
        with TABLE.open('x',encoding='utf8',newline='\n') as out:
            out.write('{\n'+',\n'.join('  "'+k+'": [\n    '+',\n    '.join(json.dumps(r) for r in v)+'\n  ]' for k,v in table.items())+'\n}\n')
    assert read(TABLE)==table
    assert quantiles([8,9,10,10,13,40],n=4,method='inclusive')==[9.25,10,12.25]
    assert F(1,1)/(F(4,5)+F(1,20))==F(20,17)
    save(SELF,dict(**info,pages={PAGE:digest(ROOT/PAGE)},figure=digest(FIGURE),table=digest(TABLE),
                   listings=snippets,cases=cases,scores=speeds(reference),archives=digest(ROOT/ARCHIVES)))
