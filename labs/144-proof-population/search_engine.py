"""Population search and round-boundary recovery; only public inputs and rule-role calls."""
from copy import deepcopy
import random,sys
from common import digest,lexical_units,source_identity,tuple_tree
import providers
from proposal import signature
DEFAULT={'protocol':'rules-v1','seed':144,'initial':4,'parents':1,'rounds':2,'verify_samples':2,'rank_votes':3,'aggregate':'min','early_stop':True,'selection':'paper_top4_always','mutation_modes':['PATCH','REWRITE'],'profiles':['endpoint','local'],'token_budget':1000000}
class Exhausted(Exception):pass
def validate_config(c):
 if type(c) is not dict or set(c)!=set(DEFAULT) or c['protocol']!='rules-v1':raise ValueError('Config schema')
 for k,low,high in [('seed',0,2**31),('initial',1,32),('parents',1,4),('rounds',0,10),('verify_samples',1,8),('rank_votes',1,9),('token_budget',1,10**9)]:
  if type(c[k]) is not int or not low<=c[k]<=high:raise ValueError('Config range: '+k)
 if c['rank_votes']%2!=1 or type(c['early_stop']) is not bool or c['aggregate'] not in ['min','mean','single'] or c['selection'] not in ['paper_top4_always','blog_perfect_else_top4']:raise ValueError('Config protocol choice')
 if type(c['profiles']) is not list or not c['profiles'] or any(x not in providers.PROFILES for x in c['profiles']):raise ValueError('Profiles')
 if type(c['mutation_modes']) is not list or not c['mutation_modes'] or len(c['mutation_modes'])!=len(set(c['mutation_modes'])) or any(x not in ['PATCH','REWRITE'] for x in c['mutation_modes']):raise ValueError('Mutation modes')
 return c
def envelope(state):return {'payload':state,'sha256':digest(state)}
def validate_checkpoint(checkpoint,problems,identity,config):
 if type(checkpoint) is not dict or set(checkpoint)!={'payload','sha256'} or digest(checkpoint['payload'])!=checkpoint['sha256']:raise ValueError('Checkpoint digest')
 s=checkpoint['payload'];validate_config(config)
 if type(s) is not dict or set(s)!={'version','source_sha256','data_identity','config','python','problem_ids','problem_hashes','phase','round_completed','requests','spent_units','pending','problems','rng_state'}:raise ValueError('Checkpoint schema')
 if s['version']!='search-v1' or s['source_sha256']!=source_identity() or s['data_identity']!=identity or s['config']!=config or s['python']!=list(sys.version_info[:3]):raise ValueError('Checkpoint environment mismatch')
 if s['problem_ids']!=[p['id'] for p in problems] or s['problem_hashes']!=[digest(p) for p in problems]:raise ValueError('Checkpoint statement mismatch')
 if s['phase'] not in ['paused','finished'] or type(s['round_completed']) is not int or not 0<=s['round_completed']<=config['rounds'] or s['pending']!=[]:raise ValueError('Checkpoint phase')
 ids=set();units=0;request_map={}
 for r in s['requests']:
  if r['id'] in ids or r['input_sha256']!=digest(r['input']) or r['output_sha256']!=digest(r['output']):raise ValueError('Request integrity')
  if r['units']!=lexical_units(r['input'])+lexical_units(r['output']):raise ValueError('Request accounting')
  ids.add(r['id']);units+=r['units'];request_map[r['id']]=r
 if units!=s['spent_units'] or len(s['problems'])!=len(problems):raise ValueError('Budget or problem count')
 for task,p in zip(s['problems'],problems):
  if task['problem_id']!=p['id']:raise ValueError('Problem order')
  cids=set()
  for a in task['archive']:
   if a['id'] in cids or a['proof_signature']!=signature(a['certificate']):raise ValueError('Candidate identity')
   if a['parent'] is not None and a['parent'] not in cids:raise ValueError('Parent not in preceding archive')
   cids.add(a['id'])
   if a['generation_request']!=a['id']+'/generate':raise ValueError('Generation request identity')
   if request_map[a['generation_request']]['input']['problem']!=p:raise ValueError('Generation statement changed')
   if request_map[a['generation_request']]['output']!=a['certificate']:raise ValueError('Generated content changed')
   if len(a['verification_requests'])!=config['verify_samples']:raise ValueError('Verification count changed')
   for k,rid in enumerate(a['verification_requests']):
    if rid!=a['id']+'/verify/'+str(k) or request_map[rid]['input']!={'problem':p,'certificate':a['certificate'],'profile':config['profiles'][k%len(config['profiles'])]}:raise ValueError('Verification input changed')
   samples=[request_map[x]['output'] for x in a['verification_requests']]
   if providers.aggregate(samples,config['aggregate'])!={k:a[k] for k in ['fitness','critique','all_perfect']}:raise ValueError('Aggregation changed')
   if request_map[a['summary_request']]['output']!=a['summary']:raise ValueError('Summary changed')
  for r in task['rounds']:
   if r['snapshot_sha256']!=digest(r['frozen_summaries']) or any(x not in cids for x in r['parents']):raise ValueError('Round snapshot changed')
  for match in task['tournament']:
   if match['left'] not in cids or match['right'] not in cids or len(match['votes'])!=config['rank_votes'] or any(x not in [match['left'],match['right']] for x in match['votes']):raise ValueError('Tournament contract')
   winner=match['left'] if match['votes'].count(match['left'])>len(match['votes'])//2 else match['right']
   if match['winner']!=winner:raise ValueError('Tournament result changed')
  if task['selected'] is not None and task['selected'] not in cids:raise ValueError('Selected candidate absent')
 test=random.Random();test.setstate(tuple_tree(s['rng_state']));return deepcopy(s)
