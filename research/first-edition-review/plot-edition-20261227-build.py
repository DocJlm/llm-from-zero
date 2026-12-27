"""Build and loopback-test one isolated candidate. Never deploy. Keep immutable phase receipts."""
from importlib import import_module
from pathlib import Path
import shutil
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

SELF=Path(__file__).resolve()
project=import_module('plot-edition-20261227-project')
b=project.b
prev=b.prev
py=[sys.executable,'-B','-X','utf8']


def main(logs,lint):
    root,header=project.locate(logs)
    evidence=read(logs/'projection.json')
    assert digest(lint)==b.step.ship.LINTER_SHA and evidence['driver']==digest(Path(project.__file__))
    assert evidence['owner']==header['owner']
    tip=evidence['projection']['source']
    assert evidence['projection']['strict'] and header['private']==project.PIN
    assert not (logs/'build.json').exists() and shutil.disk_usage(logs).free>4_000_000_000
    prev.verify(root,tip)
    tasks={}
    def run(name,args,extra=None):
        saved=logs/(name+'-success.json')
        if not saved.exists():
            path=logs/(name+'.log')
            if path.exists():
                failed=logs/(name+'-attempt-'+digest(path)[:16]+'.log')
                if failed.exists():raise ValueError('repeated failure '+name)
                path.rename(failed)
            value=prev.command(root,logs,name,args,extra)
            write(saved,dict(commit=tip,**value))
        result=read(saved)
        assert result.pop('commit')==tip and result['log']==digest(logs/(name+'.log')) and result['exit']==0
        tasks[name]=result

    npm=shutil.which('npm.cmd')
    assert npm
    run('install',[npm,'ci','--offline','--ignore-scripts','--no-audit','--no-fund','--registry=https://registry.npmjs.org'])
    lock=read(root/'package-lock.json')['packages']
    installed=read(root/'node_modules/.package-lock.json')['packages']
    assert digest(root/'package-lock.json')==b.base.prior['build']['runs']['install']['lock']
    assert len(installed)==249
    assert all((obj['version'],obj['integrity'])==(lock[k]['version'],lock[k]['integrity']) for k,obj in installed.items())
    run('catalog',['node','scripts/build-catalog.mjs'])
    prev.verify(root,tip)
    # This frozen revision pins the author release table even when the
    # projection has preserved four independent history rows. Keep the real
    # failing test as a release blocker. The build is for local diagnosis.
    import subprocess
    import time
    table=root/project.MANIFEST
    author=digest(ROOT/project.MANIFEST)
    actual=digest(table)
    assert author=='d0899014a75f54616b704cc599f6fa75b8ffee42367caafacf34b1ec6a608b67'
    assert actual=='295b1fdf19bdcde32ee0c51bda1fdc718108fa090c62b6db67f5a20edb8f5df5'
    assert table.read_bytes()==project.next_manifest(root)
    testlog=logs/'tests.log'
    diagnostic=logs/'frozen-tests.json'
    if not diagnostic.exists():
        if testlog.exists():
            testlog.rename(logs/('first-tests-'+digest(testlog)[:16]+'.log'))
        start=time.monotonic()
        with testlog.open('xb') as f:
            check=subprocess.run(['node','--test','--test-concurrency=2','tests/*.test.mjs'],
                                 cwd=root,env=prev.clean_env(),stdout=f,stderr=subprocess.STDOUT)
        write(diagnostic,dict(commit=tip,exit=check.returncode,log=digest(testlog),
                              seconds=round(time.monotonic()-start,1)))
    failure=read(diagnostic)
    assert failure['commit']==tip and failure['log']==digest(testlog) and failure['exit']==1
    tasks['tests']=failure
    text=(logs/'tests.log').read_text('utf8').splitlines()
    assert all('# '+k in text for k in ['tests 821','pass 820','fail 1','cancelled 0','skipped 0','todo 0'])
    bad,=[line for line in text if line.startswith('not ok ')]
    assert bad.endswith(' - all revised sidecars and the two warehouse download tables identify their own bytes')
    assert "  actual: '"+actual+"'" in text and "  expected: '"+author+"'" in text
    assert any('reader-revisions.test.mjs:78:12' in t for t in text)
    blocker=dict(test=bad,reader=actual,expectedAuthor=author,needsRetest=True)
    print('local rehearsal only',blocker,flush=True)
    run('publish',py+['-m','unittest','discover','-s','publishing'])
    text=(logs/'publish.log').read_text('utf8')
    assert 'Ran 28 tests' in text and text.strip().endswith('OK')
    run('records',py+['scripts/verify-records.py'])
    text=(logs/'records.log').read_text('utf8')
    assert tip in text and '4205' in text and '读者副本' in text
    prev.verify(root,tip)
    run('bundle',['node','--max-old-space-size=5760','--max-semi-space-size=8',
                  'scripts/stage-pages.mjs',prev.PREVIEW],
        dict(LLM_BOOK_REVIEW_DIR=str(logs),GOMAXPROCS='3',GOMEMLIMIT='480MiB',RAYON_NUM_THREADS='3'))
    site,=logs.glob('pages-*')
    manifest=read(site/'manifest.json')
    assert manifest['tag']==prev.PREVIEW and not manifest['uploaded'] and len(manifest['release'])==29
    prev.verify(root,tip)
    package=logs/'package'
    run('prepare',py+['publishing/prepare.py',str(site),'--source',tip,'--out',str(package)])
    proof=read(package/'receipt.json')
    assert proof['commit']==tip and proof['rehearsal'] and not proof['uploaded']
    assert proof['site']['pages']==560 and proof['site']['local']==171 and proof['site']['remote']==29
    assert proof['repository']['routes']>=560 and not proof['repository']['fixed_revisions']
    assert proof['gzip_sha256']==b.stream_digest(package/proof['package'])
    assert proof['manifest_sha256']==digest(site/'manifest.json')
    run('receive',py+['publishing/check_local.py',str(site),str(package),str(lint)])
    result=read(package/'transport.json')
    assert result['prepared']==proof and not result['uploaded']
    assert result['read_back']==proof['tree_deployed'] and result['local_http_responses']==30
    assert result['transferred']==proof['gzip_bytes']+proof['trees']['release']['bytes'] and result['tests']==28
    prev.verify(root,tip)
    record=dict(**evidence,source=tip,private=project.PIN,builder=digest(SELF),installed=len(installed),
                actions=tasks,uploaded=False,heapMiB=5760,tests=820,totalTests=821,failedTests=1,blocker=blocker,
                publishing=28,manifest=proof['manifest_sha256'],transport=result)
    write(logs/'finished.json',record)
    (logs/'finished.json').replace(logs/'build.json')
    print('prepared',tip,record['manifest'],flush=True)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    b.repo.last.shell()
    main(*(Path(s).resolve(strict=True) for s in sys.argv[1:]))
