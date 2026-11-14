"""Recount by set membership and compare with a two-term softmax for all records."""
import math
from itertools import product
from run import cards, evaluate, probability, QUESTIONS

records = cards()
assert len(records) == len({r['id'] for r in records}) == 6
for q in QUESTIONS:
    positive = {r['id'] for r in records if r['labels'][q]}
    assert len(positive) == 3
    for threshold, equal in product((.25,.5,.75,.95), (False,True)):
        result = evaluate(records,q,threshold,equal)
        predicted = set()
        for c,row in zip(records,result['rows']):
            a,b = c['logits'][q]
            softmax = math.exp(a)/(math.exp(a)+math.exp(b))
            assert math.isclose(row['score'], softmax, rel_tol=1e-12)
            assert math.isclose(probability(a+800,b+800), softmax, rel_tol=1e-12)
            if softmax > threshold or (equal and softmax == threshold):
                predicted.add(c['id'])
        tp, fp, fn = len(positive & predicted),len(predicted-positive),len(positive-predicted)
        assert result['counts']==dict(tp=tp,fp=fp,fn=fn,tn=6-len(positive|predicted))
        assert result['recall']==tp/len(positive)
        assert result['precision']==(tp/len(predicted) if predicted else None)
        assert result['f1']==2*tp/(len(positive)+len(predicted))
assert probability(-1000,0)==0 and probability(1000,0)==1
print('Two questions, four thresholds, two tie rules, 96 row decisions and shifted logits checked.')
