"""Role-specific data access. Training never reads public/answer/world files."""
import random,re
from common import load_rows,require,integer
import codec
def triplets(rows):
 require(len(rows)%3==0 and rows,'Incomplete mode triplets');groups=[];seen=set()
 for i in range(0,len(rows),3):
  g=rows[i:i+3];first=g[0];require([r['mode'] for r in g]==list(codec.MODES),'Mode order');qid=first['question_id'];wid=first['world_id'];require(qid not in seen and re.fullmatch(r'w\d{4}-q[0-5]',qid) and qid.startswith(wid+'-'),'Question identity');seen.add(qid)
  answers=[]
  for row in g:
   require(set(row)=={'id','question_id','world_id','mode','input_ids','target_ids'} and row['question_id']==qid and row['world_id']==wid and row['id']==qid+'-'+row['mode'],'Triplet fields');require(row['input_ids']==codec.prompt(codec.decode(first['input_ids'][2:-2]),row['mode']),'Mode prompt identity');answers.append(codec.parse(row['target_ids'],row['mode'])['answer'])
  require(len(set(answers))==1,'Mode answers differ');groups.append(g)
 return groups
def training_rows(root,split='train'):
 require(split in ['train','validation'],'Training split');rows,identity=load_rows(root,split+'.jsonl');groups=triplets(rows);lo,hi=(0,319) if split=='train' else (320,383)
 require(all(integer(int(g[0]['world_id'][1:]),lo,hi) for g in groups),'Split world range');return groups,identity
def batch_at(groups,cursor,count,seed):
 n=len(groups);rows=[];orders={}
 for i in range(cursor,cursor+count):
  epoch=i//n
  if epoch not in orders:orders[epoch]=list(range(n));random.Random(seed+epoch).shuffle(orders[epoch])
  rows.extend(groups[orders[epoch][i%n]])
 return rows
def public_rows(root,split):
 require(split in ['validation','test','heldout_wrapper'],'Public split');rows,identity=load_rows(root,'public-problems.jsonl');rows=[r for r in rows if r['split']==split]
 for row in rows:require(set(row)=={'id','world_id','split','task','dsl','query','wrapper','text'} and row['text']==row['wrapper']+'\n'+row['dsl']+'\nQ '+row['query'],'Public fields')
 return rows,identity
def requests(rows,limit,modes):
 require(integer(limit,1,len(rows)) and (modes=='all' or modes in codec.MODES),'Request limit/modes');selected=list(codec.MODES) if modes=='all' else [modes]
 return [{'id':r['id']+'-'+mode,'question_id':r['id'],'world_id':r['world_id'],'task':r['task'],'mode':mode,'prefix':codec.prompt(r['text'],mode)} for r in rows[:limit] for mode in selected]
