"""Bounded CPU gradients, causal/mask equivalence and three-update resume check."""
import argparse,copy,hashlib,io,sys
from pathlib import Path
import torch
from common import fresh,save,load,read_lines,file_sha,digest
from tiny_model import Decoder,loss_batch,backward,update,COUNTS,CONFIG

def parameters_sha(m):
    h=hashlib.sha256()
    for n,p in m.state_dict().items():h.update(n.encode());h.update(p.detach().contiguous().numpy().tobytes())
    return h.hexdigest()
def optimizer(m):
    o=torch.optim.AdamW(m.parameters(),lr=3e-4,betas=(.9,.95),weight_decay=.1);s=torch.optim.lr_scheduler.StepLR(o,step_size=1,gamma=.9)
    return o,s
def snapshot(m,o,s,step,records):
    data={'model':m.state_dict(),'optimizer':o.state_dict(),'scheduler':s.state_dict(),'rng':torch.get_rng_state(),'step':step,'phase':'warmup' if step<1 else 'sparse','records_sha256':digest(records),'config':CONFIG}
    buf=io.BytesIO();torch.save(data,buf);return buf.getvalue()
def restore(blob,expected_sha,records):
    if hashlib.sha256(blob).hexdigest()!=expected_sha:raise ValueError('checkpoint bytes')
    x=torch.load(io.BytesIO(blob),map_location='cpu',weights_only=True)
    if set(x)!={'model','optimizer','scheduler','rng','step','phase','records_sha256','config'}:raise ValueError('checkpoint fields')
    if x['config']!=CONFIG or x['records_sha256']!=digest(records):raise ValueError('checkpoint identity')
    if type(x['step']) is not int or not 0<=x['step']<=3 or x['phase']!=('warmup' if x['step']<1 else 'sparse'):raise ValueError('checkpoint phase')
    if x['scheduler']['last_epoch']!=x['step'] or (x['step']>0 and not x['optimizer']['state']):raise ValueError('checkpoint optimizer/scheduler')
    if x['rng'].dtype!=torch.uint8 or x['rng'].ndim!=1:raise ValueError('checkpoint RNG')
    m=Decoder().double();m.load_state_dict(x['model'],strict=True);o,s=optimizer(m);o.load_state_dict(x['optimizer']);s.load_state_dict(x['scheduler'])
    torch.set_rng_state(x['rng']);return m,o,s,x['step']
