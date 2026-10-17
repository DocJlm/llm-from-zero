"""Original finite DDIM scalar arithmetic and source-formula accounting, no tensor runtime."""
import argparse,hashlib,json,math,platform
from datetime import datetime,timezone
from fractions import Fraction as F
from pathlib import Path

HERE=Path(__file__).resolve().parent

def step(x,e,at,as_,eta,z,clip=False,rederive=False):
    if not all(type(v) in (int,float) and math.isfinite(v) for v in [x,e,at,as_,eta,z]):raise ValueError('Finite real scalars required')
    if not 0<at<as_<=1:raise ValueError('Require0<a_t<a_s<=1')
    if not 0<=eta<=1:raise ValueError('This finite contract restricts eta to[0,1]')
    if rederive and not clip:raise ValueError('Rederivation here requires clipping')
    x0=(x-math.sqrt(1-at)*e)/math.sqrt(at);used=min(1,max(-1,x0)) if clip else x0
    noise=(x-math.sqrt(at)*used)/math.sqrt(1-at) if rederive else e
    variance=eta**2*(1-as_)/(1-at)*(1-at/as_)
    direction=math.sqrt(1-as_-variance)
    mean=math.sqrt(as_)*used+direction*noise
    return {'x0_prediction':x0,'x0_used':used,'epsilon_used':noise,'sigma_squared':variance,'direction':direction,'mean':mean,'z_given':z,'result':mean+math.sqrt(variance)*z}

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
    if args.out.exists() or args.out.is_symlink():ap.error('Output already exists')
    raw=(HERE/'ddim-arithmetic-input-v1.json').read_bytes();data=json.loads(raw);ref=data['expected'];v=data['base']
    x,e,at,as_=v['x_t'],v['epsilon_prediction'],v['a_t'],v['a_s'];z=data['given_random_scalar'];rows=[];checks=[]
    def check(name,actual,expected):
        good=math.isclose(actual,expected,rel_tol=1e-12,abs_tol=1e-12) if isinstance(actual,(int,float)) else actual==expected
        checks.append({'name':name,'actual':actual,'expected':expected,'passed':good})
    deterministic=step(x,e,at,as_,0,z);rows.append({'id':'deterministic',**deterministic})
    check('x0',deterministic['x0_prediction'],ref['x0_prediction']);check('eta0',deterministic['result'],ref['eta0_result'])
    stochastic=step(x,e,at,as_,1,z);rows.append({'id':'posterior_noise',**stochastic})
    for field,key in [('sigma_squared','eta1_sigma_squared'),('direction','eta1_direction'),('mean','eta1_mean')]:check(field,stochastic[field],ref[key])
    check('given_z_result',stochastic['result'],float(F(31,64))+3*math.sqrt(7)/32)
    large_variance=1-at/as_;large=stochastic['mean']+math.sqrt(large_variance)*z
    rows.append({'id':'larger_DDPM_variance','same_mean':stochastic['mean'],'variance':large_variance,'z_given':z,'result':large})
    check('large_variance',large_variance,ref['large_variance']);check('large_result',large,float(F(31,64))+math.sqrt(7)/8)
    last=step(x,e,at,1,1,z);rows.append({'id':'clean_endpoint',**last})
    check('last',last['result'],ref['x0_prediction']);check('last_variance',last['sigma_squared'],0);check('last_direction',last['direction'],0)
    for redo,key in [(False,'clipped_original_epsilon'),(True,'clipped_rederived_epsilon')]:
        r=step(1,-1,at,as_,0,z,clip=True,rederive=redo);rows.append({'id':key,**r});check(key,r['result'],ref[key])
    couplings=[]
    for eta in [0,.5,1]:
        r=step(x,e,at,as_,eta,z);var=r['direction']**2+r['sigma_squared'];cov=math.sqrt(1-at)*r['direction']
        couplings.append({'eta':eta,'conditional_mean_s':math.sqrt(as_)*data['fixed_clean_scalar'],'conditional_variance_s':var,'conditional_covariance_t_s':cov})
        check(f'conditional_variance_eta{eta}',var,1-as_)
    check('eta0_covariance',couplings[0]['conditional_covariance_t_s'],.48);check('eta1_covariance',couplings[-1]['conditional_covariance_t_s'],.27)
    # Exact fractions use known positive square roots for the independently chosen input.
    A=F(4,5)-F(27,80)*F(3,4);gamma=A*A*F(16,25)/(2*F(63,256)*F(9,25))
    printed=1/(2*F(63,256)*F(9,25));ddpm_gamma=F(7,16)**2/(2*F(63,256)*F(9,16)*F(16,25))
    check('A_fraction',str(A),ref['KL_A_fraction']);check('gamma_fraction',str(gamma),ref['KL_gamma_fraction']);check('printed_gamma',str(printed),ref['printed_gamma_fraction']);check('DDPM_weight_agrees',str(ddpm_gamma),str(gamma))
    clean=F(-1,2);noise_true=(F(1,2)-F(3,5)*clean)/F(4,5);pred=F(1,4)
    true_mean=F(4,5)*clean+F(27,80)*noise_true;model_mean=F(4,5)*F(1,2)+F(27,80)*pred
    KL=(true_mean-model_mean)**2/(2*F(63,256));weighted=gamma*(noise_true-pred)**2
    check('mean_KL_equals_weighted_noise',str(KL),str(weighted))
    algebra={'A':str(A),'correct_gamma':str(gamma),'printed_p14_gamma_d1':str(printed),'noise_true':str(noise_true),'mean_q':str(true_mean),'mean_model':str(model_mean),'KL_exact':str(KL),'weighted_noise_exact':str(weighted),'printed_weight_fails_this_example':printed*(noise_true-pred)**2!=KL}
    source_examples={}
    for request in [50,333]:
        seq=list(range(0,1000,1000//request));source_examples[str(request)]={'requested':request,'actual_calls':len(seq),'last_code_index':seq[-1],'all_code_indices':seq};check(f'uniform{request}',[len(seq),seq[-1]],ref[f'uniform{request}'])
    check('whole_batch_images',50000//64*64,ref['whole_batch_images'])
    ema=[];shadow=0
    for theta in [2,0]:shadow=.9*shadow+.1*theta;ema.append(shadow)
    for i,a in enumerate(ema):check(f'EMA{i}',a,ref['EMA'][i])
    invalid=[('bool',(True,e,at,as_,0,z)),('nonfinite',(x,float('nan'),at,as_,0,z)),('at_zero',(x,e,0,as_,0,z)),('equal_times',(x,e,at,at,0,z)),('reverse_order',(x,e,as_,at,0,z)),('as_over1',(x,e,at,1.1,0,z)),('eta_negative',(x,e,at,as_,-.1,z)),('eta_over_contract',(x,e,at,as_,1.1,z))]
    rejected=[]
    for name,values in invalid:
        try:step(*values)
        except ValueError as err:rejected.append({'name':name,'expected_rejection':True,'message':str(err)})
        else:rejected.append({'name':name,'expected_rejection':False})
    result={'scope':data['scope'],'scalar_updates':rows,'known_x0_couplings':couplings,'algebra':algebra,'literal_uniform_formula_examples_not_upstream_execution':source_examples,'whole_batches':{'target':50000,'batch':64,'count':50000//64*64,'shortfall':16},'authored_EMA':ema,'checks':checks,'expected_rejections':rejected}
    args.out.mkdir(parents=True);(args.out/'input.json').write_bytes(raw)
    for name in ['ddim_arithmetic.py','DDIM_ARITHMETIC_V1.md']:(args.out/name).write_bytes((HERE/name).read_bytes())
    (args.out/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    report={'date':datetime.now(timezone.utc).isoformat(),'python':platform.python_version(),'scope':data['scope'],'checks':len(checks),'checks_passed':sum(r['passed'] for r in checks),'rejections':len(rejected),'rejections_passed':sum(r['expected_rejection'] for r in rejected),'passed':all(r['passed'] for r in checks) and all(r['expected_rejection'] for r in rejected),'files':[{'name':p.name,'bytes':len(p.read_bytes()),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(args.out.iterdir())]}
    (args.out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report))
    return 0 if report['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
