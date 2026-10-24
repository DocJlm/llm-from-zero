"""Independent arithmetic, differentiation, causality and owned-cache contracts."""
from dataclasses import replace
from pathlib import Path
import argparse,copy,json,traceback,itertools
import torch
from torch import nn
import torch.nn.functional as F
import model,reference,cache,codec
from common import output_dir,write_json,require
from estimate import parameter_count
CHECKS=[];GRADS=0;FD=0
def same(name,a,b,atol=2e-6,rtol=2e-5):
 torch.testing.assert_close(a,b,atol=atol,rtol=rtol);CHECKS.append({'name':name,'max_abs':float((a-b).detach().abs().max()) if a.numel() else 0.})
def check(name,ok):require(bool(ok),name);CHECKS.append({'name':name,'passed':True})
def gradient(*a,**kw):
 global GRADS;GRADS+=1;return torch.autograd.grad(*a,**kw)
def reject(name,fn):
 try:fn()
 except ValueError as e:CHECKS.append({'name':name,'expected_rejection':str(e)})
 else:raise AssertionError('Expected rejection: '+name)
def finite(name,param,index,analytic,objective,eps=1e-5):
 global FD
 with torch.no_grad():
  original=param[index].clone();param[index]=original+eps;plus=objective();param[index]=original-eps;minus=objective();param[index]=original
 FD+=2;same(name,analytic,(plus-minus)/(2*eps),atol=3e-6,rtol=.025)
