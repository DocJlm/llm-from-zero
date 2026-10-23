"""Independent exact truth after validating the complete replayable history."""
import argparse
from pathlib import Path
from runtime import require,read,write,new_output
from public_data import load_public
from online_engine import validate_checkpoint
from kernel import verify
def main():
 p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--run',required=True);p.add_argument('--out',required=True);a=p.parse_args();require(not Path(a.out).exists(),'Output exists');saved=read(Path(a.run)/'checkpoint.json');problems,_,identity=load_public(a.data);byid={p['id']:p for p in problems};chosen=[byid[p['id']] for p in saved['payload']['problems']];s=validate_checkpoint(saved,chosen,identity,saved['payload']['config']);require(s['phase']=='finished','Only complete search can be evaluated');rows=[];valid=invalid=accepted=fp=fn=0;repair=[]
 raw_accepted=raw_false_accept=0
 for task,problem in zip(s['tasks'],chosen):
  truth={a['id']:verify(problem,a['certificate'] or {}) for a in task['archive']}
  for candidate in task['archive']:
   gold=truth[candidate['id']]['accepted'];pred=candidate['fitness']==1;valid+=gold;invalid+=not gold;accepted+=pred;fp+=pred and not gold;fn+=gold and not pred;raw_accepted+=candidate['judge_fitness']==1;raw_false_accept+=(candidate['judge_fitness']==1 and not gold)
   if candidate['parent'] is not None:repair.append({'candidate':candidate['id'],'mode':candidate['mode'],'parent_valid':truth[candidate['parent']]['accepted'],'child_valid':gold,'new_error':truth[candidate['parent']]['accepted'] and not gold,'contract_status':candidate['status']})
  pool=any(r['accepted'] for r in truth.values());selected=truth[task['selected']]['accepted'] if task['selected'] else False;rows.append({'problem_id':problem['id'],'candidate_truth':truth,'pool_has_valid':pool,'selected':task['selected'],'selected_valid':selected,'valid_in_pool_but_not_selected':pool and not selected})
 valid_parents=sum(r['parent_valid'] for r in repair);new_errors=sum(r['new_error'] for r in repair)
 result={'passed':True,'mode':'neural','problems':len(rows),'selected_valid':sum(r['selected_valid'] for r in rows),'pool_with_valid':sum(r['pool_has_valid'] for r in rows),'valid_in_pool_but_not_selected':sum(r['valid_in_pool_but_not_selected'] for r in rows),'valid_candidates':valid,'invalid_candidates':invalid,'judge_accepted_before_structural_gate':raw_accepted,'false_accept_before_structural_gate':raw_false_accept,'judge_accepted_after_structural_gate':accepted,'false_accept':fp,'false_reject':fn,'joint_false_accept_share':fp/(valid+invalid) if valid+invalid else None,'false_positive_rate':fp/invalid if invalid else None,'false_discovery_rate':fp/accepted if accepted else None,'repair_attempts':len(repair),'repair_parents_valid':valid_parents,'repair_new_errors':new_errors,'new_error_rate_among_valid_parents':new_errors/valid_parents if valid_parents else None,'new_error_share_of_all_repairs':new_errors/len(repair) if repair else None,'repairs':repair,'results':rows,'scope':'Exact validity of generated toy certificates; not natural-language or MiniMax performance'};out=new_output(a.out);write(out/'results.json',result);print({k:v for k,v in result.items() if k not in ['repairs','results']})
if __name__=='__main__':main()
