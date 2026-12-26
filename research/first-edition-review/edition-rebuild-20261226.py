"""Offline assembly from the two checked local packs, the first delta and the reviewed changes.

Builds a disposable candidate in a distinct Git repository. Does not publish or update the source.
"""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from part17_reader_zip import HERE,ROOT,read,write,digest

SELF=Path(__file__).resolve()
PIN='7bf6a20c23f9c18890645b63f5f06f53fe6e6568'
base=import_module('repository-targets-20261226-build')
repo,prev,step,trial,git=base.repo,base.prev,base.step,base.trial,base.git
previous=read(HERE/'repository-targets-20261226.json')
START=previous['build']['tail']['source']
history=step.history
tools=trial.tree_trial.trial.prior


def stream_digest(path):
    check=sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):
            check.update(chunk)
    return check.hexdigest()


def checksums(source,packs,old):
    assert old.parent==packs and old.resolve()==old
    recorded=read(Path(repo.__file__).with_suffix('.json'))
    assert read(packs/'verified.json')==recorded and read(packs/'assembly.json')==recorded['assembly']
    result={}
    for d,m in zip([source/'objects/pack',packs/'objects'],recorded['assembly']['packs'],strict=True):
        f=d/m['name']
        assert f.resolve(strict=True)==f and f.stat().st_nlink==1
        assert digest(f.with_suffix('.idx'))==m['index']
        result[f.name]=stream_digest(f)
        assert result[f.name]==recorded['sha256'][f.name]
        print('verified pack',m['objects'],f.stat().st_size,flush=True)
    assert digest(old/'delta.bundle')==base.prior['restored']['bundle']
    return result


def extend(root,logs,old):
    current,names,known=base.extend(root,logs,old)
    assert known==previous['build']['tail'] and known['private']==base.PIN
    assert git(root,'rev-parse','HEAD').decode().strip()==START
    initial=repo.reachable(root,START)
    delta=history.transitions(git(ROOT,*history.RAW[:-1],base.PIN+'..'+PIN))
    added={name for rev,rows in delta for name,*_ in rows}
    assert len(delta)==12 and len(added)==76 and delta[-1][0]==PIN
    print('previous projection',START,len(initial),flush=True)
    addr=prev.source.contact()
    deny=prev.source.needles(addr)
    pattern=history.variants(history.scan.local_paths(history.source.profile()))
    with TemporaryDirectory(dir=logs,prefix='files-') as tiny:
        blobs,stats=trial.delta(Path(tiny),delta,{},set())
        assert stats['field_files']==0 and stats['objects']==stats['statuses']==92
        assert stats['new_handoffs']==4
        assert not any(prev.source.matched(f.read_bytes(),deny) for f in blobs.values())
        ids={h:trial.identify('blob',f.read_bytes()) for h,f in blobs.items()}
        trial.store_files(root,'blob',{ids[h]:p for h,p in blobs.items()})
    git(root,'read-tree',START)
    left,right=base.PIN,START
    pairs=[]
    for rev,rows in delta:
        request=[]
        for name,oldmode,before,mode,after in rows:
            assert name.split('/')[0] in {'docs','scripts','tests','research','README.md','HANDOFF.md'}
            assert mode=='100644' and after in ids and not history.matches(name.encode(),pattern)
            if before==trial.ZERO:
                assert name not in current
            else:
                target=ids.get(before,before)
                if name=='HANDOFF.md' and before not in ids:
                    raw=git(ROOT,'cat-file','blob',before)
                    masked,n=tools.replace_home(raw,tools.masks(Path(history.source.profile())))
                    assert n>0
                    target=trial.identify('blob',masked)
                assert current[name]==(oldmode,target),name
            assert (ids[after]!=after)==(name=='HANDOFF.md')
            current[name]=(mode,ids[after])
            request.append((mode+' '+ids[after]+'\t'+name+'\0').encode())
        git(root,'update-index','-z','--index-info',data=b''.join(request))
        tree=git(root,'write-tree').decode().strip()
        raw=git(ROOT,'cat-file','commit',rev)
        assert raw.splitlines()[1]==b'parent '+left.encode()
        converted=prev.last.mask.render(raw,addr,right,deny,tree)
        assert not history.matches(converted,pattern)
        assert raw.split(b'\n\n',1)[1]==converted.split(b'\n\n',1)[1]
        oid=git(root,'hash-object','-t','commit','-w','--stdin',data=converted).decode().strip()
        assert trial.identify('commit',converted)==oid
        left,right=rev,oid
        pairs.append([left,right])
    git(root,'update-ref',base.ANCHOR,right,START)
    assert git(root,'for-each-ref','--format=%(refname)').decode().splitlines()==[base.ANCHOR]
    assert step.files(root,right)==current
    assert not git(root,'remote') and not (root/'.git/objects/info/alternates').exists()
    author=prev.source.validate(ROOT,PIN,addr)
    candidate=prev.source.validate(root,right,prev.source.MASK)
    assert len(author)==len(candidate)==1803
    assert list(map(list,zip(author[-12:],candidate[-12:],strict=True)))==pairs
    reachable=repo.reachable(root,right)
    assert initial<reachable and trial.inventory(root).keys()==reachable and not reachable.intersection(author)
    for oid,kind,data in trial.raw_items(root,sorted(reachable-initial)):
        assert trial.identify(kind,data)==oid and not prev.source.matched(data,deny)
        assert not history.matches(data,pattern)
    assert not any(h in reachable for h,v in ids.items() if h!=v)
    print('checking object integrity',len(reachable),flush=True)
    git(root,'fsck','--full','--strict','--no-reflogs','--no-progress')
    git(root,'read-tree','--empty')
    return current,names|added,dict(source=right,private=PIN,pairs=pairs,base=START,commits=len(candidate),
        changes=stats,paths=len(added),entries=len(current),new=len(reachable-initial),objects=len(reachable),
        reachable=trial.summary(reachable),strict=True,remotes=0,alternates=False)


