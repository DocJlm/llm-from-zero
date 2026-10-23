"""Exact educational counterexamples; no model, judge API, training, or contest replay."""
from pathlib import Path
from fractions import Fraction as F
from itertools import product,permutations
from math import comb,sqrt,isclose,isfinite
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def pack(v):
 if isinstance(v,F):return {'fraction':str(v),'decimal':float(v)}
 if isinstance(v,dict):return {k:pack(x) for k,x in v.items()}
 if isinstance(v,(list,tuple)):return [pack(x) for x in v]
 return v
def square_solutions(m):
 # x^2-m^2*y^2=1-m^2; positive factors (my-x)(my+x)=m^2-1.
 pairs=[];solutions=[]
 for a in range(1,m*m):
  if (m*m-1)%a:continue
  b=(m*m-1)//a
  if a>b:continue
  x=F(b-a,2);y=F(a+b,2*m);pairs.append({'a':a,'b':b,'x':x,'y':y})
  if x.denominator==y.denominator==1 and x>1 and y>1:solutions.append([int(x),int(y)])
 return {'m':m,'factor_pairs':pairs,'solutions':solutions}
sq3=square_solutions(3);sq15=square_solutions(15)
assert not sq3['solutions'] and [26,2] in sq15['solutions']
assert F(5*5-1,2*2-1)==8 and F(26*26-1,2*2-1)==225
weights=[1,2,4,8,16,32];initial=[1]*6;op1=[0,3,1,1,1,1];op2=[0,1,1,1,1,1]
weighted=lambda s:sum(w*c for w,c in zip(weights,s))
assert [weighted(x)%2011 for x in [initial,op1,op2]]==[63,66,62]
source_math={'page31':{'printed_counterexample_rhs':F(24,3),'printed_lhs':9,'counterexample_is_false':True,'nine_nonrepresentability':sq3,'replacement_counterexample':{'n':225,'x':26,'y':2,'ratio':F(675,3)},'scope':'Refutes all odd squares being unlucky. Does not classify all positive n.'},'page29':{'two_to_five_mod2011':pow(2,5,2011),'minus_one_mod2011':(-1)%2011,'initial':initial,'legal_op1_j1':op1,'legal_op2_k1':op2,'ascending_weight_values':[weighted(x) for x in [initial,op1,op2]],'scope':'Refutes the stated invariant; does not decide reachability of the original enormous target.'},'blog_assert':{'half_in_endpoints':F(1,2) in [0,1],'half_in_closed_interval':0<=F(1,2)<=1}}
table4={
 'IMO-P1':[1,5,5,5,7,7,7,7,7,7,7], 'IMO-P2':[7]*11,
 'IMO-P3':[5]+[7]*10,'IMO-P4':[5]+[6]*8+[7]*2,'IMO-P5':[6]+[7]*10,'IMO-P6':[0]*11,
 'USAMO-P1':[7]*11,'USAMO-P2':[2]*8+[6]*3,'USAMO-P3':[6]*11,
 'USAMO-P4':[7]*11,'USAMO-P5':[7]*11,'USAMO-P6':[7]*11}
self_picks={'IMO':[7,7,7,7,7,0],'USAMO':[7,2,6,7,7,7]}
assert [sum(v) for v in self_picks.values()]==[35,36]
assert sum(v[4]==7 for v in table4.values())==8
table_check={'transcription_source':'PDF v1 p26 Table4, visually checked; not original run logs','trajectories':table4,'self_picks':self_picks,'final_oracle_totals':{name:sum(v[-1] for k,v in table4.items() if k.startswith(name+'-')) for name in ['IMO','USAMO']},'perfect_by_R4':8,'p20_prose_claim':9,'first_perfect_round':{k:next((i for i,x in enumerate(v) if x==7),None) for k,v in table4.items()},'conflicts':['IMO-P4 Table4 first7 atR9; A.2 saysR10','USAMO-P6 Table4 already7 atR0; A.2 saysfirst7 atR4','Figure8 is two side-by-side contests, not top aggregate and bottom trajectories as caption says','Blog/PDF Figure8 visibly has IMO-P1 first7 atR3 and USAMO-P2 6 atR7; Table4 saysR4/R8. Do not silently reconcile.']}
independent=[]
for p,k in product([F(1,20),F(1,10),F(1,4),F(1,2)],[1,2,3,4]):
 total=F(0);all_accept=F(0);patterns=[]
 for bits in product([False,True],repeat=k):
  probability=F(1)
  for bit in bits:probability*=p if bit else 1-p
  total+=probability
  if all(bits):all_accept+=probability
 assert total==1 and all_accept==p**k
 independent.append({'per_judge_false_accept':p,'judges':k,'independent_false_accept':all_accept,'fully_correlated_false_accept':p})
