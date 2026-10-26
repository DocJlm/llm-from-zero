from pathlib import Path
from collections import Counter,defaultdict
from copy import deepcopy
import hashlib,json,sys,time
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/159-belief-query'
sys.path.insert(0,str(L))
from common import (canonical,digest,read_rows,write_rows,write_json,unique_rows,validate_world,family_hash,
                    file_info,TOKENS,TOKEN_ID,public_hash,world_hash)
from strategies import minimax
from independent_score import evaluate,compatible_worlds,label,support,score_one
from environment import run_reference

started=time.perf_counter();data=L/'data-v1';manifest=json.loads((data/'manifest.json').read_bytes())
for f in manifest['files']:assert file_info(data/f['path'])=={k:f[k]for k in ['bytes','sha256']}
full_inputs=[];full_worlds=[];diag_inputs=[];diag_worlds=[];seen=set();split_map={};strata={};depths=[]
for split,stats in manifest['split_counts'].items():
    ins=read_rows(data/'full'/split/'inputs.jsonl');worlds=read_rows(data/'full'/split/'worlds.jsonl');groups=read_rows(data/'full'/split/'groups.jsonl')
    im=unique_rows(ins);wm=unique_rows(worlds);gm=unique_rows(groups);assert set(im)==set(wm)==set(gm)
    local=Counter();labels=Counter();ncounts=Counter();ambiguous=Counter();depth_count=Counter()
    for row in ins:
        id=row['id'];world=wm[id];group=gm[id];validate_world(row,world)
        family=family_hash(row);assert family==group['family_hash'] and family not in seen;seen.add(family)
        values=compatible_worlds(row);initial=support(row,values);truth=label(row,world['values'])
        assert initial==group['initial_support']and truth==group['truth']
        n=len(row['boxes']);wide=sum(b['interval']==[0,2]for b in row['boxes'])
        if split=='length_ood':assert n==6
        elif split=='combination_ood':assert 3<=n<=5 and wide>=3
        else:
            assert 3<=n<=5 and wide<3
            bucket=int.from_bytes(bytes.fromhex(family)[:4],'big')%10
            assert split==(['train']*8+['validation','test'])[bucket]
        mdepth=minimax(tuple(tuple(b['interval'])for b in row['boxes']),tuple(b['marked']for b in row['boxes']),row['total_limit'],row['marked_minimum'])[0]
        assert (mdepth==0)==(initial!='UNRESOLVED')
        local[('mixed_'if initial=='UNRESOLVED'else'resolved_')+str(truth).lower()]+=1
        labels[str(truth)]+=1;ncounts[str(n)]+=1;ambiguous[str(group['ambiguous_boxes'])]+=1;depth_count[str(mdepth)]+=1
        split_map[id]=split;depths.append({'id':id,'split':split,'analytic_worst_query_depth':mdepth,'independent_initial_support':initial})
    assert dict(local)==stats['categories']and len(ins)==stats['count']
    di=read_rows(data/'diagnostic'/split/'inputs.jsonl');dw=read_rows(data/'diagnostic'/split/'worlds.jsonl');dg=read_rows(data/'diagnostic'/split/'groups.jsonl')
    assert len(di)==stats['diagnostic_count']and all(row==im[row['id']]for row in di)and all(w==wm[w['id']]for w in dw)and all(g==gm[g['id']]for g in dg)
    full_inputs+=ins;full_worlds+=worlds;diag_inputs+=di;diag_worlds+=dw
    strata[split]={'n':dict(ncounts),'truth':dict(labels),'initial_categories':dict(local),'ambiguous_boxes':dict(ambiguous),'analytic_worst_query_depth':dict(depth_count)}
