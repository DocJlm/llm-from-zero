"""Exact finite teaching mechanisms. Scores/calls are declared, never model runs."""
from collections import defaultdict
from copy import deepcopy
from fractions import Fraction as F
from itertools import combinations
from math import prod

METHODS = ('plurality', 'max_outcome', 'weighted_outcome_sum', 'step_product')

def encode(x):
    if isinstance(x, F): return {'n': x.numerator, 'd': x.denominator}
    if isinstance(x, dict): return {k: encode(v) for k,v in x.items()}
    if isinstance(x, (list,tuple)): return [encode(v) for v in x]
    return x

def answer_key(a):
    return None if a is None else (F(*a['value']), a['unit'])

def view(candidates):
    return [{k:deepcopy(c[k]) for k in ('id','answer','status','outcome_score','step_scores')} for c in candidates]

def validate(f):
    if len(f['pools']) != 3: raise ValueError('three pools required')
    ids=[]
    for pool in f['pools']:
        if len(pool['candidates']) != 6: raise ValueError('six slots required')
        for c in pool['candidates']:
            ids.append(c['id'])
            if c['answer'] is None:
                if c['status']!='truncated_no_answer' or c['outcome_score'] is not None or c['step_scores']:
                    raise ValueError('invalid-answer contract')
            else:
                n,d=c['answer']['value']
                if type(n)!=int or type(d)!=int or d<=0 or (F(n,d).numerator,F(n,d).denominator)!=(n,d):
                    raise ValueError('canonical rational required')
                if c['answer']['unit']!=pool['unit'] or c['status']!='complete': raise ValueError('answer unit/status')
                if not c['step_scores'] or c['outcome_score'] is None: raise ValueError('unscored valid candidate')
                for s in [c['outcome_score']]+c['step_scores']:
                    if not 0<=F(s)<=1: raise ValueError('score range')
    if len(set(ids)) != 18: raise ValueError('unique slot IDs required')

def select(candidates, method):
    if method not in METHODS: raise ValueError(method)
    valid=[c for c in candidates if c['answer'] is not None]
    if not valid: return {'id':None,'answer':None,'score':None}
    if method in ('max_outcome','step_product'):
        def score(c):
            if method=='max_outcome': return F(c['outcome_score'])
            if not c['step_scores']: raise ValueError('empty process scores')
            return prod((F(s) for s in c['step_scores']), start=F(1))
        winner=min(valid,key=lambda c:(-score(c),c['id']))
        return {'id':winner['id'],'answer':deepcopy(winner['answer']),'score':score(winner)}
    groups=defaultdict(list)
    for c in valid: groups[answer_key(c['answer'])].append(c)
    totals={k:(F(len(g)) if method=='plurality' else sum((F(c['outcome_score']) for c in g),F())) for k,g in groups.items()}
    key=min(groups,key=lambda k:(-totals[k],k))
    group=groups[key]
    winner=min(group,key=(lambda c:c['id']) if method=='plurality' else (lambda c:(-F(c['outcome_score']),c['id'])))
    return {'id':winner['id'],'answer':deepcopy(winner['answer']),'score':totals[key]}

def correct(a,gold): return int(a is not None and answer_key(a)==answer_key(gold))

def subsets(candidates,k):
    if type(k)!=int or not 0<=k<=len(candidates): raise ValueError('invalid k')
    return combinations(candidates,k)

def call(kind,owner,context,output='',round_index=0):
    return {'kind':kind,'owner':owner,'input':context,'output':output,'round':round_index}

def ledger(calls,slots,rounds,barriers,frontier):
    g=[c for c in calls if c['kind']=='generation']; v=[c for c in calls if c['kind']=='verifier']
    return {'candidate_slots':slots,'generation_calls':len(g),'verifier_calls':len(v),
            'toy_generation_input_positions':sum(len(c['input']) for c in g),
            'toy_generation_output_positions':sum(len(c['output']) for c in g),
            'toy_verifier_input_positions':sum(len(c['input']) for c in v),
            'generation_dependency_rounds':rounds,'scoring_barriers':barriers,
            'maximum_candidate_frontier':frontier,'calls':calls}

