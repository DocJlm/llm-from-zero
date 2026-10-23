import argparse,collections,copy
from common import load_file,read_json,require,digest,new_dir,write_json
from oracle import interpret,verify_certificate
from dataset import TASKS,SPLITS,examples,worlds
import codec
def main():
 p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--out',required=True);a=p.parse_args();out=new_dir(a.out)
 ws,_=load_file(a.data,'worlds.jsonl');rows,_=load_file(a.data,'public-problems.jsonl');labels,_=load_file(a.data,'answers.jsonl');train,_=load_file(a.data,'train.jsonl');validation,_=load_file(a.data,'validation.jsonl');manifest=read_json(__import__('pathlib').Path(a.data)/'MANIFEST.json')
 require(len(ws)==1024 and len(rows)==len(labels)==6144,'World/problem counts');require(collections.Counter(w['split'] for w in ws)==SPLITS,'World split');require(manifest['codec_sha256']==codec.IDENTITY,'Manifest/codec identity')
 unique_docs={digest(w['semantic']['documents']) for w in ws};require(len(unique_docs)==1024,'Underlying ledger worlds repeat');require(len({w['semantic_sha256'] for w in ws})==1024,'Semantic repeat')
 require(all(digest(w['semantic'])==w['semantic_sha256'] for w in ws),'Semantic hash');worldmap={w['world_id']:w for w in ws};answers={l['id']:l for l in labels};require(len(answers)==6144,'Label IDs');canonical=set();checks=0;max_input=0;max_output=0;expected_samples={};known_zero=0;first_errors=collections.Counter()
 for r in rows:
  require(set(r)=={'id','world_id','split','task','prompt'} and r['task'] in TASKS and r['split']==worldmap[r['world_id']]['split'],'Public schema/split')
  ref=interpret(r['prompt']);label=answers[r['id']];require(label['answer']==ref['answer'] and label['certificate']==ref['certificate'],'Independent label/certificate')
  require(ref['canonical_problem'] not in canonical,'Canonical duplicate prompt');canonical.add(ref['canonical_problem']);known_zero+=ref['answer']=='0'
  if r['task']=='first-error':first_errors[ref['answer']]+=1
  expected='trace' if r['task'] in ['history','first-error','cross-ledger'] else 'short';require(label['teacher_mode']==expected and label['teacher_source']=='fixed_task_dependency_rule_v1','Teacher identity')
  require(verify_certificate(r['prompt'],label['certificate']) and not verify_certificate(r['prompt'],label['certificate']+';0'),'Certificate alteration')
  for mode in ['short','trace','auto']:
   pack=codec.supervised(r['prompt'],mode,label['answer'],label['certificate'],expected);target=codec.target(mode,label['answer'],label['certificate'],expected);parsed=codec.parse(target,mode)
   require(parsed['parseable'] and parsed['answer']==ref['answer'] and parsed['mode']==(expected if mode=='auto' else mode),'Protocol target')
   chosen=expected if mode=='auto' else mode;require(parsed['certificate']==(ref['certificate'] if chosen=='trace' else ''),'Mode transcript')
   require([y for y in pack['y'] if y!=-100]==target,'Target mask');require(pack['answer_targets']==len(codec.encode(label['answer']))+2,'Answer closing/EOS supervision')
   max_input=max(max_input,len(pack['x']));max_output=max(max_output,len(target));checks+=1
   if mode=='auto':require(target[0] in [codec.SHORT,codec.TRACE] and pack['y'][len(codec.prefix(r['prompt'],mode))-1]==target[0],'Auto choice not supervised')
   expected_samples[r['id']+'/'+mode]={**r,**{k:v for k,v in label.items() if k!='id'},'sample_id':r['id']+'/'+mode,'mode':mode}
 for split,records,expected_count in [('train',train,11520),('validation',validation,2304)]:
  require(len(records)==expected_count and len({x['sample_id'] for x in records})==expected_count,'Mode sample counts')
  require(all(r['split']==split and r==expected_samples[r['sample_id']] for r in records),'Paired training/validation schema')
 require(known_zero>0 and set(first_errors)=={'0','2','6','8'},'Zero and error coverage')
 # Hand-computed fixture, independent of the generator's output values.
 sample='Ledgers\nD0:1,2|A,A,3|T,A,B,2|C,B,9|R,A,1,A|K,B,8\nD1:0,-1|S,A,3|K,A,3\nQ:X,A'
 ref=interpret(sample);require(ref['answer']=='4,3' and ref['errors']=={'D0':5,'D1':0},'Hand answer');require(ref['history']['D0']==[{'A':1,'B':2},{'A':4,'B':2},{'A':2,'B':4},{'A':2,'B':9},{'A':4,'B':9},{'A':4,'B':9}],'Hand full history')
 require(interpret(sample.rsplit('\n',1)[0]+'\nQ:M,D1,B')['answer']=='-1','Known lookup not NA');require(interpret(sample.rsplit('\n',1)[0]+'\nQ:M,D2,A')['answer']=='NA','Unknown lookup')
 bad=[sample.replace('R,A,1,A','R,A,6,A'),sample.replace('T,A,B,2','T,A,A,2'),sample.replace('A,A,3','A,A,03'),sample.replace('S,A,3','S,A,99'),sample.replace('D1:0,-1','D0:0,-1'),sample+'\nX',sample.replace('Q:X,A','Q:X,Z'),sample.replace('D1:0,-1','D1:99,-1'),sample.replace('D1:0,-1','D1:-99,-1')]
 rejects=[]
 for text in bad:
  try:interpret(text)
  except ValueError as e:rejects.append(str(e))
  else:raise AssertionError('Bad DSL accepted')
 sums=[]
 for value in [50,-50]:
  extreme=f'Ledgers\nD0:{value},{value}|K,A,{value}\nD1:0,0|K,A,0\nQ:S,D0';ref=interpret(extreme);require(ref['answer']==str(2*value),'Extreme sum');tokens=codec.target('auto',ref['answer'],ref['certificate'],'trace');require(codec.parse(tokens,'auto')['answer']==ref['answer'],'Extreme answer protocol');sums.append(ref['answer'])
 # Compare re-generated semantic records and source-observed split layout.
 require(worlds(manifest['seed'])==ws,'Deterministic world regeneration')
 r={'passed':True,'worlds':len(ws),'underlying_unique_ledger_worlds':len(unique_docs),'canonical_unique_problems':len(canonical),'independent_all_problem_checks':len(rows),'all_mode_targets_checked':checks,'train_samples':len(train),'validation_samples':len(validation),'first_error_distribution':dict(first_errors),'known_zero_answers':known_zero,'max_supervised_input_tokens':max_input,'max_target_tokens':max_output,'bad_DSL_refusals':rejects,'extreme_sum_answers':sums,'hand_history_verified':True,'teacher':'rule, not model','cross_split_duplicate_problems':0,'ledger_docs_are_same_model_sample':True};write_json(out/'results.json',r);print(r)
if __name__=='__main__':main()