def build(source,packs,old,lint,logs):
    print('checking both sealed packs',flush=True)
    hashes=checksums(source,packs,old)
    assert digest(lint)==step.ship.LINTER_SHA
    with repo.isolated(source,packs) as (root,assembly,inventory):
        assert inventory==repo.reachable(root,assembly['tip'])
        print('restored',len(inventory),flush=True)
        rows,names,meta=extend(root,logs,old)
        write(logs/'projection.json',meta)
        print('extended',meta['source'],meta['entries'],flush=True)
        selection=base.base_review.checkout(root,old,rows,names,meta['source'])
        write(logs/'checkout.json',selection)
        print('checked out',selection['selected'],flush=True)
        # Compare with the Git trees even when an author file was not checked out locally.
        original=step.files(ROOT,PIN)
        absent=sorted(original.keys()-rows.keys())
        changed={p for p in rows if rows[p]!=original[p]}
        assert not rows.keys()-original.keys() and len(absent)==8
        before=step.files(ROOT,base.PIN)
        projected=step.files(root,START)
        assert sorted(before.keys()-projected.keys())==absent
        assert {p for p in projected if projected[p]!=before[p]}==changed
        assert all((original[p],rows[p])==(before[p],projected[p]) for p in changed if p!='HANDOFF.md')
        print('changed at historical paths only',len(changed),len(absent),flush=True)
        visibility=dict(private=len(original),omitted=len(absent),modified=len(changed),
                        unchanged=len(rows)-len(changed),omittedDigest=trial.summary(absent),
                        changedDigest=trial.summary(changed))
        write(logs/'visibility.json',visibility)
        npm=shutil.which('npm.cmd')
        assert npm and not (root/'node_modules').exists()
        tasks={}
        def run(name,args,extra=None):
            tasks[name]=prev.command(root,logs,name,args,extra)
        run('install',[npm,'ci','--offline','--ignore-scripts','--no-audit','--no-fund',
                       '--registry=https://registry.npmjs.org'])
        lock=read(root/'package-lock.json')['packages']
        installed=read(root/'node_modules/.package-lock.json')['packages']
        assert digest(root/'package-lock.json')==base.prior['build']['runs']['install']['lock']
        assert len(installed)==249
        assert all((obj['version'],obj['integrity'])==(lock[k]['version'],lock[k]['integrity'])
                   for k,obj in installed.items())
        run('catalog',['node','scripts/build-catalog.mjs'])
        prev.verify(root,meta['source'])
        run('tests',['node','--test','--test-concurrency=2','tests/*.test.mjs'])
        text=(logs/'tests.log').read_text('utf8').splitlines()
        assert all('# '+k in text for k in ['tests 758','pass 758','fail 0','cancelled 0','skipped 0','todo 0'])
        python=[sys.executable,'-B','-X','utf8']
        run('publish',python+['-m','unittest','discover','-s','publishing'])
        tests=(logs/'publish.log').read_text('utf8')
        assert 'Ran 22 tests' in tests and tests.strip().endswith('OK')
        run('bundle',['node','--max-old-space-size=4864','--max-semi-space-size=8',
                      'scripts/stage-pages.mjs',prev.PREVIEW],
            dict(LLM_BOOK_REVIEW_DIR=str(logs),GOMAXPROCS='3',GOMEMLIMIT='480MiB',RAYON_NUM_THREADS='3'))
        site,=logs.glob('pages-*')
        manifest=read(site/'manifest.json')
        assert manifest['tag']==prev.PREVIEW and not manifest['uploaded'] and len(manifest['release'])==29
        package=logs/'package'
        run('prepare',python+['publishing/prepare.py',str(site),'--source',meta['source'],'--out',str(package)])
        proof=read(package/'receipt.json')
        assert proof['commit']==meta['source'] and proof['rehearsal'] and not proof['uploaded']
        assert proof['site']['pages']==560 and proof['site']['local']==171 and proof['site']['remote']==29
        assert proof['repository']['routes']>=560 and not proof['repository']['fixed_revisions']
        assert proof['gzip_sha256']==stream_digest(package/proof['package'])
        assert proof['manifest_sha256']==digest(site/'manifest.json')
        prev.verify(root,meta['source'])
        run('receive',python+['publishing/check_local.py',str(site),str(package),str(lint)])
        result=read(package/'transport.json')
        assert result['prepared']==proof and not result['uploaded']
        assert result['read_back']==proof['tree_deployed'] and result['local_http_responses']==30
        assert result['transferred']==proof['gzip_bytes']+proof['trees']['release']['bytes']
        assert result['tests']==22
        prev.verify(root,meta['source'])
    assert not root.exists()
    record=dict(source=meta['source'],private=PIN,driver=digest(SELF),projection=meta,packs=hashes,
        selection=selection,visibility=visibility,installed=len(installed),actions=tasks,uploaded=False,
        tests=758,publishing=22,manifest=proof['manifest_sha256'],transport=result)
    write(logs/'ready.json',record)
    (logs/'ready.json').replace(logs/'build.json')
    print('reader check',record['source'],flush=True)
    prev.wait(logs,'verified.json',dict(source=record['source'],manifest=record['manifest']),40)
    final=read(logs/'verified.json')
    assert final['build']==record and not final['uploaded']
    return final


def main(source,packs,old,lint):
    report=SELF.with_suffix('.json')
    assert not report.exists() and shutil.disk_usage(packs).free>6_000_000_000
    assert git(ROOT,'rev-parse','HEAD').decode().strip()==PIN
    assert not git(ROOT,'diff','--cached','--name-only',PIN)
    with TemporaryDirectory(dir=packs,prefix='fresh-'+PIN[:9]+'-') as folder:
        print(Path(folder).name,flush=True)
        final=build(source,packs,old,lint,Path(folder))
    assert not Path(folder).exists() and not report.exists()
    assert git(ROOT,'rev-parse','HEAD').decode().strip()==PIN
    write(report,final)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    repo.last.shell()
    main(*(Path(s).resolve(strict=True) for s in sys.argv[1:]))
