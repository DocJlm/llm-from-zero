"""Real cached CPU/CUDA inference with resumable public requests; no answer-file reads."""
from pathlib import Path
import math,json
import torch
from common import require,integer,new_dir,write_json,file_sha,digest
from dataset import public_rows
from model import validate_cache,cache_metrics
import codec,checkpoint
def own_identity():return file_sha(Path(__file__))
def sampling_logits(values):
 logits=values.detach().float().cpu().clone();logits[[codec.PAD,codec.BOS,codec.USER,codec.ANSWER]]=-float('inf');return logits
def decode_result(tokens):
 ids=tokens[:-1] if tokens and tokens[-1]==codec.EOS else tokens
 try:text=codec.decode(ids);valid=True
 except (UnicodeDecodeError,ValueError):text=bytes(i-codec.OFFSET for i in ids if codec.OFFSET<=i<codec.VOCAB).decode('utf8',errors='replace');valid=False
 return text,valid
def verify_state(state,rows,model,settings,training_sha,data_sha):
 expected={'kind','source_sha256','codec_sha256','generation_source_sha256','training_checkpoint_sha256','model_sha256','dataset_sha256','settings','ids','index','completed','current','rng','generated_tokens','forward_calls','processed_positions','payload_sha256'};require(set(state)==expected,'Generation checkpoint fields')
 require(state['generation_source_sha256']==own_identity() and state['training_checkpoint_sha256']==training_sha and state['model_sha256']==model.identity() and state['dataset_sha256']==data_sha and state['settings']==settings and state['ids']==[r['id'] for r in rows],'Generation identity/settings');index=state['index'];require(integer(index,0,len(rows)) and len(state['completed'])==index,'Request cursor');require([r['id'] for r in state['completed']]==[r['id'] for r in rows[:index]],'Completed request IDs')
 require(integer(state['generated_tokens']) and integer(state['forward_calls']) and integer(state['processed_positions']),'Counters')
 for i,r in enumerate(state['completed']):
  require(set(r)=={'id','world_id','split','task','prompt_sha256','tokens','text','valid_utf8','termination','input_tokens','output_tokens','cache'},'Completed row fields');tokens=r['tokens'];require(isinstance(tokens,list) and 1<=len(tokens)<=settings['max_new'] and all(integer(t,codec.EOS,codec.VOCAB-1) for t in tokens) and codec.EOS not in tokens[:-1],'Completed tokens');text,utf8=decode_result(tokens);require(r['text']==text and r['valid_utf8']==utf8 and r['termination']==('eos' if tokens[-1]==codec.EOS else 'length'),'Completed decoding');require(tokens[-1]==codec.EOS or len(tokens)==settings['max_new'],'Premature completion');require(r['world_id']==rows[i]['world_id'] and r['split']==rows[i]['split'] and r['task']==rows[i]['task'] and r['prompt_sha256']==digest(rows[i]['prompt']),'Completed row identity');require(r['input_tokens']==len(codec.prefix(rows[i]['prompt'])) and r['output_tokens']==len(tokens) and r['cache']['length']==r['input_tokens']+len(tokens)-1,'Completed lengths')
 require(isinstance(state['rng'],torch.Tensor) and state['rng'].dtype==torch.uint8 and state['rng'].shape==torch.Generator().get_state().shape,'Sampling RNG')
 current=state['current']
 if current is not None:
  require(index<len(rows) and set(current)=={'prefix','tokens','cache'},'Current request');require(current['prefix']==codec.prefix(rows[index]['prompt']),'Prompt token identity');require(isinstance(current['tokens'],list) and 0<len(current['tokens'])<settings['max_new'] and all(integer(i,codec.OFFSET,codec.VOCAB-1) for i in current['tokens']),'Current emitted tokens');validate_cache(current['cache'],model,[rows[index]['id']],settings['storage']);require(current['cache']['length']==len(current['prefix'])+len(current['tokens'])-1,'Cache consumed-token cursor')
 require(state['generated_tokens']==sum(len(r['tokens']) for r in state['completed'])+(len(current['tokens']) if current else 0),'Generated-token total')
 expected_positions=sum(r['input_tokens']+len(r['tokens'])-1 for r in state['completed'])+(len(current['prefix'])+len(current['tokens'])-1 if current else 0);require(state['forward_calls']==state['generated_tokens'] and state['processed_positions']==expected_positions,'Inference work counters')
