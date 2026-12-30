"""Recreate the quantities in the notation exercise with actual AdamW steps."""
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import torch

HERE=Path(__file__).resolve()
ROOT=HERE.parents[2]
ARTICLE=ROOT/'docs/zh-cn/course/04-neural-networks/optimizers-and-learning-rate.md'
PAGES=['https://arxiv.org/pdf/1412.6980v9#page=2','https://arxiv.org/pdf/1711.05101v3#page=3']


def trace(multiplier, coefficient):
    p=torch.nn.Parameter(torch.ones((),dtype=torch.float64))
    step=torch.optim.AdamW([p],lr=float(multiplier/10),weight_decay=float(coefficient),
                           foreach=False,fused=False)
    p.grad=torch.zeros_like(p)
    step.step()
    assert step.state[p]['step'].item()==1
    assert step.state[p]['exp_avg'].item()==step.state[p]['exp_avg_sq'].item()==0.
    return p.item()


def main():
    assert torch.__version__=='2.8.0+cpu' and np.__version__=='2.5.3'
    rows=[]
    paper=Fraction(2,100)
    base=Fraction(1,10)
    for s in (Fraction(1),Fraction(1,2),Fraction(0)):
        converted=trace(s,paper/base)
        literal=trace(s,paper)
        ideal=1-s*paper
        assert abs(converted-float(ideal))<1e-15
        assert abs(literal-float(1-s*base*paper))<1e-15
        assert (literal==converted)==(s==0)
        rows.append(dict(multiplier=str(s),paper=str(ideal),ratio=converted,unchanged=literal))
    return dict(torch=torch.__version__,numpy=np.__version__,driver=sha256(HERE.read_bytes()).hexdigest(),
                pages=PAGES,rows=rows)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    data=main()
    dest=HERE.with_suffix('.json')
    if sys.argv[1:]==['--record']:
        with dest.open('x',encoding='utf8',newline='\n') as f:
            json.dump(data,f,ensure_ascii=False,indent=2)
            f.write('\n')
    else:
        assert json.loads(dest.read_bytes())==data
        text=ARTICLE.read_text('utf8')
        assert all(u in text for u in PAGES)
        assert all(s in text for s in ['98%','99.8%',r'$\lambda/\alpha$'])
    print(data['rows'])
