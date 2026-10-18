"""Original finite exercise arithmetic; no model, optimizer, framework or GPU."""
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import hashlib
import json
import math
import traceback

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/unified-exercise-arithmetic-v1.json'


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def mse(a,b):
    return sum((x-y)**2 for x,y in zip(a,b))/len(a)


def representation():
    xs=[tuple(map(F,[0,0,2,2])),tuple(map(F,[2,2,0,0]))];p=[F(3,4),F(1,4)]
    assert {sum(x)/4 for x in xs}=={F(1)}
    mean=tuple(sum(p[k]*xs[k][i] for k in range(2)) for i in range(4))
    risk=lambda y:sum(p[k]*mse(xs[k],y) for k in range(2))
    assert mean==(F(1,2),F(1,2),F(3,2),F(3,2))
    assert risk(mean)==F(3,4) and risk(xs[0])==1
    random_risk=sum(p[i]*p[j]*mse(xs[i],xs[j]) for i,j in product(range(2),repeat=2))
    hit=sum(p[i]*p[j] for i,j in product(range(2),repeat=2) if xs[i]==xs[j])
    assert random_risk==F(3,2) and hit==F(5,8)
    # Check the expansion on vectors other than the minimizer, not only the stated answer.
    for y in product([F(-1),F(1,2),F(3)],repeat=4):
        assert risk(y)==risk(mean)+mse(mean,y)
    hit_rates=[F(3,4)*F(r,10)+F(1,4)*(1-F(r,10)) for r in range(11)]
    assert max(hit_rates)==F(3,4) and hit_rates.index(max(hit_rates))==10
    return dict(mean=mean,minimum_MSE=risk(mean),always_A_MSE=risk(xs[0]),
                independent_sample_MSE=random_risk,independent_sample_hit=hit,MAP_hit=max(hit_rates),
                squared_error_decomposition_vectors=81)


def softmax(z,indices=None):
    indices=list(range(len(z))) if indices is None else indices
    weights={i:math.exp(z[i]-max(z[k] for k in indices)) for i in indices}
    total=sum(weights.values())
    return [weights.get(i,0)/total for i in range(len(z))]


def vocab():
    z=[math.log(x) for x in [3,1,2,1,3]];mapping={0:3,1:4,2:2}
    target=mapping[1];whole=softmax(z);image=softmax(z,[2,3,4])
    full_loss=-math.log(whole[target]);image_loss=-math.log(image[target])
    assert math.isclose(whole[target],.3) and math.isclose(sum(whole[2:]),.6)
    assert math.isclose(image[target],.5)
    assert math.isclose(full_loss,-math.log(.6)+image_loss)
    gradients=[]
    errors=[]
    for indices,expected in [(None,[.3,.1,.2,.1,-.7]),([2,3,4],[0,0,1/3,1/6,-.5])]:
        f=lambda v:-math.log(softmax(v,indices)[target])
        g=[]
        for i in range(5):
            a=z.copy();b=z.copy();a[i]+=1e-6;b[i]-=1e-6
            g.append((f(a)-f(b))/(2e-6))
        error=max(abs(a-b) for a,b in zip(g,expected));assert error<2e-9
        gradients.append(g);errors.append(error)
    assert target==4 and target!=1
    return dict(target_joint_id=target,joint_probability=whole[target],image_probability=image[target],
                joint_CE=full_loss,image_CE=image_loss,finite_difference_gradients=gradients,max_errors=errors)


