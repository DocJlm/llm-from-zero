"""Exercise the committed reader command and two lessons on both sides, without a full checkout."""
from hashlib import sha256
from importlib import import_module,util
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

tail=import_module('reader-profile-tail-20261230')
proj=tail.m
git=tail.git
scan=tail.scan
SELF=Path(__file__).resolve()
TOOL='scripts/verify-profile-copies.py'
FIG='research/draw-training-profiler.py'
TRACE='labs/67-training-profiling/results/trace-recovery-v1/report.json'
ITEM='labs/67-training-profiling/results/reference-v1/report.json'
TESTS=['tests/training-rates.test.mjs','tests/failure-evidence.test.mjs']
NOTE='research/reading/ppo-course-saved-verification-path-failure.md'
DATA='docs/.vitepress/theme/data/'
ROWS=['package.json',TOOL,FIG,TRACE,ITEM,NOTE,tail.TABLE,*TESTS,
      'docs/zh-cn/labs/failure-evidence.md',
      'labs/66-training-execution/results/reference-v1/observed.json',
      'labs/68-activation-recompute/results/reference-v1/report.json',
      'labs/119-failure-evidence/interpret_v2.py',
      'research/first-edition-review/part17-lab119-precision.json']
ROWS+=['research/first-edition-review/part12-'+s+'.json' for s in ('archives','bundle')]
ROWS+=['docs/zh-cn/course/12-training-systems/'+s+'.md'
       for s in ('training-memory-lifecycle','training-profiling','activation-recompute')]
ROWS+=[DATA+s+'.json' for s in ('failure-evidence-examples','failure-intervals-v2','training-rates')]
ROWS+=['docs/.vitepress/theme/utils/'+s+'.mjs' for s in ('training-rates','failure-evidence')]


def refuse(f,*args):
    try:f(*args)
    except ValueError:return
    raise AssertionError('Expected rejection')


def controls(repo,pin,key):
    spec=util.spec_from_file_location('profile_check',ROOT/TOOL)
    tool=util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    tool.ROOT=repo
    raw=git(repo,'show',pin+':'+tool.TABLE)
    refuse(tool.table,raw+b' ')
    index=tool.table(raw)
    items=list(tool.source_bytes(tool.locate(pin,index)))
    assert tool.verify(index,items)==key and len(items)==346
    refuse(tool.verify,index,items[:-1])
    refuse(tool.verify,index,items+items[:1])
    p=items[0][0]
    refuse(tool.verify,index,[(p,'0'*64)]+items[1:])
    mixed=index[p]['reader' if key=='author' else 'author']
    refuse(tool.verify,index,[(p,mixed)]+items[1:])
    return index


def run(work,src,pin,key):
    index=controls(src,pin,key)
    print('checked records',key,flush=True)
    names=ROWS+[r['path'] for r in json.loads(git(src,'show',pin+':'+DATA+'failure-evidence-examples.json'))['sources']]
    assert len(set(names))==len(names)
    with TemporaryDirectory(dir=work) as folder:
        root=Path(folder).resolve(strict=True)
        private=root/'test.git'
        private.mkdir()
        git(private,'init','--quiet','--bare','--initial-branch=check')
        alternate=(src/'.git' if src==ROOT else src)/'objects'
        assert alternate.is_dir()
        with (private/'objects/info/alternates').open('xb') as f:f.write((alternate.as_posix()+'\n').encode())
        git(private,'update-ref','refs/heads/check',pin)
        assert not git(private,'remote')
        env=dict(os.environ,GIT_DIR=str(private),GIT_NO_LAZY_FETCH='1',GIT_ALLOW_PROTOCOL='file')
        grouped={}
        for row in git(src,'ls-tree','-r','-z',pin,'--',*names).split(b'\0'):
            if not row:continue
            meta,name=row.split(b'\t')
            grouped.setdefault(meta.split()[2].decode(),[]).append(name.decode())
        assert sorted(n for items in grouped.values() for n in items)==sorted(names)
        for oid,kind,raw in scan.stream(private,sorted(grouped)):
            assert kind=='blob'
            for n in grouped[oid]:
                path=root/n
                assert path.resolve().is_relative_to(root)
                path.parent.mkdir(parents=True,exist_ok=True)
                with path.open('xb') as f:f.write(raw)
                if n in index:assert digest(path)==index[n][key]
        assert digest(root/TOOL)==digest(ROOT/TOOL)
        def execute(*command):
            p=subprocess.run(command,cwd=root,env=env,capture_output=True,timeout=240)
            out=(p.stdout+p.stderr).decode('utf8','replace')
            if p.returncode:raise RuntimeError(out[:900])
            return out
        info=execute(sys.executable,'-B','-X','utf8',TOOL,'--path',ITEM)
        assert pin in info and '346' in info
        assert all(index[ITEM][k] in info for k in ('author','reader'))
        assert ('作者原件' if key=='author' else '读者副本') in info.splitlines()[0]
        assert index[ITEM]['copies'][ITEM]['member'] in info
        tests=execute('node','--test','--test-reporter=tap',*TESTS)
        assert {'# tests 12','# pass 12','# fail 0','# skipped 0'}<=set(tests.splitlines())
        (root/'research/reading').mkdir(exist_ok=True)
        drawing=json.loads(execute(sys.executable,'-B','-X','utf8',FIG))
        assert drawing['source_sha256']==index[TRACE][key] and drawing['rows']==6
        assert drawing['svg_sha256']==digest(root/'docs/public/images/training-systems/profiler-t4-intervals.svg')
        drawing['png']=digest(root/'research/reading/training-systems-profiler-figure.png')
        samples={k:s['samples_ns'] for k,s in read(root/ITEM)['shapes'].items()}
        assert sorted(samples)==['T4','T8'] and all(len(v)==10 for v in samples.values())
        sig=sha256(json.dumps(samples,sort_keys=True).encode()).hexdigest()
        print('tested',key,len(names),'inputs',sig,flush=True)
    assert not root.exists()
    return dict(commit=pin,inputs=len(names),version=key,tests=12,records=len(index),negatives=5,
                drawing=drawing,samples=sig,temporaryRemoved=True)


def main(work):
    report=read(work/'tail.json')
    assert report['author']==tail.PIN and report['driver']==digest(tail.SELF)
    rows=[run(work,src,report[k],k) for src,k in [(work/'screened.git','reader'),(ROOT,'author')]]
    a,b=rows
    assert a['samples']==b['samples']
    for key in ('svg_sha256','png'):assert a['drawing'][key]==b['drawing'][key]
    return dict(rows=rows,program=digest(SELF),inputs={f:digest(ROOT/f) for f in [TOOL,FIG,*TESTS]})


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    tail.runner.h.b.repo.last.shell()
    view=tail.runner.reopen(Path(sys.argv[1]))
    write(view.parent/'both.json',main(view.parent))
