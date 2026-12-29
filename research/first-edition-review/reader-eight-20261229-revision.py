"""Independently transmit the two corrected indexes and their sparse-worktree regression test."""
from importlib import import_module
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import re
import sys
from part17_reader_zip import HERE,ROOT,read,write,digest

change=import_module('reader-eight-20261229-delta')
driver=change.driver
git,h,p,prev,trial=driver.git,driver.h,driver.p,driver.prev,driver.trial
SELF=Path(__file__).resolve()
PIN='23faeee46b155ba405f2568c6009ff527922f5c5'
INDEXES={'docs/.vitepress/media-packs.json':'checksums','docs/.vitepress/tensor-files.json':'listSHA256'}
TEST='tests/archive-inventory.test.mjs'


def transfer(work,update):
    view=work/'view.git'
    first=update['candidate']
    assert update['program']==digest(change.SELF) and update['private']==driver.PIN
    assert git(ROOT,'rev-parse',PIN+'^').decode().strip()==driver.PIN
    changes=h.his.transitions(git(ROOT,*h.his.RAW[:-1],driver.PIN+'..'+PIN))
    (rev,rows),=changes
    assert rev==PIN and len(rows)==3 and {x[0] for x in rows}==set(INDEXES)|{TEST}
    excluded,_=h.verify.verify()
    before=p.repo.reachable(view,first)
    assert trial.summary(before)==update['reachable'] and len(before)==update['objects']
    with TemporaryDirectory(dir=work) as name:
        temp=Path(name)
        files,scan=trial.delta(temp,changes,{},excluded)
        assert not read(temp/'delta-fields.json') and scan['members']==scan['field_files']==0
        assert all(trial.identify('blob',v.read_bytes())==k for k,v in files.items())
    git(view,'read-tree',first)
    entries=[]
    prior_files=p.step.files(view,first)
    current=dict(prior_files)
    for path,oldmode,original,mode,oid in rows:
        assert mode=='100644' and oid!=trial.ZERO
        if path==TEST:
            assert original==trial.ZERO and path not in prior_files
        else:
            assert prior_files[path]==(oldmode,original)
            chart=update['downloads']
            a,b=(git(view,'cat-file','blob',k) for k in [original,oid])
            assert a.replace(chart['chartBefore'].encode(),chart['chartAfter'].encode())==b
            assert a.count(chart['chartBefore'].encode())==1
        entries.append((mode+' '+oid+'\t'+path+'\0').encode())
        current[path]=(mode,oid)
    git(view,'update-index','-z','--index-info',data=b''.join(entries))
    tree=git(view,'write-tree').decode().strip()
    git(view,'read-tree','--empty')
    raw=git(ROOT,'cat-file','commit',rev)
    addr=prev.source.contact()
    deny=prev.source.needles(addr)
    local=h.his.variants(h.his.scan.local_paths(h.his.source.profile()))
    clean=prev.last.mask.render(raw,addr,first,deny,tree)
    assert clean.split(b'\n\n',1)[1]==raw.split(b'\n\n',1)[1]
    tip=git(view,'hash-object','-w','-t','commit','--stdin',data=clean).decode().strip()
    assert trial.identify('commit',clean)==tip and p.step.files(view,tip)==current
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
    assert len(public)==len(private)==1996 and not set(private)&live
    assert public[-2:]==[first,tip] and private[-2:]==[driver.PIN,PIN]
    selected=read(work/'selected.json')
    names={line[2:] for line in git(repo,'ls-files','-t','-z').decode().split('\0') if line.startswith('H ')}
    assert len(names)==selected['files']['selected']+1
    assert trial.summary(n+'\t'+prior_files[n][1] for n in names-{TEST})==selected['files']['names']
    total=selected['files']['bytes']
    for n in [*INDEXES,TEST]:
        assert (repo/n).read_bytes()==(ROOT/n).read_bytes()==git(repo,'show',tip+':'+n)
        if n!=TEST: total-=len(git(repo,'show',first+':'+n))
        total+=(repo/n).stat().st_size
    initial=work/'initial'
    initial.mkdir(exist_ok=True)
    for file in ('install.log','install-ok.json','catalog.log','catalog-ok.json','tests.log'):
        path=work/file
        if path.is_file() and not (initial/file).exists():
            path.rename(initial/file)
    failed=(initial/'tests.log').read_text('utf8')
    failures=sorted(x.split('\\')[-1] for x in re.findall(r'^not ok \d+ - (.+)$',failed,re.M))
    assert failures==[s+'.test.mjs' for s in ('diffusion-previews','lab-downloads','media-index','recorded-paths','tensor-files')]
    assert 'package list changed' in failed and 'rerun scripts/index-tensor-files.py' in failed
    result=dict(author=PIN,reader=tip,parent=first,tree=tree,objects=len(live),additional=len(added),
                pack=sha256(pack).hexdigest(),transferred=len(pack),reachable=trial.summary(live),commits=len(public),
                failed=failures,previousLog=digest(initial/'tests.log'),selected=len(names),bytes=total,
                program=digest(SELF),scanned=scan,blocked=len(excluded),standaloneDelta=True,uploaded=False)
    write(work/'correction.json',result)
    print(result,flush=True)


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    where=driver.directory(sys.argv[1])
    transfer(where,read(where/'update.json'))
