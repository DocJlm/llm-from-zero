"""Run the current six lessons and compare the Git archive with a rebuild and a fresh CPU replay."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import math
import re
import subprocess
import sys
import torch
from torch.nn import functional as F
from part17_reader_zip import HERE, ROOT, digest, read, write

SELF=Path(__file__).resolve()
bundles=import_module('parts05-06-bundles')
review=import_module('part06-dependencies')
archive=read(HERE/'parts05-06-bundles.json')[1]
name=Path(archive['path']).stem
T=lambda x: torch.tensor(x,dtype=torch.float64)


def compare(got, expected):
    if isinstance(expected,dict):
        assert got.keys()==expected.keys()
        for k in expected:
            compare(got[k],expected[k])
    elif isinstance(expected,list):
        for x,y in zip(got,expected,strict=True):
            compare(x,y)
    elif isinstance(expected,float):
        assert math.isclose(got,expected,abs_tol=1e-12,rel_tol=1e-12),(got,expected)
    else:
        assert got==expected,(got,expected)


def sequence(report):
    seq=report['sequence']
    rnn=torch.nn.RNN(1,1,batch_first=True).double()
    with torch.no_grad():
        for p,value in zip(rnn.parameters(),[1,.5,.25,-.25],strict=True):
            p.fill_(value)
    x=T(seq['scalar_inputs'])
    h=T([[[0.],[0.]]]).requires_grad_()
    states,last=rnn(x,h)
    compare(states.tolist(),seq['rnn_states'])
    probs=torch.cat([last[0],-last[0]],dim=1).softmax(dim=1)
    compare(probs.tolist(),seq['rnn_head_probabilities'])
    grad,=torch.autograd.grad(last.sum(),h)
    product=(.5*(1-states.square())).prod(dim=1)
    torch.testing.assert_close(grad[0],product)
    assert round(grad[0,0,0].item(),6)==.091128
    assert seq['bigram_probabilities']==[[.2,.3,.5]]*2
    return dict(probabilities=probs.tolist(),d_h2_d_h0=grad[0,0,0].item())


def cache_row():
    q=k=torch.zeros(1,1,3,1,dtype=torch.float64)
    v=T([10,20,30]).reshape_as(q)
    run=F.scaled_dot_product_attention
    full=run(q,k,v,is_causal=True)[0,0,:,0].tolist()
    single=q[:,:,-1:]
    upper_left=run(single,k,v,is_causal=True).item()
    explicit=run(single,k,v,attn_mask=torch.arange(3)[None,:]<=torch.tensor([[2]])).item()
    assert full==[10,15,20] and upper_left==10 and explicit==full[-1]
    return dict(full=full,upper_left=upper_left,explicit=explicit)


def layouts():
    cases=[]
    for direct in (False,True):
        for changed in (False,True):
            x=T([[0,1,2,3],[90 if changed else 10,11,12,13]])
            y=x.reshape(2,2,2)
            if not direct:
                y=y.transpose(0,1)
            q=torch.zeros_like(y)
            first=F.scaled_dot_product_attention(q,q,y,is_causal=True)[:,0]
            assert first[:,0].tolist()==[0,(90 if changed else 10) if direct else 2]
            inverse=y if direct else y.transpose(0,1)
            assert torch.equal(inverse.reshape(2,4),x)
            cases.append(dict(direct=direct,changed=changed,inputs=x.tolist(),heads=y.tolist(),first=first.tolist()))
    return cases


def projection(r):
    data=r['multihead']
    x=T(data['x'])
    heads=x.reshape(3,2,2).transpose(0,1)
    raw=heads@heads.transpose(1,2)/math.sqrt(2)
    weights=raw.masked_fill(torch.ones(3,3,dtype=torch.bool).triu(1),-torch.inf).softmax(-1)
    out=weights@heads
    for i,h in enumerate(data['result']['heads']):
        compare(weights[i].tolist(),h['weights'])
        compare(out[i].tolist(),h['output'])
    joined=out.transpose(0,1).reshape(3,4)
    compare(joined.tolist(),data['result']['concatenated'])
    compare((joined@T(data['wo'])).tolist(),data['result']['output'])
    assert data['score_entries']==18 and data['projection_parameters_without_bias']==64
    p=r['permutation']
    compare(p['causal_last_original'],p['causal_last_permuted'])
    assert p['causal_all_rows_equivariance_difference']>.44
    compare(p['learned_form_original_last'],p['content_and_positions_together_last'])
    assert p['learned_form_fixed_slots_permuted_last'][0]-p['learned_form_original_last'][0]>.2
    z=r['positions']
    compare(z['relative_bias_last_weights'],[1/7,2/7,4/7])
    compare(z['relative_bias_last_output'],[170/7])
    return dict(weights=weights[:,-1].tolist(),joined=joined[-1].tolist(),projected=(joined[-1]@T(data['wo'])).tolist(),
                all_rows_error=p['causal_all_rows_equivariance_difference'],fixed=p['learned_form_fixed_slots_permuted_last'][0],
                moved=p['content_and_positions_together_last'][0])


def decoder_probes(decoder,r):
    decoder.configure_cpu()
    model=decoder.TinyDecoder().eval()
    ids,targets=decoder.make_batch()
    logits=model(ids)
    compare(logits[0,0].tolist(),r['batch']['first_position_logits'])
    torch.testing.assert_close(logits[0,0],logits[1,0])
    nll=torch.logsumexp(logits,dim=-1)-logits.gather(-1,targets[...,None]).squeeze(-1)
    compare(nll.mean().item(),r['batch']['mean_nll_nats'])
    compare((nll[1,0]-nll[0,0]).item(),(logits[0,0,1]-logits[0,0,2]).item())
    assert targets[:,0].tolist()==[1,2] and targets[:,1].tolist()==[3,3]
    hidden=model.embed(ids).detach().requires_grad_()
    output=model.forward_hidden(hidden)
    max_forbidden=0.
    visible=[]
    for b in range(2):
        for t in range(4):
            for j in range(7):
                g,=torch.autograd.grad(output[b,t,j],hidden,retain_graph=True)
                visible.append(g[b,:t+1].norm().item())
                g[b,:t+1].zero_()
                max_forbidden=max(max_forbidden,g.abs().max().item())
    assert max_forbidden==0 and min(visible)>0
    with torch.no_grad():
        model.head.weight.copy_(model.token_embedding.weight)
        assert model.head.weight is not model.token_embedding.weight
        copied=sum(p.numel() for p in model.parameters())
        model.head.weight=model.token_embedding.weight
        tied=sum(p.numel() for p in model.parameters())
    assert copied==1936 and tied==1880
    assert r['parameters']['backward_left_parameters_unchanged']
    return dict(first=nll[:,0].tolist(),mean=nll.mean().item(),logits=len(visible),forbidden_max=max_forbidden,
                min_visible_norm=min(visible),copied=copied,tied=tied)


def replay(tmp):
    data=subprocess.check_output(['git','show','HEAD:'+archive['path']],cwd=ROOT)
    stored=tmp/(name+'.zip')
    stored.write_bytes(data)
    built=tmp/'rebuilt.zip'
    assert bundles.build(name,bundles.LABS[name],built)==archive and built.read_bytes()==data
    details={}
    def check(folder,reports,decoder):
        for lab in sorted((folder/'labs').iterdir()):
            report=reports[int(lab.name[:2])]
            expected=read(lab/'validation/default/report.json')
            assert expected['reproduction']['python']=='3.12.10'
            expected['reproduction']['python']=sys.version.split()[0]
            compare(report,expected)
        details.update(sequence=sequence(reports[25]),cache=cache_row(),layouts=layouts(),
                       heads=projection(reports[27]),decoder=decoder_probes(decoder,reports[28]))
    r=review.check(stored,check)
    listings=r['listings']
    codes=[]
    for item in r['chapters']:
        page=(ROOT/item['file']).read_text('utf8')
        codes.append(len(re.findall(r'^`{3}python$',page,re.M)))
    assert codes==[2,1,1,2,2,8] and r['decoder_fragments']['blocks']==6
    assert not any(run['stderr'] for row in listings for run in row['runs'])
    def lines(i,j=0):
        return listings[i-601]['runs'][j]['stdout'].splitlines()
    assert lines(601)[2:]==['0.674102 0.325898','0.325898 0.674102']
    attention=r['original_checks']['attention']
    for row,key in zip(lines(602),['weights','output'],strict=True):
        compare(json.loads(row),attention[0]['values'][key][1][:2])
    assert [json.loads(s) for s in lines(603)[:2]]==details['layouts'][0]['heads'] and lines(603)[2]=='True'
    assert lines(604)==['[1, 0, 2, 0] [2, 0, 2, 0]','False']
    assert lines(604,1)[-1]=='2 [0.909297, -0.416147, 0.019999, 0.9998]'
    assert lines(605)[1:]==['0.999985','1.499978']
    compare(list(map(float,lines(606)[1].split())),details['decoder']['first'])
    compare(float(lines(606)[2]),details['decoder']['mean'])
    assert lines(606,1)[2]=='86.0'
    for row,expected in zip(lines(606,1)[:2],[10000,19000],strict=True):
        assert abs(int(row.split()[0])-expected)<1000
    dependencies=[SELF,Path(review.__file__),Path(review.prior.__file__),Path(bundles.__file__),
                  HERE/'part17_reader_zip.py',HERE/'parts05-06-bundles.json']
    return dict(python=r['python'],torch=r['torch'],package=r['archive'],bytes=len(data),members=r['members'],
                sources={p.relative_to(ROOT).as_posix():digest(p) for p in dependencies},
                pages=r['chapters'],codes=codes,labs=r['lab_replays'],listings=[p['runs'] for p in listings],
                fragments=r['decoder_fragments'],mask=r['loss_mask'],attention=[
                    dict(mode=a['mode'],changed=a['changed'],output=a['values']['output'],weights=a['values']['weights'])
                    for a in attention],**details)


if __name__=='__main__':
    if not __debug__ or sys.version_info[:2]!=(3,12) or torch.__version__!='2.8.0+cpu':
        raise ValueError('Use Python 3.12 and Lab28 CPU requirements with assertions enabled')
    with TemporaryDirectory(prefix='heads06-') as tmp:
        result=replay(Path(tmp))
    assert not Path(tmp).exists()
    print(result['codes'],result['decoder'],result['cache'],'released')
    if '--record' in sys.argv:
        write(SELF.with_suffix('.json'),dict(**result,released=True))
