"""One fresh dense AdamW step on the Lab28 position table, with matched prefixes."""
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import platform
import sys
import torch

HERE=Path(__file__).resolve()
ROOT=HERE.parents[2]
DECODER=ROOT/'labs/28-transformer-block/decoder.py'
DATA=ROOT/'docs/.vitepress/theme/data/position-rows.json'
spec=importlib.util.spec_from_file_location('position_decoder',DECODER)
lab=importlib.util.module_from_spec(spec)
sys.modules[spec.name]=lab
spec.loader.exec_module(lab)
RATE=1/8
DECAY=1/4


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def run():
    lab.configure_cpu()
    ids,targets=lab.make_batch()
    large=lab.TinyDecoder()
    small=lab.TinyDecoder(lab.Config(context=4))
    with torch.no_grad():
        large.position_embedding.weight[6,0]=8.
        for key,w in small.named_parameters():
            other=large.get_parameter(key)
            w.copy_(other[:4] if key=='position_embedding.weight' else other)
    counts=[sum(p.numel() for p in m.parameters()) for m in (small,large)]
    assert counts==[1904,1936]
    cases=[]
    for length in range(1,5):
        x,y=ids[:,:length],targets[:,:length]
        results=[]
        for m in (small,large):
            m.zero_grad(set_to_none=True)
            scores=m(x)
            loss=lab.language_loss(scores,y)
            loss.backward()
            table=m.position_embedding.weight
            assert list(scores.shape)==[2,length,7]
            assert table.grad is not None and not table.grad.is_sparse
            assert torch.count_nonzero(table.grad[length:]).item()==0
            assert (table.grad[:length].norm(dim=1)>0).all()
            steps=[]
            for wd in (0.,DECAY):
                # Keep the base model fixed. Each condition uses a fresh copy with its actual loss gradient.
                p=torch.nn.Parameter(table.detach().clone())
                p.grad=table.grad.clone()
                optimizer=torch.optim.AdamW([p],lr=RATE,weight_decay=wd,foreach=False)
                assert not optimizer.state
                optimizer.step()
                assert int(optimizer.state[p]['step'])==1
                expected=table.detach()*(1-RATE*wd)-RATE*table.grad/(table.grad.abs()+1e-8)
                torch.testing.assert_close(p.detach(),expected,atol=1e-14,rtol=0)
                assert torch.equal(p[length:],table[length:]*(1-RATE*wd))
                steps.append(p.detach().clone())
            results.append((scores.detach(),loss.item(),table.grad,*steps))
        # A different extent in the lower triangular mask cannot change its common slice.
        assert torch.equal(results[0][0],results[1][0]) and results[0][1]==results[1][1]
        for i in (2,3,4):assert torch.equal(results[0][i],results[1][i][:4])
        small_params=dict(small.named_parameters())
        for name,p in large.named_parameters():
            if name!='position_embedding.weight':
                assert torch.equal(p.grad,small_params[name].grad)
        scores,loss,grad,plain,decayed=results[1]
        assert (plain[6,0].item(),decayed[6,0].item())==(8.,7.75)
        rows=torch.stack([large.position_embedding.weight[:,0].detach(),grad[:,0],plain[:,0],decayed[:,0]],dim=1)
        cases.append(dict(length=length,shape=list(scores.shape),loss=loss,rows=rows.tolist()))

    # A fifth input works only with the larger position table.
    longer=torch.cat([ids,targets[:,-1:]],dim=1)
    assert list(large(longer).shape)==[2,5,7]
    try:small(longer)
    except ValueError as err:assert 'context limit' in str(err)
    else:raise AssertionError('unexpected fifth position')
    # A missing gradient for the whole parameter is distinct from a zero row of a dense gradient.
    base=large.position_embedding.weight.detach()
    untouched=torch.nn.Parameter(base.clone())
    optimizer=torch.optim.AdamW([untouched],lr=RATE,weight_decay=DECAY,foreach=False)
    optimizer.step()
    assert untouched.grad is None and torch.equal(untouched.detach(),base) and not optimizer.state
    return dict(width=8,batch=2,capacities=[4,8],parameters=counts,rate=RATE,decay=DECAY,
                columns=['before','gradient','plain','decayed'],samples=cases)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    actual=run()
    if sys.argv[1:]==['--record']:
        data=dict(python=platform.python_version(),torch=str(torch.__version__),device='cpu',
                  dtype=str(lab.DTYPE),seed=lab.SEED,decoder=digest(DECODER),driver=digest(HERE),**actual)
        with DATA.open('x',encoding='utf8',newline='\n') as out:
            json.dump(data,out,ensure_ascii=False,allow_nan=False,indent=2)
            out.write('\n')
    saved=json.loads(DATA.read_bytes())
    assert saved['driver']==digest(HERE) and saved['decoder']==digest(DECODER) and saved['seed']==lab.SEED
    for k,v in actual.items():
        if k!='samples':assert v==saved[k]
    for a,b in zip(actual['samples'],saved['samples'],strict=True):
        assert a['shape']==b['shape'] and a['length']==b['length']
        assert abs(a['loss']-b['loss'])<1e-12
        torch.testing.assert_close(torch.tensor(a['rows'],dtype=lab.DTYPE),torch.tensor(b['rows'],dtype=lab.DTYPE),
                                   atol=1e-12,rtol=0)
    print(torch.__version__,actual['parameters'],len(actual['samples']),'lengths',actual['samples'][-1]['rows'][6])
