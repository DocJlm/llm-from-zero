"""Small exact proof checker. It does not execute text, use eval, or sample integers as proof."""
from math import comb
import re
from common import digest
MAX_DEGREE=8;MAX_COEFF=10**12;MAX_NODES=256;MAX_STEPS=256
class Invalid(ValueError):
 def __init__(self,code,reason):self.code=code;self.reason=reason;super().__init__(reason)
def need(test,code,reason):
 if not test:raise Invalid(code,reason)
def integer(x):return type(x) is int
def trim(poly):
 need(all(integer(k) and 0<=k<=MAX_DEGREE and integer(v) and abs(v)<=MAX_COEFF for k,v in poly.items()),'bounds','Polynomial exceeds exact kernel bounds')
 return {k:v for k,v in sorted(poly.items()) if v}
def plus(a,b):
 out=dict(a)
 for k,v in b.items():out[k]=out.get(k,0)+v
 return trim(out)
def times(a,b):
 out={}
 for i,x in a.items():
  for j,y in b.items():out[i+j]=out.get(i+j,0)+x*y
 return trim(out)
def shifted(a,k):
 out={}
 for i,v in a.items():
  for j in range(i+1):out[j]=out.get(j,0)+v*comb(i,j)*k**(i-j)
 return trim(out)
def expr_info(expr,depth=0):
 need(depth<=24 and type(expr) is list and expr,'schema','Malformed or too deep expression');tag=expr[0]
 if tag=='int':
  need(len(expr)==2 and integer(expr[1]) and abs(expr[1])<=MAX_COEFF,'schema','Invalid integer literal');return trim({0:expr[1]}),1
 if tag=='var':need(len(expr)==1,'schema','Variable takes no operands');return {1:1},1
 need(tag in ['add','mul','neg','shift','at'],'rule','Unsupported expression operation')
 if tag in ['add','mul']:
  need(len(expr)==3,'schema','Binary operation arity');a,na=expr_info(expr[1],depth+1);b,nb=expr_info(expr[2],depth+1);count=1+na+nb;poly=plus(a,b) if tag=='add' else times(a,b)
 else:
  need(len(expr)==(2 if tag=='neg' else 3),'schema','Unary operation arity');a,na=expr_info(expr[1],depth+1);count=1+na
  if tag=='neg':poly=trim({k:-v for k,v in a.items()})
  else:
   need(integer(expr[2]) and abs(expr[2])<=2,'schema','Only small integer substitutions supported')
   poly=shifted(a,expr[2]) if tag=='shift' else trim({0:sum(v*expr[2]**k for k,v in a.items())})
 need(count<=MAX_NODES,'bounds','Expression too large');return poly,count
def poly(expr):return expr_info(expr)[0]
def packed(poly):return [[k,v] for k,v in sorted(poly.items())]
def unpack(rows):
 need(type(rows) is list and len(rows)<=MAX_DEGREE+1,'schema','Invalid coefficient list');out={};last=-1
 for row in rows:
  need(type(row) is list and len(row)==2,'schema','Coefficient pair required');k,v=row
  need(integer(k) and k>last and integer(v) and v!=0,'schema','Coefficients must be sorted, unique, nonzero integers');out[k]=v;last=k
 return trim(out)
def validate_problem(p):
 need(type(p) is dict and type(p.get('id')) is str and re.fullmatch(r'P\d{4}',p['id']) is not None,'schema','Invalid problem ID')
 if p.get('kind')=='ring':
  need(set(p)=={'id','kind','domain','left','right'} and p['domain']=='Z','schema','Ring problem requires fixed integer domain');poly(p['left']);poly(p['right'])
 elif p.get('kind')=='induction':
  need(set(p)=={'id','kind','domain','closed','increment','base'} and p['domain']=='N0' and integer(p['base']),'schema','Induction requires fixed natural domain and base');poly(p['closed']);poly(p['increment'])
 else:raise Invalid('schema','Unknown problem kind')
 return p
def targets(p):
 validate_problem(p)
 if p['kind']=='ring':return {'left':p['left'],'right':p['right']}
 return {'base':['at',p['closed'],0],'step_left':['add',['shift',p['closed'],1],['neg',p['closed']]],'step_right':p['increment']}
