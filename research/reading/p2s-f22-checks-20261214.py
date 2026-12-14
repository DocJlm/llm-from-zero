"""Reconcile one source-identified exercise with its starter and replay the two original test lists."""
from collections import Counter
from hashlib import sha1, sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import ast
import json
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
COURSE = ROOT/'.references/datawhalechina/learn-python-the-smart-way-v2'
REFERENCE = ROOT/'.references/p2s-week1-20261214'
PIN = '9c683d7209e03a55fe6fba55a713c4cbfbd855f3'
URL = 'https://www.cs.cmu.edu/~112-f22/notes/'
LINTER = 'cs112_f22_week1_linter.py'
CHECKS = {
    'hw1.html':'b8a6b06a04d42d7cc1cff51e5782e0e44a9e4cec9c0ad61febe2bf652d3e1b58',
    'hw1.py':'087e0b543f898ccee20d5e9cbd6ad5b8a7777c70022068c329bb3cf48b3ac419',
    LINTER:'6a14b7fa729111fd1f3ee6de5ec3df568655ac0840ca1736f2874ab1150c3f99',
}
PINS = {'homework/hw1.py':'44b3dfd56fe09a9a2f3fee4b355f31e32be487c9',
        'docs/Reference/reference.md':'46f20f51e06b58eff82ef8a39a63f07e0abc522f',
        'docs/Schedule/schedule.md':'5fdefdf2a669e4e254211430f04cdd663428de59'}

RUN = """
import ast,sys,json,math,io,contextlib,platform,struct
from pathlib import Path
sys.path.insert(0,'.')
import hw1
code=Path('hw1.py').read_bytes()
points={n.lineno for n in ast.walk(ast.parse(code)) if isinstance(n,ast.Assert)}
visits=[]
names=[]
def trace(frame,event,arg):
    if frame.f_globals is hw1.__dict__:
        if event=='call' and frame.f_code.co_name.startswith('test'):
            names.append(frame.f_code.co_name)
        if event=='line' and frame.f_lineno in points:
            visits.append(frame.f_lineno)
    return trace
stream=io.StringIO()
try:
    with contextlib.redirect_stdout(stream):
        sys.settrace(trace)
        hw1.main()
finally:
    sys.settrace(None)
assert 'Linting... Passed!' in stream.getvalue()
other={}
for name in ['testSetKthDigit','testNearestOdd','testColorBlender','testBonusPlayThreeDiceYahtzee']:
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            getattr(hw1,name)()
    except (AssertionError,NameError) as exc:
        other[name]=type(exc).__name__
    else:
        raise AssertionError(name)
plus=[]
for args in [(3.0,1),('3',1),(3,1.0)]:
    try:
        actual=hw1.pascalsTriangleValue(*args)
    except Exception as exc:
        actual=type(exc).__name__
    plus.append([args,actual])
errors=[]
for i in range(61):
    for j in range(i+1):
        a=hw1.pascalsTriangleValue(i,j)
        b=math.comb(i,j)
        if a!=b:
            errors.append([i,j,a,b])
assert errors
print(json.dumps(dict(python=platform.python_version(),bits=8*struct.calcsize('P'),
    provided_lint=True,called=names,unique_assert_lines=sorted(set(visits)),assert_events=len(visits),
    extra_test_calls=other,invalid_args=plus,integer_inputs=sum(range(1,62)),
    first_mismatch=errors[0],differences=len(errors),nested_circles=hw1.circlesIntersect(1,1,5,2,1,2))))
"""


def digest(file):
    return sha256(file.read_bytes()).hexdigest()


def evidence(path):
    return dict(sha256=digest(path),bytes=path.stat().st_size,lines=len(path.read_bytes().splitlines()))


