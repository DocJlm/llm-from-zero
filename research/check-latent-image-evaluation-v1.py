"""Finite evaluation counterexamples; no image model, detector or CLIP execution."""
from pathlib import Path
from datetime import datetime, timezone
from collections import defaultdict
import ast
import hashlib
import json
import math
import platform
import traceback
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/latent-image-evaluation-check-v1.json'
assert not OUT.exists()
SOURCE=ROOT/'.references/multimodal-latent-image/evaluation-v1/repo/evaluation/evaluate_images.py'
checks=[]


def ident(p):
    b=p.read_bytes()
    return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def record(name,**evidence):checks.append(dict(name=name,passed=True,**evidence))


inventory=json.loads((ROOT/'research/manifests/multimodal-latent-image-evaluation-v1.json').read_bytes())['files']
identity=ident(SOURCE)
assert identity['sha256']==next(r['sha256'] for r in inventory if r['path']==identity['path'])
tree=ast.parse(SOURCE.read_text(encoding='utf-8'))
names={'relative_position','evaluate'}
nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
assert {n.name for n in nodes}==names
ns=dict(np=np,POSITION_THRESHOLD=.1)
exec(compile(ast.Module(body=nodes,type_ignores=[]),str(SOURCE),'exec'),ns)
report=dict(created_at=datetime.now(timezone.utc).isoformat(),source=ident(Path(__file__)),
            environment=dict(python=platform.python_version(),numpy=np.__version__,device='cpu'),
            original_definitions=dict(source=identity,ranges=[dict(name=n.name,start=n.lineno,end=n.end_lineno) for n in nodes]),
            checks=checks,detector_run=False,clip_run=False,generative_model_run=False,summary_script_run=False,
            real_image_metrics=False,model_weights_or_image_datasets_downloaded=False)
