"""Original CPU probes for document mixtures and document-isolated packing.

No training, network, weights, or benchmark claims. Float64 CPU; explicit target
counts. Sampler state includes an unfinished document, not only an RNG state.
"""
from pathlib import Path
import argparse
import collections
import hashlib
import json
import math
import platform
import random

import torch
from torch import nn
from torch.nn import functional as F

HERE = Path(__file__).resolve().parent
PAD, BOS, EOS, IGNORE = 0, 1, 2, -100
DOMAINS = ('concept', 'code', 'qa')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def canonical_sha(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(',', ':')).encode()).hexdigest()


def load_materials():
    corpus = json.loads((HERE/'corpus.json').read_text(encoding='utf8'))
    config = json.loads((HERE/'config.json').read_text(encoding='utf8'))
    docs = corpus['documents']
    if len({d['id'] for d in docs}) != len(docs):
        raise ValueError('文档ID重复')
    for d in docs:
        if d['domain'] not in DOMAINS or not isinstance(d['text'], str):
            raise ValueError('文档领域或正文类型错误')
    chars = sorted(set(''.join(d['text'] for d in docs)))
    vocabulary = {'special': {'PAD': PAD, 'BOS': BOS, 'EOS': EOS},
                  'characters': chars, 'rule': 'sorted Unicode code points; IDs start at 3'}
    mapping = {char: i+3 for i, char in enumerate(chars)}
    for d in docs:
        d['tokens'] = encode(d['text'], mapping)
        d['sequence'] = [BOS] + d['tokens'] + [EOS]
        d['target_count'] = len(d['tokens'])+1
    identity = canonical_sha({'corpus_sha256': sha(HERE/'corpus.json'),
                              'vocabulary': vocabulary, 'config': config})
    return docs, config, vocabulary, mapping, identity


def encode(text, mapping):
    unknown = sorted(set(text)-set(mapping))
    if unknown:
        raise ValueError(f'词表没有这些字符：{unknown!r}；不静默丢弃或假装已知')
    return [mapping[c] for c in text]


def normalize(values):
    if not values or any(not math.isfinite(x) or x < 0 for x in values):
        raise ValueError('权重必须是非负有限数，且至少有一项')
    total = math.fsum(values)
    if not math.isfinite(total) or total <= 0:
        raise ValueError('权重之和必须是正有限数')
    return [x/total for x in values]


def domain_stats(docs):
    result = []
    for domain in DOMAINS:
        group = [d for d in docs if d['domain'] == domain]
        if not group:
            raise ValueError(f'领域没有文档：{domain}')
        targets = sum(d['target_count'] for d in group)
        result.append(dict(domain=domain, document_count=len(group),
                           body_tokens=sum(len(d['tokens']) for d in group),
                           unique_target_positions=targets,
                           mean_targets_per_document=targets/len(group)))
    return result


def mixture_plans(stats, config):
    means = [s['mean_targets_per_document'] for s in stats]
    doc_uniform = normalize([s['document_count'] for s in stats])
    desired = normalize(config['desired_target_shares'])
    power = normalize([s['unique_target_positions']**config['power_alpha'] for s in stats])
    plans = []
    for name, p in [('uniform_documents', doc_uniform),
                    ('desired_tokens', normalize([q/m for q,m in zip(desired, means)])),
                    ('power_tokens', normalize([q/m for q,m in zip(power, means)]))]:
        q = normalize([prob*m for prob,m in zip(p, means)])
        plans.append(dict(name=name, domain_document_probabilities=p,
                          long_run_target_shares=q,
                          fixed_12_draw_expected_domain_targets=[12*prob*m for prob,m in zip(p,means)],
                          budget_target_reference=[config['target_budget']*s for s in q],
                          budget_exposure_reference=[config['target_budget']*s/stat['unique_target_positions']
                                                     for s,stat in zip(q,stats)],
                          expectation_scope='12 whole-document draws: exact expectation; fixed-target-budget references: long-run planning approximation, not exact finite-budget expectations'))
    return plans


def tuples(value):
    return tuple(tuples(x) for x in value) if isinstance(value, list) else value


