"""Check retained input identity, ties and score transforms across all 64 measured pairs."""
import hashlib
from itertools import product
import json
import math
import struct
from run import rank

output=[]
for model,q,layout,cap in product(('base','v2-m3'),('Q1','Q2'),('tail','front'),(48,256)):
    report=rank(model,q,layout,cap)
    rows=report['ranked']
    assert len(rows)==4 and len({r['notice'] for r in rows})==4
    for r in rows:
        ids=r['ids']
        assert len(ids)==r['tokens']==min(cap,r['full_tokens'])
        assert r['input_hash']==hashlib.sha256(struct.pack('<'+'I'*len(ids),*ids)).hexdigest()
        assert abs(r['logit']-r['batch_logit'])<.00012
        assert abs(r['logit']-math.log(r['sigmoid']/(1-r['sigmoid'])))<1e-8
        if r['decision_chars']==0:
            assert r['decision'] not in r['visible']
        if cap==256:
            assert r['decision'] in r['visible'] and r['decision_chars']==len(r['decision'])
    unique=len({r['input_hash'] for r in rows})
    if layout=='tail' and cap==48:
        assert unique==1 and len({r['logit'] for r in rows})==1
    else:
        assert unique==4
    assert [r['notice'] for r in rows]==[r['notice'] for r in sorted(rows,key=lambda r:(-r['sigmoid'],r['notice']))]
    output.append(dict(model=model,query=q,layout=layout,cap=cap,unique_inputs=unique,
                       ranking=[r['notice'] for r in rows],best_ties=[r['notice'] for r in rows if r['logit']==rows[0]['logit']]))
print(json.dumps(output,indent=2))
