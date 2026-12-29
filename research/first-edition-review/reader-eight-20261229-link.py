"""Transmit the fixed Lab13 link and subpixel reading line and preserve the earlier rehearsal result separately."""
from importlib import import_module
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
from part17_reader_zip import HERE,ROOT,read,write,digest

change=import_module('reader-eight-20261229-delta')
driver=change.driver
git,h,p,prev,trial=driver.git,driver.h,driver.p,driver.prev,driver.trial
SELF=Path(__file__).resolve()
previous=import_module('reader-eight-20261229-revision')
LINK='63eab5b6a4eec0739135578416b9c08000222d45'
POSITION_COMMIT='d99a2343bdbdcd0e8a62e417cdb32ac39f81af91'
PIN='3aedd9a12c63faab06067e09e40bfebf0b02127e'
PROGRESS='docs/.vitepress/theme/components/ReadingProgress.vue'
POSITION=["docs/.vitepress/theme/utils/readingPosition.js","tests/reading-position.test.mjs"]
MAP='docs/.vitepress/theme/data/course-labs.json'
TEST='tests/lab-directory.test.mjs'


def transfer(work,update):
    view=work/'view.git'
    first=update['reader']
    assert update['program']==digest(previous.SELF) and update['author']==previous.PIN
    assert git(ROOT,'rev-parse',PIN+'^^^').decode().strip()==previous.PIN
    changes=h.his.transitions(git(ROOT,*h.his.RAW[:-1],previous.PIN+'..'+PIN))
    assert [rev for rev,rows in changes]==[LINK,POSITION_COMMIT,PIN]
    assert [{r[0] for r in rows} for rev,rows in changes]==[{MAP,TEST},set(POSITION),set(POSITION)|{PROGRESS}]
    excluded,_=h.verify.verify()
    before=p.repo.reachable(view,first)
    assert trial.summary(before)==update['reachable'] and len(before)==update['objects']
    with TemporaryDirectory(dir=work) as name:
        temp=Path(name)
        files,scan=trial.delta(temp,changes,{},excluded)
        assert not read(temp/'delta-fields.json') and scan['members']==scan['field_files']==0
        assert all(trial.identify('blob',v.read_bytes())==k for k,v in files.items())
    prior_files=p.step.files(view,first)
    current=dict(prior_files)
    tip=first
    pairs=[]
    for rev,rows in changes:
        git(view,'read-tree',tip)
        entries=[]
        for path,oldmode,original,mode,oid in rows:
            assert mode=='100644' and oid!=trial.ZERO
            assert current[path]==(oldmode,original)
            if path==MAP:
                a,b=(git(view,'cat-file','blob',k) for k in [original,oid])
                target='重复一百次-仍然是同一组操作'.encode()
                assert a.count(target)==1 and a.replace(target,b'read-regression-log')==b
            entries.append((mode+' '+oid+'\t'+path+'\0').encode())
            current[path]=(mode,oid)
        git(view,'update-index','-z','--index-info',data=b''.join(entries))
        tree=git(view,'write-tree').decode().strip()
        git(view,'read-tree','--empty')
        raw=git(ROOT,'cat-file','commit',rev)
        addr=prev.source.contact()
        deny=prev.source.needles(addr)
        local=h.his.variants(h.his.scan.local_paths(h.his.source.profile()))
        clean=prev.last.mask.render(raw,addr,tip,deny,tree)
        assert clean.split(b'\n\n',1)[1]==raw.split(b'\n\n',1)[1]
        tip=git(view,'hash-object','-w','-t','commit','--stdin',data=clean).decode().strip()
        assert trial.identify('commit',clean)==tip and p.step.files(view,tip)==current
        pairs.append([rev,tip])
    live=p.repo.reachable(view,tip)
    added=live-before
    assert before<live and len(excluded)==34 and not live & excluded
    for oid,kind,body in trial.raw_items(view,sorted(added)):
        assert trial.identify(kind,body)==oid and not prev.source.matched(body,deny) and not h.his.matches(body,local)
    pack=git(view,'pack-objects','--stdout','--no-reuse-delta','--threads=1',
             data=('\n'.join(sorted(added))+'\n').encode())
    assert int.from_bytes(pack[8:12],'big')==len(added)
    with TemporaryDirectory(dir=work) as temp:
        dest=Path(temp)
        git(dest,'init','--quiet','--bare','--initial-branch=edition')
        assert not trial.inventory(dest) and not git(dest,'remote')
        git(dest,'index-pack','--stdin',data=pack)
        path,=(dest/'objects/pack').glob('*.pack')
        assert not (dest/'objects/info/alternates').exists()
        assert digest(path)==sha256(pack).hexdigest()
        git(dest,'verify-pack',str(path.with_suffix('.idx')))
        assert trial.inventory(dest).keys()==added
        for oid,kind,body in trial.raw_items(dest,sorted(added)):
            assert trial.identify(kind,body)==oid
    repo=work/'reader'
    incoming=work/'incoming.git'
    assert not git(repo,'remote') and not git(incoming,'remote')
    if git(repo,'rev-parse','HEAD').strip().decode()==first:
        prev.verify(repo,first)
        git(incoming,'index-pack','--stdin',data=pack)
        git(incoming,'update-ref',p.a.anchor,tip,first)
        git(repo,'checkout','--quiet','--detach',tip)
    prev.verify(repo,tip)
    assert p.step.files(repo,tip)==current and p.repo.reachable(repo,tip)==live
    git(incoming,'fsck','--connectivity-only','--no-dangling',tip)
    public=prev.source.validate(repo,tip,prev.source.MASK)
    private=prev.source.validate(ROOT,PIN,addr)
    assert len(public)==len(private)==1999 and not set(private)&live
    assert public[-4:]==[first]+[row[1] for row in pairs] and private[-4:]==[previous.PIN,LINK,POSITION_COMMIT,PIN]
    names={line[2:] for line in git(repo,'ls-files','-t','-z').decode().split('\0') if line.startswith('H ')}
    assert len(names)==update['selected']
    selected=read(work/'selected.json')['files']
    # selected.json records the initial checkout, before the two generated indexes changed.
    initial_files=p.step.files(view,update['parent'])
    assert set(prior_files)-set(initial_files)=={previous.TEST}
    assert {n for n in initial_files if initial_files[n]!=prior_files[n]}==set(previous.INDEXES)
    assert trial.summary(n+'\t'+initial_files[n][1] for n in names-{previous.TEST})==selected['names']
    total=update['bytes']
    for name in [MAP,TEST,PROGRESS,*POSITION]:
        assert (repo/name).read_bytes()==(ROOT/name).read_bytes()==git(repo,'show',tip+':'+name)
        total+=(repo/name).stat().st_size-len(git(repo,'show',first+':'+name))
    parent=work/'before-link'
    parent.mkdir(exist_ok=True)
    assert parent.resolve(strict=True).parent==work
    # Move only our own earlier run products inside this one temporary directory.
    keep={'previous.json','verified.json','source.json','base-ok.json','update.json','selected.json','correction.json',
          'view.git','incoming.git','delta.git','reader','initial','before-link','link.json'}
    for item in work.iterdir():
        if item.name in keep:continue
        assert item.resolve(strict=True)==work/item.name and not item.is_symlink() and not item.is_junction()
        dest=parent/item.name
        assert dest.resolve().parent==parent and not dest.exists()
        item.rename(dest)
    earlier=read(parent/'build.json')
    assert earlier['source']==first and earlier['tests']==928 and not earlier['uploaded']
    stage,=parent.glob('pages-*')
    assert digest(stage/'manifest.json')==earlier['manifest']
    from urllib.parse import unquote
    html=(stage/'pages/zh-cn/labs/index.html').read_text('utf8')
    target=(stage/'pages/zh-cn/course/04-neural-networks/training-step.html').read_text('utf8')
    assert 'training-step#重复一百次-仍然是同一组操作' in unquote(html)
    assert 'id="重复一百次-仍然是同一组操作"' not in target and 'id="read-regression-log"' in target
    # Discard only the previous generated output and its local rehearsal archive.
    # The first reader commit and the old manifests remain verifiable.
    artifacts=[stage,parent/'package']
    assert stage.name.startswith('pages-') and digest(artifacts[1]/'receipt.json')
    assert read(artifacts[1]/'receipt.json')==earlier['transport']['prepared']
    for folder in artifacts:
        assert folder.resolve(strict=True).parent==parent and not folder.is_junction() and not folder.is_symlink()
    with TemporaryDirectory(dir=work,prefix='expired-stage-') as name:
        holder=Path(name).resolve(strict=True)
        assert holder.parent==work
        for folder in artifacts:
            target=holder/folder.name
            assert target.resolve().parent==holder and not target.exists()
            folder.rename(target)
    assert not holder.exists()
    result=dict(author=PIN,reader=tip,parent=first,tree=tree,pairs=pairs,objects=len(live),additional=len(added),
                pack=sha256(pack).hexdigest(),transferred=len(pack),reachable=trial.summary(live),commits=len(public),
                before=earlier['manifest'],invalidLink='Lab13',selected=len(names),bytes=total,
                program=digest(SELF),scanned=scan,blocked=len(excluded),standaloneDelta=True,uploaded=False)
    write(work/'link.json',result)
    print(result,flush=True)


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    where=driver.directory(sys.argv[1])
    assert not (where/'link.json').exists()
    transfer(where,read(where/'correction.json'))
