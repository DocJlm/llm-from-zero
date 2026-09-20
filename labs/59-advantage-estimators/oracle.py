"""Independent standard-library oracle: closed forms and finite sums, no torch.

No import from mechanisms. Inputs deliberately fixed by the reviewed design.
"""
from fractions import Fraction as F
import math

PATHS = ["AA","AB","BA","BB"]
MASS = [F(1,4),F(1,12),F(1,6),F(1,2)]
REWARD = [(1,3),(1,-1),(0,2),(0,0)]
ROOT_SCORE = [F(2,3),F(2,3),F(-1,3),F(-1,3)]
ERRORS = {"exact":[F(0),F(0),F(0)],"common-child-error":[F(3,10),F(2),F(2)],"asymmetric-error":[F(3,10),F(2),F(-1)]}


def baseline(b):
    # Coefficients independently derived from the four complete paths.
    second = F(50,27)-F(26,27)*b+F(2,9)*b*b
    return {"baseline":str(b),"samples":[str(s*(sum(r)-b)) for s,r in zip(ROOT_SCORE,REWARD)],"mean":"5/9","second_moment":str(second),"variance":str(second-F(25,81))}


def pairs():
    rows=[]
    for i,left in enumerate(PATHS):
        for j,right in enumerate(PATHS):
            difference=F(sum(REWARD[i])-sum(REWARD[j]))
            score_difference=ROOT_SCORE[i]-ROOT_SCORE[j]
            rows.append({"paths":[left,right],"probability":str(MASS[i]*MASS[j]),"self_mean":str(score_difference*difference/4),"leave_one_out":str(score_difference*difference/2)})
    return rows


def tree(gamma,lam,critic):
    e=ERRORS[critic]
    v0=F(1,3)+gamma+e[0]
    child=[F(2)+e[1],F(2)+e[1],F(1,2)+e[2],F(1,2)+e[2]]
    delta=[]; adv=[]; gs=[]
    for i,((r0,r1),vc,sc) in enumerate(zip(REWARD,child,ROOT_SCORE)):
        # Explicit two-step finite return form; not a backward recurrence.
        a0=F(r0)+gamma*(1-lam)*vc+gamma*lam*r1-v0
        a1=F(r1)-vc
        delta.append([F(r0)+gamma*vc-v0,a1]);adv.append([a0,a1])
        second_score=[F(1,4),F(-3,4),F(3,4),F(-1,4)][i]
        gs.append([sc*a0,second_score*a1 if i<2 else F(0),second_score*a1 if i>=2 else F(0)])
    mean=[sum(MASS[i]*gs[i][k] for i in range(4)) for k in range(3)]
    variance=sum(MASS[i]*(gs[i][0]-mean[0])**2 for i in range(4))
    return {"probabilities":MASS,"values":[v0,child[0],child[2]],"delta":delta,"advantage":adv,"gradient_samples":gs,"mean_no_time_weight":mean,"mean_start_discounted":[mean[0],gamma*mean[1],gamma*mean[2]],"root_variance":variance}


def closed_gradient(gamma):
    # J = p + gamma * (p*(4qa-1)+(1-p)*2qb), differentiated wrt logits.
    return [F(2,9)*(1+F(3,2)*gamma),gamma/4,gamma/4]


def finite(rewards,values,next_values,bootstrap,trace,gamma,lam):
    """Explicit finite residual sum and k-step mixture; never recurse backward."""
    delta=[F(r)+gamma*b*n-v for r,v,n,b in zip(rewards,values,next_values,bootstrap)]
    advantages=[]; mixture=[]
    for start in range(len(rewards)):
        end=start
        while end+1<len(rewards) and trace[end]: end+=1
        count=end-start+1
        advantages.append(sum((gamma*lam)**j*delta[start+j] for j in range(count)))
        terms=[]
        for k in range(1,count+1):
            value=sum(gamma**j*F(rewards[start+j]) for j in range(k))-values[start]
            value+=gamma**k*bootstrap[start+k-1]*next_values[start+k-1]
            weight=(1-lam)*lam**(k-1) if k<count else lam**(k-1)
            terms.append(weight*value)
        mixture.append(sum(terms))
    return delta,advantages,mixture


