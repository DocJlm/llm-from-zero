"""Immutable neural candidate archive, actual token ledger, replay and round recovery."""
from copy import deepcopy
import random,sys
from runtime import require,integer,digest
from online_common import online_identity,request_seed,envelope
import online_contracts as contract
import codec
DEFAULT={'version':'neural-search-v1','seed':144,'initial':4,'parents':1,'rounds':2,'verify_samples':2,'rank_votes':3,'aggregate':'min','early_stop':True,'selection':'paper_top4_always','mutation_modes':['PATCH','REWRITE'],'generation_tokens':512,'verifier_tokens':256,'refine_tokens':512,'token_budget':1000000}
class Exhausted(Exception):pass
def validate_config(config):
 require(type(config) is dict and set(config)==set(DEFAULT) and config['version']=='neural-search-v1','Online config schema')
 for key,low,high in [('seed',0,2**31),('initial',1,32),('parents',1,4),('rounds',0,10),('verify_samples',1,8),('rank_votes',1,9),('generation_tokens',1,4096),('verifier_tokens',1,4096),('refine_tokens',1,4096),('token_budget',1,10**9)]:require(integer(config[key],low,high),'Online config range: '+key)
 require(config['rank_votes']%2==1 and type(config['early_stop']) is bool,'Vote or early stop type');require(config['aggregate'] in ['min','mean','single'] and config['selection'] in ['paper_top4_always','blog_perfect_else_top4'],'Protocol choice')
 modes=config['mutation_modes'];require(type(modes) is list and bool(modes) and all(type(x) is str for x in modes) and len(modes)==len(set(modes)) and set(modes)<={'PATCH','REWRITE'},'Mutation modes');return deepcopy(config)
def _initial(problems,identity,config,provider):
 return {'version':'neural-search-state-v1','online_source_sha256':online_identity(),'data_identity':identity,'provider':deepcopy(provider.metadata),'config':deepcopy(config),'problems':deepcopy(problems),'phase':'initializing','round_completed':0,'pending':[],'requests':[],'input_tokens':0,'output_tokens':0,'spent_tokens':0,'transformer_input_tokens':0,'random_policy':'torch seeds per request ID; brackets per problem ID; deterministic tie seeds','tasks':[{'problem_id':p['id'],'archive':[],'rounds':[],'selected':None,'stop_reason':None,'bracket_initial':[],'tournament':[]} for p in problems]}
