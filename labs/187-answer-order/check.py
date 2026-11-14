"""Independently compute row-minus-column totals, wins and order residuals."""
import json
import hashlib
import struct
from math import isclose
from run import HERE,compare

measured=json.loads((HERE/'comparisons.json').read_bytes())
scalar=json.loads((HERE/'scalar.json').read_bytes())
assert hashlib.sha256((HERE/'prompts.json').read_bytes()).hexdigest()==scalar['prompts_sha256']
assert len(scalar['rows'])==8
checked=[]
for q in ('cups','hours'):
    view=compare(q)
    ids=list(view['answers'])
    samples=[r for r in scalar['rows'] if r['prompt']==q]
    assert sorted(r['answer'] for r in samples)==sorted(ids)
    for r in samples:
        tokens=r['input_ids']
        assert hashlib.sha256(struct.pack('<'+'I'*len(tokens),*tokens)).hexdigest()==r['ids_sha256']
        assert abs(r['score']-r['recomputed_score'])<1e-5 and abs(r['score']-r['batch_score'])<1e-4
    rows=[r for r in measured if r['prompt']==q]
    assert {(r['left'],r['right']) for r in rows}=={(a,b) for a in ids for b in ids} and len(rows)==16
    for r in rows:
        assert r['tokens']==r['source_tokens']+r['left_tokens']+r['right_tokens']
        assert abs(r['left_head']-r['right_head']-r['margin'])<.00002
    for a in ids:
        as_left=[r['margin'] for r in rows if r['left']==a and r['right']!=a]
        as_right=[r['margin'] for r in rows if r['right']==a and r['left']!=a]
        want=sum(as_left)-sum(as_right)
        wins=sum(n>0 for n in as_left)+sum(n<0 for n in as_right)
        assert isclose(want,view['totals'][a]['max_logits'],abs_tol=1e-9)
        assert wins==view['totals'][a]['max_wins']
    for pair in view['pairs']:
        b,o=pair['balanced'],pair['order_offset']
        assert pair['scalar_difference']==view['scalar_scores'][pair['left']]-view['scalar_scores'][pair['right']]
        assert isclose(b+o,pair['forward'],abs_tol=1e-9) and isclose(o-b,pair['reverse'],abs_tol=1e-9)
    checked.append(dict(prompt=q,ordered_pairs=len(rows),unordered_pairs=len(view['pairs']),order=view['order']))
print(json.dumps(checked,indent=2))
