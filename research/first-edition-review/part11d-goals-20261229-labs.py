"""Verify 1104, Lab60, and the distinction between a KL value and its derivative."""
from copy import deepcopy
from itertools import product
from pathlib import Path
import json
import math
import subprocess
import sys
import torch
from part11_proof import COURSE,ROOT,digest,lab_files,listings,read,run,save

SELF=Path(__file__).resolve()
PAGE=COURSE+'controlling-policy-changes.md'
PIN='2bd343f569c6c538bf3349387f832f2cab61ec5e'
LAB='labs/60-policy-divergence'


def close(a,b,tol=1e-12):
    assert math.isclose(a,b,rel_tol=0,abs_tol=tol),(a,b)


def gradients():
    ref=[.1,.6,.3]
    prob={'table':[.2,.3,.5],'swap':[.5,.3,.2],'equal':ref}
    result=[]
    errors=[]
    for name,k,attached in product(prob,(1,2,3),(False,True)):
        initial=prob[name]
        x=[math.log(p) for p in initial]
        z=torch.tensor(x,dtype=torch.float64,requires_grad=True)
        p=z.softmax(0)
        log_ratio=z.log_softmax(0)-torch.tensor(ref,dtype=torch.float64).log()
        values=(log_ratio,log_ratio.square()/2,torch.expm1(-log_ratio)+log_ratio)[k-1]
        objective=((p if attached else p.detach())*values).sum()
        grad,=torch.autograd.grad(objective,z)
        kl=math.fsum(p*math.log(p/r) for p,r in zip(initial,ref))
        true=[p*(math.log(p/r)-kl) for p,r in zip(initial,ref)]
        def frozen(v):
            den=math.fsum(math.exp(t) for t in v)
            c=[math.exp(t)/den for t in v]
            d=[math.log(q/r) for q,r in zip(c,ref)]
            terms=[d,[t*t/2 for t in d],[math.exp(-t)-1+t for t in d]][k-1]
            return math.fsum(w*t for w,t in zip(c if attached else initial,terms))
        for j in range(3):
            h=1e-5
            left,right=x.copy(),x.copy()
            left[j]-=h
            right[j]+=h
            fd=(frozen(right)-frozen(left))/(2*h)
            errors.append(abs(fd-grad[j].item()))
        close(frozen(x),objective.item())
        ok_value=abs(kl-objective.item())<1e-12
        ok_grad=max(abs(v-w) for v,w in zip(true,grad.tolist()))<1e-12
        assert ok_value==(name=='equal' or k!=2)
        assert ok_grad==(name=='equal' or attached==(k!=2))
        result.append(dict(key=name,k=k,attached=attached,mean=objective.item(),kl=kl,gradient=grad.tolist(),
                           target=true,sameValue=ok_value,sameGradient=ok_grad))
    assert len(errors)==54 and max(errors)<1e-9
    return result,max(errors)


def reject(top,cmd,match):
    p=subprocess.run([sys.executable,'-B','-X','utf8',*cmd],cwd=top,
                     capture_output=True,encoding='utf8',timeout=120)
    assert p.returncode!=0 and match in p.stderr,(p.returncode,match,p.stderr[-180:])