class DocumentSampler:
    def __init__(self, docs, probabilities, seed, identity):
        if len(probabilities) != len(DOMAINS):
            raise ValueError('领域概率长度必须为3')
        self.docs = {d['id']: d for d in docs}
        self.groups = {domain: [d['id'] for d in docs if d['domain']==domain] for domain in DOMAINS}
        if any(not g for g in self.groups.values()):
            raise ValueError('每个领域都需要文档')
        self.p = normalize(probabilities)
        self.rng = random.Random(seed)
        self.identity = identity
        self.consumed = self.draw_count = self.cursor = 0
        self.pending = None

    def _draw(self):
        u = self.rng.random()
        cumulative = 0.
        chosen = len(DOMAINS)-1
        for i, p in enumerate(self.p):
            cumulative += p
            if u < cumulative:
                chosen = i
                break
        self.pending = self.rng.choice(self.groups[DOMAINS[chosen]])
        self.cursor = 0
        self.draw_count += 1

    def take(self, target_count):
        if type(target_count) is not int or target_count < 0:
            raise ValueError('有效目标预算必须是非负整数')
        events = []
        for _ in range(target_count):
            if self.pending is None:
                self._draw()
            doc = self.docs[self.pending]
            events.append(dict(index=self.consumed, draw=self.draw_count, id=doc['id'],
                               domain=doc['domain'], target_offset=self.cursor,
                               input_token=doc['sequence'][self.cursor],
                               target_token=doc['sequence'][self.cursor+1]))
            self.consumed += 1
            self.cursor += 1
            if self.cursor == doc['target_count']:
                self.pending, self.cursor = None, 0
        return events

    def state(self):
        # JSON round trip produces the exact representation written to disk.
        return json.loads(json.dumps(dict(version=1, identity=self.identity, probabilities=self.p,
                          consumed=self.consumed, draw_count=self.draw_count,
                          pending=self.pending, cursor=self.cursor, rng=self.rng.getstate())))

    def restore(self, state):
        if state.get('version') != 1 or state.get('identity') != self.identity or state.get('probabilities') != self.p:
            raise ValueError('续采样版本、材料、词表、配置或概率不匹配')
        for key in ['consumed', 'draw_count', 'cursor']:
            if type(state.get(key)) is not int or state[key] < 0:
                raise ValueError('采样游标必须是非负整数')
        pending, cursor = state['pending'], state['cursor']
        if (pending is None and cursor != 0) or (pending is not None and
                (pending not in self.docs or not 0 <= cursor < self.docs[pending]['target_count'])):
            raise ValueError('文档内游标与当前文档不匹配')
        self.rng.setstate(tuples(state['rng']))
        self.consumed, self.draw_count = state['consumed'], state['draw_count']
        self.pending, self.cursor = pending, cursor


def event_summary(events, docs):
    by_domain = collections.Counter(e['domain'] for e in events)
    unique_draws = {(e['draw'], e['id']) for e in events}
    draws = collections.Counter(doc_id for _, doc_id in unique_draws)
    targets = collections.Counter(e['id'] for e in events)
    positions = collections.Counter((e['id'],e['target_offset']) for e in events)
    return dict(effective_targets=len(events), domain_targets={d:by_domain[d] for d in DOMAINS},
                unique_document_ids=len(draws), document_draws=len(unique_draws),
                repeated_draws=len(unique_draws)-len(draws),
                unique_target_positions_seen=len(positions),
                repeated_target_presentations=len(events)-len(positions),
                per_document=[dict(id=d['id'],draws_started=draws[d['id']],targets_presented=targets[d['id']],
                                   unique_targets=d['target_count'],
                                   mean_target_exposure=targets[d['id']]/d['target_count']) for d in docs])


def make_row(documents, width):
    if type(width) is not int or width < 1 or not documents:
        raise ValueError('窗口必须为正整数，文档集合不能为空')
    flat, segments, positions = [], [], []
    for segment, doc in enumerate(documents):
        seq=doc['sequence']
        flat.extend(seq);segments.extend([segment]*len(seq));positions.extend(range(len(seq)))
    if not flat or len(flat)-1 > width:
        raise ValueError('完整文档不能装入指定窗口；请另开窗口或显式记录截断')
    inputs, labels = flat[:-1], flat[1:]
    seg, pos = segments[:-1], positions[:-1]
    labels=[target if segments[i]==segments[i+1] else IGNORE for i,target in enumerate(labels)]
    padding=width-len(inputs)
    return dict(inputs=inputs+[PAD]*padding,labels=labels+[IGNORE]*padding,
                segments=seg+[-1]*padding,positions=pos+[0]*padding,
                document_ids=[d['id'] for d in documents],input_positions_before_pad=len(inputs))


