"""Compare the same C01 facts across Lab84, 85, and 86. Replay answer-only checks with an explicit stop."""
from pathlib import Path
from importlib.metadata import version
from part11_proof import ROOT,HERE,sha,digest,read,save
import json,re

SELF=Path(__file__).resolve()
if not __debug__:raise ValueError("Enable assertions")

from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import sys,subprocess
PIN='b188025af478ba7c356998bcc3593b544b9c4dd8'
NAME='application-retrieval'
PATH=f'docs/public/labs/{NAME}/{NAME}.zip'
from part11_proof import git
raw=git(PIN,PATH)
archive=dict(path=PATH,sha256=sha(raw),bytes=len(raw))
assert archive['sha256']+'  '+PATH[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
with ZipFile(BytesIO(raw)) as z:
    names=z.namelist()
    assert len(raw)==6212021 and len(names)==len(set(names))==1238 and z.testzip() is None
    assert all(n.startswith(NAME+'/') and '..' not in n and re.fullmatch('[A-Za-z0-9_./-]+',n) and '//' not in n for n in names)
    files={n[len(NAME)+1:]:z.read(n) for n in names if n.startswith((NAME+'/labs/85-structured-output/',NAME+'/labs/84-prompt-assembly/',NAME+'/labs/86-limited-tools/'))}
sources={k:sha(b) for k,b in files.items()}
def checked(top,*args):
    p=subprocess.run([sys.executable,'-B','-X','utf8',*args],cwd=top,capture_output=True,encoding='utf8',timeout=120)
    if p.returncode:raise RuntimeError((p.stdout+p.stderr)[-1200:])
    return p.stdout,p.stderr
def write(top):
    for k,b in files.items():
        p=top/k
        assert p.resolve().is_relative_to(top)
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(b)

assert len(sources)==246
def load_obj(key):
    return json.loads(files['labs/'+key])
prompt=load_obj('84-prompt-assembly/input.json')
structure=load_obj('85-structured-output/task.json')
tools=load_obj('86-limited-tools/task.json')
card=load_obj('86-limited-tools/cards.json')['C01']['card-v1']
identity=prompt['current_material']
assert identity['id']==structure['material']['id']==tools['card_id']==card['card_id']=='C01'
assert identity['version']==structure['material']['version']==tools['card_version']==card['version']=='card-v1'
assert identity['text']=='记录卡 C01（card-v1）：\n'+card['text']
assert structure['material']['text']==card['text']
for i in range(3):
    pair=load_obj(f'84-prompt-assembly/results/reference-v1/V{i}.messages.json')
    assert pair[1]['content'].count(identity['text'])==1
record=card['record']
assert structure['rule']=={k:record[k] for k in ('loss','initial_w','target','learning_rate')}|{'batch_recorded':False}
assert record['batch_size'] is record['data_source'] is None
g=2*(record['initial_w']-record['target'])
w=record['initial_w']-record['learning_rate']*g
assert g==w==4
tasks=[prompt['task']['id'],structure['task_id'],tools['task_id']]
assert tasks==['PROMPT-C01','STRUCT-C01','TOOLS-C01']
run='86-limited-tools/results/reference-v1/'
outputs={}
with TemporaryDirectory(prefix='answers-') as tmp:
    root=Path(tmp).resolve()
    module=root/'validate.py'
    module.write_bytes(files['labs/85-structured-output/validate.py'])
    assert version('jsonschema')=='4.26.0'
    sys.path.insert(0,str(root))
    import validate
    assert Path(validate.__file__)==module
    validator=validate.Draft202012Validator(load_obj('85-structured-output/schema.json'))
    for summary in load_obj(run+'report.json')['summaries']:
        ident=summary['run_id']
        c=load_obj(run+'cases/'+ident+'.json')
        for e in c['events']:
            if e['kind']!='final':continue
            original=files['labs/'+run+e['raw']['path']]
            assert sha(original)==e['raw']['sha256']
            full=json.loads(original)
            assert full['kind']=='final'
            key=b'"answer":'
            assert original.count(key)==1 and original.endswith(b'}}')
            raw=original.split(key)[1][:-1]
            assert json.loads(raw)==full['answer']
            check=validate.inspect_answer(raw,'stop',validator,structure)
            assert not check['deliverable'] and check['layers']['schema']['status']=='passed'
            assert ident not in outputs
            outputs[ident]=dict(answer=sha(raw),proposal=sha(original),lookup=full['lookup_call_id'],
                business=check['layers']['business']['status'],content=check['application_state'],
                code=e['code'],run=c['run_status'])
assert not root.exists()
assert len(outputs)==9
x,y=outputs['T01-run-1'],outputs['T28-run-1']
assert x['proposal']!=y['proposal'] and x['answer']==y['answer']
assert y['lookup']=='call_missing' and y['code']=='answer_evidence_missing'
assert x['content']==y['content']==outputs['T31-run-1']['content']=='needs_human_review'
assert x['run']==outputs['T31-run-1']['run']=='needs_human_review'
assert [k for k,v in outputs.items() if v['business']=='failed']==['T29-run-1','T30-run-1']
assert [k for k,v in outputs.items() if v['run']=='answer_rejected']==['T28-run-1','T29-run-1','T30-run-1']
assert all(v['content']==('needs_human_review' if v['business']=='passed' else 'content_rejected') for v in outputs.values())
pages={}
for i,slug in enumerate(['application-client','organizing-prompts','structured-output','limited-tools']):
    path='docs/zh-cn/course/15-applications/'+slug+'.md'
    text=(ROOT/path).read_text('utf8')
    if i==0:
        assert '包里问的是“梯度是不是每次都指向最低点”' in text and '初值是 5，学习率是 0.25' in text
    else:
        assert card['text'] in text
    if i==3:assert '只给 Lab85' in text and 'call_missing' in text
    pages[path]=digest(ROOT/path)
save(SELF,dict(pin=PIN,pages=pages,archive=archive,tasks=tasks,material=card['text'],gradient=g,updated=w,
               cases=outputs,synthetic_event='stop',model_execution=False,validator=sha(files['labs/85-structured-output/validate.py'])))
