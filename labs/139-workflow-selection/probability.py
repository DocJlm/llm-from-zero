"""Original exact finite probability and denominator examples; no model calls."""
from fractions import Fraction as F
from itertools import product
from math import comb
from pathlib import Path
import hashlib,json,sys

import argparse
from common import fresh
ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
OUT=fresh(args.output)/'results.json'

def report(x):return {'fraction':str(x),'decimal':float(x)}
def maximum_distribution(n,k):
    # Independent candidates with independent fair Bernoulli observations.
    cdf=[F(sum(comb(n,j) for j in range(i+1)),2**n) for i in range(n+1)]
    pmf=[cdf[i]**k-(cdf[i-1]**k if i else 0) for i in range(n+1)]
    assert sum(pmf)==1 and all(x>=0 for x in pmf)
    return pmf

# Separate exhaustive enumeration verifies the closed form, including ties.
counts=[0]*4; heldout_success=0;worlds=0
for row in product([0,1],repeat=6):
    scores=[sum(row[:3]),sum(row[3:])]
    winner=0 if scores[0]>=scores[1] else 1
    counts[max(scores)]+=1
    for heldout in product([0,1],repeat=4):
        heldout_success+=sum(heldout[2*winner:2*winner+2]);worlds+=1
assert [F(x,64) for x in counts]==maximum_distribution(3,2)
assert F(heldout_success,2*worlds)==F(1,2) and worlds==1024

rows=[]
for k in [1,2,10,100]:
    pmf=maximum_distribution(20,k)
    mean=sum(F(i,20)*p for i,p in enumerate(pmf))
    tail=sum(pmf[15:])
    rows.append({'independent_candidates':k,'development_questions':20,
                 'true_success_probability':'1/2','expected_selected_development_rate':report(mean),
                 'probability_selected_development_at_least_15_of_20':report(tail),
                 'expected_independent_heldout_rate':'1/2'})
assert rows[0]['expected_selected_development_rate']['fraction']=='1/2'
assert all(rows[i]['expected_selected_development_rate']['decimal']<rows[i+1]['expected_selected_development_rate']['decimal'] for i in range(3))
old=F('31.3');new=F('22.8')
arithmetic={
 'tasks_per_time_relative_increase':report(old/new-1),
 'elapsed_time_relative_decrease':report((old-new)/old),
 'reported_tokens_relative_decrease':report((F('3.72')-F('3.52'))/F('3.72')),
 'historical_Lightning_output_only_dollars_per_hour':report(F(100*3600)*F('2.4')/10**6),
 'historical_standard_output_only_dollars_per_hour':report(F(50*3600)*F('1.2')/10**6),
 'best_trial_15_of_22':report(F(15,22)),
}
assert old/new-1 != (old-new)/old
assert arithmetic['historical_standard_output_only_dollars_per_hour']['fraction']=='27/125'
result={'passed':True,'kind':'original_exact_arithmetic_not_model_measurements',
 'denominators':arithmetic,'selection_distribution':rows,'finite_reference':{
 'development_assignments':64,'development_plus_heldout_assignments':worlds,
 'tie_rule':'lowest_candidate_index','heldout_expected_rate':str(F(heldout_success,2*worlds))},
 'assumptions':['All synthetic candidates have true success probability 1/2.',
 'All candidate-question outcomes independent in this mathematical example.',
 'Selection uses development scores only; heldout independent of all selection information.',
 'Real scaffold candidates share errors; numbers here do not estimate MiniMax improvement or prove leakage.',
 'Historical output-only arithmetic excludes input/cache/tool/idle/system costs; not current pricing.'],
 'model_forwards':0,'backwards':0,'optimizer_steps':0,'API_calls':0,'GPU_runs':0,
 'python':sys.version,'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'passed':True,'finite_worlds':worlds,'K':[r['independent_candidates'] for r in rows],'selected_dev_expectation':[r['expected_selected_development_rate']['decimal'] for r in rows]}))
