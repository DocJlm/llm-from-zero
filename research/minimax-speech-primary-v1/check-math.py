from pathlib import Path
from itertools import product
from fractions import Fraction
import math,json
D=Path(__file__).resolve().parent
def normal_log(x,mu,sigma):return -.5*((x-mu)/sigma)**2-math.log(sigma)-.5*math.log(2*math.pi)
def integrate(fn,lo,hi,n=2000):
    step=(hi-lo)/n
    return step/3*math.fsum((1 if i in [0,n] else 4 if i%2 else 2)*fn(lo+i*step) for i in range(n+1))
cases=[]
for mu,sigma,a,b in product([-1.,0.,1.],[.5,1.,2.],[-2.,-.5,.5,1.,2.],[-1.,0.,1.]):
    lo,hi=sorted([a*(mu-10*sigma)+b,a*(mu+10*sigma)+b])
    def logq(u):return normal_log((u-b)/a,mu,sigma)-math.log(abs(a))
    mass=integrate(lambda u:math.exp(logq(u)),lo,hi)
    numerical=integrate(lambda u:math.exp(logq(u))*(logq(u)-normal_log(u,0,1)),lo,hi)
    variance=(a*sigma)**2;analytic=.5*((a*mu+b)**2+variance-1-math.log(variance))
    assert abs(mass-1)<1e-10 and abs(numerical-analytic)<1e-10
    cases.append({'mu':mu,'sigma':sigma,'a':a,'b':b,'density_integral':mass,'KL_integral':numerical,'KL_closed_form':analytic,'error':abs(numerical-analytic)})
# An omitted log-Jacobian fails normalization and can give a negative expected value.
wrong_mass=integrate(lambda u:math.exp(normal_log(u/.5,0,1)),-5,5)
wrong_expected=integrate(lambda z:math.exp(normal_log(z,0,1))*(normal_log(z,0,1)-normal_log(.5*z,0,1)),-10,10)
assert abs(wrong_mass-.5)<1e-12 and abs(wrong_expected+.375)<1e-12
pointwise=-math.log(2);true_KL=.5*(4-1-math.log(4));assert pointwise<0<true_KL
values=json.loads((D/'paper-values.json').read_bytes());t2=values['table2'];low=[r[0] for r in t2 if r[1]<r[2]];high=[r[0] for r in t2 if r[1]>r[2]]
assert len(low)==11 and len(high)==13 and all(r[3]>r[4] for r in t2)
assert all(r[1]<r[2] and r[3]<r[4] for r in values['table3'])
assert values['table5'][0][5]==values['table5'][1][5] and values['table6'][2][2]<values['table6'][3][2]
f=values['figure4_selected_rows'];overlap=[max(x['CI95_low'] for x in f),min(x['CI95_high'] for x in f)];assert overlap[0]<=overlap[1]
micro=Fraction(1,100);macro=(Fraction(1,1)+Fraction(0,99))/2;assert micro==Fraction(1,100) and macro==Fraction(1,2)
models=['speech-2.8-hd','speech-2.8-turbo','speech-2.6-hd','speech-2.6-turbo','speech-02-hd','speech-02-turbo','speech-01-hd','speech-01-turbo'];contract=[]
for model,stream,requested in product(models,[False,True],['basic','quality']):
    effective='quality' if requested=='quality' and not stream and model in models[:4] else 'basic';contract.append({'model':model,'stream':stream,'requested':requested,'effective':effective,'scope':'Documentation-derived offline truth table;not service measurement'})
assert len(contract)==32 and sum(x['effective']=='quality' for x in contract)==4
report={'passed':True,'scope':'Original1D change-of-variables integration,source-table arithmetic andoffline documentation contracts;no neural model/API/audio run','affine_density_cases':cases,'case_count':len(cases),'max_KL_error':max(x['error'] for x in cases),'wrong_Jacobian':{'density_integral':wrong_mass,'expected_log_ratio':wrong_expected},'pointwise_not_KL':{'sample_log_ratio':pointwise,'true_KL':true_KL},'table2':{'WER_lower_languages':low,'WER_higher_languages':high,'SIM_higher_languages':24},'table3_WER_SIM_tradeoff_languages':7,'table5_STOI_tie':True,'table6_one_shot_Chinese_WER_worsens':True,'figure4_CI_overlap':overlap,'aggregation_counterexample':{'micro':float(micro),'macro':float(macro),'units':'fraction;1% vs50%','samples':2,'reference_token_total':100},'normalization_contract':contract,'new_model_forwards':0,'new_backwards':0,'new_optimizer_updates':0,'new_audio':0,'API_calls':0}
(D/'math-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'passed':True,'affine_cases':len(cases),'max_KL_error':report['max_KL_error'],'WER_language_comparison':[len(low),len(high)],'contract_cases':len(contract)}))
