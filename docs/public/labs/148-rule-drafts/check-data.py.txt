import argparse,collections
from common import new_dir,load_rows,read_json,write_json,require,digest,file_sha
import codec,oracle
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--data',required=True);ap.add_argument('--out',required=True);args=ap.parse_args();out=new_dir(args.out)
 worlds,_=load_rows(args.data,'worlds.jsonl');public,identity=load_rows(args.data,'public-problems.jsonl');answers,_=load_rows(args.data,'answers.jsonl');train,_=load_rows(args.data,'train.jsonl');val,_=load_rows(args.data,'validation.jsonl')
 require(len(worlds)==512 and len(public)==3072 and len(answers)==3072,'Counts');require(len(train)==5760 and len(val)==1152,'Training counts')
 w={r['world_id']:r for r in worlds};p={r['id']:r for r in public};a={r['id']:r for r in answers};require(len(w)==512 and len(p)==3072 and len(a)==3072,'Unique IDs');require(set(p)==set(a),'Answer identity')
 semantic={};tasks=collections.Counter();hist=collections.Counter();maxima={m:{'prompt':0,'target':0,'total':0} for m in codec.MODES};question_keys={};expected={};na=0
 for row in worlds:
  require(row['semantic_sha256']==digest(row['dsl']),'World hash');require(row['semantic_sha256'] not in semantic,'Duplicate world');semantic[row['semantic_sha256']]=row['split'];oracle.parse_world(row['dsl'])
 for row in public:
  require(set(row)=={'id','world_id','split','task','dsl','query','wrapper','text'},'Public fields');world=w[row['world_id']];require(row['split']==world['split'] and row['dsl']==world['dsl'],'World split');require(row['text']==row['wrapper']+'\n'+row['dsl']+'\nQ '+row['query'],'Public text')
  gold=oracle.solve(row['dsl'],row['query']);label=a[row['id']];require(all(gold[k]==label[k] for k in ['answer','certificates','prefix_events']),'Generator/oracle disagreement '+row['id']);tasks[row['task']]+=1;hist[gold['prefix_events']]+=1
  if row['task']=='MISSING':require(gold['answer']=='NA' and row['query'].startswith('CURRENT ') and 'MISSING' not in row['text'],'Missing answer/task-name leakage');na+=1
  qkey=digest([row['dsl'],row['query']]);require(qkey not in question_keys or question_keys[qkey]==row['split'],'Cross-split question');question_keys[qkey]=row['split']
  for mode in codec.MODES:
   ip=codec.prompt(row['text'],mode);target=codec.target(gold['certificates'][mode],gold['answer'],mode);result=codec.parse(target,mode);require(result['answer']==gold['answer'] and result['certificate']==gold['certificates'][mode],'Protocol roundtrip')
   for k,value in [('prompt',len(ip)),('target',len(target)),('total',len(ip)+len(target))]:maxima[mode][k]=max(maxima[mode][k],value)
   if row['split'] in ['train','validation']:expected[row['id']+'-'+mode]={'id':row['id']+'-'+mode,'question_id':row['id'],'world_id':row['world_id'],'mode':mode,'input_ids':ip,'target_ids':target}
 for name,items,split in [('train',train,'train'),('validation',val,'validation')]:
  require(len({x['id'] for x in items})==len(items),'Duplicate sample')
  for sample in items:require(sample==expected[sample['id']] and p[sample['question_id']]['split']==split,'Training sample identity')
 require(all(n==512 for n in tasks.values()) and len(tasks)==6,'Task balance');require(max(x['total'] for x in maxima.values())<=1024 and max(x['target'] for x in maxima.values())<=256,'Length limit')
 report={'passed':True,'dataset_identity':identity,'worlds':512,'independent_questions':3072,'teacher_protocol_outputs':9216,'training_samples_verified':len(train)+len(val),'task_counts':dict(tasks),'prefix_lengths':dict(sorted(hist.items())),'max_lengths':maxima,'missing_NA':na,'missing_task_name_in_model_input':False,'cross_split_world_duplicates':0,'cross_split_question_duplicates':0,'source':{'oracle.py':file_sha(oracle.__file__),'codec.py':file_sha(codec.__file__)},'models_run':False};write_json(out/'results.json',report);print(report)
if __name__=='__main__':main()
