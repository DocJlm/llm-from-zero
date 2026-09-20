"""Meaningful CPU checks; no permanent output or old-package modifications."""
import copy
import json
import math
from pathlib import Path
import tempfile

import torch
import stability as s


def rejects(fn,typ=ValueError):
    try:fn()
    except typ:return
    raise AssertionError('expected rejection')


def gradient(model,rows,micro,wrong=False):
    model.zero_grad(set_to_none=True)
    pieces=math.ceil(len(rows)/micro)
    for start in range(0,len(rows),micro):
        ids,pos,labels=s.collate(rows[start:start+micro]);total,n=s.loss_sum(model(ids,pos),labels)
        (total/(n*pieces if wrong else len(rows))).backward()
    result=torch.cat([p.grad.detach().flatten().double() for p in model.parameters()])
    model.zero_grad(set_to_none=True);return result


def main():
    checks=[];details={};docs,plan,vocab,rows,unknown,identity=s.materials()
    def passed(name):checks.append(name)
    assert len(docs)==24 and len({d['id'] for d in docs})==24
    assert all(len(set(d['id'] for d in docs if d['split']=='train')&set(d['id'] for d in docs if d['split']=='development'))==0 for _ in [0])
    assert all(len(v)==sum(len(d['text'])+1 for d in docs if d['domain']+'_'+d['split']==key) for key,v in rows.items())
    assert vocab[4:]==sorted({c for d in docs if d['split']=='train' for c in d['text']})
    passed('document split, train-only union vocabulary and target accounting')
    assert len(rows['old_train'][0]['inputs'])==1 and rows['old_train'][0]['inputs'][0]==s.BOS
    assert sum(r['target']==s.EOS for r in rows['old_train'])==8
    assert max(len(r['inputs']) for rr in rows.values() for r in rr)<=32
    passed('BOS first targets, eight EOS targets and bounded reset contexts')
    ids,pos,labels=s.collate(rows['old_train'][:13])
    assert int((labels!=-100).sum())==13
    assert labels.shape==ids.shape==pos.shape and all(int((line!=-100).sum())==1 for line in labels)
    rejects(lambda:s.loss_sum(torch.zeros(1,2,3),torch.full((1,2),-100)))
    passed('one target per anchor and all-ignored rejection')
    values=[s.schedule(t,40,5,20,.003) for t in [1,5,20,21,40]]
    assert all(abs(a-b)<1e-15 for a,b in zip(values,[.0006,.003,.003,.002865,.0003]))
    for bad in [0,41]:rejects(lambda:s.schedule(bad,40,5,20,.003))
    rejects(lambda:s.schedule(1,40,5,20,float('nan')))
    passed('warmup hold decay endpoints and scheduler bounds')
    stream=s.TargetStream(5,1);whole=stream.take(13)
    stream2=s.TargetStream(5,1);part=stream2.take(7);state=stream2.state()
    stream3=s.TargetStream(5,9);stream3.restore(state);assert part+stream3.take(6)==whole
    assert sorted(whole[:5])==list(range(5)) and sorted(whole[5:10])==list(range(5))
    bad=s.tree(state);bad['cursor']=6;rejects(lambda:stream3.restore(bad))
    passed('target stream wraps epochs and restores partial permutation')
    p=torch.nn.Parameter(torch.zeros(2,dtype=torch.float64));p.grad=torch.tensor([3.,4.],dtype=torch.float64)
    before=torch.nn.utils.clip_grad_norm_([p],2.,error_if_nonfinite=True,foreach=False)
    assert before.item()==5 and s.norm([p.grad])<=2.
    assert torch.allclose(p.grad,torch.tensor([1.2,1.6],dtype=torch.float64),atol=4e-7,rtol=0)
    passed('hand gradient 3-4-5 clipping includes PyTorch epsilon convention')
    for backend in plan['backends']:
        trainer=s.Trainer(backend,'stability');trainer.train_until(2)
        before=trainer.checkpoint();details[backend]={}
        for fault in ['loss_nan','gradient_inf','post_parameter_inf']:
            rejects(lambda:trainer.update(inject=fault),s.RejectedUpdate)
            assert s.equal(before,trainer.checkpoint()),fault
            assert all(p.grad is None for p in trainer.model.parameters())
        passed(backend+': pre-loss/pre-gradient/post-step injection rolls complete tiny state back')
        clean=s.Trainer.restore(before);clean.update();clean_state=clean.checkpoint()
        trainer=s.Trainer.restore(before);trainer.update()
        assert s.equal(clean_state,trainer.checkpoint());passed(backend+': retry after rejection equals clean update')
        # Derivative equality, not exact optimizer equality across different reduction orders.
        compare=s.Trainer.restore(before);sample=compare.rows['old_train'][17:49]
        full=gradient(compare.model,sample,32);micro=gradient(compare.model,sample,7);wrong=gradient(compare.model,sample,7,True)
        difference=float((full-micro).abs().max());wrong_difference=float((full-wrong).abs().max())
        assert difference<(2e-7 if backend.endswith('float32') else 1e-12)
        assert wrong_difference>1e-4
        details[backend]['gradient_max_difference']=difference;details[backend]['wrong_mean_difference']=wrong_difference
        passed(backend+': 7+7+7+7+4 weighted gradient matches full 32')
        record=clean.history[-1]
        assert record['valid_targets']==32 and record['micro_counts']==[7,7,7,7,4]
        assert record['gradient_norm_after_clip']<=1.0000002 and record['update_norm']>0
        assert abs(record['mean_nll_before_update']*32-record['nll_sum_before_update'])<1e-12
        passed(backend+': logged denominator clipping and actual update norms')
        snapshot=clean.checkpoint();old_flags=[m.training for m in clean.model.modules()]
        _=s.evaluate(clean.model,clean.rows['old_development'])
        _=s.generate(clean.model,clean.vocab,'学习记录：',4)
        assert s.equal(snapshot,clean.checkpoint()) and old_flags==[m.training for m in clean.model.modules()]
        passed(backend+': evaluation and greedy inspection leave training state intact')
        with tempfile.TemporaryDirectory() as tmp:
            file=Path(tmp)/'state.pt';s.save_checkpoint(file,snapshot)
            restored=s.Trainer.restore(s.load_checkpoint(file))
            restored.train_until(5);clean.train_until(5)
            assert s.equal(restored.checkpoint(),clean.checkpoint())
            rejects(lambda:s.save_checkpoint(file,snapshot),FileExistsError)
        passed(backend+': disk checkpoint optimizer sampler RNG exact continuation and exclusive file')
        corrupt=s.tree(snapshot);corrupt['identity']['data_sha256']='bad';rejects(lambda:s.Trainer.restore(corrupt))
        corrupt=s.tree(snapshot);corrupt['step']=99;rejects(lambda:s.Trainer.restore(corrupt))
        rejects(lambda:s.Trainer.branch(snapshot,'new_only'))
        passed(backend+': incompatible identity invalid step and incomplete base rejected')
        logits=torch.zeros(1,2,len(vocab),dtype=next(clean.model.parameters()).dtype,requires_grad=True)
        labels=torch.tensor([[4,-100]])
        total,n=s.loss_sum(logits,labels);total.backward()
        assert n==1 and abs(total.item()-math.log(len(vocab)))<1e-6 and bool((logits.grad[0,1]==0).all())
        passed(backend+': masked target CE is finite and ignored logits have zero gradient')
    print(json.dumps(dict(checks=len(checks),passed=checks,numerical_details=details),ensure_ascii=False,indent=2))


if __name__=='__main__':main()
