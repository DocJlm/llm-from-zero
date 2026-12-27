"""One-process CPU loss/gradient check. Does not emulate a distributed communication backend."""
from pathlib import Path
from hashlib import sha256
import torch
from torch.nn import functional as F
from part17_reader_zip import HERE,ROOT,digest,read,write

SELF=Path(__file__).resolve()
INDEX=HERE/'remaining-model-files-20261227.json'
DOC='docs/zh-cn/course/12-training-systems/data-parallel-training.md'


def example(parts):
    n=max(map(len,parts))
    target=torch.tensor([row+[0.]*(n-len(row)) for row in parts],dtype=torch.float64)
    labels=torch.where(target>0,0,-100).long()
    # Class zero has logit zero. With other logit log(exp(loss)-1), CE is the requested value.
    other=target.clamp_min(1.).expm1().log()
    logits=torch.stack([torch.zeros_like(target),other],dim=-1).requires_grad_()
    take=labels!=-100
    count=take.sum(dim=1)
    point=F.cross_entropy(logits.reshape(-1,2),labels.flatten(),ignore_index=-100,
                          reduction='none').reshape_as(labels)
    torch.testing.assert_close(point,target,rtol=1e-13,atol=1e-13)
    g=F.cross_entropy(logits.reshape(-1,2),labels.flatten(),ignore_index=-100,reduction='mean')
    sums=torch.stack([F.cross_entropy(x,y,ignore_index=-100,reduction='sum')
                      for x,y in zip(logits,labels,strict=True)])
    combined=sums.sum()/count.sum()
    gradients=[torch.autograd.grad(metric,logits,retain_graph=True)[0] for metric in (g,combined)]
    err=(gradients[0]-gradients[1]).abs().max().item()
    assert err<1e-13 and abs(g.item()-combined.item())<1e-13 and not gradients[0][~take].count_nonzero()
    report=dict(parts=parts,valid=count.tolist(),globalMean=g.item(),fromSums=combined.item(),
                gradientError=err,logitGradient=gradients[0].tolist())
    if count.min().item():
        average=(sums/count).mean()
        local_grad=torch.autograd.grad(average,logits)[0]
        error=(local_grad-gradients[0]).abs().max().item()
        assert (error<1e-13)==(len(set(map(len,parts)))==1)
        report.update(meanOfMeans=average.item(),meanOfMeansGradError=error)
    else:
        report.update(meanOfMeans=None,reason='undefined mean for an empty partition')
    return report


def main():
    torch.set_num_threads(1)
    index=read(INDEX)
    file,=[r for r in index['records'] if r['path']=='src/olmo_core/nn/cross_entropy_loss.py']
    text=(ROOT/DOC).read_text('utf8').split('{#three-plus-one}',1)[1].split('### ',1)[0]
    assert '1、3、5' in text and '(3+7)/2=5' in text and '(1+3+5+7)/4=4' in text
    cases=[example(rows) for rows in ([[1.,3.,5.],[7.]],[[1.,3.],[5.,7.]],[[1.,3.,5.,7.],[]])]
    assert all(abs(c['globalMean']-4.)<1e-13 for c in cases) and abs(cases[0]['meanOfMeans']-5.)<1e-13
    assert cases[0]['logitGradient'][0]+cases[0]['logitGradient'][1][:1]==cases[2]['logitGradient'][0]
    data=dict(script=digest(SELF),prior=digest(INDEX),files=[file['old'],file['later']],
              lesson=DOC,section=sha256(text.encode()).hexdigest(),torch=torch.__version__,dtype='float64',
              device='cpu',distributed=False,upstreamExecuted=False,cases=cases)
    out=SELF.with_suffix('.json')
    if not out.exists():write(out,data)
    assert read(out)==data
    print([(c['valid'],c['globalMean'],c['meanOfMeans'],c['gradientError'],c.get('meanOfMeansGradError')) for c in cases])


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    main()