def verify():
    torch.set_num_threads(1)
    with lab_files(PIN,LAB,11) as (top,archive,paths):
        old=LAB+'/outputs/cpu-formal-v1'
        new=LAB+'/outputs/my-run'
        runner=LAB+'/run_lab.py'
        verifier=LAB+'/verify_saved.py'
        info=json.loads(run(top,runner,'--output-dir',new))
        assert info['autograd_calls']==15 and info['core_checks']==28
        original,current=[read(top/name/'report.json') for name in (old,new)]
        def cleaned(obj):
            v=deepcopy(obj)
            del v['identity']['software']['python']
            return v
        assert cleaned(original)==cleaned(current)
        assert original['identity']['software']['python']=='3.12.10'
        assert current['identity']['software']['python']=='3.12.14'
        error='source/software/roles/reduction identity mismatch'
        reject(top,[verifier,old],error)
        checks=json.loads(run(top,verifier,new))
        assert checks['status']=='verified' and checks['autograd_calls_in_verifier']==0
        assert len(current['finite_differences'])==6 and info['max_finite_difference_error']<2e-8
        before={n.name:digest(n) for n in (top/new).iterdir()}
        reject(top,[runner,'--output-dir',new],'FileExistsError')
        assert before=={n.name:digest(n) for n in (top/new).iterdir()}
        alt=top/'alternate'
        alt.mkdir()
        second=top/'second'
        run(alt,str(top/runner),'--output-dir',str(second))
        assert {n.name:digest(n) for n in second.iterdir()}==before
        assert json.loads(run(alt,str(top/verifier),str(second)))==checks
        observed=current['observations']
        single=observed['single']
        (env,listing),=list(listings(PAGE,1))
        names=['current_full','current_direct_k1','current_direct_k3','current_corrected_k3']
        for name,loss in zip(names,env['objectives'].values(),strict=True):
            entry=single['gradients'][name]
            close(entry['autograd_objective_value'],loss.item())
            actual=torch.autograd.grad(loss,env['z'],retain_graph=True)[0].tolist()
            for left,right in zip(actual,entry['gradient'],strict=True):
                close(left,right)
        close(env['corrected_k3'].item(),-.025316,5e-7)
        values=single['values']
        for key,value in [('equal_snapshot_reference_kl',.540271),('permuted_reference_kl',.515682),
                          ('uniform_reference_kl',.068959),('reference_current_kl',.193326),('old_current_kl',.239278)]:
            close(values[key],value,5e-7)
        support=observed['support']
        close(support[0]['k3_mean'],math.log(2)-.5)
        assert support[1]['status']=='infinite'
        tree=observed['tree']
        close(tree['sequence_kl'],.1489401544,5e-11)
        close(tree['old_prefix_value'],.1302959449,5e-11)
        close(tree['root_prefix_derivative'],-.0149153676,5e-11)
        close(tree['full']['gradient'][0]-tree['frozen_prefix']['gradient'][0],tree['root_prefix_derivative'])
        for actual,want in zip(tree['future_score_gradient'],tree['full']['gradient'],strict=True):
            close(actual,want)
        layout=observed['layout_before']
        assert layout['valid_token_count']==5 and layout['episode_count']==3
        for field in ('episode_sum_mean','whole_token_mean','per_episode_length_mean','log_ratio_cell_gradient'):
            assert layout[field]==observed['layout_after'][field]
        close(layout['whole_token_mean'],.6*layout['episode_sum_mean'])
        close(layout['per_episode_length_mean'],-.0811848495,5e-11)
        close(layout['true_sequence_kl'],.0567420023,5e-11)
        scaled=[(.2*3+.3)*a-.2*b*values['current_reference_kl'] for a,b in [(1,1),(7,7),(7,1)]]
        for value in scaled:
            assert f'{value:.10f}'.lstrip('0') in (ROOT/PAGE).read_text('utf8')
        changes=[('number',['observations','single','values','entropy'],.01,'numerical mismatch'),
                 ('events',['fixture','single_prefix','event_ids'],['C','A','B'],'fixture/configuration mismatch'),
                 ('roles',['identity','roles','old'],'reference',error),
                 ('reduction',['identity','reduction'],'total',error),
                 ('dtype',['identity','software','dtype'],'float32',error),
                 ('source',['identity','files',0,'sha256'],'0'*64,error),
                 ('software',['identity','software','python'],'3.1',error),
                 ('schema',['schema'],'unknown','unsupported or incomplete report')]
        bad=top/'changed'
        bad.mkdir()
        for _,keys,v,msg in changes:
            invalid=deepcopy(current)
            node=invalid
            for k in keys[:-1]:
                node=node[k]
            node[keys[-1]]=v
            for name,obj in [('report',invalid),('identity',invalid['identity'])]:
                (bad/(name+'.json')).write_text(json.dumps(obj),'utf8')
            reject(top,[verifier,str(bad)],msg)
        cases,maxerr=gradients()
        assert before=={n.name:digest(n) for n in (top/new).iterdir()}
    return dict(pin=PIN,archive=archive,sources=paths,pages={PAGE:digest(ROOT/PAGE)},listings=[listing],
                python=sys.version.split()[0],torch=str(torch.__version__),cases=cases,maxGradientError=maxerr,
                onlyPythonVersionDiffers=True,oldRejected=True,checks=info,foreignVerified=True,refusedOverwrite=True,
                rejected=[n for n,*_ in changes],rootTerm=tree['root_prefix_derivative'],scaled=scaled,corrected=env['corrected_k3'].item())


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    save(SELF,verify())
