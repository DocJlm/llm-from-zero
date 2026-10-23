"""Pedagogical rule provider. Never imports kernel, dataset labels, or reference proofs."""
from copy import deepcopy
from math import isfinite
from common import digest
from proposal import materialize,construct,values,VARIANTS
PROFILES=['endpoint','local','length','keyword']
def generate(problem,rng):return materialize(problem,rng.choice(VARIANTS))
def verify_sample(problem,cert,profile,judge_id,rng):
 errors=[];score=1.0
 def error(code,reason,step=None):
  errors.append({'code':code,'reason':reason,'step':step})
 if profile=='length':
  if len(cert.get('style',''))<100:error('surface','This deliberately biased judge prefers verbose presentation')
 elif profile=='keyword':
  if 'Verified' not in cert.get('style',''):error('surface','This deliberately biased judge expects the keyword Verified')
 elif profile=='endpoint':
  try:
   if cert['problem_sha256']!=digest(problem):error('goal','Statement hash differs')
   byid={x['id']:x for x in cert['steps']};ends=cert['conclusions']
   if ends['kind']=='ring':equal=byid[ends['left']]['coefficients']==byid[ends['right']]['coefficients']
   else:equal=byid[ends['base']]['coefficients']==([] if problem['base']==0 else [[0,problem['base']]]) and byid[ends['step_left']]['coefficients']==byid[ends['step_right']]['coefficients']
   if not equal:error('equality','Claimed endpoint coefficient vectors differ')
  except (KeyError,TypeError):error('missing','Endpoint fields missing')
 elif profile=='local':
  try:
   i=rng.randrange(len(cert['steps']));step=cert['steps'][i];earlier={s['id'] for s in cert['steps'][:i]}
   if any(s not in earlier for s in step['inputs']):error('reference','Sampled step has unavailable dependency',i)
   if step['rule'] not in [step['expression'][0],'expand']:error('rule','Sampled rule mismatch',i)
   if step['coefficients']!=values(step['expression']):error('coefficient','Sampled step arithmetic disagrees',i)
  except (KeyError,TypeError,ValueError,IndexError):error('missing','Unable to inspect a sampled step')
 else:raise ValueError('unknown judge profile')
 if errors:score=0.25 if profile in ['endpoint','local'] else 0.75
 return {'judge_id':judge_id,'profile':profile,'score':score,'verdict':'no_errors' if not errors else 'has_errors','errors':errors}
def validate_judgment(j):
 if type(j) is not dict or set(j)!={'judge_id','profile','score','verdict','errors'}:raise ValueError('Judgment schema')
 if type(j['judge_id']) is not str or not j['judge_id'] or j['profile'] not in PROFILES:raise ValueError('Judgment identity')
 score=j['score']
 if type(score) not in [int,float] or not isfinite(score) or not 0<=score<=1:raise ValueError('Score must be finite and in [0,1]')
 if j['verdict'] not in ['no_errors','minor_gaps','has_errors','fundamentally_wrong'] or type(j['errors']) is not list:raise ValueError('Verdict schema')
 if (j['verdict']=='no_errors')!= (not j['errors']) or (score==1)!=(j['verdict']=='no_errors'):raise ValueError('Contradictory score/critique')
 for e in j['errors']:
  if type(e) is not dict or set(e)!={'code','reason','step'} or type(e['reason']) is not str or not e['reason'] or type(e['code']) is not str or not (e['step'] is None or type(e['step']) is int and e['step']>=0):raise ValueError('Critique schema')
 return j
def aggregate(judgments,mode):
 if not judgments:raise ValueError('Empty judgments')
 for j in judgments:validate_judgment(j)
 if len({j['judge_id'] for j in judgments})!=len(judgments):raise ValueError('Duplicate judge IDs')
 if mode not in ['min','mean','single']:raise ValueError('Unknown aggregation')
 chosen=min(range(len(judgments)),key=lambda i:judgments[i]['score']) if mode!='single' else 0
 score=min(x['score'] for x in judgments) if mode=='min' else sum(x['score'] for x in judgments)/len(judgments) if mode=='mean' else judgments[0]['score']
 return {'fitness':score,'critique':deepcopy(judgments[chosen]),'all_perfect':all(x['verdict']=='no_errors' for x in judgments)}
def refine(problem,parent,critique,summaries,mode,rng):
 cert=deepcopy(parent)
 if mode=='REWRITE':
  cert=construct(problem,expanded=not any(s['rule']=='expand' for s in cert['steps']))
  if rng.randrange(3)==0:cert=materialize(problem,rng.choice(['wrong_coefficient','wrong_reference','wrong_rule']))
 elif mode=='PATCH':
  fresh=construct(problem,expanded=bool(cert['steps'] and cert['steps'][0]['rule']=='expand'))
  if critique['errors']:
   e=critique['errors'][0];i=e['step']
   if e['code']=='goal':cert['problem_sha256']=fresh['problem_sha256']
   elif e['code']=='missing':cert['conclusions']=fresh['conclusions']
   elif type(i) is int and i<len(cert['steps']) and i<len(fresh['steps']):cert['steps'][i]=fresh['steps'][i]
  cert['style']='PATCH using '+str(len(summaries))+' frozen sibling summaries'
 else:raise ValueError('Unknown mutation')
 return cert
def summarize(cert,critique):return {'approach':'direct expansion' if cert['steps'] and cert['steps'][0]['rule']=='expand' else 'stepwise arithmetic','issue':critique['errors'][0]['code'] if critique['errors'] else 'judge found none'}
def rank(left,right,rng):
 # This comparison intentionally has a style preference and sees no oracle labels.
 a=left['fitness']+min(len(left['certificate']['style']),1000)/10000
 b=right['fitness']+min(len(right['certificate']['style']),1000)/10000
 if a==b:return rng.choice([left['id'],right['id']])
 return left['id'] if a>b else right['id']
