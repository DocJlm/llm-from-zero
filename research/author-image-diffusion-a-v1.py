"""Freeze authored inputs and analytic expectations before the Lab108 implementation."""
from pathlib import Path
from fractions import Fraction as F
import hashlib,json

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'labs/108-image-diffusion'
betas=['9/25','9/25']
cases=[
 {'id':'A01','op':'one_step_moments','x_previous':'1/2','beta':'9/25'},
 {'id':'A02','op':'forward_path','x0':'1','betas':betas,'noise':['-1','1/2']},
 {'id':'A03','op':'marginal','x0':'1','betas':betas,'t':2,'path_noise':['-1','1/2']},
 {'id':'A04','op':'cross_time_covariance','betas':betas,'times':[1,2]},
 {'id':'A05','op':'known_x0_posterior','x0':'1','xt':'23/50','betas':betas,'t':2},
 {'id':'A06','op':'symmetric_binary_posterior','signal_coefficient':'4/5','noise_std':'3/5','observation':'0'},
 {'id':'A07','op':'stationary_gaussian_reverse','xt':'1','betas':betas,'t':2},
 {'id':'A08','op':'reverse_mean_clip','xt':'4/5','epsilon_prediction':'-2','betas':betas,'t':1,'extra_noise':'5','clip_range':['-1','1']},
 {'id':'A09','op':'noise_mse','target':[['1','-1'],['2','0']],'prediction':[['0','0'],['0','1']]},
 {'id':'A10','op':'discrete_decoder','levels':256,'mean':'0','std':'1'},
 {'id':'A11','op':'image_forward_display','x0':[['-1','1'],['1','-1']],'noise':[['0','1'],['-1','1/2']],'beta':'9/25','display_rule':'clip_rescale_floor'},
 {'id':'A12','op':'noise_loss_weight','betas':betas,'t':2,'xt':'1/2','epsilon':'1','epsilon_prediction':'1/2','variance_choices':['posterior','beta'],'clip_denoised':False},
]
expected=[
 {'id':'A01','mean':'2/5','variance':'9/25','wrong_variance_if_beta_multiplier':'81/625'},
 {'id':'A02','path':['1','1/5','23/50'],'signal_terms':['4/5','4/25'],'noise_terms':['-3/5','3/10']},
 {'id':'A03','alpha_bar':'256/625','signal_coefficient':'16/25','conditional_variance':'369/625','path_combined_noise':'-9/50','standard_noise_sign':-1,'standard_noise_squared':'9/164'},
 {'id':'A04','markov_covariance':'36/125','shared_noise_covariance_squared':'3321/15625','shared_noise_covariance_sign':1,'independent_marginals_covariance':'0'},
 {'id':'A05','coef_x0':'20/41','coef_xt':'20/41','variance':'9/41','mean':'146/205'},
 {'id':'A06','probabilities':['1/2','1/2'],'x0_values':['-1','1'],'corresponding_noise':['4/3','-4/3'],'x0_mean':'0','noise_mean':'0','minimum_noise_mse':'16/9'},
 {'id':'A07','mean':'4/5','reverse_variance':'9/25','marginal_variance_correct':'1','marginal_variance_wrong_posterior':'881/1025','marginal_variance_no_noise':'16/25'},
 {'id':'A08','array_index':0,'x0_unclipped':'5/2','x0_clipped':'1','mean_unclipped':'5/2','mean_clipped':'1','added_noise_term':'0'},
 {'id':'A09','squared_error_sum':'7','per_sample_mse':['1','5/2'],'mse':'7/4','prediction_gradient':[['-1/2','1/2'],['-1','1/2']]},
 {'id':'A10','bins':256,'sum_probabilities':'1','symmetry':'p[i] = p[255-i] for all i','all_probabilities_positive':True,
  'selected_intervals':{'0':['-inf','-254/255'],'127':['-2/255','0'],'128':['0','2/255'],'255':['254/255','+inf']},
  'selected_probabilities':{'0':'Phi(-254/255)','128':'Phi(2/255)-1/2','255':'1-Phi(254/255)'},
  'scope':'Analytic bin boundaries and invariants; no fabricated256 measured probabilities'},
 {'id':'A11','unclipped':[['-4/5','7/5'],['1/5','-1/2']],'display_pixels':[[25,255],[153,63]],'input_unchanged':True},
 {'id':'A12','noise_squared_error':'1/4','posterior_weight':'25/32','posterior_mean_kl_term':'25/128',
  'beta_weight':'625/1312','beta_mean_kl_term':'625/5248','not_full_kl_for_beta':True},
]
rejects=[]
for suffix,bad,code in [('empty',[],'schedule_length'),('one',['9/25'],'schedule_length'),
 ('zero',['0','9/25'],'beta_range'),('one_beta',['1','9/25'],'beta_range'),('negative',['-1/5','9/25'],'beta_range'),
 ('above_one',['6/5','9/25'],'beta_range'),('bool',[True,'9/25'],'numeric_type'),('nonfinite',['NaN','9/25'],'numeric_type')]:
 rejects.append({'id':'R'+str(len(rejects)+1).zfill(2),'case':{'op':'marginal','x0':'1','betas':bad,'t':1},'expected_error':code,'reason':suffix})
