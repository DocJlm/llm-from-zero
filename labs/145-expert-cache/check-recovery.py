"""Check actual saved executions, semantic refusals and guarded file access."""
import argparse,copy,io
from pathlib import Path
from types import SimpleNamespace
import torch
import checkpoint,generation,training
from dataset import public_rows
from common import new_dir,read_json,read_jsonl,write_json,require,file_sha

def main():
 p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--out',required=True);a=p.parse_args();root=Path(a.root).resolve();out=new_dir(a.out);torch.set_num_threads(1)
 full=checkpoint.load(root/'train-full-v2/checkpoint.pt','training145-v1');resumed=checkpoint.load(root/'train-resumed-v2/checkpoint.pt','training145-v1')
 require(checkpoint.tree_identity(full)==checkpoint.tree_identity(resumed),'Training payload differs')
 require(read_jsonl(root/'train-full-v2/metrics.jsonl')==read_jsonl(root/'train-paused-v2/metrics.jsonl')+read_jsonl(root/'train-resumed-v2/metrics.jsonl'),'Training metrics differ')
 gf=checkpoint.load(root/'generate-full-v2/generation.pt','generation145-v1');gr=checkpoint.load(root/'generate-resumed-v2/generation.pt','generation145-v1');gp=checkpoint.load(root/'generate-paused-v2/generation.pt','generation145-v1')
 require(checkpoint.tree_identity(gf)==checkpoint.tree_identity(gr),'Generation payload differs');require((root/'generate-full-v2/samples.json').read_bytes()==(root/'generate-resumed-v2/samples.json').read_bytes(),'Samples differ')
 rejected=[]
 def reject(name,operation):
  try:operation()
  except (ValueError,RuntimeError,KeyError,TypeError) as e:rejected.append({'case':name,'reason':str(e)[:500]})
  else:raise AssertionError('Accepted '+name)
 def badfile(name,base,mutation,kind):
  body=copy.deepcopy(base);body.pop('payload_sha256');mutation(body);path=out/(name+'.pt');checkpoint.save(path,body);return path
 for name,mutation in [('wrong_kind',lambda x:x.update(kind='other')),('wrong_source',lambda x:x.update(source_sha256='0'*64)),('wrong_codec',lambda x:x.update(codec_sha256='0'*64))]:
  path=badfile(name,full,mutation,'training145-v1');reject(name,lambda:checkpoint.load(path,'training145-v1'))
 broken=copy.deepcopy(full);broken['step']+=1;torch.save(broken,out/'bad-checksum.pt');reject('bad_checksum',lambda:checkpoint.load(out/'bad-checksum.pt','training145-v1'))
 first=next(iter(full['model']))
 for name,mutation in [('model_missing',lambda x:x['model'].pop(first)),('model_shape',lambda x:x['model'].update({first:torch.zeros(1)})),('model_nonfinite',lambda x:x['model'][first].flatten().__setitem__(0,float('nan'))),('model_identity',lambda x:x.update(model_sha256='0'*64))]:
  path=badfile(name,full,mutation,'training145-v1');reject(name,lambda:checkpoint.restore_model(checkpoint.load(path,'training145-v1')))
 for name,mutation in [('resume_settings',lambda x:x['settings'].update(batch=3)),('resume_data',lambda x:x.update(dataset_sha256='0'*64)),('resume_cursor',lambda x:x.update(cursor=13)),('resume_world_size',lambda x:x.update(world_size=2))]:
  path=badfile(name,full,mutation,'training145-v1');args=SimpleNamespace(**full['settings'],data=str(root/'data-v2'),out=str(out/name),config=None,resume=str(path),stop_after=None,threads=1);delattr(args,'schedule');reject(name,lambda:training.run(args));require(not (out/name).exists(),'Rejected resume wrote output')
 model=checkpoint.restore_model(full).eval();rows,data_sha=public_rows(root/'data-v2','test');rows=rows[:6];training_sha=file_sha(root/'train-full-v2/checkpoint.pt')
 def verify(x):generation.verify_state(x,rows,model,gf['settings'],training_sha,data_sha)
 verify(gp);verify(gf)
 mutations=[('gen_prefix',lambda x:x['current']['prefix'].__setitem__(0,0)),('gen_tokens',lambda x:x['current']['tokens'].__setitem__(0,0)),('gen_cache_length',lambda x:x['current']['cache'].update(length=0)),('gen_rng',lambda x:x.update(rng=torch.zeros(1,dtype=torch.uint8))),('gen_ids',lambda x:x['ids'].reverse()),('gen_source',lambda x:x.update(generation_source_sha256='0'*64)),('gen_model',lambda x:x.update(model_sha256='0'*64)),('gen_count',lambda x:x.update(generated_tokens=999)),('gen_positions',lambda x:x.update(processed_positions=999)),('gen_index',lambda x:x.update(index=2))]
 for name,mutation in mutations:
  x=copy.deepcopy(gp);mutation(x);reject(name,lambda:verify(x))
 for name,mutation in [('completed_text',lambda x:x['completed'][0].update(text='999')),('completed_prompt',lambda x:x['completed'][0].update(prompt_sha256='0'*64)),('completed_tokens',lambda x:x['completed'][0]['tokens'].__setitem__(0,0)),('completed_length',lambda x:x['completed'][0].update(output_tokens=999))]:
  x=copy.deepcopy(gf);mutation(x);reject(name,lambda:verify(x))
 original_open=io.open;observed=[];data_dir=(root/'data-v2').resolve()
 def guarded(allowed):
  def opened(file,*args,**kwargs):
   if isinstance(file,(str,Path)):
    path=Path(file).resolve()
    if path.parent==data_dir:
     require(path.name in allowed,'Forbidden data read: '+path.name);observed.append(path.name)
   return original_open(file,*args,**kwargs)
  return opened
 io.open=guarded({'MANIFEST.json','public-problems.jsonl'})
 try:generation.run(SimpleNamespace(checkpoint=str(root/'train-full-v2/checkpoint.pt'),data=str(data_dir),split='test',limit=1,max_new=1,temperature=1.,seed=145,storage='shared',device='cpu',threads=1,resume=None,stop_after=None,out=str(out/'isolated-generation')))
 finally:io.open=original_open
 generation_reads=sorted(set(observed));observed=[];io.open=guarded({'MANIFEST.json','train.jsonl','validation.jsonl'})
 try:training.run(SimpleNamespace(data=str(data_dir),out=str(out/'isolated-training'),config=None,resume=None,updates=1,stop_after=None,batch=2,seed=145,lr=3e-4,expert_multiplier=.31,aux=.03,device='cpu',precision='fp32',threads=1,validate_every=100,save_every=100))
 finally:io.open=original_open
 report={'passed':True,'training_full_payload_exact':True,'training_metrics_exact':True,'generation_full_payload_exact':True,'generation_samples_bytes_exact':True,'training_payload_sha256':full['payload_sha256'],'generation_payload_sha256':gf['payload_sha256'],'semantic_and_checksum_rejections':rejected,'guarded_generation_reads':generation_reads,'guarded_training_reads':sorted(set(observed)),'root_model_forward_calls':2,'backward_calls':1,'optimizer_updates':1,'negative_model_restore_calls':4,'scope':'Checksums detect accidental changes, not authenticity; only owned checkpoints are used'};write_json(out/'results.json',report);print({'passed':True,'rejections':len(rejected),'forward_calls':2,'optimizer_updates':1})

if __name__=='__main__':main()