def run(a):
 require(integer(a.limit,1,100000) and integer(a.max_new,1,512) and integer(a.seed,0,2**31-1) and math.isfinite(a.temperature) and a.temperature>=0,'Sampling bounds');require(a.device!='cuda' or torch.cuda.is_available(),'CUDA unavailable');torch.set_num_threads(a.threads)
 train=checkpoint.load(a.checkpoint,'training145-v1');model=checkpoint.restore_model(train,a.device).eval();rows,data_sha=public_rows(a.data,a.split);rows=rows[:a.limit];require(rows,'Empty selection');require(all(len(codec.prefix(r['prompt']))+a.max_new<=model.config['context'] for r in rows),'Generation context overflow')
 settings={'split':a.split,'limit':a.limit,'max_new':a.max_new,'temperature':a.temperature,'seed':a.seed,'storage':a.storage,'device':a.device};training_sha=file_sha(a.checkpoint);generator=torch.Generator(device='cpu').manual_seed(a.seed)
 if a.resume:
  state=checkpoint.load(a.resume,'generation145-v1');verify_state(state,rows,model,settings,training_sha,data_sha);generator.set_state(state['rng']);state={k:v for k,v in state.items() if k!='payload_sha256'}
 else:state={'kind':'generation145-v1','source_sha256':checkpoint.source_identity(),'codec_sha256':codec.IDENTITY,'generation_source_sha256':own_identity(),'training_checkpoint_sha256':training_sha,'model_sha256':model.identity(),'dataset_sha256':data_sha,'settings':settings,'ids':[r['id'] for r in rows],'index':0,'completed':[],'current':None,'rng':generator.get_state(),'generated_tokens':0,'forward_calls':0,'processed_positions':0}
 stop=len(rows)*a.max_new if a.stop_after is None else a.stop_after;require(integer(stop,state['generated_tokens'],len(rows)*a.max_new),'Stop token boundary');out=new_dir(a.out);before=state['forward_calls'];positions_before=state['processed_positions']
 with torch.no_grad():
  while state['index']<len(rows) and state['generated_tokens']<stop:
   row=rows[state['index']]
   if state['current'] is None:state['current']={'prefix':codec.prefix(row['prompt']),'tokens':[],'cache':None}
   current=state['current'];input_ids=current['prefix'] if not current['tokens'] else [current['tokens'][-1]]
   result=model(torch.tensor([input_ids],dtype=torch.long,device=a.device),route_keys=[row['id']],cache=current['cache'],use_cache=True,storage=a.storage);state['forward_calls']+=1;state['processed_positions']+=len(input_ids);current['cache']=result['cache'];logits=sampling_logits(result['logits'][0,-1])
   token=int(logits.argmax()) if a.temperature==0 else int(torch.multinomial((logits/a.temperature).softmax(-1),1,generator=generator));current['tokens'].append(token);state['generated_tokens']+=1
   if token==codec.EOS or len(current['tokens'])==a.max_new:
    text,valid=decode_result(current['tokens']);state['completed'].append({'id':row['id'],'world_id':row['world_id'],'split':row['split'],'task':row['task'],'prompt_sha256':digest(row['prompt']),'tokens':current['tokens'],'text':text,'valid_utf8':valid,'termination':'eos' if token==codec.EOS else 'length','input_tokens':len(current['prefix']),'output_tokens':len(current['tokens']),'cache':cache_metrics(current['cache'])});state['index']+=1;state['current']=None
 state['rng']=generator.get_state();checkpoint.save(out/'generation.pt',state);write_json(out/'samples.json',{'kind':'generated145-v1','dataset_sha256':data_sha,'training_checkpoint_sha256':training_sha,'model_sha256':model.identity(),'settings':settings,'complete':state['index']==len(rows),'rows':state['completed']});report={'complete':state['index']==len(rows),'completed_requests':state['index'],'selected_requests':len(rows),'generated_tokens_cumulative':state['generated_tokens'],'forward_calls_this_invocation':state['forward_calls']-before,'processed_positions_this_invocation':state['processed_positions']-positions_before,'forward_calls_cumulative':state['forward_calls'],'processed_positions_cumulative':state['processed_positions'],'generation_checkpoint_sha256':file_sha(out/'generation.pt'),'source_sha256':checkpoint.source_identity(),'private_answers_read':False};write_json(out/'summary.json',report);print(report)
