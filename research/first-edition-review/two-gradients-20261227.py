"""Reproduce both lessons, including the nine reviewed Python snippets."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
import math
from pathlib import Path
import re
import sys

import torch


SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
PAGES={
 'docs/zh-cn/course/04-neural-networks/autograd.md':'9288dc13913baa5308997d7275a50a114acb1cd4c05b5ddaed2a8447d1c62ec1',
 'docs/zh-cn/course/10-finetuning/choosing-adaptation.md':'7004fa3be3bede4931c6dd3c0fb3e170ea4878164970c66ebc3f4e4d319af876',
}


def snippets():
    outputs=[]
    states=[]
    for path,expected in PAGES.items():
        data=(ROOT/path).read_bytes()
        if sha256(data).hexdigest()!=expected:
            raise ValueError('Re-read this source before running changed code: '+path)
        examples=re.findall(r'\x60{3}python\n(.*?)\x60{3}',data.decode(),re.S)
        for n,body in enumerate(examples,1):
            with redirect_stdout(StringIO()) as stdout:
                state={}
                exec(compile(body,f'{path}:{n}','exec'),state)
            states.append(state)
            outputs.append(stdout.getvalue().splitlines())
    a,b,c,d,e,f,g,h,i=states
    assert (a['w'].grad.item(),a['u'].grad.item(),a['loss'].item())==(42,14,49)
    assert (a['w'].is_leaf,a['u'].is_leaf,a['loss'].is_leaf)==(True,False,False)
    assert b['x'].grad.item()==b['manual']==140 and abs(b['numerical']-140)<1e-7
    assert [float(row.split()[-1]) for row in outputs[2]]==[4,8,4,4]
    assert [row.split()[-2:] for row in outputs[3][:2]]==[['8.0','4.0'],['8.0','8.0']]
    assert [d[k].requires_grad for k in ('untracked','x','explicitly_requested')]==[False,True,True]
    assert outputs[4]==['8.0','4.0']
    assert (f['w'].item(),f['b'].item(),f['loss'].item())==(2.5,.675,54.75)
    assert math.isclose(f['new_loss'].item(),3.093125)
    assert g['x'].grad.tolist()==[2,12]
    assert list(map(float,outputs[7]))==[.36,.340550,.986735,.204330]
    assert outputs[8]==['3600 14400 45']
    return outputs


def branches():
    def loss(x):
        value=x.square()
        return value+value.detach()
    x=torch.tensor(2.,dtype=torch.float64,requires_grad=True)
    loss(x).backward()
    assert x.grad.item()==4
    held=x.square().detach().clone()
    rows=[]
    for step in (.01,.001):
        full=((loss(x+step)-loss(x-step))/(2*step)).item()
        frozen=lambda z:z.square()+held
        part=((frozen(x+step)-frozen(x-step))/(2*step)).item()
        assert math.isclose(full,8) and math.isclose(part,4)
        rows.append([step,full,part])
    return dict(autograd=x.grad.item(),differences=rows)


def compare():
    # Every position has the same logit. First use one batch, then split per answer.
    labels=torch.tensor([1.,1.,0.,0.,0.,0.],dtype=torch.float64)
    criterion=torch.nn.BCEWithLogitsLoss(reduction='none')
    report={}
    for key in ('position','answer'):
        expected=.4-(1/3 if key=='position' else 1/2)
        w=torch.tensor(math.log(2/3),dtype=torch.float64,requires_grad=True)
        losses=criterion(w.expand_as(labels),labels)
        obj=losses.mean() if key=='position' else (losses[:2].mean()+losses[2:].mean())/2
        obj.backward()
        joint=w.grad.item()
        w.grad=None
        for part in (labels[:2],labels[2:]):
            local=criterion(w.expand_as(part),part)
            (local.sum()/6 if key=='position' else local.mean()/2).backward()
        split=w.grad.item()
        assert all(math.isclose(v,expected,abs_tol=1e-14,rel_tol=0) for v in (joint,split))
        report[key]=dict(loss=obj.item(),joint=joint,split=split,expected=expected)
    assert report['position']['joint']>0>report['answer']['joint']
    return report


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    torch.set_num_threads(1)
    result=dict(pages=PAGES,driver=sha256(SELF.read_bytes()).hexdigest(),python=sys.version.split()[0],
                torch=torch.__version__,stdout=snippets(),branches=branches(),average=compare())
    dest=SELF.with_suffix('.json')
    if not dest.exists():dest.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    assert result==json.loads(dest.read_bytes())
    print(len(result['stdout']),result['branches'],result['average'])
