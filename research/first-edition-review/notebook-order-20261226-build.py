"""Materialize a privacy-reviewed local candidate, use temporary storage, and discard the checkout."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import shutil
import subprocess
import sys

from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
prev=import_module('tool-queues-20261226-reader')
repo=prev.repo
step,trial,git,prior=repo.step,repo.trial,prev.git,read(HERE/'tool-queues-20261226.json')
PIN='6969b673d724f9c05d8bb6c9b0dd387cb0b64316'
START=prior['restored']['commit']
ANCHOR=repo.ANCHOR


def extend(root,logs,old):
    artifact=old/'delta.bundle'
    assert digest(artifact)==prior['restored']['bundle']
    assert git(root,'rev-parse','HEAD').decode().strip()==prev.PRIOR
    git(root,'bundle','verify',str(artifact))
    assert git(root,'bundle','unbundle',str(artifact)).decode().splitlines()==[START+' '+ANCHOR]
    git(root,'update-ref',ANCHOR,START,prev.PRIOR)
    base_ids=repo.reachable(root,START)
    assert len(base_ids)==prior['restored']['objects'] and base_ids==trial.inventory(root).keys()
    changes=step.history.transitions(git(ROOT,*step.history.RAW[:-1],prev.PIN+'..'+PIN))
    names={p for _,group in changes for p,*_ in group}
    assert len(changes)==8 and len(names)==68 and sum(len(group) for _,group in changes)==76
    assert changes[-1][0]==PIN
    address=prev.source.contact()
    deny=prev.source.needles(address)
    masks=step.history.variants(step.history.scan.local_paths(step.history.source.profile()))
    with TemporaryDirectory(dir=logs,prefix='files-') as scratch:
        # This batch also prepended an entry to the pre-existing project journal.
        # Check its full previous text and the 15 pre-existing replacements independently.
        project='research/PROJECT.md'
        key='f7ef81d534c152ed6dd3fbc403d7b72962e35b23'
        assert [path for _,group in changes for path,_,_,_,h in group if h==key]==[project]
        raw=git(ROOT,'cat-file','blob',key)
        old_body=git(ROOT,'show',prev.PIN+':'+project)
        assert raw.endswith(old_body[old_body.index(b'## '):])
        redact=trial.tree_trial.trial.prior
        mask=redact.masks(Path(step.history.source.profile()))
        body,n=redact.replace_home(raw,mask)
        assert n==redact.compare(raw,body,mask,{})==15
        assert not step.history.matches(body,masks)
        assert not step.history.scan.scan_text(body,step.history.scan.local_paths(step.history.source.profile()))[1]
        assert trial.tree_trial.safe_bytes(body,[project],masks)==0
        blobs,stats=trial.delta(Path(scratch),changes,{key:body},set())
        extra=Path(scratch)/key
        extra.write_bytes(body)
        blobs[key]=extra
        stats['project_mentions']=n
        stats['objects']+=1
        stats['bytes']+=len(raw)
        assert stats['field_files']==0
        assert not any(prev.source.matched(p.read_bytes(),deny) for p in blobs.values())
        ids={oid:trial.identify('blob',p.read_bytes()) for oid,p in blobs.items()}
        trial.store_files(root,'blob',{ids[k]:p for k,p in blobs.items()})
    git(root,'read-tree',START)
    current=step.files(root,START)
    assert len(current)==prior['restored']['received']
    left,right=prev.PIN,START
    pairs=[]
    for rev,group in changes:
        request=[]
        for path,oldmode,before,mode,after in group:
            assert path.split('/')[0] in {'docs','HANDOFF.md','tests','research','README.md'}
            assert mode=='100644' and after in ids and not step.history.matches(path.encode(),masks)
            if before==trial.ZERO:
                assert path not in current
            else:
                want=ids.get(before,before)
                if path in ('HANDOFF.md','research/PROJECT.md') and before not in ids:
                    tools=trial.tree_trial.trial.prior
                    masked,n=tools.replace_home(git(ROOT,'cat-file','blob',before),tools.masks(Path(step.history.source.profile())))
                    assert n>0
                    want=trial.identify('blob',masked)
                assert current[path]==(oldmode,want),path
            assert ids[after]==after or path in ('HANDOFF.md','research/PROJECT.md')
            current[path]=(mode,ids[after])
            request.append((mode+' '+ids[after]+'\t'+path+'\0').encode())
        git(root,'update-index','-z','--index-info',data=b''.join(request))
        tree=git(root,'write-tree').decode().strip()
        raw=git(ROOT,'cat-file','commit',rev)
        assert raw.splitlines()[1]==b'parent '+left.encode()
        data=prev.last.mask.render(raw,address,right,deny,tree)
        assert not step.history.matches(data,masks) and data.split(b'\n\n',1)[1]==raw.split(b'\n\n',1)[1]
        identifier=git(root,'hash-object','-w','-t','commit','--stdin',data=data).decode().strip()
        assert trial.identify('commit',data)==identifier
        left,right=rev,identifier
        pairs.append([left,right])
    git(root,'update-ref',ANCHOR,right,START)
    assert step.files(root,right)==current
    assert not git(root,'remote') and not (root/'.git/objects/info/alternates').exists()
    assert len(prev.source.validate(root,right,prev.source.MASK))==1789
    reachable=repo.reachable(root,right)
    assert reachable==trial.inventory(root).keys() and base_ids<reachable
    assert not set(prev.source.validate(ROOT,PIN,address))&reachable
    for oid,kind,data in trial.raw_items(root,reachable-base_ids):
        assert trial.identify(kind,data)==oid and not prev.source.matched(data,deny)
    git(root,'fsck','--connectivity-only','--no-reflogs','--no-progress')
    assert sha256(git(root,'show',right+':.github/workflows/pages.yml')).hexdigest()==prior['build']['tail']['workflow']
    git(root,'read-tree','--empty')
    record=dict(source=right,private=PIN,pairs=pairs,entries=len(current),total=len(reachable),
                added=len(reachable-base_ids),commits=1789,stats=stats,base=START)
    return current,names,record


def checkout(root,old,files,names,tip):
    assert digest(old/'inputs.json')==prior['build']['input_digest']
    wanted=set(read(old/'inputs.json'))|names
    groups=['docs','tests','scripts','publishing','.github','licenses']
    assert all(p in wanted for p in files if p.split('/')[0] in groups)
    # The new directory test walks all 204 lab folders. Include real tracked files for every one.
    folders={}
    for path in sorted(files):
        if path.startswith('labs/') and path.split('/')[1].split('-')[0].isdigit():
            folders.setdefault(path.split('/')[1],[]).append(path)
    assert len(folders)==204
    missing=[]
    for lab,paths in folders.items():
        if not wanted.intersection(paths):
            missing.append(lab)
            wanted.add(next((p for p in paths if p.endswith('/README.md') and p.count('/')==2),paths[0]))
    for p in files:
        if p.startswith(('labs/04-practice-audit/','labs/06-notebook-state/')):
            wanted.add(p)
    wanted.add('research/first-edition-review/notebook-state-pack.py')
    assert wanted<=files.keys()
    rules=['/'+g+'/' for g in groups]
    for p in sorted(wanted):
        if p.split('/')[0] in groups:
            continue
        assert not p.startswith(('.references/','.git/','node_modules/')) and '\n' not in p and '\\' not in p
        rules.append('/'+''.join(('\\' if ch in '*?[]' else '')+ch for ch in p))
    git(root,'sparse-checkout','set','--no-cone','--stdin',data=('\n'.join(rules)+'\n').encode())
    git(root,'read-tree','-m','-u','HEAD')
    entries=git(root,'ls-files','-t','-z').decode().split('\0')[:-1]
    assert len(entries)==len(files) and {r[:2] for r in entries}=={'H ','S '}
    assert {r[2:] for r in entries if r.startswith('H ')}==wanted
    prev.verify(root,tip)
    size=0
    for p in sorted(wanted):
        item=root/p
        assert item==item.resolve(strict=True) and item.stat().st_nlink==1
        data=item.read_bytes()
        assert trial.identify('blob',data)==files[p][1],p
        size+=len(data)
    return dict(selected=len(wanted),skipped=len(files)-len(wanted),bytes=size,additional_folders=sorted(missing),
                names=trial.summary(p+'\t'+files[p][1] for p in wanted))


def build(base,packs,old,logs):
    logs.mkdir(exist_ok=True)
    assert not list(logs.iterdir())
    assert read(packs/'verified.json')==read(Path(repo.__file__).with_suffix('.json'))
    assert old.parent==packs and logs.parent==packs and old!=logs
    assert shutil.disk_usage(logs).free>5_000_000_000
    with TemporaryDirectory(dir=logs,prefix='payload-') as stage_name:
        stage=Path(stage_name)
        with repo.isolated(base,packs) as (root,assembly,ids):
            assert ids==repo.reachable(root,assembly['tip'])
            files,names,detail=extend(root,logs,old)
            print('extended',detail['source'],detail['entries'],flush=True)
            sample=checkout(root,old,files,names,detail['source'])
            print('checked out',sample['selected'],flush=True)
            write(logs/'selection.json',sample)
            def run(key,argv,extra=None):
                return prev.command(root,logs,key,argv,extra)
            npm=shutil.which('npm.cmd')
            assert npm and not (root/'node_modules').exists()
            lock=read(root/'package-lock.json')['packages']
            assert digest(root/'package-lock.json')==prior['build']['runs']['install']['lock']
            tasks={}
            tasks['install']=run('install',[npm,'ci','--offline','--ignore-scripts','--registry=https://registry.npmjs.org','--no-audit','--no-fund'])
            installed=read(root/'node_modules/.package-lock.json')['packages']
            assert len(installed)==249
            for k,v in installed.items():
                assert (lock[k]['version'],lock[k]['integrity'])==(v['version'],v['integrity'])
            tasks['catalog']=run('catalog',['node','scripts/build-catalog.mjs'])
            prev.verify(root,detail['source'])
            tasks['node']=run('node',['node','--test','--test-concurrency=2','tests/*.test.mjs'])
            lines=(logs/'node.log').read_text('utf8').splitlines()
            assert all('# '+s in lines for s in ['tests 744','pass 744','fail 0','cancelled 0','skipped 0','todo 0'])
            tasks['publish']=run('publish',[sys.executable,'-B','-X','utf8','-m','unittest','discover','-s','publishing'])
            assert 'Ran 19 tests' in (logs/'publish.log').read_text('utf8')
            tasks['bundle']=run('bundle',['node','--max-old-space-size=4864','--max-semi-space-size=8',
                'scripts/stage-pages.mjs',prev.PREVIEW],dict(LLM_BOOK_REVIEW_DIR=str(stage),GOMAXPROCS='3',GOMEMLIMIT='480MiB',RAYON_NUM_THREADS='3'))
            site,=stage.glob('pages-*')
            manifest=read(site/'manifest.json')
            assert manifest['tag']==prev.PREVIEW and not manifest['uploaded'] and len(manifest['release'])==29
            tasks['prepare']=run('prepare',[sys.executable,'-B','-X','utf8','publishing/prepare.py',str(site),'--source',
                detail['source'],'--out',str(stage/'package')])
            receipt=read(stage/'package/receipt.json')
            assert receipt['commit']==detail['source'] and receipt['rehearsal'] and not receipt['uploaded']
            assert receipt['site']['pages']==560 and receipt['site']['local']==171 and receipt['site']['remote']==29
            assert receipt['gzip_sha256']==digest(stage/'package'/receipt['package'])
            prev.verify(root,detail['source'])
            mark=dict(source=detail['source'],manifest=digest(site/'manifest.json'))
            assert receipt['manifest_sha256']==mark['manifest']
            record=dict(**mark,driver=digest(SELF),tail=detail,checkout=sample,results=tasks,receipt=receipt,uploaded=False)
            write(stage/'build.json',record)
            (logs/'root.txt').write_text(str(site),'utf8')
        assert not root.exists()
        write(logs/'build.json',record)
        prev.wait(logs,'verified.json',mark,30)
    assert not stage.exists()
    write(logs/'closed.json',dict(**mark,report=digest(logs/'verified.json')))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    repo.last.shell()
    build(*(Path(arg).resolve() for arg in sys.argv[1:]))
