from pathlib import Path
from fractions import Fraction as F
import hashlib,json,itertools,math
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;source=R/'labs/137-cispo-weights/cpu-reference-v1/results.json';base=json.loads(source.read_bytes());scalar=[]
for r in base['scalar_rows']:
 old=F(r['old_probability_action1']);p=F(r['current_probability_action1']);action=r['action'];adv=r['advantage'];before=old if action else 1-old;after=p if action else 1-p
 scalar.append({'input':[int(old*100),int(p*100),action,adv],'expected':{'oldTaken':float(before),'currentTaken':float(after),'ratio':float(F(r['ratio'])),'weight':float(F(r['capped_ratio'])),'score':float(action-p),'ppo':float(F(r['ppo_logit_gradient_exact'])),'cispo':float(F(r['cispo_logit_gradient_exact'])),'noDetach':r['no_detach_logit_gradient']}})
boundary=[]
for old,p,action,adv in [(25,30,1,1),(25,20,1,-1),(50,60,1,-1),(50,60,0,-1),(25,30,1,0),(50,40,0,1)]:
 before=F(old if action else 100-old,100);after=F(p if action else 100-p,100);ratio=after/before;score=F(action)-F(p,100);drop=adv>0 and ratio>F(6,5) or adv<0 and ratio<F(4,5)
 boundary.append({'input':[old,p,action,adv],'ppo':float(0 if drop else ratio*adv*score),'cispo':float(min(ratio,F(6,5))*adv*score),'wrong_upper_kink':ratio==F(6,5) and adv!=0,'advantage_zero':adv==0})
lengths=[];values=[1,2,4,8,16,24,27,32]
for i,(pos,neg) in enumerate(itertools.product(values,repeat=2)):
 for pairs in [[(pos,neg)],[(pos,neg),(values[(i+2)%8],values[(i//8+3)%8])]]:
  masses=[F(a-b,a+b) for a,b in pairs];total=sum(a+b for a,b in pairs)
  lengths.append({'input':[{'positive':a,'negative':b} for a,b in pairs],'tokenMass':float(sum(masses)/len(pairs)),'sampleMass':0,'pooledMass':float(F(sum(a-b for a,b in pairs),total)),'groupMasses':[float(x) for x in masses],'total':total})
result={'scalar_source':source.relative_to(R).as_posix(),'scalar_source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'scalar':scalar,'boundary':boundary,'length':lengths,'length_method':'Independent exact Fraction per-group coefficients;1or2groups;128configurations','scope':'Original UI scalar examples, not model training'}
(R/'tests/fixtures/minimax-m1-ui.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'scalar':len(scalar),'boundaries':len(boundary),'length_configs':len(lengths)}))
