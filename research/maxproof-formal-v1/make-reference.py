"""Enumerate Bernoulli bit patterns exactly; use a separate bracket winner oracle."""
from pathlib import Path
from fractions import Fraction as F
from itertools import product
import json
D=Path(__file__).resolve().parent;probability=[];selection=[]
for p,q,k,alpha,rule in product([F(1,20),F(1,10),F(1,5)],[F(4,5),F(9,10),F(19,20)],range(1,7),[F(0),F(1,4),F(1,2),F(1)],['all','majority']):
 threshold=k if rule=='all' else k//2+1
 def accepted(x):
  total=F(0)
  for bits in product([0,1],repeat=k):
   if sum(bits)<threshold:continue
   probability=F(1)
   for bit in bits:probability*=x if bit else 1-x
   total+=probability
  return total
 independent_wrong=accepted(p);independent_good=accepted(q);wrong=alpha*p+(1-alpha)*independent_wrong;good=alpha*q+(1-alpha)*independent_good
 probability.append({'input':{'p':float(p),'q':float(q),'k':k,'shared':float(alpha),'rule':rule},'threshold':threshold,'falseAccept':float(wrong),'goodAccept':float(good),'falseReject':float(1-good),'independentWrong':float(independent_wrong),'independentGood':float(independent_good),'expectedWrongPer10000':float(wrong*10000),'expectedRejectedGoodPer10000':float((1-good)*10000),'calls':k,'exact':{'falseAccept':str(wrong),'goodAccept':str(good)}})
for pool,aggregate,selector,repair,bracket in product(['all','bc','ad'],['endpoint','mean','min'],['score','style','bracket'],['none','coefficient','goal'],['ABCD','ACBD','ADBC']):
 repaired=repair=='coefficient';ids={'all':'ABCD','bc':'BC','ad':'AD'}[pool];votes={'A':[F(1),F(1),F(3,4)],'B':[F(1),F(1) if repaired else F(1,4),F(1)],'C':[F(1),F(0),F(1)],'D':[F(1),F(1),F(1,2)]};truth={'A':True,'B':repaired,'C':False,'D':True}
 scores={i:votes[i][0] if aggregate=='endpoint' else sum(votes[i])/3 if aggregate=='mean' else min(votes[i]) for i in ids}
 if selector=='score':winner=sorted(ids,key=lambda i:(-scores[i],i))[0]
 elif selector=='style':winner=next(i for i in 'BCAD' if i in ids)
 else:winner={'bc':'B','ad':'D'}.get(pool,{'ABCD':'D','ACBD':'A','ADBC':'B'}[bracket])
 valid=[i for i in ids if truth[i]];structures={('steps' if i in 'AB' else 'expand') for i in valid}
 selection.append({'input':{'pool':pool,'aggregate':aggregate,'selector':selector,'repair':repair,'bracket':bracket},'ids':list(ids),'scores':{i:float(scores[i]) for i in ids},'truth':{i:truth[i] for i in ids},'selected':winner,'selectedValid':truth[winner],'poolHasValid':bool(valid),'validCount':len(valid),'distinctValidStructures':len(structures),'selectionLoss':int(bool(valid) and not truth[winner]),'repairAccepted':repaired,'repairRejected':repair=='goal'})
assert len(probability)==432 and len(selection)==243
assert sum([2*3,(2+3)*1,1])==12
with (D/'arithmetic-reference.json').open('x',encoding='utf8',newline='\n') as f:json.dump({'probability':probability,'selection':selection,'scope':'Exact finite teaching reference; no model outcomes','binomial_computation':'Enumerate 2^k Bernoulli patterns using rational arithmetic','bracket_oracle':'Explicit three full-pool results and two subset results'},f,ensure_ascii=False,indent=2);f.write('\n')
print({'probability_states':len(probability),'selection_states':len(selection)})