ci=read_rows(data/'interventions/inputs.jsonl');cw=read_rows(data/'interventions/worlds.jsonl');pairs=json.loads((data/'interventions/pairs.json').read_bytes())
cim=unique_rows(ci);cwm=unique_rows(cw);assert len(pairs)==24 and len(ci)==len(cw)==48
for pair in pairs:
    a=cim[pair['left_id']];b=cim[pair['right_id']];wa=cwm[a['id']];wb=cwm[b['id']];kind=pair['kind']
    for row,w,key in [(a,wa,'left_family'),(b,wb,'right_family')]:
        validate_world(row,w);assert family_hash(row)==pair[key]and family_hash(row)not in seen
    pa={k:v for k,v in a.items()if k!='id'};pb={k:v for k,v in b.items()if k!='id'}
    if kind=='opposite_world':assert pa==pb and label(a,wa['values'])!=label(b,wb['values'])
    elif kind=='threshold':
        assert a['boxes']==b['boxes']and wa['values']==wb['values']and label(a,wa['values'])!=label(b,wb['values'])
        assert sum(a[k]!=b[k]for k in ['total_limit','marked_minimum'])==1
        assert abs(a['total_limit']-b['total_limit'])+abs(a['marked_minimum']-b['marked_minimum'])==1
    elif kind=='marked':
        assert wa['values']==wb['values']and a['total_limit']==b['total_limit']and a['marked_minimum']==b['marked_minimum']
        assert sum(x['marked']!=y['marked']for x,y in zip(a['boxes'],b['boxes']))==1
        assert all(x['interval']==y['interval']and x['name']==y['name']for x,y in zip(a['boxes'],b['boxes']))
        assert label(a,wa['values'])!=label(b,wb['values'])
    elif kind=='permutation_names':
        assert family_hash(a)==family_hash(b)and label(a,wa['values'])==label(b,wb['values'])
        assert sorted((tuple(x['interval']),x['marked'],v)for x,v in zip(a['boxes'],wa['values']))==sorted((tuple(x['interval']),x['marked'],v)for x,v in zip(b['boxes'],wb['values']))
    elif kind=='budget':assert pa==pb and wa['values']==wb['values']and pair['query_budgets']==[0,6]
    else:raise AssertionError(kind)
    if kind in ['opposite_world','budget']:assert support(a,compatible_worlds(a))=='UNRESOLVED'
write_json(D/'data-audit-v1.json',{'passed':True,'full_count':len(full_inputs),'unique_full_families':len(seen),'diagnostic_subset_count':len(diag_inputs),
           'intervention_pairs':len(pairs),'intervention_family_overlap_with_full':0,'strata':strata,
           'depth_is_analytic_minimax_not_neural_measurement':True,'not_all_logically_equivalent_tasks_deduplicated':True})
write_rows(D/'depths-v1.jsonl',depths)
reference=L/'references-v1';reference.mkdir(exist_ok=False)
base={'strategy':'minimax','thought_mode':'none','query_budget':6,'total_token_budget':256,'thinking_token_budget':0}
wm=unique_rows(full_worlds);responses=[]
for i,row in enumerate(full_inputs,1):
    responses.append(run_reference(row,wm[row['id']],base))
    if i%1024==0:print('full references '+str(i),flush=True)
write_rows(reference/'full/responses.jsonl.gz',responses)
report=evaluate(full_inputs,full_worlds,responses,base);assert report['verified_successes']==report['denominator']==5632
write_json(reference/'full/score.json',report);write_json(reference/'full/policy.json',base)
negative=[]
for mutation in ['wrong_answer','forged_observation_or_input','missing_finish','changed_policy']:
    changed=[]
    for original in responses:
        r=deepcopy(original)
        if mutation=='wrong_answer':
            old=r['events'][-1]['answer'];new='FAIL'if old=='PASS'else'PASS';r['events'][-1]['answer']=new
            r['events'][-3]['token_id']=TOKEN_ID[new]
        elif mutation=='forged_observation_or_input':
            obs=next((e for e in r['events']if e['kind']=='observation'and e['result']['ok']),None)
            if obs:obs['result']['value']=(obs['result']['value']+1)%3
            else:r['events'][0]['view']['hidden_world']=[0]
        elif mutation=='missing_finish':r['events'].pop()
        else:r['policy']['query_budget']=5
        changed.append(r)
    score=evaluate(full_inputs,full_worlds,changed,base)
    assert score['denominator']==5632 and score['verified_successes']==0,mutation
    negative.append({'mutation':mutation,'denominator':score['denominator'],'verified_successes':score['verified_successes'],
                     'known_script_tokens':score['known_script_tokens'],'cost_unknown_rows':score['cost_unknown_rows'],
                     'mutated_rows_sha256':digest(changed),'raw_rows_saved':False})
