"""Original finite counterexamples and source-table arithmetic, not model or Lean runs."""
from pathlib import Path
from fractions import Fraction as F
import hashlib, itertools, json, re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
C=R/'.references/seed-prover-primary-v1';results={}
def save(obj):
    with (D/'mechanisms-v1.json').open('x',encoding='utf-8',newline='\n') as f:
        json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')

# Transcribe only the compact result cells already visually inspected. Source strings
# are independently parsed below to detect a mistaken row or status transcription.
geometry=[
 ('2000P1','YY'),('2000P6','YY'),('2001P1','XX'),('2001P5','YX'),('2002P2','YY'),
 ('2002P6','XX'),('2003P3','XX'),('2003P4','YY'),('2004P1','YY'),('2004P5','YY'),
 ('2005P1','YY'),('2005P5','YY'),('2006P1','XY'),('2006P6','XX'),('2007P2','YY'),
 ('2007P4','YY'),('2008P1','YY'),('2008P6','YY'),('2009P2','YY'),('2009P4','YX'),
 ('2010P2','YY'),('2010P4','YY'),('2011P6','YY'),('2012P1','YY'),('2012P5','YY'),
 ('2013P3','YY'),('2013P4','YY'),('2014P3','YY'),('2014P4','YY'),('2015P3','YY'),
 ('2015P4','YY'),('2016P1','YY'),('2017P4','YY'),('2018P1','YY'),('2018P6','XY'),
 ('2019P2','YY'),('2019P6','YY'),('2020P1','YY'),('2020P6','XX'),('2021P3','YY'),
 ('2021P4','YY'),('2022P4','YY'),('2023P2','YY'),('2023P6','XY'),('2024P4','YY')]
shortlist=[
 ('2002G7','YY'),('2002G8','YY'),('2003G5','YY'),('2004G7','XY'),('2004G8','NY'),
 ('2005G5','YY'),('2005G6','XY'),('2006G9','YY'),('2007G8','XX'),('2009G6','YY'),
 ('2009G7','YX'),('2009G8','YX'),('2010G5','YY'),('2011G3','XX'),('2011G4','NY'),
 ('2011G5','NY'),('2011G6','YX'),('2011G7','YX'),('2012G6','XY'),('2012G7','NX'),
 ('2012G8','XY'),('2014G7','YY'),('2015G5','YY'),('2015G7','NX'),('2015G8','NX'),
 ('2016G5','YY'),('2016G6','YY'),('2016G7','YY'),('2016G8','NX'),('2017G7','XX'),
 ('2017G8','NX'),('2018G7','YY'),('2019G6','YY'),('2019G8','NX'),('2020G8','YY'),
 ('2021G8','XX'),('2022G6','XX'),('2022G7','XX'),('2022G8','NX')]
text=(C/'extracted/seed-prover-v2/full.txt').read_text('utf-8')
gsource={y+'P'+n:a.replace('✓','Y')+b.replace('✓','Y') for y,n,a,b in
 re.findall(r'(20\d\d) P(\d)\s+([✓X])\s*([✓X])',text)}
ssource={y+'G'+n:('N' if a=='NA' else a.replace('✓','Y'))+b.replace('✓','Y') for y,n,a,b in
 re.findall(r'(20\d\d) G(\d)\s+(NA|✓|X)\s*([✓X])',text)}
assert dict(geometry)==gsource and len(geometry)==45
assert dict(shortlist)==ssource and len(shortlist)==39
split={'2002P2','2003P4','2004P5','2008P1','2009P4'}
def bounds(column):
    lo=hi=0
    for name,values in geometry:
        size=2 if name in split else 1
        if values[column]=='Y':lo+=size;hi+=size
        else:hi+=size-1
    return [lo,hi]
assert bounds(0)==[42,42] and bounds(1)==[42,43]
results['merged_geometry']={'source_rows':45,'underlying_subproblems':50,
 'merged_solved':[sum(v[i]=='Y' for _,v in geometry) for i in range(2)],
 'AG2_subproblem_bounds':bounds(0),'SG_subproblem_bounds':bounds(1),
 'reported_43_is_compatible':True,'assumption':'A merged success means all its subproblems succeeded; merged failure means at least one failed.'}

