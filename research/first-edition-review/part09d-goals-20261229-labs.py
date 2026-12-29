"""Replay all six-row orderings and isolate the effect of future inputs in Lab49."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from io import BytesIO,StringIO
from itertools import permutations
from pathlib import Path
from zipfile import ZipFile
import contextlib
import importlib.util
import json
import math
import subprocess
import re
import sys
import torch

SELF=Path(__file__).resolve()
HERE=SELF.parent
ROOT=HERE.parents[1]
ZIP='docs/public/labs/architecture-experiments/architecture-experiments.zip'
LAB='labs/49-moe-mtp/'
HIST='research/reading/moe-mtp-repair-before/'+LAB
PAGES=[ROOT/'docs/zh-cn/course/09-modern-architectures'/(f+'.md') for f in ['mixture-of-experts','multi-token-prediction']]
DATA=ROOT/'docs/.vitepress/theme/data/future-tokens.json'


def sha(b):
    return sha256(b).hexdigest()


def read(p):
    return json.loads(p.read_bytes())


def sources():
    raw=subprocess.check_output(['git','show','HEAD:'+ZIP],cwd=ROOT)
    replay=read(HERE/'part09-replay-20261229.json')
    assert sha(raw)==replay['sha256']
    with ZipFile(BytesIO(raw)) as z:
        def get(path):
            return z.read('architecture-experiments/'+path)
        previous,current=[get(LAB+f'runs/cpu-fixed-v{n}/report.json') for n in [1,2]]
        assert replay['rows'][3]['lab']==49 and sha(current)==replay['rows'][3]['fresh']==replay['rows'][3]['saved']
        v1,v2=json.loads(previous),json.loads(current)
        assert v1!=v2 and dict(v1,sources=v2['sources'])==v2
        for root,version in [(LAB,v2),(HIST,v1)]:
            for name,key in version['sources'].items():
                blob=get(root+name)
                assert sha(blob)==key and blob==(ROOT/root/name).read_bytes(),name
        assert {n for n,v in v1['sources'].items() if v!=v2['sources'][n]}=={'verify_saved.py','check_examples.py','run.py'}
    sys.path.insert(0,str(ROOT/LAB))
    return v2,dict(path=ZIP,sha256=sha(raw),bytes=len(raw)),[sha(previous),sha(current)]


def alpha_test(ref):
    import run
    spec=importlib.util.spec_from_file_location('earlier_run49',ROOT/HIST/'run.py')
    earlier=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(earlier)
    # Both versions have identical moe/common/mtp/scalar_oracle imports. Only run.py changes here.
    baseline=ref['moe']['auxiliary']
    results=[]
    for alpha in [0.,.01,.03]:
        cfg=deepcopy(ref['config'])
        cfg['moe']['auxiliary_alpha']=alpha
        old,new=[r.moe_report(cfg)['auxiliary'] for r in [earlier,run]]
        assert old['whole_group_loss']==new['whole_group_loss']
        assert math.isclose(new['whole_group_loss'],alpha*100*baseline['whole_group_loss'])
        assert old['mean_of_two_group_losses']==baseline['mean_of_two_group_losses']
        assert math.isclose(new['mean_of_two_group_losses'],alpha*100*baseline['mean_of_two_group_losses'])
        assert new['gradient_error']<1e-15
        results.append(dict(alpha=alpha,whole=new['whole_group_loss'],old=old['mean_of_two_group_losses'],
                            fixed=new['mean_of_two_group_losses']))
    return results


def capacity(ref):
    import moe
    params=moe.make_parameters(ref['config'])
    x=params['x']
    counts=Counter()
    losses={}
    with torch.no_grad():
        full=moe.forward(params)[0]
        assert full.tolist()==ref['moe']['cases']['top1_raw']['output']
        for perm in permutations(range(6)):
            order=torch.tensor(perm)
            params['x']=x[order]
            output,route=moe.forward(params,capacity=2)
            assert route['load_before_capacity'].tolist()==[3,2,1,0]
            assert route['load_after_capacity'].tolist()==[2,2,1,0]
            dropped,=order[route['dropped_rows']].tolist()
            assert dropped==[i for i in perm if i<3][-1]
            back=output[order.argsort()]
            expected=full.clone()
            expected[dropped]=x[dropped]
            assert torch.allclose(back,expected,atol=1e-14,rtol=0)
            counts[dropped]+=1
            loss=moe.primary_loss(back).item()
            assert math.isclose(loss,losses.setdefault(str(dropped),loss),abs_tol=1e-14)
            assert math.isclose(moe.auxiliary(route['probabilities'])[0].item(),ref['moe']['auxiliary']['whole_group_loss'])
        assert counts==Counter({0:240,1:240,2:240})
        assert len(set(losses.values()))==3
    return dict(drops=[counts[i] for i in range(3)],losses=losses)


def future(ref):
    import mtp
    cfg=ref['config']
    tokens,docs=mtp.inputs(cfg)
    labels,mask=mtp.label_table(tokens,docs,3)
    result={}
    for mode in ('parallel','sequential'):
        model=mtp.make_parameters(cfg,mode)
        saved=ref['mtp'][mode]
        logits=mtp.forward(model,tokens,docs,cfg,mode)
        assert logits.tolist()==saved['logits'] and labels.tolist()==saved['labels']
        sums,counts,_,_=mtp.loss_components(logits,tokens,docs)
        assert counts==saved['counts']==[7,4,1]
        loss=mtp.combine_loss(sums,counts)[0]
        assert loss.item()==saved['loss']
        local=[]
        for row in range(2):
            partial,nums,_,_=mtp.loss_components(logits[row:row+1],tokens[row:row+1],docs[row:row+1])
            scaled=mtp.combine_loss(partial,nums,global_counts=counts)[0]
            local.append(dict(counts=nums,sums=[v.item() for v in partial],contribution=scaled.item()))
        assert math.isclose(sum(v['contribution'] for v in local),loss.item())
        predictions={}
        with torch.no_grad():
            for j in [1,2,3,4]:
                # Change a position-specific input embedding, never labels, table parameters or document IDs.
                em=model['embedding'][tokens].clone()
                em[0,j,0]+=.25
                alt=mtp.forward(model,tokens,docs,cfg,mode,em)
                assert torch.equal(logits[1],alt[1])
                change=(alt[0,0]-logits[0,0]).abs().amax(-1).tolist()
                assert [x>1e-10 for x in change]==[mode=='sequential' and index>=j for index in range(3)]
                assert all(v==0 or v>1e-10 for v in change)
                predictions[str(j)]=change
        grad=torch.autograd.grad(loss,logits)[0]
        assert (grad[~mask]==0).all()
        assert (grad[mask].abs().amax(-1)>0).all()
        result[mode]=dict(loss=loss.item(),rows=local,perturb=predictions)
    inputs={mode:[(mtp.prefix_valid(docs,k if mode=='sequential' else 0)).tolist() for k in range(3)]
            for mode in result}
    cases=dict(tokens=tokens.tolist(),docs=docs.tolist(),labels=labels.tolist(),active=inputs,
               names=cfg['mtp']['vocabulary'],counts=counts,auxWeight=cfg['mtp']['lambda'])
    return cases,result

def examples(ref):
    expected=[
        ['[[0, 1], [0, 2], [0, 1], [1, 2], [1, 0], [2, 1]]','[3.1633, 1.012808, 0.03202, -1.01601]'],
        ['[0, 1, 3, 4, 5]'],['[(0, 240), (1, 240), (2, 240)]'],
        ['[7, 4, 1]','[3, 4, 2]','[-100, -100, -100]'],
        ['[1.832024, 0.663995]','2.496019'],['True']]
    results=[]
    for p in PAGES:
        for code in re.findall(r'^```python\n(.*?)^```',p.read_text('utf8'),re.M|re.S):
            s=StringIO()
            scope={}
            with contextlib.redirect_stdout(s):
                exec(compile(code,p.name,'exec'),scope)
            lines=s.getvalue().splitlines()
            assert lines==expected[len(results)],lines
            if 'y' in scope:
                assert scope['y'].tolist()==ref['moe']['cases']['top2_raw']['output']
            if 'labels' in scope:
                assert scope['labels']==ref['mtp']['parallel']['labels']
            if 'contributions' in scope:
                assert abs(sum(scope['contributions'])-ref['mtp']['parallel']['loss'])<1e-7
            results.append(dict(page=p.stem,sha256=sha(code.encode()),stdout=lines))
    assert len(results)==len(expected)
    return results


def main():
    assert __debug__ and sys.version_info[:3]==(3,12,10) and str(torch.__version__)=='2.8.0+cpu'
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    ref,arc,hashes=sources()
    loads=capacity(ref)
    print(loads,flush=True)
    cases,probe=future(ref)
    print(probe,flush=True)
    coefficients=alpha_test(ref)
    print(coefficients,flush=True)
    if '--probe' in sys.argv:
        return
    records=examples(ref)
    result=dict(python=sys.version.split()[0],torch=str(torch.__version__),driver=sha(SELF.read_bytes()),
                pages={p.relative_to(ROOT).as_posix():sha(p.read_bytes()) for p in PAGES},
                archive=arc,versions=hashes,cases=cases,loads=loads,probe=probe,alpha=coefficients,
                listings=records,inMemory=True)
    if '--record' in sys.argv:
        for p,data in [(DATA,cases),(SELF.with_suffix('.json'),result)]:
            with p.open('x',encoding='utf8',newline='\n') as f:
                f.write(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    assert read(SELF.with_suffix('.json'))==result and read(DATA)==cases


if __name__=='__main__':
    main()
