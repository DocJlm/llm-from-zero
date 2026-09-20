"""23 bounded groups. Driver saves each yielded result before requesting the next."""
from copy import deepcopy
from fractions import Fraction as F
import mechanisms as m
import oracle

def run_checks(f,r):
    comparisons=0
    def need(condition,message):
        nonlocal comparisons
        comparisons+=1
        if not condition: raise AssertionError(message)
    def record(i,name):
        nonlocal comparisons
        out={'index':i,'name':name,'status':'pass','comparisons':comparisons}; comparisons=0
        return out
    pools={p['id']:p for p in f['pools']}; a=pools['study-time']; e=pools['practice-cards']; h=pools['handout-tables']
    cs={c['id']:c for p in f['pools'] for c in p['candidates']}
    gold=f['evaluation_only']['gold_answers']
    m.validate(f); need(len(cs)==18,'18 unique slots'); need(all(len(p['candidates'])==6 for p in pools.values()),'six slots')
    yield record(1,'fixture identities and canonical answers')
    damaged=deepcopy(f); damaged['pools'][0]['candidates'][0]['step_scores']=[]
    rejected=False
    try: m.validate(damaged)
    except ValueError: rejected=True
    need(rejected,'empty process score must be rejected')
    need(cs['a6']['answer'] is None and cs['a6']['outcome_score'] is None,'invalid contract')
    yield record(2,'valid and unscored boundaries')
    before=m.subset_row(a,a['candidates'],gold['study-time'])
    after=m.subset_row(a,a['candidates'],{'value':[36,1],'unit':'min'})
    for method in m.METHODS:
        need(before['choices'][method]['id']==after['choices'][method]['id'],'gold changed selector')
        need(before['choices'][method]['correct']!=after['choices'][method]['correct'],'evaluation did not change')
    need(not any('gold' in key or 'correct' in key for c in m.view(a['candidates']) for key in c),'gold in view')
    yield record(3,'gold changes grades not choices')
    need(len({m.answer_key(cs[i]['answer']) for i in ('e1','e2','e3')})==1,'answer aliases')
    need(len({cs[i]['text'] for i in ('e1','e2','e3')})==3,'text aliases distinct')
    need(m.select(m.view([cs['e1'],cs['e2'],cs['e3']]),'plurality')['score']==3,'split vote')
    yield record(4,'canonical answers group distinct text')
    for subset in ([],[cs['a6']]):
        row=m.subset_row(a,subset,gold['study-time'])
        need(row['coverage']==0,'empty coverage')
        for choice in row['choices'].values(): need(choice['id'] is None,'invalid chosen')
    cost=m.candidate_cost(a,[cs['a6']],'max_outcome')
    need(cost['candidate_slots']==1 and cost['generation_calls']==1 and cost['toy_generation_output_positions']>0,'invalid was free')
    yield record(5,'empty and invalid still count work')
    tied=deepcopy([cs['a1'],cs['a2']])
    for c in tied:c['outcome_score']='1/2'
    for order in (tied,list(reversed(tied))):
        need(m.select(m.view(order),'max_outcome')['id']=='a1','unstable candidate tie')
        for method in ('plurality','weighted_outcome_sum'):
            need(m.select(m.view(order),method)['answer']['value']==[36,1],'unstable answer tie')
    yield record(6,'ties independent of input order')
    need(list(m.subsets(a['candidates'],0))==[()],'k0')
    need(len(list(m.subsets(a['candidates'],6)))==1,'k6')
    for k in (-1,7):
        rejected=False
        try:list(m.subsets(a['candidates'],k))
        except ValueError:rejected=True
        need(rejected,'out of range k')
    for p in r['pools'].values():
        need(len(p['rows'])==33,'subset count')
        need(len({tuple(row['ids']) for row in p['rows']})==33,'duplicate subset')
    yield record(7,'finite subset bounds and slots')
    for pid,pool in pools.items():
        flags=[m.correct(c['answer'],gold[pid]) for c in pool['candidates']]
        for s in r['pools'][pid]['summary']:
            need(s['coverage']==oracle.coverage_by_masks(flags,s['k']),'bitmask route')
            need(s['coverage']==oracle.coverage_closed(6,sum(flags),s['k']),'closed route')
    need(r['pools']['study-time']['summary'][1]['coverage']==F(4,5),'16/20')
    yield record(8,'independent bitmask and closed coverage')
    expected={'study-time':[36,1],'practice-cards':[32,1],'handout-tables':[4,1]}
    for pid,p in r['pools'].items():
        for method,choice in p['rows'][-1]['choices'].items():
            want=[3,1] if pid=='handout-tables' and method=='plurality' else expected[pid]
            need(choice['answer']['value']==want,'full pool hand expectation')
    yield record(9,'predeclared complete-pool choices')
    for p in r['pools'].values():
        for row in p['rows']:
            for choice in row['choices'].values():need(choice['correct']<=row['coverage'],'choice exceeds oracle')
    yield record(10,'396 choices bounded by coverage')
    rr={row['k']:row for row in r['pools']['study-time']['prefixes']}
    need(rr[3]['choices']['max_outcome']['id']=='a1' and rr[4]['choices']['max_outcome']['id']=='a4','prefix choice')
    need(rr[3]['coverage']==rr[4]['coverage']==1,'oracle shrank')
    yield record(11,'nested prefix can worsen selection')
    need(m.correct(cs['a3']['answer'],gold['study-time'])==1,'a3 final')
    need(f['evaluation_only']['step_judgements_for_selected_examples']['a3']==[False,False],'a3 process')
    need('18+18=39' in cs['a3']['text'] and '39+7=43' in cs['a3']['text'],'bad text lost')
    yield record(12,'right answer with wrong stated arithmetic')
    subset=[cs[i] for i in f['boundary_probes']['aggregation_disagreement_subset']]
    need(m.select(m.view(subset),'weighted_outcome_sum')['answer']['value']==[43,1],'weighted sum')
    need(m.select(m.view(subset),'max_outcome')['answer']['value']==[36,1],'max differs')
    yield record(13,'answer score sum differs from individual max')
    chosen=m.select(m.view([cs['a4']]),'step_product')
    need(chosen['score']==F(9801,10000) and m.correct(chosen['answer'],gold['study-time'])==0,'false high process score')
    need(m.candidate_cost(a,[cs['a4']],'step_product')['verifier_calls']==1,'two steps not two forwards')
    yield record(14,'process scores are declared not truth')
    for sr,cnt,selected in zip(r['search'],(4,6),('t-a0','t-b0')):
        need(sr['cost']['generation_calls']==sr['cost']['verifier_calls']==cnt,'pruned work')
        need(sr['selected_id']==selected,'beam answer')
    yield record(15,'beam pruning and full node work')
    nodes={n['id']:n for n in f['scripted_search']['nodes']}
    for pid in ('t-a','t-b'):
        need(F(sum(m.correct(nodes[i]['answer'],gold['scripted_search']) for i in nodes[pid]['children']),2)==F(1,2),'uniform continuation value')
    need(f['evaluation_only']['step_judgements_for_selected_examples']['t-a'] is False and f['evaluation_only']['step_judgements_for_selected_examples']['t-b'] is True,'prefix truth differs')
    yield record(16,'prefix validity and continuation value differ')
    need([x['last_correct'] for x in r['revision']['prefixes']]==[0,1,0],'revision truth')
    need([x['max_id'] for x in r['revision']['prefixes']]==['r0','r1','r2'],'future choice leak')
    calls=[c for c in r['revision']['cost']['calls'] if c['kind']=='generation']
    chain=f['scripted_revision']
    need(calls[0]['input']==chain['prompt'],'initial history')
    need(calls[2]['input']=='\n'.join([chain['prompt'],chain['instruction'],chain['states'][1]['text']]),'window 1')
    yield record(17,'revision history and nonmonotone output')
    for s in r['pools']['practice-cards']['summary']:
        need(s['methods']['max_outcome']['success']==(F(5,6) if s['k']==1 else 1),'cards marginal')
    for s in r['pools']['handout-tables']['summary']:
        need(s['methods']['max_outcome']['success']==F(s['k'],6),'tables marginal')
    yield record(18,'closed marginals for allocation')
    for row,want,slots in zip(r['allocation'][:3],(F(3,4),F(5,6),F(2,3)),(6,8,6)):
        need(row['macro_success']==want,'allocation mean')
        need(row['expected_total_work']['generation_calls']==slots,'pilot work missing')
        if row['id']!='uniform':need(row['pilot_cost']['verifier_calls']==2,'pilot scoring')
    yield record(19,'difficulty estimation consumes budget')
    for row in r['allocation'][3:]:need(row['swapped_hints'] and row['macro_success']==F(7,12),'wrong routing')
    yield record(20,'predeclared swapped hints diagnostic')
    all_costs=[]
    for p in r['pools'].values():
        for row in p['rows']+p['prefixes']:
            all_costs.extend(c['cost'] for c in row['choices'].values())
    all_costs.extend(s['cost'] for s in r['search']); all_costs.append(r['revision']['cost'])
    all_costs.extend(a['pilot_cost'] for a in r['allocation'])
    for cost in all_costs:
        for key,value in oracle.work_from_saved_strings(cost['calls']).items():need(cost[key]==value,'saved strings ledger')
    yield record(21,'independent character-ledger recomputation')
    need(all(s['cost']['generation_dependency_rounds']==2 and s['cost']['scoring_barriers']==2 for s in r['search']),'search rounds')
    need(r['revision']['cost']['generation_dependency_rounds']==3,'revision rounds')
    need(all_costs[0]['generation_dependency_rounds']==1,'parallel pool rounds')
    need(not any(key in all_costs[0] for key in ('latency_ms','FLOPs','memory_bytes')),'fake performance')
    yield record(22,'dependency structure not hardware latency')
    need(r['lifecycle']['break_even']==F(160,3),'lifecycle crossing')
    need([(x['small'],x['large']) for x in r['lifecycle']['cases']]==[(300,400),(840,760)],'fixed lifecycle examples')
    yield record(23,'abstract lifecycle costs')
