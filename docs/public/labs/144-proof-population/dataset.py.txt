"""Original parametric problems and private reference data, never imported by search."""
from pathlib import Path
from collections import Counter
import hashlib
from common import digest,file_sha,read,read_lines,write,write_lines
from kernel import poly,semantic_key,verify
from proposal import construct,materialize,VARIANTS
I=lambda x:['int',x]
V=['var']
def add(a,b):return ['add',a,b]
def mul(a,b):return ['mul',a,b]
def neg(a):return ['neg',a]
def sub(a,b):return add(a,neg(b))
def shifted(a):return add(V,I(a))
def square(a):return mul(a,a)
def polynomial(c0,c1=0,c2=0,c3=0,c4=0):
 terms=[]
 for i,c in enumerate([c0,c1,c2,c3,c4]):
  if not c:continue
  term=I(c)
  for _ in range(i):term=mul(term,V)
  terms.append(term)
 if not terms:return I(0)
 out=terms[0]
 for term in terms[1:]:out=add(out,term)
 return out
def generate():
 rows=[];keys=set()
 for family in range(10):
  params=sorted(range(2,66),key=lambda a:hashlib.sha256(f'144:{family}:{a}'.encode()).digest())
  for index,a in enumerate(params):
   pid=f'P{len(rows):04}';p={'id':pid,'kind':'ring','domain':'Z'};b=a+1
   if family==0:left=mul(shifted(a),shifted(b));right=polynomial(a*b,a+b,1)
   elif family==1:left=square(shifted(a));right=polynomial(a*a,2*a,1)
   elif family==2:left=mul(shifted(a),shifted(-a));right=polynomial(-a*a,0,1)
   elif family==3:left=sub(square(shifted(a+1)),square(shifted(a)));right=polynomial(2*a+1,2)
   elif family==4:
    b=3*a+1;left=square(add(mul(I(a),V),I(b)));right=polynomial(b*b,2*a*b,a*a)
   elif family==5:left=mul(shifted(a),add(shifted(a+1),I(3)));right=polynomial(a*(a+4),2*a+4,1)
   elif family==6:
    d=a%5+1;p={'id':pid,'kind':'induction','domain':'N0','closed':add(mul(I(2*a),V),mul(I(d),mul(V,shifted(-1)))),'increment':polynomial(2*a,2*d),'base':0}
   elif family==7:left=sub(square(shifted(a)),square(shifted(a+2)));right=polynomial(-4*a-4,-4)
   elif family==8:
    ab=a*(a+1);s=2*a+1;left=square(mul(shifted(a),shifted(a+1)));right=polynomial(ab*ab,2*ab*s,s*s+2*ab,2*s,1)
   else:left=sub(square(shifted(a)),mul(shifted(a+1),shifted(a+3)));right=polynomial(-4*a-3,-4)
   if family!=6:p.update(left=left,right=right)
   key=semantic_key(p)
   if key in keys:raise ValueError('Duplicate semantic task; do not silently split')
   keys.add(key);split='unseen' if family>=8 else 'train' if index<48 else 'dev' if index<56 else 'test'
   rows.append({'problem':p,'split':split,'family':family,'parameter_index':index,'a':a,'semantic_key':key})
 return rows
def artifacts():
 rows=generate();public=[r['problem'] for r in rows];refs=[];recipes=[]
 for row in rows:
  p=row['problem'];cert=construct(p);assert verify(p,cert)['accepted'];refs.append({'problem_id':p['id'],'certificate':cert})
  for variant in VARIANTS:
   cert=materialize(p,variant);result=verify(p,cert)
   recipes.append({'id':p['id']+':'+variant,'problem_id':p['id'],'split':row['split'],'variant':variant,'certificate_sha256':digest(cert),'label':result})
 return {'problems.jsonl':public,'metadata.jsonl':[{k:v for k,v in r.items() if k!='problem'}|{'problem_id':r['problem']['id']} for r in rows],'reference-certificates.jsonl':refs,'candidate-recipes.jsonl':recipes}
def build(path):
 files=artifacts()
 for name,rows in files.items():write_lines(Path(path)/name,rows)
 manifest={'version':'dataset-v1','seed':144,'problems':640,'in_distribution':512,'out_of_distribution':128,'splits':dict(Counter(x['split'] for x in files['metadata.jsonl'])),'recipes':6400,'families':10,'scope':'Original symbolic problems; unseen8 includes degree4 while seen families degree<=2. No language-model outputs.','files':{name:file_sha(Path(path)/name) for name in files}}
 write(Path(path)/'MANIFEST.json',manifest);return manifest
def check(path):
 path=Path(path);manifest=read(path/'MANIFEST.json');expected=artifacts()
 if set(manifest['files'])!=set(expected):raise ValueError('Unexpected dataset files')
 for name,rows in expected.items():
  if file_sha(path/name)!=manifest['files'][name]:raise ValueError('File SHA mismatch: '+name)
  if read_lines(path/name)!=rows:raise ValueError('Semantic dataset mismatch despite SHA: '+name)
 if manifest['splits']!={'train':384,'dev':64,'test':64,'unseen':128} or manifest['problems']!=640 or manifest['recipes']!=6400:raise ValueError('Dataset counts mismatch')
 return {'passed':True,'problems':640,'recipes':6400,'splits':manifest['splits'],'sha_and_generation_contracts':True}
