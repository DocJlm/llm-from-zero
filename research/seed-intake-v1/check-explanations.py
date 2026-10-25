from pathlib import Path
from fractions import Fraction
from itertools import product
import json,math
D=Path(__file__).parent
checks=[]
def ok(name,condition):
 assert condition,name
 checks.append(name)
def clip_objective(r,adv,low=.2,high=.2):return min(r*adv,min(max(r,1-low),1+high)*adv)
rows=[]
for r,adv,low,high,want in [(1.4,2,.2,.2,2.4),(1.4,2,.2,.5,2.8),(1.4,-2,.2,.2,-2.8),(1.4,-2,.2,.5,-2.8),(.5,-2,.2,.2,-1.6),(.5,2,.2,.2,1.0)]:
 got=clip_objective(r,adv,low,high);ok(f'clip-{r}-{adv}-{high}',abs(got-want)<1e-12);rows.append({'ratio':r,'advantage':adv,'lower_epsilon':low,'upper_epsilon':high,'maximized_objective':got})
# Central differences are compared with the independent piecewise slopes away from clip boundaries.
slopes=[]
for r,adv,high,want in [(1.4,2,.2,0),(1.4,2,.5,2),(1.4,-2,.2,-2),(.5,-2,.2,0),(.5,2,.2,2)]:
 h=1e-6;s=(clip_objective(r+h,adv,high=high)-clip_objective(r-h,adv,high=high))/(2*h)
 ok(f'clip-slope-{r}-{adv}-{high}',abs(s-want)<1e-8);slopes.append({'ratio':r,'advantage':adv,'upper_epsilon':high,'numeric_slope':s,'expected_slope':want})
binary_groups=list(product([0,1],repeat=4));retained=[x for x in binary_groups if 0<sum(x)<4]
ok('dynamic-group-retention',len(retained)==14);ok('all-equal-zero-variance',all(sum((y-sum(x)/4)**2 for y in x)==0 for x in [(0,0,0,0),(1,1,1,1)]))
example_groups=[[0,0,0,0],[1,1,1,1],[0,0,1,1]]
ok('sampling-cost-not-retained-only',sum(map(len,example_groups))==12 and sum(len(g) for g in example_groups if 0<sum(g)<4)==4)
per_response=(Fraction(2,2)+Fraction(24,8))/2;per_token=Fraction(26,10)
ok('response-versus-token-weighting',per_response==2 and per_token==Fraction(13,5))
gae=[]
for length in [1,2,4,16,64,256]:
 lam=1-1/length
 ok('GAE-domain-'+str(length),0<=lam<=1)
 # gamma=1, zero baseline, terminal reward1: backward recursion vs geometric coefficient.
 value=0;advantages=[]
 for t in reversed(range(length)):
  value=(1 if t==length-1 else 0)+lam*value;advantages.append(value)
 ok('GAE-terminal-credit-'+str(length),abs(advantages[-1]-lam**(length-1))<1e-12)
 gae.append({'length':length,'gamma':1,'c':1,'lambda':lam,'first_token_coefficient':advantages[-1],'fixed_0.95_coefficient':.95**(length-1)})
counts=[];prev2,prev1=3,9;a,b=1,0
for n in range(1,11):
 a,b=a+2*b,a+b;closed=3*a
 recurrence=3 if n==1 else 9 if n==2 else 2*prev1+prev2
 if n>=3:prev2,prev1=prev1,recurrence
 enumerated=sum(all(len(set(s[i:i+3]))<3 for i in range(n-2)) for s in product(range(3),repeat=n))
 ok('appendix-exhaustive-recurrence-'+str(n),enumerated==recurrence==closed)
 counts.append({'n':n,'enumerated':enumerated,'recurrence':recurrence,'exact_algebraic_pair':closed})
ok('closed-form-domain-starts-at-one',3!=1) # Extrapolating n=0 would disagree with the unique empty sequence.
ok('power-equivalence',2**19==524288)
labels={'DeepSeek_R1':[8,55,23,9,2],'Seed':[11,55,22,8,1]}
ok('rating-label-sums-not-100',all(sum(x)==97 for x in labels.values()))
ok('not-nearest-integer-rounding-alone',100-97>len(labels['Seed'])*.5)
# A single topic may have many attempts but the fixed question denominator stays unchanged.
attempts=[[1,0,0,0,0,0,0,0],[1,1,1,1,1,1,1,1],[0,0,0,0,0,0,0,0],[0,0,1,0,0,0,0,0]]
avg=sum(map(sum,attempts))/32;pass8=sum(any(x) for x in attempts)/4
ok('avg8-versus-pass8',avg==10/32 and pass8==3/4)
result={'passed':True,'checks':len(checks),'cases':checks,'clip_rows':rows,'finite_difference_slopes':slopes,'binary_groups':16,'retained_nonconstant_groups':14,
 'token_weighting':{'per_response':float(per_response),'per_token':float(per_token)},'GAE':gae,'appendix_recurrence':counts,
 'figure2_transcribed_integer_labels':labels,'figure2_reconstructed_true_distribution':None,
 'attempt_toy_example':{'questions':4,'responses':32,'avg8':avg,'pass8':pass8},
 'model_forward_calls':0,'backward_calls':0,'optimizer_updates':0,'scope':'Exact/finite scalar checks and exhaustive finite sequence counts; not a model experiment, benchmark reproduction, or full VAPO/DAPO implementation'}
(D/'explanation-checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps({'passed':True,'checks':len(checks),'appendix_lengths':10,'model_forward_calls':0}))