def pack_documents(documents, width):
    if type(width) is not int or width < 1 or not documents:
        raise ValueError('窗口必须为正整数，文档集合不能为空')
    rows, group = [], []
    for doc in documents:
        if len(doc['sequence'])-1 > width:
            raise ValueError(f"文档 {doc['id']} 超过窗口，禁止静默截断")
        if group and sum(len(d['sequence']) for d in group)+len(doc['sequence'])-1 > width:
            rows.append(make_row(group,width));group=[]
        group.append(doc)
    if group:rows.append(make_row(group,width))
    return rows


def padded_documents(documents):
    if not documents:raise ValueError('文档集合不能为空')
    width=max(d['target_count'] for d in documents)
    return [make_row([d],width) for d in documents]


def explicit_prefix(doc, limit):
    """Keep existing next-token pairs; never invent EOS at a cut boundary."""
    if type(limit) is not int or limit < 1:
        raise ValueError('截断上限必须为正整数')
    n=min(limit,doc['target_count'])
    return dict(id=doc['id'], original_targets=doc['target_count'], kept_targets=n,
                dropped_targets=doc['target_count']-n,
                inputs=doc['sequence'][:n],labels=doc['sequence'][1:n+1],
                eos_target_kept=(n==doc['target_count']),
                scope='prefix demonstration only; not silently used by the packer')


def allowed_mask(segments, mode='block'):
    if mode not in ['block','causal']:
        raise ValueError('mask模式只能是block或causal')
    batch,length=segments.shape
    causal=torch.arange(length)[:,None] >= torch.arange(length)[None,:]
    real=segments >= 0
    allowed=causal[None,:,:] & real[:,:,None] & real[:,None,:]
    if mode=='block':allowed &= segments[:,:,None] == segments[:,None,:]
    # An ignored PAD query gets one finite self entry; real queries never see PAD.
    allowed |= (~real)[:,:,None] & torch.eye(length,dtype=torch.bool)[None,:,:]
    return allowed


def tensors(rows, reset_positions=True):
    inputs=torch.tensor([r['inputs'] for r in rows],dtype=torch.long)
    labels=torch.tensor([r['labels'] for r in rows],dtype=torch.long)
    segments=torch.tensor([r['segments'] for r in rows],dtype=torch.long)
    positions=torch.tensor([r['positions'] for r in rows],dtype=torch.long)
    if not reset_positions:
        positions=torch.arange(inputs.shape[1])[None,:].expand_as(inputs)
    return inputs,labels,segments,positions


class TinyAttention(nn.Module):
    def __init__(self,vocab_size,width=48,hidden=8):
        super().__init__()
        dtype=torch.float64
        self.embedding=nn.Parameter(.3*torch.sin(torch.arange(vocab_size*hidden,dtype=dtype).reshape(vocab_size,hidden)*.173))
        self.position=nn.Parameter(.2*torch.cos(torch.arange(width*hidden,dtype=dtype).reshape(width,hidden)*.119))
        eye=torch.eye(hidden,dtype=dtype)
        offset=.03*torch.sin(torch.arange(hidden*hidden,dtype=dtype).reshape(hidden,hidden))
        self.wq=nn.Parameter(.7*eye+offset)
        self.wk=nn.Parameter(.9*eye-offset)
        self.wv=nn.Parameter(eye+offset)
        self.head=nn.Parameter(.25*torch.cos(torch.arange(hidden*vocab_size,dtype=dtype).reshape(hidden,vocab_size)*.071))

    def forward(self,inputs,positions,allowed,embeddings=None):
        embedded=self.embedding[inputs] if embeddings is None else embeddings
        x=embedded+self.position[positions]
        q,k,v=x@self.wq,x@self.wk,x@self.wv
        scores=(q@k.transpose(-1,-2))/math.sqrt(q.shape[-1])
        weights=scores.masked_fill(~allowed,-torch.inf).softmax(-1)
        logits=(x+weights@v)@self.head
        return logits,weights,embedded


