"""Build only the isolated receiver. Success receipts are local to its temporary directory."""
from importlib import import_module
from pathlib import Path
import os
import shutil
import sys
from part17_reader_zip import HERE,ROOT,digest,read,write

check=import_module('reader-supplements-20261228-check')
driver=import_module('reader-standalone-20261228')
prev,h,p,git=driver.prev,driver.h,driver.p,driver.git
SELF=Path(__file__).resolve()
PIN=driver.PIN
py=[sys.executable,'-B','-X','utf8']


def receiver(work):
    report=read(work/'integrity.json')
    repo=work/'reader'
    assert report['independent'] and report['strict'] and report['private']==PIN
    assert report['driver']==digest(driver.SELF) and report['blocked']==34
    assert not git(repo,'remote') and not (repo/'.git/objects/info/alternates').exists()
    assert git(repo,'rev-parse','HEAD').decode().strip()==report['candidate']
    return repo,report


def select(work,old):
    repo,report=receiver(work)
    tip=report['candidate']
    files=p.step.files(repo,tip)
    changes=h.his.transitions(git(ROOT,*h.his.RAW[:-1],driver.source.rec.AUTHOR+'..'+PIN))
    assert len(changes)==5 and changes[-1][0]==PIN
    names=check.select(repo,old,files,changes)
    assert len(names)>=9409
    selected=driver.source.builder.selector.checkout(repo,old,files,names,tip)
    assert selected['selected']==len(names) and selected['selected']+selected['skipped']==len(files)
    assert not any((repo/n).exists() for n in h.pr.clips)
    assert digest(repo/p.MANIFEST)==driver.BEFORE['table']
    assert digest(repo/h.pr.voice.ZIP)==h.pr.voice.CURRENT
    table=p.a.v.table(git(repo,'show',tip+':'+p.a.v.TABLE))
    records=p.a.v.verify(table,p.a.v.load(repo,tip,table))
    assert records==h.proof['build']['difference']['records']
    assert records['version']=='reader' and records['paths']==4205
    prev.verify(repo,tip)
    write(work/'selected.json',dict(tip=tip,files=selected,records=records,driver=digest(SELF),
                                    selector=digest(check.SELF),checkout=digest(driver.source.builder.selector.SELF)))
    print('isolated checkout',len(names),selected['bytes'],flush=True)


