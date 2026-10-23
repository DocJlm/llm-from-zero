"""Structural contracts only. No arithmetic checker, references or proposal generator."""
from copy import deepcopy
import math
from runtime import require,integer,digest
import codec
SCORES={'no_errors':1.,'minor_gaps':.75,'has_errors':.25,'fundamentally_wrong':0.}
def parse_certificate(raw,problem):
 try:
  certificate=codec.decode_response(raw['tokens'],'G')
  require(set(certificate)=={'schema','problem_sha256','steps','conclusions','style'} and certificate['schema']=='certificate-v1','Certificate fields')
  require(certificate['problem_sha256']==digest(problem),'Changed statement binding');require(type(certificate['steps']) is list and 1<=len(certificate['steps'])<=256 and type(certificate['conclusions']) is dict and type(certificate['style']) is str,'Certificate container schema')
  for step in certificate['steps']:require(type(step) is dict and set(step)=={'id','rule','inputs','expression','coefficients'},'Step fields')
  return {'certificate':certificate,'status':'parsed','error':None}
 except (ValueError,UnicodeError,TypeError,KeyError,RecursionError,OverflowError) as e:return {'certificate':None,'status':'rejected','error':str(e)}
def parse_judge(raw):
 try:
  result=codec.decode_response(raw['tokens'],'V');return {'decoded':result,'score':SCORES[result['verdict']],'status':'parsed','error':None}
 except (ValueError,UnicodeError,TypeError,KeyError,RecursionError,OverflowError) as e:return {'decoded':None,'score':0.,'status':'rejected','error':str(e)}
def aggregate(judges,mode):
 require(judges and mode in ['min','mean','single'],'Invalid judge aggregation');chosen=0 if mode=='single' else min(range(len(judges)),key=lambda i:judges[i]['score'])
 scores=[j['score'] for j in judges];value=scores[0] if mode=='single' else min(scores) if mode=='min' else sum(scores)/len(scores)
 return {'judge_fitness':value,'critique_index':chosen,'critique':deepcopy(judges[chosen]),'all_perfect':all(j['status']=='parsed' and j['decoded']['verdict']=='no_errors' for j in judges)}
def allowed_edits(parent,critique):
 if parent is None or critique['decoded'] is None:return []
 result=[]
 for error in critique['decoded']['errors']:
  code=error['code'];i=error['step'];field={'coefficient':'coefficients','reference':'inputs','rule':'rule'}.get(code)
  if field and integer(i,0,len(parent['steps'])-1):result.append({'field':field,'step':i})
  elif code=='missing':result.append({'field':'conclusions','step':None})
  elif code=='goal':result.append({'field':'problem_sha256','step':None})
 return sorted({str(x):x for x in result}.values(),key=lambda x:(x['field'],-1 if x['step'] is None else x['step']))
def patch(parent,operation,critique,problem):
 """Apply one authorized edit transactionally; acceptance is not a proof judgment."""
 require(parent is not None and type(operation) is dict and set(operation)=={'field','step','value'},'PATCH operation schema')
 require(type(operation['field']) is str and (operation['step'] is None or integer(operation['step'],0,255)),'PATCH field/location types')
 require({'field':operation['field'],'step':operation['step']} in allowed_edits(parent,critique),'PATCH field/location not authorized by critique')
 field=operation['field'];value=operation['value'];i=operation['step']
 if field=='coefficients':require(type(value) is list and len(value)<=9 and all(type(pair) is list and len(pair)==2 and integer(pair[0],0,8) and type(pair[1]) is int and abs(pair[1])<=10**12 for pair in value),'Coefficient edit schema')
 elif field=='inputs':require(type(value) is list and len(value)<=2 and all(type(x) is str for x in value),'Input edit schema')
 elif field=='rule':require(value in ['int','var','add','mul','neg','shift','at','expand'],'Rule edit schema')
 elif field=='conclusions':require(type(value) is dict and value.get('kind')==problem['kind'],'Conclusion edit schema')
 elif field=='problem_sha256':require(value==digest(problem),'Cannot change original problem binding')
 out=deepcopy(parent)
 if i is None:out[field]=deepcopy(value)
 else:out['steps'][i][field]=deepcopy(value)
 require(out['problem_sha256']==digest(problem),'PATCH did not preserve original statement');return out
def parse_patch(raw,parent,critique,problem):
 try:
  operation=codec.decode_response(raw['tokens'],'F');cert=patch(parent,operation,critique,problem);return {'certificate':cert,'operation':operation,'status':'applied','error':None}
 except (ValueError,UnicodeError,TypeError,KeyError,IndexError,RecursionError,OverflowError) as e:return {'certificate':None,'operation':None,'status':'rejected','error':str(e)}
def candidate_view(candidate):
 return candidate['certificate'] if candidate['certificate'] is not None else {'unparsed_token_ids':candidate['raw_tokens'],'system_status':candidate['status']}
