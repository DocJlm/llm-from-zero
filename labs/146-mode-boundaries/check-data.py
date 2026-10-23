import argparse,collections
from common import require,load_file,new_dir,write_json,read_json
from dataset import TASKS,SPLITS
from oracle import solve
import codec
def main():
 p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--out',required=True);a=p.parse_args();worlds,identity=load_file(a.data,'worlds.jsonl');public,_=load_file(a.data,'public-problems.jsonl');answers,_=load_file(a.data,'answers.jsonl');train,_=load_file(a.data,'train.jsonl');val,_=load_file(a.data,'validation.jsonl');answer_map={r['id']:r for r in answers};ids=[r['id'] for r in public];require(len(ids)==len(set(ids))==len(answer_map)==6144,'Problem identity');require(len(worlds)==1024 and len({w['world_id'] for w in worlds})==1024,'World identity');require(len({tuple(w[k] for k in ['a','b','c','d','bad','delta']) for w in worlds})==1024,'Duplicate integer world');require(collections.Counter(w['split'] for w in worlds)==SPLITS,'World split')
 require(len({tuple(w[k] for k in 'abcd') for w in worlds})==1024,'Duplicate base initial values');wm={w['world_id']:w for w in worlds};counts=collections.Counter();maxlen=0;prompt_splits=collections.defaultdict(set)
 for row in public:
  require(row['split']==wm[row['world_id']]['split'] and row['task'] in TASKS,'World/task');expected=solve(row['prompt']);saved=answer_map[row['id']];require(expected=={k:saved[k] for k in ['answer','certificate']},'Independent oracle mismatch');counts[row['world_id']]+=1;prompt_splits['\n'.join(row['prompt'].splitlines()[:2])].add(row['split'])
  for mode in ['fast','trace']:
   sample=codec.supervised(row['prompt'],mode,expected['answer'],expected['certificate']);maxlen=max(maxlen,len(sample['x']));parsed=codec.parse(codec.target(mode,expected['answer'],expected['certificate']),mode);require(parsed['parseable'] and parsed['answer']==expected['answer'],'Reference protocol')
 require(set(counts.values())=={6},'Six tasks per world');require(all(len(v)==1 for v in prompt_splits.values()),'Repeated prompt across splits');pub={r['id']:r for r in public}
 for split,rows in [('train',train),('validation',val)]:
  require(len(rows)==SPLITS[split]*12 and len({r['sample_id'] for r in rows})==len(rows),'Paired sample identity');groups=collections.defaultdict(list)
  for r in rows:
   require(r['split']==split and all(r[k]==pub[r['id']][k] for k in pub[r['id']]),'Training/public consistency');require(r['answer']==answer_map[r['id']]['answer'] and r['certificate']==answer_map[r['id']]['certificate'],'Training label');groups[r['id']].append(r['mode'])
  require(all(sorted(v)==['fast','trace'] for v in groups.values()),'Missing mode pair')
 require({r['world_id'] for r in train}.isdisjoint({r['world_id'] for r in val}),'Split overlap');out=new_dir(a.out);r={'passed':True,'worlds':1024,'distinct_base_initial_values':1024,'cross_split_normalized_prompt_duplicates':0,'independently_solved_problems':6144,'mode_samples_checked':12288,'training_samples':len(train),'validation_samples':len(val),'max_supervised_input_tokens':maxlen,'dataset_sha256':identity,'scope':'Deterministic generated reference answers, not neural outputs'};write_json(out/'results.json',r);print(r)
if __name__=='__main__':main()
