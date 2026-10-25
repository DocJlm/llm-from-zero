"""Source-bound scalar checks. These are not neural training or VAPO replication."""
import math, sys
from pathlib import Path
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'labs/157-warehouse-route'))
from route_io import write_json
checks=[]
def check(name,condition,value):
    assert condition,name
    checks.append({'name':name,'value':value,'passed':True})
for length in [1,4,10,20,100,1000]:
    paper=1-1/(.05*length);ours=1-1/length
    check(f'lambda-domain-L{length}',(paper>=0)==(length>=20) and 0<=ours<1,{'paper_alpha_005':paper,'teaching_alpha_1':ours})
    finite=sum(ours**i for i in range(length))
    expected=length*(1-ours**length)
    check(f'finite-geometric-L{length}',math.isclose(finite,expected,rel_tol=1e-12),{'finite_sum':finite,'infinite_sum':length})

def gae(reward,values,lam):
    result=[0.]*len(reward);carry=0.
    for i in reversed(range(len(reward))):
        nxt=values[i+1] if i+1<len(values) else 0.
        carry=reward[i]+nxt-values[i]+lam*carry;result[i]=carry
    return result
for values in [[.1,.2,.4],[.9,-.1,.8],[0.,0.,0.]]:
    adv=gae([0.,0.,1.],values,1.)
    returns=[a+v for a,v in zip(adv,values)]
    check('lambda1-MC-telescope-'+str(values),all(math.isclose(x,1.) for x in returns),returns)
# Padding demonstration of the recurrence, not a claim about upstream callers.
clean=gae([0.,1.],[.2,.3],.95)
zero_pad=gae([0.,1.,0.],[.2,.3,0.],.95)
bad_pad=gae([0.,1.,0.],[.2,.3,5.],.95)
check('zero-padding-no-leak',all(math.isclose(x,y) for x,y in zip(clean,zero_pad)),[clean,zero_pad])
check('nonzero-padding-conditional-leak',not math.isclose(clean[0],bad_pad[0]),[clean,bad_pad])

def policy_loss(ratio,adv,low=.2,high=.28):
    return -min(ratio*adv,min(max(ratio,1-low),1+high)*adv)
def slope(ratio,adv):return (policy_loss(ratio+1e-6,adv)-policy_loss(ratio-1e-6,adv))/2e-6
for ratio,adv,want in [(1.,1.,-1.),(1.4,1.,0.),(.6,-1.,0.),(1.4,-1.,1.)]:
    actual=slope(ratio,adv);check(f'loss-slope-{ratio}-{adv}',math.isclose(actual,want,abs_tol=1e-8),actual)
parts=[[1.,1.],[3.,3.,3.,3.,3.,3.]]
token=sum(map(sum,parts))/sum(map(len,parts));seq=sum(sum(x)/len(x) for x in parts)/len(parts)
check('token-vs-response-denominator',token==2.5 and seq==2.,{'token':token,'response':seq})
check('group-sampling-budget',512*16==8192,8192)
table=[5,47,50,11,33,45,46,53,54,55,60]
check('table1-removal-deltas',[60-x for x in table[3:10]]==[49,27,15,14,7,6,5],[60-x for x in table[3:10]])
check('avg32-is-not-pass32',sum([1,0]*16)/32==.5 and any([1,0]*16),{'avg32':.5,'pass32':1})
write_json(Path(__file__).parent/'adoption-checks.json',{'checks':checks,'count':len(checks),'model_calls':0,'upstream_code_execution':False})
print(f'{len(checks)} scalar checks passed')
