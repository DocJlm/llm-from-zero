"""Independent subset-DP solver and certificate reader.

Does not import corpus, candidates, common, metrics or mechanisms.
"""
import hashlib,json,math
from collections import Counter,defaultdict
from fractions import Fraction

def canonical(obj):return (json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n').encode()
def same(actual,expected):
    if canonical(actual)!=canonical(expected):raise ValueError('semantic_mismatch')
def close(a,b):
    if type(a) not in [int,float] or not math.isfinite(a) or not math.isclose(a,b,rel_tol=1e-12,abs_tol=1e-12):raise ValueError('numeric_mismatch')

def reachable(start,add,subtract):
    states={(0,start):[()]}
    for depth in range(4):
        nxt=defaultdict(list)
        for (mask,value),paths in states.items():
            for card in range(4):
                if mask&(1<<card):continue
                if card==3 and value%2:continue
                result=[value+add,value-subtract,value*2,value//2][card]
                if result<0 or result>63:continue
                for path in paths:nxt[mask|(1<<card),result].append(path+((card,result),))
        states=nxt
    return {value:sorted(paths) for (mask,value),paths in states.items() if mask==15}

def expected_worlds():
    worlds=[];configurations=[]
    for start in range(32):
        for add in range(1,8):
            for sub in range(1,8):
                base=hashlib.sha256(b'lab163-v1|271828|base|'+canonical(dict(start=start,add=add,subtract=sub))).hexdigest()
                found=[]
                for target,paths in reachable(start,add,sub).items():
                    key=dict(start=start,add=add,subtract=sub,target=target)
                    ident=hashlib.sha256(b'lab163-v1|271828|'+canonical(key)).hexdigest()
                    first=paths[0]
                    w=dict(**key,world_id=ident,configuration_id=base,solution_count=len(paths),
                        canonical_order=[chr(65+c) for c,v in first],canonical_trace=[v for c,v in first])
                    worlds.append(w);found.append(w)
                if len(found)>=4:configurations.append((base,found))
    universe=len(worlds);assert len(configurations)==866
    configurations.sort(key=lambda item:item[0])
    worlds=[w for base,found in configurations[:256] for w in sorted(found,key=lambda item:item['world_id'])[:4]]
    for i,w in enumerate(worlds):w['split']=['train','dev','test'][0 if i<768 else 1 if i<896 else 2]
    return worlds,universe

def decode(ids):
    if not isinstance(ids,list) or any(type(t)!=int for t in ids):raise ValueError('token_type')
    if len(ids)>32:raise ValueError('output_budget')
    if len(ids)<14 or (len(ids)-14)%3:raise ValueError('output_length')
    if (ids[0],ids[2],ids[11],ids[-1])!=(3,13,14,2) or ids[1] not in (4,5):raise ValueError('output_structure')
    steps=list(zip(ids[3:11:2],ids[4:11:2]))
    if any(not 16<=c<=19 for c,v in steps):raise ValueError('card_token')
    if any(not 20<=v<=83 for c,v in steps) or not 20<=ids[12]<=83:raise ValueError('number_token')
    tail=ids[13:-1]
    while tail:
        note=tail[:3];tail=tail[3:]
        if note[0]!=15 or note[2]!=12 or not 20<=note[1]<=83:raise ValueError('note_structure')
    return ids[1],[(c-16,v-20) for c,v in steps],ids[12]-20

def grade(w,locale,ids):
    try:language,steps,answer=decode(ids)
    except ValueError as exc:
        return dict(format_valid=False,error=str(exc),used_all_cards=None,steps_valid=None,answer_matches_target=None,
            certificate_correct=None,same_language=None,reward_parts={'format':0,'task':None,'language':None,'length':None},reward_units=0)
    value=w['start'];valid=True;cards=[]
    for card,reported in steps:
        cards.append(card)
        if card==0:value=value+w['add']
        elif card==1:value=value-w['subtract']
        elif card==2:value=value*2
        else:
            if value%2:valid=False
            value=value//2
        if not 0<=value<=63 or value!=reported:valid=False
    used=set(cards)==set(range(4));target=answer==w['target']
    correct=used and valid and target and answer==steps[-1][1]
    aligned=language==({'ZH':4,'EN':5}[locale])
    penalty=-1000*min(Fraction(1),max(Fraction(0),Fraction(len(ids)-20,12)))
    assert penalty.denominator==1
    parts={'format':1000,'task':9000 if correct else 0,'language':1000 if aligned else 0,'length':int(penalty)}
    return dict(format_valid=True,error=None,used_all_cards=used,steps_valid=valid,answer_matches_target=target,
        certificate_correct=correct,same_language=aligned,reward_parts=parts,reward_units=sum(parts.values()))

POLICIES=('correct_short','correct_note1','correct_note2','correct_long','correct_wrong_language','correct_wrong_language_long',
          'copy_target','copy_target_wrong_language','wrong_final','missing_eos','repeat_card','repeat_card_long')
GROUPS=(('mixed',(0,3,4,5,6,8,9,10)),('all_correct',(0,3,4,5)),('all_wrong',(6,7,11)),('equal_reward',(0,1,2)))

def expected_output(w,locale,policy):
    lang={'ZH':4,'EN':5}[locale]
    if policy in ['correct_wrong_language','correct_wrong_language_long','copy_target_wrong_language']:lang=9-lang
    route=[ord(x)-65 for x in w['canonical_order']];values=w['canonical_trace'][:];answer=w['target']
    if policy in ['copy_target','copy_target_wrong_language']:route=[0,1,2,3];values=[answer]*4
    if policy in ['repeat_card','repeat_card_long']:route[1]=route[0]
    if policy=='wrong_final':answer=(answer+1)%64
    ids=[3,lang,13]
    for c,v in zip(route,values):ids+=[16+c,20+v]
    ids += [14,20+answer]
    notes={'correct_note1':1,'correct_note2':2,'correct_long':6,'correct_wrong_language_long':6,'repeat_card_long':6}.get(policy,0)
    for i in range(notes):ids += [15,20,12]
    if policy!='missing_eos':ids += [2]
    return ids

def expected_records(worlds):
    prompts=[];candidates=[];groups=[]
    for w in worlds:
        for locale in ['ZH','EN']:
            pid=w['world_id']+':'+locale
            inp=[1,3,{'ZH':4,'EN':5}[locale],6,20+w['start'],7,20+w['add'],8,20+w['subtract'],9,10,11,20+w['target'],12]
            prompts.append(dict(prompt_id=pid,world_id=w['world_id'],split=w['split'],locale=locale,input_ids=inp))
            current=[]
            for policy in POLICIES:
                ids=expected_output(w,locale,policy)
                row=dict(candidate_id=pid+':'+policy,prompt_id=pid,world_id=w['world_id'],split=w['split'],locale=locale,
                    policy=policy,output_ids=ids,output_length=len(ids),**grade(w,locale,ids))
                current.append(row);candidates.append(row)
            for kind,indices in GROUPS:
                chosen=[current[i] for i in indices];rs=[x['reward_units'] for x in chosen];n=len(rs)
                adv=[sum(r-s for s in rs) for r in rs]
                groups.append(dict(group_id=pid+':'+kind,prompt_id=pid,world_id=w['world_id'],split=w['split'],kind=kind,
                    candidate_ids=[x['candidate_id'] for x in chosen],reward_units=rs,centered_advantage_numerators=adv,
                    centered_advantage_denominator=n*10000,filtered_zero_advantage=len(set(rs))==1,
                    format_valid_count=sum(x['format_valid'] for x in chosen),correct_count=sum(x['certificate_correct'] is True for x in chosen),
                    origin='constructed_diagnostic_group_not_policy_samples'))
    return prompts,candidates,groups

def expected_metrics(worlds,candidates,groups):
    totals=defaultdict(Counter)
    for row in candidates:
        for split in ('all',row['split']):
            c=totals[split,row['policy']];c['n']+=1;c['format_valid']+=row['format_valid']
            for field in ['used_all_cards','steps_valid','answer_matches_target','certificate_correct','same_language']:c[field]+=row[field] is True
            c['reward_sum_units']+=row['reward_units'];c['output_tokens']+=row['output_length']
    rows=[]
    for split in ['all','train','dev','test']:
        for policy in POLICIES:
            c=dict(totals[split,policy]);n=c['n'];f=c['format_valid']
            rows.append(dict(split=split,policy=policy,**c,correct_over_all={'numerator':c['certificate_correct'],'denominator':n},
                target_match_given_format={'numerator':c['answer_matches_target'],'denominator':f,'value':c['answer_matches_target']/f if f else None}))
    counts=defaultdict(Counter)
    for g in groups:
        for split in ('all',g['split']):
            c=counts[split,g['kind']];c['n']+=1;c['filtered']+=g['filtered_zero_advantage']
            c['all_correct']+=g['correct_count']==len(g['candidate_ids'])
            c['all_wrong']+=g['correct_count']==0 and g['format_valid_count']==len(g['candidate_ids'])
    out=[dict(split=s,kind=k,**counts[s,k]) for s in ['all','train','dev','test'] for k,indices in GROUPS]
    return dict(candidate_rows=rows,group_rows=out,solution_count_histogram={str(k):v for k,v in sorted(Counter(w['solution_count'] for w in worlds).items())},
        scope='Deterministic diagnostic outputs use a solver; these are not learned-model results.',
        format_failure_fields='None: not graded after format gate; never converted to correct/incorrect data.')

def verify_mechanisms(m,candidates,groups):
    same(sorted(m),sorted(['scope','reward_groups','normalization','clipping_cases','mixed_policy','stale_cache','completion_order','resources']))
    same(m['scope'],'Seven constructed CPU mechanism audits, not training observations.')
    first=candidates[0]['prompt_id'];selected=[g for g in groups if g['prompt_id']==first]
    fields=['kind','reward_units','centered_advantage_numerators','centered_advantage_denominator','filtered_zero_advantage']
    same(m['reward_groups'],[{k:g[k] for k in fields} for g in selected])
    kept=[g for g in selected if len(set(g['reward_units']))>1]
    raw=[]
    for g in kept:
        mean=Fraction(sum(g['reward_units']),len(g['reward_units']))
        raw.extend(float((r-mean)/10000) for r in g['reward_units'])
    mu=sum(raw)/len(raw);std=math.sqrt(sum((a-mu)**2 for a in raw)/len(raw))
    n=m['normalization'];same(n['prompt_id'],first);same(n['sequences'],15);same(n['ddof'],0);close(n['epsilon'],1e-8)
    close(n['mean'],mu);close(n['population_std'],std)
    lookup={c['candidate_id']:c for c in candidates};idx=0;contributions=[];group_means=[]
    same(len(n['groups']),3)
    for saved,g in zip(n['groups'],kept):
        same(saved['kind'],g['kind']);same(len(saved['records']),len(g['candidate_ids']))
        lengths=[lookup[cid]['output_length'] for cid in g['candidate_ids']];total=sum(lengths);same(saved['total_output_tokens'],total)
        sums=[]
        for record,cid,length in zip(saved['records'],g['candidate_ids'],lengths):
            same(record['candidate_id'],cid);same(record['length'],length);close(record['raw_advantage'],raw[idx])
            adv=(raw[idx]-mu)/max(std,1e-8);close(record['normalized_advantage'],adv)
            ratios=[(.7,.9,1.1,1.4)[(idx+t)%4] for t in range(length)];same(record['ratios'],ratios)
            terms=[(min(r,1.28) if adv>=0 else max(r,.8))*adv for r in ratios]
            same(len(record['clipped_terms']),length)
            for a,b in zip(record['clipped_terms'],terms):close(a,b)
            value=sum(terms);sums.append(value);close(record['numerator'],value)
            part=value/total/3;close(record['contribution'],part);contributions.append(part);idx+=1
        group_means.append(sum(sums)/total);close(saved['token_aggregate'],group_means[-1])
        close(saved['equal_sequence_average'],sum(x/y for x,y in zip(sums,lengths))/len(sums))
    expected=sum(group_means)/3;close(n['objective'],expected);close(n['accumulated_objective'],expected)
    same(n['microbatch_widths'],[4,4,4,3]);micro=[contributions[i:i+4] for i in range(0,15,4)]
    for a,part in zip(n['microbatch_contribution_sums'],micro):close(a,sum(part))
    close(n['wrong_equal_microbatch_scaled_estimate'],15*sum(sum(p)/len(p) for p in micro)/4)
    same(len(m['clipping_cases']),28)
    combinations={(r,a,hi) for r in [.7,.8,1,1.26,1.27,1.28,1.3] for a in [-1,1] for hi in [.26,.28]}
    seen=set()
    for case in m['clipping_cases']:
        key=(case['ratio'],case['advantage'],case['epsilon_high']);assert key in combinations and key not in seen;seen.add(key)
        r,a,hi=key;close(case['epsilon_low'],.2);close(case['value'],min(r,1+hi) if a>0 else -max(r,.8))
    p=m['mixed_policy'];same(p['actions'],[0,0,1,1]);same(p['policy_versions'],[0,0,1,1])
    same(p['behavior_probabilities'],['3/4']*4);same(p['current_probabilities'],['1/2']*4)
    same(p['correct_token_ratios'],['2/3']*4);same(p['wrong_frozen_v0_ratios'],['2/3','2/3','2','2'])
    same(p['correct_sequence_ratio'],'16/81');same(p['wrong_frozen_sequence_ratio'],'16/9')
    c=m['stale_cache']
    for key,value in dict(tokens=[1,2,3],old_K_weight=1,old_V_weight=1,new_K_weight=2,new_V_weight=3,query=1,
        stale_keys=[1,2,6],stale_values=[1,2,9],recomputed_keys=[2,4,6],recomputed_values=[3,6,9]).items():same(c[key],value)
    for prefix in ['stale','recomputed']:
        weights=[math.exp(k) for k in c[prefix+'_keys']]
        close(c[prefix+'_output'],sum(w*v for w,v in zip(weights,c[prefix+'_values']))/sum(weights))
    assert abs(c['stale_output']-c['recomputed_output'])>1e-3
    q=m['completion_order'];same(q['service_ticks'],[2,9,3,8,4,7]);same(q['arrival_order'],[0,2,4,5,3,1]);same(q['prespecified_order'],[3,0,5,1,4,2]);same(q['take'],3)
    close(q['earliest_three_mean_ticks'],3);close(q['planned_three_mean_ticks'],17/3);close(q['all_jobs_mean_ticks'],5.5)
    same([r['parameters'] for r in m['resources']],[329376,4787456])
    for r in m['resources']:
        close(r['fp32_adamw_parameter_state_bytes'],16*r['parameters']);close(r['KV_elements_per_output_token'],2*r['layers']*r['KV']*r['head_dim'])
    return {'mechanism_sections':7,'clipping_cases':28,'normalized_sequences':15}
