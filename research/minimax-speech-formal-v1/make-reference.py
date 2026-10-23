from pathlib import Path
from itertools import product
import sys,json,math,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;sys.path.insert(0,str(R/'labs/143-reference-voice'))
from reference import affine,normal_log,integrate
prefix=[]
for frame,layers,peek in product(range(4),range(1,4),[False,True]):
    def neighbors(q):return list(range(6)) if q<2 and peek else [0,1] if q<2 else list(range(q+1))
    reached={frame+2}
    for _ in range(layers):reached={k for q in reached for k in neighbors(q)}
    prefix.append({'input':{'frame':frame,'layers':layers,'peek':peek},'reachable':sorted(reached),'forbidden':sorted(i for i in reached if i>frame+2),'matrix':[[k in neighbors(q) for k in range(6)] for q in range(6)]})
affines=[]
for mu,sigma,scale,shift in product([-1,0,1],[.5,1,2],[-2,-1,-.5,.5,1,2],[-1,0,1]):
    base=affine(mu,sigma,scale,shift);mean=base['mean'];std=math.sqrt(base['variance']);lo=mean-10*std;hi=mean+10*std
    logq=lambda u:normal_log((u-shift)/scale,mu,sigma)-math.log(abs(scale))
    integral=integrate(lambda u:math.exp(logq(u))*(logq(u)-normal_log(u,0,1)),lo,hi);assert abs(integral-base['KL'])<1e-10
    for omit in [False,True]:affines.append({'input':{'mu':mu,'sigma':sigma,'scale':scale,'shift':shift,'omit':omit},'mean':mean,'std':std,'kl':base['KL'],'mass':abs(scale) if omit else 1,'average':base['KL']+(math.log(abs(scale)) if omit else 0),'point':-math.log(std)+.5*mean*mean,'KL_integral':integral,'validDensity':not omit or abs(scale)==1})
report={'scope':'Independent graph traversal andLab143 scalar Gaussian/integration reference;not a model run','prefix':prefix,'affine':affines,'source_sha256':hashlib.sha256((R/'labs/143-reference-voice/reference.py').read_bytes()).hexdigest()};(D/'arithmetic-reference.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print({'prefix':len(prefix),'affine':len(affines),'independent_integrals':len(affines)//2})
