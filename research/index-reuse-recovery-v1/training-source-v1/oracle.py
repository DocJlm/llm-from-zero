"""Independent strict parser and traversal; imports no data generator or model."""
import re
from common import require
COLORS=('BLUE','RED','GREEN','YELLOW','WHITE','BLACK','PINK','GOLD')
NODE=r'[UV]\.(?:P[0-5]|T[0-3]|C[0-3])'
ROW=re.compile(r'(E(?:0[0-9]|1[0-9]|2[0-3])): ('+NODE+r') -> ('+NODE+'|'+'|'.join(COLORS)+r')')
ASK=re.compile(r'ASK (box|color|equal|path) ('+NODE+r'|P[0-5])')
def parse(prompt):
 require(type(prompt) is str and prompt.count('ARCHIVE\n')==1 and prompt.count('\nEND\n')==1,'Archive boundaries')
 _,tail=prompt.split('ARCHIVE\n');body,query=tail.split('\nEND\n');match=ASK.fullmatch(query);require(match is not None,'Question syntax')
 graph={};evidence={};seen=set();spans={};base=len(prompt.split('ARCHIVE\n')[0].encode())+len('ARCHIVE\n');offset=base
 for line in body.split('\n'):
  if line.startswith('NOTE '):
   require(re.fullmatch(r'NOTE [UV]\.P[0-5] (?:'+'|'.join(COLORS)+')',line) is not None,'NOTE syntax')
  else:
   row=ROW.fullmatch(line);require(row is not None,'Record syntax');eid,src,dst=row.groups();require(eid not in seen and src not in graph,'Duplicate evidence or node');seen.add(eid);graph[src]=dst;evidence[src]=eid;spans[eid]=[offset,offset+len(line.encode())]
  offset+=len(line.encode())+1
 require(seen=={f'E{i:02d}' for i in range(24)} and len(graph)==24,'Complete unique 24 records')
 # Detect invalid references and cycles before typed-edge checks, with no fallback to NA.
 for start in graph:
  visiting=set();node=start
  while node not in COLORS:
   require(node not in visiting,'Cycle');visiting.add(node);require(node in graph,'Dangling record reference');dst=graph[node]
   if dst not in COLORS:require(dst[0]==node[0],'Cross-book reference')
   node=dst
 for book in 'UV':
  packs=[n for n in graph if n.startswith(book+'.P')];require(len(packs)==4,'Four defined packages per book')
  boxes={book+'.T'+str(i) for i in range(4)};cabs={book+'.C'+str(i) for i in range(4)}
  require(boxes|cabs<=set(graph),'Box/cabinet coverage');require({graph[n] for n in packs}==boxes,'Package-to-box permutation');require({graph[n] for n in boxes}==cabs,'Box-to-cabinet permutation');require(all(graph[n] in COLORS for n in cabs),'Cabinet colors')
 kind,key=match.groups()
 if kind=='equal':require(re.fullmatch('P[0-5]',key) is not None,'Equal key')
 elif kind=='box':require(re.fullmatch(r'[UV]\.T[0-3]',key) is not None,'Box query key')
 elif kind=='path':require(re.fullmatch(r'[UV]\.P[0-5]',key) is not None,'Path query key')
 else:require(re.fullmatch(r'[UV]\.(?:P[0-5]|T[0-3])',key) is not None,'Color query key')
 return graph,evidence,spans,(kind,key)
def solve(prompt):
 graph,ids,spans,(kind,key)=parse(prompt)
 def follow(node):
  if node not in graph:return 'NA',[]
  steps=[]
  while node not in COLORS:steps.append(ids[node]);node=graph[node]
  return node,steps
 if kind=='box':answer=graph[key];path=[ids[key]]
 elif kind=='equal':
  a,pa=follow('U.'+key);b,pb=follow('V.'+key);require(a!='NA' and b!='NA','Equal requires both packages');answer='TRUE' if a==b else 'FALSE';path=pa+pb
 else:
  answer,path=follow(key)
  if kind=='path':require(answer!='NA','Path requires defined package');answer='['+','.join(path)+']'
 return {'answer':answer,'evidence':path,'record_spans':spans}