mixtures=[{'shared_failure_mix':rho,'false_accept':rho*F(1,10)+(1-rho)*F(1,10)**4} for rho in [F(0),F(1,4),F(1,2),F(3,4),F(1)]]
candidate_alarm=[]
for n,q in product([2,4,8,32],[F(1,10000),F(1,100),F(1,10)]):
 sum_tail=sum((F(comb(n,i))*q**i*(1-q)**(n-i) for i in range(2,n+1)),F(0))
 closed=1-(1-q)**n-n*q*(1-q)**(n-1);assert sum_tail==closed
 candidate_alarm.append({'all_candidates_invalid':True,'candidates':n,'candidate_false_accept':q,'at_least_two_false_accepts_independent':closed,'fully_shared_error_alarm':q})
confusion={'invalid':80,'valid':20,'false_accept':8,'true_accept':18,'joint_false_accept_share':F(8,100),'conditional_false_positive_rate':F(8,80),'false_discovery_rate':F(8,26),'scope':'Original toy counts. These are three different denominators.'}
def stats(rs,tau):
 mean=sum(rs,F(0))/len(rs);variance=sum(((x-mean)**2 for x in rs),F(0))/len(rs);std=sqrt(float(variance));return {'mean':mean,'variance':variance,'std':std,'threshold':float(tau),'keep':std>tau}
r=[F(49,100),F(1,2),F(51,100),F(1,2)];unit=stats(r,F(2,100));scaled_wrong=stats([x*7 for x in r],F(2,100));scaled_right=stats([x*7 for x in r],F(14,100))
assert not unit['keep'] and scaled_wrong['keep'] and not scaled_right['keep']
score_scaling={'unit':unit,'scaled_scores_same_threshold':scaled_wrong,'scaled_scores_scaled_threshold':scaled_right,'population_std_not_variance':True}
verdicts=['no_errors','minor_gaps','has_errors','fundamentally_wrong'];reward_rows=[]
for gold,pred,localization,description in product(range(4),range(4),[F(0),F(1,2),F(1)],[F(0),F(1,2),F(1)]):
 distance=abs(gold-pred);rv=F(1) if distance==0 else F(1,2) if distance==1 else F(0);re=(localization+description)/2;total=F(7,10)*re+F(3,10)*rv;assert 0<=total<=1
 reward_rows.append({'gold':verdicts[gold],'predicted':verdicts[pred],'localization':localization,'description':description,'error_reward':re,'verdict_reward':rv,'total':total})
def win(a,b):return a if (a,b) in [('A','B'),('B','C'),('C','A')] else b
brackets=[{'order':list(p),'winner':win(win(p[0],p[1]),p[2])} for p in permutations('ABC')]
assert {x['winner'] for x in brackets}==set('ABC')
budgets=[]
for n,m,rounds,kv,kr in product([4,32],[1,4],[0,1,10],[1,4],[1,3]):
 candidates=n+2*m*rounds;rank_votes=3*kr;calls=candidates*(1+kv+1)+rank_votes
 budgets.append({'initial':n,'parents':m,'rounds':rounds,'verifier_samples':kv,'ranker_votes':kr,'candidates_if_full_rounds':candidates,'generator_calls':n,'refiner_calls':2*m*rounds,'verifier_calls':candidates*kv,'summary_calls':candidates,'tournament_calls_for_four':rank_votes,'total_calls':calls})
typical=next(x for x in budgets if (x['initial'],x['parents'],x['rounds'],x['verifier_samples'],x['ranker_votes'])==(32,4,10,4,3));assert typical['total_calls']==681 and typical['candidates_if_full_rounds']==112
report={'passed':True,'source_math':source_math,'source_table_check':table_check,'independent_error_enumerations':independent,'correlated_error_mixtures':mixtures,'early_stop_alarm':candidate_alarm,'valid_candidate_rejected_with_four_90pct_judges':1-F(9,10)**4,'confusion_denominators':confusion,'reward_scale':score_scaling,'verdict_rewards':reward_rows,'nontransitive_tournaments':brackets,'budget_scenarios':budgets,'typical_budget':typical,'counts':{'independent_judge_cases':len(independent),'mixture_cases':len(mixtures),'early_stop_cases':len(candidate_alarm),'verdict_reward_cases':len(reward_rows),'tournament_brackets':len(brackets),'budget_cases':len(budgets)},'scope':'Original exact arithmetic and source consistency checks. No new model or grader calls, no empirical error-rate estimate, no original contest-solution validation.'}
p=D/'arithmetic-check.json';assert not p.exists();p.write_text(json.dumps(pack(report),ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'passed':True,'counts':report['counts'],'source_counterexample_rhs':8,'replacement_odd_square':225,'typical_budget_calls':681,'new_model_calls':0}))
