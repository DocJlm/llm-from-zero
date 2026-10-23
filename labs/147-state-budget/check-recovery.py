"""Actual full/paused/resumed payloads, corruption rejection and read isolation."""
import argparse,io,json,subprocess,sys,traceback
from pathlib import Path
import torch
from common import require,new_dir,read_json,read_jsonl,write_json,file_sha
import checkpoint
from generation import validate_state
from sampling import requests
from dataset import public_rows
def main():
 p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--train-full',required=True);p.add_argument('--train-paused',required=True);p.add_argument('--train-resumed',required=True);p.add_argument('--gen-full',required=True);p.add_argument('--gen-paused',required=True);p.add_argument('--gen-resumed',required=True);p.add_argument('--out',required=True);a=p.parse_args();out=new_dir(a.out);torch.set_num_threads(1);r={'checks':[],'training_rejections':[],'generation_rejections':[],'model_forwards_in_parent':0,'optimizer_updates_in_parent':0}
 def save():write_json(out/'results.json',r)
 def record(name,**kw):r['checks'].append({'name':name,'passed':True,**kw});save()
 try:
  paths={k:Path(getattr(a,k)) for k in ['train_full','train_paused','train_resumed','gen_full','gen_paused','gen_resumed']};full=checkpoint.load(paths['train_full']/'checkpoint.pt','training147-v1');resumed=checkpoint.load(paths['train_resumed']/'checkpoint.pt','training147-v1');paused=checkpoint.load(paths['train_paused']/'checkpoint.pt','training147-v1');checkpoint.validate_training(full);checkpoint.validate_training(resumed);checkpoint.validate_training(paused);require(full['step']==resumed['step']==6 and paused['step']==2,'Training boundaries');require(full['payload_sha256']==resumed['payload_sha256'],'Training full payload');require(read_jsonl(paths['train_full']/'metrics.jsonl')==read_jsonl(paths['train_paused']/'metrics.jsonl')+read_jsonl(paths['train_resumed']/'metrics.jsonl'),'Training logs');require(read_json(paths['train_full']/'summary.json')['validation']==read_json(paths['train_resumed']/'summary.json')['validation'],'Validation history');record('training_6_vs_2_plus_4',payload_sha256=full['payload_sha256'],model_optimizer_rng_plan_cursors_validation_exact=True)
  gf=checkpoint.load(paths['gen_full']/'generation.pt','generation147-v1');gr=checkpoint.load(paths['gen_resumed']/'generation.pt','generation147-v1');gp=checkpoint.load(paths['gen_paused']/'generation.pt','generation147-v1');require(gf['payload_sha256']==gr['payload_sha256'] and (paths['gen_full']/'samples.json').read_bytes()==(paths['gen_resumed']/'samples.json').read_bytes(),'Generation full payload/bytes');require(gp['current'] is not None and gp['completed'],'Need completed and inflight requests');model=checkpoint.restore_model(full).eval();public,data_id=public_rows(a.data,gp['settings']['split']);rows=requests(public,gp['settings']['limit'],gp['settings']['modes']);training_sha=file_sha(paths['train_full']/'checkpoint.pt');validate_state(gp,rows,model,gp['settings'],training_sha,data_id);record('generation_mid_request_restore',paused_tokens=gp['generated_tokens'],completed_requests=gp['index'],inflight_tokens=len(gp['current']['tokens']),parser=gp['current']['parser'],payload_sha256=gf['payload_sha256'],samples_same_bytes=True)
  def reject_case(name,original,mutate,kind,validator,collection,rehash=True):
   bad=checkpoint.cpu_tree(original);mutate(bad)
   if rehash:bad['payload_sha256']=checkpoint.payload_digest({k:v for k,v in bad.items() if k!='payload_sha256'})
   buffer=io.BytesIO();torch.save(bad,buffer);buffer.seek(0)
   try:loaded=checkpoint.load(buffer,kind);validator(loaded)
   except (ValueError,RuntimeError,TypeError,KeyError) as e:collection.append({'case':name,'error_type':type(e).__name__,'error':str(e),'payload_rehashed':rehash});save();return
   raise AssertionError('Changed payload accepted: '+name)
  def train_validator(x):
   require(x['dataset_sha256']==full['dataset_sha256'] and x['settings']==full['settings'] and x['model_config']==full['model_config'],'Resume requested data/settings/model');checkpoint.restore_model(x);checkpoint.restore_rng(x['rng'])
  first_model=next(iter(full['model']));first_opt=next(iter(full['optimizer']['state']))
  cases=[('bad_checksum',lambda x:x.update(step=5),False),('source_mismatch',lambda x:x.update(source_sha256='0'*64),True),('codec_mismatch',lambda x:x.update(codec_sha256='0'*64),True),('runtime_mismatch',lambda x:x['runtime'].update(torch='other'),True),('dataset_mismatch',lambda x:x.update(dataset_sha256='0'*64),True),('extra_field',lambda x:x.update(extra=1),True),('missing_model',lambda x:x.pop('model'),True),('negative_step',lambda x:x.update(step=-1),True),('boolean_step',lambda x:x.update(step=True),True),('sample_cursor',lambda x:x.update(sample_cursor=0),True),('question_cursor',lambda x:x.update(question_cursor=0),True),('world_size_bool',lambda x:x.update(world_size=True),True),('world_size_change',lambda x:x.update(world_size=2),True),('changed_plan',lambda x:x['settings'].update(updates=1000),True),('zero_question_batch',lambda x:x['settings'].update(batch_questions=0),True),('negative_lr',lambda x:(x['settings'].update(lr=-1),x['schedule'].update(base_lr=-1)),True),('scheduler_step',lambda x:x['schedule'].update(step=0),True),('rng_dtype',lambda x:x['rng'].update(torch=x['rng']['torch'].float()),True),('numpy_state_size',lambda x:x['rng']['numpy'][1].pop(),True),('nonfinite_model',lambda x:x['model'][first_model].fill_(float('nan')),True),('weight_identity',lambda x:x.update(model_sha256='0'*64),True),('optimizer_missing',lambda x:x['optimizer']['state'].clear(),True),('optimizer_negative_variance',lambda x:x['optimizer']['state'][first_opt]['exp_avg_sq'].fill_(-1),True),('optimizer_nonfinite',lambda x:x['optimizer']['state'][first_opt]['exp_avg'].fill_(float('inf')),True),('optimizer_wrong_shape',lambda x:x['optimizer']['state'][first_opt].update(exp_avg=torch.zeros(1)),True),('optimizer_learning_rate',lambda x:x['optimizer']['param_groups'][0].update(lr=.9),True),('optimizer_parameter_order',lambda x:x['optimizer']['param_groups'][0]['params'].reverse(),True),('optimizer_step_ahead',lambda x:x['optimizer']['state'][first_opt]['step'].fill_(999),True),('missing_validation_history',lambda x:x['validation_history'].clear(),True)]
  for name,mutate,rehash in cases:reject_case(name,full,mutate,'training147-v1',train_validator,r['training_rejections'],rehash)
  def gen_validator(x):validate_state(x,rows,model,gp['settings'],training_sha,data_id)
  cases=[('source',lambda x:x.update(source_sha256='0'*64)),('runtime',lambda x:x['runtime'].update(torch='x')),('training_checkpoint',lambda x:x.update(training_checkpoint_sha256='0'*64)),('model',lambda x:x.update(model_sha256='0'*64)),('dataset',lambda x:x.update(dataset_sha256='0'*64)),('request_index',lambda x:x.update(index=0)),('request_order',lambda x:x['requests'].reverse()),('budget_change',lambda x:x['settings'].update(max_new=x['settings']['max_new']+1)),('prefix',lambda x:x['current']['prefix'].append(11)),('inflight_eos',lambda x:x['current']['tokens'].append(2)),('boolean_token',lambda x:x['current']['tokens'].__setitem__(0,True)),('parser_phase',lambda x:x['current']['parser'].update(phase='done')),('parser_counter',lambda x:x['current']['parser'].update(consumed=-1)),('cache_owner',lambda x:x['current']['cache'].update(request_id='other')),('cache_document',lambda x:x['current']['cache'].update(document_id='other')),('cache_length',lambda x:x['current']['cache'].update(length=1)),('cache_ssm',lambda x:x['current']['cache']['layers'][0]['ssm'].add_(1)),('cache_conv',lambda x:x['current']['cache']['layers'][0]['conv'].add_(1)),('rng_dtype',lambda x:x.update(rng=x['rng'].float())),('work_counter',lambda x:x.update(forward_calls=x['forward_calls']+1)),('position_counter',lambda x:x.update(processed_positions=x['processed_positions']+1)),('completed_parse',lambda x:x['completed'][0].update(parse={'parseable':True,'answer':'99'})),('completed_choice',lambda x:x['completed'][0].update(selected_mode='auto')),('completed_cache',lambda x:x['completed'][0]['cache'].update(logical_bytes=0)),('extra_field',lambda x:x.update(extra=1))]
  for name,mutate in cases:reject_case(name,gp,mutate,'generation147-v1',gen_validator,r['generation_rejections'])
  child=r'''import sys,runpy,json
from pathlib import Path
lab=Path(sys.argv[1]).resolve();target=sys.argv[2];proof=Path(sys.argv[3]);blocked=set(json.loads(sys.argv[4]));argv=sys.argv[5:];attempts=[];phase='probe'
def audit(event,args):
 if event=='open' and args and isinstance(args[0],(str,bytes)):
  name=Path(args[0].decode() if isinstance(args[0],bytes) else args[0]).name
  if name in blocked:attempts.append({'phase':phase,'name':name});raise PermissionError('Protected data read blocked: '+name)
sys.addaudithook(audit);root=Path(argv[argv.index('--data')+1])
try:open(str(root/sorted(blocked)[0]),'rb')
except PermissionError:pass
assert len(attempts)==1
phase='execution';sys.path.insert(0,str(lab));sys.argv=[str(lab/target)]+argv
try:
 runpy.run_path(sys.argv[0],run_name='__main__');assert len(attempts)==1
 proof.write_text(json.dumps({'passed':True,'probe_denials':1,'execution_denials':0,'blocked_names':sorted(blocked)},indent=2)+'\n',encoding='utf8')
except BaseException:
 proof.write_text(json.dumps({'passed':False,'attempts':attempts},indent=2)+'\n',encoding='utf8');raise
'''
  lab=Path(__file__).resolve().parent
  commands=[('training','train.py',{'answers.jsonl','worlds.jsonl','public-problems.jsonl'},['--data',str(Path(a.data).resolve()),'--out',str((out/'isolated-training').resolve()),'--updates','1','--batch-questions','1','--validate-every','1','--validation-questions','1']),('generation','generate.py',{'answers.jsonl','worlds.jsonl','train.jsonl','validation.jsonl'},['--data',str(Path(a.data).resolve()),'--checkpoint',str((paths['train_full']/'checkpoint.pt').resolve()),'--out',str((out/'isolated-generation').resolve()),'--limit','1','--max-new','4','--short-max','4'])]
  for name,target,blocked,argv in commands:
   proof=(out/(name+'-audit.json')).resolve();log=out/(name+'-isolation.log')
   with log.open('xb') as f:process=subprocess.run([sys.executable,'-B','-X','utf8','-c',child,str(lab),target,str(proof),json.dumps(sorted(blocked)),*argv],stdout=f,stderr=subprocess.STDOUT)
   require(process.returncode==0 and read_json(proof)['passed'],'Isolation execution failed: '+name);record(name+'_actual_read_isolation',proof=proof.name,exit_code=process.returncode)
  r['passed']=True;save();print({'passed':True,'training_rejections':len(r['training_rejections']),'generation_rejections':len(r['generation_rejections']),'checks':len(r['checks'])})
 except Exception:r['error']=traceback.format_exc();save();raise
if __name__=='__main__':main()
