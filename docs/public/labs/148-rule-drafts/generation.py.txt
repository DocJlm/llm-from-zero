"""Exact target verification with one reusable MTP and explicit pending phase.

Each speculative cycle samples a target anchor, proposes 1/2 later tokens,
verifies the batch, rolls target KV back at first rejection, then refreshes MTP
using verified main hidden states. This clear reference pays refresh overhead;
it does not claim optimized serving latency or speedup.
"""
import time,copy
import torch
import checkpoint,codec,cache,sampling,model
from dataset import public_rows,requests
from common import require,integer,new_dir,write_json,file_sha
REQUEST_FIELDS={'id','question_id','world_id','task','mode','prefix','output','phase','stop_reason','main_cache','mtp_cache','last_logits','last_hidden','rng','pending','stats','trace'}
STAT_KEYS=['target_prefill_calls','target_decode_calls','target_verify_calls','target_positions','draft_prefill_calls','draft_proposal_calls','draft_refresh_calls','draft_positions','proposed','accepted','cycles']
def timed_call(m,kind,r,times,ids,*args,category,**kwargs):
 start=time.perf_counter();out=m.main(ids,*args,**kwargs) if kind=='main' else m.draft(ids,*args,**kwargs);times[category]=times.get(category,0.)+time.perf_counter()-start;r['stats'][category]+=1;r['stats']['target_positions' if kind=='main' else 'draft_positions']+=ids.shape[1];return out
def initialize(m,rows,s,training_id,data_id,times):
 states=[]
 for row in rows:
  require(len(row['prefix'])+s['max_new']<=m.cfg.context,'Context/budget exceeds model');r={**copy.deepcopy(row),'output':[],'phase':'ready','stop_reason':None,'main_cache':None,'mtp_cache':None,'last_logits':None,'last_hidden':None,'rng':sampling.generator(row['id'],s['seed']).get_state(),'pending':None,'stats':{k:0 for k in STAT_KEYS},'trace':[]};ids=torch.tensor([r['prefix']]);full=timed_call(m,'main',r,times,ids,category='target_prefill_calls',request=r['id'],use_cache=True);r['main_cache']=full['cache'];r['last_logits']=full['logits'][0,-1].clone();r['last_hidden']=full['hidden'][:,-1:].clone()
  if s['depth'] and ids.shape[1]>1:
   draft=timed_call(m,'mtp',r,times,ids[:,1:],full['hidden'][:,:-1],positions=torch.arange(1,ids.shape[1])[None],category='draft_prefill_calls',request=r['id'],use_cache=True);r['mtp_cache']=draft['cache']
  states.append(r)
 return {'kind':'generation148-v1','source_sha256':checkpoint.source_identity(),'codec_sha256':codec.IDENTITY,'runtime':checkpoint.runtime(),'training_payload_sha256':training_id,'model_sha256':cache.model_sha(m),'dataset_sha256':data_id,'settings':s,'requests':copy.deepcopy(rows),'states':states,'index':0,'operations':0,'generated_tokens':0}
def terminal(r,s):
 if r['output'] and r['output'][-1]==codec.EOS:r['phase']='done';r['stop_reason']='eos'
 elif len(r['output'])>=s['max_new']:r['phase']='done';r['stop_reason']='budget'
 else:r['phase']='ready';r['stop_reason']=None
def refresh_draft(m,r,times,emitted,previous_hidden,new_hidden):
 consume=emitted[:-1] if emitted and emitted[-1]==codec.EOS else emitted
 if not consume:return
 old_length=r['main_cache']['ids'].shape[1]-len(emitted);prev=torch.cat([previous_hidden,new_hidden[:,:-1]],1)[:,:len(consume)];result=timed_call(m,'mtp',r,times,torch.tensor([consume]),prev,positions=torch.arange(old_length,old_length+len(consume))[None],category='draft_refresh_calls',cache=r['mtp_cache'],request=r['id'],use_cache=True);r['mtp_cache']=result['cache']
