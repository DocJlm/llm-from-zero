"""Actual CPU float64 autograd on authored scalar/small-array mechanisms."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
from decimal import Decimal, localcontext
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import platform
import sys
import torch
from torch import nn
from torch.nn import functional as F

LAB=Path(__file__).resolve().parent
ROOT=LAB.parent.parent
DTYPE=torch.float64


def now():return datetime.now(timezone.utc).isoformat()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def save(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x',encoding='utf-8',newline='\n') as f:f.write(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def identity(p,base=ROOT):
    b=p.read_bytes();return dict(path=p.relative_to(base).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def tensor(x,grad=False):return torch.tensor(x,dtype=DTYPE,device='cpu',requires_grad=grad)
def scalar(t):return float(t.detach().item())
def gradvalue(t):return None if t.grad is None else scalar(t.grad)


def chain_run(d,mode):
    x=tensor(d['x']);w=nn.Parameter(tensor(d['w']))
    layer=nn.Linear(1,1,bias=False,dtype=DTYPE,device='cpu')
    with torch.no_grad():layer.weight.fill_(d['a'])
    layer.eval()
    layer.weight.requires_grad_(mode=='eval_only')
    before=dict(w=scalar(w),a=scalar(layer.weight))
    params=[w]+([layer.weight] if layer.weight.requires_grad else [])
    optimizer=torch.optim.SGD(params,lr=.001,momentum=0,weight_decay=0)
    optimizer.zero_grad(set_to_none=True)
    z=w*x
    if mode=='detach':z=z.detach()
    if mode=='no_grad':
        with torch.no_grad():y=layer(z.reshape(1,1)).reshape(())
    else:y=layer(z.reshape(1,1)).reshape(())
    loss=.5*(y-d['target'])**2
    error=None;stepped=False
    try:loss.backward();optimizer.step();stepped=True
    except RuntimeError as exc:error=str(exc)
    return dict(mode=mode,layer_training=layer.training,a_requires_grad=layer.weight.requires_grad,
                y=scalar(y),loss=scalar(loss),loss_requires_grad=loss.requires_grad,
                grad_w=gradvalue(w),grad_a=gradvalue(layer.weight),before=before,
                after=dict(w=scalar(w),a=scalar(layer.weight)),optimizer_step_executed=stepped,backward_error=error)


def gate_run(d):
    names=['theta_cross','theta_ffw','alpha_cross','alpha_ffw']
    p={k:nn.Parameter(tensor(d[k])) for k in names}
    a=tensor(d['a']);before={k:scalar(v) for k,v in p.items()}
    optimizer=torch.optim.SGD(list(p.values()),lr=d['learning_rate'],momentum=0,weight_decay=0)
    u=d['x']+torch.tanh(p['alpha_cross'])*p['theta_cross']*d['v']
    h=u*(1+torch.tanh(p['alpha_ffw'])*p['theta_ffw']);y=a*h;loss=.5*(y-d['target'])**2
    loss.backward();grads={k:gradvalue(v) for k,v in p.items()};optimizer.step()
    return dict(loss=scalar(loss),y=scalar(y),gradients=grads,before=before,
                after={k:scalar(v) for k,v in p.items()},frozen_a_grad=gradvalue(a),frozen_a=scalar(a))


def label_run(doc):
    d=doc['data'];logits=tensor(d['logits'],True)
    if doc['route']=='decoder_labels':
        labels=torch.tensor([t['token_id'] if t['role']=='target' else -100 for t in d['tokens']],dtype=torch.long)
        loss=F.cross_entropy(logits[:-1],labels[1:],ignore_index=-100,reduction='mean')
    else:
        labels=torch.tensor([t if t is not None else -100 for t in d['labels']],dtype=torch.long)
        loss=F.cross_entropy(logits,labels,ignore_index=-100,reduction='mean')
    loss.backward()
    return dict(loss=scalar(loss),grad_logits=logits.grad.detach().tolist())


def resampler_run(d):
    features=tensor(d['features']);q=tensor(d['queries'],True)
    kv=torch.cat((features,q),dim=0) if d['include_latents'] else features
    scores=(q@kv.T)/math.sqrt(q.shape[1]);attention=torch.softmax(scores,dim=-1)@kv;output=q+attention
    loss=.5*output.square().sum();loss.backward()
    return dict(output=output.detach().tolist(),loss=scalar(loss),grad_queries=q.grad.detach().tolist(),
                features_grad=None if features.grad is None else features.grad.detach().tolist(),
                loss_contract='one half sum of squared output components; original supplement check, not paper training loss')


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);args=parser.parse_args()
    requested=Path(args.output);out=(LAB/requested).resolve();base=(LAB/'results').resolve()
    if requested.is_absolute() or not out.is_relative_to(base) or out==base or out.exists():parser.error('output must be new under this lab/results')
    freeze=read(LAB/'input-freeze.json')
    for item in freeze['files']:
        p=(ROOT/item['path']).resolve()
        if not p.is_relative_to(ROOT.resolve()) or identity(p)!=item:raise RuntimeError('frozen input changed')
    out.mkdir(parents=True,exist_ok=False)
    for item in freeze['files']:
        p=out/'input-copy'/item['path'];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/item['path']).read_bytes())
    fp=out/'input-copy'/(LAB/'input-freeze.json').relative_to(ROOT);fp.write_bytes((LAB/'input-freeze.json').read_bytes())
    source=out/'source-copy/check_autograd.py.txt';source.parent.mkdir(parents=True,exist_ok=True);source.write_bytes(Path(__file__).read_bytes())
    ids=['C01','C02']+[f'G{i:02d}' for i in range(1,7)]+['D01','D02','D03','S01','S02','R01','R05']
    docs={cid:read(LAB/f'fixtures/{cid}.json') for cid in ids};records={};started=now()
    for cid,doc in docs.items():
        if cid.startswith('C'):result={mode:chain_run(doc['data'],mode) for mode in ['frozen','eval_only','detach','no_grad']}
        elif cid.startswith('G'):result=gate_run(doc['data'])
        elif cid.startswith('R'):result=resampler_run(doc['data'])
        else:result=label_run(doc)
        records[cid]=result;save(out/f'cases/{cid}/trace.json',result)
    computations_finished=now()
    expected=read(LAB/'expectations.json')['success'];checks=[]
    def check(name,value,want):
        def same(a,b):
            if isinstance(b,dict):return isinstance(a,dict) and set(a)==set(b) and all(same(a[k],v) for k,v in b.items())
            if isinstance(b,list):return isinstance(a,list) and len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
            if type(b) in (int,float):return type(a) in (int,float) and math.isfinite(a) and math.isclose(a,b,abs_tol=1e-10,rel_tol=1e-9)
            return type(a) is type(b) and a==b
        passed=same(value,want);checks.append(dict(name=name,passed=passed,actual=value,expected=want))
    for cid in ['C01','C02']:
        ex=expected[cid];d=docs[cid]['data']
        for mode,r in records[cid].items():
            check(cid+'/'+mode+'/forward',[r['y'],r['loss']],[ex['y'],ex['loss']]);check(cid+'/'+mode+'/eval',r['layer_training'],False)
            if mode in ['frozen','eval_only']:
                check(cid+'/'+mode+'/dw',r['grad_w'],ex['mathematical_derivatives']['w'])
                check(cid+'/'+mode+'/da',r['grad_a'],ex['mathematical_derivatives']['a'] if mode=='eval_only' else None)
                check(cid+'/'+mode+'/updated w',r['after']['w'],d['w']-.001*ex['mathematical_derivatives']['w'])
                check(cid+'/'+mode+'/updated a',r['after']['a'],d['a']-.001*ex['mathematical_derivatives']['a'] if mode=='eval_only' else d['a'])
                check(cid+'/'+mode+'/backward succeeded',r['backward_error'],None)
            else:
                check(cid+'/'+mode+'/no graph',r['loss_requires_grad'],False)
                check(cid+'/'+mode+'/grads absent',[r['grad_w'],r['grad_a']],[None,None])
                check(cid+'/'+mode+'/backward rejected',isinstance(r['backward_error'],str) and 'does not require grad' in r['backward_error'],True)
                check(cid+'/'+mode+'/no step',r['optimizer_step_executed'],False)
                check(cid+'/'+mode+'/weights preserved',r['after'],r['before'])
    for cid in [f'G{i:02d}' for i in range(1,7)]:
        r=records[cid];ex=expected[cid]
        for key in ['loss','y','gradients','before','after']:check(cid+'/'+key,r[key],ex[key])
        check(cid+'/frozen downstream grad',r['frozen_a_grad'],None);check(cid+'/frozen downstream value',r['frozen_a'],docs[cid]['data']['a'])
    for cid in ['D01','D02','D03','S01','S02']:
        for key in ['loss','grad_logits']:check(cid+'/'+key,records[cid][key],expected[cid][key])
    # Derive query gradients independently with Decimal central differences.
    refpath=ROOT/'research/build-connector-reference-v1.py';spec=importlib.util.spec_from_file_location('connector_decimal_reference',refpath)
    ref=importlib.util.module_from_spec(spec);spec.loader.exec_module(ref)
    finite_difference=[]
    with localcontext() as ctx:
        ctx.prec=80
        for cid in ['R01','R05']:
            doc=docs[cid];q=doc['data']['queries'];grad=[];step=Decimal('1e-20')
            for i,row in enumerate(q):
                g=[]
                for j,v in enumerate(row):
                    lo,hi=deepcopy(doc),deepcopy(doc)
                    lo['data']['queries'][i][j]=Decimal(str(v))-step;hi['data']['queries'][i][j]=Decimal(str(v))+step
                    def loss(x):return sum((v*v/2 for r in ref.calculate(x)['output'] for v in r),Decimal(0))
                    g.append(float((loss(hi)-loss(lo))/(2*step)))
                grad.append(g)
            check(cid+'/query finite difference',records[cid]['grad_queries'],grad)
            check(cid+'/forward',records[cid]['output'],expected[cid]['output']);check(cid+'/frozen features grad',records[cid]['features_grad'],None)
            finite_difference.append(dict(case_id=cid,precision=80,step=str(step),reference_gradient=grad))
    passed=all(c['passed'] for c in checks)
    save(out/'report.json',dict(started_utc=started,computation_finished_before_reference_parse_utc=computations_finished,finished_utc=now(),
         passed=passed,checks=checks,check_count=len(checks),failed=[c['name'] for c in checks if not c['passed']],
         fixture_count=len(ids),chain_modes_per_fixture=4,python=platform.python_version(),torch=torch.__version__,device='cpu',dtype='float64',
         executable=sys.executable,input_freeze=identity(LAB/'input-freeze.json'),source=identity(Path(__file__)),reference=identity(refpath),
         query_gradient_reference=finite_difference,pretrained_models_executed=0,
         scope='actual autograd and one-step SGD on original scalar/tiny arrays; not a full Transformer, Q-Former, pretrained VLM or distributed run'))
    save(out/'manifest.json',dict(files=[identity(p,out) for p in sorted(out.rglob('*')) if p.is_file()]))
    print(json.dumps(dict(passed=passed,checks=len(checks),failed=[c['name'] for c in checks if not c['passed']],torch=torch.__version__,device='cpu',fixture_count=len(ids))))
    return 0 if passed else 1


if __name__=='__main__':raise SystemExit(main())
