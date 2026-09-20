"""Original finite enumeration / scalar checks and AST inspection; no Tinker import."""
from pathlib import Path
import ast, hashlib, json, math
ROOT=Path(__file__).resolve().parents[1]
C='1e53aa3d1cdd6389b3290c2574641eccc0503242'
SRC=ROOT/'.references/onpolicy-engineering/cookbook-source'/C/'tinker_cookbook'
rows=[]
def record(name,passed,**details):
    assert passed,name
    rows.append({'name':name,'passed':bool(passed),**details})
def kl(q,p):return sum(a*math.log(a/b) for a,b in zip(q,p))
def bern(p):return [1-p,p]
theta=.3
s=1/(1+math.exp(-theta)); p=.55
k2=[kl(bern(.2),bern(.8)),kl(bern(.7),bern(.4))]
local=s*(1-s)*math.log(s*(1-p)/((1-s)*p))
future=s*(1-s)*(k2[1]-k2[0]); full=local+future
def objective(t):
    z=1/(1+math.exp(-t))
    return kl(bern(z),bern(p))+(1-z)*k2[0]+z*k2[1]
eps=1e-6; fd=(objective(theta+eps)-objective(theta-eps))/(2*eps)
record('two_step_joint_KL_finite_difference',abs(full-fd)<1e-9,theta=theta,student_first_p1=s,teacher_first_p1=p,student_second_p1=[.2,.7],teacher_second_p1=[.8,.4],conditional_second_KL=k2,immediate_gradient=local,future_gradient=future,full_gradient=full,finite_difference=fd)
record('immediate_vs_joint_opposite_signs',local>0 and full<0,scope='original finite 2-step toy; no model training')
expect_score=0.; expect_future=0.; expect_total=0.
for a in [0,1]:
    qa=bern(s)[a]; score=a-s; kt=math.log(qa/bern(p)[a])
    expect_score+=qa*score*kt
    for b in [0,1]:
        qb=bern([.2,.7][a])[b]; pb=bern([.8,.4][a])[b]
        kt2=math.log(qb/pb)
        expect_future+=qa*qb*score*kt2
        expect_total+=qa*qb*score*(kt+kt2)
record('enumerated_score_function_local',abs(expect_score-local)<1e-14,value=expect_score)
record('enumerated_gamma1_joint',abs(expect_total-full)<1e-14,value=expect_total,future=expect_future)
q=bern(.3); teacher=bern(.8); samples=[math.log(a/b) for a,b in zip(q,teacher)]
record('negative_sample_positive_expected_KL',min(samples)<0 and kl(q,teacher)>0,sampled_values=samples,expected_KL=kl(q,teacher))
old=math.log(.3); teacher_lp=math.log(.8); k=old-teacher_lp
frozen=lambda x:math.exp(x-old)*k
live=lambda x:math.exp(x-old)*(x-teacher_lp)
frozen_fd=(frozen(old+eps)-frozen(old-eps))/(2*eps)
live_fd=(live(old+eps)-live(old-eps))/(2*eps)
record('stopgrad_per_sample_coefficient',abs(frozen_fd-k)<1e-9 and abs(live_fd-(k+1))<1e-9,frozen_derivative=frozen_fd,live_derivative=live_fd,note='derivative with respect to a sampled logprob coordinate; extra score term cancels only in exact on-policy conditional expectation')
mask=[0,1,0,1]; rewards=[0.,-1.,0.,-2.]
def future_sum(xs,gamma):
    return [sum(gamma**(u-t)*xs[u] for u in range(t,len(xs))) for t in range(len(xs))]
gamma0=future_sum(rewards,0); gamma05=future_sum(rewards,.5)
record('gamma0_preserves_action_mask',all(v==0 for m,v in zip(mask,gamma0) if not m),advantages=gamma0)
record('gamma05_leaks_to_nonactions',gamma05==[-.75,-1.5,-1.,-2.],mask=mask,rewards=rewards,advantages=gamma05,masked_fix=[a*m for a,m in zip(gamma05,mask)])
tree=ast.parse((SRC/'distillation/train_on_policy.py').read_text())
fn=next(n for n in tree.body if isinstance(n,ast.AsyncFunctionDef) and n.name=='incorporate_kl_penalty')
conditional=next(n for n in ast.walk(fn) if isinstance(n,ast.If) and ast.unparse(n.test)=='kl_discount_factor > 0')
record('AST_discount_not_remasked_in_branch',len(conditional.body)==1 and isinstance(conditional.body[0],ast.Assign),line=conditional.lineno,source=ast.unparse(conditional))
train=ast.parse((SRC/'rl/train.py').read_text())
remove=next(n for n in train.body if isinstance(n,ast.FunctionDef) and n.name=='_remove_mask')
record('AST_transport_removes_mask','if k != \'mask\'' in ast.unparse(remove),line=remove.lineno)
for name,expected in [('on_policy_distillation.py',False),('on_policy_multi_teacher.py',False),('on_policy_distillation_harbor_multi_turn.py',True)]:
    tree=ast.parse((SRC/'recipes/distillation'/name).read_text())
    config=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='CLIConfig')
    declared=any(isinstance(n,ast.AnnAssign) and ast.unparse(n.target)=='temperature' for n in config.body)
    call=next(n for n in ast.walk(tree) if isinstance(n,ast.Call) and ast.unparse(n.func)=='train_on_policy.Config')
    passed=any(k.arg=='temperature' for k in call.keywords)
    record('AST_temperature_'+name,declared and passed==expected,declared=declared,forwarded=passed,call_line=call.lineno)
opd=8.4e19+8.2e19; init_student=3.8e20; init_total=8.5e20+3.8e20
costs={'onpolicy_additional_flops':opd,'additional_ratio_without_offpolicy_teacher':1.5e21/opd,'additional_ratio_with_offpolicy_teacher':(3.4e21+1.5e21)/opd,'including_common_student_initialization':(init_student+1.5e21)/(init_student+opd),'including_common_teacher_and_student_initialization':(init_total+3.4e21+1.5e21)/(init_total+opd)}
record('cost_ratio_denominators',9<costs['additional_ratio_without_offpolicy_teacher']<9.1 and 29<costs['additional_ratio_with_offpolicy_teacher']<30,**costs,note='arithmetic on reported estimates; 2M offline performance extrapolated; ratios not measured local wall time')
record('training_units',150*512==76800 and 150*512*4==307200 and 20*256==5120,prompts=150*512,rollouts=150*512*4,self_distill_one_prompt_rollouts=20*256,current_SFT_128x3000=128*3000)
full_tokens=[10,11,20,21,30,31,40]; input_tokens=full_tokens[:-1]; targets=full_tokens[1:]
action_mask=[0,0,1,1,0,0,1][1:]
record('shift_reconstructs_teacher_sequence',input_tokens+[targets[-1]]==full_tokens and action_mask==[0,1,1,0,0,1],input=input_tokens,targets=targets,mask=action_mask,note='independent discrete shift illustration; does not execute renderer')
out={'schema':'onpolicy-independent-scalar-AST-v1','upstream_commit':C,'scope':'stdlib only; no upstream modules imported, no API, no model, no training','checks':rows,'count':len(rows),'all_passed':all(r['passed'] for r in rows),'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
p=ROOT/'research/reading/onpolicy-engineering-checks.json'
with p.open('x',encoding='utf-8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(out,ensure_ascii=False,indent=2))
