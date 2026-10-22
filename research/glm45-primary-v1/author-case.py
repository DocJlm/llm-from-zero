"""Create explicit fictional scalar decisions, not model-generated trajectories."""
from pathlib import Path
import copy, json
R=Path(__file__).resolve().parents[2]
def steps(n,f,a=1):
    return [{'feature':f,'action':a,'role':'generated'} for _ in range(n)]
def case(identifier,description,left,right,rewards=(1,0)):
    return {'id':identifier,'description':description,'trajectories':[
        {'reward':rewards[0],'steps':left},{'reward':rewards[1],'steps':right}]}
short=steps(2,2); long=steps(6,1)
rows=[case('length_conflict','Short positive trace and long negative trace; unequal features expose weighting.',short,long),
      case('equal_length','Equal selected lengths make the two reductions agree.',steps(2,2),steps(2,1)),
      case('all_zero','All rewards zero: centered advantages all zero.',copy.deepcopy(short),copy.deepcopy(long),(0,0)),
      case('all_one','All rewards one: centered advantages all zero.',copy.deepcopy(short),copy.deepcopy(long),(1,1)),
      case('rewards_swapped','Reverse rewards while holding authored decisions fixed.',copy.deepcopy(short),copy.deepcopy(long),(0,1))]
left=copy.deepcopy(short)+[{'feature':8,'action':0,'role':'environment'} for _ in range(2)]
right=copy.deepcopy(long)+[{'feature':4,'action':1,'role':'environment'}]
rows.append(case('environment_padding','Same generated steps plus three authored observation placeholders; including these in the objective is intentionally wrong.',left,right))
p=R/'labs/129-glm45-reward-gradients/case-v1.json'; assert not p.exists()
p.write_bytes((json.dumps({'schema':1,'provenance':'Original, hand-specified binary decisions and scores for teaching. No sampled text or measured GLM trajectory.', 'cases':rows},ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
