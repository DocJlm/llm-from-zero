"""Read-only independent scoring from public DSL and frozen labels.
Never samples again and never trusts the generation file's cached parse result.
"""
from collections import defaultdict
import codec,oracle
from dataset import public_rows,requests
from common import require,load_rows,read_json,write_json,new_dir,file_sha
def evaluate(data,sample_path,split,limit,modes):
 public,data_id=public_rows(data,split);wanted=requests(public,limit,modes);gold,_=load_rows(data,'answers.jsonl');gold={r['id']:r for r in gold};problems={r['id']:r for r in public};raw=read_json(sample_path);require(isinstance(raw,list),'Samples list');provided={}
 for r in raw:require(isinstance(r,dict) and type(r.get('id')) is str and r['id'] not in provided,'Duplicate/invalid output ID');provided[r['id']]=r
 require(set(provided)<={r['id'] for r in wanted},'Unknown output ID');scores=[]
 for request in wanted:
  q=problems[request['question_id']];answer=oracle.solve(q['dsl'],q['query']);require(all(answer[k]==gold[q['id']][k] for k in ['answer','certificates','prefix_events']),'Independent oracle/frozen label disagreement');r=provided.get(request['id']);parsed=None;error=None
  if r is None:error='missing_output'
  elif not r.get('complete'):error='incomplete_output'
  else:
   require(all(r.get(k)==request[k] for k in ['question_id','world_id','task','mode']),'Output metadata changed')
   try:parsed=codec.parse(r.get('output_ids'),r['mode'])
   except (ValueError,UnicodeError,TypeError) as e:error=str(e)
  ac=parsed is not None and parsed['answer']==answer['answer'];cc=None if request['mode']=='direct' else parsed is not None and parsed['certificate']==answer['certificates'][request['mode']]
  scores.append({'id':request['id'],'world_id':request['world_id'],'task':request['task'],'mode':request['mode'],'parseable':parsed is not None,'answer_correct':ac,'certificate_correct':cc,'joint_correct':ac and cc is not False,'error':error,'expected_answer':answer['answer'],'actual_answer':None if parsed is None else parsed['answer']})
 def aggregate(items):
  certs=[r for r in items if r['certificate_correct'] is not None];n=len(items);return {'requests':n,'parseable':sum(r['parseable'] for r in items),'answer_correct':sum(r['answer_correct'] for r in items),'joint_correct':sum(r['joint_correct'] for r in items),'certificate_requests':len(certs),'certificate_correct':sum(r['certificate_correct'] for r in certs),'answer_accuracy':sum(r['answer_correct'] for r in items)/n if n else None}
 return {'passed_scoring_execution':True,'dataset_sha256':data_id,'samples_sha256':file_sha(sample_path),'split':split,'limit_questions':limit,'modes':modes,'overall':aggregate(scores),'by_task':{t:aggregate([r for r in scores if r['task']==t]) for t in sorted({r['task'] for r in scores})},'by_mode':{t:aggregate([r for r in scores if r['mode']==t]) for t in sorted({r['mode'] for r in scores})},'worlds':len({r['world_id'] for r in scores}),'missing_outputs':sum(r['id'] not in provided for r in scores),'incomplete_outputs':sum(not r.get('complete',False) for r in provided.values()),'scores':scores,'scope':'All requested rows remain in denominator; descriptive small-run results, no generalization or significance claim'}
def run(a):
 out=new_dir(a.out);result=evaluate(a.data,a.samples,a.split,a.limit,a.modes);write_json(out/'scores.json',result);print({k:result[k] for k in ['overall','worlds','missing_outputs','incomplete_outputs']})
