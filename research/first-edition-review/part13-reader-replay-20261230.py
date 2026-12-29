"""Read both Part XIII archives at a pinned revision. Replay small examples in isolation."""
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import platform
import re
import subprocess
import sys
from part11_proof import HERE,ROOT,git,read,sha,digest

SELF=Path(__file__).resolve()
PIN='7d1ce1af3ae40c2c604604c03ea89bdc4ef72380'
BOOK='inference-experiments'
CPU='inference-cpu-record'
EXPECTED={BOOK:(222740,38),CPU:(175819,274)}
MANIFEST=HERE/'part13-bundle.json'


def key(obj):
    return sha(json.dumps(obj,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode())


def bundle(name):
    size,count=EXPECTED[name]
    path=f'docs/public/labs/{name}/{name}.zip'
    raw=git(PIN,path)
    assert len(raw)==size
    meta=dict(path=path,sha256=sha(raw),bytes=size)
    assert meta['sha256']+'  '+path[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
    with ZipFile(BytesIO(raw)) as z:
        assert len(set(z.namelist()))==len(z.namelist())==count and z.testzip() is None
        sources={}
        for n in z.namelist():
            assert n.startswith(name+'/')
            rel=n[len(name)+1:]
            assert re.fullmatch(r'[a-zA-Z0-9_./-]+',rel) and '..' not in rel and not rel.startswith('/')
            sources[rel]=z.read(n)
    if name==BOOK:
        assert MANIFEST.read_bytes()==git(PIN,MANIFEST.relative_to(ROOT).as_posix())
        assert read(MANIFEST)==dict(archive=path,bytes=size,sha256=meta['sha256'],
                                     members={k:sha(b) for k,b in sources.items()})
    return meta,sources


def lab(files,n):
    folder,={k.split('/')[1] for k in files if k.startswith('labs/'+str(n)+'-')}
    return folder


def checked(top,*args):
    p=subprocess.run([sys.executable,'-B','-S','-X','utf8',*args],cwd=top,
                     capture_output=True,encoding='utf8',timeout=120)
    if p.returncode:raise RuntimeError((p.stdout+p.stderr)[-1800:])
    return p.stdout,p.stderr


def compare(new,old,exclude):
    assert new.keys()==old.keys() and set(exclude)<=new.keys()
    a={k:v for k,v in new.items() if k not in exclude}
    b={k:v for k,v in old.items() if k not in exclude}
    assert a==b and key(a)==key(b),[k for k in a if a[k]!=b[k]]
    return dict(matched=key(a),fields=len(a),excluded=exclude)


def replay(top,files):
    ratios={}
    for n in (77,78):
        folder='labs/'+lab(files,n)+'/'
        script,=[k for k in files if k.startswith(folder) and k.endswith('.py')]
        out='new/'+str(n)+'.json'
        checked(top,script,'--output',out)
        current=read(top/out)
        old=read(top/folder/'outputs/rational-report.json')
        assert current['implementation_sha256']==sha(files[script])
        assert current['fixture_sha256']==sha(files[folder+'fixture.json'])
        ratios[str(n)]=dict(**compare(current,old,['created_utc','python']),
                            counts=current.get('execution_counts',current.get('execution_scope')))
        if n==77:
            assert [row['weight_mse']['exact'] for row in current['paths']]==['383/3136','195/3136']
        else:
            assert current['acceptance_mass']['exact']=='7/12' and current['rejection_mass']['exact']=='5/12'
            assert current['output_distribution']==current['target_p']
    tests={}
    for n,stem,count in [(79,'verify_artifact',5),(80,'client',8),(80,'loopback',11),(81,'benchmark',8)]:
        folder='labs/'+lab(files,n)
        _,log=checked(top,'-m','unittest','discover','-s',folder,'-p','test_'+stem+'.py','-v')
        names=re.findall(r'^(test_\w+) .*? \.\.\. ok$',log,re.M)
        assert len(set(names))==len(names)==count and f'Ran {count} tests ' in log and log.strip().endswith('OK'),log[-800:]
        tests[stem]=names
    checked(top,'labs/'+lab(files,81)+'/summary.py','--run','attempt','--out','new/summary.json')
    current=read(top/'new/summary.json')
    # The public archive deliberately removes the absolute local prefix.
    assert current['attempt']==str((top/'attempt').resolve())
    current['attempt']=Path(current['attempt']).relative_to(top).as_posix()
    assert current['attempt']=='attempt'
    result=compare(current,read(top/'summary.json'),['created_utc'])
    assert current['planned_attempts']==current['protocol_completed']==len(current['tasks'])==24
    assert not current['grade_errors'] and [r['protocol_completed'] for r in current['rounds']]==[6]*4
    return dict(ratios=ratios,tests=tests,summary=dict(**result,rounds=4,records=24))


def main():
    if not __debug__ or sys.version_info[:2]!=(3,12):raise ValueError('Use Python 3.12 with assertions')
    archive,files=bundle(BOOK)
    cpu,record=bundle(CPU)
    assert not files.keys() & record.keys()
    chosen={k:v for k,v in files.items() if k.startswith(tuple('labs/'+str(i)+'-' for i in range(77,82)))}
    chosen.update({k:v for k,v in record.items() if k=='summary.json' or k.startswith('attempt/')})
    with TemporaryDirectory(prefix='inference-reader-') as d:
        top=Path(d).resolve()
        for k,data in chosen.items():
            target=(top/k).resolve()
            assert target.is_relative_to(top) and not target.exists()
            target.parent.mkdir(exist_ok=True,parents=True)
            target.write_bytes(data)
        actual=replay(top,files)
        assert all((top/k).read_bytes()==data for k,data in chosen.items())
    assert not top.exists()
    proof=dict(pin=PIN,driver=digest(SELF),helper=digest(HERE/'part11_proof.py'),manifest=digest(MANIFEST),
               archive=archive,cpu=cpu,sources=key({k:sha(v) for k,v in chosen.items()}),
               files=len(chosen),python=platform.python_version(),released=True,**actual)
    path=SELF.with_suffix('.json')
    if path.exists():assert read(path)==proof
    elif '--record' in sys.argv:
        with path.open('x',encoding='utf8',newline='\n') as f:
            f.write(json.dumps(proof,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    print(len(chosen),'inputs',len(proof['ratios']),'reports',sum(map(len,proof['tests'].values())),
          'tests',proof['summary']['records'],'archived tasks, temporary directory released')


if __name__=='__main__':
    main()