def run(problems,identity,config,checkpoint=None,stop_after_round=None):
 c=validate_config(deepcopy(config));rng=random.Random(c['seed'])
 if checkpoint is not None:
  state=validate_checkpoint(checkpoint,problems,identity,c)
  if state['phase']!='paused':raise ValueError('Only paused round-boundary runs can resume')
  rng.setstate(tuple_tree(state['rng_state']))
 else:
  state={'version':'search-v1','source_sha256':source_identity(),'data_identity':identity,'config':c,'python':list(sys.version_info[:3]),'problem_ids':[p['id'] for p in problems],'problem_hashes':[digest(p) for p in problems],'phase':'initializing','round_completed':0,'requests':[],'spent_units':0,'pending':[],'problems':[{'problem_id':p['id'],'archive':[],'rounds':[],'stop_reason':None,'selected':None,'tournament':[]} for p in problems]}
 requests={x['id']:x for x in state['requests']}
 def invoke(rid,role,inp,fn):
  if rid in requests:
   if requests[rid]['input_sha256']!=digest(inp):raise ValueError('Request ID reused with different input')
   return deepcopy(requests[rid]['output'])
  if state['spent_units']>=c['token_budget']:raise Exhausted()
  out=fn();units=lexical_units(inp)+lexical_units(out);row={'id':rid,'role':role,'input':deepcopy(inp),'input_sha256':digest(inp),'output':deepcopy(out),'output_sha256':digest(out),'units':units};requests[rid]=row;state['requests'].append(row);state['spent_units']+=units;return out
 def candidate(task,p,cid,role,parent,context):
  rid=cid+'/generate';inp={'problem':p,'parent':None if parent is None else parent['certificate'],'critique':None if parent is None else parent['critique'],'sibling_summaries':context,'mode':role}
  cert=invoke(rid,'generate' if parent is None else 'refine',inp,lambda:providers.generate(p,rng) if parent is None else providers.refine(p,parent['certificate'],parent['critique'],context,role,rng))
  judges=[];vids=[]
  for k in range(c['verify_samples']):
   vid=cid+'/verify/'+str(k);profile=c['profiles'][k%len(c['profiles'])];j=invoke(vid,'verify',{'problem':p,'certificate':cert,'profile':profile},lambda:providers.verify_sample(p,cert,profile,vid,rng));judges.append(j);vids.append(vid)
  result=providers.aggregate(judges,c['aggregate']);sid=cid+'/summary';summary=invoke(sid,'summary',{'certificate':cert,'critique':result['critique']},lambda:providers.summarize(cert,result['critique']))
  entry={'id':cid,'certificate':cert,'proof_signature':signature(cert),'parent':None if parent is None else parent['id'],'mode':role,'generation_request':rid,'verification_requests':vids,'summary_request':sid,'summary':summary,**result};task['archive'].append(entry)
 def perfect(task):return {a['proof_signature'] for a in task['archive'] if a['all_perfect'] and a['fitness']==1}
 if checkpoint is None:
  for task,p in zip(state['problems'],problems):
   try:
    for i in range(c['initial']):candidate(task,p,p['id']+'/init/'+str(i),'INITIAL',None,[])
   except Exhausted:task['stop_reason']='budget'
  state['phase']='paused'
 for round_id in range(state['round_completed']+1,c['rounds']+1):
  for task,p in zip(state['problems'],problems):
   if task['stop_reason']:continue
   if c['early_stop'] and len(perfect(task))>=2:task['stop_reason']='two_distinct_perfect';continue
   snapshot=[{'id':a['id'],'summary':a['summary']} for a in task['archive']];parents=[];seen=set()
   for a in sorted(task['archive'],key=lambda x:(-x['fitness'],x['id'])):
    if a['fitness']==1 or a['proof_signature'] in seen:continue
    seen.add(a['proof_signature']);parents.append(deepcopy(a))
    if len(parents)==c['parents']:break
   task['rounds'].append({'round':round_id,'parents':[p['id'] for p in parents],'frozen_summaries':deepcopy(snapshot),'snapshot_sha256':digest(snapshot)})
   if not parents:task['stop_reason']='no_mutable_parents';continue
   try:
    for parent in parents:
     context=[x for x in snapshot if x['id']!=parent['id']]
     for mode in c['mutation_modes']:candidate(task,p,p['id']+'/round/'+str(round_id)+'/'+str(len(task['archive']))+'/'+mode,mode,parent,context)
   except Exhausted:task['stop_reason']='budget'
  state['round_completed']=round_id
  if stop_after_round is not None and round_id==stop_after_round and round_id<c['rounds']:
   state['phase']='paused';state['rng_state']=rng.getstate();return envelope(state)
 for task,p in zip(state['problems'],problems):
  archive=task['archive'];pool=sorted(archive,key=lambda a:(-a['fitness'],a['id']))
  if not pool:task['stop_reason']=task['stop_reason'] or 'empty_archive';continue
  if c['selection']=='blog_perfect_else_top4' and task['stop_reason']=='two_distinct_perfect':pool=[a for a in pool if a['all_perfect'] and a['fitness']==1]
  else:pool=pool[:4]
  # A deterministic stored bracket; no oracle sorting or silent changes after losing a match.
  rng.shuffle(pool);task['bracket_initial']=[x['id'] for x in pool];match=0
  try:
   while len(pool)>1:
    nxt=[]
    for i in range(0,len(pool),2):
     if i+1==len(pool):nxt.append(pool[i]);continue
     left,right=pool[i:i+2];votes=[]
     for k in range(c['rank_votes']):
      rid=p['id']+'/rank/'+str(match)+'/'+str(k);vote=invoke(rid,'rank',{'left':left,'right':right},lambda:providers.rank(left,right,rng))
      if vote not in [left['id'],right['id']]:raise ValueError('Invalid rank vote')
      votes.append(vote)
     winner=left if votes.count(left['id'])>len(votes)//2 else right;task['tournament'].append({'match':match,'left':left['id'],'right':right['id'],'votes':votes,'winner':winner['id']});match+=1;nxt.append(winner)
    pool=nxt
   task['selected']=pool[0]['id']
  except Exhausted:
   task['selected']=sorted(archive,key=lambda a:(-a['fitness'],a['id']))[0]['id'];task['stop_reason']='budget';task['selection_fallback']='highest_fitness_due_to_budget'
  task['stop_reason']=task['stop_reason'] or 'round_budget'
 state['phase']='finished';state['rng_state']=rng.getstate();return envelope(state)
