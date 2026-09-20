"""Deterministic predeclared distillation arithmetic; standard library, no model training."""
from decimal import Decimal, localcontext
from hashlib import sha256
import json
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
FIX=ROOT/'research/reading/distillation-primary-mechanism-design.json'
OUT=ROOT/'research/reading/distillation-primary-arithmetic.json'
FIXSHA='d21e73d98a6886c765a9e576dc7c75eed06c3d40ce40282386180b59e2e57741'

def softmax(z,T=1.):
    a=[v/T for v in z];m=max(a);e=[math.exp(v-m) for v in a];s=math.fsum(e)
    return [v/s for v in e]

def kl(p,q):return math.fsum(x*math.log(x/y) for x,y in zip(p,q,strict=True))
def ce(p,q):return -math.fsum(x*math.log(y) for x,y in zip(p,q,strict=True))
def sigmoid(x):return 1/(1+math.exp(-x))
def gradient_from_probability(q,g):
    average=math.fsum(x*y for x,y in zip(q,g))
    return [p*(v-average) for p,v in zip(q,g)]

def loss_and_gradient(z,p,beta):
    q=softmax(z)
    if beta==0:return kl(p,q),[b-a for a,b in zip(p,q)]
    if beta==1:
        loss=kl(q,p)
        return loss,[b*(math.log(b/a)-loss) for a,b in zip(p,q)]
    m=[beta*a+(1-beta)*b for a,b in zip(p,q)]
    loss=beta*kl(p,m)+(1-beta)*kl(q,m)
    return loss,gradient_from_probability(q,[(1-beta)*math.log(b/c) for b,c in zip(q,m)])

def decimal_temperature_ce(student,teacher,T):
    # Independent high precision value evaluator avoids a T^2*entropy cancellation in finite differences.
    with localcontext() as ctx:
        ctx.prec=50
        t=Decimal(str(T))
        def distribution(xs):
            ex=[(Decimal(str(x))/t).exp() for x in xs];s=sum(ex)
            return [v/s for v in ex]
        p,q=distribution(teacher),distribution(student)
        return -t*t*sum(a*b.ln() for a,b in zip(p,q))

def joint(root,after):
    return {a+b:root[i]*after[a][j] for i,a in enumerate('AB') for j,b in enumerate('AB')}

