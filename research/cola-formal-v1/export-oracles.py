from pathlib import Path
from fractions import Fraction as F
import importlib.util,itertools,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('cola_scalar',R/'labs/52-diffusion-language/cola-companion-v1/core.py')
core=importlib.util.module_from_spec(spec);spec.loader.exec_module(core)
prob=[]
for p,a,b,q in itertools.product(['1/10','1/2','9/10'],['1/4','3/4'],['1/4','3/4'],['1/10','1/2','9/10']):
    prob.append({'input':[float(F(x)) for x in [p,a,b,q]],'exact':False,'result':core.distribution(p,a,b,q)})
for p,a,b in itertools.product(['1/10','1/2','9/10'],['1/4','3/4'],['1/4','3/4']):
    posterior=F(p)*F(a)/(F(p)*F(a)+(1-F(p))*F(b))
    prob.append({'input':[float(F(x)) for x in [p,a,b]]+[.5],'exact':True,'result':core.distribution(p,a,b,str(posterior))})
flow=[]
for prefix,budget,block,patch,steps,eos in [(3,5,4,1,3,None),(3,5,4,1,3,1),(4,1,4,1,3,None),
    (0,5,4,1,1,None),(0,0,4,1,3,0),(4,5,4,2,3,None),(16,12,8,2,8,4),
    (3,4,4,1,3,None),(1,1,2,1,1,0),(4,0,2,2,8,None),(2,12,2,2,1,11),(16,12,2,1,8,None)]:
    result=core.trajectory(prefix,budget,block,patch,steps,eos)
    for event in result['events']:event.pop('noise_key',None)
    flow.append({'input':{'prefix':prefix,'budget':budget,'block':block,'patch':patch,'steps':steps,'eos':eos if eos is not None else -1},
                 'result':{k:result[k] for k in ['events','blocks','returned','counts','reason']}})
with (D/'scalar-oracles.json').open('x',encoding='utf-8',newline='\n') as f:json.dump({'probabilities':prob,'flows':flow},f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'probabilities':len(prob),'flows':len(flow),'new_neural_calls':0}))