def stage(work,lint,cpu):
    repo,report=receiver(work)
    tip=report['candidate']
    selection=read(work/'selected.json')
    assert selection['tip']==tip and selection['driver']==digest(SELF)
    assert digest(lint)==h.b.step.ship.LINTER_SHA
    assert not (work/'build.json').exists()
    prev.verify(repo,tip)
    tasks={}

    def action(key,command,env=None):
        log=work/(key+'.log')
        success=work/(key+'-ok.json')
        if not success.exists():
            if log.exists():
                other=work/(key+'-attempt-'+digest(log)[:16]+'.log')
                assert not other.exists()
                log.rename(other)
            receipt=prev.command(repo,work,key,command,env)
            write(success,dict(**receipt,tip=tip,driver=digest(SELF)))
        entry=read(success)
        assert entry['driver']==digest(SELF) and entry['tip']==tip and entry['exit']==0 and entry['log']==digest(log)
        tasks[key]=entry
        return log.read_text('utf8','replace')

    action('install',[shutil.which('npm.cmd'),'ci','--offline','--ignore-scripts','--no-audit','--no-fund'])
    lock=read(repo/'package-lock.json')['packages']
    installed=read(repo/'node_modules/.package-lock.json')['packages']
    assert digest(repo/'package-lock.json')==h.b.base.prior['build']['runs']['install']['lock']
    assert len(installed)==249
    assert all((v['version'],v['integrity'])==(lock[k]['version'],lock[k]['integrity']) for k,v in installed.items())
    action('catalog',['node','scripts/build-catalog.mjs'])
    prev.verify(repo,tip)
    assert digest(repo/p.MANIFEST)==driver.BEFORE['table']
    lines=action('tests',['node','--test','--test-concurrency=2','--test-reporter=tap','tests/*.test.mjs']).splitlines()
    assert all('# '+k in lines for k in ['tests 889','pass 889','fail 0','cancelled 0','skipped 0','todo 0'])
    passes=read(HERE/'reader-paired-20261228.json')['previous']['build']['rechecked']
    for text in passes:
        assert sum(s.startswith('ok ') and s.endswith(' - '+text) for s in lines)==1,text
    for marker in ('Lab94 新任务的三种写法','从组件实际显示的原文','第 1310 课区分访问地址',
                   'offline additions match release bytes','browser and CPU evidence identify exactly',
                   'only the four exact earlier downloads','all revised sidecars'):
        assert sum(s.startswith('ok ') and marker in s for s in lines)==1,marker
    samples=action('origins',py+['-I','-S','scripts/verify-sample-origins.py'])
    assert all(k in samples for k in ('204','195','62','29','94','D03-0011','128','156'))
    action('voice',py+['research/first-edition-review/voice-distribution-20261228.py'])
    assert read(work/'voice.log')['zip']==h.pr.voice.CURRENT and read(work/'voice.log')['members']==118
    messages=action('messages',[str(cpu),'-I','-B','-X','utf8','research/first-edition-review/message-visibility-20261228.py'])
    assert digest(repo/'research/first-edition-review/message-visibility-20261228.json') in messages
    notices=action('notices',py+['scripts/experiment-notices.py'])
    assert '201 Counter' in notices and 'history 20' in notices
    result=action('publish',py+['-m','unittest','discover','-s','publishing'])
    assert 'Ran 28 tests' in result and result.strip().endswith('OK')
    result=action('records',py+['scripts/verify-records.py'])
    assert tip in result and '4205' in result and '读者副本' in result
    prev.verify(repo,tip)
    assert shutil.disk_usage(work).free>4_000_000_000
    action('bundle',['node','--max-old-space-size=5760','--max-semi-space-size=8','scripts/stage-pages.mjs',prev.PREVIEW],
           dict(LLM_BOOK_REVIEW_DIR=str(work),GOMAXPROCS='3',GOMEMLIMIT='480MiB',RAYON_NUM_THREADS='3'))
    site,=work.glob('pages-*')
    manifest=read(site/'manifest.json')
    assert manifest['tag']==prev.PREVIEW and not manifest['uploaded'] and len(manifest['release'])==29
    assert manifest['releaseBytes']==738928461
    prev.verify(repo,tip)
    package=work/'package'
    action('prepare',py+['publishing/prepare.py',str(site),'--source',tip,'--out',str(package)])
    proof=read(package/'receipt.json')
    assert proof['commit']==tip and proof['rehearsal'] and not proof['uploaded']
    assert proof['site']['pages']==560 and proof['site']['local']==172 and proof['site']['remote']==29
    assert proof['repository']['routes']>=560 and not proof['repository']['fixed_revisions']
    assert proof['gzip_sha256']==h.b.stream_digest(package/proof['package'])
    assert proof['manifest_sha256']==digest(site/'manifest.json')
    action('receive',py+['publishing/check_local.py',str(site),str(package),str(lint)])
    transport=read(package/'transport.json')
    assert transport['prepared']==proof and not transport['uploaded']
    assert transport['read_back']==proof['tree_deployed'] and transport['local_http_responses']==30
    assert transport['transferred']==proof['gzip_bytes']+proof['trees']['release']['bytes'] and transport['tests']==28
    prev.verify(repo,tip)
    record=dict(source=tip,private=PIN,builder=digest(SELF),installed=len(installed),actions=tasks,
                selection=selection,uploaded=False,tests=889,publishing=28,manifest=proof['manifest_sha256'],
                transport=transport,heapMiB=5760)
    write(work/'finished-build.json',record)
    (work/'finished-build.json').replace(work/'build.json')
    print('verified build and local transmission',tip,record['manifest'],flush=True)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    h.b.repo.last.shell()
    work,old,lint,cpu=[Path(n).resolve(strict=True) for n in sys.argv[1:]]
    assert work==driver.directory(work)
    if not (work/'selected.json').exists():
        select(work,old)
    stage(work,lint,cpu)
