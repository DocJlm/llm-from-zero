"""Independently compute row-minus-column totals, wins and order residuals."""
import json
from math import isclose
from run import HERE,compare

measured=json.loads((HERE/'comparisons.json').read_bytes())
checked=[]
for q in ('cups','hours'):
    view=compare(q)
    ids=list(view['answers'])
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
        assert isclose(b+o,pair['forward'],abs_tol=1e-9) and isclose(o-b,pair['reverse'],abs_tol=1e-9)
    checked.append(dict(prompt=q,ordered_pairs=len(rows),unordered_pairs=len(view['pairs']),order=view['order']))
print(json.dumps(checked,indent=2))
