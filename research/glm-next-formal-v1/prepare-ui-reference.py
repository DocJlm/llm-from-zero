from pathlib import Path
from fractions import Fraction as F
import importlib.util,json,math
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('lab132',R/'labs/132-bebop-rejection/run.py');lab=importlib.util.module_from_spec(spec);spec.loader.exec_module(lab)
cases=[('overlap','0.5, 0.3, 0.2','0.2, 0.5, 0.3'),('uniform','0.333333333333, 0.333333333333, 0.333333333334','0.333333333333, 0.333333333333, 0.333333333334'),('worse','0.9, 0.05, 0.05','0.34, 0.33, 0.33'),('zero','0.5, 0.5, 0','0, 0, 1'),('certain','1, 0, 0','1, 0, 0'),('tiny','0.5000000000001,0.4999999999999,0','0.5,0.5,0')]
rows=[]
for name,pt,qt in cases:
 p=tuple(F(x.strip()) for x in pt.split(','));q=tuple(F(x.strip()) for x in qt.split(','));joint,rejected,residual,output=lab.corrected(p,q)
 rows.append({'id':name,'pText':pt,'qText':qt,'p':list(map(float,p)),'q':list(map(float,q)),
  'joint':list(map(float,joint)),'residualMass':list(map(float,[max(F(0),a-b) for a,b in zip(p,q)])),
  'residual':list(map(float,residual)) if residual else None,'output':list(map(float,output)),
  'rs':float(sum(joint)),'to':float(p[max(range(3),key=lambda i:q[i])]),'tv':float(rejected),
  'entropy':-sum(float(x)*math.log(float(x)) for x in p if x)})
chain=[]
for old in [False,True]:
 out,lengths=lab.enumerate_block(wrong_bonus=old);correct,_=lab.enumerate_block()
 chain.append({'oldBonus':old,'actual':[float(out[k]) for k in sorted(out)],'expected':[float(correct[k]) for k in sorted(correct)],'maxError':float(max(abs(out[k]-correct[k]) for k in out))})
index=json.loads((D/'indexcache-math-v1.json').read_bytes())['index_ui_reference']
selected=[r for r in index if r['pattern'] in ['FFFFFFFF','FSFSFSFS','FSSSFSSS','FFSSFSFS']]
result={'distributions':rows,'chains':chain,'index':selected,'reference_method':'Fraction mass enumeration from original Lab132 and independent CPU scalar attention; no new backward or model run'}
(D/'ui-reference-v1.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode());print('6 distributions,2 exact chains,4 index patterns from independent CPU reference')
