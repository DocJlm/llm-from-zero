import argparse,copy
from common import require,load_file,manifest,new_dir,write_json
from dataset import audit_prompt,TASKS
import codec
def verify(worlds,public,answers,train):
 n=len(worlds);require(n>=8 and n%8==0,'World count');wm={w['world_id']:w for w in worlds};require(len(wm)==n,'Duplicate world');ids={r['id'] for r in public};require(len(ids)==len(public)==6*n,'Public IDs/count');am={a['id']:a for a in answers};require(len(am)==len(answers) and set(am)==ids,'Answer ID coverage')
 require({w['world_id'] for w in worlds}=={f'w{i:04d}' for i in range(n)},'World identity gap')
 for i in range(n):
  w=wm[f'w{i:04d}'];expected='train' if i<n*5//8 else ['validation','test','unseen'][(i-n*5//8)//(n//8)];require(w['split']==expected,'World split mismatch')
 for r in public:
  require(set(r)=={'id','world_id','split','task','prompt'},'Public fields/answer leakage');require(r['world_id'] in wm and r['split']==wm[r['world_id']]['split'],'Cross-world split');require(r['id']==r['world_id']+'-'+str(TASKS.index(r['task'])),'Task/ID mismatch');a=am[r['id']];require(a['world_id']==r['world_id'] and a['certificate']['result']==a['answer'],'Certificate identity');require(audit_prompt(r['prompt'])==a['answer'],'Independent answer mismatch');codec.supervised(r['prompt'],a['answer'])
 expected={r['id']:{**r,'answer':am[r['id']]['answer'],'certificate':am[r['id']]['certificate']} for r in public if r['split']=='train'}
 require(len(train)==len(expected) and len({r['id'] for r in train})==len(train),'Training ID count');require({r['id']:r for r in train}==expected,'Training membership/label mismatch')
 return {'worlds':n,'problems':len(public),'train_problems':len(train),'independently_checked_answers':len(public)}
def main():
 p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--out',required=True);a=p.parse_args();groups=[load_file(a.data,n)[0] for n in ['worlds.jsonl','public-problems.jsonl','answers.jsonl','train.jsonl']];result=verify(*groups);bad=[]
 for name,mutation in [
 ('duplicate_world',lambda x:x[0].append(copy.deepcopy(x[0][0]))),('public_answer',lambda x:x[1][0].update(answer='7')),('wrong_answer',lambda x:x[2][0].update(answer='999')),('train_test_swap',lambda x:x[3][0].update(split='test')),('wrong_certificate',lambda x:x[2][0]['certificate'].update(result='999')),('duplicate_public',lambda x:x[1].append(copy.deepcopy(x[1][0]))),('missing_answer',lambda x:x[2].pop()),('missing_train',lambda x:x[3].pop()),('public_split',lambda x:x[1][0].update(split='unseen'))]:
  x=copy.deepcopy(groups);mutation(x)
  try:verify(*x);raise AssertionError('Accepted '+name)
  except ValueError:bad.append(name)
 for prompt,answer,context in [('x','',256),('x'*300,'1',256),('x','1',1)]:
  try:codec.supervised(prompt,answer,context);raise AssertionError('Accepted invalid example')
  except ValueError:pass
 validation=load_file(a.data,'validation.jsonl')[0];am={r['id']:r for r in groups[2]};expected=[{**r,'answer':am[r['id']]['answer'],'certificate':am[r['id']]['certificate']} for r in groups[1] if r['split']=='validation'];require(validation==expected,'Validation labels/split mismatch')
 out=new_dir(a.out);write_json(out/'results.json',{'passed':True,**result,'negative_cases':bad,'codec_negative_cases':3,'isolated_validation_problems':len(validation),'dataset_sha256':load_file(a.data,'train.jsonl')[1]});print(result)
if __name__=='__main__':main()
