"""Corruptions rehash the outer manifest, so semantic checks must still reject."""
from pathlib import Path
import itertools,json,shutil,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/161-shop-count';REF=L/'reference-run'
sys.path.insert(0,str(L))
from common import read,rows,identity,canonical,digest
from oracle import interpret
BASE=R/'tmp/shop-count-cpu-v1/controls-v1';BASE.mkdir(parents=True);(D/'controls').mkdir()
def write(p,x):p.write_text(canonical(x)+'\n',encoding='utf8',newline='\n')
def writerows(p,x):p.write_text(''.join(canonical(r)+'\n' for r in x),encoding='utf8',newline='\n')
def change_rows(p,name,change):
 x=rows(p/name);change(x);writerows(p/name,x)
def change_json(p,name,change):
 x=read(p/name);change(x);write(p/name,x)
def duplicate_key(p):
 f=p/'scores.json';s=f.read_text('utf8');f.write_text('{"kind":"duplicate",'+s[1:],encoding='utf8')
def raw_number(p,new):
 f=p/'scores.json';s=f.read_text('utf8');assert '"accuracy":1.0' in s;f.write_text(s.replace('"accuracy":1.0','"accuracy":'+new,1),encoding='utf8')
def missing_file(p):
 f=p/'answers.jsonl';target=p.parent/(p.name+'-answers.saved');assert f.resolve().is_relative_to(BASE.resolve()) and target.resolve().is_relative_to(BASE.resolve());f.rename(target)
def duplicate_input(p):
 x=rows(p/'problems.jsonl');x[2]['tokens']=x[0]['tokens'];x[2]['input_sha256']=x[0]['input_sha256'];writerows(p/'problems.jsonl',x)
def consistent_new_world(p):
 problems=rows(p/'problems.jsonl');worlds=rows(p/'worlds.jsonl');seen={x['input_sha256'] for x in problems}
 for wi,w in enumerate(worlds):
  pair=problems[2*wi:2*wi+2];info=interpret(pair[0]['tokens']);zone=1-info['query_zone'];positions=info['flag_positions'][zone]
  # For a relevant pair the other zone is unmodified; permuting it preserves all four rules and all answer metadata.
  if w['change']!='relevant':continue
  for a,b in itertools.combinations(positions,2):
   if pair[0]['tokens'][a]==pair[0]['tokens'][b]:continue
   new=[]
   for old in pair:
    t=old['tokens'][:];t[a],t[b]=t[b],t[a];new.append((t,digest(t)))
   if any(h in seen for t,h in new):continue
   for old,(t,h) in zip(pair,new):old.update(tokens=t,input_sha256=h)
   w['pair_sha256']=digest(sorted(h for t,h in new));writerows(p/'problems.jsonl',problems);writerows(p/'worlds.jsonl',worlds);return
 raise AssertionError('no valid permutation found')
