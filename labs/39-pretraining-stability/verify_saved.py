"""Recount raw targets, replay real checkpoints, and independently check scores/AdamW."""
import argparse
import collections
import csv
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

import torch
import stability as s

DEFAULT=s.HERE/'outputs/cpu-two-backends-20260920'


def load(path):return json.loads(path.read_text(encoding='utf8'))


def original_rows(documents,vocab):
    table={token:i for i,token in enumerate(vocab)};result=collections.defaultdict(list)
    for doc in documents:
        ids=[2]+[table.get(c,1) for c in doc['text']]+[3]
        for position in range(1,len(ids)):
            context=ids[max(0,position-32):position]
            result[doc['domain']+'_'+doc['split']].append((context,ids[position]))
    return result


def direct_batch(rows):
    size=max(len(x) for x,y in rows);x=torch.zeros(len(rows),size,dtype=torch.long);p=torch.zeros_like(x)
    for n,(history,target) in enumerate(rows):
        x[n,:len(history)]=torch.tensor(history);p[n,:len(history)]=torch.arange(len(history))
    return x,p


def direct_scores(model,rows):
    values=[];known=[]
    with torch.no_grad():
        for start in range(0,len(rows),37):
            batch=rows[start:start+37];x,p=direct_batch(batch);logits=model(x,p)
            chosen=torch.stack([logits[i,len(history)-1].double() for i,(history,y) in enumerate(batch)])
            labels=torch.tensor([y for history,y in batch])
            nll=torch.logsumexp(chosen,1)-chosen[torch.arange(len(batch)),labels]
            values.extend(nll.tolist());known.extend(nll[labels!=1].tolist())
    return dict(targets=len(values),mean_nll=math.fsum(values)/len(values),known_targets=len(known),known_mean_nll=math.fsum(known)/len(known))


def independent_lr(row,stage,peak,plan):
    i=row['step'];w=stage['warmup'];stable=stage['stable_until'];end=stage['steps']
    if i<=w:return peak*i/w
    if i<=stable:return peak
    return peak*(plan['decay_end_ratio']+(1-plan['decay_end_ratio'])*(end-i)/(end-stable))


