import argparse
from pathlib import Path
from common import read,write,new_output
from public_data import load_public
from search_engine import validate_checkpoint
from kernel import verify
p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--run',required=True);p.add_argument('--out',required=True);a=p.parse_args()
checkpoint=read(Path(a.run)/'checkpoint.json');problems,meta,identity=load_public(a.data);byid={p['id']:p for p in problems};ids=checkpoint['payload']['problem_ids'];s=validate_checkpoint(checkpoint,[byid[i] for i in ids],identity,checkpoint['payload']['config'])
if s['phase']!='finished':raise ValueError('Only completed search can be evaluated')
rows=[];fp=fn=invalid=valid=accepted=0
for task in s['problems']:
 results={}
 for candidate in task['archive']:
  result=verify(byid[task['problem_id']],candidate['certificate']);results[candidate['id']]=result;gold=result['accepted'];pred=candidate['fitness']==1
  valid+=gold;invalid+=not gold;accepted+=pred;fp+=pred and not gold;fn+=gold and not pred
 rows.append({'problem_id':task['problem_id'],'candidate_truth':results,'pool_has_valid_proof':any(x['accepted'] for x in results.values()),'selected':task['selected'],'selected_valid':results[task['selected']]['accepted'] if task['selected'] else False})
result={'passed':True,'mode':'rules','scope':'Exact toy certificate validity, not natural-language mathematical proof quality','problem_results':rows,'problems':len(rows),'selected_valid':sum(x['selected_valid'] for x in rows),'pool_with_valid_proof':sum(x['pool_has_valid_proof'] for x in rows),'candidates':valid+invalid,'valid_candidates':valid,'invalid_candidates':invalid,'judge_accepted':accepted,'false_accept':fp,'false_reject':fn,'joint_false_accept_share':fp/(valid+invalid) if valid+invalid else None,'false_positive_rate':fp/invalid if invalid else None,'false_discovery_rate':fp/accepted if accepted else None,'no_neural_model_executed':True}
out=new_output(a.out);write(out/'results.json',result);print({k:v for k,v in result.items() if k!='problem_results'})
