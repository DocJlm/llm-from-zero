"""Compare every score to the recorded CPU reference and independently verify restricted rankings."""
import json
from itertools import product
from run import HERE, MODES, POOLS, rank

data=json.loads((HERE/'representations.json').read_bytes())
expected={}
for pair in data['pairs']:
    qid,did=pair['query'],pair['document']
    vals=[pair['upstream_'+key] for key in ('dense','sparse','multi')]
    expected[qid,did]=dict(zip(('dense','sparse','multi'),vals,strict=True))
    expected[qid,did]['hybrid']=vals[0]+.3*vals[1]+vals[2]
rows=[]
for q,mode,pool in product(('Q1','Q2','Q3'), MODES, POOLS):
    lookup={did:values for (qid,did),values in expected.items() if qid==q}
    def sorted_ids(keys,field): return sorted(keys,key=lambda d:(-lookup[d][field],d))
    allow=set(lookup)
    if pool!='all':
        field,limit=pool.split('-')
        size=int(limit)
        dense=sorted_ids(lookup,'dense')[:size]
        sparse=sorted_ids(lookup,'sparse')[:size]
        allow={'dense':set(dense),'sparse':set(sparse),'union':set(dense+sparse)}[field]
    ref=sorted_ids(allow,mode)
    report=rank(q,mode,pool)
    assert ref==[r['document'] for r in report['ranking']]
    for r in report['ranking']:
        values=lookup[r['document']]
        assert all(abs(r[key]-values[key])<2e-5 for key in ('dense','sparse','multi'))
        assert abs(r['score']-values[mode])<2e-5
    rows.append(dict(query=q,pool=pool,mode=mode,target_present=report['target_present'],ranked=ref))
print(json.dumps(rows,indent=2))