def boundary(kind,lam):
    gamma=F(9,10);values=[F(3,2),F(1,2)]
    boot=[1,0 if kind=="terminal" else 1]
    delta,adv,mix=finite([1,2],values,[F(1,2),F(4)],boot,[1,0],gamma,lam)
    far=[F(14,5)+gamma**2*boot[1]*4,F(2)+gamma*boot[1]*4]
    return {"delta":delta,"advantage":adv,"lambda_target":[a+v for a,v in zip(adv,values)],"farthest_target":far},mix


def joined(name):
    boot=[1,0,0] if name=="wrong_zero_tail" else [1,1,0]
    trace=[1,1,0] if name=="wrong_trace" else [1,0,0]
    # The wrong-trace case is deliberately not a coherent single trajectory,
    # so its value-based telescoping mixture is not used as a valid oracle.
    delta,adv,_=finite([1,2,100],[F(3,2),F(1,2),F(7)],[F(1,2),F(4),F(0)],boot,trace,F(9,10),F(4,5))
    return {"delta":delta,"advantage":adv}


def actor():
    paths=["AA","AB","AA","BA","BB","BA","BB","BB"]
    probs=[F(1,3),F(3,4),F(1,4)]
    selected_adv=[];gradient=[F(0)]*3;states=[];actions=[];values=[];rewards=[];logps=[]
    table=tree(F(9,10),F(4,5),"exact")
    for path in paths:
        i=PATHS.index(path);state=[0,1 if path[0]=="A" else 2]
        act=[int(c=="A") for c in path];adv=table["advantage"][i]
        selected_adv.append(adv);states.append(state);actions.append(act)
        rewards.append(REWARD[i]);values.append([F(37,30),F(2) if i<2 else F(1,2)])
        logs=[]
        for t,(s,a) in enumerate(zip(state,act)):
            gradient[s]-=(F(a)-probs[s])*adv[t]*F(9,10)**t/8
            logs.append(math.log(float(probs[s] if a else 1-probs[s])))
        logps.append(logs)
    logits=[math.log(float(q/(1-q))) for q in probs]
    loss=fixed_loss(logits,states,actions,selected_adv)
    return {"paths":paths,"logits":logits,"states":states,"actions":actions,"rewards":rewards,"old_values":values,"advantages":selected_adv,"log_probs":logps,"time_weights":[1,F(9,10)],"loss":loss,"loss_gradient":gradient,"shape":[8,2],"optimizer_steps":0}


def fixed_loss(logits,states,actions,adv):
    total=0.
    for row_s,row_a,row_adv in zip(states,actions,adv):
        for t,(s,a,coefficient) in enumerate(zip(row_s,row_a,row_adv)):
            log_probability=-math.log1p(math.exp(-logits[s])) if a else -math.log1p(math.exp(logits[s]))
            total-=log_probability*float(coefficient)*.9**t/len(states)
    return total


def finite_difference():
    a=actor();rows=[];h=1e-6
    for coordinate in range(3):
        plus=a["logits"].copy();minus=plus.copy();plus[coordinate]+=h;minus[coordinate]-=h
        observed=(fixed_loss(plus,a["states"],a["actions"],a["advantages"])-fixed_loss(minus,a["states"],a["actions"],a["advantages"]))/ (2*h)
        rows.append({"coordinate":coordinate,"derivative":observed,"absolute_error":abs(observed-float(a["loss_gradient"][coordinate]))})
    return rows


def shared():
    z=math.log(1/3);p=1/4;coefficient=3-z;logp=math.log(p)
    gs=-coefficient*(1-p)
    return {"z":z,"probability_a":p,"coefficient":coefficient,"stopped_gradient":gs,"attached_gradient":gs+logp,"difference":logp,"log_probability":logp,"optimizer_steps":0}