def main():
    assert sha256(FIX.read_bytes()).hexdigest()==FIXSHA
    fixture=json.loads(FIX.read_text(encoding='utf-8'));checks=[]
    def check(name,condition,detail=None):
        assert condition,name
        checks.append({'name':name,'passed':True,'detail':detail})
    def near(a,b,tol=1e-10):return math.isclose(a,b,rel_tol=0,abs_tol=tol)
    temp=fixture['temperature'];rows=[]
    centered=lambda z:[x-math.fsum(z)/len(z) for x in z]
    z,v=temp['student_logits'],temp['teacher_logits'];zc,vc=centered(z),centered(v)
    limit=[(a-b)/len(z) for a,b in zip(zc,vc)]
    h=temp['finite_difference_step']
    for T in temp['temperatures']:
        p,q=softmax(v,T),softmax(z,T)
        grad=[T*(b-a) for a,b in zip(p,q)]
        fd=[]
        for j in range(len(z)):
            plus=list(z);minus=list(z);plus[j]+=h;minus[j]-=h
            with localcontext() as ctx:
                ctx.prec=50
                derivative=float((decimal_temperature_ce(plus,v,T)-decimal_temperature_ce(minus,v,T))/(2*Decimal(str(h))))
            fd.append(derivative)
        errors=[abs(a-b) for a,b in zip(grad,fd)]
        rows.append({'T':T,'teacher':p,'student':q,'CE':ce(p,q),'scaled_CE':T*T*ce(p,q),'scaled_gradient':grad,'finite_difference':fd,'max_fd_error':max(errors),'high_temperature_limit':limit,'limit_error':max(abs(a-b) for a,b in zip(grad,limit))})
    check('temperature_all_12_logit_derivatives',len(rows)*len(z)==12 and max(r['max_fd_error'] for r in rows)<temp['tolerance'],max(r['max_fd_error'] for r in rows))
    check('temperature_compensation_not_exactly_invariant',rows[0]['scaled_gradient']!=rows[-1]['scaled_gradient'])
    check('high_temperature_approaches_centered_limit',rows[-1]['limit_error']<rows[0]['limit_error'],[rows[0]['limit_error'],rows[-1]['limit_error']])
    shifted=[x+temp['constant_shift'] for x in v]
    check('teacher_logit_shift_softmax_invariant',all(near(a,b) for a,b in zip(softmax(v),softmax(shifted))))
    mse=lambda a,b:math.fsum((x-y)**2 for x,y in zip(a,b))/len(a)
    check('raw_logit_mse_not_shift_invariant',not near(mse(z,v),mse(z,shifted)),{'original':mse(z,v),'shifted_teacher':mse(z,shifted)})
    div=fixture['divergences'];p,q=div['teacher'],div['student'];logq=[math.log(x) for x in q];drows=[]
    for beta in div['beta']:
        value,grad=loss_and_gradient(logq,p,beta);fd=[]
        for j in range(len(q)):
            plus=list(logq);minus=list(logq);plus[j]+=h;minus[j]-=h
            fd.append((loss_and_gradient(plus,p,beta)[0]-loss_and_gradient(minus,p,beta)[0])/(2*h))
        drows.append({'beta':beta,'loss':value,'gradient':grad,'finite_difference':fd,'max_fd_error':max(abs(a-b) for a,b in zip(grad,fd))})
    check('divergence_all_15_logit_derivatives',max(r['max_fd_error'] for r in drows)<1e-8,max(r['max_fd_error'] for r in drows))
    check('kl_direction_changes_value',not near(drows[0]['loss'],drows[-1]['loss']),{'forward':drows[0]['loss'],'reverse':drows[-1]['loss']})
    eps=div['endpoint_probe'];jf=loss_and_gradient(logq,p,eps)[0];jr=loss_and_gradient(logq,p,1-eps)[0]
    check('jsd_raw_endpoint_vanishes',max(jf,jr)<1e-5,{'near_zero':jf,'near_one':jr})
    check('normalized_jsd_limits',near(jf/eps,kl(p,q),1e-5) and near(jr/eps,kl(q,p),1e-5),{'near_forward':jf/eps,'near_reverse':jr/eps})
    raw=div['permuted_student_semantically_equal_teacher'];names=div['vocabulary_student'];aligned=[raw[names.index(n)] for n in div['vocabulary_teacher']]
    check('equal_vocab_size_not_semantic_alignment',kl(p,raw)>.1 and abs(kl(p,aligned))<1e-14,{'unaligned_KL':kl(p,raw),'aligned_KL':kl(p,aligned)})
    seq=fixture['sequence'];tp=seq['teacher_root'];sq=seq['student_root'];ta={'A':seq['teacher_after_A'],'B':seq['teacher_after_B']};sa={'A':seq['student_after_A'],'B':seq['student_after_B']}
    P,Q=joint(tp,ta),joint(sq,sa)
    beams={}
    for width in seq['beam_widths']:
        paths=[('',1.)]
        for step in range(2):
            candidates=[]
            for path,mass in paths:
                prob=tp if not path else ta[path[0]]
                candidates.extend((path+token,mass*prob[j]) for j,token in enumerate('AB'))
            paths=sorted(candidates,key=lambda x:(-x[1],x[0]))[:width]
        beams[width]=paths
    check('sequence_joint_normalized',near(sum(P.values()),1) and near(sum(Q.values()),1))
    check('greedy_is_not_global_mode',beams[1][0][0]=='AA' and beams[2][0][0]=='BB' and max(P,key=P.get)=='BB',beams)
    full_ce=ce(list(P.values()),list(Q.values()));hard_ce=-math.log(Q['BB'])
    fixed_word_ce=ce(tp,sq)+ce(ta['A'],sa['A'])
    teacher_prefix_ce=ce(tp,sq)+sum(tp[j]*ce(ta[c],sa[c]) for j,c in enumerate('AB'))
    check('sequence_ce_chain_expectation',near(full_ce,teacher_prefix_ce),{'full':full_ce,'chain':teacher_prefix_ce})
    check('mode_and_fixed_gold_word_targets_differ',not near(full_ce,hard_ce) and not near(full_ce,fixed_word_ce),{'full_sequence_CE':full_ce,'mode_hard_NLL':hard_ce,'gold_prefix_word_CE':fixed_word_ce})
    check('hard_sequence_nll_is_token_sum',near(-math.log(Q['AA']),-math.log(sq[0])-math.log(sa['A'][0])))
    forward_seq=kl(list(P.values()),list(Q.values()));reverse_seq=kl(list(Q.values()),list(P.values()))
    forward_chain=kl(tp,sq)+sum(tp[j]*kl(ta[c],sa[c]) for j,c in enumerate('AB'))
    reverse_chain=kl(sq,tp)+sum(sq[j]*kl(sa[c],ta[c]) for j,c in enumerate('AB'))
    check('both_sequence_KL_chain_rules',near(forward_seq,forward_chain) and near(reverse_seq,reverse_chain),{'forward':forward_seq,'reverse':reverse_seq})
    op=fixture['on_policy'];q0=op['student_root_probability_A'];theta=math.log(q0/(1-q0));p0=op['teacher_root_probability_A'];c=op['student_next_probability_A_after_either_prefix'];dA=kl([op['teacher_next_probability_A_after_A'],1-op['teacher_next_probability_A_after_A']],[c,1-c]);dB=kl([op['teacher_next_probability_A_after_B'],1-op['teacher_next_probability_A_after_B']],[c,1-c])
    def enumerate_objective(th,frozen_root=None):
        root=sigmoid(th);measure=root if frozen_root is None else frozen_root
        D0=kl([p0,1-p0],[root,1-root]);total=0.;items=[]
        for token,prob,local in [('A',measure,dA),('B',1-measure,dB)]:
            for end,conditional in [('A',c),('B',1-c)]:
                mass=prob*conditional;value=(D0+local)/2
                total+=mass*value;items.append({'trajectory':token+end,'mass':mass,'mean_token_forward_KL':value})
        return total,items
    op_value,trajectories=enumerate_objective(theta)
    semi=(q0-p0)/2;score_term=q0*(1-q0)*(dA-dB)/2;full=semi+score_term
    full_fd=(enumerate_objective(theta+h)[0]-enumerate_objective(theta-h)[0])/(2*h)
    semi_fd=(enumerate_objective(theta+h,q0)[0]-enumerate_objective(theta-h,q0)[0])/(2*h)
    empirical_score=sum(row['mass']*row['mean_token_forward_KL']*((1-q0) if row['trajectory'][0]=='A' else -q0) for row in trajectories)
    check('on_policy_complete_expectation_derivative',near(full,full_fd,1e-8),{'analytic':full,'fd':full_fd})
    check('on_policy_frozen_measure_semigradient',near(semi,semi_fd,1e-8),{'analytic':semi,'fd':semi_fd})
    check('score_function_term_matches_trajectory_sum',near(score_term,empirical_score),score_term)
    check('semigradient_not_full_gradient',abs(full-semi)>.01,{'full':full,'semi':semi})
    cost=fixture['cost_example'];size=math.prod(cost.values())
    check('conditional_logit_storage_count',size==536870912,{'one_logits_bytes':size,'two_logits_GiB':2*size/2**30,'excludes':'weights, activation graph, FP32 probabilities/intermediates, optimizer, allocation overhead'})
    report={'schema':'distillation-primary-arithmetic-v1','passed':True,'design_sha256':FIXSHA,'script_sha256':sha256(Path(__file__).read_bytes()).hexdigest(),
            'checks':checks,'check_count':len(checks),'temperature':rows,'divergences':drows,
            'sequence':{'teacher_joint':P,'student_joint':Q,'beam_results':beams,'full_CE':full_ce,'hard_mode_CE':hard_ce,'fixed_gold_prefix_CE':fixed_word_ce},
            'on_policy':{'theta':theta,'objective':op_value,'d_after_A':dA,'d_after_B':dB,'trajectories':trajectories,'semigradient':semi,'score_function':score_term,'full_gradient':full,'semigradient_fd':semi_fd,'full_gradient_fd':full_fd},
            'scope':'Predeclared deterministic mathematical examples; independent Decimal FD for temperature, scalar differences for JSD and on-policy expectation. No real model or paper benchmark replication.'}
    text=json.dumps(report,ensure_ascii=False,indent=2)+'\n'
    if OUT.exists():assert OUT.read_text(encoding='utf-8')==text,'Preserve prior differing result'
    else:OUT.write_text(text,encoding='utf-8')
    print(json.dumps({'passed':True,'checks':len(checks),'temperature_fd_count':12,'divergence_fd_count':15,'on_policy_gradients':report['on_policy']},ensure_ascii=False))

if __name__=='__main__':main()