def loss_sum(logits,labels):
    count=int((labels!=IGNORE).sum())
    if count==0:raise ValueError('没有有效目标，不能做平均')
    return F.cross_entropy(logits.reshape(-1,logits.shape[-1]),labels.reshape(-1),
                           ignore_index=IGNORE,reduction='sum'),count


def gradient_vector(model):
    return torch.cat([p.grad.reshape(-1) if p.grad is not None else torch.zeros_like(p).reshape(-1)
                      for p in model.parameters()])


def packing_probe(docs,config,vocab_size):
    selected=[next(d for d in docs if d['id']==key) for key in config['packing_document_ids']]
    rows=pack_documents(selected,config['packing_window'])
    padded=padded_documents(selected)
    model=TinyAttention(vocab_size,config['packing_window'],config['hidden_size'])
    inputs,labels,segments,positions=tensors(rows)
    block=allowed_mask(segments,'block');causal=allowed_mask(segments,'causal')
    logits,weights,_=model(inputs,positions,block)
    packed_sum,n=loss_sum(logits,labels)
    independent=[];diffs=[]
    for segment,doc in enumerate(selected):
        row=make_row([doc],doc['target_count'])
        i,y,s,p=tensors([row]);z,_,_=model(i,p,allowed_mask(s))
        active=(segments[0]==segment)&(labels[0]!=IGNORE)
        diffs.append(float((logits[0,active]-z[0]).abs().max().detach()))
        independent.append(z)
    padded_i,padded_y,padded_s,padded_p=tensors(padded)
    padded_z,_,_=model(padded_i,padded_p,allowed_mask(padded_s))
    padded_sum,padded_n=loss_sum(padded_z,padded_y)
    target_segment=1
    last_labels=labels.clone();last_labels[segments!=target_segment]=IGNORE
    deps={}
    first=(segments==0)
    second=(segments==target_segment)&(labels!=IGNORE)
    for name,mask in [('ordinary_causal',causal),('document_block',block)]:
        emb=model.embedding[inputs].detach().clone().requires_grad_()
        original,_,_=model(inputs,positions,mask,embeddings=emb)
        total,denom=loss_sum(original,last_labels)
        grad=torch.autograd.grad(total/denom,emb)[0]
        changed=emb.detach().clone();changed[first]+=torch.linspace(.1,.8,config['hidden_size'],dtype=torch.float64)
        altered,_,_=model(inputs,positions,mask,embeddings=changed)
        deps[name]=dict(previous_document_input_gradient_max=float(grad[first].abs().max()),
                        later_logits_change_max=float((original[second]-altered[second]).abs().max().detach()))
    _,_,_,absolute=tensors(rows,reset_positions=False)
    absolute_z,_,_=model(inputs,absolute,block)
    wrong_positions=float((absolute_z[labels!=IGNORE]-logits[labels!=IGNORE]).abs().max().detach())
    model.zero_grad(set_to_none=True);(packed_sum/n).backward();packed_gradient=gradient_vector(model).clone()
    weighted=torch.zeros_like(packed_gradient);wrong=torch.zeros_like(packed_gradient);micro=[]
    for doc in selected:
        i,y,s,p=tensors([make_row([doc],doc['target_count'])])
        z,_,_=model(i,p,allowed_mask(s));total,count=loss_sum(z,y)
        model.zero_grad(set_to_none=True);(total/count).backward();g=gradient_vector(model).clone()
        weighted+=g*(count/n);wrong+=g/len(selected)
        micro.append(dict(id=doc['id'],valid_targets=count,mean_loss=float((total/count).detach()),
                          correct_weight=count/n,wrong_weight=1/len(selected)))
    assert max(diffs)<1e-12 and abs(float((packed_sum-padded_sum).detach()))<1e-10 and n==padded_n
    assert deps['document_block']['previous_document_input_gradient_max']==0
    assert deps['document_block']['later_logits_change_max']==0
    assert deps['ordinary_causal']['previous_document_input_gradient_max']>1e-8
    assert deps['ordinary_causal']['later_logits_change_max']>1e-8
    assert float((packed_gradient-weighted).abs().max())<1e-12
    assert float((packed_gradient-wrong).abs().max())>1e-8 and wrong_positions>1e-8
    return dict(rows=rows,padded_rows=padded,mask_true_means='allowed',
                block_mask=block.tolist(),ordinary_causal_mask=causal.tolist(),
                packed_logits=logits.detach().tolist(),packed_attention=weights.detach().tolist(),
                independent_logits=[x.detach().tolist() for x in independent],
                parameter_shapes={name:list(p.shape) for name,p in model.named_parameters()},
                parameter_count=sum(p.numel() for p in model.parameters()),
                valid_targets=n,packed_slots=inputs.numel(),padded_slots=padded_i.numel(),
                packed_target_occupancy=n/inputs.numel(),padded_target_occupancy=n/padded_i.numel(),
                independent_logits_max_difference=max(diffs),
                packed_mean_loss=float((packed_sum/n).detach()),padded_mean_loss=float((padded_sum/n).detach()),
                dependencies=deps,block_without_position_reset_difference=wrong_positions,
                microbatches=micro,packed_gradient=packed_gradient.tolist(),weighted_gradient=weighted.tolist(),
                wrong_mean_gradient=wrong.tolist(),
                correct_gradient_max_difference=float((packed_gradient-weighted).abs().max()),
                wrong_gradient_max_difference=float((packed_gradient-wrong).abs().max()),
                scope='fixed untrained attention computation; occupancy is a target/slot count, not hardware speed')