def ordinary(m,r,s,times,g,token=None):
 p=sampling.probabilities(r['last_logits'],s['temperature']);token=sampling.draw(p,g,s['temperature']) if token is None else token;previous=r['last_hidden'];result=timed_call(m,'main',r,times,torch.tensor([[token]]),category='target_decode_calls',cache=r['main_cache'],request=r['id'],use_cache=True);r['main_cache']=result['cache'];r['last_logits']=result['logits'][0,-1].clone();r['last_hidden']=result['hidden'][:,-1:].clone()
 if s['depth']:refresh_draft(m,r,times,[token],previous,result['hidden'])
 r['output'].append(token);r['trace'].append({'kind':'ordinary','emitted':[token]});r['stats']['cycles']+=1;terminal(r,s)
def propose(m,r,s,times,g):
 rng_before=g.get_state();anchor=sampling.draw(sampling.probabilities(r['last_logits'],s['temperature']),g,s['temperature']);left=s['max_new']-len(r['output'])
 if anchor==codec.EOS or left==1:ordinary(m,r,s,times,g,anchor);return
 depth=min(s['depth'],left-1);position=r['main_cache']['ids'].shape[1];branch=r['mtp_cache'];hidden=r['last_hidden'];input_token=anchor;drafts=[];probs=[]
 for i in range(depth):
  result=timed_call(m,'mtp',r,times,torch.tensor([[input_token]]),hidden,positions=torch.tensor([[position+i]]),category='draft_proposal_calls',cache=branch,request=r['id'],use_cache=True);branch=result['cache'];hidden=result['hidden'];q=sampling.probabilities(result['logits'][0,-1],s['temperature']);token=sampling.draw(q,g,s['temperature']);drafts.append(token);probs.append(q);input_token=token
  if token==codec.EOS:break
 r['pending']={'anchor':anchor,'drafts':drafts,'q':torch.stack(probs),'proposal_cache':branch,'proposal_hidden':hidden,'rng_before':rng_before};r['phase']='verify';r['stats']['proposed']+=len(drafts)
def verify(m,r,s,times,g):
 pending=r['pending'];anchor=pending['anchor'];drafts=pending['drafts'];old_length=r['main_cache']['ids'].shape[1];previous=r['last_hidden'];result=timed_call(m,'main',r,times,torch.tensor([[anchor,*drafts]]),category='target_verify_calls',cache=r['main_cache'],request=r['id'],use_cache=True);accepted=[];extra=None;reason=None
 for i,token in enumerate(drafts):
  p=sampling.probabilities(result['logits'][0,i],s['temperature']);q=pending['q'][i]
  ok=token==int(p.argmax()) if s['temperature']==0 else sampling.acceptance(p,q,token,float(torch.rand((),generator=g)))
  if ok:
   accepted.append(token)
   if token==codec.EOS:reason='accepted_eos';break
  else:extra=int(p.argmax()) if s['temperature']==0 else sampling.draw(sampling.residual(p,q),g,s['temperature']);reason='rejected';break
 committed=[anchor,*accepted];left=s['max_new']-len(r['output'])
 if reason is None and len(committed)<left:extra=sampling.draw(sampling.probabilities(result['logits'][0,len(drafts)],s['temperature']),g,s['temperature']);reason='bonus'
 if reason is None:reason='budget'
 cut=old_length+len(committed);main_cache=cache.crop(m,result['cache'],cut);hidden=result['hidden'][:,:len(committed)];logits=result['logits'][0,len(committed)-1]
 if extra is not None:
  require(len(committed)<left,'Correction beyond budget');append=timed_call(m,'main',r,times,torch.tensor([[extra]]),category='target_decode_calls',cache=main_cache,request=r['id'],use_cache=True);main_cache=append['cache'];hidden=torch.cat([hidden,append['hidden']],1);logits=append['logits'][0,-1];committed.append(extra)
 r['main_cache']=main_cache;r['last_logits']=logits.clone();r['last_hidden']=hidden[:,-1:].clone();refresh_draft(m,r,times,committed,previous,hidden);r['output'].extend(committed);r['trace'].append({'kind':'speculative','anchor':anchor,'drafts':list(drafts),'accepted':len(accepted),'reason':reason,'emitted':committed});r['stats']['accepted']+=len(accepted);r['stats']['cycles']+=1;r['pending']=None;terminal(r,s)