def problem_hash(p):validate_problem(p);return digest(p)
def semantic_key(p):
 validate_problem(p)
 if p['kind']=='ring':return digest({'kind':'ring','domain':p['domain'],'left':packed(poly(p['left'])),'right':packed(poly(p['right']))})
 return digest({'kind':'induction','domain':p['domain'],'closed':packed(poly(p['closed'])),'increment':packed(poly(p['increment'])),'base':p['base']})
def verify(p,cert):
 step_index=None;checked=0
 try:
  validate_problem(p)
  need(type(cert) is dict and set(cert)=={'schema','problem_sha256','steps','conclusions','style'},'schema','Certificate schema mismatch')
  need(cert['schema']=='certificate-v1' and cert['problem_sha256']==problem_hash(p),'goal','Certificate belongs to another statement')
  need(type(cert['style']) is str and len(cert['style'])<=4096,'schema','Style field invalid')
  steps=cert['steps'];need(type(steps) is list and 0<len(steps)<=MAX_STEPS,'schema','Certificate needs bounded steps');known={}
  for step_index,step in enumerate(steps):
   need(type(step) is dict and set(step)=={'id','rule','inputs','expression','coefficients'},'schema','Step schema mismatch')
   sid=step['id'];need(type(sid) is str and re.fullmatch(r'[a-z]\d+',sid) is not None and sid not in known,'reference','Step IDs must be unique')
   refs=step['inputs'];need(type(refs) is list and all(type(x) is str and x in known for x in refs),'reference','Input must refer to a preceding step')
   e=step['expression'];expr_info(e);rule=step['rule'];need(rule==e[0] or rule=='expand','rule','Rule does not match expression')
   expected_inputs=[] if rule in ['int','var','expand'] else e[1:3] if rule in ['add','mul'] else [e[1]]
   need(len(refs)==len(expected_inputs) and all(known[s]['expression']==x for s,x in zip(refs,expected_inputs)),'reference','Input expressions do not match rule operands')
   # Verify this step locally from already checked coefficients, not only final equality.
   operands=[known[s]['poly'] for s in refs]
   if rule=='expand':expected=poly(e)
   elif rule=='int':expected=trim({0:e[1]})
   elif rule=='var':expected={1:1}
   elif rule=='add':expected=plus(*operands)
   elif rule=='mul':expected=times(*operands)
   elif rule=='neg':expected=trim({k:-v for k,v in operands[0].items()})
   elif rule=='shift':expected=shifted(operands[0],e[2])
   else:expected=trim({0:sum(v*e[2]**k for k,v in operands[0].items())})
   actual=unpack(step['coefficients']);need(actual==expected,'coefficient','Step coefficients do not follow from its inputs');known[sid]={'expression':e,'poly':actual};checked+=1
  conclusion=cert['conclusions'];roots=targets(p);need(type(conclusion) is dict and set(conclusion)=={'kind',*roots},'missing','Required conclusion fields missing')
  need(conclusion['kind']==p['kind'],'goal','Induction and ring inference are not interchangeable')
  for name,expr in roots.items():
   sid=conclusion[name];need(type(sid) is str and sid in known,'missing','Conclusion points to absent step');need(known[sid]['expression']==expr,'goal','Conclusion is not the given statement')
  if p['kind']=='ring':need(known[conclusion['left']]['poly']==known[conclusion['right']]['poly'],'equality','The two sides are not equal')
  else:
   need(known[conclusion['base']]['poly']==trim({0:p['base']}),'equality','Induction base fails')
   need(known[conclusion['step_left']]['poly']==known[conclusion['step_right']]['poly'],'equality','Induction increment fails')
  return {'accepted':True,'verdict':'no_errors','errors':[],'checked_steps':checked}
 except (Invalid,TypeError,KeyError,IndexError) as error:
  code=error.code if isinstance(error,Invalid) else 'schema';reason=error.reason if isinstance(error,Invalid) else 'Invalid data type or missing field'
  verdict='minor_gaps' if code=='missing' else 'has_errors' if code in ['coefficient','equality'] else 'fundamentally_wrong'
  return {'accepted':False,'verdict':verdict,'errors':[{'step':step_index,'code':code,'reason':reason}],'checked_steps':checked}
