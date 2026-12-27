"""Inspect the one scanner hit in the two new workbooks. Only use temporary copies."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import os
import subprocess
import sys
import tarfile

from part17_reader_zip import ROOT,HERE,read,digest,write

SELF=Path(__file__).resolve()
OLD='eba7d4c996b84fa71c23f0fab02a7fc504dc8fdd'
PIN='0c3f713b8b94502ca9ab081d367c033104253bfc'
NAME='llm_study_assistant-0.1.0.dev1'
MEMBER=NAME+'/tests/run_http_lifecycle.py'
PACK='docs/public/labs/assistant-workbook/assistant-workbook.zip'
HIT=[dict(paths=[PACK],member=[MEMBER],hits=[['literal_assignment',69]])]
ARCHIVES='docs/.vitepress/application-versions.json'


def raw(commit,path):
    return subprocess.check_output(['git','show',commit+':'+path],cwd=ROOT)


def sha(data):
    return sha256(data).hexdigest()


def check_packages():
    rows=json.loads(raw(PIN,ARCHIVES))
    assert len(rows)==2 and {r['path'].split('/')[-1] for r in rows}=={
        'assistant-workbook.zip','application-retrieval.zip'}
    edits=json.loads(raw(PIN,'research/first-edition-review/application-packs-20261227.json'))
    assert edits['base']==OLD and edits['index']==sha(raw(PIN,ARCHIVES))
    packs={}
    for row in rows:
        path='docs/public/'+row['path']
        left,right=raw(OLD,path),raw(PIN,path)
        assert sha(left)==row['previous'] and sha(right)==row['current'] and len(right)==row['bytes']
        name=Path(path).stem
        with ZipFile(BytesIO(left)) as before,ZipFile(BytesIO(right)) as after:
            def catalog(z):
                keys=z.namelist()
                assert len(keys)==len(set(keys)) and all(k.startswith(name+'/') for k in keys)
                assert z.testzip() is None
                return {k[len(name)+1:]:sha(z.read(k)) for k in keys}
            a,b=catalog(before),catalog(after)
            assert a.keys()<=b.keys()
            changes={k:[v,b[k]] for k,v in a.items() if b[k]!=v}
            new={k:b[k] for k in b.keys()-a.keys()}
            evidence=edits['archives'][name]
            assert changes==evidence['changed'] and new==evidence['added']
            assert not any('/results/' in k for k in changes.keys()|new.keys())
            assert len(a)-len(changes)==evidence['unchanged']
            assert len(b)==evidence['members']
            packs[name]=dict(**row,unchanged=evidence['unchanged'],added=len(new),updated=len(changes),members=len(b))
            if path==PACK:
                key=name+'/dist/'+NAME+'.tar.gz'
                blob=after.read(key)
                assert blob==before.read(key)
    return packs,blob


def check_field():
    packs,src=check_packages()
    with tarfile.open(fileobj=BytesIO(src),mode='r:gz') as tar:
        test=tar.extractfile(MEMBER).read()
        server=tar.extractfile(NAME+'/src/llm_study_assistant/server.py').read()
        assert test==raw(PIN,'labs/96-assistant-delivery/tests/run_http_lifecycle.py')
        assert server==raw(PIN,'labs/96-assistant-delivery/src/llm_study_assistant/server.py')
        assert test.splitlines()[68].strip()==b'old_token = service.capability'
        assert b'self.capability = secrets.token_urlsafe(32)' in server
        assert b'assert second.capability != old_token' in test
        assert b"expected=401, token=old_token" in test
        assert b'assert old_token not in json.dumps(record' in test
        assert b'LocalServer(("127.0.0.1", chosen)' in server
    return dict(inputs=packs,source=sha(src),test=sha(test),server=sha(server),
                match=HIT,review='runtime attribute assignment; no credential literal'),src


def check_runtime(python):
    evidence,src=check_field()
    env={k:v for k,v in os.environ.items() if k.upper() in ('SYSTEMROOT','WINDIR','PATH','TEMP','TMP','COMSPEC')}
    env.update(PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',NO_PROXY='127.0.0.1,localhost')
    with TemporaryDirectory(prefix='reader96-') as tmp:
        base=Path(tmp)
        app=base/NAME
        with tarfile.open(fileobj=BytesIO(src),mode='r:gz') as tar:
            for m in tar:
                p=PurePosixPath(m.name)
                assert p.parts[0]==NAME and not p.is_absolute() and '..' not in p.parts
                assert ':' not in m.name and '\\' not in m.name and (m.isfile() or m.isdir())
                if m.isfile():
                    target=base/p
                    assert target.resolve().is_relative_to(app)
                    target.parent.mkdir(exist_ok=True,parents=True)
                    with target.open('xb') as f:
                        f.write(tar.extractfile(m).read())
        env['PYTHONPATH']=str(app/'src')
        version=subprocess.check_output([python,'-B','-c',
                   'import importlib.metadata as m,platform; print(platform.python_version(),m.version("jsonschema"))'],
                   cwd=app,env=env).decode().split()
        assert version[1]=='4.26.0'
        out=base/'observed'
        proc=subprocess.run([python,'-B','-X','utf8',str(base/MEMBER),'--out',out],
                   cwd=app,env=env,capture_output=True,timeout=240)
        if proc.returncode:
            print('exit',proc.returncode,proc.stdout.decode('utf8','replace')[:120],flush=True)
        assert proc.returncode==0
        report=read(out/'report.json')
        assert report['passed'] and not report['model_calls']
        assert report['cases']==[{'case_id':n,'passed':True} for n in ['H01-lifecycle','H02-queue-deadline']]
        summary={}
        for case in report['cases']:
            key=case['case_id']
            data=read(out/(key+'.json'))
            assert data['passed'] and not data['model_calls']
            calls=data.get('requests',[])
            if key=='H01-lifecycle':
                assert any(c['path']=='/api/status' and c['status']==401 for c in calls)
            summary[key]=dict(passed=True,modelCalls=0,previousServiceRejected=key=='H01-lifecycle')
    assert not base.exists()
    return dict(evidence,execution=summary,versions=version,temporaryRemoved=True,
                workspace=PIN,program=digest(SELF),uploaded=False)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    result=check_runtime(str(Path(sys.argv[1]).resolve(strict=True)))
    receipt=SELF.with_suffix('.json')
    if not receipt.exists():
        write(receipt,result)
    assert read(receipt)==result
    print(result['execution'],result['versions'])
