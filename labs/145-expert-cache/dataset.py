"""Original compact archive worlds. Generation and independent prompt audit are separate."""
import random,re
from pathlib import Path
from common import require,integer,load_file
TASKS=['latest','sum','count','corrected','two_hop','absent']
def world(index,total=512):
 require(integer(total,8,4096) and total%8==0 and integer(index,0,total-1),'Invalid world size/index')
 rng=random.Random(145000+index);keys=list('ABCDEFGHIJKLMNOP');initial=[{'key':k,'value':rng.randrange(32),'region':rng.choice('WXYZ')} for k in keys];a,b=rng.sample(keys,2);updates=[{'key':a,'value':rng.randrange(32)},{'key':b,'value':rng.randrange(32)},{'key':a,'value':rng.randrange(32)}]
 split='train' if index<total*5//8 else ['validation','test','unseen'][(index-total*5//8)//(total//8)]
 order=list(initial);rng.shuffle(order);alias=rng.choice(keys);w={'world_id':f'w{index:04d}','split':split,'initial':initial,'printed_initial':order,'updates':updates,'alias_target':alias,'noise':rng.randrange(10),'query_keys':rng.sample(keys,2),'region':rng.choice('WXYZ')}
 return w
def examples(w):
 values={r['key']:r['value'] for r in w['initial']};regions={r['key']:r['region'] for r in w['initial']}
 for r in w['updates']:values[r['key']]=r['value']
 a,b=w['query_keys'];queries=[f'last {a}',f'sum {a} {b}',f'count {w["region"]}',f'fix {w["updates"][0]["key"]}','hop v','last Z']
 answers=[values[a],values[a]+values[b],sum(v==w['region'] for v in regions.values()),values[w['updates'][0]['key']],values[w['alias_target']],'NA']
 facts=''.join(f'{r["key"]}={r["value"]}@{r["region"]};' for r in w['printed_initial'])+''.join(f'{r["key"]}={r["value"]};' for r in w['updates'])+f'u={w["alias_target"]};v=u;#{w["noise"]};'
 rows=[]
 for i,(task,q,answer) in enumerate(zip(TASKS,queries,answers)):
  prompt=('Log:'+facts+'\nAsk:'+q) if w['split']!='unseen' else ('Archive:'+facts+'\nQuery:'+q+'?')
  rows.append({'id':w['world_id']+'-'+str(i),'world_id':w['world_id'],'split':w['split'],'task':task,'prompt':prompt,'answer':str(answer),'certificate':{'operation':q,'result':str(answer)}})
 return rows
def audit_prompt(prompt):
 """Independent sequential textual interpreter, not the generator's answer dictionary."""
 require(isinstance(prompt,str) and len(prompt)<=4096,'Invalid prompt');head,q=prompt.split('\n',1)
 if head.startswith('Log:'):text=head[4:];require(q.startswith('Ask:'),'Question header');q=q[4:]
 else:require(head.startswith('Archive:') and q.startswith('Query:') and q.endswith('?'),'Unseen header');text=head[8:];q=q[6:-1]
 values={};regions={};aliases={}
 for statement in text.split(';'):
  if not statement:continue
  if re.fullmatch(r'#[0-9]',statement):continue
  match=re.fullmatch(r'([A-P])=([0-9]+)(?:@([W-Z]))?',statement)
  if match:
   k,v,r=match.groups();v=int(v);require(0<=v<32,'Value range');values[k]=v
   if r:regions[k]=r
   else:require(k in regions,'Update before initial record')
   continue
  match=re.fullmatch(r'([uv])=([A-Puv])',statement);require(match is not None,'Malformed fact');aliases[match[1]]=match[2]
 parts=q.split();op=parts[0]
 if op in ['last','fix']:require(len(parts)==2,'Query arity');return str(values[parts[1]]) if parts[1] in values else 'NA'
 if op=='sum':require(len(parts)==3 and all(k in values for k in parts[1:]),'Missing sum operand');return str(values[parts[1]]+values[parts[2]])
 if op=='count':require(len(parts)==2,'Count arity');return str(len([k for k in values if regions[k]==parts[1]]))
 require(op=='hop' and len(parts)==2,'Unknown query');key=parts[1];seen=set()
 while key in aliases:require(key not in seen,'Alias cycle');seen.add(key);key=aliases[key]
 return str(values[key]) if key in values else 'NA'
def train_rows(path):
 rows,identity=load_file(path,'train.jsonl');require(rows and all(x['split']=='train' for x in rows),'Training split only');return rows,identity
def public_rows(path,split):
 require(split in ['validation','test','unseen'],'Evaluation split required');rows,identity=load_file(path,'public-problems.jsonl');require(all('answer' not in r and 'certificate' not in r for r in rows),'Public answer leakage');return [x for x in rows if x['split']==split],identity
