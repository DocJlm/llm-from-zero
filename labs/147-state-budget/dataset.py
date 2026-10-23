"""Original two-ledger worlds; training labels are generated without oracle imports."""
import random
from common import require,integer,digest,load_file
TASKS=['final','history','sum','first-error','cross-ledger','missing']
SPLITS={'train':640,'validation':128,'test':128,'unseen':128}
def simulate(doc):
 state=list(doc['initial']);history=[state.copy()];bad=0
 for i,event in enumerate(doc['events'],1):
  op,*args=event
  if op in ['S','C']:state[args[0]]=args[1]
  elif op=='A':state[args[0]]+=args[1]
  elif op=='T':state[args[0]]-=args[2];state[args[1]]+=args[2]
  elif op=='R':state[args[0]]=history[args[1]][args[2]]
  elif op=='K':
   if state[args[0]]!=args[1] and not bad:bad=i
  else:raise ValueError('Generator operation')
  require(all(integer(x,-50,50) for x in state),'Bounded balances');history.append(state.copy())
 return history,bad
def make_doc(rng):
 doc={'initial':[rng.randint(-9,9),rng.randint(-9,9)],'events':[]}
 bad_at=rng.choice([0,2,6,8]);claim_id=rng.randrange(2)
 templates=[['S',rng.randrange(2),rng.randint(-9,9)],['K'],['A',rng.randrange(2),rng.choice([-3,-2,-1,1,2,3])],['T',0,1,rng.randint(1,3)],['C',rng.randrange(2),rng.randint(-9,9)],['K'],['R',rng.randrange(2),rng.choice([0,1,3]),rng.randrange(2)],['K']]
 for i,op in enumerate(templates,1):
  if op==['K']:
   history,_=simulate(doc);v=history[-1][claim_id];op=['K',claim_id,v+(rng.choice([-2,-1,1,2]) if i==bad_at else 0)]
  doc['events'].append(op)
 return doc
def worlds(seed=147):
 require(integer(seed,0,2**31-1),'Seed');rng=random.Random(seed);seen=set();items=[]
 while len(items)<1024:
  semantic={'documents':[make_doc(rng),make_doc(rng)],'history_index':rng.choice([1,3]),'history_entity':rng.randrange(2),'final_entity':rng.randrange(2),'cross_entity':rng.randrange(2),'missing_entity':rng.choice(['D2,A','D0,Z'])}
  # Changing a query index must not turn an identical pair of ledgers into a
  # new world. The full initial states and event streams define this split unit.
  key=digest(semantic['documents'])
  if key not in seen:seen.add(key);items.append(semantic)
 rng.shuffle(items);result=[];index=0
 for split,count in SPLITS.items():
  for _ in range(count):
   semantic=items[index];result.append({'world_id':f'w{index:04d}','split':split,'semantic':semantic,'semantic_sha256':digest(semantic)});index+=1
 return result
def render_doc(index,doc):
 out=[f'D{index}:{doc["initial"][0]},{doc["initial"][1]}']
 for op,*args in doc['events']:
  if op in ['S','C','A','K']:text=f'{op},{"AB"[args[0]]},{args[1]}'
  elif op=='T':text=f'T,{"AB"[args[0]]},{"AB"[args[1]]},{args[2]}'
  else:text=f'R,{"AB"[args[0]]},{args[1]},{"AB"[args[2]]}'
  out.append(text)
 return '|'.join(out)
def examples(world):
 sem=world['semantic'];docs=sem['documents'];results=[simulate(d) for d in docs];hist=[x[0] for x in results]
 queries=[f'F,D1,{"AB"[sem["final_entity"]]}',f'H,D0,{sem["history_index"]},{"AB"[sem["history_entity"]]}','S,D1','E,D0',f'X,{"AB"[sem["cross_entity"]]}','M,'+sem['missing_entity']]
 answers=[str(hist[1][-1][sem['final_entity']]),str(hist[0][sem['history_index']][sem['history_entity']]),str(sum(hist[1][-1])),str(results[0][1]),','.join(str(h[-1][sem['cross_entity']]) for h in hist),'NA']
 certificate=';'.join('D'+str(i)+':'+('/'.join(','.join(map(str,s)) for s in h)) for i,h in enumerate(hist))
 title,query_title=('Records','Ask') if world['split']=='unseen' else ('Ledgers','Q')
 body='\n'.join(render_doc(i,d) for i,d in enumerate(docs));rows=[]
 for task,query,answer in zip(TASKS,queries,answers):
  row={'id':world['world_id']+'/'+task,'world_id':world['world_id'],'split':world['split'],'task':task,'prompt':title+'\n'+body+'\n'+query_title+':'+query}
  label={'id':row['id'],'answer':answer,'certificate':certificate,'teacher_mode':'trace' if task in ['history','first-error','cross-ledger'] else 'short','teacher_source':'fixed_task_dependency_rule_v1'}
  rows.append((row,label))
 return rows
def paired(row,label):return [{**row,**{k:v for k,v in label.items() if k!='id'},'sample_id':row['id']+'/'+mode,'mode':mode} for mode in ['short','trace','auto']]
def train_rows(path):
 rows,identity=load_file(path,'train.jsonl');require(rows and all(r['split']=='train' for r in rows),'Training split');return rows,identity
def public_rows(path,split):
 require(split in SPLITS,'Split');rows,identity=load_file(path,'public-problems.jsonl');expected={'id','world_id','split','task','prompt'};require(all(set(r)==expected and r['task'] in TASKS for r in rows),'Public schema');return [r for r in rows if r['split']==split],identity