matched=[(n,v) for n,v in shortlist if v[0]!='N']
onlyA=[n for n,v in matched if v=='YX'];onlyS=[n for n,v in matched if v=='XY']
assert len(matched)==29 and len(onlyA)==len(onlyS)==4
assert sum(v=='YY' for _,v in matched)==15
assert [sum(v[i]=='Y' for _,v in matched) for i in range(2)]==[19,19]
assert [sum(v[i]=='Y' for _,v in shortlist) for i in range(2)]==[19,22]
results['shortlist_missingness']={'all_rows':39,'AG2_unreported':10,'common_rows':29,
 'all_reported_solved':[19,22],'common_solved':[19,19],'common_both_solved':15,
 'AG2_only':onlyA,'SG_only':onlyS,'AG2_full_table_unknown_completion_bounds':[19,29],
 'warning':'NA is unreported/not attempted, not failure; common subset is not a complete counterfactual comparison.'}

hours={'A1':1,'A2':F(1,2),'A3':2,'A4':4,'A5':None,'A6':4,'B1':9,'B2':6,'B3':F(1,2),'B4':2,'B5':4,'B6':3}
solved=[F(x) for x in hours.values() if x is not None]
assert len(solved)==11 and max(solved)==9 and sum(solved)==36
results['runtime_units']={'reported_solved_hours':{k:None if v is None else str(v) for k,v in hours.items()},
 'max_solved_wall_hours':9,'sum_solved_problem_wall_hours':36,
 'Putnam2025_per_problem_budget_H20_days':40,
 'budget_is_not_measured_consumption':True,'GPU_count_inferred':None,
 'Light_whole_generations_upper_range':[8*8,16*16],'internal_tool_calls_extra':True}

ratios={'580_of_660':F(580,660),'331_of_660':F(331,660),'331_of_657':F(331,657),
        '243_of_244':F(243,244),'121_of_155':F(121,155)}
assert round(float(ratios['580_of_660']*100),1)==87.9
assert round(float(ratios['331_of_660']*100),1)==50.2
assert round(float(ratios['331_of_657']*100),1)==50.4
assert 85+55+14==154 and 72+42+7==121 and 55+56+44==155
results['denominators']={'percentages':{k:float(v*100) for k,v in ratios.items()},
 'old_IMO_subject_denominator':154,'old_IMO_difficulty_denominator':155,
 'unexplained_missing_partition_member':True,
 'no_denominator_repair_inferred':True,'prover15_figure_baseline':329,'prover15_table_baseline':331}

# All three two-trial populations have identical marginal success probability 1/2.
# Only the independent one has P(any)=1-(1-p)^2.
distributions={
 'identical':{(0,0):F(1,2),(1,1):F(1,2)},
 'independent':{x:F(1,4) for x in itertools.product([0,1],repeat=2)},
 'complementary':{(0,1):F(1,2),(1,0):F(1,2)}}
joint=[]
for name,dist in distributions.items():
    assert sum(dist.values())==1
    marg=[sum(w*x[i] for x,w in dist.items()) for i in range(2)]
    assert marg==[F(1,2)]*2
    joint.append({'name':name,'marginals':list(map(str,marg)),
                  'at_least_one':str(sum(w for x,w in dist.items() if any(x)))})
assert [x['at_least_one'] for x in joint]==['1/2','3/4','1']
results['adaptive_trials_not_iid']={'finite_populations':joint,'model_outputs_used':False}

def rubric(alignment,value,used,valid,wa):
    assert valid>0 and 0<=used<=valid
    return (wa*alignment+(1-wa)*value)*F(used,valid)
actual_formula=rubric(10,0,3,3,F(2,5));heading_formula=rubric(10,0,3,3,F(1,2))
assert actual_formula==4 and heading_formula==5
assert actual_formula>=F(7,10) and actual_formula/10<F(7,10)
results['sketch_reward_ambiguity']={'example_alignment':10,'example_value':0,
 'formula_40_60':str(actual_formula),'heading_50_50':str(heading_formula),
 'direct_compare_to_point7':True,'divide_by10_then_compare':False,
 'normalization_is_author_example_not_reported_implementation':True,
 'unknown_mathematics_judge_result_not_a_disproof':True,
 'accuracy_to_mean_pm1_reward':{'accuracy_0_5':'0','accuracy_0_9':'4/5'}}
assert 2*F(9,10)-1==F(4,5)

# Finite samples can establish a finite statement, but not the surrounding continuum.
grid=[F(i,4) for i in range(5)]
def polynomial(x):
    value=F(1)
    for g in grid:value*=(x-g)**2
    return value
