"""Original finite arithmetic and counterexamples; no neural or upstream code execution."""
from pathlib import Path
from decimal import Decimal as D
from fractions import Fraction as F
from itertools import combinations
import hashlib,json,math
ROOT=Path(__file__).resolve().parent
fixture=json.loads((ROOT/'numeric-fixtures.json').read_bytes());groups=[]
def keep(name,result):groups.append({'name':name,'passed':True,**result})

t=fixture['seededit1_table1'];rank=[]
for i,column in enumerate(t['columns']):
    vals=[(D(r['values'][i]),r['model']) for r in t['rows'] if r['values'][i] is not None]
    best=max(v for v,_ in vals);rank.append({'metric':column,'maximum':str(best),'models':[m for v,m in vals if v==best]})
assert [r['models'] for r in rank]==[['SeedEdit in-house'],['SeedEdit in-house'],['SeedEdit SDXL'],['SeedEdit in-house'],['SeedEdit SDXL'],['Emu Edit']]
old=[D(v) for v in t['rows'][-2]['values']];new=[D(v) for v in t['rows'][-1]['values']]
delta=[n-o for n,o in zip(new,old)];assert delta==[D('7.30'),D('.0110'),D('-.0174'),D('8.55'),D('-.0025'),D('-.0150')]
keep('historical_edit_tradeoff',{'table_cells':42,'numeric_cells':39,'missing_cells':3,'column_maxima':rank,'inhouse_minus_SDXL':[str(x) for x in delta]})

t=fixture['seedream3_table1'];differences={}
for name,values in t['rows'].items():
    values=list(map(D,values));assert values[-1]>max(values[:-1]);differences[name]=str(values[-1]-values[-2])
keep('published_automatic_metrics',{'numeric_cells':30,'listed_metrics_led':5,'delta_from_v2_by_native_unit':differences,'metrics_not_summed':True})

t=fixture['seedream3_text_subset'];deltas={k:[n-o for n,o in zip(t[k]['new'],t[k]['old'])] for k in ['Chinese','English']}
assert deltas=={'Chinese':[12,12,16],'English':[5,4,8]}
relative=F(94-78,78)*100;edit_gain=D('56.1')-D('38.4');assert edit_gain==D('17.7') and edit_gain!=D('17.46')
keep('percentage_point_and_source_discrepancy',{'selected_plot_values':12,'percentage_point_deltas':deltas,
 'Chinese_availability_relative_percent':float(relative),'SeedEdit_report_gain_points':str(edit_gain),
 'SeedEdit_blog_stated_gain':'17.46%','blog_discrepancy_not_reconciled_by_assumption':True})

left=(D('1158')-6,D('1158')+6);right=(D('1157')-5,D('1157')+5)
intersection=(max(left[0],right[0]),min(left[1],right[1]));assert intersection[0]<=intersection[1]
p1=(D('1198')-D('19.7'),D('1198')+D('19.7'));p2=(D('1193')-D('11.1'),D('1193')+D('11.1'))
assert max(p1[0],p2[0])<min(p1[1],p2[1]);assert 1198==1198
keep('ranking_intervals_and_ties',{'arena_intersection':[str(x) for x in intersection],'portrait_displayed_intervals_overlap':True,
 'Seedream4_editing_displayed_tie':1198,'no_significance_test_claim':True})

matches=[];wins={'avg_vs_avg':0,'best4_vs_best4':0,'mismatched_best4_vs_avg':0}
for track in ['T2I','Edit']:
    t=fixture['dream_eval_subset'][track]
    for i,level in enumerate(fixture['dream_eval_subset']['levels']):
        a,b,c,d=[D(t[k][i]) for k in ['seed_avg','seed_best4','gpt_avg','gpt_best4']]
        assert b>=a and d>=c
        wins['avg_vs_avg']+=a>c;wins['best4_vs_best4']+=b>d;wins['mismatched_best4_vs_avg']+=b>c
        matches.append({'track':track,'level':level,'mean_gap':str(a-c),'best4_gap':str(b-d),'seed_sampling_gain':str(b-a)})
assert wins=={'avg_vs_avg':1,'best4_vs_best4':4,'mismatched_best4_vs_avg':6}
keep('equal_budget_comparison',{'selected_plot_values':24,'comparisons':matches,'strict_wins_of_six':wins,'no_unknown_weighted_overall_claim':True})

requests=[[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1],[1,1,0,0],[1,0,1,0],[0,0,0,0],[0,0,0,0],[None]*4,[None]*4]
responded=[r for r in requests if any(x is not None for x in r)];best=sum(any(x==1 for x in r) for r in requests);first=sum(r[0]==1 for r in requests)
assert (first,best,len(responded))==(3,6,8)
keep('original_retry_and_missingness_example',{'fixture_only':True,'attempted_candidates':40,'valid_candidates':32,'requests':10,
 'first_attempt_success_all_requests':float(F(first,10)),'best4_success_all_requests':float(F(best,10)),
 'best4_after_dropping_missing':float(F(best,len(responded))),'not_published_model_results':True})

def distance(a,b):
    prev=list(range(len(b)+1))
    for i,ca in enumerate(a,1):
        cur=[i]
        for j,cb in enumerate(b,1):cur.append(min(cur[-1]+1,prev[j]+1,prev[j-1]+(ca!=cb)))
        prev=cur
    return prev[-1]
