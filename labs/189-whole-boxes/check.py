"""Check exact grading, missing or truncated boxes and the recorded decoding budget."""
from fractions import Fraction
import json
from run import final_box, numeric, results, HERE

assert final_box('no answer') is None
assert final_box(r'\boxed{5} then \boxed{4') is None
assert final_box(r'\boxed{2} then \boxed{\frac{37}{8}}')==r'\frac{37}{8}'
assert numeric(r'\frac{37}{8}')==numeric('4.625')==numeric('37/8')==Fraction(37,8)
assert all(numeric(s) is None for s in ('4.62 boxes','4+1','1/0',r'\frac{1}{0}',None))
record=json.loads((HERE/'outputs.json').read_bytes())
rows=record['records']
assert len(rows)==4 and len({r['id'] for r in rows})==4
for r in rows:
    # The inference engine counts the sampled EOS as a prediction; keep its actual token stream.
    assert r['predicted']==len(r['output_ids']) and r['predicted']<=record['max_new_tokens']
    assert len(r['input_ids'])+r['predicted']<=record['context']
    if r['stop']=='limit':assert r['predicted']==record['max_new_tokens']
    else:assert r['stop']=='eos'
assert 4*8<37<=5*8 and Fraction(37,8)*8==37
graded=results()
assert len(graded)==4 and all(r['exact_numeric'] for r in graded)
assert sum(r['literal_match'] for r in graded)==2
short=json.loads((HERE/'outputs-128.json').read_bytes())
assert short['max_new_tokens']==128 and record['max_new_tokens']==256
assert all(short[k]==record[k] for k in ('checkpoint','quant_revision','weight_sha256','tokenizer_revision','exe_sha256','temperature','seed','context'))
long_rows={r['id']:r for r in rows}
assert {r['id'] for r in short['records']}==set(long_rows) and len(short['records'])==4
for r in short['records']:
    longer=long_rows[r['id']]
    assert r['input_ids']==longer['input_ids'] and r['prompt']==longer['prompt']
    n=min(128,longer['predicted'])
    assert r['predicted']==n and r['output_ids']==longer['output_ids'][:n]
    assert r['stop']==('eos' if n<128 else 'limit')
short_scores=results(128)
assert sum(r['box'] is not None for r in short_scores)==sum(r['exact_numeric'] for r in short_scores)==1
assert sum(r['literal_match'] for r in short_scores)==0
print(json.dumps({128:short_scores,256:graded},ensure_ascii=False,indent=2))
