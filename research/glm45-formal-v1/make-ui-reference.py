"""Run the preserved CPU autograd implementation at the exact UI audit states."""
from pathlib import Path
import importlib.util,hashlib,json,math,torch
R=Path(__file__).resolve().parents[2];L=R/'labs/129-glm45-reward-gradients';O=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('glm45_original',L/'run.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
case=module.load_case(L/'case-v1.json');torch.set_num_threads(1);states=[];calls=0
for row in case['cases']:
 for theta in [-1,0,.4,1]:
  for include in ([False,True] if row['id']=='environment_padding' else [False]):
   comparisons={}
   for reduction in ['sequence','token']:
    comparisons[reduction]=module.evaluate(torch,row,reduction,theta,.1,include);calls+=1
   rewards=[t['reward'] for t in row['trajectories']];mean=sum(rewards)/len(rewards)
   groups=[[s for s in t['steps'] if s['role']=='generated' or include] for t in row['trajectories']];total=sum(map(len,groups));parts=[]
   for i,(trajectory,steps) in enumerate(zip(row['trajectories'],groups),1):
    advantage=trajectory['reward']-mean
    derivative=sum(s['feature']*(s['action']-1/(1+math.exp(-theta*s['feature']))) for s in steps)
    parts.append({'index':i,'reward':trajectory['reward'],'advantage':advantage,'length':len(steps),
                  'sequenceGradient':advantage*derivative/len(steps)/len(groups),'tokenGradient':advantage*derivative/total})
   for mode in comparisons:assert abs(sum(p[mode+'Gradient'] for p in parts)-comparisons[mode]['autograd_gradient'])<1e-12
   states.append({'id':row['id'],'theta':theta,'includeEnvironment':include,'rewardMean':mean,'total':total,'rows':parts,'cpu':comparisons})
assert len(states)==28 and calls==56
report={'states':states,'reference_scope':'56 actual CPU autograd backward calls and scalar updates; contribution rows independently calculated with math',
 'backward_calls':calls,'scalar_updates':calls,'language_model_updates':0,'gpu_runs':0,'torch':torch.__version__,
 'sources':[{'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in [L/'run.py',L/'case-v1.json']]}
p=O/'ui-reference-v1.json';assert not p.exists();p.write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode('utf-8'));print(json.dumps({'states':28,'backward_calls':calls,'scalar_updates':calls}))