def attention():
    blocks={3:'A',4:'A',8:'B',9:'B'}
    correct=[[j<=i or (i in blocks and j in blocks and blocks[i]==blocks[j]) for j in range(13)] for i in range(13)]
    wrong=[[j<=i or (i in blocks and j in blocks) for j in range(13)] for i in range(13)]
    extra=[(i,j) for i,j in product(range(13),repeat=2) if wrong[i][j] and not correct[i][j]]
    assert sum(map(sum,correct))==93 and sum(map(sum,wrong))==97
    assert extra==[(3,8),(3,9),(4,8),(4,9)]
    assert [j for j in range(13) if correct[3][j]]==list(range(5))
    assert [j for j in range(13) if correct[6][j]]==list(range(7))
    assert [j for j in range(13) if correct[8][j]]==list(range(10))
    path=lambda m:any(m[3][k] and m[k][6] for k in range(13))
    assert not correct[3][6] and not path(correct)
    assert not wrong[3][6] and path(wrong)
    text={0:'t',1:'BOI',5:'u',6:'BOI',10:'v',11:'EOS'}
    image={3:-1,4:2,8:'epsilon_B0',9:'epsilon_B1'};ignored={2,7,12}
    assert len(text)==6 and len(image)==4
    assert set(text)|set(image)|ignored==set(range(13))
    assert not (set(text)&set(image) or set(text)&ignored or set(image)&ignored)
    x=[F(2),F(-1)];eps=[F(-1),F(2)];alpha=F(4,5);sigma=F(3,5)
    z=[alpha*a+sigma*b for a,b in zip(x,eps)]
    restored=[(a-sigma*b)/alpha for a,b in zip(z,eps)]
    assert z==[F(1),F(2,5)] and restored==x
    return dict(allowed_cells=93,wrong_allowed_cells=97,extra_cells=extra,
                two_layer_future_route_only_wrong=True,text_targets=text,image_target_positions=list(image),
                noisy_values=z,restored=restored,official_EOI_training_claim=False)


def discrete_sampling():
    prior={'A':F(2,3),'B':F(1,3)}
    def transition(a,b,q):
        if a=='M':return F(int(b=='M'))
        return 1-q if b==a else q if b=='M' else F(0)
    paths=[]
    for x0,x1,x2 in product(['A','B'],['A','B','M'],['A','B','M']):
        p=prior[x0]*transition(x0,x1,F(1,4))*transition(x1,x2,F(2,3))
        paths.append((x0,x1,x2,p))
    total=sum(p for a,b,c,p in paths if c=='M')
    assert total==F(3,4)
    posterior={b:sum(p for a,x,c,p in paths if c=='M' and x==b)/total for b in ['A','B','M']}
    a_total=sum(p for a,b,c,p in paths if a=='A' and c=='M')
    conditioned={b:sum(p for a,x,c,p in paths if a=='A' and c=='M' and x==b)/a_total for b in ['A','B','M']}
    assert list(posterior.values())==[F(4,9),F(2,9),F(1,3)]
    assert list(conditioned.values())==[F(2,3),F(0),F(1,3)]
    confidence=[.2,.2,.8,.9];strict=[i for i,v in enumerate(confidence) if v<sorted(confidence)[1]]
    changed=[.1,.2,.8,.9];strict_changed=[i for i,v in enumerate(changed) if v<sorted(changed)[1]]
    stable=sorted(range(4),key=lambda i:(confidence[i],i))[:1]
    assert strict==[] and strict_changed==[0] and stable==[0]
    probs={}
    for w,temp,expected in [(2,1,16/17),(2,2,4/5),(1,1,4/5),(0,1,1/2)]:
        p=softmax([w*math.log(4)/temp,0])
        assert math.isclose(p[0],expected,abs_tol=1e-14)
        probs[f'w={w},temperature={temp}']=p
    return dict(mask_probability=total,posterior_without_original=posterior,posterior_given_A=conditioned,
                strict_tie_remasked=strict,strict_non_tie_remasked=strict_changed,
                stable_alternative_remasked=stable,CFG_probabilities=probs,model_calls=0)


