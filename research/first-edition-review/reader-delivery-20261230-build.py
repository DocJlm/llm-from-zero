"""Build and exercise the projected reader worktree at one fixed revision, with no publishing."""
from importlib import import_module
from pathlib import Path
import json
import shutil
import sys
from part17_reader_zip import HERE,ROOT,digest,read,write

SELF=Path(__file__).resolve()
change=import_module('reader-delivery-20261230-delta')
driver=change.prior.driver
prev,git,h,p=driver.prev,driver.git,driver.h,driver.p
DECODER=change.prior.DECODER
revision=change
PY=[sys.executable,'-B','-X','utf8']


def checked(work):
    repo=work/'reader'
    updated=read(work/'update.json')
    selected=read(work/'selected.json')
    assert selected['tip']==updated['candidate'] and updated['private']==change.PIN
    assert updated['program']==selected['driver']==digest(change.SELF)
    assert updated['independentDelta'] and updated['borrowedBase'] and not updated['uploaded']
    assert not updated['fullIndependent'] and updated['blocked']==34 and updated['commits']==change.EXPECTED+change.COUNT
    assert Path(git(repo,'rev-parse','--path-format=absolute','--git-common-dir').decode().strip()).samefile(work/'incoming.git')
    assert not git(repo,'remote') and not (repo/'.references').exists()
    assert git(repo,'rev-parse','HEAD').decode().strip()==updated['candidate']
    assert updated['table']==digest(repo/p.MANIFEST)
    assert len(updated['pairs'])==change.COUNT and updated['start']==change.START
    assert updated['transportBase']==change.START and not (work/'incoming.git/objects/info/http-alternates').exists()
    assert updated['reachable']==change.trial.summary(change.run.p.repo.reachable(work/'incoming.git',updated['candidate']))
    return repo,updated,selected


def select_inputs(work,repo,tip,selection):
    # The previous full suite also selected three earlier inputs. The new PPO test opens a fourth.
    previous=import_module('reader-seventeen-20261230-inputs')
    targets=previous.EXTRA+['research/reading/ppo-course-saved-verification-path-failure.md']
    def present():
        return {r[2:] for r in git(repo,'ls-files','-t','-z').decode().split(chr(0)) if r.startswith('H ')}
    log=work/'additional.json'
    if not log.exists():
        before=present()
        assert len(before)==selection['files']['selected'] and not set(targets)&before
        assert not git(repo,'remote')
        git(repo,'sparse-checkout','add','--stdin',data=''.join('/'+p+'\n' for p in targets).encode())
        assert present()==before|set(targets)
        content={}
        for path in targets:
            file=repo/path
            assert file==file.resolve(strict=True) and file.stat().st_nlink==1
            assert file.read_bytes()==git(repo,'show',tip+':'+path)
            content[path]=digest(file)
        write(log,dict(source=tip,selected=len(before)+len(targets),inputs=content,
                       bytes=sum((repo/p).stat().st_size for p in targets)))
    checked=read(log)
    assert checked['source']==tip and checked['selected']==len(present())==selection['files']['selected']+4
    assert checked['inputs']=={p:digest(repo/p) for p in targets}
    return checked


