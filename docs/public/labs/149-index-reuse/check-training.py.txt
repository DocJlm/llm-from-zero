"""Full state/metric recovery and rehashed malformed payload checks."""
from pathlib import Path
import argparse,copy,io,hashlib
import torch
import checkpoint
from common import output_dir,write_json,require
def memory_load(body,kind='training149-v1'):
 body=checkpoint.cpu_tree(body);body.pop('payload_sha256',None);body['payload_sha256']=checkpoint.payload_sha(body);buffer=io.BytesIO();torch.save(body,buffer);buffer.seek(0);return checkpoint.load(buffer,kind)
def equal(a,b):
 require(type(a)==type(b),'Tree type')
 if isinstance(a,torch.Tensor):require(a.dtype==b.dtype and a.shape==b.shape and torch.equal(a,b),'Tensor equality');return 1
 if isinstance(a,dict):require(a.keys()==b.keys(),'Tree keys');return sum(equal(a[k],b[k]) for k in a)
 if isinstance(a,(list,tuple)):require(len(a)==len(b),'Tree length');return sum(equal(x,y) for x,y in zip(a,b))
 require(a==b,'Tree scalar');return 0
def main(full,paused,resumed,out):
 torch.set_num_threads(2);torch.set_default_dtype(torch.float32);torch.use_deterministic_algorithms(True);out=output_dir(out);full,paused,resumed=map(Path,[full,paused,resumed]);a=checkpoint.load(full/'checkpoint.pt','training149-v1');b=checkpoint.load(paused/'checkpoint.pt','training149-v1');c=checkpoint.load(resumed/'checkpoint.pt','training149-v1')
 for x in [a,b,c]:checkpoint.validate_training(x)
 tensors=equal(a,c);require((full/'metrics.jsonl').read_bytes()==(paused/'metrics.jsonl').read_bytes()+(resumed/'metrics.jsonl').read_bytes(),'Metric concatenation');require(b['step']==2 and a['step']==c['step']==6,'6 versus2+4 plan')
 examples=[]
 def add(name,fn):x=copy.deepcopy(a);fn(x);examples.append((name,x))
 first=next(iter(a['optimizer']['state']));param=next(iter(a['model']))
 add('source mismatch',lambda x:x.__setitem__('source_sha256','0'*64));add('codec mismatch',lambda x:x.__setitem__('codec_sha256','0'*64));add('runtime mismatch',lambda x:x['runtime'].__setitem__('torch','other'));add('unknown field',lambda x:x.__setitem__('unexpected',1));add('wrong kind',lambda x:x.__setitem__('kind','generation149-v1'));add('cursor mismatch',lambda x:x.__setitem__('sample_cursor',1));add('boolean step',lambda x:x.__setitem__('step',True));add('world size',lambda x:x.__setitem__('world_size',2));add('schedule mismatch',lambda x:x['schedule'].__setitem__('completed',1));add('settings extra',lambda x:x['settings'].__setitem__('hidden_setting',1));add('invalid rate',lambda x:x['settings'].__setitem__('lr',-1));add('warmup beyond total',lambda x:x['settings'].__setitem__('warmup',x['settings']['updates']));add('missing Adam entry',lambda x:x['optimizer']['state'].pop(first));add('missing Adam moment',lambda x:x['optimizer']['state'][first].pop('exp_avg'));add('wrong Adam step',lambda x:x['optimizer']['state'][first]['step'].add_(1));add('negative Adam variance',lambda x:x['optimizer']['state'][first]['exp_avg_sq'].fill_(-1));add('nonfinite Adam moment',lambda x:x['optimizer']['state'][first]['exp_avg'].fill_(float('nan')));add('wrong Adam shape',lambda x:x['optimizer']['state'][first].__setitem__('exp_avg',torch.zeros(1)));add('param group rate',lambda x:x['optimizer']['param_groups'][0].__setitem__('lr',.9));add('nonfinite model',lambda x:x['model'][param].fill_(float('inf')));add('missing model tensor',lambda x:x['model'].pop(param));add('wrong model digest',lambda x:x.__setitem__('model_sha256','0'*64));add('model config unknown',lambda x:x['model_config'].__setitem__('unknown',1));add('invalid RNG dtype',lambda x:x['rng'].__setitem__('torch',x['rng']['torch'].float()));add('invalid Python RNG',lambda x:x['rng'].__setitem__('python',(1,)));add('missing validation',lambda x:x['validation_history'].pop());add('wrong validation samples',lambda x:x['validation_history'][0].__setitem__('samples',1));add('negative validation targets',lambda x:x['validation_history'][0].__setitem__('main_targets',-1));add('bad data identity',lambda x:x.__setitem__('dataset_sha256','not-sha'))
 results=[]
 for name,x in examples:
  try:checkpoint.validate_training(memory_load(x))
  except (ValueError,TypeError,RuntimeError,KeyError,IndexError) as e:results.append({'name':name,'rejected':True,'error':type(e).__name__+': '+str(e)})
  else:raise AssertionError('Accepted malformed training payload: '+name)
 result={'passed':True,'full_step':6,'paused_step':2,'resumed_step':6,'payload_sha256':a['payload_sha256'],'complete_payload_equal':True,'tensor_nodes_compared':tensors,'metric_lines_exact_concatenation':True,'container_file_bytes_equal':(full/'checkpoint.pt').read_bytes()==(resumed/'checkpoint.pt').read_bytes(),'malformed_cases':results,'rejection_count':len(results),'actual_checkpoint_loads':3+len(results),'optimizer_updates':0,'forward_calls':0};write_json(out/'results.json',result);print({k:result[k] for k in ['passed','complete_payload_equal','tensor_nodes_compared','rejection_count','payload_sha256']})
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--full',required=True);p.add_argument('--paused',required=True);p.add_argument('--resumed',required=True);p.add_argument('--out',required=True);a=p.parse_args();main(a.full,a.paused,a.resumed,a.out)
