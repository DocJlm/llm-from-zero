"""Follow-up checks for the two listings added since the original Part IV receipt."""
from fractions import Fraction
from itertools import permutations
import json
import sys
from pathlib import Path
from collections import Counter

import torch
from torch.utils.data import DataLoader, TensorDataset


def branches():
    def evaluate(x, detach):
        a=x.square()
        return a+(a.detach() if detach else a.clone())
    result=[]
    for center in [2.0, -1.0, 0.0]:
        x=torch.tensor(center,dtype=torch.float64,requires_grad=True)
        full, stop=[evaluate(x,d) for d in (False,True)]
        assert float(full.item())==float(stop.item())==2*center**2
        grad=[torch.autograd.grad(t,x)[0].item() for t in (full,stop)]
        assert grad==[4*center,2*center]
        diffs=[]
        fixed=x.detach().square().item()
        for h in (0.01,0.001):
            def raw(t):
                return evaluate(torch.tensor(t,dtype=torch.float64),True).item()
            def held(t):
                return t**2+fixed
            pair=[(f(center+h)-f(center-h))/(2*h) for f in (raw,held)]
            assert max(abs(a-b) for a,b in zip(pair,grad))<1e-10
            diffs.append([h,*pair])
        result.append(dict(x=center,value=full.item(),gradients=grad,central=diffs))
    return result


def batches(drop):
    dataset=TensorDataset(torch.arange(4),torch.tensor([1,2,4,5]),torch.tensor([3,5,8,11]))
    actual,wrong=Fraction(),Fraction()
    counts,missing=Counter(),Counter()
    for order in permutations(range(4)):
        ids=[]
        total=0
        loader=DataLoader(dataset,batch_size=3,sampler=order,drop_last=drop,num_workers=0)
        for i,x,y in loader:
            ids.extend(i.tolist())
            total+=int((2*x-y).square().sum())
        assert ids==list(order[:3] if drop else order)
        assert total==sum([1,1,0,1][k] for k in ids)
        counts[total]+=1
        missing.update(set(range(4))-set(ids))
        actual+=Fraction(total,len(ids))
        wrong+=Fraction(total,len(dataset))
    if drop:
        assert missing=={i:6 for i in range(4)} and counts=={2:18,3:6}
        assert (actual/24,wrong/24)==(Fraction(3,4),Fraction(9,16))
    else:
        assert not missing and counts=={3:24} and actual==wrong==18
    return dict(dropLast=drop,missing=dict(sorted(missing.items())),totals=dict(counts),
                meanOverObserved=str(actual/24),meanOverDataset=str(wrong/24))


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    assert torch.__version__=='2.8.0+cpu'
    data=dict(python=sys.version.split()[0],torch=torch.__version__,branches=branches(),
              batches=[batches(True),batches(False)])
    print(data['batches'])
    if '--record' in sys.argv:
        Path(__file__).with_suffix('.json').write_bytes((json.dumps(data,indent=2)+'\n').encode())
