"""Original IndexPool teaching model. Standard library only; no model weights or network."""
from __future__ import annotations
import argparse,hashlib,itertools,json,math,platform,sys,time
from pathlib import Path

def softmax(values):
    largest=max(values);e=[math.exp(v-largest) for v in values];s=sum(e)
    return [v/s for v in e]

def validate(keys,gates,queries,mask,pool,budget):
    if type(pool) is not int or pool<1 or type(budget) is not int or budget<1 or budget%pool:
        raise ValueError("pool and budget must be positive integers; budget divisible by pool")
    n=len(keys)
    if not n or len(gates)!=n or len(queries)!=n or len(mask)!=n:
        raise ValueError("nonempty equally long keys, gates, queries and mask required")
    d=len(keys[0])
    if not d or any(len(row)!=d for rows in [keys,gates,queries] for row in rows):
        raise ValueError("all vectors must have the same positive dimension")
    if any(not math.isfinite(x) for rows in [keys,gates,queries] for row in rows for x in row):
        raise ValueError("all vector values must be finite")
    if any(type(v) is not bool for v in mask):raise ValueError("mask entries must be bool")
    valid=[i for i,v in enumerate(mask) if v]
    if valid and valid!=list(range(valid[0],valid[-1]+1)):
        raise ValueError("only one contiguous valid span is supported")
    return n,d,valid

