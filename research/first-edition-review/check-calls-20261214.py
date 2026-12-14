"""Replay the lesson's pasted block and measure actual grading calls from the public Lab83 ZIP."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import re
import subprocess
import sys

from part17_reader_zip import HERE,ROOT,read,write,digest

PAGE=ROOT/'docs/zh-cn/course/02-computer-python/exceptions-and-debugging.md'
SCORING=ROOT/'docs/zh-cn/course/14-evaluation-reliability/scoring-text-and-code.md'
ARCHIVE=ROOT/'docs/public/labs/evaluation-reliability/evaluation-reliability.zip'
LAB='labs/83-text-code-scoring'
TRACE="""
import json,sys
from copy import deepcopy
from pathlib import Path
sys.path.insert(0,'.')
import scoring
fixture=json.loads(Path('fixtures.json').read_bytes())
events=[]
def trace(frame,event,arg):
    if event=='call' and frame.f_code is scoring.grade_code.__code__:
        d=frame.f_locals
        events.append([d['implementation_id'],d['test']['id']])
    return trace
sys.setprofile(trace)
try:
    result=scoring.run_fixture(fixture)
    count=len(events)
    refused=[]
    for ids in (['C01','C02','C03'],['C01','C02','C03','C03'],['C01','C03','C02','C04'],[]):
        clone=deepcopy(fixture)
        clone['code_task']['suites'][1]['test_ids']=ids
        try:
            scoring.run_fixture(clone)
        except ValueError as e:
            assert 'second suite' in str(e)
            refused.append(ids)
        else:
            raise AssertionError('damaged list accepted')
        assert len(events)==count
finally:
    sys.setprofile(None)
print(json.dumps(dict(events=events,code=result['code'],refused=refused)))
"""


def call(python,folder,args,expected=0):
    p=subprocess.run([python,'-I','-B','-S','-X','utf8',*args],cwd=folder,capture_output=True,
                     encoding='utf8',timeout=30)
    assert p.returncode==expected,(p.returncode,p.stderr.splitlines()[-1:])
    return p


def lesson(python,folder):
    text=PAGE.read_text(encoding='utf8').split('{#missing-test-call}',1)[1].split('\n## ',1)[0]
    raw,=re.findall(r'~~~python\n(.*?)\n~~~',text,re.S)
    assert raw.count('\ncheck_full()\n')==1 and raw.count('return count // 4')==1
    tail=raw.replace('\ncheck_full()\n','\ncheck_full()\ncheck_extra()\n')
    fixed=tail.replace('return count // 4','return (count + 3) // 4')
    assert 'return (count + 3) // 4' in text
    rows=[]
    for name,code,status,expected in [('original',raw,0,['检查整页','检查结束']),
                                      ('call_both',tail,1,['检查整页','检查多出的一题']),
                                      ('repair',fixed,0,['检查整页','检查多出的一题','检查结束'])]:
        entry=folder/'check_calls.py'
        entry.write_bytes((code+'\n').encode())
        p=call(python,folder,[entry.name],status)
        assert p.stdout.splitlines()==expected
        if status:
            assert p.stderr.splitlines()[-1]=='AssertionError: 第五题没地方放'
        else:
            assert not p.stderr
        for opt in ('-O','-OO'):
            stop=call(python,folder,[opt,entry.name],1)
            assert not stop.stdout and stop.stderr.splitlines()[-1]=='RuntimeError: 请用普通模式运行检查'
        rows.append(dict(mode=name,exit=status,output=expected,sha256=digest(entry)))
    body=fixed+'\nfor n in range(4097):\n    full,left=divmod(n,4)\n    assert pages(n)==full+int(left>0)\n'
    call(python,folder,['-c',body])
    return dict(variants=rows,optimized_rejections=6,boundaries=4097)


def score(python,folder):
    report=folder/'new-report.json'
    exec_code="import sys,runpy;sys.path.insert(0,'.');runpy.run_path('run_lab.py',run_name='__main__')"
    call(python,folder,['-c',exec_code,'--out',report.name])
    actual=read(report)
    stored=read(folder/'results/reference-v1/report.json')
    for key in ('text','code','source_identities','fixture_version'):
        assert actual[key]==stored[key]
    probe=json.loads(call(python,folder,['-c',TRACE]).stdout)
    assert probe['code']==actual['code'] and len(probe['refused'])==4
    order,rows,by_id=[],[],{}
    for group in probe['code']:
        passing=[]
        for entry in group['implementations']:
            key=entry['implementation_id']
            tests=entry['tests']
            assert [r['test_id'] for r in tests]==group['test_ids']
            if entry['passed_all']:
                passing.append(key)
            for test in tests:
                order.append([key,test['test_id']])
                assert len(test['checks'])==5
                assert all(test['checks'].values())==(test['status']=='passed')
                by_id.setdefault(test['test_id'],[]).append(test['status'])
        rows.append(dict(suite=group['suite_id'],passing=passing,tests=group['test_ids']))
    assert len(order)==20 and order==probe['events']
    assert len(rows[0]['passing'])==4 and rows[1]['passing']==['comprehension','append_loop']
    assert len(by_id)==4 and all(set(by_id[k])=={'passed'} for k in ['C01','C02','C03'])
    assert by_id['C04'].count('failed_contract')==2
    return dict(python=actual['python'],suites=rows,executions=len(order),checks=len(order)*5,
                trace_sha256=sha256(json.dumps(order).encode()).hexdigest(),declined_before_grading=probe['refused'],
                stored_json_fields_compared=['text','code','source_identities','fixture_version'])


def run(other):
    chart=(ROOT/'docs/public/labs/archive-checksums.txt').read_text(encoding='utf8').splitlines()
    assert digest(ARCHIVE)+'  '+ARCHIVE.relative_to(ROOT/'docs/public').as_posix() in chart
    runs=[]
    for python in (sys.executable,other):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            files={}
            with ZipFile(ARCHIVE) as z:
                for p in z.namelist():
                    if not p.startswith('evaluation-reliability/'+LAB+'/'):
                        continue
                    name=p.split('/',1)[1]
                    dest=(root/name).resolve()
                    assert dest.is_relative_to(root) and name not in files
                    raw=z.read(p)
                    assert raw==(ROOT/name).read_bytes()
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    dest.write_bytes(raw)
                    files[name]=digest(dest)
            assert len(files)==6
            runs.append(dict(lesson=lesson(python,root),scoring=score(python,root/LAB)))
    assert runs[0]['lesson']==runs[1]['lesson']
    a,b=[r['scoring'] for r in runs]
    assert a['python']!=b['python'] and all(a[k]==b[k] for k in a if k!='python')
    return dict(script=digest(Path(__file__)),pages={p.name:digest(p) for p in (PAGE,SCORING)},
                archive=digest(ARCHIVE),members=files,observed=runs,model_calls=0)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    proof=run(sys.argv[1])
    write(Path(__file__).with_suffix('.json'),proof)
    for row in proof['observed']:
        print(row['scoring']['python'],row['scoring']['executions'],row['scoring']['checks'])