for t in [-1,0,3]:rejects.append({'id':'R'+str(len(rejects)+1).zfill(2),'case':{'op':'marginal','x0':'1','betas':betas,'t':t},'expected_error':'time_range'})
rejects += [
 {'id':'R12','case':{'op':'noise_mse','target':[],'prediction':[]},'expected_error':'shape'},
 {'id':'R13','case':{'op':'image_forward_display','x0':[['-1','1'],['1','-1']],'noise':[['0','1']],'beta':'9/25','display_rule':'clip_rescale_floor'},'expected_error':'shape'},
 {'id':'R14','case':{'op':'noise_mse','target':[['1'],['1','2']],'prediction':[['0'],['0','0']]},'expected_error':'shape'},
 {'id':'R15','case':{'op':'discrete_decoder','levels':256,'mean':'0','std':'0'},'expected_error':'std_range'},
 {'id':'R16','case':{'op':'discrete_decoder','levels':256,'mean':'0','std':'-1'},'expected_error':'std_range'},
 {'id':'R17','case':{'op':'unregistered'},'expected_error':'unknown_operation'},
]
# Independent exact arithmetic checks on the authored rational references, not a lab run.
a=F(16,25); b=F(9,25); ab=a*a; v=1-ab
assert ab==F(256,625) and v==F(369,625)
assert F(4,5)*F(1,5)+F(3,5)*F(1,2)==F(23,50)
assert F(4,5)*b/v==F(20,41) and b*b/v==F(9,41)
assert F(20,41)*(1+F(23,50))==F(146,205)
assert F(9,50)**2/v==F(9,164)
assert b*v==F(3321,15625)
assert a+F(9,41)==F(881,1025)
assert b*b/(2*F(9,41)*a*v)==F(25,32)
assert b*b/(2*b*a*v)==F(625,1312)
inputs={'schema':'image-diffusion-a-inputs-v1','scope':'Authored finite arithmetic, not training, random draws or model output','cases':cases,
        'rejections':rejects,'actual_results':None}
reference={'schema':'image-diffusion-a-reference-v1','status':'authored_analytic_reference_before_implementation','tolerance':{'absolute':1e-12,'relative':1e-12},'cases':expected,'actual_results':None}
records=[]
for filename,doc in [('a-inputs-v1.json',inputs),('a-reference-v1.json',reference)]:
 p=OUT/filename
 with p.open('x',encoding='utf-8') as f:json.dump(doc,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
 data=p.read_bytes();records.append({'path':p.relative_to(ROOT).as_posix(),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()})
report={'scope':'Material declaration plus nine exact Fraction author-arithmetic checks; no implemented lab engine or original TF execution',
 'normal_cases':12,'rejection_cases':17,'author_fraction_checks':9,'records':records,'actual_lab_run':False}
out=ROOT/'research/image-diffusion-a-freeze-v1.json'
with out.open('x',encoding='utf-8') as f:json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(report,ensure_ascii=False))
