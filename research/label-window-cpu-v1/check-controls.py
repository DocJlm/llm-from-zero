"""Semantic corruptions rehash their output manifest before verification."""
from pathlib import Path
import json,shutil,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/160-label-window';REF=L/'reference-run'
sys.path.insert(0,str(L))
from common import read,rows,identity,canonical,digest
from oracle import interpret
from rules import summarize
BASE=R/'tmp/label-window-cpu-v1/controls-v1';BASE.mkdir(parents=True)
def write(p,x):p.write_text(canonical(x)+'\n',encoding='utf8',newline='\n')
def writerows(p,x):p.write_text(''.join(canonical(r)+'\n' for r in x),encoding='utf8',newline='\n')
def row_change(p,name,change):
    x=rows(p/name);change(x);writerows(p/name,x)
def json_change(p,name,change):
    x=read(p/name);change(x);write(p/name,x)
def drop_first(p):row_change(p,'answers.jsonl',lambda x:x.pop(0))
def extra_prediction(p):row_change(p,'predictions.jsonl',lambda x:x.append(x[0]))
def wrong_answer(p):row_change(p,'answers.jsonl',lambda x:x[0].update(answer=14+(x[0]['answer']-13)%8))
def wrong_prediction(p):row_change(p,'predictions.jsonl',lambda x:x[0].update(prediction=None))
def remove_abstention(p):
    def change(x):
        row=next(y for y in x if y['prediction'] is None);row['prediction']=14
    row_change(p,'predictions.jsonl',change)
def bad_denominator(p):json_change(p,'scores.json',lambda x:x['rows'][0].update(examples=4223,accuracy=4224/4223))
def boolean_score(p):json_change(p,'scores.json',lambda x:x['rows'][0].update(accuracy=True))
def boolean_token(p):row_change(p,'problems.jsonl',lambda x:x[0]['tokens'].__setitem__(0,True))
def boolean_prediction(p):row_change(p,'predictions.jsonl',lambda x:x[0].update(prediction=True))
def split_leak(p):row_change(p,'problems.jsonl',lambda x:x[0].update(split='validation'))
def pair_reassignment(p):row_change(p,'worlds.jsonl',lambda x:x[0].update(ids=['w0000-0','w0001-1']))
def wrong_evidence(p):row_change(p,'answers.jsonl',lambda x:x[0].update(evidence_position=x[0]['evidence_position']+1))
def mechanism_rehash(p):json_change(p,'mechanisms.json',lambda x:x['groups'][4].update(sum_weights=0.5))
def wrong_kind(p):json_change(p,'scores.json',lambda x:x.update(kind='trained_Mistral_scores'))
def duplicate_key(p):
    f=p/'scores.json';text=f.read_text('utf8');f.write_text('{"kind":"duplicate",'+text[1:],encoding='utf8')
def nonfinite(p):
    f=p/'scores.json';text=f.read_text('utf8');f.write_text(text.replace('"accuracy":1.0','"accuracy":NaN',1),encoding='utf8')
def overflow(p):
    f=p/'scores.json';text=f.read_text('utf8');f.write_text(text.replace('"accuracy":1.0','"accuracy":1e999',1),encoding='utf8')
def blank_row(p):
    f=p/'answers.jsonl';f.write_bytes(f.read_bytes()+b'\n')
def missing_file(p):
    # Move within the verified per-case workspace, keeping the original byte evidence.
    f=p/'answers.jsonl';destination=p.parent/(p.name+'-answers.saved')
    assert f.resolve().is_relative_to(BASE.resolve()) and destination.resolve().is_relative_to(BASE.resolve())
    f.rename(destination)
def extra_file(p):(p/'unused.json').write_text('{}',encoding='utf8')
def source_identity(p):json_change(p,'manifest.json',lambda x:x['sources']['run.py'].update(sha256='0'*64))
def complete_consistent_corpus_rewrite(p):
    problems=rows(p/'problems.jsonl');answers=rows(p/'answers.jsonl');worlds=rows(p/'worlds.jsonl');pred=rows(p/'predictions.jsonl')
    row=problems[0];where=answers[0]['evidence_position']
    new=next(v for v in range(14,22) if v not in [answers[0]['answer'],answers[1]['answer']])
    row['tokens'][where]=new;row['input_sha256']=digest(row['tokens'])
    answers[0]={'id':row['id'],**interpret(row['tokens'])}
    worlds[0]['pair_sha256']=digest(sorted([problems[0]['input_sha256'],problems[1]['input_sha256']]))
    for result in pred:
        if result['id']==row['id'] and result['prediction'] is not None:result['prediction']=new
    for name,x in [('problems.jsonl',problems),('answers.jsonl',answers),('worlds.jsonl',worlds),('predictions.jsonl',pred)]:writerows(p/name,x)
    write(p/'scores.json',summarize(problems,answers,pred))

