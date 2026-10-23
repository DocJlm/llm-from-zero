import argparse,copy,math,traceback
import torch
from common import require,new_dir,write_json,load_file
from model import Model,DEFAULT,parameter_count,collate,loss_parts
import codec
def main():
 p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--out',required=True);a=p.parse_args();out=new_dir(a.out);torch.set_num_threads(1);torch.manual_seed(146);r={'checks':[],'forward_attempts':0,'forward_completed':0,'backward':0,'autograd_grad_calls':0,'optimizer_updates':0}
 def save():write_json(out/'results.json',r)
 def call(m,*args,**kw):r['forward_attempts']+=1;x=m(*args,**kw);r['forward_completed']+=1;return x
 def record(name,**kw):r['checks'].append({'name':name,'passed':True,**kw});save()
 try:
  configs={'moe':dict(DEFAULT),'dense-compute':dict(DEFAULT,architecture='dense',experts=0,top_k=0,ffn=288),'dense-parameter':dict(DEFAULT,architecture='dense',experts=0,top_k=0,ffn=864)};expected={'moe':732544,'dense-compute':288128,'dense-parameter':730496}
  for name,c in configs.items():
   m=Model(c).eval();actual=sum(p.numel() for p in m.parameters());require(actual==parameter_count(c)==expected[name],'Parameter count');v=call(m,torch.tensor([[1,3,20,4,5]],dtype=torch.long));require(v['logits'].shape==(1,5,267),'Model logits');record(name+'_parameters',parameters=actual)
  c=dict(DEFAULT,hidden=48);odd=Model(c).eval();v=call(odd,torch.tensor([[1,3,22,4,5]],dtype=torch.long));require(odd.blocks[0].q.weight.shape==(64,48),'Explicit head dim');record('independent_projection_width',hidden=48,Q_width=64,parameters=sum(p.numel() for p in odd.parameters()))
  m=Model().eval();ids=torch.tensor([[1,3,22,33,44,4,5,7,8,9]],dtype=torch.long)
  with torch.no_grad():
   full=call(m,ids)['logits'];changed=ids.clone();changed[:,-2:]=torch.tensor([31,32]);other=call(m,changed)['logits'];causal=(full[:,:-2]-other[:,:-2]).abs().max().item();require(causal<3e-6,'Suffix affected prefix')
   mixed=torch.cat([ids,torch.tensor([[1,3,25,26,27,28,29,30,31,32]])],0);mixed_out=call(m,mixed)['logits'][0];batch_error=(mixed_out-full[0]).abs().max().item();require(batch_error<3e-6,'Batch companion affected row')
   padded=torch.cat([torch.zeros(1,3,dtype=torch.long),ids],1);left=call(m,padded)['logits'][:,3:];pad_error=(left-full).abs().max().item();require(pad_error<3e-6,'Left padding changed valid outputs')
   cache=None;parts=[]
   for chunk in [ids[:,:4],ids[:,4:7],ids[:,7:]]:
    result=call(m,chunk,cache=cache,use_cache=True,request_id='diagnostic');parts.append(result['logits']);cache=result['cache']
   cache_error=(torch.cat(parts,1)-full).abs().max().item();require(cache_error<3e-6,'Cached forward differs')
   empty=call(m,torch.zeros(1,3,dtype=torch.long));require(bool(torch.isfinite(empty['logits']).all()) and all(x['valid_rows']==0 for x in empty['routing']),'All padding')
  record('causal_padding_cache',suffix_error=causal,companion_error=batch_error,padding_error=pad_error,cache_error=cache_error)
  for block in m.blocks:block.ff.router.weight.data.zero_()
  with torch.no_grad():tie=call(m,padded)
  require(all(x['expert_rows']==[10,10,0,0,0,0,0,0] and x['shared_rows']==10 for x in tie['routing']),'Stable TopK or padding work');record('stable_routing_valid_rows',routing=tie['routing'],tie_break='ascending expert ID')
  rows,_=load_file(a.data,'train.jsonl');m.train();x,y,mask,answer_mask=collate(rows[:2]);result=call(m,x,mask);loss,ce,ace,ct=loss_parts(result,y,answer_mask,.01);router=m.blocks[0].ff.router.weight;g0=torch.autograd.grad(ce,router,retain_graph=True)[0];g1=torch.autograd.grad(loss,router,retain_graph=True)[0];ga=torch.autograd.grad(result['aux'],router,retain_graph=True)[0];r['autograd_grad_calls']+=3;require(float(ga.abs().sum())>0 and torch.allclose(g1-g0,.01*ga,atol=1e-7,rtol=2e-4),'Aux gradient connection');loss.backward();r['backward']+=1;require(all(p.grad is None or bool(torch.isfinite(p.grad).all()) for p in m.parameters()),'Nonfinite gradients');record('auxiliary_and_CE',target_ce=float(ce.detach()),answer_ce=float(ace.detach()),counts=ct,aux_gradient_L1=float(ga.abs().sum()),loss=float(loss.detach()))
  logits=torch.zeros(2,3,267);logits[0,0,1]=3.;labels=torch.tensor([[1,-100,-100],[2,2,2]]);am=labels.ne(-100);_,mean,_,_=loss_parts({'logits':logits,'aux':torch.tensor(0.)},labels,am,0.);short=math.log(math.exp(3)+266)-3;long=math.log(267);expected=(short+long)/2;global_token=(short+3*long)/4;require(abs(float(mean)-expected)<1e-6 and abs(float(mean)-global_token)>.1,'Per-example loss denominator');record('unequal_target_lengths',per_example_mean=float(mean),independent_reference=expected,different_global_token_mean=global_token)
  try:loss_parts(result,torch.full_like(y,-100),torch.zeros_like(answer_mask));raise AssertionError('Zero target accepted')
  except ValueError:pass
  m.zero_grad(set_to_none=True)
  with torch.autocast('cpu',dtype=torch.bfloat16):amp=call(m,x,mask);aloss,*_=loss_parts(amp,y,answer_mask,.01)
  require(bool(torch.isfinite(aloss)),'CPU BF16 arithmetic contract');aloss.backward();r['backward']+=1;record('autocast_dtype_contract',loss=float(aloss.detach()),scope='CPU autocast diagnostic; CUDA/BF16 performance not tested')
  r['passed']=True;save();print(r)
 except Exception as e:r.update(passed=False,error=str(e),traceback=traceback.format_exc());save();raise
if __name__=='__main__':main()
