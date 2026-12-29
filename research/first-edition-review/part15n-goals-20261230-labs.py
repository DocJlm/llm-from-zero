from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/15-applications/delivering-a-debuggable-assistant.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')

from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import sys,subprocess
PIN='98b85f7b64967f3dc44f05bf949aa3cee39cbe6e'
NAME='assistant-workbook'
PATH=f'docs/public/labs/{NAME}/{NAME}.zip'
from part11_proof import git
raw=git(PIN,PATH)
archive=dict(path=PATH,sha256=sha(raw),bytes=len(raw))
assert archive['sha256']+'  '+PATH[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
with ZipFile(BytesIO(raw)) as z:
    names=z.namelist()
    assert len(raw)==1799022 and len(names)==len(set(names))==1057 and z.testzip() is None
    assert all(n.startswith(NAME+'/') and '..' not in n and re.fullmatch('[A-Za-z0-9_./-]+',n) and '//' not in n for n in names)
    assert sum(i.file_size for i in z.infolist())==5371410
    files={n[len(NAME)+1:]:z.read(n) for n in names if n.startswith(NAME+'/dist/') or n.endswith('/START.txt')}
sources={k:sha(b) for k,b in files.items()}

import tarfile,base64,tomllib
from collections import Counter
wheel='dist/llm_study_assistant-0.1.0.dev1-py3-none-any.whl'
source='dist/llm_study_assistant-0.1.0.dev1.tar.gz'
controllers=['part15-assistant-v9-20261230','part15-assistant-web-v9-20261230','part15-delivery-fixtures-20261230']
receipts={}
for name in controllers:
    receipt=read(HERE/(name+'.json'))
    assert receipt['pin']==PIN and receipt['archive']==archive['sha256'] and receipt['wheel']==sources[wheel]
    assert receipt['driver']==digest(HERE/(name+'.py')) and receipt['helper']==digest(HERE/'part11_proof.py')
    assert receipt['temporary_released'] and not receipt['model']
    receipts[name]=digest(HERE/(name+'.json'))
cli,web,examples=[read(HERE/(n+'.json')) for n in controllers]
assert cli['committed_revision']==1 and cli['changed_request']=='operation_conflict' and cli['same_receipt']
assert web['browser_script']==digest(HERE/(controllers[1]+'.cjs'))
assert web['operation_verified'] and web['read_only_while_serving'] and web['unchanged_after_restart'] and web['revoked']
assert [(d['phase'],d['width']) for d in web['views']]==[('write',1280),('reopen',320),('withdraw',320)]
assert all(not row['errors'] and row['disconnected'] and max(row['widths'])==0 for row in web['views'])
assert web['views'][0]['limits']==[5,160,161] and web['views'][0]['writes']==1
assert all(row['previousDenied'] for row in web['views'][1:])
assert examples['runner']==digest(HERE/(controllers[2]+'-run.py'))
assert examples['replay_exit']==examples['show_exit']==1 and examples['duplicate_bytes']==81
assert examples['edits'][-1]=='2 先查原回执' and examples['reverse'][-1]=='2 补记修订号'
commands=re.findall(r'^\x60{3}powershell\n(.+?)\n\x60{3}',page,re.M|re.S)
python=re.findall(r'^\x60{3}python\n(.+?)\n\x60{3}',page,re.M|re.S)
assert len(commands)==7 and len(python)==2
assert examples['scripts']==[sha(x.encode()) for x in [*python,*commands[-2:]]]
assert sha(commands[4].encode())==cli['command']
def units(s):return [len(s),len(s.encode('utf-16-le'))//2,len(s.encode())]
titles=[units(t) for t in ['我学AI🙂','学'*159+'🙂','学'*159+'e\u0301','学'*159+'é']]
assert titles==[[5,6,12],[160,161,481],[161,161,480],[160,160,479]]
with tarfile.open(fileobj=BytesIO(files[source])) as tar:
    cfg=tomllib.loads(tar.extractfile('llm_study_assistant-0.1.0.dev1/pyproject.toml').read().decode())
    assert 'setuptools==84.0.0' in cfg['build-system']['requires']
    assert cfg['project']['scripts']['llm-study']=='llm_study_assistant.cli:main'
    assert cfg['project']['dependencies']==['jsonschema==4.26.0']
with ZipFile(BytesIO(files[wheel])) as wh:
    def data(k):return json.loads(wh.read('llm_study_assistant/data/'+k+'.json'))
    docs={d['doc_id']:d['text'] for d in data('course-pack')['documents']}
    samples=data('replay-fixtures')['fixtures']
p=ROOT/'docs/.vitepress/theme/data/attempt-inspector.json'
cases=read(p)
assert examples['projection']==digest(p)
assert len(samples)==12 and len(cases)==13
codes=Counter()
statements={}
for sample in samples:
    k=sample['fixture_id']
    result=cases[k]
    body=base64.b64decode(sample['raw_base64'],validate=True)
    assert sha(body)==sample['raw_sha256']==result['sha256']
    assert len(body)==sample['raw_bytes']==result['size']
    assert result['mode']=='replay_fixture' and result['transport']=='not_requested'
    assert [r[0] for r in result['layers']]==['backend','parse','schema','binding','citations','current_sources']
    rejected=False
    for layer,status,code in result['layers']:
        if rejected:assert status=='not_run' and code=='previous_layer_failed'
        elif status=='rejected':
            rejected=True
            assert code==result['stop']
            codes[layer]+=1
        else:assert status=='passed'
    assert rejected!=result['draft'] and (result['status']=='completed')==result['draft']
    if k=='receipt-duplicate-key':
        assert len(body)==81 and body.count(b'"answer_type"')==2 and body.decode() in page
    if k in ('receipt-supported','receipt-contradicted'):
        c=json.loads(body)['claims'][0]
        statements[k]=[c['text'],c['citations'][0]['quote']]
        assert result['review']=='unreviewed' and result['draft']
assert codes==dict(parse=5,schema=2,citations=2)
a,b=statements.values()
assert a[0]!=b[0] and a[1]==b[1] and a[1] in docs['receipt-ack']
comparison,=re.findall(r'^\x60{3}json\n(.+?)\n\x60{3}',page,re.M|re.S)
citation=json.loads(comparison)['claims'][0]['citations'][0]
assert citation['evidence_id']=='missing-and-zero:r1:c0' and citation['quote'] in docs['missing-and-zero']
again=cases['recompute']
assert again['draft'] and again['review']=='not_applicable' and again['mode']=='extract'
assert again['sha256']!=cases['receipt-duplicate-key']['sha256']
design_path='labs/96-assistant-delivery/model-design.json'
design=json.loads(git(PIN,design_path))
assert not design['actual_execution_started'] and not design['calls_executed']
assert not design['default_execution_enabled'] and design['hf_generation']['max_new_tokens']==512
assert design['window']['operating']==design['window']['input']+design['window']['reserved_output']==8192
qs=sorted(design['cases'],key=lambda v:v['case_id'])
assert [v['case_id'] for v in qs if not v['expected_generation_requests']]==['M04','M08']
assert len(qs)==8 and len(design['profiles'])==4 and len(set(design['run_ids']))==32
assert sum(v['expected_generation_requests'] for v in qs)*4==design['planned_generation_requests']==24
distribution={}
for n in design['multi_gpu']['devices']:
    distribution[str(n)]=[sum(v['expected_generation_requests'] for v in qs[j::n]) for j in range(n)]
assert distribution=={'2':[4,2],'4':[2,2,2,0]}
for i,count in enumerate(distribution['4']):
    assert f"| {i} | {qs[i]['case_id']}、{qs[i+4]['case_id']} | {count} |" in page
extras=dict(pin=PIN,archive=archive,sources=sources,receipts=receipts,rejected=dict(codes),scores=statements,
            titles=titles,design=sha(git(PIN,design_path)),distribution=distribution)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
