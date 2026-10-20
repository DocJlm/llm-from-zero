"""Re-derive taught quantities from stored inputs without importing Lab runners.

No Torch, model, training, GPU or original experiment execution. The normal CDF
uses Decimal integration series and bisection, independent of NormalDist/erfc.
"""
import copy
import hashlib
import itertools
import json
import math
import random
import struct
import traceback
from collections import Counter, defaultdict
from decimal import Decimal, localcontext
from fractions import Fraction as F
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/part17-methods-review-v1/numerical-v2'
OUT.mkdir(exist_ok=False)
(OUT/Path(__file__).name).write_bytes(Path(__file__).read_bytes())
inputs={};results={}
def raw(name):
    path=ROOT/name;data=path.read_bytes()
    entry={'path':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
    if name in inputs:assert inputs[name]==entry,'input changed during review'
    inputs[name]=entry
    return data
def read(name):return json.loads(raw(name))
def save():
    (OUT/'progress.json').write_text(json.dumps(results,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def finish(name,data):results[name]=data;save()
def same(a,b,tol=1e-12):assert math.isclose(a,b,rel_tol=tol,abs_tol=tol),(a,b)
def bind(directory,current,report=None):
    assert raw(directory+'/'+Path(current).name)==raw(current),'saved/current source mismatch'
    if report is not None:assert hashlib.sha256(raw(current)).hexdigest()==report

try:
    p='labs/115-research-question/'
    table=read(p+'author-cases-v1.json');report=read(p+'results/reference-v1/summary/report.json')
    bind(p+'results/reference-v1/summary',p+'summarize_v1.py')
    assert raw(p+'results/reference-v1/summary/input.json')==raw(p+'author-cases-v1.json')
    assert report['input_sha256']==inputs[p+'author-cases-v1.json']['sha256']
    rows=table['cases'];values={}
    for condition in ['A','B']:
        successes=sum(row[condition]['success'] is True for row in rows)
        completed=sum(row[condition]['state']=='complete' for row in rows)
        assert F(report['conditions'][condition]['task_success'])==F(successes,len(rows))
        assert F(report['conditions'][condition]['success_given_complete'])==F(successes,completed)
        values[condition]=[int(row[condition]['success'] is True) for row in rows]
    differences=[b-a for a,b in zip(values['A'],values['B'])]
    groups=defaultdict(list)
    for row,d in zip(rows,differences):groups[row['parent_id']].append(d)
    means={g:F(sum(v),len(v)) for g,v in groups.items()}
    assert differences==report['paired_differences']
    assert F(sum(differences),len(rows))==F(report['question_weighted_difference'])==F(3,8)
    assert sum(means.values())/len(means)==F(report['equal_parent_difference'])==F(1,3)
    assert [F(6,8)-F(3,8),F(7,8)-F(3,8)]==[F(3,8),F(1,2)]
    finish('1701',{'questions':len(rows),'difference':'3/8','equal_parent':'1/3','not_run_exercise_bounds':['3/8','1/2'],
                   'method':'independent exact counting of authored table; not a model run'})

    p='labs/116-evidence-reading/'
    data=read(p+'numeric-inputs-v1.json');report=read(p+'results/reference-v1/arithmetic/report.json')
    bind(p+'results/reference-v1/arithmetic',p+'check_arithmetic_v1.py')
    assert raw(p+'results/reference-v1/arithmetic/input.json')==raw(p+'numeric-inputs-v1.json')
    a,b=map(F,[data['throughput']['baseline'],data['throughput']['method']])
    assert F(report['rates']['throughput_relative_increase'])==(b-a)/a==F(106,325)
    assert F(report['rates']['fixed_work_time_relative_reduction'])==1-a/b==F(106,431)
    for key,value in report['table5_second_minus_first_percentage_points'].items():
        assert F(value)==F(data['table5']['second']['scores'][key])-F(data['table5']['first']['scores'][key])
    for source,row in zip(data['formula_cases'],report['formula_cases']):
        p_dim=source['p'];total=F(source['sum_sigma_squared']);d2=p_dim-total
        assert F(row['from_definition'])==total/p_dim==1-d2/p_dim
        assert F(row['printed_expression'])==(1-d2)/p_dim!=total/p_dim
    finish('1702',{'throughput':'106/325','fixed_work_time':'106/431','table_differences_pp':['0','2/5'],
                   'counterexamples':2,'transcription_source_review':'LoRA v2 p4,5,10,23,24 separately read; p10/p24 images viewed'})

    p='labs/117-replication-target/'
    fixture=read(p+'fixture-v1.json');protocol=read(p+'protocol-v1.json');report=read(p+'results/reference-v1/execution/report.json')
    for name in ['replicate_v1.py','oracle_v1.py','fixture-v1.json','protocol-v1.json']:
        bind(p+'results/reference-v1/execution',p+name)
    def product(a,b):return [[sum(x*y for x,y in zip(row,col)) for col in zip(*b)] for row in a]
    x,w,a,b=[[[F(v) for v in row] for row in fixture[key]] for key in ['X','W','A','B']]
    bias=list(map(F,fixture['bias']));scale=F(fixture['alpha'],fixture['rank'])
    delta=[[scale*v for v in row] for row in product(b,a)]
    assert delta==[[F('-0.15'),F('-0.165'),F('0.255')],[F('0.12'),F('0.09'),F('-0.12')]]
    def rounding(value,dtype):
        v=float(value)
        return struct.unpack('f',struct.pack('f',v))[0] if dtype=='float32' else v
    maxima=defaultdict(float);states_checked=0
    for case in report['cases']:
        dtype=case['dtype'];zero=case['zero_b_control'];merge=case['merge_weights'];fan=case['fan_in_fan_out']
        tol=protocol['comparison'][dtype]
        m=[[v+(F(0) if zero else delta[i][j]) for j,v in enumerate(row)] for i,row in enumerate(w)]
        y=[[sum(v*coeff for v,coeff in zip(row,weights))+bias[i] for i,weights in enumerate(m)] for row in x]
        if not zero:assert y[x.index([F('0.3'),F('-0.7'),F('1.1')])]==[F('0.751'),F('-0.229')]
        rounded=[[rounding(v,dtype) for v in row] for row in y]
        for state in case['states']:
            expected_merge=merge and state['operation'].startswith('eval')
            assert state['merged']==expected_merge and state['training']==(not state['operation'].startswith('eval'))
            assert state['stored_weight_shape']==([3,2] if fan else [2,3])
            assert state['rounded_reference']==rounded
            expected_w=m if expected_merge else w
            for category,actual,expected in [('output',state['output'],rounded),('weight',state['logical_weight'],[[rounding(v,dtype) for v in row] for row in expected_w])]:
                assert len(actual)==len(expected) and all(len(c)==len(d) for c,d in zip(actual,expected))
                errors=[]
                for actual_row,expected_row in zip(actual,expected):
                    for u,v in zip(actual_row,expected_row):
                        assert math.isfinite(u) and abs(u-v)<=tol['atol']+tol['rtol']*abs(v)
                        errors.append(abs(u-v))
                same(max(errors),state[category+'_comparison']['max_abs_error'])
                if not zero:maxima[dtype+'_'+category]=max(maxima[dtype+'_'+category],max(errors))
            if state['operation']!='initial_forward':assert state['mode_method_return']=='None'
            states_checked+=1
        for control in case['sensitivity_controls']:
            multiplier=F(1,1)/scale if control['reference_variant']=='missing' else F(2)
            wrong_w=[[v+(F(0) if zero else multiplier*delta[i][j]) for j,v in enumerate(row)] for i,row in enumerate(w)]
            wrong_y=[[rounding(sum(v*coeff for v,coeff in zip(row,weights))+bias[i],dtype) for i,weights in enumerate(wrong_w)] for row in x]
            assert wrong_y==control['rounded_wrong_reference']
            passes=all(abs(u-v)<=tol['atol']+tol['rtol']*abs(v) for ur,vr in zip(case['states'][0]['output'],wrong_y) for u,v in zip(ur,vr))
            assert passes==control['comparison']['passed']==zero
        assert case['requires_grad']=={'weight':False,'bias':True,'lora_A':True,'lora_B':True}
    assert states_checked==45 and len(report['cases'])==9
    finish('1703',{'cases':9,'stored_states_recomputed':states_checked,'maxima':dict(maxima),
                   'sensitivity_pairs':18,'new_upstream_execution':False,'method':'Fraction matrix product; struct dtype rounding; comparison of existing numbers'})

    p='labs/118-controlled-comparisons/'
    data=read(p+'author-table-v1.json');report=read(p+'results/reference-v1/execution/report.json')
    bind(p+'results/reference-v1/execution',p+'compare_v1.py',report['source']['script_sha256'])
    assert report['source']['input_sha256']==inputs[p+'author-table-v1.json']['sha256']
    parents={q['id']:q['parent'] for q in data['questions']};sizes=Counter(parents.values())
    for mode in ['question','parent']:
        weights={q:F(1,len(parents)) if mode=='question' else F(1,len(sizes)*sizes[g]) for q,g in parents.items()}
        cells={str(r['a'])+str(r['b']):sum(weights[q]*value for q,value in r['scores'].items()) for r in data['cells']}
        assert cells=={k:F(v) for k,v in report[mode]['means'].items()}
        y00,y10,y01,y11=[cells[k] for k in ['00','10','01','11']]
        interaction=y11-y01-y10+y00
        assert interaction==F(report[mode]['contrasts']['interaction_difference_of_differences'])
        assert (y11-y01)+(y11-y10)-(y11-y00)==interaction
    rng=random.Random(0);draws=[rng.random() for _ in range(6)];augment=random.Random(1);independent=[augment.random() for _ in range(3)]
    assert report['rng']['shared_two_draws']['augmentation_draws']==draws[2:5]
    assert report['rng']['shared_three_draws']['augmentation_draws']==draws[3:6]
    assert report['rng']['separate_two_draws']['augmentation_draws']==report['rng']['separate_three_draws']['augmentation_draws']==independent
    odds=[F(1,4),F(3,7),F(3,7),F(2,3)]
    assert odds[3]*odds[0]/(odds[1]*odds[2])==F(49,54)
    finish('1704',{'authored_scores':32,'question_interaction':'1/8','parent_interaction':'1/12',
                   'log_odds_interaction':'log(49/54)','rng_streams_checked':4,'new_rng_draws':9,'new_model_runs':0})

    p='labs/119-failure-evidence/'
    data=read(p+'normal-scenarios-v1.json');report=read(p+'results/reference-v1/execution/report.json')
    bind(p+'results/reference-v1/execution',p+'interpret_v1.py',report['sources']['script_sha256'])
    assert report['sources']['input_sha256']==inputs[p+'normal-scenarios-v1.json']['sha256']
    with localcontext() as ctx:
        ctx.prec=110
        pi=Decimal('3.14159265358979323846264338327950288419716939937510582097494459230781640628620899')
        denominator=(2*pi).sqrt()
        def cdf(z):
            term=z;total=term;n=0
            while abs(term)>Decimal('1e-90'):
                term=term*(-z*z/2)*Decimal(2*n+1)/(Decimal(n+1)*Decimal(2*n+3))
                total+=term;n+=1
                assert n<2000
            return Decimal('0.5')+total/denominator
        def quantile(q):
            lo,hi=Decimal(-5),Decimal(5)
            while hi-lo>Decimal('1e-45'):
                mid=(lo+hi)/2
                if cdf(mid)<q:lo=mid
                else:hi=mid
            return (lo+hi)/2
        crit95,crit90=quantile(Decimal('.975')),quantile(Decimal('.95'))
        for item,saved in zip(data['cases'],report['cases']):
            estimate,se=map(lambda x:Decimal(str(x)),[item['estimate'],item['known_se']])
            lo,hi=map(lambda x:Decimal(str(x)),data['equivalence_bounds'])
            ci95=[estimate-crit95*se,estimate+crit95*se];ci90=[estimate-crit90*se,estimate+crit90*se]
            for actual,expected in zip(saved['zero_test']['interval'],ci95):same(actual,float(expected))
            for actual,expected in zip(saved['equivalence_test']['interval'],ci90):same(actual,float(expected))
            probabilities=[2*(1-cdf(abs(estimate/se))),1-cdf((estimate-lo)/se),cdf((estimate-hi)/se)]
            actuals=[saved['zero_test']['p'],saved['equivalence_test']['p_lower'],saved['equivalence_test']['p_upper']]
            for actual,expected in zip(actuals,probabilities):assert math.isclose(actual,float(expected),rel_tol=5e-12,abs_tol=1e-80),(actual,str(expected))
            assert saved['zero_test']['reject']==(ci95[0]>0 or ci95[1]<0)
            assert saved['equivalence_test']['reject_union_null']==(ci90[0]>lo and ci90[1]<hi)
        exact_critical=[str(crit95),str(crit90)]
    archived=read(p+'archived-cases-v1.json');archive_sources=[]
    for case in archived['cases']:
        for evidence in case['evidence']:
            b=raw(evidence['path']);assert len(b)==evidence['bytes'] and hashlib.sha256(b).hexdigest()==evidence['sha256']
            archive_sources.append(evidence['path'])
    stored=read('labs/117-replication-target/results/reference-v1/execution/report.json')
    for observation in archived['cases'][2]['observed']:
        value=stored
        for part in observation['pointer'].strip('/').split('/'):value=value[int(part)] if isinstance(value,list) else value[part]
        assert value['comparison']['passed']==observation['passed'] and value['reference_variant']==observation['reference_variant']
        same(value['comparison']['max_abs_error'],observation['max_abs_error'])
    finish('1705',{'normal_scenarios':5,'intervals':10,'tail_probabilities':15,'critical_decimal':exact_critical,
                   'normal_reference':'110-digit Decimal integral series and bisection, no NormalDist/erfc call',
                   'archived_source_hashes':len(archive_sources),'stored_sensitivity_pointers':4,'old_experiments_executed':False})

    p='labs/120-research-records/'
    data=read(p+'author-resources-v1.json');report=read(p+'results/reference-v2/packet/resource-summary.json')
    bind(p+'results/reference-v2/packet',p+'record_packet_v1.py')
    variants=read(p+'results/explanatory-variants-v1/report.json')
    resource_rows=[]
    for variant in [False,True]:
        rows=copy.deepcopy(data['segments'])
        if variant:
            c=next(r for r in rows if r['attempt']=='C');c.update(status='failed',end=170,last_observed=None)
        observed=[r for r in rows if r['status']!='planned'];seconds=defaultdict(int);seen_seconds=set();length=0
        for row in observed:
            end=row['end'] if row['end'] is not None else row['last_observed']
            seconds[row['device_class']]+=row['devices']*(end-row['start'])
            seen_seconds.update(range(row['start'],end));length+=end-row['start']
        envelope=max(seen_seconds)-min(seen_seconds)+1
        expected=variants['resource_states'][int(variant)]['summary']
        assert {k:v['known_device_seconds'] for k,v in expected['per_device_class'].items()}==dict(seconds)
        assert expected['observed_union']['seconds']==len(seen_seconds) and expected['observed_envelope_seconds']==envelope
        assert expected['sum_segment_observed_seconds']==length
        resource_rows.append({'variant':variant,'device_seconds':dict(seconds),'union':len(seen_seconds),'envelope':envelope,'sum':length})
    anchor=variants['anchor_retained_before_changes'];integrity=[]
    for item in variants['integrity_cases']:
        manifest_raw=raw(item['folder']+'/manifest.json');manifest=json.loads(manifest_raw)
        match=all(hashlib.sha256(raw(item['folder']+'/'+e['path'])).hexdigest()==e['sha256'] and len(raw(item['folder']+'/'+e['path']))==e['bytes'] for e in manifest['files'])
        anchored=match and hashlib.sha256(manifest_raw).hexdigest()==anchor
        assert [x['accepted'] for x in item['outcomes']]==[match,anchored]
        integrity.append({'id':item['id'],'internal':match,'prior_anchor':anchored})
    spec=read(p+'record-spec-v1.json')
    for row in spec['artifacts']:
        b=raw(p+row['path']);assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256']
    archived_result=read(p+'archived-evidence/report.json')
    roles={r['id']:r for r in spec['artifacts']}
    assert archived_result['sources']['input_sha256']==roles['input']['sha256']
    assert archived_result['sources']['script_sha256']==roles['program']['sha256']
    finish('1706',{'resources':resource_rows,'packet_integrity':integrity,'archived_lineage_edges':2,
                   'resource_method':'set of authored unit seconds; no production interval-merging function used',
                   'old_packet_builder_executed':False})
    for name,row in inputs.items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==row['sha256']
    final={'passed':True,'scope':'six methods chapters adopted numeric claims and selected source identities; not new model runs, entire-site acceptance or external independent review',
           'results':results,'inputs':list(inputs.values()),'original_inputs_unchanged':True,
           'model_calls':0,'training_updates':0,'GPU_runs':0,'upstream_executions':0}
    (OUT/'report.json').write_text(json.dumps(final,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({'passed':True,'chapters':len(results),'source_files':len(inputs),'stored_lora_states':45,'new_model_calls':0}))
except Exception:
    (OUT/'failure.txt').write_text(traceback.format_exc(),encoding='utf-8')
    (OUT/'inputs-at-failure.json').write_text(json.dumps(list(inputs.values()),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    raise