def candidate_cost(pool,candidates,method):
    calls=[]
    for c in candidates:
        calls.append(call('generation',c['id'],pool['prompt'],c['text']))
        if method!='plurality' and c['answer'] is not None:
            calls.append(call('verifier',c['id'],pool['prompt']+'\n'+c['text']))
    return ledger(calls,len(candidates),int(bool(candidates)),int(any(c['kind']=='verifier' for c in calls)),len(candidates))

def subset_row(pool,cs,gold):
    choices={}
    for method in METHODS:
        chosen=select(view(cs),method)
        choices[method]={**chosen,'correct':correct(chosen['answer'],gold),'cost':candidate_cost(pool,cs,method)}
    return {'ids':[c['id'] for c in cs], 'k':len(cs),
            'coverage':int(any(correct(c['answer'],gold) for c in cs)),'choices':choices}

def summarize(rows):
    by_k=defaultdict(list)
    for r in rows: by_k[r['k']].append(r)
    summaries=[]
    for k,rr in sorted(by_k.items()):
        methods={}
        for m in METHODS:
            numeric=[key for key in rr[0]['choices'][m]['cost'] if key!='calls']
            methods[m]={'success':F(sum(r['choices'][m]['correct'] for r in rr),len(rr)),
                        'expected_cost':{key:F(sum(r['choices'][m]['cost'][key] for r in rr),len(rr)) for key in numeric}}
        summaries.append({'k':k,'subsets':len(rr),'coverage':F(sum(r['coverage'] for r in rr),len(rr)),'methods':methods})
    return summaries