write_json(D/'full-negative-controls-v1.json',negative)
dm=unique_rows(diag_worlds);conditions=[];summaries=[]
for strategy in ['minimax','ordered','all','guess']:
    for budget in [0,1,2,3,6]:conditions.append((f'{strategy}-q{budget}',{**base,'strategy':strategy,'query_budget':budget}))
for thought in [0,16,32,64]:conditions.append((f'minimax-bounds-t{thought}',{**base,'thought_mode':'bounds','thinking_token_budget':thought}))
for name,p in conditions:
    rs=[run_reference(row,dm[row['id']],p)for row in diag_inputs];score=evaluate(diag_inputs,diag_worlds,rs,p)
    assert score['valid_submission']and score['denominator']==80 and all(x['budget_compliant']for x in score['rows'])
    write_rows(reference/'diagnostic'/name/'responses.jsonl.gz',rs);write_json(reference/'diagnostic'/name/'score.json',score);write_json(reference/'diagnostic'/name/'policy.json',p)
    bysplit={}
    for split in manifest['split_counts']:
        rows=[x for x in score['rows']if split_map[x['id']]==split]
        bysplit[split]={'denominator':len(rows),'verified_successes':sum(x['verified_success']for x in rows),'truth_correct':sum(x['truth_correct']for x in rows),'charged_queries':sum(x['charged_queries']for x in rows)}
    summaries.append({'name':name,'policy':p,**{k:v for k,v in score.items()if k!='rows'},'by_split':bysplit})
write_json(reference/'diagnostic/summary.json',summaries)
pair_results=[];pair_responses=[];guess_opposites=[]
for pair in pairs:
    scored=[]
    for id,budget in zip([pair['left_id'],pair['right_id']],pair['query_budgets']):
        p={**base,'query_budget':budget};r=run_reference(cim[id],cwm[id],p);s=score_one(cim[id],cwm[id],r,p)
        pair_responses.append(r);scored.append(s)
    a,b=scored;valid_pair=all(s['format_complete']and s['answer']in ['PASS','FAIL']for s in scored)
    pair_results.append({**pair,'left_score':a,'right_score':b,'answer_changed':a['answer']!=b['answer']if valid_pair else None,
                         'both_verified':a['verified_success']and b['verified_success']})
    if pair['kind']=='opposite_world':
        ra,rb=pair_responses[-2:]
        assert ra['events'][0]['sha256']==rb['events'][0]['sha256']and a['verified_success']and b['verified_success']and a['answer']!=b['answer']
        for id in [pair['left_id'],pair['right_id']]:
            p={**base,'strategy':'guess'};r=run_reference(cim[id],cwm[id],p);guess_opposites.append(score_one(cim[id],cwm[id],r,p))
    elif pair['kind']in ['threshold','marked']:assert valid_pair and a['answer']!=b['answer']
    elif pair['kind']=='permutation_names':assert valid_pair and a['answer']==b['answer']
    else:assert a['answer']=='UNKNOWN'and not a['verified_success']and b['verified_success']and pair_results[-1]['answer_changed']is None
assert sum(x['truth_correct']for x in guess_opposites)==8 and sum(x['verified_success']for x in guess_opposites)==0
write_rows(reference/'interventions/responses.jsonl.gz',pair_responses);write_json(reference/'interventions/pairs-score.json',pair_results)
write_json(reference/'interventions/guess-opposites.json',guess_opposites)
summary={'passed':True,'data_files_before_manifest':len(manifest['files']),'full_count':5632,'full_reference_verified':5632,
         'diagnostic_conditions':24,'diagnostic_response_count':1920,'pair_reference_response_count':48,'opposite_guess_response_count':16,
         'negative_control_types':4,'negative_rows_per_type':5632,'reference_neural_calls':0,
         'elapsed_seconds':time.perf_counter()-started,'formal_pages_created':False}
write_json(D/'runs-audit-v1.json',summary);print(json.dumps(summary,ensure_ascii=False))
