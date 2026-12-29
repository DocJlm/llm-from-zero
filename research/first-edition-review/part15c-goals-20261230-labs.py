from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/15-applications/structured-output.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')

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
    files={n[len(NAME)+1:]:z.read(n) for n in names if n.startswith((NAME+'/labs/85-structured-output/',NAME+'/research/first-edition-review/part15-structured-record/')) or n.endswith('/part15-structured-check.py')}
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

from decimal import Decimal
from importlib.metadata import version
from itertools import product
from copy import deepcopy
chapter='labs/85-structured-output'
support='research/first-edition-review/'
sub=support+'part15-structured-record/'
decimals=read(ROOT/'docs/.vitepress/theme/data/field-evidence.json')
blocks=re.findall(r'\x60{3}json\n(.*?)\x60{3}',page,re.S)
assert len(blocks)==12
for k in (4,5,10,11):
    assert json.loads(blocks[k],object_pairs_hook=list)==[('updated_w',4),('updated_w',5)]
assert len(sources)==79
with TemporaryDirectory(prefix='fields-') as tmp:
    top=Path(tmp).resolve()
    write(top)
    for key in sources:
        if key.startswith(support):assert digest(ROOT/key)==sources[key]
    lab=top/chapter
    versions=dict(r.split('==') for r in (lab/'requirements.txt').read_text('utf8').splitlines() if r)
    assert len(versions)==5 and all(version(k)==v for k,v in versions.items())
    _,log=checked(top,'-m','unittest','discover','-s',chapter,'-p','test_validate.py','-v')
    assert 'Ran 6 tests ' in log and log.strip().endswith('OK')
    out=lab/'results/my-first-run'
    checked(top,chapter+'/validate.py','--out',str(out.relative_to(top)))
    previous=lab/'results/reference-v1'
    report=read(out/'report.json')
    old=read(previous/'report.json')
    assert report.keys()==old.keys() and all(v==old[k] for k,v in report.items() if k!='created_utc')
    assert len(report['artifacts'])==63
    for item in report['artifacts']:
        p=out/item['file']
        assert digest(p)==item['sha256'] and p.stat().st_size==item['bytes']
        assert p.read_bytes()==(previous/item['file']).read_bytes()
    assert report['case_count']==29 and report['layer_counts']['schema']==dict(passed=10,failed=7,not_checked=12)
    for r in report['cases']:
        rec=read(out/r['case_file'])
        assert not rec['deliverable'] and rec['layers']['human_review']['status']=='not_checked'
        assert rec['application_state']==r['application_state']
        assert r['layers']=={k:v['status'] for k,v in rec['layers'].items()}
    assert (out/'raw/F01.txt').read_bytes()==(out/'raw/F19.txt').read_bytes()
    assert [r['case_id'] for r in report['cases'] if r['application_state']=='needs_human_review']==['F01','F12','F25','F27']
    code,=re.findall(r'\x60{3}python\n(.*?)\x60{3}',page,re.S)
    (top/'read_gradient.py').write_text(code,'utf8')
    printed,_=checked(top,'read_gradient.py')
    sys.path.insert(0,str(lab))
    import validate
    assert Path(validate.__file__).parent==lab
    schema=read(lab/'schema.json')
    assert schema==json.loads(blocks[6]) and len(schema['required'])==7
    validator=validate.Draft202012Validator(schema)
    validator.check_schema(schema)
    task=read(lab/'task.json')
    base=(out/'raw/F01.txt').read_text('utf8')
    assert json.loads(base)==json.loads(blocks[0])
    variations=[]
    for d in decimals:
        token=d['token']
        given=base.replace('"gradient":4,','"gradient":'+token+',')
        normal=json.loads(given)['gradient']
        exact=json.loads(given,parse_float=Decimal)['gradient']
        assert d==dict(token=token,usual=repr(normal),exact=str(exact),passed=normal==4,equal=exact==4)
        inspected=validate.inspect_answer(given.encode(),'stop',validator,task)
        state=inspected['application_state']
        assert state==('needs_human_review' if normal==4 else 'content_rejected')
        variations.append(state)
    assert printed.splitlines()==[' '.join(str(d[k]) for k in ('token','usual','passed','equal')) for d in decimals]
    assert sum(d['passed']!=d['equal'] for d in decimals)==2
    # Exercise the two conditional branches, including booleans and decimals.
    branches=[]
    for status,value,needed in product(['unknown','known'],[None,0,1,1.0,1.5,True,'1'],[None,'',' ','批次记录']):
        test=json.loads(base)
        test['batch']=dict(status=status,value=value,needed_record=needed)
        expect=value is None and bool(needed) if status=='unknown' else type(value) in (int,float) and value==1 and needed is None
        assert validator.is_valid(test)==expect
        branches.append(expect)
    assert len(branches)==56 and sum(branches)==4
    for k in ('material_id','material_version','gradient','updated_w','schema_version','calculation','batch'):
        test=json.loads(base)
        del test[k]
        assert not validator.is_valid(test)
    assert not validator.is_valid(dict(json.loads(base),extra=True))
    output,_=checked(top,support+'part15-structured-check.py')
    checks=json.loads(output)
    assert checks==read(top/(sub+'checks.json'))
    plan=read(top/(sub+'plan.json'))
    assert plan['attempts_per_setting']==1 and plan['order']==list(checks)
    requests=plan['requests']
    assert requests['schema']['response_format']['json_schema']['schema']==schema
    assert requests['schema-short']==dict(requests['schema'],max_tokens=24)
    responses={}
    for key,r in checks.items():
        req=requests[key]
        assert req['messages']==requests['plain']['messages']
        assert req['max_tokens']==(24 if key=='schema-short' else 256)
        raw=read(top/(sub+key+'.json'))
        assert raw['http']==200 and raw['condition']==key
        choice,=json.loads(raw['body'])['choices']
        txt=choice['message']['content']
        assert sha(txt.encode())==r['answer_sha256'] and choice['finish_reason']==r['finish_reason']
        responses[key]=dict(text=txt,**r)
    assert checks['schema']==checks['json-object']
    assert [(e['observed'],e['expected']) for e in checks['schema']['failures']]==[('card-v1','C01'),('v1','card-v1'),(.25,4),(5,4)]
    assert checks['schema-short']['state']=='incomplete'
assert not top.exists()
cases={}
for prefix,keep_one in product(['','un','k'],[0,1]):
    options=[]
    for frag,weight in zip(['unknown','known','banana'],[3,2,5]):
        text='{"batch_status":"'+prefix+frag+'"}'
        legal=json.loads(text)['batch_status'] in ('known','unknown')
        kept=not keep_one or weight==5
        options.append(dict(text=text,legal=legal,kept=kept,weight=weight))
    z=sum(r['weight'] for r in options if r['legal'] and r['kept'])
    for r in options:
        r['probability']=float(F(r['weight'] if r['kept'] and r['legal'] else 0,z)) if z else None
    cases[f'{prefix}-{keep_one}']=dict(mass=z/10,rows=options)
assert [r['probability'] for r in cases['-0']['rows']]==[.6,.4,0]
assert cases['un-0']['rows'][1]['probability']==1 and sum(o['mass']==0 for o in cases.values())==4
extras=dict(archive=archive,pin=PIN,sources=sources,tests=6,environment=report['environment'],
    application=report['application_counts'],layers=report['layer_counts'],artifacts=len(report['artifacts']),
    decimal_states=variations,listing=sha(code.encode()),schema_branches=branches,
    scores=dict(decimals=decimals,responses=responses))
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
