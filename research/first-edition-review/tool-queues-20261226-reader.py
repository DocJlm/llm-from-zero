"""Extend the isolated two-pack repository with reviewed changes, no private source branches."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp
import json
import os
import shutil
import subprocess
import sys
import time

from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
repo=import_module('edition-two-packs-20261226')
parent=import_module('edition-two-packs-20261226-reader')
step,last,source,trial=repo.step,repo.last,repo.source,repo.trial
git=step.ship.git
command,clean_env,verify,wait=parent.command,parent.clean_env,parent.verify,parent.wait
ANCHOR,PREVIEW=repo.ANCHOR,parent.PREVIEW
PRIOR='56e5c90634b99329ea8833aa52e6420290c86448'
PIN='1de342a98dfca1ea41676e8ee976b076805a722b'


def extend(root,work):
    assert git(root,'rev-parse','HEAD').decode().strip()==PRIOR
    delta=step.history.transitions(git(ROOT,*step.history.RAW[:-1],repo.PIN+'..'+PIN))
    assert len(delta)==8 and delta[-1][0]==PIN
    paths={name for _,rows in delta for name,*_ in rows}
    assert len(paths)==40 and sum(len(rows) for _,rows in delta)==43
    files,stats=trial.delta(work,delta,{},set())
    assert stats['field_files']==0 and stats['members']==6
    assert not read(work/'delta-fields.json')
    address=source.contact()
    needles=source.needles(address)
    masks=step.history.variants(step.history.scan.local_paths(step.history.source.profile()))
    for path in files.values():
        assert not source.matched(path.read_bytes(),needles)
    ids={h:trial.identify('blob',p.read_bytes()) for h,p in files.items()}
    trial.store_files(root,'blob',{ids[k]:p for k,p in files.items()})
    git(root,'read-tree',PRIOR)
    active=step.files(root,PRIOR)
    assert len(active)==125278
    left,right=repo.PIN,PRIOR
    mapping=[]
    for rev,rows in delta:
        request=[]
        for name,oldmode,old,mode,new in rows:
            assert name.split('/')[0] in {'.github','docs','labs','research','HANDOFF.md','tests','README.md'}
            assert mode=='100644' and new in ids
            assert not step.history.matches(name.encode(),masks)
            if old==trial.ZERO:
                assert oldmode=='000000' and name not in active
            else:
                expected=ids.get(old,old)
                if name=='HANDOFF.md' and old not in ids:
                    tools=trial.tree_trial.trial.prior
                    masked,n=tools.replace_home(git(ROOT,'cat-file','blob',old),tools.masks(Path(step.history.source.profile())))
                    assert n>0
                    expected=trial.identify('blob',masked)
                assert active[name]==(oldmode,expected),name
            assert ids[new]==new or name=='HANDOFF.md'
            active[name]=(mode,ids[new])
            request.append((mode+' '+ids[new]+'\t'+name+'\0').encode())
        git(root,'update-index','-z','--index-info',data=b''.join(request))
        tree=git(root,'write-tree').decode().strip()
        raw=git(ROOT,'cat-file','commit',rev)
        assert raw.splitlines()[1]==b'parent '+left.encode()
        body=last.mask.render(raw,address,right,needles,tree)
        assert not step.history.matches(body,masks) and body.split(b'\n\n',1)[1]==raw.split(b'\n\n',1)[1]
        oid=git(root,'hash-object','-w','-t','commit','--stdin',data=body).decode().strip()
        assert trial.identify('commit',body)==oid
        left,right=rev,oid
        mapping.append([left,right])
    git(root,'update-ref',ANCHOR,right,PRIOR)
    assert step.files(root,right)==active
    assert not git(root,'remote') and not (root/'.git/objects/info/alternates').exists()
    assert len(source.validate(root,right,source.MASK))==1781
    assert not set(source.validate(ROOT,PIN,address))&repo.reachable(root,right)
    git(root,'fsck','--connectivity-only','--no-reflogs','--no-progress')
    patch=work/'delta.bundle'
    git(root,'-c','pack.threads=2','bundle','create',str(patch),PRIOR+'..'+ANCHOR)
    git(root,'bundle','verify',str(patch))
    assert git(root,'bundle','list-heads',str(patch)).decode().splitlines()==[right+' '+ANCHOR]
    target=read(HERE/'action-versions-20261226.json')
    assert sha256(git(root,'show',right+':.github/workflows/pages.yml')).hexdigest()==target['modified']
    git(root,'read-tree','--empty')
    return dict(tip=right,pairs=mapping,paths=len(paths),delta=stats,files=len(active),bundle=digest(patch),bytes=patch.stat().st_size,
                private_input=PIN,prior=PRIOR,workflow=target['modified'],commits=1781)


def checkout(root,prior,tip):
    selection=read(prior/'inputs.json')
    assert digest(prior/'inputs.json') in json.dumps(read(HERE/'rehearsal-update-20261226.json'))
    altered=git(ROOT,'diff','--name-only',repo.step.LAST,PIN).decode().splitlines()
    wanted=set(selection)|set(altered)
    tree=repo.step.files(root,tip)
    groups=['docs','tests','scripts','publishing','.github','licenses']
    assert len(wanted)==7576 and wanted<=tree.keys()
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


def produce(base,work,prior):
    proof=read(work/'verified.json')
    assert proof==read(Path(repo.__file__).with_suffix('.json'))
    assert proof['program']==digest(Path(repo.__file__)) and proof['all_reachable'] and proof['strict_fsck']
    staging=ROOT/'.references'
    assert staging==staging.resolve(strict=True)
    assert shutil.disk_usage(work).free>1_790_000_000 and shutil.disk_usage(staging).free>2_075_000_000
    from tempfile import mkdtemp
    logs=Path(mkdtemp(dir=work,prefix='queues-')).resolve()
    assert logs.parent==work
    print(logs.name,flush=True)
    with TemporaryDirectory(dir=staging,prefix='queues-proof-') as temp:
        outer=Path(temp).resolve()
        assert outer.parent==staging
        stage=outer/'stage'
        stage.mkdir()
        (logs/'output.txt').write_text(stage.as_posix(),'utf8')
        with repo.isolated(base,work) as (root,record,ids):
            assert proof['assembly']==record and ids==repo.reachable(root,record['tip'])
            (logs/'source.txt').write_text(root.as_posix(),'utf8')
            tail=extend(root,logs)
            write(logs/'tail.json',tail)
            print('new commits',tail['tip'],flush=True)
            tip=tail['tip']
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
            assert all(key in lines for key in ['# tests 732','# pass 732','# fail 0','# skipped 0','# cancelled 0','# todo 0'])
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
                      tail=tail,input_digest=digest(logs/'inputs.json'),node=subprocess.check_output(['node','--version']).decode().strip(),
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


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=4:
        raise SystemExit('Supply local original pack repo, assembly and prior checkout record with assertions enabled')
    repo.last.shell()
    produce(*[Path(x).resolve(strict=True) for x in sys.argv[1:]])