def analyze(program):
    module = ast.parse(program)
    defs = [f for f in module.body if isinstance(f,ast.FunctionDef)]
    tests = {f.name:f for f in defs if f.name.startswith('test') and f.name!='testAll'}
    names = {f.name:f for f in defs}
    active = [expr.value.func.id for expr in names['testAll'].body]
    body = {name:ast.dump(f) for name,f in tests.items()}
    counts = {name:sum(isinstance(n,ast.Assert) for n in ast.walk(f)) for name,f in tests.items()}
    lines = sorted(n.lineno for k in active for n in ast.walk(tests[k]) if isinstance(n,ast.Assert))
    placeholders = [f.name for f in defs if len(f.body)==1 and isinstance(f.body[0],ast.Return)
                    and isinstance(f.body[0].value,ast.Constant) and f.body[0].value.value==42]
    return body,dict(counts=counts,active=active,assertions=len(lines),lines=lines,
                     repeated=[name for name,count in Counter(f.name for f in defs).items() if count>1],
                     unchanged_placeholders=placeholders)


def run(other):
    assert __debug__
    for name,sha in CHECKS.items():
        assert digest(REFERENCE/name)==sha
    for name,blob in PINS.items():
        data=(COURSE/name).read_bytes()
        assert sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==blob
    html=(REFERENCE/'hw1.html').read_text(encoding='utf8')
    assert set(re.findall(r'''href\s*=\s*['"]([^'"]+\.py)['"]''',html))=={'hw1.py',LINTER}
    assert all(s in html for s in ('numberOfPoolBallRows','nearestOdd','colorBlender'))
    ids=re.findall(r'/datawhale_p2s/homework/([a-z0-9]{24})',(COURSE/'docs/Schedule/schedule.md').read_text(encoding='utf8'))
    assert len(set(ids))==6
    local=(COURSE/'homework/hw1.py').read_bytes()
    template=(REFERENCE/'hw1.py').read_bytes()
    assert not any(key.encode() in local+template+html.encode() for key in ids)
    original,starter=analyze(template)
    seen,course=analyze(local)
    assert original==seen and len(original)==12 and sum(course['counts'].values())==108
    assert template[template.index(b'def testDistance'):template.index(b'def testAll')]==local[local.index(b'def testDistance'):local.index(b'def testAll')]
    assert (len(starter['active']),starter['assertions'])==(11,83)
    assert (len(course['active']),course['assertions'])==(8,55)
    results=[]
    with TemporaryDirectory() as tmp:
        directory=Path(tmp)
        (directory/LINTER).write_bytes((REFERENCE/LINTER).read_bytes())
        (directory/'hw1.py').write_bytes(local)
        for python in (sys.executable,other):
            output=subprocess.run([python,'-I','-B','-S','-X','utf8','-c',RUN],cwd=directory,capture_output=True,timeout=30)
            if output.returncode:
                raise RuntimeError(output.stderr.decode('utf8','replace').splitlines()[-1])
            r=json.loads(output.stdout)
            assert r['called']==['testAll',*course['active']]
            assert r['unique_assert_lines']==course['lines'] and r['assert_events']==55
            assert Counter(r['extra_test_calls'].values())=={'AssertionError':3,'NameError':1}
            results.append(r)
    assert len({x['python'] for x in results})==2
    assert all(results[0][k]==results[1][k] for k in results[0] if k not in ('python','bits'))
    return dict(program=digest(Path(__file__)),datawhale_commit=PIN,
                files={k:dict(**evidence(COURSE/k),blob=v) for k,v in PINS.items()},
                external={k:dict(**evidence(REFERENCE/k),url=URL+k) for k in CHECKS},
                same_test_definitions=12,starter=starter,course=course,execution=results,
                exercise_ids_matched=0,accessed_hydro_questions=False,new_datawhale_full_reads=0,
                attempted_submission=False)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    result=run(sys.argv[1])
    (ROOT/'research/manifests'/Path(__file__).with_suffix('.json').name).write_bytes(
        (json.dumps(result,indent=2,ensure_ascii=False)+'\n').encode())
    print({k:v for k,v in result['execution'][0].items() if k not in ('called','unique_assert_lines')})
