"""Causal, numerical, tokenization and virtual-DDP contracts; no learned quality claim."""
import argparse,copy,json,random
from pathlib import Path
import torch
from runtime import require,new_output,write,read_lines,digest,source_identity
import codec,model,rl,checkpointing as cp
def main():
 p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--out',required=True);p.add_argument('--checkpoint');a=p.parse_args();torch.set_num_threads(1);torch.manual_seed(144)
 checks={};problems=read_lines(Path(a.data)/'problems.jsonl');refs=read_lines(Path(a.data)/'reference-certificates.jsonl');allrows=problems+refs+[{'unicode':'证明 π 中文\n"quoted"','numeric':[-10**12,10**12,0]}]
 for obj in allrows:assert codec.decode(codec.encode(obj))==json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)
 checks['tokenizer_roundtrip']={'objects':len(allrows),'vocabulary':codec.VOCAB,'tokenizer_sha256':codec.IDENTITY}
 windows_count=targets=0
 for p,reference in zip(problems,refs):
  prefix=codec.prompt('G',p);target,groups=codec.response(reference['certificate'],'G');windows=codec.windows(prefix,target,groups);assert [t for w in windows for t in w['y'] if t!=-100]==target;assert all(len(w['x'])<=256 for w in windows);windows_count+=len(windows);targets+=len(target)
 checks['target_coverage']={'problems':len(problems),'windows':windows_count,'targets':targets,'all_target_tokens_once':True}
 net=model.Transformer().double().eval();x=torch.randint(4,codec.VOCAB,(2,23));changed=x.clone();changed[:,13:]=torch.randint(4,codec.VOCAB,(2,10));z=net(x);zc=net(changed);assert torch.equal(z[:,:13],zc[:,:13]);padded=torch.cat([x,torch.zeros(2,9,dtype=torch.long)],1);assert torch.allclose(net(padded)[:,:23],z,atol=1e-12,rtol=1e-12)
 checks['causality_padding']={'prefix_tokens':13,'future_tokens_changed':10,'appended_padding':9,'passed':True}
 # Independent scalar log-softmax calculation, with deliberately unequal token counts.
 logits=torch.randn(3,7,codec.VOCAB,dtype=torch.float64,requires_grad=True);y=torch.randint(4,codec.VOCAB,(3,7));y[0,3:]=-100;y[1,5:]=-100;kinds=torch.where(y==-100,-1,torch.where(torch.arange(7)[None]<2,1,2));s,c=model.loss_parts(logits,y,kinds)
 actual=model.normalized_loss(s,c,1,'V');manual=0.
 for g,weight in [(1,.3),(2,.7)]:
  entries=[torch.logsumexp(logits[i,j].float(),0)-logits[i,j,y[i,j]].float() for i in range(3) for j in range(7) if kinds[i,j]==g];manual+=weight*torch.stack(entries).mean()
 assert torch.allclose(actual,manual,atol=1e-6);grad=torch.autograd.grad(actual,logits,retain_graph=True)[0]
 # Emulates DDP averaging after each rank scales by world-size/global-denominator.
 s1,c1=model.loss_parts(logits[:1],y[:1],kinds[:1]);s2,c2=model.loss_parts(logits[1:],y[1:],kinds[1:]);distributed=(model.normalized_loss(s1,c,2,'V')+model.normalized_loss(s2,c,2,'V'))/2;g2=torch.autograd.grad(distributed,logits)[0];assert torch.equal(grad,g2)
 checks['global_denominator']={'unequal_rank_tokens':[c1.tolist(),c2.tolist()],'gradient_max_difference':float((grad-g2).abs().max()),'actual_processes':1,'scope':'Algebraic partition check; no real DDP/GPU execution'}
 rewards=torch.tensor([[0.,1.,0.,1.],[0.,0.,0.,0.]],dtype=torch.float64);adv,keep,std=rl.advantages(rewards);assert keep.tolist()==[True,False] and std.tolist()==[.5,0.]
 new=torch.tensor([-.2,-2.,-1.],dtype=torch.float64,requires_grad=True);old=torch.tensor([-1.,-1.,-1.],dtype=torch.float64);objective=rl.clipped_objective(new,old,2.);g=torch.autograd.grad(objective,new)[0];expected=-2*torch.exp(new.detach()-old).clamp(.8,1.2);assert torch.equal(g,expected)
 checks['CISPO_gradient']={'reward_groups':rewards.tolist(),'keep':keep.tolist(),'population_std':std.tolist(),'gradient':g.tolist(),'expected_detached_gradient':expected.tolist(),'scope':'Controlled numerical contract, not model rollout reward'}
 net=net.float().eval();prefix=codec.prompt('G',problems[0]);raw=model.sample(net,prefix,8,generator=torch.Generator().manual_seed(14));lp=rl.token_logprobs(net,prefix,raw['tokens']);assert torch.allclose(lp,torch.tensor(raw['old_logprobs']),atol=2e-6,rtol=2e-6)
 checks['rollout_replay']={'sampled_tokens':raw['output_tokens'],'max_logprob_difference':float((lp-torch.tensor(raw['old_logprobs'])).detach().abs().max()),'terminated':raw['terminated']}
 # Positive backward-path diagnostic only: these rewards are intentionally supplied,
 # never substituted into actual RL training or reported as exact-kernel rewards.
 synthetic_rewards=torch.tensor([[0.,1.,0.,1.]])
 synthetic_adv,_,_=rl.advantages(synthetic_rewards);samples=[model.sample(net,prefix,4,generator=torch.Generator().manual_seed(400+i)) for i in range(4)]
 opt_probe=torch.optim.AdamW(net.parameters(),lr=3e-4);before_probe=cp.state_hash(net.state_dict());opt_probe.zero_grad(set_to_none=True);den=sum(len(s['tokens']) for s in samples)
 for i,sample in enumerate(samples):
  new=rl.token_logprobs(net,prefix,sample['tokens']);old=torch.tensor(sample['old_logprobs']);(rl.clipped_objective(new,old,synthetic_adv[0,i])/den).backward()
 assert all(p.grad is not None and torch.isfinite(p.grad).all() for p in net.parameters());norm=float(torch.nn.utils.clip_grad_norm_(net.parameters(),1.));assert norm>0;opt_probe.step();assert cp.state_hash(net.state_dict())!=before_probe
 checks['synthetic_reward_model_gradient']={'explicitly_synthetic_rewards':synthetic_rewards.tolist(),'generated_tokens':den,'finite_gradient_norm':norm,'diagnostic_parameter_updates':1,'actual_training_RL_updates_credited':0}
 if a.checkpoint:
  obj=cp.load(a.checkpoint);context=obj['payload']['context'];net=model.Transformer();opt=torch.optim.AdamW(net.parameters(),lr=context['lr'],betas=(.9,.95),weight_decay=.01);cp.validate(obj,net,opt,context);cases=[];before=cp.state_hash(net.state_dict())
  def reject(name,edit,rehash=True):
   bad=copy.deepcopy(obj);edit(bad['payload'])
   if rehash:bad['sha256']=cp.state_hash(bad['payload'])
   try:cp.validate(bad,net,opt,context)
   except (ValueError,RuntimeError,KeyError,TypeError,AttributeError):cases.append(name)
   else:raise AssertionError('Accepted '+name)
   assert cp.state_hash(net.state_dict())==before
  reject('digest',lambda p:p.update(step=0),False);reject('changed_data',lambda p:p['context'].update(data_identity='0'*64));reject('changed_source',lambda p:p['context'].update(source_sha256='0'*64));reject('changed_tokenizer',lambda p:p['context'].update(tokenizer_sha256='0'*64));reject('missing_weight',lambda p:p['weights'].pop('norm.weight'));reject('nonfinite_weight',lambda p:p['weights']['norm.weight'].fill_(float('nan')));reject('tied_weights',lambda p:p['weights'].__setitem__('head.weight',p['weights']['head.weight']+1));reject('optimizer_slots',lambda p:p['optimizer']['state'].pop(0));reject('optimizer_step',lambda p:p['optimizer']['state'][0]['step'].fill_(99));reject('scheduler_lr',lambda p:p['optimizer']['param_groups'][0].update(lr=.000123));reject('rng_count',lambda p:p.update(rngs=[]));reject('rng_shape',lambda p:p['rngs'][0].update(torch=torch.zeros(1,dtype=torch.uint8)));reject('scaler',lambda p:p.update(scaler={'unexpected':1}));reject('trace_progress',lambda p:p['trace'][0].update(optimizer_updates=99));checks['checkpoint_rejections']={'count':len(cases),'cases':cases,'model_unchanged_on_rejection':True}
 out=new_output(a.out);write(out/'results.json',{'passed':True,'source_sha256':source_identity(),'parameters':sum(p.numel() for p in net.parameters()),'checks':checks,'scope':'Necessary small numerical checks only; no claim of theorem-solving quality'});print({'passed':True,'groups':len(checks)})
if __name__=='__main__':main()
