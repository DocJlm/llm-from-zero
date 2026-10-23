"""Standard-library replay; evaluate all requested outputs, including malformed ones."""
import collections,re
from common import require,digest,integer
from oracle import solve
import codec
def verify_certificate(prompt,text):
 if not isinstance(text,str):return False
 def parse(s):
  rows=[]
  for item in s.split(';'):
   m=re.fullmatch(r'\s*([a-z][a-z0-9]*)\s*=\s*(-?\d+|[a-z]+|\?)\s*',item)
   if not m:return None
   key,value=m.groups();rows.append((key,int(value) if re.fullmatch(r'-?\d+',value) else value))
  return rows
 return parse(text)==parse(solve(prompt)['certificate'])
def score(payload,public,answers,allow_fixture=False):
 require(payload.get('complete') is True,'Incomplete runs are not scored as complete');require((payload.get('kind')=='generated146-v1' and payload.get('origin')=='actual_model_sampling') or (allow_fixture and payload.get('kind')=='fixture146-v1' and payload.get('origin')=='controlled_protocol_fixture'),'Output provenance');settings=payload['settings'];require(settings['modes'] in ['both','fast','trace'] and integer(settings['limit'],1) and integer(settings['max_new'],1),'Selection');selected=[r for r in public if r['split']==settings['split']][:settings['limit']];modes=['fast','trace'] if settings['modes']=='both' else [settings['modes']];expected=[(r,m) for r in selected for m in modes];require(len(payload['rows'])==len(expected)>0,'All requested rows required');answer_map={r['id']:r for r in answers};results=[];errors=collections.Counter()
 for sample,(row,mode) in zip(payload['rows'],expected):
  require(sample['id']==row['id'] and sample['request_id']==row['id']+'/'+mode and sample['mode']==mode and sample['prompt_sha256']==digest(row['prompt']),'Output request identity');tokens=sample['tokens'];require(isinstance(tokens,list) and 1<=len(tokens)<=settings['max_new'] and all(integer(t,0,codec.VOCAB-1) for t in tokens),'Frozen tokens');trusted=codec.trusted_prefix(mode,settings['prefill']);require(sample['trusted_prefix']==trusted,'Untrusted injected prefill');require(codec.EOS not in tokens[:-1] and sample['termination']==('eos' if tokens[-1]==codec.EOS else 'length') and (tokens[-1]==codec.EOS or len(tokens)==settings['max_new']),'Termination');parsed=codec.parse(tokens,mode,trusted);truth=solve(row['prompt']);require({k:answer_map[row['id']][k] for k in ['answer','certificate']}==truth,'Answer/oracle mismatch');correct=parsed['parseable'] and parsed['answer']==truth['answer'];cert=None if mode=='fast' else (parsed['parseable'] and verify_certificate(row['prompt'],parsed['certificate']));reason=parsed.get('error') or ('correct' if correct else 'wrong_answer');errors[reason]+=1;results.append({'id':row['id'],'request_id':sample['request_id'],'mode':mode,'task':row['task'],'parseable':parsed['parseable'],'correct':correct,'certificate_valid':cert,'unknown_task':row['task']=='unknown','answer_is_NA':parsed.get('answer')=='NA','output_tokens':len(tokens),'termination':sample['termination'],'reason':reason})
 summaries={}
 for mode in modes:
  rs=[r for r in results if r['mode']==mode];unknown=[r for r in rs if r['unknown_task']];summaries[mode]={'requests':len(rs),'parseable':sum(r['parseable'] for r in rs),'correct':sum(r['correct'] for r in rs),'accuracy':sum(r['correct'] for r in rs)/len(rs),'parse_rate':sum(r['parseable'] for r in rs)/len(rs),'certificate_valid':None if mode=='fast' else sum(bool(r['certificate_valid']) for r in rs),'certificate_rate':None if mode=='fast' else sum(bool(r['certificate_valid']) for r in rs)/len(rs),'unknown_requests':len(unknown),'unknown_correct':sum(r['correct'] for r in unknown),'unknown_accuracy':sum(r['correct'] for r in unknown)/len(unknown) if unknown else None,'output_tokens':sum(r['output_tokens'] for r in rs),'length_terminations':sum(r['termination']=='length' for r in rs)}
 paired=None
 if len(modes)==2:paired={'questions':len(selected),'accuracy_difference_trace_minus_fast':sum(int(results[2*i+1]['correct'])-int(results[2*i]['correct']) for i in range(len(selected)))/len(selected),'denominator':'all paired questions, never only parseable intersection'}
 return {'passed_replay':True,'origin':payload['origin'],'total_requests':len(results),'correct':sum(r['correct'] for r in results),'parseable':sum(r['parseable'] for r in results),'by_mode':summaries,'paired':paired,'errors':dict(errors),'rows':results,'model_calls':0}
