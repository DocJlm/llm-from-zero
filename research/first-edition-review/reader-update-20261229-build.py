"""Build and exercise the projected reader worktree at one fixed revision, with no publishing."""
from importlib import import_module
from pathlib import Path
import shutil
import sys
from part17_reader_zip import HERE,ROOT,digest,read,write

SELF=Path(__file__).resolve()
change=import_module('reader-update-20261229-delta')
driver=change.driver
prev,git,h,p=driver.prev,driver.git,driver.h,driver.p
COUNT=898
PY=[sys.executable,'-B','-X','utf8']


def checked(work):
    repo=work/'reader'
    updated=read(work/'update.json')
    selected=read(work/'selected.json')
    assert selected['tip']==updated['candidate'] and updated['private']==driver.PIN
    assert updated['program']==selected['driver']==digest(change.SELF)
    assert updated['independentDelta'] and updated['borrowedBase'] and not updated['uploaded']
    assert not updated['fullIndependent'] and updated['blocked']==34 and updated['commits']==1975
    assert Path(git(repo,'rev-parse','--path-format=absolute','--git-common-dir').decode().strip()).samefile(work/'delta.git')
    assert not git(repo,'remote') and not (repo/'.references').exists()
    assert git(repo,'rev-parse','HEAD').decode().strip()==updated['candidate']
    return repo,updated,selected


def stage(work,lint,cpu):
    repo,updated,selection=checked(work)
    assert digest(lint)==h.b.step.ship.LINTER_SHA and not (work/'build.json').exists()
    tip=updated['candidate']
    assert digest(repo/p.MANIFEST)==updated['table']
    prev.verify(repo,tip)
    tasks={}
    def step(name,cmd,env=None):
        log=work/(name+'.log')
        receipt=work/(name+'-ok.json')
        if not receipt.exists():
            if log.exists():
                backup=work/(name+'-attempt-'+digest(log)[:12]+'.log')
                assert not backup.exists()
                log.rename(backup)
            stamp=prev.command(repo,work,name,cmd,env)
            write(receipt,dict(**stamp,tip=tip,program=digest(SELF)))
        result=read(receipt)
        assert result['program']==digest(SELF) and result['log']==digest(log)
        assert result['exit']==0 and result['tip']==tip
        tasks[name]=result
        return log.read_text('utf8','replace')

    step('install',[shutil.which('npm.cmd'),'ci','--offline','--ignore-scripts','--no-audit','--no-fund'])
    lock=read(repo/'package-lock.json')['packages']
    installed=read(repo/'node_modules/.package-lock.json')['packages']
    assert digest(repo/'package-lock.json')==h.b.base.prior['build']['runs']['install']['lock']
    assert len(installed)==249 and all((v['version'],v['integrity'])==(lock[k]['version'],lock[k]['integrity']) for k,v in installed.items())
    step('catalog',['node','scripts/build-catalog.mjs'])
    prev.verify(repo,tip)
    lines=step('tests',['node','--test','--test-concurrency=2','--test-reporter=tap','tests/*.test.mjs']).splitlines()
    assert all('# '+x in lines for x in [f'tests {COUNT}',f'pass {COUNT}','fail 0','cancelled 0','skipped 0','todo 0'])
    markers=['505 saved probability ties','every draw on the existing 505','505 and 1408 retain',
             'Lab28 keeps the eight-wide','one mask and two fresh masks','605 and 606 keep',
             'Nano and Flash use the two','twenty assignments can','Large 4 reader table',
             'Lab94 新任务的三种写法','从组件实际显示的原文','第 1310 课区分访问地址',
             'offline additions match release bytes','browser and CPU evidence identify exactly',
             'only the four exact earlier downloads','all revised sidecars']
    for marker in markers:
        assert sum(s.startswith('ok ') and marker in s for s in lines)==1,marker
    samples=step('origins',PY+['-I','-S','scripts/verify-sample-origins.py'])
    assert all(k in samples for k in ('204','195','62','29','94','D03-0011','128','156'))
    step('voice',PY+['research/first-edition-review/voice-distribution-20261228.py'])
    assert read(work/'voice.log')['zip']==h.pr.voice.CURRENT and read(work/'voice.log')['members']==118
    py=[str(cpu),'-I','-B','-X','utf8']
    messages=step('messages',py+['research/first-edition-review/message-visibility-20261228.py'])
    assert digest(repo/'research/first-edition-review/message-visibility-20261228.json') in messages
    notices=step('notices',PY+['scripts/experiment-notices.py'])
    assert '201 Counter' in notices and 'history 20' in notices
    result=step('publish',PY+['-m','unittest','discover','-s','publishing'])
    assert 'Ran 28 tests' in result and result.strip().endswith('OK')
    result=step('records',PY+['scripts/verify-records.py'])
    assert tip in result and '4205' in result and '读者副本' in result
    for name in ['greedy-rounding','decoder-calls','mistral-five']:
        script='research/first-edition-review/'+name+'-20261229.py'
        assert digest(repo/script)==digest(ROOT/script)
        cmd=(PY if name=='mistral-five' else py)+[script]
        step(name,cmd+(['--torch'] if name=='greedy-rounding' else []))
    prev.verify(repo,tip)
    assert shutil.disk_usage(work).free>4_000_000_000
    step('bundle',['node','--max-old-space-size=5760','--max-semi-space-size=8','scripts/stage-pages.mjs',prev.PREVIEW],
         dict(LLM_BOOK_REVIEW_DIR=str(work),GOMAXPROCS='3',GOMEMLIMIT='480MiB',RAYON_NUM_THREADS='3'))
    stage,=work.glob('pages-*')
    manifest=read(stage/'manifest.json')
    assert manifest['tag']==prev.PREVIEW and not manifest['uploaded']
    assert len(manifest['release'])==29 and manifest['releaseBytes']==738928461
    prev.verify(repo,tip)
    package=work/'package'
    step('prepare',PY+['publishing/prepare.py',str(stage),'--source',tip,'--out',str(package)])
    proof=read(package/'receipt.json')
    assert proof['commit']==tip and proof['rehearsal'] and not proof['uploaded']
    assert proof['site']['pages']==560 and proof['site']['local']==172 and proof['site']['remote']==29
    assert proof['repository']['routes']>=560 and not proof['repository']['fixed_revisions']
    assert proof['gzip_sha256']==h.b.stream_digest(package/proof['package'])
    assert proof['manifest_sha256']==digest(stage/'manifest.json')
    step('receive',PY+['publishing/check_local.py',str(stage),str(package),str(lint)])
    transport=read(package/'transport.json')
    assert transport['prepared']==proof and not transport['uploaded']
    assert transport['read_back']==proof['tree_deployed'] and transport['local_http_responses']==30
    assert transport['transferred']==proof['gzip_bytes']+proof['trees']['release']['bytes'] and transport['tests']==28
    prev.verify(repo,tip)
    result=dict(source=tip,private=driver.PIN,driver=digest(SELF),installed=len(installed),actions=tasks,
                selection=selection,uploaded=False,tests=COUNT,publishing=28,manifest=proof['manifest_sha256'],
                transport=transport,heapMiB=5760,borrowedBase=True,fullIndependent=False)
    write(work/'finished-build.json',result)
    (work/'finished-build.json').replace(work/'build.json')
    print('verified local package',tip,result['manifest'],flush=True)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    h.b.repo.last.shell()
    stage(driver.directory(sys.argv[1]),*(Path(n).resolve(strict=True) for n in sys.argv[2:]))
