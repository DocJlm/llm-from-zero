"""Independent recount/replay/attention calculation; no production import."""
import argparse
import collections
import hashlib
import json
import math
from pathlib import Path
import random

import torch

HERE=Path(__file__).resolve().parent
DEFAULT=HERE/'outputs'/'cpu-float64-20260920'


def load(path):return json.loads(path.read_text(encoding='utf8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def nested_tuple(x):return tuple(nested_tuple(v) for v in x) if isinstance(x,list) else x


def verify(directory):
    torch.set_num_threads(1)
    r=load(directory/'report.json');data=load(HERE/'corpus.json')['documents'];cfg=load(HERE/'config.json')
    assert r['config']==cfg==load(directory/'config.json')
    for name,digest in r['source_sha256'].items():assert sha(HERE/name)==digest,name
    chars=sorted(set(''.join(d['text'] for d in data)));mapping={c:i+3 for i,c in enumerate(chars)}
    assert chars==r['vocabulary']['characters']==load(directory/'vocabulary.json')['characters']
    identity_data=dict(corpus_sha256=sha(HERE/'corpus.json'),vocabulary=r['vocabulary'],config=cfg)
    identity=hashlib.sha256(json.dumps(identity_data,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    assert identity==r['identity']
    seq={d['id']:[1]+[mapping[c] for c in d['text']]+[2] for d in data}
    domains=['concept','code','qa'];groups=[[d['id'] for d in data if d['domain']==dom] for dom in domains]
    by_id={d['id']:d for d in data}
    counts=[sum(len(seq[k])-1 for k in g) for g in groups]
    assert counts==[37,72,85] and sum(counts)==194
    assert {d['id']:len(seq[d['id']])-1 for d in data}==load(HERE/'hand-oracle.json')['per_document_targets']
    means=[u/len(g) for u,g in zip(counts,groups)]
    def normalize(xs):return [x/math.fsum(xs) for x in xs]
    q_power=normalize([math.sqrt(u) for u in counts])
    expected_ps=[normalize([len(g) for g in groups]),normalize([q/m for q,m in zip([.5,.25,.25],means)]),normalize([q/m for q,m in zip(q_power,means)])]
    def replay(p,n,state=None):
        rng=random.Random(cfg['seed'])
        used=draw=cursor=0;pending=None
        if state is not None:
            rng.setstate(nested_tuple(state['rng']))
            used,draw,cursor,pending=[state[k] for k in ['consumed','draw_count','cursor','pending']]
        out=[]
        while len(out)<n:
            if pending is None:
                u=rng.random();cut=p[0]
                domain=0 if u<cut else (1 if u<cut+p[1] else 2)
                pending=rng.choice(groups[domain]);cursor=0;draw+=1
            out.append(dict(index=used,draw=draw,id=pending,domain=by_id[pending]['domain'],
                            target_offset=cursor,input_token=seq[pending][cursor],target_token=seq[pending][cursor+1]))
            used+=1;cursor+=1
            if cursor==len(seq[pending])-1:pending=None;cursor=0
        return out,dict(consumed=used,draw_count=draw,cursor=cursor,pending=pending,rng=json.loads(json.dumps(rng.getstate())))
    for sample,expected_p in zip(r['sampling'],expected_ps):
        p=sample['plan']['domain_document_probabilities']
        assert all(abs(x-y)<1e-15 for x,y in zip(p,expected_p))
        events,state=replay(p,256)
        name=sample['plan']['name']
        disk_events=[json.loads(s) for s in (directory/(name+'-events.jsonl')).read_text(encoding='utf8').splitlines()]
        assert events==sample['events']==disk_events
        assert all(state[k]==sample['final_state'][k] for k in state)
        middle=load(directory/(name+'-midpoint.json'))
        assert middle==sample['midpoint']
        assert middle['identity']==sample['final_state']['identity']==identity
        prefix,_=replay(p,77);suffix,resumed=replay(p,179,middle)
        assert prefix+suffix==events and resumed==state
        actual=collections.Counter(e['domain'] for e in events)
        assert dict(actual)==sample['summary']['domain_targets']
        unique={(e['id'],e['target_offset']) for e in events}
        assert len(unique)==sample['summary']['unique_target_positions_seen']
        assert 256-len(unique)==sample['summary']['repeated_target_presentations']
        q=normalize([x*m for x,m in zip(p,means)])
        assert all(abs(a-b)<1e-14 for a,b in zip(q,sample['plan']['long_run_target_shares']))

    # Construct rows and masks from original strings, independent of packer functions.
    packed=r['packing'];selected=[seq[k] for k in cfg['packing_document_ids']]
    flat=sum(selected,[]);segments=sum([[n]*len(s) for n,s in enumerate(selected)],[])
    positions=sum([list(range(len(s))) for s in selected],[]);width=48
    inputs=flat[:-1]+[0]*(width-len(flat)+1)
    labels=[flat[i+1] if segments[i]==segments[i+1] else -100 for i in range(len(flat)-1)]
    labels += [-100]*(width-len(labels));seg=segments[:-1]+[-1]*(width-len(flat)+1)
    pos=positions[:-1]+[0]*(width-len(flat)+1)
    row=packed['rows'][0]
    assert (inputs,labels,seg,pos)==tuple(row[k] for k in ['inputs','labels','segments','positions'])
    mask=[[((i>=j and seg[i]>=0 and seg[i]==seg[j]) or (seg[i]<0 and i==j)) for j in range(width)] for i in range(width)]
    assert mask==packed['block_mask'][0]
    assert sum(y!=-100 for y in labels)==43
    dtype=torch.float64;V=len(chars)+3;D=8
    def tensor(x):return torch.tensor(x,dtype=dtype)
    # Recreate explicitly specified formula parameters as free leaves.
    E=(.3*torch.sin(torch.arange(V*D,dtype=dtype).reshape(V,D)*.173)).requires_grad_()
    P=(.2*torch.cos(torch.arange(width*D,dtype=dtype).reshape(width,D)*.119)).requires_grad_()
    delta=.03*torch.sin(torch.arange(D*D,dtype=dtype).reshape(D,D))
    Q=(.7*torch.eye(D,dtype=dtype)+delta).requires_grad_()
    K=(.9*torch.eye(D,dtype=dtype)-delta).requires_grad_()
    W=(torch.eye(D,dtype=dtype)+delta).requires_grad_()
    H=(.25*torch.cos(torch.arange(D*V,dtype=dtype).reshape(D,V)*.071)).requires_grad_()
    parameters=[E,P,Q,K,W,H]
    # Row-wise lists explicitly select legal keys, avoiding production masked_fill.
    def calculate(ids,position_ids,legal,embedding=None):
        x=(E[ids] if embedding is None else embedding)+P[position_ids]
        q=x@Q;k=x@K;v=x@W;outputs=[];attention=[]
        for i,permitted in enumerate(legal):
            indices=[j for j,a in enumerate(permitted) if a]
            scores=(k[indices]@q[i])/math.sqrt(D)
            prob=(scores-scores.max()).exp();prob=prob/prob.sum()
            attended=prob@v[indices];outputs.append((x[i]+attended)@H)
            row=torch.zeros(len(ids),dtype=dtype);row[indices]=prob;attention.append(row)
        return torch.stack(outputs),torch.stack(attention)
    z,attention=calculate(inputs,pos,mask)
    max_difference=float((z.detach()-tensor(packed['packed_logits'][0])).abs().max())
    assert max_difference<1e-12
    assert float((attention.detach()-tensor(packed['packed_attention'][0])).abs().max())<1e-12
    ordinary=[[((j<=i and seg[i]>=0 and seg[j]>=0) or (seg[i]<0 and i==j)) for j in range(width)] for i in range(width)]
    assert ordinary==packed['ordinary_causal_mask'][0]
    first=torch.tensor([s==0 for s in seg]);second=torch.tensor([s==1 and y!=-100 for s,y in zip(seg,labels)])
    for name,legal in [('ordinary_causal',ordinary),('document_block',mask)]:
        emb=E[inputs].detach().clone().requires_grad_()
        before,_=calculate(inputs,pos,legal,emb)
        chosen=before[second];targets=torch.tensor(labels)[second]
        second_loss=(torch.logsumexp(chosen,1)-chosen[torch.arange(len(chosen)),targets]).mean()
        derivative=torch.autograd.grad(second_loss,emb)[0]
        modified=emb.detach().clone();modified[first]+=torch.linspace(.1,.8,D,dtype=dtype)
        after,_=calculate(inputs,pos,legal,modified)
        expected=packed['dependencies'][name]
        assert abs(derivative[first].abs().max().item()-expected['previous_document_input_gradient_max'])<1e-12
        assert abs((before[second]-after[second]).abs().max().item()-expected['later_logits_change_max'])<1e-12
    absolute,_=calculate(inputs,list(range(width)),mask)
    real_targets=torch.tensor(labels)!=-100
    no_reset=(absolute[real_targets]-z[real_targets]).abs().max().item()
    assert abs(no_reset-packed['block_without_position_reset_difference'])<1e-12
    total=0.;independent_losses=[]
    for sequence,expected in zip(selected,packed['independent_logits']):
        n=len(sequence)-1
        zz,_=calculate(sequence[:-1],list(range(n)),[[j<=i for j in range(n)] for i in range(n)])
        assert float((zz.detach()-tensor(expected)).abs().max())<1e-12
        # Direct stable logsumexp CE, no F.cross_entropy.
        loss=(torch.logsumexp(zz,dim=1)-zz[torch.arange(n),sequence[1:]]).sum()
        independent_losses.append(loss);total=total+loss
    mean=total/43;assert abs(mean.item()-packed['packed_mean_loss'])<1e-12
    grad=torch.autograd.grad(mean,parameters,retain_graph=True)
    flatgrad=torch.cat([g.reshape(-1) for g in grad])
    assert float((flatgrad-tensor(packed['packed_gradient'])).abs().max())<1e-12
    wrong=sum(loss/(len(s)-1) for loss,s in zip(independent_losses,selected))/3
    wronggrad=torch.cat([g.reshape(-1) for g in torch.autograd.grad(wrong,parameters)])
    assert float((wronggrad-tensor(packed['wrong_mean_gradient'])).abs().max())<1e-12
    assert float((wronggrad-flatgrad).abs().max())>.001
    trunc=r['explicit_truncation']
    assert trunc['inputs']==seq['c01'][:5] and trunc['labels']==seq['c01'][1:6]
    assert (trunc['original_targets'],trunc['kept_targets'],trunc['dropped_targets'],trunc['eos_target_kept'])==(8,5,3,False)
    return dict(report_sha256=sha(directory/'report.json'),checks='source hashes; raw counts; independent event replay and disk resume; hand row/mask; row-wise attention; ordinary/block input dependencies; position reset; direct CE and independent-document gradients; truncation',
                sampling_plans=3,events_per_plan=256,valid_packed_targets=43,
                independent_logit_max_difference=max_difference,mean_loss=mean.item(),passed=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--run',type=Path,default=DEFAULT)
    print(json.dumps(verify(parser.parse_args().run),ensure_ascii=False,indent=2))
