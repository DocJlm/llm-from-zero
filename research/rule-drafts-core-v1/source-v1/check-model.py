import argparse,copy,dataclasses
from pathlib import Path
import torch
import torch.nn.functional as F
import codec,cache,reference,model as implementation
from model import Config,RuleDraftModel,collate,loss_terms
from common import new_dir,write_json,require,load_rows,file_sha
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--data',required=True);ap.add_argument('--out',required=True);args=ap.parse_args();out=new_dir(args.out);torch.set_num_threads(2);torch.manual_seed(148);checks=[];grad_calls=0;finite_evals=0
 def close(name,a,b,atol=2e-6,rtol=2e-5):
  torch.testing.assert_close(a,b,atol=atol,rtol=rtol);checks.append({'name':name,'max_abs':float((a-b).detach().abs().max())})
 def yes(name,condition,**detail):require(condition,name);checks.append({'name':name,**detail})
 cfg=Config(hidden=8,q_heads=2,kv_heads=1,head_dim=6,dense=12,experts=4,expert_width=6,context=64)
 samples=[{'mode':'direct','input_ids':codec.prompt('Q','direct'),'target_ids':codec.target('','3','direct')},{'mode':'brief','input_ids':codec.prompt('Q2','brief'),'target_ids':codec.target('U=e1','-2','brief')}];batch=collate(samples)
 for dtype in [torch.float64,torch.float32]:
  torch.manual_seed(148);m=RuleDraftModel(cfg).to(dtype);result=loss_terms(m,batch);rm,ra=reference.full(m,batch['ids'],batch['valid'],batch['docs'],codec.EOS)
  close(str(dtype)+'/main-reference',result['output']['main']['logits'],rm,1e-9 if dtype==torch.float64 else 2e-6)
  close(str(dtype)+'/mtp-reference',result['output']['mtp']['logits'],ra,1e-9 if dtype==torch.float64 else 2e-6)
  # Independent target-coordinate objective, based on explicit sample lengths.
  sums=[]
  for i,s in enumerate(samples):
   terms=[];aux=[];start=len(s['input_ids']);end=start+len(s['target_ids'])
   for j in range(start,end):terms.append(-rm[i,j-1].log_softmax(-1)[batch['ids'][i,j]]);aux.append(-ra[i,j-2].log_softmax(-1)[batch['ids'][i,j]])
   sums.append(sum(terms)/len(terms)+.1*sum(aux)/len(aux))
  rloss=sum(sums)/len(sums);close(str(dtype)+'/loss-reference',result['loss'],rloss,1e-9 if dtype==torch.float64 else 2e-6)
  params=list(m.named_parameters());ga=torch.autograd.grad(result['loss'],[p for n,p in params],retain_graph=True,allow_unused=True);gb=torch.autograd.grad(rloss,[p for n,p in params],allow_unused=True);grad_calls+=2
  for (name,p),a,b in zip(params,ga,gb):
   if a is None or b is None:yes(str(dtype)+'/inactive/'+name,a is b)
   else:close(str(dtype)+'/gradient/'+name,a,b,2e-9 if dtype==torch.float64 else 4e-6,2e-5)
  yes(str(dtype)+'/main-counts',result['main_counts'].tolist()==[len(s['target_ids']) for s in samples]);yes(str(dtype)+'/aux-counts',result['aux_counts'].tolist()==[len(s['target_ids']) for s in samples])
  if dtype==torch.float64:
   grads={n:g for (n,p),g in zip(params,ga)};named=dict(params);targets=[('embedding.weight',(codec.ASSISTANT,1)),('embedding.weight',(codec.BOS,2)),('head.weight',(codec.EOS,1)),('blocks.0.attn.q.weight',(0,0)),('blocks.0.attn.k.weight',(1,1)),('blocks.1.ff.router.weight',(0,1)),('blocks.1.ff.shared.gate.weight',(0,1)),('enorm.weight',(1,)),('hnorm.weight',(1,)),('eh.weight',(0,1)),('mtp.attn.qnorm.weight',(1,)),('mtp.ff.router.weight',(0,1)),('mtp_final.weight',(1,))]
   expert=next(n for n,g in grads.items() if n.startswith('mtp.ff.experts.') and n.endswith('down.weight') and g is not None and g.abs().max()>0);coord=tuple(torch.nonzero(grads[expert].abs()==grads[expert].abs().max())[0].tolist());targets.append((expert,coord))
   for name,coord in targets:
    p=named[name];old=p[coord].item();eps=1e-5;values=[]
    with torch.no_grad():
     for sign in [-1,1]:p[coord]=old+sign*eps;values.append(float(loss_terms(m,batch)['loss']));finite_evals+=1
     p[coord]=old
    numeric=(values[1]-values[0])/(2*eps);analytic=float(grads[name][coord]);yes('finite/'+name+str(coord),abs(numeric-analytic)<2e-6,numeric=numeric,analytic=analytic,abs_error=abs(numeric-analytic))
 # Default full-size architecture, actual data maximum and full gradient connection.
 torch.manual_seed(149);m=RuleDraftModel();params=dict(m.named_parameters());total=sum(p.numel() for p in params.values());aux_names=('enorm.','hnorm.','eh.','mtp.','mtp_final.');aux_params=sum(p.numel() for n,p in params.items() if n.startswith(aux_names));yes('parameter-census',total==395632 and aux_params==82800,total=total,main=total-aux_params,mtp_added=aux_params)
 rows,_=load_rows(args.data,'train.jsonl');chosen=[max((s for s in rows if s['mode']==mode),key=lambda s:len(s['input_ids'])+len(s['target_ids'])) for mode in ['direct','audit']];b=collate(chosen);result=loss_terms(m,b);result['loss'].backward();yes('full-default-finite-loss',torch.isfinite(result['loss']).item(),value=float(result['loss'].detach()),length=b['ids'].shape[1]);yes('shared-mtp-gradient',all(params[n].grad is not None and torch.isfinite(params[n].grad).all() and params[n].grad.abs().max()>0 for n in ['embedding.weight','head.weight','eh.weight','blocks.0.attn.q.weight','mtp.attn.q.weight']))
 # Input causal boundaries, packed documents and middle padding.
 m.eval();ids=torch.arange(1,27).reshape(2,13);valid=torch.ones_like(ids,dtype=torch.bool);docs=torch.zeros_like(ids)
 with torch.no_grad():
  full=m(ids,valid,docs);changed=ids.clone();changed[:,8:]+=30;alt=m(changed,valid,docs)
  close('main-causal-prefix',full['main']['logits'][:,:8],alt['main']['logits'][:,:8]);close('mtp-causal-prefix',full['mtp']['logits'][:,:7],alt['mtp']['logits'][:,:7]);close('batch-isolation',m(ids[:1])['main']['logits'],full['main']['logits'][:1])
  packed_docs=docs.clone();packed_docs[:,6:]=1;packed=m(ids,valid,packed_docs);separate=m(ids[:,6:]);close('packed-main-reset',packed['main']['logits'][:,6:],separate['main']['logits']);close('packed-mtp-reset',packed['mtp']['logits'][:,6:],separate['mtp']['logits'])
  padded_ids=torch.cat([ids[:,:4],torch.zeros(2,2,dtype=torch.long),ids[:,4:]],1);pv=padded_ids!=0;pd=torch.where(pv,torch.zeros_like(padded_ids),torch.full_like(padded_ids,-1));padded=m.main(padded_ids,pv,pd);close('middle-padding-main',torch.cat([padded['logits'][:,:4],padded['logits'][:,6:]],1),full['main']['logits'])
  # Whole vs single/chunked cache; immutable branching and crop-to-accept-prefix.
  state=None;pieces=[]
  for t in range(13):r=m.main(ids[:,t:t+1],cache=state,request='r',use_cache=True);state=r['cache'];pieces.append(r['logits'])
  close('main-cache-single',torch.cat(pieces,1),full['main']['logits']);pre=m.main(ids[:,:7],request='r',use_cache=True);tail=m.main(ids[:,7:],cache=pre['cache'],request='r',use_cache=True);close('main-cache-chunk',tail['logits'],full['main']['logits'][:,7:]);before=cache.payload_sha(pre['cache']);branch=m.main(changed[:,7:],cache=pre['cache'],request='r',use_cache=True);yes('main-cache-not-mutated',cache.payload_sha(pre['cache'])==before);close('main-branch',branch['logits'],alt['main']['logits'][:,7:]);cropped=cache.crop(m,state,7);rolled=m.main(changed[:,7:],cache=cropped,request='r',use_cache=True);close('main-crop-rollback',rolled['logits'],branch['logits']);yes('main-cache-no-alias',all(a.data_ptr()!=b_.data_ptr() for i in range(4) for a,b_ in zip(pre['cache']['kv'][i],branch['cache']['kv'][i])))
  # Teacher-forced MTP inputs are x[t+1],h[t] at position t+1.
  hidden=full['main']['hidden'];nxt=ids[:,1:];mv=torch.ones_like(nxt,dtype=torch.bool);md=torch.zeros_like(nxt);mp=torch.arange(1,13)[None].expand(2,-1);state_m=None;pieces=[]
  for t in range(12):r=m.draft(nxt[:,t:t+1],hidden[:,t:t+1],mv[:,t:t+1],md[:,t:t+1],mp[:,t:t+1],cache=state_m,request='d',use_cache=True);state_m=r['cache'];pieces.append(r['logits'])
  close('mtp-cache-single',torch.cat(pieces,1),full['mtp']['logits']);pre_m=cache.crop(m,state_m,7);branch_m=m.draft(changed[:,8:],alt['main']['hidden'][:,7:-1],positions=torch.arange(8,13)[None].expand(2,-1),cache=pre_m,request='d',use_cache=True);close('mtp-crop-branch',branch_m['logits'],alt['mtp']['logits'][:,7:]);yes('mtp-cache-no-alias',pre_m['kv'][0][0].data_ptr()!=branch_m['cache']['kv'][0][0].data_ptr())
  first=full['main']['logits'][:,-1].argmax(-1)[:,None];step1=m.draft(first,hidden[:,-1:],positions=torch.full((2,1),13),cache=state_m,request='d',use_cache=True);second=step1['logits'].argmax(-1);step2=m.draft(second,step1['hidden'],positions=torch.full((2,1),14),cache=step1['cache'],request='d',use_cache=True);yes('single-mtp-two-recursive-proposals',step2['cache']['positions'][:,-1].tolist()==[14,14] and len(step2['cache']['kv'])==1)
  # Bad snapshots, including recomputed checksum, must fail before mutating input.
  bad=[]
  for key,val in [('kind','mtp'),('request','other'),('weights','wrong'),('source','wrong'),('config','wrong')]:x=cache.clone(pre['cache']);x[key]=val;bad.append((key,x))
  x=cache.clone(pre['cache']);x['kv']=x['kv'][:-1];bad.append(('layers',x))
  x=cache.clone(pre['cache']);x['kv'][0]=(x['kv'][0][0][:,:,:-1],x['kv'][0][1]);bad.append(('shape',x))
  x=cache.clone(pre['cache']);x['kv'][0][0][0,0,0,0]=float('nan');bad.append(('nan',x))
  x=cache.clone(pre['cache']);x['positions'][0,0]=4;bad.append(('position',x))
  x=cache.clone(pre['cache']);x['ids'][0,0]=999;bad.append(('token',x))
  for name,x in bad:
   x['sha256']=cache.payload_sha(x);digest_before=cache.payload_sha(x)
   try:m.main(ids[:,7:8],cache=x,request='r',use_cache=True)
   except ValueError:yes('cache-reject/'+name,cache.payload_sha(x)==digest_before)
   else:raise AssertionError(name)
  saved=m.head.weight[0,0].item();m.head.weight[0,0]+=1
  try:m.main(ids[:,7:8],cache=pre['cache'],request='r',use_cache=True)
  except ValueError:yes('cache-model-update-invalidates',True)
  else:raise AssertionError('old weights cache accepted')
  m.head.weight[0,0]=saved
 # Masks: an EOS target is allowed; consuming EOS or crossing documents is not.
 tiny={'ids':torch.tensor([[codec.BOS,codec.EOS,0]]),'valid':torch.tensor([[True,True,False]]),'docs':torch.tensor([[0,0,-1]]),'supervised':torch.tensor([[False,True,False]])};z=loss_terms(m,tiny);yes('aux-zero-domain',z['main_counts'].tolist()==[1] and z['aux_counts'].tolist()==[0] and z['aux_empty_samples']==1 and torch.isfinite(z['loss']).item())
 badsuper={k:v.clone() for k,v in tiny.items()};badsuper['supervised'].zero_()
 try:loss_terms(m,badsuper)
 except ValueError:yes('zero-main-rejected',True)
 else:raise AssertionError('zero supervision')
 report={'passed':True,'checks':checks,'check_count':len(checks),'autograd_calls':grad_calls,'backward_calls':1,'finite_difference_objective_evaluations':finite_evals,'model_call_counters':implementation.COUNTERS,'optimizer_updates':0,'default_parameters':total,'main_parameters':total-aux_params,'mtp_added_parameters':aux_params,'default_config':dataclasses.asdict(m.cfg),'core_source':{n:file_sha(Path(__file__).parent/n) for n in ['model.py','cache.py','codec.py','reference.py']},'dtype_reference':['float64','float32'],'GPU_executed':False,'quality_results':None,'scope':'Core forward/loss/reference/cache contracts; no trained generation/acceptance or checkpoint orchestration yet'};write_json(out/'results.json',report);print({k:report[k] for k in ['passed','check_count','autograd_calls','backward_calls','finite_difference_objective_evaluations','model_call_counters','default_parameters','optimizer_updates']})
if __name__=='__main__':main()