assert all(polynomial(x)==0 for x in grid) and polynomial(F(1,8))>0
results['finite_testing_boundary']={'grid':list(map(str,grid)),
 'claim':'product((x-g)^2 for g in grid) <= 0 on the whole interval [0,1]',
 'grid_checks_passed':5,'counterexample_x':'1/8','counterexample_value':str(polynomial(F(1,8))),
 'universal_claim_false':True,'no_Lean_or_numerical_model_used':True}

# A reference formal statement can agree exactly with a proof while disagreeing
# with the intended natural-language task. The finite domain is exhaustively checked.
valuation_rows=[]
for p,q in itertools.product([False,True],repeat=2):
    intended=(not p) or q
    accidentally_weakened=(not (p and q)) or p
    valuation_rows.append({'P':p,'Q':q,'intended_P_implies_Q':intended,
                           'published_and_proved_weakened_statement':accidentally_weakened})
assert all(x['published_and_proved_weakened_statement'] for x in valuation_rows)
assert any(not x['intended_P_implies_Q'] for x in valuation_rows)
results['statement_binding_boundary']={'truth_table':valuation_rows,
 'type_equality_does_not_review_translation':True,'example_is_original_not_published_contest_error':True}

# Static tripwires tie adopted claims to the pinned files, not execution claims.
def contains(rel,parts):
    raw=(C/rel).read_text('utf-8')
    for part in parts:assert part in raw,(rel,part)
    return {'path':rel,'checks':len(parts),'sha256':hashlib.sha256((C/rel).read_bytes()).hexdigest()}
checks=[
 contains('semantics/mathlib4/Mathlib/Analysis/SpecialFunctions/Log/Basic.lean',['theorem log_zero','theorem log_neg_eq_log']),
 contains('semantics/mathlib4/Mathlib/Analysis/SpecialFunctions/Log/Deriv.lean',['theorem hasDerivAt_log','theorem deriv_log']),
 contains('semantics/mathlib4/Mathlib/Data/Set/Card.lean',['def encard','def ncard','Infinite.encard_eq','Infinite.ncard']),
 contains('semantics/lean4/src/Init/Core.lean',['axiom ofReduceBool','axiom trustCompiler']),
 contains('published-putnam2025/VerifyAxiom.lean',['``propext, ``Classical.choice, ``Quot.sound','collectAxioms']),
 contains('published-putnam2025/VerifyStmt.lean',['type_of%','by rfl'])]
proof=(C/'published-putnam2025/Putnam2025/putnam_2025_a2.lean').read_text('utf-8')
assert len(re.findall(r'^(?:lemma|theorem) ',proof,re.M))==18
assert not re.search(r'\b(?:sorry|admit|axiom|native_decide)\b',proof)
results['pinned_source_checks']={'files':checks,'static_A2_declarations':18,
 'static_A2_forbidden_token_hits':0,'static_scan_is_not_kernel_verification':True}

arxiv=(C/'extracted/seed-prover15-v1/full.txt').read_text('utf-8')
repo=(C/'extracted/prover15-repo-utf8.txt').read_text('utf-8')
def erdos_ids(txt):
    block=txt.split('solved problem numbers ',1)[1].split('.',1)[0]
    return [int(x) for x in re.findall(r'\d+',block)]
oldids=erdos_ids(arxiv);newids=erdos_ids(repo)
assert len(oldids)==15 and len(newids)==14 and set(oldids)-set(newids)=={330}
assert 'these mis-formalized problems' in arxiv and 'some mis-formalized problems' in repo
results['paper_variant']={'arxiv_Erdos_ids':oldids,'repo_Erdos_ids':newids,
 'removed_id':330,'wording_change_checked_in_original_repo_page9':True,'new_full_paper_credit':0}

# Compare only the common license body; distinct appendices/headings stay distinct.
a=(C/'repo/LICENSE').read_text('utf-8');b=(C/'semantics/mathlib4/LICENSE').read_text('utf-8')
body=lambda s:''.join(s.split('TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION',1)[1].split('APPENDIX:',1)[0].split())
assert body(a)==body(b)
results['license_duplicate_mapping']={'Seed_and_Mathlib_common_body_equal_ignoring_whitespace':True,
 'appendices_not_asserted_identical':True,'all_downloads_are_not_automatically_read':True}

save({'status':'passed','groups':len(results),'results':results,
      'neural_calls':0,'Lean_compilations':0,'training_runs':0,
      'upstream_benchmark_reproduction':False,'interpretation':'Original arithmetic/finite counterexamples and static source binding only.'})
print(json.dumps({'status':'passed','groups':len(results),'source_table_rows':84,
                  'Lean_compilations':0,'neural_calls':0},ensure_ascii=False))