def train_step(m,o,s,step,records):
    m.train();ids=torch.randperm(len(records))[:2].tolist();chosen=[records[i] for i in ids]
    o.zero_grad(set_to_none=True);lm,den,kl,kden,_=loss_batch(m,chosen,warmup=step<1)
    loss=lm/den+.1*kl/kden;backward(loss);norm=torch.nn.utils.clip_grad_norm_(m.parameters(),1.0);update(o);s.step()
    return {'step':step+1,'records':[r['world_id']+':'+r['view'] for r in chosen],'phase':'warmup' if step<1 else 'sparse','loss':float(loss.detach()),'lm':float((lm/den).detach()),'KL':float((kl/kden).detach()),'grad_norm':float(norm),'lr_next':s.get_last_lr()[0]}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--data',type=Path,required=True);ap.add_argument('--output',required=True);a=ap.parse_args()
    manifest=load(a.data/'manifest.json');p=a.data/'train-requests.jsonl'
    if file_sha(p)!=manifest['files'][p.name]:raise ValueError('training data SHA')
    rs=read_lines(p);assert len(rs)==640 and all(r['split']=='train' for r in rs)
    # Two views from each of the first four training worlds, no dev/test selection.
    records=rs[:8];assert len({r['world_id'] for r in records})==4
    out=fresh(a.output);torch.set_num_threads(1);torch.use_deterministic_algorithms(True);torch.manual_seed(140)
    base=Decoder().double().eval();params=sum(p.numel() for p in base.parameters())
    # LM does not differentiate through discrete selection into index projections.
    m=copy.deepcopy(base);lm,den,kl,kden,_=loss_batch(m,records[:2]);backward(lm/den)
    idx=[(n,p) for n,p in m.named_parameters() if '.index_' in n]
    assert all(p.grad is None for _,p in idx)
    # Detached teacher and index input: KL reaches only the indexer.
    m=copy.deepcopy(base);_,_,kl,kden,_=loss_batch(m,records[:2]);backward(kl/kden)
    nonzero_index=[n for n,p in m.named_parameters() if '.index_' in n and p.grad is not None and bool(p.grad.abs().sum()>0)]
    assert len(nonzero_index)==4 and all(p.grad is None or not bool(p.grad.any()) for n,p in m.named_parameters() if '.index_' not in n)
    # Deliberately wrong no-detach branch demonstrates unintended backbone KL gradients.
    m=copy.deepcopy(base);_,_,kl,kden,_=loss_batch(m,records[:2],detach_index=False);backward(kl/kden)
    wrong_backbone=[n for n,p in m.named_parameters() if '.index_' not in n and p.grad is not None and bool(p.grad.abs().sum()>0)]
    assert wrong_backbone
    # Compare batch and microbatch gradients with separate global LM/KL denominators.
    m=copy.deepcopy(base);lm,den,kl,kden,_=loss_batch(m,records[:4]);backward(lm/den+.1*kl/kden)
    grads={n:None if p.grad is None else p.grad.clone() for n,p in m.named_parameters()};loss_ref=float((lm/den+.1*kl/kden).detach())
    other=copy.deepcopy(base);micro_loss=0.
    for r in records[:4]:
        l,_,k,_,_=loss_batch(other,[r]);term=l/den+.1*k/kden;micro_loss+=float(term.detach());backward(term)
    grad_error=max(float((p.grad-grads[n]).abs().max()) for n,p in other.named_parameters() if p.grad is not None)
    assert abs(micro_loss-loss_ref)<1e-12 and grad_error<1e-10
    # All selected blocks gives the same model logits as dense causal attention.
    ids=torch.tensor([records[0]['prompt_ids']]);t=ids.shape[1]
    with torch.no_grad():
        dense,_,_,_=base(ids,mode='dense');full,_,_,_=base(ids,topk=256);all_error=float((dense-full).abs().max())
        a_logits,_,_,masks=base(ids);changed=ids.clone();changed[:,t//2:]=7;b_logits,_,_,_=base(changed)
    assert all_error==0 and torch.equal(a_logits[:,:t//2],b_logits[:,:t//2])
    for mask in masks:
        assert not bool(torch.triu(mask,diagonal=1).any())
        for pos in range(t):
            blocks=torch.unique(torch.nonzero(mask[0,0,pos]).flatten()//CONFIG['block_size'])
            assert len(blocks)<=CONFIG['topk'] and pos//CONFIG['block_size'] in blocks
    # Padding does not change either denominator or objective.
    with torch.no_grad():
        l,d,k,kd,_=loss_batch(base,records[:2]);lp,dp,kp,kdp,_=loss_batch(base,records[:2],padding=5)
    assert d==dp and kd==kdp and abs(float(l-lp))<1e-10 and abs(float(k-kp))<1e-10
    # Three updates; resume after one or two, including RNG, schedule and warmup phase.
    m=copy.deepcopy(base);o,s=optimizer(m);runs=[];captures={}
    for step in range(3):
        runs.append(train_step(m,o,s,step,records))
        if step<2:captures[step+1]=snapshot(m,o,s,step+1,records)
    final=parameters_sha(m);replays=[]
    for step,blob in captures.items():
        restored,opt,sched,start=restore(blob,hashlib.sha256(blob).hexdigest(),records)
        tail=[train_step(restored,opt,sched,j,records) for j in range(start,3)]
        assert tail==runs[start:] and parameters_sha(restored)==final
        replays.append({'saved_after_update':step,'replayed_updates':3-step,'checkpoint_bytes':len(blob),'sha256':hashlib.sha256(blob).hexdigest(),'final_parameters_sha256':final})
    rejects=[]
    for change in ['bytes','missing_rng','missing_index','empty_optimizer','dataset','phase','step','scheduler']:
        blob=captures[1];x=torch.load(io.BytesIO(blob),weights_only=True)
        if change=='missing_rng':del x['rng']
        elif change=='missing_index':del x['model'][next(n for n in x['model'] if '.index_' in n)]
        elif change=='empty_optimizer':x['optimizer']['state']={}
        elif change=='dataset':x['records_sha256']='0'*64
        elif change=='phase':x['phase']='warmup'
        elif change=='step':x['step']=True
        elif change=='scheduler':x['scheduler']['last_epoch']=99
        buf=io.BytesIO();torch.save(x,buf);b=buf.getvalue();h='0'*64 if change=='bytes' else hashlib.sha256(b).hexdigest()
        try:restore(b,h,records)
        except (ValueError,RuntimeError,KeyError):rejects.append(change)
        else:raise AssertionError('bad state accepted')
    result={'passed':True,'parameters':params,'configuration':CONFIG,'records':8,'worlds':4,'target_tokens_per_request':4,'dtype':'float64','LM_index_gradients_absent':True,'KL_only_index_nonzero':nonzero_index,'wrong_no_detach_backbone_nonzero':wrong_backbone,'microbatch_gradient_max_error':grad_error,'microbatch_loss_error':abs(micro_loss-loss_ref),'dense_all_selected_logits_error':all_error,'causal_prefix_exact':True,'padding_invariant':True,'updates':runs,'replays':replays,'corruption_rejections':rejects,'actual_counts':COUNTS,'longest_continuous_updates':3,'complete_training_runs':0,'generated_answers':0,'GPU_runs':0,'checkpoint_scope':'in-memory serialization only;no weights distributed','torch':torch.__version__,'python':sys.version,'data_manifest_sha256':file_sha(a.data/'manifest.json'),'source_sha256':{p.name:file_sha(p) for p in [Path(__file__),Path(__file__).with_name('tiny_model.py'),Path(__file__).with_name('worlds.py')]}}
    save(out/'results.json',result);print({k:result[k] for k in ['passed','parameters','microbatch_gradient_max_error','actual_counts','longest_continuous_updates']})
if __name__=='__main__':main()
