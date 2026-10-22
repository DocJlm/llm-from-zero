"""Exact Fraction reference for browser states; no model, RNG or backward calls."""
from fractions import Fraction as F
from math import comb,ceil
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent
original=json.loads((R/'labs/130-glmv-curriculum-sampling/results/reference-v1.json').read_bytes())
def tail(m,q):return sum((F(comb(m,n))*q**n*(1-q)**(m-n) for n in range(8,m+1)),F(0))
states=[]
for row in original['probability_grid']:
 p=F(row['p']);k=row['k'];q=F(row['useful_probability']['exact'])
 minimum=next((m for m in range(1,129) if tail(m,q)>=F(95,100)),None) if q else None
 for m in [8,10,11,32]:
  states.append({'p':float(p),'k':k,'m':m,'q':float(q),'expected':float(m*q),'probability':float(tail(m,q)),
   'min95':minimum,'expectationBudget':ceil(8/q) if q else None,'answersPerRetained':float(k/q) if q else None,
   'histogram':[{'correct':n,'probability':float(F(comb(k,n))*p**n*(1-p)**(k-n)),'retained':0<n<k} for n in range(k+1)]})
curr=[]
for k in [1,2,4,8]:
 qs=[1-p**k-(1-p)**k for p in [F(0),F(1,10),F(1,2),F(9,10)]];total=sum(qs)
 for tr in original['ema_trace']:
  curr.append({'k':k,'step':tr['step'],'defined':bool(total),
   'shares':[float(q/total) if total else None for q in qs],
   'q':[float(q) for q in qs],
   'ratio':tr['next_expansion_ema_of_capped_ratios']['decimal'],
   'inverse':tr['inverse_of_ema_valid_fraction']['decimal'],
   'attempts':tr['next_attempted_groups'],'capped':tr['cap_used']})
result={'pool':states,'curriculum':curr,'scope':'80 finite-budget states from existing exact q values plus Fraction binomial sums;24 curriculum states;no original CLI rerun',
 'sources':[{**r,'unchanged':hashlib.sha256((R/r['path']).read_bytes()).hexdigest()==r['sha256']} for r in json.loads((O/'lab-before.json').read_bytes())]}
assert all(v['unchanged'] for v in result['sources'])
out=O/'ui-reference-v1.json';assert not out.exists();out.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'pool_states':len(states),'curriculum_states':len(curr),'original_scientific_files_unchanged':5}))
