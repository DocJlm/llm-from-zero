"""Original scalar diagnostics for reading M1; no model/trainer or upstream code."""
from fractions import Fraction as F
from pathlib import Path
import argparse,hashlib,itertools,json,math,sys,time
if sys.flags.optimize:raise SystemExit('Run without -O; assertions are part of these diagnostics')
ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);args=ap.parse_args();out=Path(args.out)
if out.exists():raise SystemExit('output already exists; no overwrite')
started=time.perf_counter()
def sigmoid(z):return 1/(1+math.exp(-z))
def taken(p,action):return p if action else 1-p
def mask(r,a,low=F(4,5),high=F(6,5)):
 return not ((a>0 and r>high) or (a<0 and r<low))
rows=[];maximum=0
for old,p,action,adv in itertools.product([F(1,50),F(1,5),F(1,2)],[F(1,100),F(1,20),F(1,4),F(1,2),F(4,5)],[0,1],[-1,0,1]):
 old_taken=taken(old,action);prob=taken(p,action);r=prob/old_taken;score=action-p;c=F(6,5);weight=min(r,c);z=math.log(float(p/(1-p)))
 exact_cispo=weight*adv*score;exact_ppo=r*adv*score if mask(r,adv) else F(0)
 wrong=adv*float(score)*(float(r)*(math.log(float(prob))+1) if r<c else float(c))
 # Freeze the weight for CISPO finite differences, exactly as stop-gradient requires.
 def cispo(x):return float(weight*adv)*math.log(taken(sigmoid(x),action))
 def ppo(x):
  ratio=taken(sigmoid(x),action)/float(old_taken);return min(ratio*adv,min(max(ratio,.8),1.2)*adv)
 def no_detach(x):
  pi=taken(sigmoid(x),action);return min(pi/float(old_taken),1.2)*adv*math.log(pi)
 fd={};analytic={'cispo':float(exact_cispo),'ppo':float(exact_ppo),'no_detach':wrong}
 assert abs(float(r)-1.2)>1e-4 and abs(float(r)-.8)>1e-4 # No central difference at a kink.
 for name,fn in [('cispo',cispo),('ppo',ppo),('no_detach',no_detach)]:
  h=1e-5;value=(fn(z+h)-fn(z-h))/(2*h);error=abs(value-analytic[name]);maximum=max(maximum,error);assert error<1e-8,(old,p,action,adv,name,error);fd[name]=value
 rows.append({'old_probability_action1':str(old),'current_probability_action1':str(p),'action':action,'advantage':adv,'ratio':str(r),'capped_ratio':str(weight),'cispo_logit_gradient_exact':str(exact_cispo),'ppo_logit_gradient_exact':str(exact_ppo),'no_detach_logit_gradient':wrong,'finite_difference':fd})
assert len(rows)==90
positive_rare=next(x for x in rows if x['old_probability_action1']=='1/50' and x['current_probability_action1']=='1/20' and x['action']==1 and x['advantage']==1)
assert positive_rare['cispo_logit_gradient_exact']=='57/50' and positive_rare['ppo_logit_gradient_exact']=='0'
inside=next(x for x in rows if x['old_probability_action1']=='1/5' and x['current_probability_action1']=='1/4' and x['action']==0 and x['advantage']==1)
# Separate uncapped p=0.1 case: forgetting detach reverses a positive update.
p=F(1,10);good=F(9,10);bad=float(good)*(1+math.log(float(p)));assert good>0 and bad<0
boundary=[{'ratio':str(r),'advantage':a,'mask':mask(r,a)} for r,a in [(F(6,5),1),(F(6,5)+F(1,1000000),1),(F(4,5),-1),(F(4,5)-F(1,1000000),-1),(F(2),-1),(F(1,2),1)]]
assert [x['mask'] for x in boundary]==[True,False,True,False,True,True]
lengths=[]
for pos,neg in itertools.product([1,2,4,8],repeat=2):
 token=F(pos-neg,pos+neg);sample=F(0);assert token==sum([F(1)]*pos+[F(-1)]*neg)/(pos+neg)
 lengths.append({'positive_length':pos,'negative_length':neg,'sum_advantage_under_token_mean':str(token),'sum_advantage_under_sample_then_token_mean':str(sample)})