def verify(directory,full_resume=True):
    directory=Path(directory);report=load(directory/'report.json');plan=load(s.HERE/'plan.json');data=load(s.HERE/'data.json')['documents']
    assert report['plan']==plan==load(directory/'plan.json')
    assert report['identity']['script_sha256']==s.sha(s.HERE/'stability.py')
    assert report['identity']['data_sha256']==s.sha(s.HERE/'data.json')
    assert report['identity']['plan_sha256']==s.sha(s.HERE/'plan.json')
    vocab=['<pad>','<unk>','<bos>','<eos>']+sorted({c for doc in data if doc['split']=='train' for c in doc['text']})
    assert vocab==report['vocabulary']==load(directory/'vocabulary.json') and len(vocab)==147
    rows=original_rows(data,vocab)
    for key,group in rows.items():
        expected=report['data'][key];assert expected['targets']==len(group)
        assert expected['unknown_targets']==sum(y==1 for x,y in group)
    csv_rows=list(csv.DictReader((directory/'training.csv').open(encoding='utf8')))
    assert len(csv_rows)==560
    details=[]
    for run in report['runs']:
        backend=run['backend'];name=run['run'];tol=2e-6 if backend.endswith('float32') else 1e-12
        if run['stage']=='stability':filename=backend+'-stability-'+name+'.pt'
        elif run['stage']=='base':filename=backend+'-base.pt'
        else:filename=backend+'-'+name+'-last.pt'
        state=s.load_checkpoint(directory/filename)
        assert state['history']==run['history'] and state['evaluations']==run['evaluations']
        assert s.tensor_hash(state['model'])==run['final_model_tensor_sha256']
        model=s.Model(backend,len(vocab),plan);model.load_state_dict(state['model']);model.eval()
        assert sum(p.numel() for p in model.parameters())==run['parameters']==8528
        for key,group in rows.items():
            actual=direct_scores(model,group);expected=run['last_evaluation'][key]
            assert actual['targets']==expected['targets'] and actual['known_targets']==expected['known_targets']
            assert abs(actual['mean_nll']-expected['mean_nll'])<tol,(backend,name,key)
            assert abs(actual['known_mean_nll']-expected['known_mean_nll'])<tol
        for event in run['history']:
            assert event['valid_targets']==32 and event['micro_counts']==[7,7,7,7,4]
            assert sum(event['domain_targets'].values())==32
            assert event['mean_nll_before_update']==event['nll_sum_before_update']/32
            assert abs(event['learning_rate']-independent_lr(event,plan[run['stage']],run['peak_lr'],plan))<1e-15
            assert event['gradient_norm_after_clip']<=1.0000002
            assert abs(event['relative_update_norm']-event['update_norm']/event['parameter_norm_before'])<1e-15
            table=[r for r in csv_rows if r['backend']==backend and r['run']==name and int(r['step'])==event['step']]
            assert len(table)==1
            for field in ['mean_nll_before_update','learning_rate','gradient_norm_before_clip','gradient_norm_after_clip','update_norm']:
                assert float(table[0][field])==event[field]
        assert run['trained_target_presentations']==32*plan[run['stage']]['steps']
        item=dict(backend=backend,run=name,direct_score_check=True)
        if run['stage']=='continuation':
            base=s.load_checkpoint(directory/(backend+'-base.pt'))
            start=s.Trainer.branch(base,name)
            assert s.equal(start.model.state_dict(),base['model']) and s.equal(start.optimizer.state_dict(),base['optimizer'])
            assert run['parent']['model_tensor_sha256']==s.tensor_hash(base['model'])
            target_totals={d:sum(e['domain_targets'][d] for e in run['history']) for d in ['old','new']}
            assert target_totals==({'old':0,'new':1920} if name=='new_only' else {'old':960,'new':960})
            item['target_totals']=target_totals
            if full_resume:
                middle=s.load_checkpoint(directory/(backend+'-'+name+'-step23.pt'))
                trainer=s.Trainer.restore(middle);trainer.train_until(59)
                before=s.tree(trainer.model.state_dict());optimizer=s.tree(trainer.optimizer.state_dict())
                # Independently compute final-step derivative from raw text contexts.
                selected=run['history'][-1]['selected']
                batch=[rows[e['domain']+'_train'][e['index']] for e in selected]
                x,p=direct_batch(batch);z=trainer.model(x,p)
                chosen=torch.stack([z[i,len(history)-1] for i,(history,y) in enumerate(batch)])
                labels=torch.tensor([y for history,y in batch]);objective=(torch.logsumexp(chosen,1)-chosen[torch.arange(32),labels]).mean()
                grads=torch.autograd.grad(objective,list(trainer.model.parameters()))
                gnorm=math.sqrt(math.fsum(float((g.double()**2).sum()) for g in grads))
                coef=min(1.,plan['clip_norm']/(gnorm+1e-6));lr=run['history'][-1]['learning_rate']
                errors=[]
                for (param_name,param),grad,param_id in zip(trainer.model.named_parameters(),grads,optimizer['param_groups'][0]['params']):
                    saved=optimizer['state'][param_id];step=int(saved['step'])+1;g=grad*coef
                    m=plan['beta1']*saved['exp_avg']+(1-plan['beta1'])*g
                    v=plan['beta2']*saved['exp_avg_sq']+(1-plan['beta2'])*g.square()
                    expected=param.detach()*(1-lr*plan['weight_decay'])-lr*(m/(1-plan['beta1']**step))/((v/(1-plan['beta2']**step)).sqrt()+plan['eps'])
                    errors.append(float((expected-state['model'][param_name]).abs().max()))
                # Independent full-batch logsumexp and production microbatch CE
                # round differently in fp32; epsilon-sensitive Adam can amplify
                # a tiny derivative difference. Exact resume is checked separately.
                assert max(errors)<(2e-6 if backend.endswith('float32') else 1e-12),(backend,name,max(errors))
                trainer.update()
                assert s.equal(trainer.checkpoint(),state)
                update_norm=math.sqrt(math.fsum(float((state['model'][k].double()-before[k].double()).square().sum()) for k in before))
                assert abs(update_norm-run['history'][-1]['update_norm'])<1e-9
                item.update(disk_23_plus_37_exact=True,independent_final_adamw_max_error=max(errors))
        details.append(item)
    # Both branches start their domain candidate streams identically, despite different selected quotas.
    for backend in plan['backends']:
        branches=[r for r in report['runs'] if r['backend']==backend and r['stage']=='continuation']
        assert all(a['candidate_indices']==b['candidate_indices'] for a,b in zip(branches[0]['history'],branches[1]['history']))
    # Refusal path is checked from another working directory and cannot overwrite formal files.
    before=s.sha(directory/'report.json')
    with tempfile.TemporaryDirectory() as temp:
        child=subprocess.run([sys.executable,'-X','utf8',str(s.HERE/'stability.py'),'--output',str(directory.resolve())],
                             cwd=temp,capture_output=True,text=True,encoding='utf8')
        assert child.returncode!=0 and '拒绝覆盖' in child.stderr
    assert s.sha(directory/'report.json')==before
    return dict(status='passed',report_sha256=before,runs=details,csv_updates=len(csv_rows),
                scope='raw-text recount; direct logsumexp scores; saved-step metrics; independent last-step AdamW; same-environment full resume; no GPU/long-context claim')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--run',type=Path,default=DEFAULT)
    parser.add_argument('--quick',action='store_true',help='skip 23-to-60 replay and final-step AdamW check')
    args=parser.parse_args();print(json.dumps(verify(args.run,not args.quick),ensure_ascii=False,indent=2))
