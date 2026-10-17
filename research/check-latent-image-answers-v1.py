"""Finite checks of six authored answers and the new read-only evidence entry."""
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import itertools
import json
import math
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/latent-image-answers-check-v1.json'
assert not OUT.exists()


def identity(path):
    p = ROOT / path
    b = p.read_bytes()
    return dict(path=path, bytes=len(b), sha256=hashlib.sha256(b).hexdigest())


def plain(value):
    if isinstance(value, F):
        return str(value)
    raise TypeError(type(value).__name__)


checks = []
report = dict(created_at=datetime.now(timezone.utc).isoformat(), scope=__doc__,
              sources=[identity(str(Path(__file__).relative_to(ROOT).as_posix())),
                       identity('labs/109-latent-image-generation/a_read_evidence.py'),
                       identity('research/reading/multimodal-latent-image-course-candidate.md')],
              python=sys.version, checks=checks, passed=False, old_numerical_scripts_rerun=False,
              complete_models_run=0, optimizer_steps=0, GPU_calls=0)


def passed(name, **values):
    checks.append(dict(name=name, passed=True, **values))


def close(a, b, tol=1e-8):
    assert math.isclose(a, b, rel_tol=tol, abs_tol=tol), (a, b)


try:
    paths = [r['source']['path'] for r in json.loads((ROOT / 'labs/109-latent-image-generation/a-evidence-v1.json').read_bytes())['records']]
    before = [identity(p) for p in paths]
    images = [(1, -1), (-1, 1)]
    mse = lambda a, b: sum(F((x-y)**2) for x, y in zip(a, b)) / len(a)
    mean_risk = sum(mse(x, (0, 0)) for x in images) / 2
    sample_risk = sum(mse(x, y) for x, y in itertools.product(images, repeat=2)) / 4
    ratios = [512**2 // 64**2, (512**2*3) // (64**2*4), (512**2*3) // (64**2*4*4)]
    assert ratios == [64, 48, 12] and mean_risk == 1 and sample_risk == 2
    passed('Answer1: enumerate independent conditional draws and distinct size ratios',
           ratios=ratios, mean_risk=mean_risk, random_legal_risk=sample_risk)

    def objective(mu, ell):
        v = math.exp(ell)
        return .5*math.log(2*math.pi) + .5*((2-mu)**2+v) + .5*(mu*mu+v-1-ell)

    def sample(mu, ell):
        z = mu + math.exp(ell/2)
        return .5*math.log(2*math.pi) + .5*(2-z)**2 + .5*(mu*mu+math.exp(ell)-1-ell)

    def gradient(fn, mu, ell):
        h = 1e-5
        return [(fn(mu+h, ell)-fn(mu-h, ell))/(2*h),
                (fn(mu, ell+h)-fn(mu, ell-h))/(2*h)]

    expected_grad, sampled_grad = gradient(objective, 0, 0), gradient(sample, 0, 0)
    for a,b in zip(expected_grad, [-2,.5]): close(a,b)
    for a,b in zip(sampled_grad, [-1,-.5]): close(a,b)
    optimum_grad = gradient(objective, 1, -math.log(2))
    for a in optimum_grad: close(a,0)
    gap = objective(1,-math.log(2)) - (1+.5*math.log(4*math.pi))
    close(gap,0)
    passed('Answer2: central derivatives of expected and single-draw negative ELBO',
           expected_gradient=expected_grad, single_draw_gradient=sampled_grad, optimum_gradient=optimum_grad,
           posterior_mean=1, posterior_variance=.5, evidence_gap=gap, finite_difference_h=1e-5)

    ze, target = [F(3,5),F(1,5)], [F(4,5),F(1,2)]
    book = [[F(0),F(0)],[F(1),F(0)],[F(0),F(1)]]
    dist = [sum((a-b)**2 for a,b in zip(ze,e)) for e in book]
    index = min(range(3), key=dist.__getitem__); e = book[index]
    rec = sum((a-b)**2 for a,b in zip(e,target))/2
    enc = [(a-b)+F(1,2)*(z-a) for a,b,z in zip(e,target,ze)]
    code = [2*(a-z) for a,z in zip(e,ze)]
    assert index == 1 and rec == F(29,200) and dist[index] == F(1,5)
    assert enc == [0,F(-2,5)] and code == [F(4,5),F(-2,5)]
    # Finite differences of the ordinary nearest-neighbour reconstruction stay zero.
    def nearest_rec(z):
        j=min(range(3),key=lambda j:sum((a-b)**2 for a,b in zip(z,book[j])))
        return sum((a-b)**2 for a,b in zip(book[j],target))/2
    h=F(1,10000)
    ordinary=[(nearest_rec([ze[k]+(h if k==i else 0) for k in range(2)])-
               nearest_rec([ze[k]-(h if k==i else 0) for k in range(2)]))/(2*h) for i in range(2)]
    assert ordinary == [0,0]
    passed('Answer3: exact reduction and STE versus ordinary piecewise derivative',
           squared_distances=dist, selected=index, losses=[rec,dist[index],dist[index]/4],
           encoder_gradient=enc, selected_code_gradient=code, ordinary_reconstruction_derivative=ordinary)

    q=[[math.sqrt(2)*math.log(2),0],[0,math.sqrt(2)*math.log(2)]]
    k=[[1,0],[0,1],[0,0]]; v=[[1,0],[0,1],[-1,1]]
    def attention(keys, values):
        outputs=[]; weights=[]
        for query in q:
            scores=[math.exp(sum(a*b for a,b in zip(query,key))/math.sqrt(2)) for key in keys]
            w=[s/sum(scores) for s in scores]
            weights.append(w)
            outputs.append([sum(wi*vi[j] for wi,vi in zip(w,values)) for j in range(2)])
        return weights,outputs
    weights, output=attention(k,v); masked_w, masked_o=attention(k[:2],v[:2])
    for got,want in zip(sum(output,[]),[.25,.5,0,.75]):close(got,want)
    for got,want in zip(sum(masked_o,[]),[2/3,1/3,1/3,2/3]):close(got,want)
    for perm in itertools.permutations(range(3)):
        _, permuted=attention([k[i] for i in perm],[v[i] for i in perm])
        for a,b in zip(sum(permuted,[]),sum(output,[])):close(a,b)
    assert attention(k[:1],v[:1])[1]==[[1.0,0.0],[1.0,0.0]]
    passed('Answer4: projected matrices, mask renormalization and all six paired permutations',
           weights=weights, output=output, masked_weights=masked_w, masked_output=masked_o)

    a,b,zt,eps,g = F(4,5),F(3,5),F(1,2),F(1,4),F(3,2)
    epsilon_correct,epsilon_wrong=eps-b*g,eps+b*g
    cleans=[(zt-b*x)/a for x in [eps,epsilon_correct,epsilon_wrong]]
    cfg=[u+4*(c-u) for c,u in zip([F(1,5),F(-2,5)],[F(4,5),F(1,10)])]
    joint=[F(1,2)*F(1,10),F(1,2)*F(9,10)]; null_mix=[j/sum(joint) for j in joint]
    assert cleans == [F(7,16),F(89,80),F(-19,80)] and cfg==[F(-8,5),F(-19,10)]
    assert null_mix==[F(1,10),F(9,10)]
    passed('Answer5: exact guidance sign, CFG convention and conditional drop mixture',
           epsilons=[epsilon_correct,epsilon_wrong], clean_predictions=cleans, cfg=cfg, null_mixture=null_mix)

    ratios=[F(12,16),F(2,12),F(2,16)]
    rank_coefficient=F(4,24); final_coefficient=rank_coefficient/4
    state_bytes=268100*5*4+449095*4
    assert ratios==[F(3,4),F(1,6),F(1,8)] and final_coefficient==F(1,24)
    assert state_bytes==7158380 and 24//(4*3)==2
    # Two identical-parameter EMA calls change the old shadow coefficient.
    decay=F(999,1000); assert decay**2 != decay
    complete_cycle=lambda g,d: g>=4 and d==g-4
    assert complete_cycle(7,3) and not complete_cycle(8,3) and complete_cycle(8,4)
    passed('Answer6: distinct denominators, workload, DDP coefficient and whole-cycle state',
           ratios=ratios, per_sample_branch_evaluations=24*20*2, batch_network_calls=(24//6)*20,
           per_image_decodes=24, accumulation=2, rank_sum_coefficient=rank_coefficient,
           final_per_image_coefficient=final_coefficient, specified_state_bytes=state_bytes,
           mebibytes=state_bytes/(1024**2), half_cycle_rejected=True)

    entry='labs/109-latent-image-generation/a_read_evidence.py'
    reader_runs=[]
    for args in [[],['--group','evaluation'],['--group','evaluation','--case','1']]:
        p=subprocess.run([sys.executable,'-X','utf8',entry,*args],cwd=ROOT,capture_output=True,encoding='utf-8')
        assert p.returncode==0 and not p.stderr,(args,p.stderr)
        data=json.loads(p.stdout)
        assert data['verified_report_files']==9 and data['saved_check_count']==121
        assert data['new_numerical_checks']==data['models_run']==data['files_written']==0
        reader_runs.append(dict(args=args,returncode=p.returncode,output=data))
    assert len(reader_runs[0]['output']['groups'])==9 and len(reader_runs[1]['output']['cases'])==5
    assert reader_runs[2]['output']['saved_case']['paired_feature_mse']==4
    passed('Reader: index, group and complete-case modes', runs=reader_runs)
    rejected=[]
    for args in [['--case','1'],['--group','missing'],['--group','evaluation','--case','0'],['--group','evaluation','--case','6']]:
        p=subprocess.run([sys.executable,'-X','utf8',entry,*args],cwd=ROOT,capture_output=True,encoding='utf-8')
        assert p.returncode==2 and not p.stdout
        rejected.append(dict(args=args,returncode=p.returncode,stderr=p.stderr))
    passed('Reader: absent group, unknown group and both case bounds rejected', runs=rejected)
    assert before==[identity(p) for p in paths]
    passed('Reader and answer checks leave all nine frozen A reports unchanged', files=before)
    report['passed']=True
except Exception as error:
    report['error']=repr(error)
    raise
finally:
    report['check_count']=len(checks)
    OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2,default=plain)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({'passed':report['passed'],'check_count':len(checks),'path':str(OUT)},ensure_ascii=False))