cases=[('missing-answer',drop_first,'record counts'),('extra-prediction',extra_prediction,'record counts'),
 ('wrong-answer',wrong_answer,'independent answer'),('wrong-prediction',wrong_prediction,'independent rule prediction'),
 ('fake-answer-for-abstention',remove_abstention,'independent rule prediction'),('shrunk-denominator',bad_denominator,'full denominators'),
 ('boolean-score',boolean_score,'full denominators'),('boolean-token',boolean_token,'token integer'),
 ('boolean-prediction',boolean_prediction,'predicted color integer'),('split-leak',split_leak,'problem membership'),
 ('pair-reassignment',pair_reassignment,'world schedule'),('wrong-evidence',wrong_evidence,'independent answer'),
 ('mechanism-rehashed',mechanism_rehash,'frozen mechanism answers'),('inflated-scope',wrong_kind,'full denominators'),
 ('duplicate-JSON-key',duplicate_key,'duplicate JSON key'),('NaN',nonfinite,'non-finite JSON constant'),
 ('numeric-overflow',overflow,'non-finite JSON number'),('blank-row',blank_row,'empty JSONL row'),
 ('missing-file',missing_file,'exact output files'),('extra-file',extra_file,'exact output files'),
 ('changed-source-identity',source_identity,'source identity'),('consistent-new-corpus',complete_consistent_corpus_rewrite,'frozen corpus identity')]
records=[]
for name,change,expected in cases:
    p=BASE/name;shutil.copytree(REF,p);before={f.name:identity(f) for f in p.iterdir()}
    change(p)
    manifest=read(p/'manifest.json')
    for member in manifest['outputs']:
        if (p/member).exists():manifest['outputs'][member]=identity(p/member)
    write(p/'manifest.json',manifest)
    result=subprocess.run([sys.executable,'-B','-X','utf8',str(L/'verify_saved.py'),str(p)],capture_output=True,text=True,encoding='utf8')
    log=D/'controls'/ (name+'.log');log.parent.mkdir(exist_ok=True)
    with log.open('x',encoding='utf8') as f:f.write(result.stdout+result.stderr)
    after={f.name:identity(f) for f in p.iterdir()}
    record={'case':name,'exit_code':result.returncode,'expected_message':expected,'observed':(result.stdout+result.stderr).strip(),
        'output_manifest_rehashed':True,'changed_members':{n:{'before':before.get(n),'after':after.get(n)} for n in sorted(set(before)|set(after)) if before.get(n)!=after.get(n)}}
    records.append(record)
    assert result.returncode==1 and expected in result.stderr,record
before={f.name:identity(f) for f in REF.iterdir()}
for name,cmd,expected in [
 ('refuse-existing',[str(L/'run.py'),'--out',str(REF)],'REJECTED'),
 ('refuse-optimized-run',['-O',str(L/'run.py'),'--out',str(BASE/'optimized-run')],'optimized Python'),
 ('refuse-optimized-verify',['-O',str(L/'verify_saved.py'),str(REF)],'optimized Python')]:
    result=subprocess.run([sys.executable,'-B','-X','utf8',*cmd],capture_output=True,text=True,encoding='utf8')
    assert result.returncode==1 and expected in result.stderr,(name,result.stdout,result.stderr)
    with (D/'controls'/(name+'.log')).open('x',encoding='utf8') as f:f.write(result.stdout+result.stderr)
    records.append({'case':name,'exit_code':result.returncode,'observed':result.stderr.strip()})
assert before=={f.name:identity(f) for f in REF.iterdir()}
assert not (BASE/'optimized-run').exists()
with (D/'controls-check.json').open('x',encoding='utf8') as f:
    json.dump({'passed':True,'negative_cases':len(records),'semantic_output_mutations':len(cases),'records':records,'reference_unchanged':True},f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'passed':True,'negative_cases':len(records),'reference_unchanged':True}))