def search(f,width,emit):
    tree=f['scripted_search']; nodes={n['id']:n for n in tree['nodes']}
    kept=[tree['root_id']]; chunks={tree['root_id']:[]}; calls=[]; rounds=[]; frontier=0
    for depth in range(tree['depth']):
        generated=[]
        for parent in kept:
            for child in nodes[parent]['children']:
                node=nodes[child]; prefix=chunks[parent]
                context='\n'.join([tree['prompt']]+prefix)
                calls.append(call('generation',child,context,node['chunk'],depth))
                calls.append(call('verifier',child,context+'\n'+node['chunk'],round_index=depth))
                chunks[child]=prefix+[node['chunk']]; generated.append(child)
        frontier=max(frontier,len(generated))
        kept=sorted(generated,key=lambda i:(-F(nodes[i]['score']),i))[:width]
        row={'depth':depth,'generated':generated,'retained':kept[:]}
        rounds.append(row); emit({'kind':'search_round','width':width,**row})
    chosen=kept[0]
    result={'width':width,'rounds':rounds,'selected_id':chosen,'answer':nodes[chosen]['answer'],
            'correct':correct(nodes[chosen]['answer'],f['evaluation_only']['gold_answers']['scripted_search']),
            'cost':ledger(calls,len(calls)//2,tree['depth'],tree['depth'],frontier)}
    emit({'kind':'search_complete','result':result}); return result

def revision(f,emit):
    chain=f['scripted_revision']; calls=[]; choices=[]
    for i,state in enumerate(chain['states']):
        context=chain['prompt'] if i==0 else '\n'.join([chain['prompt'],chain['instruction'],chain['states'][i-1]['text']])
        calls.extend([call('generation',state['id'],context,state['text'],i),
                      call('verifier',state['id'],context+'\n'+state['text'],round_index=i)])
        seen=chain['states'][:i+1]; best=min(seen,key=lambda s:(-F(s['score']),s['id']))
        gold=f['evaluation_only']['gold_answers']['scripted_revision']
        row={'round':i,'last_id':state['id'],'last_correct':correct(state['answer'],gold),
             'max_id':best['id'],'max_correct':correct(best['answer'],gold),
             'coverage':int(any(correct(s['answer'],gold) for s in seen))}
        choices.append(row); emit({'kind':'revision_round','result':row,'calls':calls[-2:]})
    return {'prefixes':choices,'cost':ledger(calls,len(chain['states']),len(chain['states']),len(chain['states']),1)}

def allocate(f,reports):
    cfg=f['allocation']; by_id={p['id']:p for p in f['pools']}; results=[]
    hints={p['pool_id']:F(p['hint']) for p in cfg['pilots']}
    for swapped in (False,True):
        hh=dict(hints)
        if swapped:
            a,b=cfg['pool_ids']; hh[a],hh[b]=hh[b],hh[a]
        for plan in cfg['plans']:
            if swapped and not plan['use_pilot']: continue
            if not plan['use_pilot']: ns=plan['allocation'][:]
            else:
                high=[p for p in cfg['pool_ids'] if hh[p]>=F(cfg['threshold'])]
                if len(high)==1: ns=[1 if p==high[0] else plan['solve_slots']-1 for p in cfg['pool_ids']]
                else:
                    ns=[plan['solve_slots']//2]*2
                    ns[cfg['pool_ids'].index(min(cfg['pool_ids']))]+=plan['solve_slots']%2
            pilot_calls=[]; marginals=[]
            for pid,n in zip(cfg['pool_ids'],ns):
                summary=next(s for s in reports[pid]['summary'] if s['k']==n)
                marginals.append({'pool_id':pid,'k':n,**summary['methods']['max_outcome']})
            if plan['use_pilot']:
                for pilot in cfg['pilots']:
                    pid=pilot['pool_id']; prompt=by_id[pid]['prompt']
                    pilot_calls.extend([call('generation','pilot:'+pid,prompt,pilot['text']),
                                        call('verifier','pilot:'+pid,prompt+'\n'+pilot['text'])])
            overhead=ledger(pilot_calls,len(pilot_calls)//2,int(bool(pilot_calls)),int(bool(pilot_calls)),len(pilot_calls)//2)
            numeric=[k for k in overhead if k!='calls']
            # Sum work/calls across requests; scheduling descriptors are reported separately.
            additive=[k for k in numeric if k not in ('generation_dependency_rounds','scoring_barriers','maximum_candidate_frontier')]
            expected_total={k:sum((m['expected_cost'][k] for m in marginals),F())+overhead[k] for k in additive}
            results.append({'id':plan['id'],'swapped_hints':swapped,'hints':hh.copy(),'solve_allocations':ns,
                            'declared_total_generation_slots':plan['total_generation_slots'],
                            'macro_success':sum((m['success'] for m in marginals),F())/2,
                            'marginals':marginals,'pilot_cost':overhead,'expected_total_work':expected_total})
    return results

def lifecycle(f):
    c=f['lifecycle_exercise']; small_fixed=c['small_base_training']+c['small_verifier_training']
    small_per=c['small_per_request_generation']+c['small_per_request_verifier']+c['small_per_request_difficulty']
    return {'unit':c['unit'],'break_even':F(c['large_training']-small_fixed,small_per-c['large_per_request']),
            'cases':[{'requests':q,'small':small_fixed+q*small_per,'large':c['large_training']+q*c['large_per_request']} for q in c['request_counts']]}

def build_report(f,emit=lambda e:None):
    validate(f); reports={}
    for pool in f['pools']:
        rows=[]; gold=f['evaluation_only']['gold_answers'][pool['id']]
        for k in f['enumeration']['subset_sizes']:
            for cs in subsets(pool['candidates'],k):
                r=subset_row(pool,cs,gold); rows.append(r)
                emit({'kind':'subset','pool':pool['id'],'result':r})
        prefixes=[subset_row(pool,pool['candidates'][:n],gold) for n in f['enumeration']['nested_prefixes']]
        reports[pool['id']]={'rows':rows,'summary':summarize(rows),'prefixes':prefixes}
        emit({'kind':'pool_complete','pool':pool['id'],'result':reports[pool['id']]})
    macro=[]
    for k in f['enumeration']['subset_sizes']:
        ss=[next(s for s in p['summary'] if s['k']==k) for p in reports.values()]
        macro.append({'k':k,'coverage':sum((s['coverage'] for s in ss),F())/len(ss),
                      'methods':{m:sum((s['methods'][m]['success'] for s in ss),F())/len(ss) for m in METHODS}})
    return {'status':'complete','input_kind':'hand_authored','execution_mode':'exact_standard_library',
            'outcome_semantics':'finite_fixture_selection_not_model_accuracy','model_runs':0,'random_samples':0,
            'pools':reports,'macro_by_k':macro,'search':[search(f,w,emit) for w in f['scripted_search']['beam_widths']],
            'revision':revision(f,emit),'allocation':allocate(f,reports),'lifecycle':lifecycle(f)}

# deliberately altered snapshot; never imported
