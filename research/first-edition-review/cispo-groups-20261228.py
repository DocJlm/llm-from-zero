"""Check the Lab137 ZIP and compare CPU gradients for simulated whole-question partitions."""
from hashlib import sha256
from io import BytesIO
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import torch


SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
PIN='571c3928713edbb1911936b1d077eaf2d610face'
ZIP='docs/public/labs/137-cispo-weights/cispo-weights-v2.zip'
HASH='2fde87c3dceaf9d4346aa4b3fa214268da8ae198bf37d6bd618e920273247ff7'
PAGES={'docs/zh-cn/papers/minimax-m1-cispo.md':'d70d0d2de63b1a2927e1ea55d85e8a27af9fbf92f8b067af2141a23bbc752390',
       'docs/zh-cn/labs/cispo-weights.md':'3bc8c8dc0142864bdb29a7a5c69549bd9733e333083bb7749803a06516a893ce'}


def compare():
    from task_data import worlds,prompt,teacher,evaluate_response,population_advantages
    from toy_model import TinyDecoder,pack_sequences,selected_logprobs,group_objective
    dataset=[w for w in worlds() if w['split']=='RL'][:8]
    prompts,responses,advantages=[],[],[]
    for group,w in enumerate(dataset):
        a,b=w['a'],w['b']
        rewards=[]
        for slot in range(8):
            q=prompt(a,b,swap=bool(slot%2))
            r=teacher(a,b,long=slot<=group)
            if slot>=4:r[-2]=10+(r[-2]-10+1)%10
            prompts.append(q)
            responses.append(r)
            rewards.append(evaluate_response(a,b,r,stop_reason='eos',max_response=32)['reward'])
        assert rewards==[1]*4+[0]*4
        advantages.extend(population_advantages(rewards))
    x,y,lengths,mask=pack_sequences(prompts,responses)
    valid=mask.sum(1)
    assert valid.tolist()==list(map(len,responses))
    counts=valid.view(8,8).sum(1)
    assert counts.unique().numel()>1
    ids=torch.arange(8).repeat_interleave(8)
    a=torch.tensor(advantages,dtype=torch.float32)
    torch.manual_seed(137)
    current=TinyDecoder()
    torch.manual_seed(138)
    frozen=TinyDecoder().requires_grad_(False)
    old=selected_logprobs(frozen(x,lengths),y)
    assert not old.requires_grad
    parameters=list(current.parameters())
    assert sum(p.numel() for p in parameters)==398976
    with torch.no_grad():
        ratio=(selected_logprobs(current(x,lengths),y)-old).exp()
        inside=ratio[mask]
        assert min((inside-.8).abs().min(),(inside-1.2).abs().min())>1e-5
        assert inside.min()<.8 and inside.max()>1.2
    def flat():
        result=torch.cat([p.grad.detach().reshape(-1) for p in parameters])
        assert result.isfinite().all()
        return result
    def objective(slice_,method,norm):
        new=selected_logprobs(current(x[slice_],lengths[slice_]),y[slice_])
        return group_objective(new,old[slice_],a[slice_],mask[slice_],ids[slice_],
                               method=method,normalization=norm,group_size=8)
    results={}
    for method,norm in product(['ppo','cispo'],['sample','token']):
        current.zero_grad(set_to_none=True)
        objective(slice(None),method,norm).backward()
        expected=flat()
        # Compute the local derivative directly from the two branches of the clipped estimator.
        active=((a[:,None]>0)&(ratio<1.2))|((a[:,None]<0)&(ratio>.8))
        coefficient=ratio*active if method=='ppo' else ratio.clamp(max=1.2)
        denom=8*valid if norm=='sample' else counts[ids]
        weight=coefficient*mask*a[:,None]/denom[:,None]/8
        current.zero_grad(set_to_none=True)
        z=selected_logprobs(current(x,lengths),y)
        (z*weight).sum().backward()
        analytic=(flat()-expected).abs().max().item()
        assert analytic<2e-6
        rows=[]
        for ranks,micro in [(1,1),(1,2),(2,2),(4,1),(8,1)]:
            subtotal=torch.zeros_like(expected)
            steps=8//(ranks*micro)
            assert steps*ranks*micro==8
            for rank in range(ranks):
                current.zero_grad(set_to_none=True)
                for step in range(steps):
                    start=(step*ranks+rank)*micro*8
                    part=objective(slice(start,start+8*micro),method,norm)
                    (part*(micro*ranks/8)).backward()
                subtotal+=flat()
            averaged=subtotal/ranks
            delta=(averaged-expected).abs().max().item()
            assert delta<2e-6
            wrong=None
            if steps>1:
                wrong=(averaged/steps-expected).abs().max().item()
                assert wrong>1e-4
            rows.append(dict(parts=ranks,groupsPerStep=micro,steps=steps,maxError=delta,extraDivisionError=wrong))
        # A deliberately different reduction weights questions by their total answer length.
        current.zero_grad(set_to_none=True)
        pooled=sum(objective(slice(i*8,i*8+8),method,norm)*counts[i]/counts.sum() for i in range(8))
        pooled.backward()
        mixed=(flat()-expected).abs().max().item()
        assert mixed>1e-4
        results[method+'-'+norm]=dict(analytic=analytic,partitions=rows,lengthWeightedQuestions=mixed)
    return dict(groups=[w['world_id'] for w in dataset],targets=counts.tolist(),
                actionRatios=[inside.min().item(),inside.max().item()],comparisons=results,
                newPolicySamples=0,distributedWorkers=0)


