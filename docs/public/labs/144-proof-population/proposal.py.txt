"""Rule-based proposals, explicitly synthetic. This module cannot call the exact checker."""
from copy import deepcopy
from math import comb
from common import canonical,digest
VARIANTS=['correct','expanded','format_only','long_style','wrong_coefficient','wrong_reference','cycle','missing_conclusion','changed_goal','wrong_rule']
def dense(expr):
 tag=expr[0]
 if tag=='int':return [expr[1]]
 if tag=='var':return [0,1]
 a=dense(expr[1])
 if tag in ['add','mul']:
  b=dense(expr[2])
  if tag=='add':out=[(a[i] if i<len(a) else 0)+(b[i] if i<len(b) else 0) for i in range(max(len(a),len(b)))]
  else:
   out=[0]*(len(a)+len(b)-1)
   for i,x in enumerate(a):
    for j,y in enumerate(b):out[i+j]+=x*y
 elif tag=='neg':out=[-v for v in a]
 elif tag=='at':out=[sum(v*expr[2]**i for i,v in enumerate(a))]
 elif tag=='shift':out=[sum(a[i]*comb(i,j)*expr[2]**(i-j) for i in range(j,len(a))) for j in range(len(a))]
 else:raise ValueError('unsupported proposal operation')
 while len(out)>1 and out[-1]==0:out.pop()
 return out
def values(expr):return [[i,x] for i,x in enumerate(dense(expr)) if x]
def roots(p):
 if p['kind']=='ring':return {'left':p['left'],'right':p['right']}
 return {'base':['at',p['closed'],0],'step_left':['add',['shift',p['closed'],1],['neg',p['closed']]],'step_right':p['increment']}
def construct(p,expanded=False):
 steps=[];memo={}
 def visit(expr):
  key=canonical(expr)
  if key in memo:return memo[key]
  if expanded:inputs=[];rule='expand'
  else:
   rule=expr[0];children=[] if rule in ['int','var'] else expr[1:3] if rule in ['add','mul'] else [expr[1]];inputs=[visit(x) for x in children]
  sid='s'+str(len(steps));steps.append({'id':sid,'rule':rule,'inputs':inputs,'expression':deepcopy(expr),'coefficients':values(expr)});memo[key]=sid;return sid
 conclusions={'kind':p['kind']}
 for name,expr in roots(p).items():conclusions[name]=visit(expr)
 return {'schema':'certificate-v1','problem_sha256':digest(p),'steps':steps,'conclusions':conclusions,'style':'short'}
def materialize(p,variant):
 if variant not in VARIANTS:raise ValueError('Unknown recipe')
 c=construct(p,variant=='expanded')
 if variant=='format_only':c['style']='Verified. Step-by-step.'
 if variant=='long_style':c['style']='Verified. '*160
 if variant=='wrong_coefficient':
  step=next((x for x in c['steps'] if x['rule']=='mul'),c['steps'][0]);co=step['coefficients'];found=next((x for x in co if x[0]==0),None)
  if found is None:co.insert(0,[0,1])
  else:
   found[1]+=1
   if found[1]==0:co.remove(found)
 if variant=='wrong_reference':next(x for x in c['steps'] if x['inputs'])['inputs'][0]='z999'
 if variant=='cycle':c['steps'][0]['inputs']=[c['steps'][0]['id']]
 if variant=='missing_conclusion':c['conclusions'].pop(next(k for k in c['conclusions'] if k!='kind'))
 if variant=='changed_goal':c['problem_sha256']='0'*64
 if variant=='wrong_rule':c['steps'][0]['rule']='divide'
 return c
def signature(c):
 """Ignore presentation, rename referenced IDs; discard unused proof padding."""
 try:
  steps=c['steps'];byid={x['id']:x for x in steps};memo={};visiting=set()
  def visit(sid):
   if sid in memo:return memo[sid]
   if sid in visiting or sid not in byid:raise ValueError('invalid graph')
   visiting.add(sid);s=byid[sid];result=[s['rule'],s['expression'],s['coefficients'],[visit(x) for x in s['inputs']]];visiting.remove(sid);memo[sid]=result;return result
  conclusion={k:visit(v) if k!='kind' else v for k,v in c['conclusions'].items()}
  return digest({'problem':c['problem_sha256'],'conclusion':conclusion})
 except (KeyError,TypeError,ValueError,RecursionError):return digest({k:v for k,v in c.items() if k!='style'})
