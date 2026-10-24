"""Independent strict DSL interpreter: backward search after explicit revocation.
Does not import data generator or generator evaluation functions.
"""
import re
from common import require
KEYS=['D0.F','D0.G','D1.F','D1.G']
INT=r'(?:0|-?[1-9][0-9]*)'
def parse_world(dsl):
 require(type(dsl) is str and dsl and not dsl.endswith('\n'),'World text');lines=dsl.split('\n');require(1<=len(lines)<=8,'Event count');events=[];revoked=set()
 for i,line in enumerate(lines,1):
  set_match=re.fullmatch(r'e([1-8]) SET (D[01]) ([FG]) ('+INT+r') ('+INT+r')',line)
  revoke_match=re.fullmatch(r'e([1-8]) REVOKE e([1-8])',line)
  if set_match:
   idx,doc,key,a,b=set_match.groups();require(int(idx)==i,'Sequential event IDs');a=int(a);b=int(b);require(-2<=a<=2 and -5<=b<=5,'Coefficient bounds');events.append(('set',doc+'.'+key,a,b))
  elif revoke_match:
   idx,old=map(int,revoke_match.groups());require(idx==i and 1<=old<i and events[old-1][0]=='set' and old not in revoked,'Invalid revoke');revoked.add(old);events.append(('revoke',old))
  else:raise ValueError('Malformed event')
 return events
def solve(dsl,query):
 events=parse_world(dsl);parts=query.split(' ');kind=parts[0] if parts else '';require(kind in ['CURRENT','HISTORY','PAIR','EVENT','REVOKED','MISSING'],'Query kind')
 if kind=='PAIR':
  require(len(parts)==4 and parts[1] in ['F','G'],'Pair query');keys=['D0.'+parts[1],'D1.'+parts[1]];xtext,ntext=parts[2:]
 elif kind=='EVENT':
  require(len(parts)==4 and parts[1] in ['D0','D1'] and parts[2] in ['F','G'],'Event query');keys=[parts[1]+'.'+parts[2]];xtext='0';ntext=parts[3]
 else:
  require(len(parts)==5 and parts[1] in ['D0','D1'] and parts[2] in ['F','G'],'Value query');keys=[parts[1]+'.'+parts[2]];xtext,ntext=parts[3:]
 require(re.fullmatch(INT,xtext) is not None and -9<=int(xtext)<=9,'Input integer');x=int(xtext)
 require(re.fullmatch(r'[1-8]',ntext) is not None and int(ntext)<=len(events),'History bound');n=int(ntext)
 if kind in ['CURRENT','PAIR','EVENT','MISSING']:require(n==len(events),'Current query prefix')
 if kind=='REVOKED':require(events[n-1][0]=='revoke','Expected revocation prefix')
 prefix=events[:n];cancelled={event[1] for event in prefix if event[0]=='revoke'};active={}
 for key in KEYS:
  for i in range(n-1,-1,-1):
   event=prefix[i]
   if event[0]=='set' and event[1]==key and i+1 not in cancelled:active[key]=(i+1,event[2],event[3]);break
 answer=[];used=[]
 for key in keys:
  value=active.get(key)
  if value is None:answer.append('NA')
  else:
   event_id,a,b=value;used.append(event_id);answer.append(str(event_id if kind=='EVENT' else a*x+b))
 brief='U='+(','.join('e'+str(i) for i in sorted(set(used))) or '-')
 state=','.join(key+':'+('e'+str(active[key][0]) if key in active else '-') for key in KEYS)
 revokes=','.join('e'+str(i+1)+'>e'+str(event[1]) for i,event in enumerate(prefix) if event[0]=='revoke') or '-'
 return {'answer':','.join(answer),'certificates':{'direct':'','brief':brief,'audit':'S='+state+';R='+revokes},'prefix_events':n}
