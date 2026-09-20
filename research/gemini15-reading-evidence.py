"""Recount report claims and original metric counterexamples; no model/API calls."""
from decimal import Decimal
from difflib import SequenceMatcher
from fractions import Fraction
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
candidate=[Fraction(1,2),Fraction(0),Fraction(1,2)]
a,b,c=candidate
value=a*(a+b)**2*(b+c)**3*(a+c)**4
assert value==Fraction(1,64)
# log(f/f*) <= (2a-1)+2(2a+2b-1)+3(1-2a)+4(-b)=0.
# log(u)<=u-1, all positive factors; a=0 or a+b=0 or a=1 or b=1 gives f=0.
bound_coefficients={'a':2+4-6,'b':4-4,'constant':-1-2+3}
assert not any(bound_coefficients.values())
original=['A=1;B=2;C=3;D=4','A=5;B=6;C=7;D=8']
wrong=['A=9;B=9;C=9;D=9','A=9;B=9;C=9;D=9']
ratios=[SequenceMatcher(None,x,y).ratio() for x,y in zip(original,wrong)]
result={
 'scope':'Arithmetic and explicitly original metric counterexample; not Gemini inference, benchmark reproduction or measured efficiency.',
 'table2_21_of_44_percent':21/44*100,
 'figure2_mathvista_gain':63.9-54.7,
 'main_gpqa_table_gain':46.2-35.7,
 'main_amc_table_gain':46.4-30,
 'bradley_terry_fitted_preference':6.2417/(6.2417+1.7656),
 'long_instruction_following':{'percentage_points':58.6-44.4,'relative_percent':(58.6-44.4)/44.4*100},
 'dollarstreet_regional_range':{'Pro':58.7-47.1,'Flash':55.6-46.6},
 'expertise_pair_totals':[sum(x) for x in [(336,120,118),(355,130,85),(240,157,171),(358,114,99),(259,146,164),(197,181,190)]],
 'betterchartqa_bucket_count':sum([73,64,48,37,29,47,22,17,37]),
 'betterchartqa_gain_percentage_points':{'Pro_vs_1Pro':65.8-43.,'Flash_vs_Ultra':59.-47.9},
 'similarity_counterexample':{'original':original,'wrong':wrong,'SequenceMatcher_ratios':ratios,'exact_matches':0,'all_numeric_fields_wrong':True},
 'appendix_optimizer':{'reported_decimal':'0.015624507088912548','exact_candidate':list(map(str,candidate)),
   'exact_value':str(value),'distance':str(Decimal(1)/Decimal(64)-Decimal('0.015624507088912548')),
   'analytic_log_upper_bound_coefficients':bound_coefficients,
   'proof':'For positive factors, log(f/(1/64))=log(2a)+2log(2(a+b))+3log(2(1-a))+4log(1-b). Apply log(u)<=u-1; linear terms cancel. Zero-factor boundary has f=0. Candidate (1/2,0,1/2) attains the bound. This is an independent proof, not a property guaranteed by SLSQP.'},
 'trip_shared_changeover_days':{'sum_city_days':sum([3,2,3,2,3,5]),'changeovers':5,'total':13}
}
assert result['betterchartqa_bucket_count']==374
(ROOT/'research/reading/gemini15-reading-evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2))
