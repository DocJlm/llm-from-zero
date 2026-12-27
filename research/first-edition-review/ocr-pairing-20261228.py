"""Small label-only examples using the fixed scoring functions and selected loss reductions."""
import ast
import copy
from fractions import Fraction as F
from itertools import permutations
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import types

import torch

from part17_reader_zip import ROOT, HERE, read, write, digest

SELF=Path(__file__).resolve()
PIN='d8d1cbf4a5e6439e68917909e919b85529fda702'
SNAP=ROOT/'.references'
SOURCE=SNAP/'hunyuan-ocr-code-v1/ocr/train_verl/reward/task_scorers'
LOSS=SNAP/'hunyuan-ocr-integration-v1/verl/verl/trainer/ppo'
LOCAL=ROOT/'research/hunyuan-ocr-integration-v1'
HASHES={
    SOURCE/'spotting.py':'4fe5788a5daeb9a9d76852fca62493d2303fe42cead41e95a7a254c187bcb2f8',
    SOURCE/'text_metrics.py':'4b24d31d68b68738b40a3bae6b80ff5cf7b5e0ec020b6d25cb13de96d567ab7f',
    LOSS/'core_algos.py':'9114f9e16c87e4c9ebf2fa016baf733c9bbc819766b53c8968aaa9e8abcd7916',
    LOSS/'rollout_corr_helper.py':'cc7cd16dde46e122fa267a2b7319910d2b1558fdd9724d3cc9eae248a2822f86',
    LOCAL/'check-rewards.py':'988bdc79558c8406acd307a77d50d3fb13d3338100d06407aefa3f1b30f12913',
    LOCAL/'check-loss-denominator.py':'10bdf3e6226a7f524fb723995577820ecd01b69b442c2e653a9a0a34c01bb9d3',
}


def helpers(name, functions):
    # Only the previously reviewed definition loaders. Do not run the old main programs.
    path=LOCAL/name
    defs=[s for s in ast.parse(path.read_text('utf8')).body
          if isinstance(s,ast.FunctionDef) and s.name in functions]
    assert len(defs)==len(functions)
    ns=dict(ast=ast,copy=copy,R=ROOT,hashlib=hashlib,records=[],sources=[])
    exec(compile(ast.Module(body=defs,type_ignores=[]),str(path),'exec'),ns)
    return ns


def match():
    loader=helpers('check-rewards.py',{'load','no_c_accelerator'})
    scope=dict(re=re,json=json,_lev_distance=loader['no_c_accelerator'])
    loader['load'](SOURCE/'text_metrics.py',scope)
    loader['load'](SOURCE/'spotting.py',scope,{'_SPOTTING_FORMATS','_detect_spotting_format',
        '_parse_format_json','_parse_by_format','_calculate_iou','_compare_spotting_results_soft','process_spotting_task'})
    # Both strings are identical. Only left edges change. Width 12 and height 10 throughout.
    def boxes(pair):
        return json.dumps([dict(text='BETA',box=[x,0,x+12,10]) for x in pair])
    def overlap(x,y):
        width=max(0,12-abs(x-y))
        return F(width,24-width)
    assert [[overlap(x,y) for y in (0,6)] for x in (2,0)]==[[F(5,7),F(1,2)],[1,F(1,3)]]
    rows=[]
    for shift in range(1,6):
        for pred in permutations([shift,0]):
            for ref in permutations([0,6]):
                remaining=list(ref)
                pairs=[]
                for x in pred:
                    y=max(remaining,key=lambda r:overlap(x,r)) if remaining else None
                    if y is not None and overlap(x,y)>=F(1,2):
                        remaining.remove(y)
                        pairs.append([x,y])
                k=len(pairs)
                optimal=max(sum(overlap(x,y)>=F(1,2) for x,y in zip(pred,order)) for order in permutations(ref))
                result=scope['process_spotting_task'](boxes(pred),boxes(ref))
                assert result['is_valid'] and f'TP: {k}, FP: {2-k}, FN: {2-k}' in result['analysis']
                assert math.isclose(result['reward'],k/(4-k),abs_tol=3e-7)
                rows.append(dict(pred=list(pred),ref=list(ref),matched=pairs,optimal=optimal,
                                 count=4-k,reward=round(result['reward'],9)))
    chosen=[r for r in rows if 2 in r['pred'] and r['ref']==[0,6]]
    assert [len(x['matched']) for x in chosen]==[1,2] and all(x['optimal']==2 for x in chosen)
    def single(t):
        return json.dumps([dict(text=t,box=[0,0,12,10])])
    entry=scope['process_spotting_task']
    literal=entry(single('12.5'),single('125'))
    edited=entry(single('BXTA'),single('BETA'))
    assert literal['reward']==1 and 'identical' in literal['analysis']
    assert math.isclose(edited['reward'],.75,abs_tol=3e-7)
    return dict(records=loader['records'],rows=rows,decimal=literal['reward'],
                oneEdit=round(edited['reward'],8),fallback=True)