try:
    reference=np.array([-1.,1.]);generated=reference[::-1]
    mu_r,mu_g=reference.mean(),generated.mean()
    var_r,var_g=reference.var(),generated.var()
    moment_distance=(mu_r-mu_g)**2+(math.sqrt(var_r)-math.sqrt(var_g))**2
    paired_mse=np.mean((reference-generated)**2)
    success=np.mean(reference==generated)
    assert moment_distance==0 and paired_mse==4 and success==0
    record('Swapping all conditions preserves the marginal while failing every conditional pair',
           conditions=['A','B'],reference_features=reference.tolist(),generated_features=generated.tolist(),
           gaussian_moment_distance=float(moment_distance),paired_feature_mse=float(paired_mse),conditional_success=float(success),
           boundary='Two hand-defined scalar features and exact labels; not Inception features or a measured image FID.')

    def obj(cx=0.,cy=0.,width=2.,height=2.,confidence=.99):
        return (np.array([cx-width/2,cy-height/2,cx+width/2,cy+height/2,confidence]),None)
    evaluate=ns['evaluate']
    one=dict(include=[dict(**{'class':'dog'},count=1)])
    exact=dict(include=[dict(**{'class':'dog'},count=2)],exclude=[dict(**{'class':'dog'},count=3)])
    cases=[('presence_with_extra_objects',{'dog':[obj(),obj()], 'cat':[obj()]},one,True),
           ('exact_two',{'dog':[obj(),obj()]},exact,True),
           ('three_rejects_exact_two',{'dog':[obj(),obj(),obj()]},exact,False),
           ('missing_rejects_presence',{},one,False)]
    outcomes=[]
    for label,objects,metadata,expected in cases:
        actual,reason=evaluate(None,objects,metadata)
        assert actual is expected
        outcomes.append(dict(case=label,expected=expected,actual=actual,reason=reason))
    record('Original evaluator distinguishes existence from exact counting through an exclusion clause',cases=outcomes,
           boundary='Manual detected-object records, no detector thresholding, image decoding, color classifier or model execution.')

    rel=ns['relative_position']
    positions=[('small_horizontal_gap',obj(),obj(.5,0),set()),
               ('larger_horizontal_gap',obj(),obj(1,0),{'left of'}),
               ('above',obj(0,-1),obj(),{'above'}),
               ('small_diagonal',obj(),obj(1,1),set()),
               ('larger_diagonal',obj(),obj(2,2),{'left of','above'}),
               ('coincident',obj(),obj(),set())]
    results=[]
    for name,a,b,expected in positions:
        result=rel(a,b)
        assert result==expected,(name,result,expected)
        results.append(dict(case=name,box_a=a[0].tolist(),box_b=b[0].tolist(),actual=sorted(result),expected=sorted(expected)))
    assert .5>.1*(2+2)
    record('Original direction normalization is stricter than the paper single-axis inequality',
           threshold=.1,paper_horizontal_rule_accepts_gap_point5=True,cases=results,
           boundary='Synthetic boxes; original function only. The paper above inequality has the opposite sign to its coordinate semantics and this implementation.')

    samples=[]
    for task,prompt,flags in [('A','a1',[1,0,0,0]),('A','a2',[1,0,0,0]),('B','b1',[0,0,0,0])]:
        samples.extend(dict(task=task,prompt=prompt,sample=i,correct=bool(f)) for i,f in enumerate(flags))
    groups=defaultdict(list);prompts=defaultdict(list)
    for row in samples:
        groups[row['task']].append(row['correct']);prompts[row['prompt']].append(row['correct'])
    micro=sum(r['correct'] for r in samples)/len(samples)
    per_task={k:sum(v)/len(v) for k,v in groups.items()}
    macro=sum(per_task.values())/len(per_task)
    best=sum(any(v) for v in prompts.values())/len(prompts)
    assert (micro,macro,best)==(1/6,1/8,2/3)
    planned=[(p,i) for p in ['a1','a2','b1','b2'] for i in range(4)]
    delivered={(r['prompt'],r['sample']) for r in samples}
    missing=[list(k) for k in planned if k not in delivered]
    assert missing==[['b2',i] for i in range(4)]
    record('Image micro-average, task macro-average, prompt any-success and completion have different denominators',
           manual_rows=samples,observed_images=12,planned_images=16,missing=missing,
           micro=micro,per_task=per_task,macro=macro,any_success_per_observed_prompt=best,completion=12/16,
           successful_deliveries_per_planned_image=2/16,
           boundary='Arithmetic on two invented tasks, not the six-task GenEval result. Missing images remain unknown model outcomes; delivery rate is separately defined.')

    modes=np.array([[1.,-1.],[-1.,1.]])
    mean=modes.mean(axis=0)
    mean_risk=np.mean((modes-mean)**2)
    independent_draw_risk=np.mean((modes[:,None,:]-modes[None,:,:])**2)
    observations=modes.mean(axis=1)
    assert mean_risk==1 and independent_draw_risk==2 and np.all(observations==0) and mean.mean()==0
    assert not any(np.array_equal(mean,x) for x in modes)
    record('A point estimate can minimize squared error while a correct conditional sampler preserves both modes',
           conditional_modes=modes.tolist(),probabilities=[.5,.5],point_estimate=mean.tolist(),
           expected_per_pixel_mse_point=float(mean_risk),expected_per_pixel_mse_independent_sample=float(independent_draw_risk),
           observation='mean of the two pixels',observation_values=observations.tolist(),
           boundary='Exhaustive two-pixel conditional example; reuses the earlier collision idea to check a new expected-risk comparison. No trained model or perceptual metric.')
    report.update(passed=True,check_count=len(checks))
except Exception as exc:
    report.update(passed=False,check_count=len(checks),error=repr(exc),traceback=traceback.format_exc())
    raise
finally:
    OUT.write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    print(json.dumps(dict(output=ident(OUT),passed=report.get('passed'),checks=len(checks))))
