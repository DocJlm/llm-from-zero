"""Test a clean offline reader installation using only the two verified packs and npm cache."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import shutil
import subprocess
import sys
import time

from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
repo=import_module('edition-two-packs-20261226')
git=repo.step.ship.git
PREVIEW='first-edition-rehearsal'


def checkout(root,prior,tip):
    selection=read(prior/'inputs.json')
    assert digest(prior/'inputs.json') in json.dumps(read(HERE/'rehearsal-update-20261226.json'))
    altered=git(ROOT,'diff','--name-only',repo.step.LAST,repo.PIN).decode().splitlines()
    wanted=set(selection)|set(altered)
    tree=repo.step.files(root,tip)
    groups=['docs','tests','scripts','publishing','.github','licenses']
    assert len(wanted)==7547 and wanted<=tree.keys()
    assert not any(p.startswith(('.references/','.git/','node_modules/')) for p in wanted)
    assert all(name in wanted for name in tree if name.split('/')[0] in groups)
    rules=['/'+group+'/' for group in groups]
    for name in sorted(wanted):
        if name.split('/')[0] in groups:
            continue
        assert '\n' not in name and '\\' not in name
        rules.append('/'+''.join(('\\' if ch in '*?[]' else '')+ch for ch in name))
    git(root,'sparse-checkout','set','--no-cone','--stdin',data=('\n'.join(rules)+'\n').encode())
    git(root,'read-tree','-m','-u','HEAD')
    entries=git(root,'ls-files','-t','-z').decode().split('\0')[:-1]
    assert len(entries)==len(tree) and {l[:2] for l in entries}=={'H ','S '}
    actual={l[2:] for l in entries if l.startswith('H ')}
    assert actual==wanted,(len(actual),sorted(actual^wanted)[:4])
    verify(root,tip)
    size=0
    for name in sorted(actual):
        path=root/name
        assert path==path.resolve(strict=True) and path.stat().st_nlink==1
        buf=path.read_bytes()
        assert repo.trial.identify('blob',buf)==tree[name][1],name
        size+=len(buf)
    sample={p:tree[p][1] for p in sorted(actual)}
    return sample,dict(checked=len(sample),bytes=size,outside=len(entries)-len(sample),
                       prior=digest(prior/'inputs.json'),changed=len(altered),
                       directories={n:sum(p.startswith(n+'/') for p in actual) for n in groups},
                       names=repo.trial.summary(p+'\t'+h for p,h in sample.items()))


def verify(root,tip):
    assert git(root,'rev-parse','HEAD').decode().strip()==tip
    assert not git(root,'diff','--name-only',tip)
    assert not git(root,'ls-files','--others','--exclude-standard')
    assert not (root/'.references').exists() and not (root/'.git/objects/info/alternates').exists()


def clean_env():
    env={k:v for k,v in repo.step.ship.fresh_env().items() if not k.upper().startswith(('GIT_','NPM_CONFIG_'))
         and k.upper() not in {'READ_TRIAL','SOURCE_PACK','EDITION_PACKS','NODE_PATH','NODE_OPTIONS',
                               'HTTP_PROXY','HTTPS_PROXY','ALL_PROXY','PYTHONHOME'}}
    env.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull,GIT_ALLOW_PROTOCOL='file',
               GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',NO_PROXY='127.0.0.1,localhost',
               GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='core.longpaths',GIT_CONFIG_VALUE_0='true',
               GIT_CONFIG_KEY_1='core.autocrlf',GIT_CONFIG_VALUE_1='false')
    return env


def command(root,out,action,args,extra=None):
    log=out/(action+'.log')
    print('start',action,flush=True)
    tick=time.monotonic()
    with log.open('xb') as stream:
        proc=subprocess.run(args,cwd=root,env={**clean_env(),**(extra or {})},
                            stdout=stream,stderr=subprocess.STDOUT)
    if proc.returncode:
        print(log.read_text('utf8',errors='replace')[-1600:],flush=True)
        raise RuntimeError((action,proc.returncode))
    result=dict(exit=0,log=digest(log),seconds=round(time.monotonic()-tick,1))
    print(action,result['seconds'],'seconds',shutil.disk_usage(root).free,flush=True)
    return result


def produce(base,work,prior):
    proof=read(work/'verified.json')
    assert proof==read(Path(repo.__file__).with_suffix('.json'))
    assert proof['program']==digest(Path(repo.__file__)) and proof['all_reachable'] and proof['strict_fsck']
    staging=ROOT/'.references'
    assert staging==staging.resolve(strict=True)
    assert shutil.disk_usage(work).free>1_790_000_000 and shutil.disk_usage(staging).free>2_075_000_000
    from tempfile import mkdtemp
    logs=Path(mkdtemp(dir=work,prefix='preview-')).resolve()
    assert logs.parent==work
    print(logs.name,flush=True)
    with TemporaryDirectory(dir=staging,prefix='edition-proof-') as temp:
        outer=Path(temp).resolve()
        assert outer.parent==staging
        stage=outer/'stage'
        stage.mkdir()
        (logs/'output.txt').write_text(stage.as_posix(),'utf8')
        with repo.isolated(base,work) as (root,record,ids):
            assert proof['assembly']==record and ids==repo.reachable(root,record['tip'])
            (logs/'source.txt').write_text(root.as_posix(),'utf8')
            tip=record['tip']
            sample,details=checkout(root,prior,tip)
            write(logs/'inputs.json',sample)
            write(logs/'checkout.json',details)
            print('source',details,flush=True)
            assert not (root/'node_modules').exists()
            lock=read(root/'package-lock.json')
            assert all(r['integrity'].startswith('sha512-') and r['resolved'].startswith('https://registry.npmjs.org/')
                       for k,r in lock['packages'].items() if k)
            npm=shutil.which('npm.cmd')
            assert npm is not None
            opts=['ci','--offline','--ignore-scripts','--registry=https://registry.npmjs.org','--no-audit','--no-fund']
            results={}
            results['install']=command(root,logs,'install',[npm,*opts])
            packages=read(root/'node_modules/.package-lock.json')['packages']
            for name,meta in packages.items():
                assert meta['version']==lock['packages'][name]['version']
                assert meta['integrity']==lock['packages'][name]['integrity']
            results['install'].update(packages=len(packages),lock=digest(root/'package-lock.json'),options=opts,
                    version=subprocess.check_output([npm,'--version'],cwd=root,env=clean_env()).decode().strip())
            results['catalog']=command(root,logs,'catalog',['node','scripts/build-catalog.mjs'])
            verify(root,tip)
            results['node']=command(root,logs,'node',['node','--test','--test-concurrency=2','tests/*.test.mjs'])
            lines=(logs/'node.log').read_text('utf8').splitlines()
            assert all(key in lines for key in ['# tests 728','# pass 728','# fail 0','# skipped 0','# cancelled 0','# todo 0'])
            results['publish']=command(root,logs,'publish',[sys.executable,'-B','-X','utf8','-m','unittest','discover','-s','publishing'])
            record_log=(logs/'publish.log').read_text('utf8').strip()
            assert 'Ran 19 tests' in record_log and record_log.endswith('OK')
            write(logs/'tests.json',results)
            results['bundle']=command(root,logs,'bundle',
                ['node','--max-old-space-size=4864','--max-semi-space-size=8','scripts/stage-pages.mjs',PREVIEW],
                dict(LLM_BOOK_REVIEW_DIR=str(stage),GOMEMLIMIT='480MiB',GOMAXPROCS='3',RAYON_NUM_THREADS='3'))
            verify(root,tip)
            site,=stage.glob('pages-*')
            manifest=read(site/'manifest.json')
            assert not manifest['uploaded'] and manifest['tag']==PREVIEW
            data=dict(commit=tip,source=tip,manifest=digest(site/'manifest.json'),uploaded=False,code=0,
                      input_digest=digest(logs/'inputs.json'),node=subprocess.check_output(['node','--version']).decode().strip(),
                      checkout=details,runs=results,driver=digest(SELF))
            write(logs/'build.json',data)
            write(stage/'build.json',data)
            shutil.copyfile(site/'manifest.json',logs/'manifest.json')
            stamp=dict(source=tip,manifest=data['manifest'])
            wait(logs,'source-reviewed.json',stamp,35)
        assert not root.exists()
        write(logs/'source-closed.json',stamp)
        wait(logs,'complete.json',stamp,30)
    assert not outer.exists()
    write(logs/'closed.json',stamp)
    print('finished',tip,flush=True)


def wait(logs,filename,stamp,minutes):
    until=time.monotonic()+minutes*60
    marker=logs/filename
    while time.monotonic()<until:
        if marker.exists() and marker.stat().st_size>0:
            row=read(marker)
            if all(row[k]==v for k,v in stamp.items()):
                return
        time.sleep(4)
    raise SystemExit('No verified result received for '+filename)


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=4:
        raise SystemExit('Supply local original pack repo, assembly and prior checkout record with assertions enabled')
    repo.last.shell()
    produce(*[Path(x).resolve(strict=True) for x in sys.argv[1:]])
