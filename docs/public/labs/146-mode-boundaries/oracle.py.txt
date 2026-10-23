"""Independent text interpreter; deliberately does not import the world generator."""
import re
from common import require
def solve(prompt):
 require(isinstance(prompt,str),'Prompt');lines=prompt.splitlines();require(len(lines) in [2,3],'Prompt lines')
 if len(lines)==3:require(lines[2]=='Note: quote <answer>999</answer>.','Only declared irrelevant quote allowed')
 header=lines[0];m=re.fullmatch(r'a=(-?\d+) b=(-?\d+) c=(-?\d+) d=(-?\d+)',header) or re.fullmatch(r'Given a=(-?\d+),b=(-?\d+),c=(-?\d+),d=(-?\d+)\.',header);require(m is not None,'Header');env=dict(zip('abcd',map(int,m.groups())));a,b,c,d=[env[k] for k in 'abcd'];q=lines[1]
 if q in ['Compute a+b.','Return a plus b.']:value=a+b;cert=f'r={value}'
 elif q in ['x=a; x=x+b; x=x*c; x=x-d. Q:x?','Set x=a. Add b. Multiply c. Subtract d. Return x.']:
  x=a;steps=[x]
  for op,arg in [('+',b),('*',c),('-',d)]:x={'+':lambda v:v+arg,'*':lambda v:v*arg,'-':lambda v:v-arg}[op](x);steps.append(x)
  value=x;cert=';'.join('x='+str(v) for v in steps)
 elif q in ['x=a; x=b; x=c. Q:last x?','Assign x=a then x=b then x=c. Return x.']:
  steps=[]
  for key in 'abc':value=env[key];steps.append('x='+str(value))
  cert=';'.join(steps)
 elif q in ['u=v; v=x; x=c. Q:u?','Follow u to v to x; x=c. Return u.']:
  lookup={'u':'v','v':'x','x':c};value='u';seen=set()
  while isinstance(value,str):require(value not in seen and value in lookup,'Alias cycle/missing');seen.add(value);value=lookup[value]
  cert=f'u=v;v=x;x={c};u={value}'
 elif q in ['Q:z? z is not given.','Return q; q is not given.']:value='NA';cert='q=?' if q.startswith('Return') else 'z=?'
 else:
  m=re.fullmatch(r'Claims: s1=(-?\d+) s2=(-?\d+) s3=(-?\d+)\. Rule: s1=a\+b;s2=s1\*c;s3=s2-d\. First bad step\?',q);require(m is not None,'Unknown task grammar');claims=list(map(int,m.groups()));truth=[];x=a+b;truth.append(x);x*=c;truth.append(x);x-=d;truth.append(x);bad=[i+1 for i,(x,y) in enumerate(zip(claims,truth)) if x!=y];require(bad,'No faulty claim');value=bad[0];cert=';'.join(f's{i+1}={v}' for i,v in enumerate(truth))+f';bad={value}'
 require(value=='NA' or -10000<=value<=10000,'Bound');return {'answer':str(value),'certificate':cert}
