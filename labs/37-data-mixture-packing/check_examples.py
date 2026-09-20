"""Behavior and numerical checks. CPU only; temporary writes are removed."""
import copy
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import tempfile

import torch
import mixture_packing as m


def rejects(fn, error=ValueError):
    try:fn()
    except error:return
    raise AssertionError('expected error was not raised')


def main():
    torch.set_num_threads(1)
    docs,cfg,vocab,mapping,identity=m.load_materials()
    oracle=json.loads((m.HERE/'hand-oracle.json').read_text(encoding='utf8'))
    checks=[]
    def passed(name):checks.append(name)

    assert {d['id']:d['target_count'] for d in docs}==oracle['per_document_targets']
    assert sum(d['target_count'] for d in docs)==oracle['all_targets']
    assert {x['domain']:x['unique_target_positions'] for x in m.domain_stats(docs)}==oracle['domain_targets']
    passed('hand-counted document and domain targets')
    assert len(vocab['characters'])+3==104 and len(set(mapping.values()))==101
    assert m.encode('',mapping)==[] and m.encode('向量',mapping)==[mapping['向'],mapping['量']]
    rejects(lambda:m.encode('🦊',mapping));passed('fixed character vocabulary and unknown rejection')
    for invalid in [[],[0,0],[-1,2],[math.nan,1],[math.inf,1]]:rejects(lambda:m.normalize(invalid))
    assert m.normalize([0,2])==[0,1];passed('finite nonnegative mixture weights')
    stats=m.domain_stats(docs);plans=m.mixture_plans(stats,cfg)
    assert all(abs(q-u/194)<1e-15 for q,u in zip(plans[0]['long_run_target_shares'],[37,72,85]))
    assert all(abs(q-t)<1e-15 for q,t in zip(plans[1]['long_run_target_shares'],[.5,.25,.25]))
    for alpha,expected in [(0,[1/3]*3),(1,[37/194,72/194,85/194])]:
        changed=dict(cfg,power_alpha=alpha)
        q=m.mixture_plans(stats,changed)[2]['long_run_target_shares']
        assert all(abs(a-b)<1e-15 for a,b in zip(q,expected))
    passed('document-to-target probabilities and power endpoints')
    assert all(abs(a-b)<1e-12 for a,b in zip(plans[0]['fixed_12_draw_expected_domain_targets'],[148/3,96,340/3]))
    passed('exact expectation for a fixed number of complete draws')
    p=plans[1]['domain_document_probabilities']
    a=m.DocumentSampler(docs,p,cfg['seed'],identity);zero_state=a.state()
    assert a.take(0)==[] and a.state()==zero_state
    for invalid in [-1,1.0,True]:rejects(lambda:a.take(invalid))
    passed('zero budget preserves state and invalid budgets fail')
    events=a.take(256)
    for plan in plans:
        prob=plan['domain_document_probabilities']
        whole=m.DocumentSampler(docs,prob,cfg['seed'],identity);full=whole.take(256)
        partial=m.DocumentSampler(docs,prob,cfg['seed'],identity);prefix=partial.take(77)
        with tempfile.TemporaryDirectory() as tmp:
            checkpoint=Path(tmp)/'state.json'
            checkpoint.write_text(json.dumps(partial.state()),encoding='utf8')
            restored=m.DocumentSampler(docs,prob,0,identity)
            restored.restore(json.loads(checkpoint.read_text(encoding='utf8')))
            assert prefix+restored.take(179)==full and restored.state()==whole.state()
    passed('all three samplers resume exactly through a real JSON file')
    split=m.DocumentSampler(docs,p,cfg['seed'],identity);split.take(77);state=split.state()
    assert state['pending'] is not None and state['cursor']>0
    lost_cursor=copy.deepcopy(state);lost_cursor['cursor']=0
    b=m.DocumentSampler(docs,p,0,identity);b.restore(lost_cursor)
    assert b.take(179)!=events[77:]
    lost_rng=copy.deepcopy(state);lost_rng['rng']=m.DocumentSampler(docs,p,0,identity).state()['rng']
    b.restore(lost_rng);assert b.take(179)!=events[77:]
    passed('missing cursor and missing RNG demonstrably alter the sequence')
    for key,value in [('identity','other'),('cursor',999),('consumed',-1),('version',2)]:
        bad=copy.deepcopy(state);bad[key]=value
        rejects(lambda:b.restore(bad))
    passed('incompatible sampler identity and cursor rejection')
    random.seed(17);global_before=random.getstate()
    m.DocumentSampler(docs,p,3,identity).take(33)
    assert random.getstate()==global_before;passed('sampler leaves global RNG alone')
    summary=m.event_summary(events,docs)
    assert sum(summary['domain_targets'].values())==256
    assert summary['unique_target_positions_seen']+summary['repeated_target_presentations']==256
    assert summary['document_draws']-summary['unique_document_ids']==summary['repeated_draws']
    passed('actual exposure accounting closes')

    tiny=[dict(id='a',sequence=[1,3,2],target_count=2),dict(id='b',sequence=[1,4,5,2],target_count=3)]
    row=m.make_row(tiny,8);o=oracle['mini_example']
    for key in ['inputs','labels','segments','positions']:assert row[key]==o[key]
    _,y,s,_=m.tensors([row]);mask=m.allowed_mask(s)
    assert [torch.where(r)[0].tolist() for r in mask[0]]==o['allowed_key_indices']
    assert int((y!=-100).sum())==o['valid_targets'];passed('hand oracle for shift boundary positions and block mask')
    repeated=m.make_row([tiny[0],tiny[0]],5)
    assert repeated['segments']==[0,0,0,1,1]
    assert not m.allowed_mask(m.tensors([repeated])[2])[0,3,0]
    passed('same source repeated creates distinct document occurrences')
    empty=dict(id='empty',sequence=[1,2],target_count=1)
    assert m.make_row([empty],1)['labels']==[2]
    for func in [lambda:m.pack_documents([],3),lambda:m.padded_documents([]),
                 lambda:m.pack_documents(tiny,1),lambda:m.make_row(tiny,2),
                 lambda:m.pack_documents(tiny,True)]:rejects(func)
    passed('empty text has EOS target while invalid packing and overlength fail')
    all_rows=m.pack_documents(docs,48)
    assert sum(y!=-100 for r in all_rows for y in r['labels'])==194
    assert [x for r in all_rows for x in r['document_ids']]==[d['id'] for d in docs]
    passed('whole-document packing preserves every target and document order')
    trunc=m.explicit_prefix(docs[0],5)
    assert trunc['kept_targets']==5 and trunc['dropped_targets']==3 and not trunc['eos_target_kept']
    assert 2 not in trunc['labels'] and m.explicit_prefix(docs[0],100)['eos_target_kept']
    rejects(lambda:m.explicit_prefix(docs[0],0));passed('explicit prefix records lost targets without inventing EOS')
    assert mask.any(-1).all() and not mask[0,:6,6:].any()
    causal=m.allowed_mask(s,'causal');assert causal[0,3,0] and not mask[0,3,0]
    rejects(lambda:m.allowed_mask(s,'unknown'));passed('safe PAD query rows and exact causal versus block distinction')
    z=torch.zeros(1,3,4,dtype=torch.float64,requires_grad=True)
    labels=torch.tensor([[2,-100,1]])
    total,count=m.loss_sum(z,labels);(total/count).backward()
    assert count==2 and abs(float(total.detach())-2*math.log(4))<1e-14
    assert torch.equal(z.grad[0,1],torch.zeros(4,dtype=torch.float64))
    rejects(lambda:m.loss_sum(z,torch.full((1,3),-100)))
    passed('CE denominator ignored logit gradient and all-ignored rejection')
    probe=m.packing_probe(docs,cfg,104)
    assert (probe['valid_targets'],probe['packed_slots'],probe['padded_slots'])==(43,48,60)
    assert probe['independent_logits_max_difference']<1e-12
    assert probe['correct_gradient_max_difference']<1e-12 and probe['wrong_gradient_max_difference']>.001
    assert probe['block_without_position_reset_difference']>1e-8
    passed('real attention document isolation independent matching positions and weighted gradient')
    # Numerical derivative checks a genuine model parameter, not only CE in isolation.
    selected=[docs[0],docs[3],docs[6]];i,y,s,pos=m.tensors(m.pack_documents(selected,48))
    model=m.TinyAttention(104);allowed=m.allowed_mask(s)
    def objective():
        zz,_,_=model(i,pos,allowed);ss,nn=m.loss_sum(zz,y);return ss/nn
    loss=objective();loss.backward();analytic=model.head.grad[0,0].item()
    original=model.head[0,0].item();h=1e-5
    with torch.no_grad():
        model.head[0,0]=original+h;plus=objective().item()
        model.head[0,0]=original-h;minus=objective().item()
        model.head[0,0]=original
    assert abs((plus-minus)/(2*h)-analytic)<1e-9
    passed('central difference for packed model parameter')
    with tempfile.TemporaryDirectory() as tmp:
        script=str(m.HERE/'mixture_packing.py');out=Path(tmp)/'new-output'
        cmd=[sys.executable,'-X','utf8',script,'--output',str(out)]
        completed=subprocess.run(cmd,cwd=tmp,capture_output=True,text=True,encoding='utf8')
        assert completed.returncode==0,completed.stderr
        before=m.sha(out/'report.json')
        retry=subprocess.run(cmd,cwd=tmp,capture_output=True,text=True,encoding='utf8')
        assert retry.returncode!=0 and '拒绝覆盖' in retry.stderr and m.sha(out/'report.json')==before
    passed('CLI works outside repository and refuses existing output without changes')
    print(json.dumps(dict(checks=len(checks),passed=checks),ensure_ascii=False,indent=2))


if __name__=='__main__':main()
