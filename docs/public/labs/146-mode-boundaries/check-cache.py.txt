import argparse,copy,traceback
import torch
from common import require,new_dir,write_json
from model import Model,validate_cache,cache_metrics,cache_digest
import checkpoint
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();out=new_dir(a.out);torch.set_num_threads(1);torch.manual_seed(146);m=Model().eval();r={'forward_attempts':0,'forward_completed':0,'rejected':[]}
 def call(*args,**kw):r['forward_attempts']+=1;x=m(*args,**kw);r['forward_completed']+=1;return x
 try:
  with torch.no_grad():cache=call(torch.tensor([[1,3,20,21,4,5]]),use_cache=True,request_id='cache-test')['cache']
  validate_cache(cache,m,'cache-test');metrics=cache_metrics(cache);require(metrics['logical_bytes']==metrics['unique_storage_bytes']==6144 and metrics['unique_storages']==8,'Physical independent KV')
  path=out/'cache.pt';torch.save(checkpoint.cpu_tree(cache),path);restored=torch.load(path,weights_only=True);validate_cache(restored,m,'cache-test')
  with torch.no_grad():left=call(torch.tensor([[7]]),cache=cache,use_cache=True,request_id='cache-test');right=call(torch.tensor([[7]]),cache=restored,use_cache=True,request_id='cache-test')
  require(torch.equal(left['logits'],right['logits']) and checkpoint.payload_digest(left['cache'])==checkpoint.payload_digest(right['cache']),'Cache disk recovery');require(cache['length']==6 and restored['length']==6,'Input cache mutated')
  def check(name,mutate,rehash=False):
   bad=checkpoint.cpu_tree(cache);mutate(bad)
   if rehash:bad['cache_sha256']=cache_digest(bad)
   try:validate_cache(bad,m,'cache-test');raise AssertionError(name)
   except ValueError as e:r['rejected'].append({'case':name,'error':str(e)})
  check('wrong_kind',lambda x:x.update(kind='other'));check('wrong_model',lambda x:x.update(model_sha256='0'*64));check('wrong_config',lambda x:x.update(config_sha256='0'*64));check('request_mixup',lambda x:x.update(request_id='other'));check('zero_length',lambda x:x.update(length=0));check('boolean_length',lambda x:x.update(length=True));check('overflow',lambda x:x.update(length=257));check('missing_layer',lambda x:x['layers'].pop());check('extra_field',lambda x:x.update(unexpected=1));check('changed_finite_tensor',lambda x:x['layers'][0]['k'].add_(1));check('nonfinite_tensor',lambda x:x['layers'][0]['k'].fill_(float('nan')));check('wrong_dtype',lambda x:x['layers'][0].update(k=x['layers'][0]['k'].double()));check('wrong_shape',lambda x:x['layers'][0].update(k=x['layers'][0]['k'][:,:,:-1].contiguous()));check('aliased_layers',lambda x:x['layers'][1].update(k=x['layers'][0]['k']),True)
  try:
   with torch.no_grad():call(torch.ones(1,251,dtype=torch.long),cache=cache,use_cache=True,request_id='cache-test')
   raise AssertionError('Context overflow accepted')
  except ValueError as e:r['rejected'].append({'case':'forward_context_overflow','error':str(e)})
  r.update(passed=True,metrics=metrics,restored_logits_exact=True,restored_cache_payload_exact=True,input_cache_immutable=True);write_json(out/'results.json',r);print(r)
 except Exception as e:r.update(passed=False,error=str(e),traceback=traceback.format_exc());write_json(out/'results.json',r);raise
if __name__=='__main__':main()
