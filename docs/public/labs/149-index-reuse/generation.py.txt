"""Sequential committed-token generation with owned immutable caches and per-ID RNG."""
from pathlib import Path
from dataclasses import asdict
import os,math,time,hashlib,copy,re
import torch
import codec,model,cache,checkpoint,runtime_data,sampling
from common import require,integer,output_dir,write_json,canonical,digest
def validate_settings(s):
 keys={'split','length','style','worlds','modes','seed','temperature','max_tokens','threads','reverse'};require(type(s) is dict and set(s)==keys,'Generation settings');require(s['split'] in ('test','transfer') and integer(s['length'],0,2) and s['style'] in ('standard','transfer') and integer(s['worlds'],1,128) and s['modes'] in ('all','direct','evidence'),'Selection');require(integer(s['seed'],0,2**31-1) and integer(s['max_tokens'],1,512) and integer(s['threads'],1,32) and type(s['reverse']) is bool and type(s['temperature']) in (int,float) and math.isfinite(s['temperature']) and 0<=s['temperature']<=10,'Generation numeric settings')
def select(rows,s):
 selected=runtime_data.select(rows,s['split'],s['length'],s['style'],s['worlds'],s['modes']);return list(reversed(selected)) if s['reverse'] else selected
def trace_valid(trace,tokens,prefix,c):
 require(type(trace) is list and len(trace)==len(tokens),'Trace length')
 for n,(tr,token) in enumerate(zip(trace,tokens)):
  require(type(tr) is dict and set(tr)=={'output_index','input_length','token','selected'} and type(tr['output_index']) is int and tr['output_index']==n and integer(tr['input_length'],prefix,prefix+len(tokens)) and tr['input_length']==prefix+n and integer(tr['token'],0,codec.VOCAB-1) and tr['token']==token,'Trace alignment');selected=tr['selected'];require(type(selected) is list and len(selected)==c.layers,'Trace layers');donor=None
  for i,positions in enumerate(selected):
   require(type(positions) is list and len(positions)==min(c.top_k,prefix+n) and all(integer(x,0,prefix+n-1) for x in positions) and len(set(positions))==len(positions),'Trace selected positions')
   if c.indexer_types[i]=='F':donor=i
   else:require(positions==selected[donor],'Trace shared positions')
def validate_item(item,row,s,c,finished):
 keys={'id','output','rng','trace'}|({'finish_reason'} if finished else {'prefix','cache'});require(type(item) is dict and set(item)==keys and item['id']==row['id'],'Request state');tokens=item['output'];require(type(tokens) is list and len(tokens)<=s['max_tokens'] and all(integer(t,0,codec.VOCAB-1) and t!=codec.PAD for t in tokens),'Output tokens');checkpoint.generator_state(item['rng']);prefix=codec.prompt(row['prompt'],row['mode']);trace_valid(item['trace'],tokens,len(prefix),c)
 if s['temperature']==0:require(torch.equal(item['rng'],sampling.generator(s['seed'],row['id']).get_state()),'Greedy RNG must not advance')
 if finished:
  require(tokens and codec.EOS not in tokens[:-1] and item['finish_reason']==('eos' if tokens[-1]==codec.EOS else 'limit'),'Finish reason');require(tokens[-1]==codec.EOS or len(tokens)==s['max_tokens'],'Premature completed request')
 else:require(item['prefix']==prefix and codec.EOS not in tokens and len(tokens)<s['max_tokens'],'Active prefix/output')
 return prefix
def payload(m,s,data_id,training_sha,selected,completed,active):
 return {'kind':'generation149-v1','source_sha256':checkpoint.source_identity('generation149-v1'),'codec_sha256':checkpoint.codec_identity(),'runtime':checkpoint.runtime(),'dataset_sha256':data_id,'training_payload_sha256':training_sha,'model_config':asdict(m.cfg),'model':m.state_dict(),'model_sha256':cache.model_sha(m),'settings':s,'request_ids':[r['id'] for r in selected],'completed':completed,'active':active,'cursor':len(completed),'total_output_tokens':sum(len(x['output']) for x in completed)+(len(active['output']) if active else 0),'global_sampling_rng_used':False}
def validate_generation(x,selected):
 keys={'kind','source_sha256','codec_sha256','runtime','dataset_sha256','training_payload_sha256','model_config','model','model_sha256','settings','request_ids','completed','active','cursor','total_output_tokens','global_sampling_rng_used','payload_sha256'};require(type(x) is dict and set(x)==keys and x['kind']=='generation149-v1','Generation payload fields');s=x['settings'];validate_settings(s);m=checkpoint.restore_model(x).eval();require(type(x['training_payload_sha256']) is str and re.fullmatch('[a-f0-9]{64}',x['training_payload_sha256']) is not None,'Training identity');require(type(x['dataset_sha256']) is str and re.fullmatch('[a-f0-9]{64}',x['dataset_sha256']) is not None,'Data identity');require(x['request_ids']==[r['id'] for r in selected] and len(set(x['request_ids']))==len(selected),'Selected request IDs');require(type(x['completed']) is list and integer(x['cursor'],0,len(selected)) and x['cursor']==len(x['completed']) and x['global_sampling_rng_used'] is False,'Generation cursor')
 for item,row in zip(x['completed'],selected):validate_item(item,row,s,m.cfg,True)
 if x['cursor']<len(selected):
  active=x['active'];row=selected[x['cursor']];prefix=validate_item(active,row,s,m.cfg,False);cache.validate(m,active['cache'],row['id'],1,False);expected=torch.tensor([prefix+active['output']],dtype=torch.long);require(torch.equal(active['cache']['ids'],expected) and active['cache']['valid'].all().item() and (active['cache']['docs']==0).all().item(),'Cache committed prefix/output')
 else:require(x['active'] is None,'Completed run must have no active request')
 total=sum(len(r['output']) for r in x['completed'])+(len(x['active']['output']) if x['active'] else 0);require(integer(x['total_output_tokens'],0,len(selected)*s['max_tokens']) and total==x['total_output_tokens'],'Total output cursor');require(all(len(codec.prompt(r['prompt'],r['mode']))+s['max_tokens']<=m.cfg.context for r in selected),'Generation context budget');return m