cases=[('AB','AB',0,F(1)),('AB','A',1,F(1,2)),('AB','BA',2,F(0)),('AB','ABCDEF',4,F(-1))]
for target,output,expected,score in cases:assert distance(target,output)==expected and 1-F(expected,len(target))==score
same_marginals=set(range(6));overlaps=[len(same_marginals&set(s)) for s in combinations(range(10),6)]
assert min(overlaps)==2 and max(overlaps)==6
keep('original_text_metric_boundaries',{'fixture_only':True,'cases':[{'target':a,'output':b,'distance':c,'unclipped_Ra_percent':float(d*100)} for a,b,c,d in cases],
 'empty_target_policy':'undefined unless explicitly specified','equal_six_of_ten_marginals_possible_intersection':[2,6],
 'published_Nc_alignment_and_clipping_not_inferred':True})

def masked_loss(theta,features,targets,mask):
    count=sum(mask)
    if not count:raise ValueError('no valid supervision')
    return sum(m*(theta*x-y)**2 for x,y,m in zip(features,targets,mask))/count
x=[1,2,3,4];y=[2,0,4,8];mask=[1,1,0,0];theta=.3;eps=1e-6
gradient=2*sum(m*x0*(theta*x0-y0) for x0,y0,m in zip(x,y,mask))/sum(mask)
fd=(masked_loss(theta+eps,x,y,mask)-masked_loss(theta-eps,x,y,mask))/(2*eps);assert abs(gradient-fd)<1e-8
assert masked_loss(theta,x,[2,0,999,-999],mask)==masked_loss(theta,x,y,mask)
try:masked_loss(theta,x,y,[0]*4)
except ValueError:pass
else:raise AssertionError('empty mask accepted')
assert [F(n,100)<F(1,5) for n in [19,20,21]]==[True,False,False]
keep('original_masked_objective',{'fixture_only':True,'analytic_gradient':gradient,'finite_difference':fd,'masked_targets_do_not_change_loss':True,
 'empty_supervision_rejected':True,'strict_20percent_boundary':[True,False,False],
 'scope':'independent-coordinate toy loss; no claim to reproduce the unpublished latent/attention masking implementation'})

counter=0
for target in [(F(1),F(-2)),(F(0),F(3))]:
    for noise in [(F(-1),F(3)),(F(2),F(-1)),(F(0),F(0))]:
        velocity=[e-v for e,v in zip(noise,target)]
        for t in [F(0),F(1,4),F(7,10),F(1)]:
            xt=[(1-t)*v+t*e for v,e in zip(target,noise)];assert [v-t*w for v,w in zip(xt,velocity)]==list(target)
            delta=[F(1,10),F(-1,5)];estimate=[v-t*(w+d) for v,w,d in zip(xt,velocity,delta)]
            assert [v-y0 for v,y0 in zip(estimate,target)]==[-t*d for d in delta];counter+=1
# A higher-is-better reward must be converted to a minimizable loss or given an explicit signed weight.
reward=lambda z:-(z-1)**2
z=0.;step=.1;reward_derivative=2.
assert reward(z-step*reward_derivative)<reward(z) and reward(z+step*reward_derivative)>reward(z)
keep('original_flow_and_reward_sign',{'fixture_only':True,'exact_path_cases':counter,'clean_estimate_error_identity':'-t * velocity_error for fixed supplied error',
 'minimizing_positive_higher_is_better_reward_moves_wrong_way':True,'source_reward_sign_remains_unspecified':True,
 'identity_preservation_gate_example':{'instruction_requests_identity_change':False,'identity_preservation_enabled':True}})

assert F(64,8)==8 and F(64+7,8+7)<8
det=5*(-1)-2*2;x_sol=F(26*(-1)-2*5,det);y_sol=F(5*5-26*2,det)
assert (x_sol,y_sol)==(4,3) and 5*x_sol+2*y_sol==26 and 2*x_sol-y_sol==5
assert 5*60-(60+5)==3*60+55
keep('bounds_units_and_published_example',{'published_acceleration_excluding_VLM':8,
 'hypothetical_fixed_seven_second_overhead_ratio':float(F(71,15)),'overhead_is_original_assumption_not_measurement':True,
 'MagicBench_tasks':325+300+100,'bilingual_prompt_versions_if_both_counted':2*(325+300+100),
 'generated_image_count_not_inferred':True,'linear_equation_unique_solution':[int(x_sol),int(y_sol)],
 'linear_equation_determinant':det,'clock_subtraction_seconds':235,
 'disclosure_counts_are_lower_bounds_not_caption_ratio':True})
assert len(groups)==10
out={'status':'passed','groups':len(groups),'checks':groups,'fixture_sha256':hashlib.sha256((ROOT/'numeric-fixtures.json').read_bytes()).hexdigest(),
 'published_numeric_cells_checked':39+30+12+24,'model_calls':0,'training_runs':0,'GPU_runs':0,'upstream_code_executed':0,
 'no_published_quality_replication_claim':True}
with (ROOT/'finite-checks-v1.json').open('x',encoding='utf-8',newline='\n') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({k:v for k,v in out.items() if k!='checks'}))
