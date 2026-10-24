"""Exact rational two-candidate/anchor/EOS/budget proof, plus source primitives.
No neural model or stochastic simulation is used to manufacture a curve.
"""
import argparse
from fractions import Fraction as F
from collections import defaultdict
import torch
import sampling,codec
from common import new_dir,write_json,require
TOKENS=(49,50,codec.EOS)
def normal(values):return {t:F(v,sum(values)) for t,v in zip(TOKENS,values)}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);a=ap.parse_args();out=new_dir(a.out);checks=[]
 def proof_case(name,baseP,baseQ):
  def p(prefix):return baseP[len(prefix)%len(baseP)] if not prefix or prefix[-1]!=50 else baseP[(len(prefix)+1)%len(baseP)]
  def q(prefix):return baseQ[len(prefix)%len(baseQ)] if not prefix or prefix[-1]!=49 else baseQ[(len(prefix)+1)%len(baseQ)]
  def ordinary(prefix,budget):
   if budget==0 or prefix and prefix[-1]==codec.EOS:return {():F(1)}
   dist=defaultdict(F)
   for t,w in p(prefix).items():
    if w:
     for tail,z in ordinary(prefix+(t,),budget-1).items():dist[(t,)+tail]+=w*z
   return dict(dist)
  def proposals(prefix,k):
   if k==0 or prefix[-1]==codec.EOS:return [((),(),F(1))]
   dist=[];qq=q(prefix)
   for t,w in qq.items():
    if w:
     for tail,qs,z in proposals(prefix+(t,),k-1):dist.append(((t,)+tail,(qq,)+qs,w*z))
   return dist
  def verify(prefix,ds,qs,left):
   result=defaultdict(F)
   def visit(i,emitted,weight):
    if emitted and emitted[-1]==codec.EOS:result[emitted]+=weight;return
    if i==len(ds):
     if len(emitted)==left:result[emitted]+=weight
     else:
      for t,w in p(prefix+emitted).items():
       if w:result[emitted+(t,)]+=weight*w
     return
    pp=p(prefix+emitted);qq=qs[i];t=ds[i];accept=min(F(1),pp[t]/qq[t])
    if accept:visit(i+1,emitted+(t,),weight*accept)
    if accept<1:
     rr={x:max(pp[x]-qq[x],F(0)) for x in TOKENS};den=sum(rr.values());require(den>0,'Residual domain')
     for x,w in rr.items():
      if w:result[emitted+(x,)]+=weight*(1-accept)*w/den
   visit(0,(),F(1));return result
  def cycles(prefix,budget,k):
   if not budget or prefix and prefix[-1]==codec.EOS:return {():F(1)}
   result=defaultdict(F)
   for anchor,aw in p(prefix).items():
    if not aw:continue
    if anchor==codec.EOS or budget==1:result[(anchor,)]+=aw;continue
    for ds,qs,dw in proposals(prefix+(anchor,),min(k,budget-1)):
     for emitted,ew in verify(prefix+(anchor,),ds,qs,budget-1).items():
      first=(anchor,)+emitted
      for tail,tw in cycles(prefix+first,budget-len(first),k).items():result[first+tail]+=aw*dw*ew*tw
   return dict(result)
  for k in [1,2]:
   for budget in [1,2,3,4]:
    got=cycles((),budget,k);expected=ordinary((),budget);require(got==expected and sum(got.values())==1,name);checks.append({'case':name,'depth':k,'budget':budget,'terminal_sequences':len(got),'exact_fraction_equality':True})
  return p,q
 cases=[('unequal',[normal([5,3,2]),normal([1,6,3])],[normal([2,6,2]),normal([7,1,2])]),('equal',[normal([5,3,2])],[normal([5,3,2])]),('onehot-draft',[normal([5,3,2]),normal([0,6,4])],[normal([1,0,0])]),('zero-target',[normal([0,1,0]),normal([2,0,1])],[normal([1,1,1]),normal([0,1,0])])]
 primitive_checks=0
 for name,pp,qq in cases:
  proof_case(name,pp,qq)
  for p in pp:
   for q in qq:
    pt=torch.zeros(codec.VOCAB,dtype=torch.float64);qt=pt.clone()
    for t in TOKENS:pt[t]=float(p[t]);qt[t]=float(q[t])
    for t in TOKENS:
     if q[t]:
      for u in [F(0),F(1,3),F(999,1000)]:require(sampling.acceptance(pt,qt,t,float(u))==(u<min(F(1),p[t]/q[t])),'Source acceptance');primitive_checks+=1
    rr={t:max(p[t]-q[t],F(0)) for t in TOKENS}
    if sum(rr.values()):
     got=sampling.residual(pt,qt);expected=torch.zeros_like(pt)
     for t in TOKENS:expected[t]=float(rr[t]/sum(rr.values()))
     torch.testing.assert_close(got,expected,atol=1e-12,rtol=0);primitive_checks+=1
    else:
     try:sampling.residual(pt,qt)
     except ValueError:primitive_checks+=1
     else:raise AssertionError('Zero residual')
 report={'passed':True,'exact_cases':checks,'exact_case_count':len(checks),'source_primitive_checks':primitive_checks,'neural_forwards':0,'optimizer_updates':0,'scope':'Rational algorithm proof and actual acceptance/residual primitives; finite PRNG/GPU performance not measured'};write_json(out/'results.json',report);print({k:report[k] for k in ['passed','exact_case_count','source_primitive_checks','neural_forwards']})
if __name__=='__main__':main()