def run():
 torch.set_num_threads(2);torch.manual_seed(149)
 c=model.Config(hidden=24,layers=3,heads=2,q_rank=12,kv_rank=8,nope_dim=8,rope_dim=4,value_dim=8,index_heads=2,index_dim=8,top_k=3,ffn=32,streams=4,indexer_types=('F','S','F'),context=48)
 for stream,layout in itertools.product([1,4],[('F',)*6,('F','S','S','F','S','S')]):
  cfg=model.Config(streams=stream,indexer_types=layout);m=model.IndexReuseModel(cfg);check(f'parameter formula streams{stream} layout{layout}',sum(p.numel() for p in m.parameters())==parameter_count(cfg))
 x=torch.randn(2,5,c.hidden,dtype=torch.float64,requires_grad=True);valid=torch.tensor([[1,1,1,1,1],[0,1,1,0,1]],dtype=torch.bool);docs=torch.where(valid,0,-1);pos=model.layout(valid,docs);allowed=valid[:,:,None]&valid[:,None,:]&(torch.arange(5)[None,None,:]<=torch.arange(5)[None,:,None])
 h=model.Hyper(c).double();xs=torch.randn(2,5,4,c.hidden,dtype=torch.float64,requires_grad=True);read,post=h(xs);rr,rp=reference.hyper(h,xs);same('iHC read independent',read,rr,1e-11,1e-10);same('iHC post independent',post,rp,1e-11,1e-10)
 a=gradient(read.square().sum()+post.square().sum(),xs,retain_graph=True)[0];b=gradient(rr.square().sum()+rp.square().sum(),xs)[0];same('iHC gradient independent',a,b,1e-10,1e-9)
 hd=model.Hyper(c,True).double();same('HC final head independent',hd(xs),reference.hyper(hd,xs),1e-11,1e-10)
 idx=model.Indexer(c).double();qr=torch.randn(2,5,c.q_rank,dtype=torch.float64,requires_grad=True);scores,keys=idx(x,qr,pos);rs,rk=reference.indexer(idx,x,qr,pos);same('index scores independent loops',scores,rs,1e-10,1e-9);same('index keys independent norm/rope',keys,rk,1e-10,1e-9)
 selected=model.stable_select(scores,allowed,c.top_k);same('stable selected positions independent',selected,reference.selection(rs,allowed,c.top_k),0,0)
 ties=torch.zeros(1,3,5);mask=torch.tensor([[[1,0,1,1,0],[0,0,0,0,0],[1,1,1,1,1]]],dtype=torch.bool);same('tie order and empty query',model.stable_select(ties,mask,3),torch.tensor([[[0,2,3],[-1,-1,-1],[0,1,2]]]),0,0)
 for k in [1,3,9]:
  att=model.Attention(replace(c,top_k=k),True).double();y,state,sel,_,_,_=att(x,valid,pos,allowed,collect_kl=True);ref=reference.attention(att,x,pos,allowed,sel);same('gathered attention independent k'+str(k),y,ref,1e-10,1e-9)
  g1=gradient(y.square().sum(),x,retain_graph=True)[0];g2=gradient(ref.square().sum(),x)[0];same('attention gradient independent k'+str(k),g1,g2,1e-9,1e-8)
  check('only valid causal keys k'+str(k),all(j<0 or allowed[bi,ti,j] for bi in range(2) for ti in range(5) for j in sel[bi,ti]))
 att=model.Attention(c,False).double();reject('shared requires current donor',lambda:att(x,valid,pos,allowed));a=att(x,valid,pos,allowed,selected)[0]
 with torch.no_grad():att.kv_b.weight.mul_(2)
 b=att(x,valid,pos,allowed,selected)[0];check('shared positions do not share KV values',not torch.allclose(a,b))
 for streams in [1,4]:
  for layout in [('F','F','F'),('F','S','F')]:
   tag=f'{streams}-{layout}';cfg=replace(c,streams=streams,indexer_types=layout);m=model.IndexReuseModel(cfg).eval();ids=torch.tensor([[3,4,5,6,7,8],[codec.PAD,9,10,codec.PAD,11,12]]);valid=ids!=codec.PAD;docs=torch.where(valid,0,-1)
   with torch.no_grad():
    full=m(ids,trace=True);check('finite complete '+tag,torch.isfinite(full['logits']).all());same('padding output zero '+tag,full['logits'][~valid],torch.zeros_like(full['logits'][~valid]),0,0)
    for i,k in enumerate(layout):
     if k=='S':same('F S current indices '+tag,full['trace'][i]['selected'],full['trace'][i-1]['selected'],0,0)
    pieces=[];state=None;saved=None
    for start,end in [(0,2),(2,3),(3,6)]:
     r=m(ids[:,start:end],cache=state,use_cache=True,request='cache-test');pieces.append(r['logits']);state=r['cache'];cache.validate(m,state,'cache-test',2,False)
     if end==2:saved=cache.clone(state)
    same('prefill/chunks '+tag,torch.cat(pieces,1),full['logits'],4e-6,4e-5);restored=m(ids[:,2:],cache=saved,use_cache=True,request='cache-test');same('cache resume '+tag,restored['logits'],full['logits'][:,2:],4e-6,4e-5)
    for i in range(cfg.layers):
     same('cache latent recovered '+tag+str(i),state['layers'][i]['latent'],restored['cache']['layers'][i]['latent'],4e-6,4e-5);same('cache rotary recovered '+tag+str(i),state['layers'][i]['rotary'],restored['cache']['layers'][i]['rotary'],4e-6,4e-5)
     if layout[i]=='F':same('index cache recovered '+tag+str(i),state['layers'][i]['index'],restored['cache']['layers'][i]['index'],4e-6,4e-5)
    check('input cache unchanged after resume '+tag,saved['sha256']==cache.payload_sha(saved));same('cache next logits '+tag,state['last_logits'],full['logits'][:,-1],4e-6,4e-5)
    singleton=m(ids[:1]);same('batch isolation '+tag,full['logits'][:1],singleton['logits'],4e-6,4e-5)
    altered=ids.clone();altered[:,4:]=17;future=m(altered);same('future perturbation '+tag,full['logits'][:,:4],future['logits'][:,:4],4e-6,4e-5)
    packed=torch.tensor([[3,4,5,9,10]]);packdocs=torch.tensor([[0,0,0,1,1]]);p=m(packed,docs=packdocs)['logits'];left=m(packed[:,:3])['logits'];right=m(packed[:,3:])['logits'];same('independent document prefix '+tag,p[:,:3],left,4e-6,4e-5);same('independent document reset '+tag,p[:,3:],right,4e-6,4e-5)
    empty=m(ids[:,:0],use_cache=True,request='empty');check('empty output shape '+tag,empty['logits'].shape==(2,0,cfg.vocab));cache.validate(m,empty['cache'],'empty',2,False)
    # Dense and selected attention agree when top-k covers the whole allowed prefix.
    cover=model.IndexReuseModel(replace(cfg,top_k=20)).eval();cover.load_state_dict(m.state_dict());s=cover(ids)['logits'];d=cover(ids,dense=True)['logits'];same('dense/cover equivalent '+tag,s,d,4e-6,4e-5)
   # Rehashed malformed states must fail semantic validation, not just checksum comparison.
   bad=[]
   item=cache.clone(saved);item['positions'][0,0]=4;bad.append(('position',item))
   item=cache.clone(saved);item['layers'][0]['latent'][0,0,0]=float('nan');bad.append(('NaN latent',item))
   item=cache.clone(saved);item['layers'][0]['index']=None;bad.append(('missing index keys',item))
   item=cache.clone(saved);item['layers'][0]['selected'][0,0]=99;bad.append(('selected bounds',item))
   item=cache.clone(saved);item['last_logits']=item['last_logits'][:,:-1];bad.append(('logit shape',item))
   for label,item in bad:
    item['sha256']=cache.payload_sha(item)
    with torch.no_grad():reject('rehash bad cache '+tag+label,lambda item=item:m(ids[:,2:3],cache=item,use_cache=True,request='cache-test'))
   with torch.no_grad():reject('cache wrong owner '+tag,lambda:m(ids[:,2:3],cache=saved,use_cache=True,request='other'));reject('cache dense mismatch '+tag,lambda:m(ids[:,2:3],cache=saved,use_cache=True,request='cache-test',dense=True))
   old=m.head.weight[0,0].detach().clone()
   with torch.no_grad():m.head.weight[0,0]+=1;reject('cache stale weights '+tag,lambda:m(ids[:,2:3],cache=saved,use_cache=True,request='cache-test'));m.head.weight[0,0]=old
 # Four equal streams reduce to ordinary residuals only under explicit fixed-gate conditions.
 c4=replace(c,hc_eps=0.);multi=model.IndexReuseModel(c4).double().eval();single=model.IndexReuseModel(replace(c4,streams=1)).double().eval();single.load_state_dict({k:v for k,v in multi.state_dict().items() if k in single.state_dict()})
 with torch.no_grad():
  for module in multi.modules():
   if isinstance(module,model.Hyper):module.fn.zero_();module.scale.zero_()
  ids=torch.tensor([[3,4,5,6]]);same('fixed iHC equals single stream',multi(ids)['logits'],single(ids)['logits'],1e-10,1e-9)
 # KL branches: teachers stop gradient, target outputs are independent of teacher computation.
 m=model.IndexReuseModel(replace(c,top_k=8)).double();ids=torch.tensor([[7,8,9,10]]);valid=torch.ones_like(ids,dtype=torch.bool);labels=torch.tensor([[-100,8,9,10]])
 a=m(ids,collect_kl=False);before=model.COUNTERS['teacher_calls'];b=m(ids,collect_kl=True);same('KL does not change logits',a['logits'],b['logits'],0,0);check('one dense teacher per layer',model.COUNTERS['teacher_calls']-before==c.layers);check('KL query denominator counts full groups',b['index_queries']==8 and b['teacher_skipped_queries']==0)
 gs=gradient(b['index_loss'],[m.blocks[0].attn.indexer.key.weight,m.blocks[-1].ff.down.weight,m.head.weight],allow_unused=True,retain_graph=True);check('KL trains indexer and detaches teacher-only/head paths',gs[0] is not None and gs[0].abs().sum()>0 and gs[1] is None and gs[2] is None)
 loss=model.answer_loss(a['logits'],labels,valid);g=gradient(loss,m.blocks[0].attn.indexer.key.weight,allow_unused=True,retain_graph=True)[0];check('without KL indexer has no answer gradient',g is None)
 logp=a['logits'].log_softmax(-1);manual=-(logp[0,1,8]+logp[0,2,9]+logp[0,3,10])/3;same('per-sample target CE independent',loss,manual,1e-11,1e-10);reject('empty supervision rejected',lambda:model.answer_loss(a['logits'],torch.full_like(labels,-100),valid))
 params=[(m.embedding.weight,(7,0)),(m.blocks[0].attn.q_a.weight,(0,0)),(m.blocks[0].attn.gate.weight,(0,0)),(m.blocks[0].attn.sink,(0,)),(m.blocks[0].attn_hc.fn,(0,0)),(m.blocks[0].ff.gate.weight,(0,0)),(m.hc_head.fn,(0,0))];gg=gradient(loss,[p for p,_ in params])
 def objective():return model.answer_loss(m(ids)['logits'],labels,valid)
 for n,((p,ix),ga) in enumerate(zip(params,gg)):finite('main finite difference '+str(n),p,ix,ga[ix],objective)
 # The KL finite-difference target is frozen; recomputing a detached teacher during perturbation would be a wrong reference.
 idx=m.blocks[0].attn.indexer;xx=torch.randn(1,4,c.hidden,dtype=torch.float64);qr=torch.randn(1,4,c.q_rank,dtype=torch.float64);pp=torch.arange(4)[None];allowed=torch.arange(4)[None,None,:]<=torch.arange(4)[None,:,None];teacher=torch.where(allowed,torch.arange(1,5,dtype=torch.float64)[None,None,:],0.);teacher=teacher/teacher.sum(-1,keepdim=True)
 def fixed_kl():
  s,_=idx(xx,qr,pp);lp=s.masked_fill(~allowed,float('-inf')).log_softmax(-1);lp=torch.where(allowed,lp,torch.zeros_like(lp));return (teacher*(teacher.clamp_min(1e-200).log()-lp)).sum(-1).mean()
 loss=fixed_kl();params=[idx.key.weight,idx.query.weight,idx.weight.weight,idx.norm.weight,idx.norm.bias];gg=gradient(loss,params)
 for n,(p,ga) in enumerate(zip(params,gg)):
  ix=(0,0) if p.ndim==2 else (0,);finite('fixed teacher KL finite difference '+str(n),p,ix,ga[ix],fixed_kl)
 with torch.no_grad():
  for block in m.blocks:block.attn.sink.fill_(1e5)
  b=m(ids,collect_kl=True);check('underflow teacher explicitly skipped',b['index_queries']==0 and b['teacher_skipped_queries']==8 and torch.isfinite(b['index_loss']))
 reject('first layer cannot share',lambda:model.IndexReuseModel(replace(c,indexer_types=('S','F','F'))));reject('document cannot reenter',lambda:model.layout(torch.ones(1,3,dtype=torch.bool),torch.tensor([[0,1,0]])))
 return {'passed':True,'checks':CHECKS,'check_count':len(CHECKS),'torch':torch.__version__,'autograd_calls':GRADS,'finite_difference_objectives':FD,'model_counters':dict(model.COUNTERS),'optimizer_updates':0,'large_model_weights':False,'GPU_calls':0,'scope':'Independent FP64 component formulas, full-model causal/cache/gradient contracts and static parameter counts; no learned quality claim'}
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);a=ap.parse_args();out=output_dir(a.out)
 try:r=run();write_json(out/'results.json',r);print({k:r[k] for k in ['passed','check_count','autograd_calls','finite_difference_objectives','optimizer_updates']})
 finally:write_json(out/'execution.json',{'model_counters':dict(model.COUNTERS),'autograd_calls':GRADS,'finite_difference_objectives':FD,'completed_assertions':len(CHECKS),'optimizer_updates':0,'GPU_calls':0})