cases=[
 ('missing-answer',lambda p:change_rows(p,'answers.jsonl',lambda x:x.pop()),'record counts'),
 ('extra-prediction',lambda p:change_rows(p,'predictions.jsonl',lambda x:x.append(x[0])),'record counts'),
 ('wrong-answer',lambda p:change_rows(p,'answers.jsonl',lambda x:x[0].update(count=-1)),'independent answer'),
 ('wrong-prediction',lambda p:change_rows(p,'predictions.jsonl',lambda x:x[0].update(prediction=32)),'independent rule outcome'),
 ('small-denominator',lambda p:change_json(p,'scores.json',lambda x:x['rows'][0].update(examples=5631,accuracy=5632/5631)),'all score fields'),
 ('boolean-score',lambda p:change_json(p,'scores.json',lambda x:x['rows'][0].update(accuracy=True)),'all score fields'),
 ('boolean-token',lambda p:change_rows(p,'problems.jsonl',lambda x:x[0]['tokens'].__setitem__(0,True)),'token integer'),
 ('boolean-prediction',lambda p:change_rows(p,'predictions.jsonl',lambda x:x[0].update(prediction=True)),'prediction count token'),
 ('split-leak',lambda p:change_rows(p,'problems.jsonl',lambda x:x[0].update(split='test')),'membership'),
 ('pair-reassignment',lambda p:change_rows(p,'worlds.jsonl',lambda x:x[0].update(ids=['w0000-0','w0001-1'])),'world schedule'),
 ('wrong-shop',lambda p:change_rows(p,'worlds.jsonl',lambda x:x[0].update(changed_shop=(x[0]['changed_shop']+1)%4)),'single controlled flag change'),
 ('wrong-predicate',lambda p:change_rows(p,'answers.jsonl',lambda x:x[0].update(predicate=3)),'independent answer'),
 ('duplicate-input',duplicate_input,'duplicate input'),
 ('wrong-teacher',lambda p:change_json(p,'mechanisms.json',lambda x:x['groups'][5]['stages'][1].update(teacher='medium-recovered')),'frozen mechanism contract'),
 ('lossless-norm-claim',lambda p:change_json(p,'mechanisms.json',lambda x:x['groups'][3].update(lossless_RMSNorm_claim=True)),'frozen mechanism contract'),
 ('drop-image-separators',lambda p:change_json(p,'mechanisms.json',lambda x:x['groups'][8]['cases'][-1].update(language_tokens=3025)),'frozen mechanism contract'),
 ('fake-training-scores',lambda p:change_json(p,'scores.json',lambda x:x.update(kind='trained_Ministral_scores')),'all score fields'),
 ('duplicate-JSON-key',duplicate_key,'duplicate JSON key'),('NaN',lambda p:raw_number(p,'NaN'),'non-finite JSON constant'),
 ('numeric-overflow',lambda p:raw_number(p,'1e999'),'non-finite JSON number'),
 ('blank-row',lambda p:(p/'answers.jsonl').write_bytes((p/'answers.jsonl').read_bytes()+b'\n'),'empty JSONL row'),
 ('missing-file',missing_file,'exact output files'),('extra-file',lambda p:(p/'extra.json').write_text('{}'),'exact output files'),
 ('source-identity',lambda p:change_json(p,'manifest.json',lambda x:x['sources']['run.py'].update(sha256='0'*64)),'sources mismatch'),
 ('fully-consistent-new-world',consistent_new_world,'frozen data identity')]
records=[]
for name,mutation,expected in cases:
 p=BASE/name;shutil.copytree(REF,p);before={f.name:identity(f) for f in p.iterdir()};mutation(p)
 manifest=read(p/'manifest.json')
 for member in manifest['outputs']:
  if (p/member).exists():manifest['outputs'][member]=identity(p/member)
 write(p/'manifest.json',manifest)
 result=subprocess.run([sys.executable,'-B','-X','utf8',str(L/'verify_saved.py'),str(p)],capture_output=True,text=True,encoding='utf8')
 (D/'controls'/(name+'.log')).write_text(result.stdout+result.stderr,encoding='utf8',newline='\n')
 after={f.name:identity(f) for f in p.iterdir()}
 record={'case':name,'exit_code':result.returncode,'expected_message':expected,'observed':(result.stdout+result.stderr).strip(),
  'output_manifest_rehashed':True,'changed_members':{n:{'before':before.get(n),'after':after.get(n)} for n in sorted(set(before)|set(after)) if before.get(n)!=after.get(n)}}
 records.append(record);assert result.returncode==1 and expected in result.stderr,record
before={f.name:identity(f) for f in REF.iterdir()}
for name,args,expected in [('refuse-existing',[str(L/'run.py'),'--output',str(REF)],'output already exists'),
 ('refuse-optimized-run',['-O',str(L/'run.py'),'--output',str(BASE/'optimized-run')],'optimized Python'),
 ('refuse-optimized-verify',['-O',str(L/'verify_saved.py'),str(REF)],'optimized Python')]:
 result=subprocess.run([sys.executable,'-B','-X','utf8',*args],capture_output=True,text=True,encoding='utf8')
 (D/'controls'/(name+'.log')).write_text(result.stdout+result.stderr,encoding='utf8',newline='\n')
 assert result.returncode==1 and expected in result.stderr,(name,result.stdout,result.stderr)
 records.append({'case':name,'exit_code':result.returncode,'observed':result.stderr.strip()})
assert before=={f.name:identity(f) for f in REF.iterdir()} and not (BASE/'optimized-run').exists()
with (D/'controls-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump({'passed':True,'negative_cases':len(records),'semantic_output_mutations':len(cases),'records':records,'reference_unchanged':True},f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'passed':True,'negative_cases':len(records),'reference_unchanged':True}))
