"""Original finite statistical counterexamples; does not import a model or FID implementation."""
from pathlib import Path
from fractions import Fraction as F
from itertools import product
from collections import Counter
from datetime import datetime,timezone
import argparse,hashlib,json,math,platform

HERE=Path(__file__).resolve().parent

def stats(values):
    if len(values)<2:raise ValueError('At least two observations required for sample covariance')
    if not all(type(x) in (int,float) and math.isfinite(x) for x in values):raise ValueError('Finite real non-boolean values required')
    xs=[F(x) for x in values];n=len(xs);mu=sum(xs,F(0))/n;m2=sum(((x-mu)**2 for x in xs),F(0))
    return n,mu,m2,m2/(n-1)

def gaussian_distance(mu1,var1,mu2,var2):
    return float((mu1-mu2)**2)+(math.sqrt(var1)-math.sqrt(var2))**2

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',required=True,type=Path);args=ap.parse_args()
    if args.out.exists() or args.out.is_symlink():ap.error('Output already exists')
    raw=(HERE/'evaluation-arithmetic-input-v1.json').read_bytes();data=json.loads(raw);ref=data['expected'];checks=[]
    def check(name,actual,expected):
        if isinstance(actual,F):actual=str(actual)
        passed=math.isclose(actual,expected,abs_tol=1e-12,rel_tol=1e-12) if isinstance(actual,(int,float)) else actual==expected
        checks.append({'name':name,'actual':actual,'expected':expected,'passed':passed})
    r=stats(data['reference']);g=stats(data['generated'])
    for name,s in [('reference',r),('generated',g)]:check(name+'_mean',s[1],ref['mean']);check(name+'_variance',s[3],ref['sample_variance'])
    distance=gaussian_distance(r[1],r[3],g[1],g[3]);check('moment_gaussian_distance',distance,ref['moment_gaussian_distance'])
    w2=sum((F(x-y)**2 for x,y in zip(sorted(data['reference']),sorted(data['generated']))),F(0))/r[0];check('empirical_w2_squared',w2,ref['empirical_w2_squared'])
    a,b=stats(data['reference'][:4]),stats(data['reference'][4:]);delta=b[1]-a[1]
    merged_m2=a[2]+b[2]+delta*delta*F(a[0]*b[0],a[0]+b[0]);merged_var=merged_m2/(a[0]+b[0]-1)
    naive=(a[3]+b[3])/2;batch_distance=sum(((v[1]-r[1])**2+r[3] for v in [a,b]),F(0))/2
    check('merged_M2',merged_m2,ref['merged_M2']);check('merged_variance',merged_var,ref['sample_variance']);check('naive_within_variance',naive,ref['naive_within_variance']);check('average_batch_distance',batch_distance,ref['average_batch_distance'])
    (m1,v1),(m2,v2)=data['gaussians'];ex=gaussian_distance(m1,v1,m2,v2);scaled=gaussian_distance(3*m1,9*v1,3*m2,9*v2)
    check('gaussian_example',ex,ref['gaussian_example']);check('scaled_example',scaled,ref['scaled_example'])
    enumerations=[]
    for n in [2,4]:
        means=[sum((F(v) for v in xs),F(0))/n for xs in product([-1,1],repeat=n)]
        expectation=sum((m*m for m in means),F(0))/len(means)
        check(f'mean_square_bias_n{n}',expectation,ref[f'mean_square_bias_n{n}'])
        enumerations.append({'n':n,'equally_likely_cases':len(means),'all_means':[str(m) for m in means],'mean_of_squared_means':str(expectation),'population_mean_squared':'0'})
    allowed=data['allowed_modes'];observed=Counter(data['given_modes']);total=len(data['given_modes'])
    validity=F(sum(observed[k] for k in allowed),total);coverage=F(sum(observed[k]>0 for k in allowed),len(allowed))
    tv=sum((abs(F(observed[k],total)-F(1,len(allowed))) for k in allowed),F(0))/2
    check('validity',validity,ref['validity']);check('coverage',coverage,ref['coverage']);check('mode_TV',tv,ref['mode_TV'])
    rejected=[]
    for name,values in [('empty',[]),('singleton',[1]),('boolean',[True,1]),('nonfinite',[0,float('inf')])]:
        try:stats(values)
        except ValueError as e:rejected.append({'name':name,'expected_rejection':True,'message':str(e)})
        else:rejected.append({'name':name,'expected_rejection':False})
    result={'scope':data['scope'],'statistics':{'reference':[str(x) for x in r],'generated':[str(x) for x in g],'order':['n','mean','M2','sample_variance']},'moment_gaussian_distance':distance,'empirical_w2_squared':str(w2),'batch_example':{'first':[str(x) for x in a],'second':[str(x) for x in b],'merged_M2':str(merged_m2),'merged_variance':str(merged_var),'naive_within_variance':str(naive),'average_batch_distance':str(batch_distance),'whole_set_self_distance':0},'gaussian_example':ex,'scaled_example':scaled,'enumerations':enumerations,'mode_example':{'counts':dict(observed),'validity':str(validity),'coverage':str(coverage),'TV':str(tv)},'checks':checks,'expected_rejections':rejected}
    args.out.mkdir(parents=True);(args.out/'input.json').write_bytes(raw)
    for name in ['evaluation_arithmetic.py','EVALUATION_ARITHMETIC_V1.md']:(args.out/name).write_bytes((HERE/name).read_bytes())
    (args.out/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    report={'date':datetime.now(timezone.utc).isoformat(),'python':platform.python_version(),'scope':data['scope'],'checks':len(checks),'checks_passed':sum(c['passed'] for c in checks),'rejections':len(rejected),'rejections_passed':sum(c['expected_rejection'] for c in rejected),'passed':all(c['passed'] for c in checks) and all(c['expected_rejection'] for c in rejected),'files':[{'name':p.name,'bytes':len(p.read_bytes()),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(args.out.iterdir())]}
    (args.out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report));return 0 if report['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