def summary(candidate):
 cert=candidate['certificate'];return {'id':candidate['id'],'proof_signature':candidate['proof_signature'],'parsed':cert is not None,'steps':len(cert['steps']) if cert else None,'judge_fitness':candidate['judge_fitness'],'critique_status':candidate['critique']['status'],'judge_verdict':candidate['critique']['decoded']['verdict'] if candidate['critique']['decoded'] else None,'origin':'deterministic structural summary, no model call or exact truth'}
def proof_signature(certificate,raw_tokens):
 # Structural canonicalization only. Invalid graphs retain raw identity.
 if certificate is None:return digest({'unparsed':raw_tokens})
 try:
  byid={x['id']:x for x in certificate['steps']};memo={};visiting=set()
  require(len(byid)==len(certificate['steps']),'Duplicate step IDs')
  def visit(sid):
   if sid in memo:return memo[sid]
   require(sid not in visiting and sid in byid,'Invalid graph');visiting.add(sid);s=byid[sid];out=[s['rule'],s['expression'],s['coefficients'],[visit(x) for x in s['inputs']]];visiting.remove(sid);memo[sid]=out;return out
  return digest({'problem':certificate['problem_sha256'],'conclusions':{k:v if k=='kind' else visit(v) for k,v in certificate['conclusions'].items()}})
 except (ValueError,TypeError,KeyError,RecursionError):return digest({k:v for k,v in certificate.items() if k!='style'})
def prompt(role,inp):
 if role=='generate':return codec.prompt('G',inp['problem'])
 if role=='verify':return codec.prompt('V',inp['problem'],inp['candidate'])
 if role=='rewrite':return codec.prompt('F',inp['problem'],inp['candidate'],inp['critique'],'REWRITE',inp['siblings'])
 if role=='patch':return [codec.BOS]+codec.encode({'task':'PATCH','problem':inp['problem'],'candidate':inp['candidate'],'critique':inp['critique'],'allowed_edits':inp['allowed_edits'],'siblings':inp['siblings']})+[codec.ANSWER]
 if role=='rank':
  # Balance both candidates within the real context; full input stays in the ledger.
  def clip(tokens,n):return tokens if len(tokens)<=n else tokens[:(n+1)//2]+tokens[-(n//2):]
  head=[codec.BOS]+codec.encode_text('RANK problem:')+clip(codec.encode(inp['problem']),40);lm=codec.encode_text('\nLEFT:');rm=codec.encode_text('\nRIGHT:');tail=codec.encode_text('\n0=left;1=right;2=tie')+[codec.ANSWER]
  room=256-len(head)-len(lm)-len(rm)-len(tail);left=clip(codec.encode(inp['left']),room//2);right=clip(codec.encode(inp['right']),room-room//2)
  return head+lm+left+rm+right+tail
 raise ValueError('Unknown model role')
def check_raw(raw,prefix,max_tokens,role):
 require(raw['tokenizer_sha256']==codec.IDENTITY,'Tokenizer changed')
 if role=='rank':
  require(set(raw)=={'kind','label_logprobs','label_probabilities','label','input_tokens','output_tokens','transformer_input_tokens','tokenizer_sha256'},'Rank record fields')
  require(raw['kind']=='three_label_sequence_likelihood' and len(raw['label_logprobs'])==len(raw['label_probabilities'])==3 and integer(raw['label'],0,2),'Rank labels')
  scores=raw['label_logprobs'];require(all(type(x) in [float,int] and math.isfinite(x) and x<=0 for x in scores),'Rank likelihoods');m=max(scores);exps=[math.exp(x-m) for x in scores];expected=[x/sum(exps) for x in exps]
  require(all(type(x) is float and math.isfinite(x) and abs(x-y)<1e-6 for x,y in zip(raw['label_probabilities'],expected)),'Rank probabilities');require(raw['label']==max(range(3),key=lambda i:scores[i]),'Rank winner inconsistent')
  units={'input_tokens':len(prefix)*3,'output_tokens':6,'transformer_input_tokens':3*(min(256,len(prefix))+min(256,len(prefix)+1))}
 else:
  require(set(raw)=={'tokens','old_logprobs','input_tokens','output_tokens','transformer_input_tokens','terminated','tokenizer_sha256','context_policy'},'Generated record fields');tokens=raw['tokens'];require(type(tokens) is list and 1<=len(tokens)<=max_tokens,'Generated token length')
  require(all(type(t) is int and (t==codec.EOS or codec.OFFSET<=t<codec.VOCAB) for t in tokens) and codec.EOS not in tokens[:-1],'Invalid generation token');require(type(raw['terminated']) is bool and raw['terminated']==(tokens[-1]==codec.EOS),'EOS mismatch')
  require(len(raw['old_logprobs'])==len(tokens) and all(type(x) in [float,int] and math.isfinite(x) and x<=0 for x in raw['old_logprobs']),'Generated log-probabilities')
  require(raw['context_policy']=='last256tokens; full output retained','Unknown context policy')
  units={'input_tokens':len(prefix),'output_tokens':len(tokens),'transformer_input_tokens':sum(min(256,len(prefix)+i) for i in range(len(tokens)))}
 require(all(type(raw[k]) is int and raw[k]==v for k,v in units.items()),'Actual tokenizer accounting mismatch')
 return units
