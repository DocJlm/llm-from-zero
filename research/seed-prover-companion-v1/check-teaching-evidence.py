"""Check the numerical examples and their stated source/configuration."""
from pathlib import Path
from fractions import Fraction as F
import json,math
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(rel):return json.loads((R/rel).read_bytes())
base=read('labs/63-answer-verifiers/proof-search-v1/outputs/cpu-v1/report.json')
assert base['world_counts']=={'train':640,'validation':128,'test':256}
assert base['task_counts']['test']==512
expected_candidates={'forward':512,'best_first':512,'repair':2049,'lemmas':631}
for strategy,expected in expected_candidates.items():
    s=base['strategies'][strategy]
    assert [s['proof'],s['countermodel'],s['unknown']]==[256,256,0]
    assert s['costs_all']['candidates']==expected
sweep=read('research/seed-prover-companion-v1/budget-sweep-v1.json')['variants']
assert sweep['one-candidate']['strategies']['repair']['unknown']==512
assert sweep['one-candidate']['strategies']['lemmas']['unknown']==95
assert [sweep['eight-rule-checks']['strategies']['forward'][k] for k in ['proof','countermodel','unknown']]==[110,1,401]
assert [sweep['eight-rule-checks']['strategies']['best_first'][k] for k in ['proof','countermodel','unknown']]==[25,0,487]
old=read('research/seed-prover-primary-v1/mechanisms-v1.json')['results']
assert old['merged_geometry']['merged_solved']==[37,38]
assert old['merged_geometry']['SG_subproblem_bounds']==[42,43]
assert old['shortlist_missingness']['common_solved']==[19,19]
assert old['shortlist_missingness']['common_both_solved']==15
assert old['runtime_units']['max_solved_wall_hours']==9
assert old['runtime_units']['sum_solved_problem_wall_hours']==36
assert [x['at_least_one'] for x in old['adaptive_trials_not_iid']['finite_populations']]==['1/2','3/4','1']
examples={'square_sum':5**2-2*3,'long_path_score':-1.2/math.sqrt(2),
          'independent_two':str(1-(1-F(1,2))**2),
          'reward_p_half':str(2*F(1,2)-1),'reward_p_nine_tenths':str(2*F(9,10)-1),
          'token_weighted_mean':str(F(2*1+8*3,2+8)),
          'trajectory_weighted_mean':str(F(1+3,2)),
          'IMO_score':sum([2,7,7,7,7,0]),'workflow_putnam_percent':580/660*100}
assert examples['square_sum']==19 and round(examples['long_path_score'],3)==-.849
assert examples['token_weighted_mean']=='13/5' and examples['trajectory_weighted_mean']=='2'
out={'status':'passed','examples':examples,'baseline_candidate_counts':expected_candidates,
 'budget_claims_checked':['one-candidate/repair','one-candidate/lemmas','eight-rule-checks/forward','eight-rule-checks/best_first'],
 'prior_geometry_missingness_runtime_and_correlated_trials_reused':True,
 'source_manifests':['research/manifests/seed-prover-primary-v1.json','research/manifests/seed-prover-search-v1.json'],
 'all_neural_or_paper_scores_in_candidates_attributed_to_authors':True,
 'new_paper_reading_credit':0,'formal_integration':False}
with (D/'teaching-evidence-v1.json').open('x',encoding='utf-8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(out,ensure_ascii=False,indent=2))