assert next(x for x in lengths if x['positive_length']==2 and x['negative_length']==8)['sum_advantage_under_token_mean']=='-3/5'
# Enumerate a two-step tree. Only the state1 second-step Bernoulli logit is differentiated.
old_first=F(1,5);new_first=F(4,5);old_second=[F(3,10),F(2,5)];new_second=[F(3,5),F(7,10)];paths=[];true=token_only=prefix=F(0)
for first,second in itertools.product([0,1],repeat=2):
 old_prefix=taken(old_first,first);new_prefix=taken(new_first,first);op=old_prefix*taken(old_second[first],second);np=new_prefix*taken(new_second[first],second)
 reward=F(first*second);score=F(second)-new_second[first] if first else F(0);ratio=taken(new_second[first],second)/taken(old_second[first],second)
 true+=np*reward*score;token_only+=op*ratio*reward*score;prefix+=op*ratio*(new_prefix/old_prefix)*reward*score
 paths.append({'actions':[first,second],'old_path_probability':str(op),'new_path_probability':str(np),'second_token_IS':str(ratio),'prefix_IS':str(new_prefix/old_prefix),'reward':str(reward),'score_for_state1_logit':str(score)})
assert true==prefix==F(21,125) and token_only==F(21,500)
def stop_index(ps):
 count=0
 for i,p in enumerate(ps,1):
  if not 0<=p<=1:raise ValueError('probability outside [0,1]')
  count=count+1 if p>F(99,100) else 0
  if count>=3000:return i
 return None
stops=[stop_index([F(999,1000)]*2999),stop_index([F(999,1000)]*3000),stop_index([F(99,100)]*3000),stop_index([F(999,1000)]*2999+[F(99,100)]+[F(999,1000)]*3000)]
assert stops==[None,3000,None,6000]
x=[.01,.05,.2,.6];y=[v/2 for v in x];mx=sum(x)/4;my=sum(y)/4;cor=sum((a-mx)*(b-my) for a,b in zip(x,y))/math.sqrt(sum((a-mx)**2 for a in x)*sum((b-my)**2 for b in y));assert abs(cor-1)<1e-12
report={'passed':True,'scalar_cases':90,'finite_difference_comparisons':270,'max_absolute_derivative_error':maximum,'scalar_rows':rows,'positive_rare_token_example':positive_rare,'missing_stop_gradient_example':{'current_and_old_p':'.1','action':1,'advantage':1,'correct_gradient':str(good),'wrong_gradient':bad},'strict_boundary_masks':boundary,'length_cases':lengths,'length_scope':'Scalar coefficient mass, not a statement that actual model gradient vectors align; population-normalized group advantages +1/-1 are assumed. M1 late-stage combined formula is unpublished.','prefix_example':{'paths':paths,'on_policy_gradient':str(true),'token_IS_only_gradient':str(token_only),'token_and_prefix_IS_gradient':str(prefix),'scope':'Unclipped toy conditional weights do not correct changed prefix occupancy; not a failure benchmark of trained M1.'},'repetition_stop_indices':stops,'correlation_counterexample':{'x':x,'y':y,'pearson':cor,'per_token_ratio':[b/a for a,b in zip(x,y)],'max_absolute_error':max(abs(a-b) for a,b in zip(x,y))},'training_updates':0,'autograd_backwards':0,'GPU_calls':0,'upstream_code_executed':False}
out.mkdir(parents=True);data=(json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode();(out/'results.json').write_bytes(data)
provenance={'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'result_sha256':hashlib.sha256(data).hexdigest(),'python':sys.version,'duration_seconds':time.perf_counter()-started,'command':['python','-B','-X','utf8','run.py','--out',str(out)],'method':'Independent rational coefficients vs scalar central finite differences, no model training'}
(out/'provenance.json').write_text(json.dumps(provenance,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({k:report[k] for k in ['passed','scalar_cases','finite_difference_comparisons','max_absolute_derivative_error']}));print(json.dumps(provenance))