def reduction():
    theta=F(1,2);ys=[F(2),F(-1),F(-1),F(-1)]
    per=[2*(theta-y) for y in ys];global_g=sum(per)/4
    ranks=[per[0],sum(per[1:])/3]
    naive=sum(ranks)/2;weighted=(F(1,2)*ranks[0]+F(3,2)*ranks[1])/2
    micro=F(1,4)*ranks[0]+F(3,4)*ranks[1]
    assert per==[-3,3,3,3] and global_g==F(3,2) and naive==0 and weighted==micro==global_g
    f=lambda t:sum((t-float(y))**2 for y in ys)/4
    fd=(f(float(theta)+1e-6)-f(float(theta)-1e-6))/(2e-6)
    assert abs(fd-float(global_g))<1e-9
    first=[F(1),F(9)];second=[F(4)]*6
    image_mean=(sum(first)/len(first)+sum(second)/len(second))/2
    coordinate_mean=sum(first+second)/8
    assert image_mean==F(9,2) and coordinate_mean==F(17,4)
    sampling=[F(3,4),F(1,4)];weights=[F(2,3),F(2)]
    assert [p*w for p,w in zip(sampling,weights)]==[F(1,2),F(1,2)]
    gq=[F(1),F(0)];gg=[F(-2),F(1)];g=[(a+b)/2 for a,b in zip(gq,gg)]
    delta=[-F(1,10)*x for x in g];changes=[dot(gq,delta),dot(gg,delta)]
    assert changes==[F(1,20),F(-3,20)]
    assert sum(changes)/2==-F(1,20)==-F(1,10)*dot(g,g)
    return dict(global_gradient=global_g,naive_rank_gradient=naive,corrected_rank_gradient=weighted,
                micro_gradient=micro,finite_difference_gradient=fd,image_weighted_loss=image_mean,
                coordinate_weighted_loss=coordinate_mean,task_multipliers=weights,shared_gradient=g,
                first_order_loss_changes=changes,actual_training_run=False)


def evaluation_resource():
    q={'return_coverage':F(88,96),'parseable_coverage':F(80,96),'accuracy_all':F(64,96),'accuracy_parseable':F(64,80)}
    assert list(q.values())==[F(11,12),F(5,6),F(2,3),F(4,5)]
    r=[dict(expected=96,valid=96,mse=12),dict(expected=96,valid=24,mse=1)]
    eligible=[i for i,row in enumerate(r) if row['expected']==row['valid']]
    assert eligible==[0]
    # prompt color, actual image color, answer; score from the actual image.
    mixed=[('red','blue','blue'),('blue','blue','red')]
    g=[a==b for a,b,c in mixed];qa=[b==c for a,b,c in mixed]
    joint=sum(a and b for a,b in zip(g,qa))/2
    assert sum(g)/2==sum(qa)/2==.5 and joint==0
    n=[96*4*3,24*4*2,96];assert n==[1152,192,96] and sum(n)==1440 and sum(n)+6==1446
    successes=718+720;errors=1;missing=1
    assert successes+errors+missing==1440
    per=24*2*16*128*2*2;total=per*(40+576)
    assert per==393216 and total==242221056 and total//2**20==231 and total%2**20==0
    return dict(Q=q,R_eligible_indices=eligible,mixed_G=F(1,2),mixed_Q=F(1,2),mixed_joint=0,
                main_task_counts=n,preflight_plus_main=1446,worker_successes=successes,errors=errors,missing=missing,
                per_position_KV_bytes=per,assumed_positions=616,nominal_KV_bytes=total,nominal_KV_MiB=231,
                independent_two_GPU_aggregate_MiB=462,measured_memory=False)


def main():
    assert not OUT.exists()
    groups=[]
    for name,fn in [('E01_representation',representation),('E02_vocabulary',vocab),('E03_attention',attention),
                    ('E04_discrete_CFG',discrete_sampling),('E05_reduction',reduction),('E06_evaluation_resource',evaluation_resource)]:
        try:groups.append(dict(name=name,passed=True,observed=fn()))
        except Exception:groups.append(dict(name=name,passed=False,error=traceback.format_exc()))
    paths=[Path(__file__),ROOT/'research/reading/multimodal-unified-exercise-spec-v1.md',
           ROOT/'research/reading/multimodal-unified-exercises-v1.md']
    bindings=[]
    for path in paths:
        b=path.read_bytes()
        bindings.append(dict(path=path.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
    r=dict(passed=all(g['passed'] for g in groups),groups=groups,source_identities=bindings,
           scope='original finite arithmetic and enumeration only',pretrained_model_runs=0,optimizer_calls=0,
           GPU_used=False,dependency_installs=0,official_implementation_execution=False)
    OUT.write_text(json.dumps(r,ensure_ascii=False,indent=2,default=str)+'\n',encoding='utf-8')
    print(json.dumps(r,ensure_ascii=False,indent=2,default=str))
    return r['passed']


if __name__=='__main__':raise SystemExit(0 if main() else 1)