def execute(problems,identity,config,provider,state=None,stop_after_round=None):
 c=validate_config(config);s=deepcopy(state) if state is not None else _initial(problems,identity,c,provider)
 if stop_after_round is not None:require(integer(stop_after_round,0,c['rounds']-1),'Pause must be an interior round boundary')
 requests={row['request']['id']:row for row in s['requests']}
 def invoke(rid,role,inp):
  max_tokens=c['generation_tokens'] if role=='generate' else c['verifier_tokens'] if role=='verify' else c['refine_tokens'] if role in ['patch','rewrite'] else 2
  request={'id':rid,'role':role,'input':deepcopy(inp),'prefix_tokens':contract.prompt(role,inp),'seed':request_seed(c['seed'],rid),'max_tokens':max_tokens}
  if rid in requests:
   require(requests[rid]['request']==request,'Request ID reused with changed input');return deepcopy(requests[rid]['raw'])
  if s['spent_tokens']>=c['token_budget']:raise Exhausted()
  raw=provider.run(request);units=contract.check_raw(raw,request['prefix_tokens'],max_tokens,role);record={'request':request,'request_sha256':digest(request),'raw':deepcopy(raw),'raw_sha256':digest(raw),'usage':units};s['requests'].append(record);requests[rid]=record
  s['input_tokens']+=units['input_tokens'];s['output_tokens']+=units['output_tokens'];s['spent_tokens']+=units['input_tokens']+units['output_tokens'];s['transformer_input_tokens']+=units['transformer_input_tokens'];return raw
 def candidate(task,problem,cid,mode,parent=None,siblings=None):
  if parent is None:role='generate';inp={'problem':problem}
  else:
   role='patch' if mode=='PATCH' else 'rewrite';inp={'problem':problem,'candidate':contract.candidate_view(parent),'critique':parent['critique']['decoded'] if parent['critique']['decoded'] is not None else {'system_status':'unparsed_verifier','raw_tokens':parent['judge_raw_tokens'][parent['critique_index']]},'siblings':deepcopy(siblings)}
   if role=='patch':inp['allowed_edits']=contract.allowed_edits(parent['certificate'],parent['critique'])
  rid=cid+'/generate';raw=invoke(rid,role,inp)
  parsed=contract.parse_patch(raw,parent['certificate'],parent['critique'],problem) if role=='patch' else contract.parse_certificate(raw,problem)
  item={'id':cid,'parent':parent['id'] if parent else None,'mode':mode,'generation_request':rid,'raw_tokens':deepcopy(raw['tokens']),'certificate':parsed['certificate'],'status':parsed['status'],'parse_error':parsed['error'],'operation':parsed.get('operation'),'proof_signature':contract.proof_signature(parsed['certificate'],raw['tokens']),'verification_requests':[],'judge_raw_tokens':[]}
  judges=[]
  for k in range(c['verify_samples']):
   vid=cid+'/verify/'+str(k);vraw=invoke(vid,'verify',{'problem':problem,'candidate':contract.candidate_view(item)});judges.append(contract.parse_judge(vraw));item['verification_requests'].append(vid);item['judge_raw_tokens'].append(deepcopy(vraw['tokens']))
  item.update(contract.aggregate(judges,c['aggregate']));item['fitness']=item['judge_fitness'] if item['certificate'] is not None else 0.;item['all_perfect']=item['all_perfect'] and item['certificate'] is not None;item['summary']=contract.summary(item);task['archive'].append(item)
 def perfect(task):return {a['proof_signature'] for a in task['archive'] if a['all_perfect'] and a['fitness']==1}
 if state is None:
  for task,problem in zip(s['tasks'],problems):
   try:
    for i in range(c['initial']):candidate(task,problem,problem['id']+'/init/'+str(i),'INITIAL')
   except Exhausted:task['stop_reason']='token_budget'
  s['phase']='paused'
  if stop_after_round==0:return s
 for round_id in range(s['round_completed']+1,c['rounds']+1):
  for task,problem in zip(s['tasks'],problems):
   if task['stop_reason']:continue
   if c['early_stop'] and len(perfect(task))>=2:task['stop_reason']='two_distinct_perfect';continue
   snapshot=[deepcopy(a['summary']) for a in task['archive']];parents=[];seen=set()
   for item in sorted(task['archive'],key=lambda a:(-a['fitness'],a['id'])):
    if item['fitness']==1 or item['proof_signature'] in seen:continue
    seen.add(item['proof_signature']);parents.append(item)
    if len(parents)==c['parents']:break
   task['rounds'].append({'round':round_id,'parents':[a['id'] for a in parents],'frozen_summaries':snapshot,'snapshot_sha256':digest(snapshot)})
   if not parents:task['stop_reason']='no_mutable_parents';continue
   try:
    for parent in parents:
     siblings=[x for x in snapshot if x['id']!=parent['id']]
     for mode in c['mutation_modes']:candidate(task,problem,problem['id']+'/round/'+str(round_id)+'/'+str(len(task['archive']))+'/'+mode,mode,parent,siblings)
   except Exhausted:task['stop_reason']='token_budget'
  s['round_completed']=round_id
  if stop_after_round==round_id:s['phase']='paused';return s
 for task,problem in zip(s['tasks'],problems):
  archive=task['archive'];pool=sorted(archive,key=lambda a:(-a['fitness'],a['id']))
  if not pool:task['stop_reason']=task['stop_reason'] or 'empty_archive';continue
  if c['selection']=='blog_perfect_else_top4' and task['stop_reason']=='two_distinct_perfect':pool=[a for a in pool if a['all_perfect'] and a['fitness']==1]
  else:pool=pool[:4]
  random.Random(request_seed(c['seed'],problem['id']+'/bracket')).shuffle(pool);task['bracket_initial']=[a['id'] for a in pool];match=0
  try:
   while len(pool)>1:
    nxt=[]
    for i in range(0,len(pool),2):
     if i+1==len(pool):nxt.append(pool[i]);continue
     left,right=pool[i:i+2];votes=[];calls=[]
     for k in range(c['rank_votes']):
      shown_left,shown_right=(right,left) if k%2 else (left,right);rid=problem['id']+'/rank/'+str(match)+'/'+str(k);raw=invoke(rid,'rank',{'problem':problem,'left':contract.candidate_view(shown_left),'right':contract.candidate_view(shown_right)});label=raw['label']
      winner=shown_left['id'] if label==0 else shown_right['id'] if label==1 else random.Random(request_seed(c['seed'],rid+'/tie')).choice(sorted([left['id'],right['id']]))
      votes.append(winner);calls.append({'request':rid,'shown_left':shown_left['id'],'shown_right':shown_right['id'],'label':label,'resolved_vote':winner,'tie_break':label==2})
     winner=left if votes.count(left['id'])>len(votes)//2 else right;task['tournament'].append({'match':match,'left':left['id'],'right':right['id'],'calls':calls,'votes':votes,'winner':winner['id']});nxt.append(winner);match+=1
    pool=nxt
   task['selected']=pool[0]['id']
  except Exhausted:
   task['selected']=sorted(archive,key=lambda a:(-a['fitness'],a['id']))[0]['id'];task['stop_reason']='token_budget';task['selection_fallback']='highest_effective_fitness_due_to_budget'
  task['stop_reason']=task['stop_reason'] or 'round_budget'
 s['phase']='finished';return s
def validate_checkpoint(checkpoint,problems,identity,config,metadata=None):
 from online_roles import TranscriptRoles
 require(type(checkpoint) is dict and set(checkpoint)=={'payload','sha256'} and digest(checkpoint['payload'])==checkpoint['sha256'],'Online checkpoint digest');s=checkpoint['payload'];validate_config(config)
 require(s['version']=='neural-search-state-v1' and s['online_source_sha256']==online_identity() and s['data_identity']==identity and s['config']==config and s['problems']==problems,'Checkpoint source/data/config/problems changed')
 require(s['phase'] in ['paused','finished'] and s['pending']==[] and integer(s['round_completed'],0,config['rounds']),'Checkpoint phase')
 if metadata is not None:require(s['provider']==metadata,'Model dependency/runtime identity changed')
 provider=TranscriptRoles(s['provider'],s['requests']);rebuilt=execute(problems,identity,config,provider,stop_after_round=s['round_completed'] if s['phase']=='paused' else None);provider.finish();require(rebuilt==s,'Replayed state differs from saved state');return deepcopy(s)
def run(problems,identity,config,provider,checkpoint=None,stop_after_round=None):
 state=None
 if checkpoint is not None:
  state=validate_checkpoint(checkpoint,problems,identity,config,provider.metadata);require(state['phase']=='paused','Only round-boundary paused searches resume');require(stop_after_round is None or stop_after_round>state['round_completed'],'Resume must advance')
 return envelope(execute(problems,identity,config,provider,state,stop_after_round))