def stage(work,lint,cpu):
    repo,updated,selection=checked(work)
    assert digest(lint)==h.b.step.ship.LINTER_SHA and not (work/'build.json').exists()
    tip=updated['candidate']
    assert digest(repo/p.MANIFEST)==updated['table']
    prev.verify(repo,tip)
    extra=select_inputs(work,repo,tip,selection)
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
    sparse=step('nonwriting',['node','scripts/build-catalog.mjs','--check-sparse'])
    assert json.loads(sparse.splitlines()[0].split('check: ')[1])==dict(current=201,fromGit=0,bytes=882863663,attachments=29)
    prev.verify(repo,tip)
    lines=step('tests',['node','--test','--test-concurrency=2','--test-reporter=tap','tests/*.test.mjs']).splitlines()
    total,=[int(row.split()[-1]) for row in lines if row.startswith('# tests ')]
    assert total==1220 and len(list((repo/'tests').glob('*.test.mjs')))==275
    assert all('# '+x in lines for x in [f'tests {total}',f'pass {total}','fail 0','cancelled 0','skipped 0','todo 0'])
    markers=['505 saved probability ties','every draw on the existing 505','505 and 1408 retain',
             'Lab28 keeps the eight-wide','one mask and two fresh masks','605 and 606 keep',
             'Nano and Flash use the two','twenty assignments can','Large 4 reader table',
             'Lab94 新任务的三种写法','从组件实际显示的原文','第 1310 课区分访问地址',
             'offline additions match release bytes','browser and CPU evidence identify exactly',
             'only the four exact earlier downloads','all revised sidecars',
             '102 the four ranges','every new Part II answer','six ways to line up records',
             'all 16 XOR rows','each step size assigns','split and direct reshape',
             'best validation loss is chosen','desired_tokens matches every event',
             'archive changes are reflected in both reader indexes',
             'every embedded experiment opens an actual anchor',
             'the active title and stored anchor agree','a focused search result cannot lock in']
    markers.extend(['The offline catalog retains','901 and 902 keep','Lab43 each head','Lab44 all 343',
                    '907 and 908 preserve','909 to 911 show','The Qwen prefix still starts',
                    'Nine combinations use token','Seventeen sizes and both layouts',
                    'Both weightings survive','The root gradient includes','All six TIES configurations',
                    'Aggregate the old loss by positions'])
    markers.extend(['rounding and digest prefixes never decide equality','两请求上限与 12 槽预留','72 query and parameter combinations',
                    '同一段原话搭配相反主张时','Lab122 36 comparisons','Lab123 fixed sources','Lab124 browser variants'])
    markers.extend(['第 409 课的小梯度反例','第 409 课的两个衰减次序','页面的 54 个组合',
                    'the PPO case keeps its source identity','the forty CPU observations'])
    markers.extend(['the 65 rows give the measured CPU scores','only the immediate predecessors have',
                    'Lab114 的断开连接说明','read-only ZIP check gives identical results'])
    for marker in markers:
        assert sum(s.startswith('ok ') and marker in s for s in lines)==1,marker
    samples=step('origins',PY+['-I','-S','scripts/verify-sample-origins.py'])
    assert all(k in samples for k in ('204','195','62','29','94','D03-0011','128','156'))
    for group in ['media-packs','tensor-files']:
        step(group,PY+['scripts/index-'+group+'.py'])
    step('voice',PY+['research/first-edition-review/voice-distribution-20261228.py'])
    assert read(work/'voice.log')['zip']==h.pr.voice.CURRENT and read(work/'voice.log')['members']==118
    py=[str(cpu),'-I','-B','-X','utf8']
    messages=json.loads(step('messages',py+['research/first-edition-review/message-refresh-20261230.py']))
    expected=repo/'research/first-edition-review/message-visibility-20261228.json'
    assert messages['commit']==tip and messages['saved']==digest(expected)
    assert messages['members']==71 and not messages['fromGit'] and messages['released'] and not messages['model']
    assert messages['runs']==read(expected)['runs'] and messages['revalidation']==read(expected)['revalidation']
    assert messages['archive']==updated['packages'][change.companion.STUDY]['current']
    notices=step('notices',PY+['scripts/experiment-notices.py'])
    assert '201 Counter' in notices and 'history 20' in notices
    result=step('publish',PY+['-m','unittest','discover','-s','publishing'])
    assert 'Ran 33 tests' in result and result.strip().endswith('OK')
    result=step('records',PY+['scripts/verify-records.py'])
    assert tip in result and '4205' in result and '读者副本' in result
    profiles=step('profiles',PY+['scripts/verify-profile-copies.py','--path','labs/67-training-profiling/results/reference-v1/report.json'])
    assert tip in profiles and '346' in profiles and '读者副本' in profiles and '0412ad72cdb7' in profiles
    step('greedy-rounding',py+['research/first-edition-review/reader-parts01-08-20261229.py','--reader-rounding','--torch'])
    step('decoder-calls',py+['-c',DECODER])
    print('complete Node suite',total,flush=True)
    step('mistral-five',PY+['research/first-edition-review/mistral-five-20261229.py'])
    prev.verify(repo,tip)
    assert shutil.disk_usage(work).free>4_000_000_000
    step('bundle',['node','--max-old-space-size=5760','--max-semi-space-size=8','scripts/stage-pages.mjs',prev.PREVIEW],
         dict(LLM_BOOK_REVIEW_DIR=str(work),GOMAXPROCS='3',GOMEMLIMIT='480MiB',RAYON_NUM_THREADS='3'))
    stage,=[p for p in work.glob('pages-*') if p.is_dir()]
    manifest=read(stage/'manifest.json')
    assert manifest['tag']==prev.PREVIEW and not manifest['uploaded']
    assert len(manifest['release'])==29 and manifest['releaseBytes']==738928433
    prev.verify(repo,tip)
    package=work/'package'
    step('prepare',PY+['publishing/prepare.py',str(stage),'--source',tip,'--out',str(package)])
    proof=read(package/'receipt.json')
    assert proof['commit']==tip and proof['rehearsal'] and not proof['uploaded']
    assert proof['site']['pages']==560 and proof['site']['local']==172 and proof['site']['remote']==29
    sets=proof['records']
    assert sets['version']=='reader' and sets['experimentPaths']==4205 and sets['profilePaths']==346
    assert sorted((r['location'],r['members']) for r in sets['archives'])==[('pages',3),('pages',25),('release',6)]
    assert proof['repository']['routes']>=560 and not proof['repository']['fixed_revisions']
    assert proof['gzip_sha256']==h.b.stream_digest(package/proof['package'])
    assert proof['manifest_sha256']==digest(stage/'manifest.json')
    step('receive',PY+['publishing/check_local.py',str(stage),str(package),str(lint)])
    transport=read(package/'transport.json')
    assert transport['prepared']==proof and not transport['uploaded']
    assert transport['read_back']==proof['tree_deployed'] and transport['local_http_responses']==30
    assert transport['transferred']==proof['gzip_bytes']+proof['trees']['release']['bytes'] and transport['tests']==33
    prev.verify(repo,tip)
    result=dict(source=tip,private=revision.PIN,driver=digest(SELF),installed=len(installed),actions=tasks,
                selection=selection,additional=extra,uploaded=False,tests=total,messages=messages,publishing=33,manifest=proof['manifest_sha256'],
                transport=transport,heapMiB=5760,borrowedBase=True,fullIndependent=False)
    write(work/'finished-build.json',result)
    (work/'finished-build.json').replace(work/'build.json')
    print('verified local package',tip,result['manifest'],flush=True)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    h.b.repo.last.shell()
    view,_=change.base.reopen(sys.argv[1])
    stage(view.parent,*(Path(n).resolve(strict=True) for n in sys.argv[2:]))
