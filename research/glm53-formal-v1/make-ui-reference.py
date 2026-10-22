from pathlib import Path
from fractions import Fraction as F
import hashlib,importlib.util,itertools,json,math
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,R/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
pool=module('original_pool','labs/133-index-pool/run.py');sao=module('original_sao','labs/134-sao-credit/run.py');mhc=module('original_mhc','labs/135-mhc-mixing/run.py')
index=[]
for visible,query,weighted,leftPad in itertools.product(range(1,9),[1,-1],[False,True],[0,3]):
 values=[[10.],[-10.],[0.],[0.],[1.],[1.],[1.],[1.]]
 keys=[[999.]]*leftPad+values;gates=[[0.]]*leftPad+([[math.log(7)]]+[[0.]]*7 if weighted else [[0.]]*8)
 result=pool.causal_batch(keys,gates,[[float(query)]]*len(keys),[False]*leftPad+[True]*8,4,4)
 row=result['queries'][visible+leftPad-1];metrics=pool.selection_metrics(values[:visible],[query],[p-leftPad for p in row['selected_positions']],4)
 index.append({'input':{'visible':visible,'query':query,'weighted':weighted,'leftPad':leftPad},
  'selected':row['selected_positions'],'tail':row['tail'],'chosen':row['chosen_pools'],
  'visible_pools':row['visible_pools'],'recall':metrics['teacher_top_recall'],'mass':metrics['teacher_probability_mass']})
credit=[]
for gamma,lam,obs,value,reward,bootstrap in itertools.product([F(0),F(9,10),F(1)],[F(0),F(9,10),F(1)],[0,1,3],[-8,0,8],[0,1],[F(0),F(3,5)]):
 trace=sao.expand_trace([F(1,5),F(2,5)],[F(0),F(reward)],(obs,),F(value))
 correct=sao.action_only(trace,gamma,lam,bootstrap);wrong=sao.wrong_loss_mask_only(trace,gamma,lam,bootstrap)
 credit.append({'input':{'gamma':float(gamma),'lambda':float(lam),'observations':obs,'observationValue':value,'reward':reward,'bootstrap':float(bootstrap)},
  'correct':list(map(float,correct)),'wrong':list(map(float,wrong)),'error':float(wrong[0]-correct[0]),
  'correctDelta':float(gamma*F(2,5)-F(1,5)),
  'wrongDelta':float(gamma*trace[1]['value']-trace[0]['value']),
  'discount':float(gamma*lam),'wrongDiscount':float((gamma*lam)**(obs+1))})
ideal=[]
for p,depth,x in itertools.product([F(0),F(1,2),F(3,4),F(1)],[1,2,4,8],[[1,-1],[10,0],[1,1]]):
 matrix=[[p,1-p],[1-p,p]];out=list(map(F,x))
 for _ in range(depth):out=mhc.mv(matrix,out)
 ideal.append({'p':float(p),'depth':depth,'input':x,'output':list(map(float,out)),'mean':float(sum(out)/2),'energy':float(sum(v*v for v in out))})
stored=json.loads((R/'labs/135-mhc-mixing/cpu-run-v1/results.json').read_bytes())
finite=[{'steps':r['steps'],'order':'column-row' if r['order']=='exp_column_row' else 'row-column','epsilon':r['epsilon'],
 'matrix':r['matrix'],'rowError':r['row_error'],'columnError':r['column_error'],'norm':r['spectral_norm']}
 for r in stored['finite_normalization_cases'] if r['case']==0]
dynamic=[{'k':k,'jacobian':[[.5+k/4,.5-k/4],[.5-k/4,.5+k/4]],'norm':max(1.,k/2)} for k in [0,2,10,20]]
report={'index':index,'credit':credit,'ideal':ideal,'finite':finite,'dynamic':dynamic,
 'method':'Original Python lab arithmetic; Fraction GAE/matrix references; stored finite-normalization outputs. No new training or backward.'}
p=R/'tests/fixtures/glm53-branch-ui.json';p.parent.mkdir(exist_ok=True);assert not p.exists()
p.write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'index':len(index),'credit':len(credit),'ideal':len(ideal),'finite':len(finite),'dynamic':len(dynamic),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}))