def public_output(item,row):return {k:row[k] for k in ['id','world_id','split','kind','length','style','mode']}|{'output_ids':item['output'],'finish_reason':item['finish_reason'],'trace':item['trace'],'raw_text':sampling.render(item['output']),'pad_sampling_excluded':True}
def run(a):
 require(os.environ.get('WORLD_SIZE','1')=='1','Single-process CPU CLI');require(not Path(a.out).exists(),'Output directory exists');s={k:getattr(a,k) for k in ['split','length','style','worlds','modes','seed','temperature','max_tokens','threads','reverse']};validate_settings(s);torch.set_num_threads(s['threads']);torch.set_default_dtype(torch.float32);torch.use_deterministic_algorithms(True);rows,data_id=runtime_data.public(a.data);selected=select(rows,s);completed=[];active=None
 if a.resume:
  previous=checkpoint.load(a.resume,'generation149-v1');require(previous['settings']==s and previous['dataset_sha256']==data_id,'Resume generation plan/data');m=validate_generation(previous,selected);completed=copy.deepcopy(previous['completed']);active=cache.clone(previous['active']);training_sha=previous['training_payload_sha256']
  if a.checkpoint:
   source=checkpoint.load(a.checkpoint,'training149-v1');checkpoint.validate_training(source);require(source['payload_sha256']==training_sha,'Resume checkpoint identity')
 else:
  require(a.checkpoint is not None,'Training checkpoint required');source=checkpoint.load(a.checkpoint,'training149-v1');m=checkpoint.validate_training(source).eval();require(source['dataset_sha256']==data_id,'Generation data differs from training manifest');training_sha=source['payload_sha256']
 require(all(len(codec.prompt(r['prompt'],r['mode']))+s['max_tokens']<=m.cfg.context for r in selected),'Context budget');total=sum(len(r['output']) for r in completed)+(len(active['output']) if active else 0);stop=len(selected)*s['max_tokens'] if a.stop_after_tokens is None else a.stop_after_tokens;require(integer(stop,total,len(selected)*s['max_tokens']),'Stop boundary');outdir=output_dir(a.out);started=time.perf_counter();sampled=0;prefills=0
 try:
  with torch.no_grad():
   while len(completed)<len(selected):
    row=selected[len(completed)]
    if active is None:
     prefix=codec.prompt(row['prompt'],row['mode']);state=m(torch.tensor([prefix]),request=row['id'],use_cache=True)['cache'];prefills+=1;active={'id':row['id'],'prefix':prefix,'output':[],'rng':sampling.generator(s['seed'],row['id']).get_state(),'cache':state,'trace':[]}
    if total>=stop:break
    g=torch.Generator();g.set_state(active['rng']);state=active['cache'];token=sampling.choose(state['last_logits'][0],s['temperature'],g);n=len(active['output']);active['trace'].append({'output_index':n,'input_length':state['ids'].shape[1],'token':token,'selected':[layer['selected'][0].tolist() for layer in state['layers']]});active['output'].append(token);active['rng']=g.get_state();active['cache']=m(torch.tensor([[token]]),cache=state,request=row['id'],use_cache=True)['cache'];total+=1;sampled+=1
    if token==codec.EOS or len(active['output'])==s['max_tokens']:
     completed.append({k:active[k] for k in ['id','output','rng','trace']}|{'finish_reason':'eos' if token==codec.EOS else 'limit'});print({'request_done':len(completed),'tokens':len(active['output']),'total_tokens':total},flush=True);active=None
  body=payload(m,s,data_id,training_sha,selected,completed,active);identity=checkpoint.save(outdir/'checkpoint.pt',body);saved=checkpoint.load(outdir/'checkpoint.pt','generation149-v1');validate_generation(saved,selected)
  with (outdir/'outputs.jsonl').open('x',encoding='utf8',newline='\n') as f:
   for item,row in zip(completed,selected):f.write(canonical(public_output(item,row))+'\n')
  report={'completed':len(completed)==len(selected),'request_ids':[r['id'] for r in selected],'completed_requests':len(completed),'active_request':active['id'] if active else None,'total_output_tokens':total,'settings':s,'model_config':asdict(m.cfg),'dataset_sha256':data_id,'training_payload_sha256':training_sha,'model_sha256':body['model_sha256'],'payload_sha256':identity,'checkpoint_file_sha256':hashlib.sha256((outdir/'checkpoint.pt').read_bytes()).hexdigest(),'outputs_sha256':hashlib.sha256((outdir/'outputs.jsonl').read_bytes()).hexdigest(),'prefills_this_invocation':prefills,'tokens_sampled_this_invocation':sampled,'model_counters':dict(model.COUNTERS),'elapsed_seconds':time.perf_counter()-started,'commit_invariant':'cache includes prefix and every committed output including terminal EOS; last_logits predicts the next token','trace_alignment':'selection before sampling token n, input length prefix+n','sampling':'PAD excluded; all other vocabulary IDs available; no grammar constraint'};write_json(outdir/'summary.json',report);print({'completed':report['completed'],'requests':len(completed),'tokens':total,'payload_sha256':identity})
 finally:write_json(outdir/'execution.json',{'model_counters':dict(model.COUNTERS),'tokens_sampled':sampled,'prefills':prefills,'optimizer_updates':0,'GPU_calls':0})
