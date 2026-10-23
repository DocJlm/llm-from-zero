import argparse,math,itertools
from common import fresh,save
from reference import affine,normal_log,integrate,cosine,error_rates,effective_normalization,MODELS
p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();rows=[]
for mu,sigma,scale,shift in itertools.product([-1.,0.,1.],[.5,1.,2.],[-2.,-.5,.5,1.,2.],[-1.,0.,1.]):
    analytic=affine(mu,sigma,scale,shift);lo,hi=sorted([scale*(mu-10*sigma)+shift,scale*(mu+10*sigma)+shift])
    def logq(u):return normal_log((u-shift)/scale,mu,sigma)-math.log(abs(scale))
    mass=integrate(lambda u:math.exp(logq(u)),lo,hi);kl=integrate(lambda u:math.exp(logq(u))*(logq(u)-normal_log(u,0,1)),lo,hi);assert abs(mass-1)<1e-10 and abs(kl-analytic['KL'])<1e-10;rows.append({'mu':mu,'sigma':sigma,'scale':scale,'shift':shift,'mass':mass,'integrated_KL':kl,'analytic':analytic})
wrong_mass=integrate(lambda u:math.exp(normal_log(2*u,0,1)),-5,5);wrong_KL=integrate(lambda z:math.exp(normal_log(z,0,1))*(normal_log(z,0,1)-normal_log(.5*z,0,1)),-10,10);assert abs(wrong_mass-.5)<1e-12 and abs(wrong_KL+.375)<1e-12
rates=error_rates([{'errors':1,'reference_tokens':1},{'errors':0,'reference_tokens':99}]);assert rates=={'micro':.01,'macro':.5};assert abs(cosine([1.,2.],[10.,20.])-1)<1e-12
negative=[]
for name,fn in [('zero-scale',lambda:affine(0,1,0,0)),('bool-scale',lambda:affine(0,1,True,0)),('negative-sigma',lambda:affine(0,-1,1,0)),('nonfinite',lambda:affine(float('inf'),1,1,0)),('zero-norm',lambda:cosine([0.],[1.])),('wrong-dimension',lambda:cosine([1.,2.],[1.])),('bool-vector',lambda:cosine([True],[1.])),('empty-reference',lambda:error_rates([{'errors':0,'reference_tokens':0}])),('float-error-count',lambda:error_rates([{'errors':1.,'reference_tokens':2}])),('bool-stream',lambda:effective_normalization(MODELS[0],1,'quality'))]:
    try:fn()
    except ValueError:negative.append(name)
    else:raise AssertionError(name)
contract=[{'model':m,'stream':s,'requested':r,'effective':effective_normalization(m,s,r)} for m,s,r in itertools.product(MODELS,[False,True],['basic','quality'])];assert sum(x['effective']=='quality' for x in contract)==4
out=fresh(a.output);save(out/'results.json',{'passed':True,'affine_cases':rows,'case_count':len(rows),'wrong_jacobian':{'mass':wrong_mass,'expected_log_ratio':wrong_KL},'single_sample_may_be_negative':{'sample':-math.log(2),'KL':affine(0,1,2,0)['KL']},'error_rate_counterexample':rates,'negative_cases':negative,'offline_document_contracts':contract,'scope':'Original scalar checks;no model orservice calls'});print({'cases':len(rows),'negative_cases':len(negative),'contracts':len(contract)})
