import argparse,copy,math,traceback
import torch
from common import require,new_dir,write_json,load_file,digest
from model import Model,DEFAULT,collate,loss_parts,cache_digest,validate_cache,cache_metrics,schedule
def main():
 p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--out',required=True);a=p.parse_args();out=new_dir(a.out);torch.set_num_threads(1);torch.manual_seed(147)
 r={'passed':False,'forward_attempts':0,'forward_completed':0,'autograd_grad_calls':0,'backward_calls':0,'optimizer_updates':0,'checks':[]}
 def save():write_json(out/'results.json',r)
 def call(m,*args,**kw):r['forward_attempts']+=1;y=m(*args,**kw);r['forward_completed']+=1;return y
 def close(x,y,tol=5e-5):torch.testing.assert_close(x,y,atol=tol,rtol=tol);return float((x-y).detach().abs().max()) if x.numel() else 0.
 def record(name,**kw):r['checks'].append({'name':name,'passed':True,**kw});save()
 try:
  configurations={name:dict(DEFAULT,mix=name) for name in ['hybrid','state','attention']};configurations['dense-compute']=dict(DEFAULT,ffn_type='dense',experts=0,top_k=0,ffn=288);configurations['dense-parameter']=dict(DEFAULT,ffn_type='dense',experts=0,top_k=0,ffn=864)
  for name,c in configurations.items():
   m=Model(c).eval();n=sum(p.numel() for p in m.parameters());require(n==m.parameter_count(),'Parameter formula');value=call(m,torch.tensor([[1,3,40,41,4,5]]));require(value['logits'].shape==(1,6,267),'Output shape');record('config_'+name,parameters=n,schedule=schedule(c),config=c)
  m=Model().eval();ids=torch.tensor([[1,3,32,33,34,35,36,4,5,7,8,9]]);mask=torch.ones_like(ids,dtype=torch.bool)
  with torch.no_grad():
   full=call(m,ids)['logits'];changed=ids.clone();changed[:,-2:]=42;prefix=close(full[:,:-2],call(m,changed)['logits'][:,:-2]);other=torch.cat([ids,torch.flip(ids,[1])],0);companion=close(full[0],call(m,other)['logits'][0]);padded=torch.cat([torch.zeros(1,3,dtype=torch.long),ids],1);padding=close(full,call(m,padded)['logits'][:,3:])
   holes=torch.cat([ids[:,:4],torch.zeros(1,2,dtype=torch.long),ids[:,4:]],1);hole_out=call(m,holes)['logits'];hole=close(full,torch.cat([hole_out[:,:4],hole_out[:,6:]],1));require(hole_out[:,4:6].eq(0).all(),'Padding logits zero');chunk=close(full,call(m,ids,algorithm='chunked',chunk_size=5)['logits'])
   reset=torch.zeros_like(mask);reset[:,6]=True;packed=call(m,ids,reset=reset)['logits'];after=call(m,ids[:,6:])['logits'];boundary=close(packed[:,6:],after);require(float((packed[:,6:]-full[:,6:]).abs().max())>1e-6,'Boundary fixture must distinguish retained memory')
  record('causal_batch_padding_chunk_and_boundary',suffix_error=prefix,companion_error=companion,left_padding_error=padding,hole_error=hole,chunk_error=chunk,independent_sample_error=boundary)
  with torch.no_grad():
   cache=None;pieces=[];snap=None
   for start,end in [(0,3),(3,7),(7,12)]:
    value=call(m,ids[:,start:end],use_cache=True,cache=cache,request_id='r147',document_id='sample-a');cache=value['cache'];validate_cache(cache,m,'r147','sample-a');pieces.append(value['logits'])
    if end==7:snap=copy.deepcopy(cache)
   err=close(full,torch.cat(pieces,1));before=cache_digest(snap);a1=call(m,ids[:,7:9],cache=snap,use_cache=True,request_id='r147',document_id='sample-a');b1=call(m,ids[:,7:9]+1,cache=snap,use_cache=True,request_id='r147',document_id='sample-a');require(cache_digest(snap)==before,'Fork mutated input');ref=call(m,torch.cat([ids[:,:7],ids[:,7:9]+1],1));close(b1['logits'],ref['logits'][:,7:]);require(a1['cache']['cache_sha256']!=b1['cache']['cache_sha256'],'Different branches same cache')
   # Cached reset must remove old attention keys and clear both SSM memories.
   rr=torch.zeros(1,5,dtype=torch.bool);rr[:,1]=True;v=call(m,ids[:,7:],reset=rr,cache=snap,use_cache=True,request_id='r147',document_id='sample-a');validate_cache(v['cache'],m,'r147','sample-a');close(v['logits'][:,1:],call(m,ids[:,8:])['logits']);require(v['cache']['length']==4 and v['cache']['segment']==1,'Reset cache metadata')
   empty=call(m,torch.zeros(1,3,dtype=torch.long),use_cache=True,request_id='empty',document_id='e')['cache'];validate_cache(empty,m,'empty','e');empty_next=call(m,ids,cache=empty,request_id='empty',document_id='e')['logits'];close(full,empty_next)
   record('cache_continuation_forks_reset_and_padding',output_error=err,final_cache=cache_metrics(cache),empty_cache=cache_metrics(empty),fork_input_unchanged=True)
   bad=[]
   for key,value in [('request_id','other'),('document_id','other'),('config_sha256','x'),('model_sha256','x'),('codec_sha256','x'),('source_sha256','x'),('length',8),('segment',2),('cursor',1),('cache_sha256','x')]:
    changed=copy.deepcopy(snap);changed[key]=value;bad.append((key,changed))
   ssidx=schedule(m.config).index('S');aidx=schedule(m.config).index('A')
   for label,change in [('wrong_ssm_dtype',lambda x:x['layers'][ssidx].update(ssm=x['layers'][ssidx]['ssm'].double())),('bad_ssm_shape',lambda x:x['layers'][ssidx].update(ssm=x['layers'][ssidx]['ssm'][:,:,:,:-1].contiguous())),('alias_kv',lambda x:x['layers'][aidx].update(v=x['layers'][aidx]['k'])),('nan_conv',lambda x:x['layers'][ssidx]['conv'].fill_(float('nan')))]:
    changed=copy.deepcopy(snap);change(changed);changed['cache_sha256']=cache_digest(changed);bad.append((label,changed))
   refusals=[]
   for label,value in bad:
    input_hash=cache_digest(value)
    try:call(m,ids[:,:1],cache=value,use_cache=True,request_id='r147',document_id='sample-a')
    except ValueError as e:refusals.append({'mutation':label,'message':str(e)})
    else:raise AssertionError('Bad cache accepted: '+label)
    require(cache_digest(value)==input_hash,'Rejected cache was mutated')
   record('bad_cache_rejected_before_mutation',cases=refusals)
  # Nonzero, nonuniform router gradients: CE+aux is the explicitly defined
  # objective; compare aux contribution rather than merely checking .grad exists.
  rows,_=load_file(a.data,'train.jsonl');m.train();x,y,valid,answer_mask=collate([rows[0],rows[2]]);result=call(m,x,valid);loss,ce,ace,ct=loss_parts(result,y,answer_mask);router=m.blocks[0].ff.router.weight
  g0=torch.autograd.grad(ce,router,retain_graph=True)[0];g1=torch.autograd.grad(loss,router,retain_graph=True)[0];ga=torch.autograd.grad(result['aux'],router,retain_graph=True)[0];r['autograd_grad_calls']+=3;require(ga.abs().sum()>0,'Nonzero aux gradient');close(g1-g0,.01*ga,1e-7);loss.backward();r['backward_calls']+=1;require(all(p.grad is None or torch.isfinite(p.grad).all() for p in m.parameters()),'Finite gradient');record('paired_training_objective',loss=float(loss.detach()),ce=float(ce.detach()),answer_ce=float(ace.detach()),counts=ct,aux_grad_L1=float(ga.abs().sum()))
  # Entire hybrid forward and all parameter/input embedding-weight gradients
  # for core recurrent versus chunked, on short masked/reset input.
  m.zero_grad(set_to_none=True);m.eval();reset=torch.zeros_like(mask);reset[:,6]=True;params=list(m.parameters());v=call(m,ids,reset=reset);g=torch.autograd.grad(v['logits'].square().mean()+v['aux']*.01,params,allow_unused=True);r['autograd_grad_calls']+=1;vv=call(m,ids,reset=reset,algorithm='chunked',chunk_size=5);gg=torch.autograd.grad(vv['logits'].square().mean()+vv['aux']*.01,params,allow_unused=True);r['autograd_grad_calls']+=1
  error=0.;unused=0
  for aa,bb in zip(g,gg):
   if aa is None or bb is None:require(aa is None and bb is None,'Gradient branch mismatch');unused+=1
   else:error=max(error,close(aa,bb,2e-5))
  record('all_parameter_gradient_algorithms',max_error=error,unused_parameter_tensors=unused)
  for block in m.blocks:block.ff.router.weight.data.zero_()
  with torch.no_grad():tie=call(m,padded)
  require(all(s['expert_rows']==[12,12,0,0,0,0,0,0] for s in tie['routing']),'Stable tie and padding routing');record('stable_top2_valid_rows',routing=tie['routing'])
  r['passed']=True;save();print({k:v for k,v in r.items() if k!='checks'})
 except Exception:r['error']=traceback.format_exc();save();raise
if __name__=='__main__':main()
