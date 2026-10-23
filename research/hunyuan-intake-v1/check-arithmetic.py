"""Original finite arithmetic, not model training or author benchmark reproduction."""
from pathlib import Path
from itertools import product
from fractions import Fraction
import math,json,random
D=Path(__file__).resolve().parent
cache=[]
for layers,share,heads,batch,tokens in product([1,2,3,4,64],[1,2,3],[1,2,8],[1,2],[1,17,262144]):
 owners={layer//share for layer in range(layers)}
 explicit=sum(2*heads*80*2*batch*tokens for _ in owners)
 formula=2*math.ceil(layers/share)*heads*80*2*batch*tokens
 assert explicit==formula
 cache.append({'layers':layers,'share':share,'kv_heads':heads,'batch':batch,'tokens':tokens,'bytes':formula})
selected={name:2*layers*heads*80*2*262144 for name,layers,heads in [('MHA',64,80),('GQA',64,8),('GQA_CLA2',32,8)]};assert selected['GQA_CLA2']==20*2**30 and Fraction(selected['GQA_CLA2'],selected['MHA'])==Fraction(1,20)
lr=[]
for n,x in product([1,2,4,8,16],[Fraction(1,8),Fraction(1,2),Fraction(1),Fraction(4),Fraction(16),Fraction(123,2),Fraction(64),Fraction(256)]):
 f=lambda z:2/(math.sqrt(1/float(z))+math.sqrt(float(z)))
 ratio=Fraction(n+x,1)/(math.sqrt(n)*(1+x));direct=f(x)/f(x/n);assert math.isclose(float(ratio),direct,rel_tol=1e-14)
 lr.append({'n':n,'B_over_Bnoise':float(x),'shared_over_specialized':direct})
assert math.isclose(next(r['shared_over_specialized'] for r in lr if r['n']==16 and r['B_over_Bnoise']==61.5),.31)
def route(choices,experts,capacity,seed):
 loads=[0]*experts;assigned=[];overflow=[]
 for token,e in enumerate(choices):
  if loads[e]<capacity:loads[e]+=1;assigned.append(e)
  else:assigned.append(None);overflow.append(token)
 spare=[e for e in range(experts) for _ in range(capacity-loads[e])];random.Random(seed).shuffle(spare)
 for token,e in zip(overflow,spare):assigned[token]=e;loads[e]+=1
 return assigned,loads,len(overflow)
cases=0;reassigned=0
for experts,n,capacity in product([2,3,4],range(1,6),[1,2,3]):
 for choices in product(range(experts),repeat=n):
  assigned,loads,initial_drop=route(choices,experts,capacity,17)
  assert max(loads)<=capacity and sum(loads)==sum(e is not None for e in assigned)
  assert sum(e is None for e in assigned)==max(0,n-experts*capacity)
  assert (assigned,loads,initial_drop)==route(choices,experts,capacity,17)
  cases+=1;reassigned+=initial_drop>sum(e is None for e in assigned)
report={'passed':True,'scope':'270layout counts,40LR formula comparisons andfinite teaching allocation oracle; no upstream/model execution','cache_cases':len(cache),'cache':cache,'selected_bf16_batch1_tokens262144':selected,'weights_bf16_total389B_bytes':389*10**9*2,'lr_cases':len(lr),'lr':lr,'lr_ambiguity':{'ratio':.31,'formula_implies_specialized_over_shared':1/.31,'paper_phrase':'scale down specialized','resolution':'unresolved; do not silently reverse ratio'},'routing_cases':cases,'routing_cases_with_reassignment':reassigned,'routing_contract':'Original input-order retention then seeded spare-slot shuffle; counts are not upstream implementation equivalence orquality','source_specific_flops_estimate_N52B_D7T':9.59*52e9*7e12+2.3e8*7e12,'model_runs':0,'GPU_runs':0}
(D/'arithmetic-check.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print({k:v for k,v in report.items() if k not in ['cache','lr']})
