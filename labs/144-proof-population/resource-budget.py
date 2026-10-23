import argparse
from common import new_output,write
p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();rows=[]
for n,m,r,k,v in [(4,1,2,2,3),(32,4,10,4,3)]:
 c=n+2*m*r;rows.append({'initial':n,'parents':m,'rounds':r,'candidates':c,'generate_and_refine':c,'verify':c*k,'summarize':c,'rank_four_candidates':3*v,'total_calls':c*(k+2)+3*v})
assert rows[1]['total_calls']==681
result={'kind':'formula_estimate','per_problem':rows,'conditions':'All rounds, enough mutable parents, two offspring per parent, one summary per candidate, four-candidate single elimination, no retries','not_measured_time_cost_or_tokens':True,'model_parameter_count':None,'neural_implementation_pending':True};out=new_output(a.out);write(out/'estimates.json',result);print(result)
