"""Check both public distributions of the practice audit with the same boundary inputs."""
from hashlib import sha256
from importlib import import_module
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import ROOT,HERE,read,write,digest

SELF=Path(__file__).resolve()
builder=import_module('notebook-state-pack')
PUBLIC=ROOT/'docs/public'
SHEET=PUBLIC/'labs/archive-checksums.txt'
CREDITS=PUBLIC/'notices/experiment-packages.txt'
NOTE=builder.PUBLIC
START=PUBLIC/'labs/first-four-labs/first-four-labs.zip'
ARCHIVED='2acfcdca7d4bf712e69ac260528e4af1b072ba3b'
OLD='c49b6f4aa5e1f0ff114bf3b7b2571f275356e2380791c750ae73131edd305fc2'


def identity(blob):
    return sha256(blob).hexdigest()


def lab04(z):
    names=[s for s in z.namelist() if not s.endswith('/') and 'labs/04-practice-audit/' in s]
    files={s[s.index('labs/04-practice-audit/'):]:z.read(s) for s in names}
    assert len(names)==len(files)==9
    return files


def confirm_contents(z,expected):
    raw=lab04(z)
    assert raw==expected
    return {p:identity(data) for p,data in raw.items()}


def review(new,old):
    expected=builder.contents()
    assert identity(old)==OLD
    assert builder.encode(expected)==new
    with ZipFile(BytesIO(old)) as a,ZipFile(BytesIO(new)) as b,ZipFile(START) as c:
        assert not any(z.testzip() for z in (a,b,c))
        assert a.namelist()==b.namelist()==sorted('notebook-state/'+p for p in expected)
        changed=[n for n in a.namelist() if a.read(n)!=b.read(n)]
        assert [Path(k).name for k in changed]==['README.md','practice_tools.py','test_audit.py']
        files={p:v for p,v in expected.items() if p.startswith('labs/04-practice-audit/')}
        shared=confirm_contents(b,files)
        assert shared==confirm_contents(c,files)
        for n in b.namelist():
            assert b.read(n)==expected[n.removeprefix('notebook-state/')]
        stale=lab04(a)
        assert set(stale)==set(files)
        assert {p for p in stale if stale[p]!=files[p]}=={n.split('/',1)[1] for n in changed}
    return dict(changes=changed,shared=shared,files=len(expected),
                notebook=identity(expected['labs/06-notebook-state/practice-notebook.ipynb']))


def replay(blob,old):
    with TemporaryDirectory(prefix='book-audit-') as temp:
        home=Path(temp)
        with ZipFile(BytesIO(blob)) as z:
            for file,raw in lab04(z).items():
                target=home/file
                assert target.resolve().is_relative_to(home)
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(raw)
        folder=home/'labs/04-practice-audit'
        def execute(args):
            return subprocess.run([sys.executable,'-B','-X','utf8',*args],
                cwd=folder,check=True,capture_output=True,encoding='utf8',timeout=40)
        test=execute(['-m','unittest','discover'])
        size=int(re.search(r'Ran (\d+) tests?',test.stderr)[1])
        assert size>0 and test.stderr.strip().endswith('OK')
        default=json.loads(execute(['audit.py']).stdout)['summary']
        assert default['total_correct']==28 and default['total_questions']==40 and default['met_count']==2
        samples=[]
        count=10**17
        for rate,threshold in [(0.8,8*10**16),(0.5,5*10**16),(1.0,count)]:
            for delta in [-1,0]:
                line=dict(id='boundary',learner='甲',question_count=count,correct=threshold+delta)
                (folder/'case.jsonl').write_text(json.dumps(line)+'\n','utf8')
                record=json.loads(execute(['audit.py','--input','case.jsonl','--target-rate',str(rate)]).stdout)
                summary=record['summary']
                assert summary['accuracy']==rate
                assert summary['met_count']==int(old or delta==0)
                samples.append(dict(target=rate,offset=delta,shown=summary['accuracy'],passed=summary['met_count']))
    assert not home.exists()
    return dict(digest=identity(blob),tests=size,default=default,boundaries=samples)


def main(rebuild):
    prior=subprocess.check_output(['git','cat-file','blob',ARCHIVED],cwd=ROOT)
    assert identity(prior)==OLD
    fresh=builder.encode(builder.contents())
    evidence=review(fresh,prior)
    new=identity(fresh)
    if rebuild:
        assert digest(NOTE)==OLD
        for file in (SHEET,CREDITS):
            raw=file.read_bytes()
            assert raw.count(OLD.encode())==1
        NOTE.write_bytes(fresh)
        for file in (SHEET,CREDITS):
            file.write_bytes(file.read_bytes().replace(OLD.encode(),new.encode()))
    assert NOTE.read_bytes()==fresh
    affected={}
    rows=SHEET.read_text('utf8').splitlines()
    assert len(rows)==200
    for row in rows:
        h,key=row.split('  ',1)
        path=PUBLIC/key
        with ZipFile(path) as z:
            names=[n for n in z.namelist() if 'labs/04-practice-audit/' in n or n.endswith('/practice_tools.py')]
            if names:
                assert h==digest(path)
                assert confirm_contents(z,{k:(ROOT/k).read_bytes() for k in evidence['shared']})==evidence['shared']
                affected[key]=h
    assert set(affected)=={p.relative_to(PUBLIC).as_posix() for p in [START,NOTE]}
    for key,h in affected.items():
        assert '◆ '+Path(key).name+'\n  ZIP SHA-256  '+h+'\n  教材路径  '+key+'\n' in CREDITS.read_text('utf8')
    runs=[replay(data,old) for data,old in [(prior,True),(NOTE.read_bytes(),False),(START.read_bytes(),False)]]
    assert runs[1]['boundaries']==runs[2]['boundaries'] and runs[1]['tests']==runs[2]['tests']
    result=dict(program=digest(SELF),builder=digest(Path(builder.__file__)),python=sys.version.split()[0],
        old_blob=ARCHIVED,scanned=len(rows),downloads=affected,contents=evidence,runs=runs)
    write(SELF.with_suffix('.json'),result)
    print(affected,[(r['tests'],[v['passed'] for v in r['boundaries']]) for r in runs])


if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in ([],['--rebuild']):
        raise SystemExit('Enable assertions. Use --rebuild only against the recorded old package.')
    main(sys.argv[1:]==['--rebuild'])