def advance(m,state,times):
 s=state['settings'];r=state['states'][state['index']];g=torch.Generator();g.set_state(r['rng']);before=len(r['output'])
 if r['phase']=='verify':verify(m,r,s,times,g)
 elif s['depth']:propose(m,r,s,times,g)
 else:ordinary(m,r,s,times,g)
 r['rng']=g.get_state();state['operations']+=1;state['generated_tokens']+=len(r['output'])-before
 if r['phase']=='done':state['index']+=1
def compare_tensor(a,b,label):
 require(isinstance(a,torch.Tensor) and isinstance(b,torch.Tensor) and a.shape==b.shape and a.dtype==b.dtype and torch.isfinite(a).all().item(),label)
 try:torch.testing.assert_close(a,b,atol=2e-5,rtol=2e-4)
 except AssertionError as e:raise ValueError(label) from e
def compare_cache(a,b,label):
 require(a['kind']==b['kind'] and a['request']==b['request'],label)
 for key in ['ids','valid','docs','positions']:require(torch.equal(a[key],b[key]),label+'/'+key)
 for i,(ka,va) in enumerate(a['kv']):compare_tensor(ka,b['kv'][i][0],label+'/k');compare_tensor(va,b['kv'][i][1],label+'/v')
def validate_state(state,rows,m,s,training_id,data_id,replay=True):
 fields={'kind','source_sha256','codec_sha256','runtime','training_payload_sha256','model_sha256','dataset_sha256','settings','requests','states','index','operations','generated_tokens','payload_sha256'}
 require(isinstance(state,dict) and set(state)==fields and state['kind']=='generation148-v1','Generation fields');sampling.validate_settings(s);require(state['settings']==s and state['requests']==rows and state['training_payload_sha256']==training_id and state['dataset_sha256']==data_id and state['model_sha256']==cache.model_sha(m),'Generation identity/plan');require(isinstance(state['states'],list) and len(state['states'])==len(rows) and integer(state['index'],0,len(rows)) and integer(state['operations'],0,10**8) and integer(state['generated_tokens'],0,len(rows)*s['max_new']),'Generation counters');total=0;ops=0
 for i,(r,row) in enumerate(zip(state['states'],rows)):
  require(isinstance(r,dict) and set(r)==REQUEST_FIELDS and all(r[k]==v for k,v in row.items()),'Request identity');tokens=r['output'];require(isinstance(tokens,list) and len(tokens)<=s['max_new'] and all(integer(t,1,codec.VOCAB-1) for t in tokens) and codec.EOS not in tokens[:-1],'Generated token bounds');require(r['phase'] in ['ready','verify','done'] and ((i<state['index'])==(r['phase']=='done')),'Request phase/index');require((not tokens and r['phase']=='ready' and not r['trace'] and r['pending'] is None) if i>state['index'] else True,'Later request already started');checkpoint.validate_generator_state(r['rng']);require(set(r['stats'])==set(STAT_KEYS) and all(integer(v,0,10**8) for v in r['stats'].values()),'Request statistics');require(isinstance(r['trace'],list) and r['stats']['cycles']==len(r['trace']),'Cycle count');emitted=[];proposed=accepted=spec_cycles=0
  expected_stats={k:0 for k in STAT_KEYS};expected_stats['target_prefill_calls']=1;expected_stats['target_positions']=len(r['prefix'])
  if s['depth']:expected_stats['draft_prefill_calls']=1;expected_stats['draft_positions']=len(r['prefix'])-1
  for trace in r['trace']:
   require(isinstance(trace,dict) and trace.get('kind') in ['ordinary','speculative'] and isinstance(trace.get('emitted'),list) and trace['emitted'],'Trace entry');emitted.extend(trace['emitted'])
   if trace['kind']=='ordinary':
    require(set(trace)=={'kind','emitted'} and len(trace['emitted'])==1,'Ordinary trace');expected_stats['target_decode_calls']+=1;expected_stats['target_positions']+=1
   else:
    require(set(trace)=={'kind','anchor','drafts','accepted','reason','emitted'} and s['depth']>0 and integer(trace['accepted'],0,len(trace['drafts'])) and 1<=len(trace['drafts'])<=s['depth'] and trace['reason'] in ['accepted_eos','rejected','bonus','budget'],'Spec trace');require(trace['emitted'][:1+trace['accepted']]==[trace['anchor'],*trace['drafts'][:trace['accepted']]],'Accepted prefix');proposed+=len(trace['drafts']);accepted+=trace['accepted'];spec_cycles+=1;extra=len(trace['emitted'])-1-trace['accepted'];require(extra in [0,1],'Spec emitted count')
    require((trace['accepted']<len(trace['drafts']) and extra==1) if trace['reason']=='rejected' else (trace['accepted']==len(trace['drafts']) and extra==1) if trace['reason']=='bonus' else extra==0,'Spec result kind');require(trace['emitted'][-1]==codec.EOS if trace['reason']=='accepted_eos' else True,'Accepted EOS');expected_stats['target_verify_calls']+=1;expected_stats['target_decode_calls']+=extra;expected_stats['target_positions']+=1+len(trace['drafts'])+extra;expected_stats['draft_proposal_calls']+=len(trace['drafts']);expected_stats['draft_positions']+=len(trace['drafts'])
   expected_stats['cycles']+=1
   if s['depth']:
    consumed=len(trace['emitted'])-(trace['emitted'][-1]==codec.EOS)
    if consumed:expected_stats['draft_refresh_calls']+=1;expected_stats['draft_positions']+=consumed
  require(emitted==tokens and r['stats']['accepted']==accepted and r['stats']['target_verify_calls']==spec_cycles,'Trace output/counters');ops+=len(r['trace'])+spec_cycles+(1 if r['phase']=='verify' else 0);total+=len(tokens)
  done_reason='eos' if tokens and tokens[-1]==codec.EOS else 'budget' if len(tokens)==s['max_new'] else None;require(r['stop_reason']==done_reason and ((r['phase']=='done')==(done_reason is not None)),'Stop reason')
  cache.validate(m,r['main_cache'],'main',r['id'],1);sequence=r['prefix']+tokens;require(r['main_cache']['ids'].tolist()==[sequence],'Target cache prefix');require(isinstance(r['last_logits'],torch.Tensor) and r['last_logits'].shape==(codec.VOCAB,) and isinstance(r['last_hidden'],torch.Tensor) and r['last_hidden'].shape==(1,1,m.cfg.hidden),'Tail shape')
  full=None
  if replay:
   full=m.main(torch.tensor([sequence]),request=r['id'],use_cache=True);compare_cache(r['main_cache'],full['cache'],'Target cache replay');compare_tensor(r['last_logits'],full['logits'][0,-1],'Target tail logits');compare_tensor(r['last_hidden'],full['hidden'][:,-1:],'Target tail hidden')
  if s['depth']:
   cache.validate(m,r['mtp_cache'],'mtp',r['id'],1);consumed=sequence[1:-1] if sequence[-1]==codec.EOS else sequence[1:];require(r['mtp_cache']['ids'].tolist()==[consumed],'MTP committed prefix')
   if replay:
    dr=m.draft(torch.tensor([consumed]),full['hidden'][:,:len(consumed)],positions=torch.arange(1,len(consumed)+1)[None],request=r['id'],use_cache=True);compare_cache(r['mtp_cache'],dr['cache'],'MTP cache replay')
  else:require(r['mtp_cache'] is None and r['pending'] is None and r['phase']!='verify','Baseline has draft state')
  if r['phase']=='verify':
   p=r['pending'];require(isinstance(p,dict) and set(p)=={'anchor','drafts','q','proposal_cache','proposal_hidden','rng_before'},'Pending fields');require(integer(p['anchor'],1,codec.VOCAB-1) and p['anchor']!=codec.EOS and isinstance(p['drafts'],list) and 1<=len(p['drafts'])<=s['depth'] and all(integer(t,1,codec.VOCAB-1) for t in p['drafts']) and codec.EOS not in p['drafts'][:-1] and 1+len(p['drafts'])<=s['max_new']-len(tokens),'Pending token bounds');require(isinstance(p['q'],torch.Tensor) and p['q'].shape==(len(p['drafts']),codec.VOCAB) and p['q'].dtype==torch.float64 and torch.isfinite(p['q']).all().item() and torch.all(p['q']>=0).item() and torch.all(p['q'][:,0]==0).item() and torch.allclose(p['q'].sum(-1),torch.ones(len(p['drafts']),dtype=torch.float64),atol=1e-12,rtol=0),'Pending probabilities');checkpoint.validate_generator_state(p['rng_before']);cache.validate(m,p['proposal_cache'],'mtp',r['id'],1);proposed+=len(p['drafts']);expected_stats['draft_proposal_calls']+=len(p['drafts']);expected_stats['draft_positions']+=len(p['drafts'])
   if replay:
    candidate=copy.deepcopy(r);candidate['phase']='ready';candidate['pending']=None;g=torch.Generator();g.set_state(p['rng_before']);propose(m,candidate,s,{},g);cp=candidate['pending'];require(cp is not None and cp['anchor']==p['anchor'] and cp['drafts']==p['drafts'] and torch.equal(g.get_state(),r['rng']),'Pending RNG/proposals replay');compare_tensor(cp['q'],p['q'],'Pending q replay');compare_tensor(cp['proposal_hidden'],p['proposal_hidden'],'Pending hidden replay');compare_cache(cp['proposal_cache'],p['proposal_cache'],'Pending cache replay')
  else:require(r['pending'] is None,'Unexpected pending proposal')
  expected_stats['proposed']=proposed;expected_stats['accepted']=accepted;require(r['stats']==expected_stats,'Work statistics derived from trace')
 require(total==state['generated_tokens'] and ops==state['operations'],'Global work counters')
 return True