def causal_batch(keys,gates,queries,mask,pool=4,budget=8):
    """Precompute cards on the complete input, but expose a card only after its final valid token."""
    n,d,valid=validate(keys,gates,queries,mask,pool,budget)
    cards=[]
    for offset in range(0,len(valid)-pool+1,pool):
        positions=valid[offset:offset+pool];vector=[];weights=[]
        for channel in range(d):
            w=softmax([gates[t][channel] for t in positions]);weights.append(w)
            vector.append(sum(a*keys[t][channel] for a,t in zip(w,positions)))
        cards.append({'id':len(cards),'positions':positions,'vector':vector,'channel_weights':weights})
    outputs=[]
    for t,query in enumerate(queries):
        if not mask[t]:
            outputs.append({'query_position':t,'valid_query':False,'visible_pools':[],'chosen_pools':[],
                            'tail':[],'selected_positions':[]});continue
        available=[c for c in cards if c['positions'][-1]<=t]
        scores=[sum(a*b for a,b in zip(query,c['vector']))/math.sqrt(d) for c in available]
        ranked=sorted(range(len(available)),key=lambda i:(-scores[i],available[i]['id']))
        chosen=[available[i] for i in ranked[:budget//pool]]
        visible=[x for x in valid if x<=t]
        tail=visible[(len(visible)//pool)*pool:]
        selected=sorted([p for c in chosen for p in c['positions']]+tail)
        outputs.append({'query_position':t,'valid_query':True,
          'visible_pools':[{'id':c['id'],'positions':c['positions'],'score':s} for c,s in zip(available,scores)],
          'chosen_pools':[c['id'] for c in chosen],'tail':tail,'selected_positions':selected})
    return {'pool_size':pool,'token_budget_for_complete_pools':budget,'cards':cards,'queries':outputs}

class PrefixCache:
    """Stores raw history and recomputes cards. This is a correctness example, not an optimized cache."""
    def __init__(self,pool,budget):
        self.pool=pool;self.budget=budget;self.keys=[];self.gates=[];self.queries=[];self.mask=[]
    def append(self,key,gate,query,valid):
        self.keys.append(key);self.gates.append(gate);self.queries.append(query);self.mask.append(valid)
        return causal_batch(self.keys,self.gates,self.queries,self.mask,self.pool,self.budget)['queries'][-1]

def selection_metrics(keys,query,positions,budget):
    scores=[sum(a*b for a,b in zip(k,query))/math.sqrt(len(query)) for k in keys]
    probabilities=softmax(scores);teacher=sorted(range(len(keys)),key=lambda i:(-scores[i],i))[:min(budget,len(keys))]
    return {'teacher_top_positions':teacher,'teacher_top_recall':len(set(teacher)&set(positions))/len(teacher),
            'teacher_probability_mass':sum(probabilities[i] for i in positions),'selected_count':len(positions)}

def run():
    checks={'scenarios':0,'valid_queries':0,'padding_queries':0,'streaming_comparisons':0,
            'future_perturbation_comparisons':0,'padding_shift_comparisons':0}
    cases=[]
    for length,left,right,pool,mode in itertools.product(range(1,13),[0,1,3],[0,2],[1,2,4],['uniform','channel_weighted']):
        base=[[((i+1)*(j+3)%19-9)/4 for j in range(3)] for i in range(length)]
        bg=[[0.]*3 if mode=='uniform' else [((i*7+j*3)%11-5)/3 for j in range(3)] for i in range(length)]
        bq=[[((i+2)*(j+1)%13-6)/3 for j in range(3)] for i in range(length)]
        keys=[[999.]*3]*left+base+[[-999.]*3]*right
        gates=[[99.]*3]*left+bg+[[-99.]*3]*right
        queries=[[1.]*3]*left+bq+[[1.]*3]*right
        mask=[False]*left+[True]*length+[False]*right;budget=2*pool
        batch=causal_batch(keys,gates,queries,mask,pool,budget)
        unpadded=causal_batch(base,bg,bq,[True]*length,pool,budget)
        cache=PrefixCache(pool,budget)
        for t,record in enumerate(batch['queries']):
            streamed=cache.append(keys[t],gates[t],queries[t],mask[t])
            # Prefix preparation has no access to any future key or gate.
            assert streamed==record;checks['streaming_comparisons']+=1
            if not mask[t]:
                checks['padding_queries']+=1;assert not record['selected_positions'];continue
            checks['valid_queries']+=1
            selected=record['selected_positions']
            assert selected==sorted(set(selected)) and all(mask[i] and i<=t for i in selected)
            assert len(selected)<=budget+pool-1
            visible=t-left+1
            assert record['tail']==list(range(left+(visible//pool)*pool,t+1))
            assert set(record['tail'])<=set(selected)
            assert [i-left for i in selected]==unpadded['queries'][t-left]['selected_positions']
            checks['padding_shift_comparisons']+=1
            # Future values change dramatically, including incomplete groups, while prefix outputs must not.
            altered=[k if i<=t else [v+10000*(i+1) for v in k] for i,k in enumerate(keys)]
            ag=[g if i<=t else [-v+50 for v in g] for i,g in enumerate(gates)]
            changed=causal_batch(altered,ag,queries,mask,pool,budget)['queries'][t]
            assert changed==record;checks['future_perturbation_comparisons']+=1
        checks['scenarios']+=1
        cases.append({'length':length,'left_padding':left,'right_padding':right,'pool':pool,'mode':mode,
                      'queries':batch['queries']})
    assert checks=={'scenarios':432,'valid_queries':2808,'padding_queries':1008,'streaming_comparisons':3816,
                   'future_perturbation_comparisons':2808,'padding_shift_comparisons':2808}
    # Independent closed-form witnesses, not just agreement between two calls to the same routine.
    keys=[[1.,10.],[3.,20.],[5.,30.],[7.,40.]];query=[[1.,0.]]*4
    uniform=causal_batch(keys,[[0.,0.]]*4,query,[True]*4,4,4)
    gated=causal_batch(keys,[[math.log(7),0.]]+[[0.,0.]]*3,query,[True]*4,4,4)
    assert uniform['cards'][0]['vector']==[4.,25.]
    assert math.isclose(gated['cards'][0]['vector'][0],2.2,abs_tol=1e-14)
    assert gated['cards'][0]['vector'][1]==25.
    loss_keys=[[10.],[-10.],[0.],[0.],[1.],[1.],[1.],[1.]]
    loss_gates=[[math.log(7)]]+[[0.]]*7;retrieval=[]
    for direction in [1.,-1.]:
        row={'query':[direction],'modes':{}}
        for mode,g in [('uniform',[[0.]]*8),('fixed_gate',loss_gates)]:
            result=causal_batch(loss_keys,g,[[direction]]*8,[True]*8,4,4)
            positions=result['queries'][-1]['selected_positions']
            row['modes'][mode]={'selected_positions':positions,**selection_metrics(loss_keys,[direction],positions,4)}
        retrieval.append(row)
    assert retrieval[0]['modes']['uniform']['selected_positions']==[4,5,6,7]
    assert retrieval[0]['modes']['fixed_gate']['selected_positions']==[0,1,2,3]
    assert retrieval[1]['modes']['uniform']['selected_positions']==[0,1,2,3]
    assert retrieval[1]['modes']['fixed_gate']['selected_positions']==[4,5,6,7]
    ties=causal_batch([[1.]]*8,[[0.]]*8,[[1.]]*8,[True]*8,4,4)
    assert ties['queries'][-1]['selected_positions']==[0,1,2,3]
    allpad=causal_batch([[1.]]*3,[[0.]]*3,[[1.]]*3,[False]*3,4,8)
    assert not allpad['cards'] and all(not x['selected_positions'] for x in allpad['queries'])
    contract_cases=[
      ([[1.]],[[0.]],[[1.]],[True],0,4),([[1.]],[[0.]],[[1.]],[True],4,3),
      ([],[],[],[],4,4),([[1.]],[],[[1.]],[True],1,1),
      ([[1.]],[[0.,1.]],[[1.]],[True],1,1),([[float('nan')]],[[0.]],[[1.]],[True],1,1),
      ([[1.]],[[float('inf')]],[[1.]],[True],1,1),([[1.]],[[0.]],[[1.]],[1],1,1),
      ([[1.]]*3,[[0.]]*3,[[1.]]*3,[True,False,True],1,1),
      ([[1.]],[[0.]],[[1.]],[True],True,1)]
    rejections=[]
    for i,args in enumerate(contract_cases):
        try:causal_batch(*args)
        except ValueError as e:rejections.append({'case':i,'message':str(e)})
        else:raise AssertionError('invalid input accepted')
    future_keys=[[1.]]*4+[[2.],[100.],[100.],[100.]]
    future=causal_batch(future_keys,[[0.]]*8,[[1.]]*8,[True]*8,4,4)
    assert future['queries'][4]['selected_positions']==[0,1,2,3,4]
    return {'scope':'original index-card selection only; not the full GLM indexer or main attention',
      'checks':checks,'cases':cases,'closed_form_pooling':{'uniform':uniform['cards'][0],'channel_weighted':gated['cards'][0]},
      'retrieval_tradeoffs':retrieval,'future_group_witness':{'query_position':4,'raw_keys':future_keys,
        'causal_result':future['queries'][4],'unavailable_future_card_score':sum(x[0] for x in future_keys[4:])/4},
      'equal_score_tie_rule':'smaller group id first','equal_score_selected':ties['queries'][-1]['selected_positions'],
      'all_padding_result':allpad,'contract_rejections':rejections,
      'neural_model_calls':0,'upstream_code_execution':False,'backward_calls':0,'optimizer_steps':0,'GPU_calls':0}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,required=True);args=parser.parse_args()
    if not __debug__:parser.error('do not use -O; invariant checks are required')
    out=args.out.resolve()
    if out.exists():parser.error('output directory must not already exist')
    start=time.perf_counter();result=run();data=(json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode()
    out.mkdir(parents=True,exist_ok=False);(out/'results.json').write_bytes(data)
    provenance={'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
      'results_sha256':hashlib.sha256(data).hexdigest(),'python':platform.python_version(),'platform':platform.platform(),
      'command':sys.argv,'elapsed_seconds':time.perf_counter()-start,'third_party_dependencies':[]}
    (out/'provenance.json').write_bytes((json.dumps(provenance,ensure_ascii=False,indent=2)+'\n').encode())
    print(json.dumps({'checks':result['checks'],'result_bytes':len(data),'result_sha256':provenance['results_sha256']}))
if __name__=='__main__':main()
