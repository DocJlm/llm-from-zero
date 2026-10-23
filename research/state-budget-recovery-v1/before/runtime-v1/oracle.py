"""Independent strict DSL interpreter. Does not import generator or saved labels."""
import re
from common import require,integer
NUMBER=r'(?:0|-?[1-9][0-9]?)'
def number(text):require(bool(re.fullmatch(NUMBER,text)),'Canonical bounded integer');return int(text)
def interpret(prompt):
 require(isinstance(prompt,str) and len(prompt)<=2048,'Prompt bounds');lines=prompt.splitlines();require(len(lines)==4 and lines[0] in ['Ledgers','Records'],'Prompt envelope')
 require(lines[3].startswith('Q:' if lines[0]=='Ledgers' else 'Ask:'),'Query envelope');query=lines[3].split(':',1)[1].split(',');history={};errors={};normalized=[]
 for i,line in enumerate(lines[1:3]):
  fields=line.split('|');head=fields.pop(0);m=re.fullmatch(r'(D[01]):('+NUMBER+'),('+NUMBER+')',head);require(m is not None and m[1]==f'D{i}' and 1<=len(fields)<=16,'Ledger header/events')
  doc=m[1];values={'A':number(m[2]),'B':number(m[3])};require(all(-50<=v<=50 for v in values.values()),'Initial ledger value bound');states=[dict(values)];first=0
  for step,text in enumerate(fields,1):
   t=text.split(',');op=t[0]
   if op in ['S','A','C','K']:
    require(len(t)==3 and t[1] in values,'Unary event');v=number(t[2])
    if op=='A':values[t[1]]+=v
    elif op in ['S','C']:values[t[1]]=v
    elif values[t[1]]!=v and first==0:first=step
   elif op=='T':
    require(len(t)==4 and t[1] in values and t[2] in values and t[1]!=t[2],'Transfer entities');v=number(t[3]);require(v>=0,'Transfer amount');values[t[1]]-=v;values[t[2]]+=v
   elif op=='R':
    require(len(t)==4 and t[1] in values and t[3] in values,'Reference entities');past=number(t[2]);require(0<=past<len(states),'Reference to already observed state');values[t[1]]=states[past][t[3]]
   else:raise ValueError('Unknown event')
   require(all(-50<=v<=50 for v in values.values()),'Ledger value bound');states.append(dict(values))
  history[doc]=states;errors[doc]=first;normalized.append(line)
 kind=query[0]
 if kind=='F':
  require(len(query)==3 and query[1] in history and query[2] in ['A','B'],'Final query');answer=str(history[query[1]][-1][query[2]])
 elif kind=='H':
  require(len(query)==4 and query[1] in history and query[3] in ['A','B'],'History query');time=number(query[2]);require(0<=time<len(history[query[1]]),'History bounds');answer=str(history[query[1]][time][query[3]])
 elif kind in ['S','E']:
  require(len(query)==2 and query[1] in history,'Sum/error query');answer=str(sum(history[query[1]][-1].values()) if kind=='S' else errors[query[1]])
 elif kind=='X':
  require(len(query)==2 and query[1] in ['A','B'],'Cross-ledger query');answer=','.join(str(history[d][-1][query[1]]) for d in ['D0','D1'])
 elif kind=='M':
  require(len(query)==3 and query[1] in ['D0','D1','D2'] and query[2] in ['A','B','Z'],'Lookup query');answer='NA' if query[1] not in history or query[2] not in history[query[1]][-1] else str(history[query[1]][-1][query[2]])
 else:raise ValueError('Unknown query')
 cert=';'.join(d+':'+('/'.join(str(s['A'])+','+str(s['B']) for s in history[d])) for d in ['D0','D1'])
 return {'answer':answer,'certificate':cert,'history':history,'errors':errors,'canonical_problem':'\n'.join(normalized)+ '\n'+','.join(query),'kind':kind}
def verify_certificate(prompt,certificate):
 # Full canonical state transcript includes both ledgers. Invalid or abbreviated
 # transcripts cannot be accepted just because the final answer matches.
 return isinstance(certificate,str) and certificate==interpret(prompt)['certificate']