def run():
    docs,config,vocabulary,mapping,identity=load_materials()
    torch.set_num_threads(config['torch_threads'])
    stats=domain_stats(docs);plans=mixture_plans(stats,config);sampling=[]
    for plan in plans:
        p=plan['domain_document_probabilities']
        whole=DocumentSampler(docs,p,config['seed'],identity);events=whole.take(config['target_budget'])
        split=DocumentSampler(docs,p,config['seed'],identity);first=split.take(config['resume_after_targets'])
        midpoint=json.loads(json.dumps(split.state()))
        restored=DocumentSampler(docs,p,0,identity);restored.restore(midpoint)
        remainder=restored.take(config['target_budget']-config['resume_after_targets'])
        assert events==first+remainder and whole.state()==restored.state()
        sampling.append(dict(plan=plan,events=events,summary=event_summary(events,docs),
                             midpoint=midpoint,final_state=whole.state(),resume_exact=True))
    return dict(config=config,identity=identity,vocabulary=vocabulary,domain_stats=stats,
                documents=docs,sampling=sampling,packing=packing_probe(docs,config,len(mapping)+3),
                explicit_truncation=explicit_prefix(docs[0],5),
                environment=dict(python=platform.python_version(),torch=torch.__version__,device='cpu',dtype='float64'),
                source_sha256={n:sha(HERE/n) for n in ['corpus.json','config.json','mixture_packing.py']},
                scope='original synthetic teaching corpus; no model training, GPU, external API or pretrained weights')


def save(report,directory):
    directory.mkdir(parents=True,exist_ok=False)
    def write(name,value):
        with (directory/name).open('x',encoding='utf8') as f:
            json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')
    write('report.json',report);write('config.json',report['config']);write('vocabulary.json',report['vocabulary'])
    for sample in report['sampling']:
        name=sample['plan']['name'];write(name+'-midpoint.json',sample['midpoint'])
        with (directory/(name+'-events.jsonl')).open('x',encoding='utf8') as f:
            for event in sample['events']:f.write(json.dumps(event,ensure_ascii=False)+'\n')


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path);args=parser.parse_args()
    if args.output and args.output.exists():parser.error('输出目录已存在，拒绝覆盖，请换一个新路径')
    report=run()
    if args.output:save(report,args.output)
    compact={s['plan']['name']:s['summary']['domain_targets'] for s in report['sampling']}
    compact['packing']={k:report['packing'][k] for k in ['valid_targets','packed_slots','padded_slots','packed_mean_loss','correct_gradient_max_difference','wrong_gradient_max_difference']}
    print(json.dumps(compact,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