def gradients():
    loader=helpers('check-loss-denominator.py',{'take','masked_sum','masked_mean'})
    scope=dict(torch=torch,SAFETY_BOUND=20.,AlgoConfig=type('AlgoConfig',(),{}),compute_is_metrics=lambda **kw:{},
        verl_F=types.SimpleNamespace(masked_sum=loader['masked_sum'],masked_mean=loader['masked_mean']))
    loader['take'](LOSS/'rollout_corr_helper.py',['_parse_rollout_is_threshold','compute_rollout_correction_weights'],scope)
    loader['take'](LOSS/'core_algos.py',['agg_loss','compute_policy_loss_vanilla'],scope)

    class Config(types.SimpleNamespace):
        def get(self,key,default=None):
            return getattr(self,key,default)
    config=Config(clip_ratio=.2,clip_ratio_low=.2,clip_ratio_high=.28,clip_ratio_c=1.5,global_batch_info={})
    tensor=lambda x:torch.tensor(x,dtype=torch.float64)
    # The two rows are distinct answers, with a constant advantage inside each.
    valid=tensor([[1,1,1,1],[1,0,0,0]])
    ratio=tensor([[.1,1,1,1],[1.5,1,1,1]])
    a=tensor([[1,1,1,1],[-1,-1,-1,-1]])
    keep=valid*((ratio>=.2)&(ratio<=5))
    weights,_=scope['compute_rollout_correction_weights'](ratio.log(),valid,rollout_is='token',
                rollout_is_threshold='0.2_5.0',rollout_is_batch_normalize=False)
    torch.testing.assert_close(weights,ratio*keep)
    assert not weights.requires_grad and valid.sum()==5 and keep.sum()==4
    old=torch.full_like(valid,-2)
    new=old.clone().requires_grad_()
    raw=-(new-old).exp()*a*weights
    actual,_=scope['compute_policy_loss_vanilla'](old,new,a,valid,config=config,rollout_is_weights=weights)
    results={}
    for label,loss,expected,d in [
        ('valid',actual,-.3,[[0,-.2,-.2,-.2],[.3,0,0,0]]),
        ('kept',raw.sum()/keep.sum(),-.375,[[0,-.25,-.25,-.25],[.375,0,0,0]]),
        ('response',(raw.sum(1)/keep.sum(1)).mean(),.25,[[0,-1/6,-1/6,-1/6],[.75,0,0,0]])]:
        grad,=torch.autograd.grad(loss,new,retain_graph=True)
        assert abs(float(loss.detach())-expected)<1e-12
        torch.testing.assert_close(grad,tensor(d),rtol=0,atol=1e-12)
        results[label]=dict(value=float(loss.detach()),gradient=grad.tolist())
    return dict(records=loader['sources'],valid=valid.tolist(),weights=weights.tolist(),advantage=a.tolist(),
                total=float(raw.sum().detach()),results=results,policyOnly=True,realTraining=False)


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    torch.set_num_threads(1)
    for p,h in HASHES.items():assert digest(p)==h,p.name
    originals=read(ROOT/'research/manifests/hunyuan-vision-ocr-primary-v1.json')['papers']
    for r in originals:assert digest(ROOT/r['path'])==r['sha256']
    docs=['docs/zh-cn/papers/hunyuan-ocr'+n+'.md' for n in ('10','15')]
    pages={p:hashlib.sha256(subprocess.check_output(['git','show',PIN+':'+p],cwd=ROOT)).hexdigest() for p in docs}
    result=dict(base=PIN,pages=pages,references={r['arxiv']:r['sha256'] for r in originals},
        inputs={k.relative_to(ROOT).as_posix():v for k,v in HASHES.items()},
        driver=digest(SELF),pairing=match(),gradients=gradients(),torch=torch.__version__)
    dest=SELF.with_suffix('.json')
    if not dest.exists():write(dest,result)
    assert read(dest)==result
    print(len(result['pairing']['rows']),result['pairing']['rows'][4:8],result['gradients']['results'])