def samples(state):
 out=[]
 for r in state['states']:
  try:parsed=codec.parse(r['output'],r['mode']);parse={'valid':True,'answer':parsed['answer'],'certificate':parsed['certificate']}
  except (ValueError,UnicodeError) as e:parse={'valid':False,'error':str(e)}
  out.append({'id':r['id'],'question_id':r['question_id'],'world_id':r['world_id'],'task':r['task'],'mode':r['mode'],'output_ids':r['output'],'display':sampling.display(r['output']),'complete':r['phase']=='done','stop_reason':r['stop_reason'],'parse':parse,'stats':r['stats'],'trace':r['trace']})
 return out
def run(a):
 s={k:getattr(a,k) for k in ['split','limit','modes','max_new','depth','seed','temperature','threads']};sampling.validate_settings(s);torch.set_num_threads(a.threads);trained=checkpoint.load(a.checkpoint,'training148-v1');m=checkpoint.validate_training(trained).eval();public,data_id=public_rows(a.data,a.split);require(data_id==trained['dataset_sha256'],'Generation dataset differs');rows=requests(public,a.limit,a.modes);times={};start=time.perf_counter();validation_counters=None
 with torch.no_grad():
  if a.resume:
   loaded=checkpoint.load(a.resume,'generation148-v1');validate_state(loaded,rows,m,s,trained['payload_sha256'],data_id);state={k:v for k,v in loaded.items() if k!='payload_sha256'};validation_counters=dict(model.COUNTERS)
  else:state=initialize(m,rows,s,trained['payload_sha256'],data_id,times)
  require(a.stop_after_operations is None or integer(a.stop_after_operations,state['operations'],10**8),'Operation stop');require(a.pause_on_pending_after is None or integer(a.pause_on_pending_after,0,10**8),'Pending stop');out=new_dir(a.out);start_ops=state['operations']
  while state['index']<len(rows):
   if a.stop_after_operations is not None and state['operations']>=a.stop_after_operations:break
   advance(m,state,times)
   if a.pause_on_pending_after is not None and state['generated_tokens']>=a.pause_on_pending_after and any(r['phase']=='verify' for r in state['states']):break
  payload_id=checkpoint.save(out/'generation.pt',state)
 write_json(out/'samples.json',samples(state));write_json(out/'timings.json',{'elapsed_seconds':time.perf_counter()-start,'component_seconds':times,'scope':'Reference CPU component timings including cache validation; not TTFT or production speedup'});report={'completed':state['index']==len(rows),'requests':len(rows),'completed_requests':state['index'],'pending_requests':sum(r['phase']=='verify' for r in state['states']),'generated_tokens':state['generated_tokens'],'operations':state['operations'],'operations_this_invocation':state['operations']-start_ops,'settings':s,'model_sha256':state['model_sha256'],'training_payload_sha256':trained['payload_sha256'],'dataset_sha256':data_id,'payload_sha256':payload_id,'checkpoint_sha256':file_sha(out/'generation.pt'),'model_counters':model.COUNTERS,'validation_replay_counter_snapshot':validation_counters};write_json(out/'summary.json',report);print(report)
