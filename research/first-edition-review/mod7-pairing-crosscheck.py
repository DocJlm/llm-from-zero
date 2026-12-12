"""Rebuild the new scores through the separate attention implementation. Never repack weights."""
from collections import Counter
from importlib import import_module
from itertools import product
from pathlib import Path
import platform
import sys

import torch

from part17_reader_zip import HERE,ROOT,digest,read,write

old = import_module('gpt-protocols-forward')
LAB=ROOT/'labs/29-gpt-early/mod7'
PAIR=LAB.parent/'pairing'
MODELS=ROOT/'.references/gpt-protocols-20261209/full'
SIDE=ROOT/'docs/.vitepress/theme/data/mod7-pairs.json'


@torch.inference_mode()
def verify():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    new=read(PAIR/'observed.json')
    display=read(SIDE)
    spec=read(LAB/'frozen/plan.json')
    assert new['original_checkpoints'] and display['seeds']==spec['seeds']
    ids=new['ids']
    assert len(ids)==len(set(map(tuple,ids)))==180
    all_tasks=list(product(range(1,7),range(7)))
    targets=[]
    for u,y,v,z,q in ids:
        (a,b),=[(a,b) for a,b in all_tasks if (a*u+b)%7==y-7 and (a*v+b)%7==z-7]
        assert [a,b] in spec['test']
        targets.append((a*q+b)%7)
    runs=[]
    cases=Counter()
    success=[]
    for i,(seed,run) in enumerate(zip(spec['seeds'],new['results'],strict=True)):
        path=MODELS/str(seed)/'checkpoint.pt'
        receipt=read(LAB/'reference'/str(seed)/'receipt.json')
        assert run['seed']==seed and run['checkpoint']==digest(path)==receipt['checkpoint_sha256']
        state=torch.load(path,weights_only=True,map_location='cpu')
        assert state['seed']==seed and state['step']==2000 and state['plan_sha256']==digest(LAB/'frozen/plan.json')
        weights=state['model']
        assert sum(t.numel() for t in weights.values())==109639
        logits=torch.tensor(run['logits'])
        # Change batch boundaries as well as the implementation. Compare all seven scores.
        fresh=torch.cat([old.predict(weights,chunk) for chunk in torch.tensor(ids).split(17)])
        torch.testing.assert_close(logits,fresh,atol=1e-5,rtol=1e-5)
        assert torch.equal(logits.argmax(-1),fresh.argmax(-1))
        table={tuple(row[-3]):row[-1] for row in read(LAB/'reference'/str(seed)/'scores.json')
               if row[0] in ('clean','reverse') and row[1]==2 and row[2]=='test'}
        indices=[j for j,key in enumerate(ids) if tuple(key) in table]
        assert len(indices)==20
        prior=torch.tensor([table[tuple(ids[j])] for j in indices])
        torch.testing.assert_close(logits[indices],prior,atol=1e-5,rtol=1e-5)
        assert torch.equal(logits[indices].argmax(-1),prior.argmax(-1))
        runs.append(dict(seed=seed,predictions=len(ids),repeat_inputs=len(indices),
            max_abs_delta=(logits-fresh).abs().max().item(),old_max_abs_delta=(prior-logits[indices]).abs().max().item(),
            minimum_top_gap=(-logits.topk(2).values.diff(dim=-1)).min().item()))
        picks=fresh.argmax(-1).reshape(-1,4).tolist()
        for j,(g,pred) in enumerate(zip(display['groups'],picks,strict=True)):
            assert pred==g['predictions'][i]
            a,b,x,y=targets[4*j:4*j+4]
            assert (a,b)==(x,y)
            tag='different' if a!=b else 'same'
            cases[tag+'_both_orders']+=pred==[a,b,a,b]
            cases[tag+'_one_order']+=(pred[:2]==[a,b]) != (pred[2:]==[a,b])
            for offset in (0,2):
                if pred[offset:offset+2]==[a,b]:
                    success.append(dict(group=j+1,seed=seed,direction=offset//2,targets=[a,b],predictions=pred))
    return dict(software=dict(python=platform.python_version(),torch=str(torch.__version__)),
        source=digest(Path(__file__)),separate_forward=digest(Path(old.__file__)),
        observed=digest(PAIR/'observed.json'),display=digest(SIDE),all_argmax_equal=True,
        runs=runs,exploratory_order_effects=dict(cases),both_correct=success)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    result=verify()
    write(Path(__file__).with_suffix('.json'),result)
    print(result['runs'],result['exploratory_order_effects'])