def verify():
    for path,h in PAGES.items():assert sha256((ROOT/path).read_bytes()).hexdigest()==h
    archive=(ROOT/ZIP).read_bytes() if (ROOT/ZIP).is_file() else subprocess.check_output(
        ['git','--no-replace-objects','show',PIN+':'+ZIP],cwd=ROOT)
    assert sha256(archive).hexdigest()==HASH
    with TemporaryDirectory() as temp:
        folder=Path(temp)/'lab137'
        with ZipFile(BytesIO(archive)) as z:
            assert len(z.infolist())==25 and not z.testzip()
            z.extractall(temp)
        for path in folder.glob('*.py'):
            assert (ROOT/'labs/137-cispo-weights'/path.name).read_bytes()==path.read_bytes()
        def call(*args):
            cp=subprocess.run([sys.executable,'-B','-X','utf8',*args],cwd=folder,capture_output=True,timeout=210)
            if cp.returncode:raise RuntimeError((args[0],cp.stderr.decode('utf8','replace')[-620:]))
        call('run.py','--out','math-current')
        call('build-data.py','--out','dataset-current')
        call('check-data.py','--data','dataset-current','--out','checked-current')
        call('resource-budget.py','--out','calculated-current')
        call('check-model.py','--out','fixed-current')
        load=lambda name:json.loads((folder/name/'results.json').read_bytes())
        math,checked,model=map(load,['math-current','checked-current','fixed-current'])
        assert all(r['passed'] for r in (math,checked,model))
        assert math['scalar_cases']==90 and math['finite_difference_comparisons']==270
        assert checked['worlds']==5050 and checked['synthetic_teacher_responses_checked']==2020
        assert model['counts']=={'model_forwards':20,'backward_calls':197,'optimizer_steps':3}
        sys.path.insert(0,str(folder))
        data=compare()
        output=dict(scalar=math['scalar_cases'],differences=math['finite_difference_comparisons'],
            splits=checked['split_counts'],rewards=len(checked['reward_controls']),
            rejected=len(checked['contract_rejections']),checkpoint=model['restore'],counts=model['counts'])
    assert not Path(temp).exists()
    return dict(archive=HASH,source=PIN,pages=PAGES,script=sha256(SELF.read_bytes()).hexdigest(),
                python=sys.version.split()[0],torch=torch.__version__,shipped=output,extra=data)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    torch.set_num_threads(1)
    result=verify()
    dest=SELF.with_suffix('.json')
    if not dest.exists():dest.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    assert result==json.loads(dest.read_bytes())
    print(result['shipped'],result['extra']['targets'])
    for name,c in result['extra']['comparisons'].items():
        print(name,c['analytic'],max(p['maxError'] for p in c['partitions']),c['lengthWeightedQuestions'])
