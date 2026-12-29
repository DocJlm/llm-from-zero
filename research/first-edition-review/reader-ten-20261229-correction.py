"""Apply the catalog correction and the offline regression test in a separate local transfer."""
from importlib import import_module
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
from part17_reader_zip import HERE,ROOT,read,write,digest

change=import_module('reader-ten-20261229-delta')
driver=change.driver
git,h,p,prev,trial=driver.git,driver.h,driver.p,driver.prev,driver.trial
SELF=Path(__file__).resolve()
PIN='74c70ea118b83b32f10cd46ed88f89a154404cf3'
CAT='docs/.vitepress/theme/data/catalog.json'
TEST='tests/catalog-source-versions.test.mjs'


def check_catalog(first,second):
    import json
    a,b=map(json.loads,[first,second])
    assert len(a)==len(b)==560
    delta=[(x,y) for x,y in zip(a,b,strict=True) if x!=y]
    (x,y),=delta
    assert x['order']==y['order']==1008 and y['kind']=='course'
    assert x['sources'][:-2]==y['sources'][:-2]
    assert [v['url'] for v in x['sources']]==[v['url'] for v in y['sources']]
    assert x['sources'][-1]['title']!=y['sources'][-1]['title']
    assert [k for k in x if x[k]!=y[k]]==['sources']
    x['sources']=y['sources']
    assert a==b and '2026-12-29' in y['sources'][-1]['version']


def transfer(work,update):
    view=work/'view.git'
    first=update['candidate']
    assert update['program']==digest(change.SELF) and update['private']==driver.PIN
    assert git(ROOT,'rev-parse',PIN+'^').decode().strip()==driver.PIN
    changes=h.his.transitions(git(ROOT,*h.his.RAW[:-1],driver.PIN+'..'+PIN))
    assert len(changes)==1 and changes[0][0]==PIN and {r[0] for r in changes[0][1]}=={CAT,TEST}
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
            if path==CAT:
                assert current[path]==(oldmode,original)
                check_catalog(*(git(view,'cat-file','blob',k) for k in [original,oid]))
            else:
                assert path==TEST and original==trial.ZERO and path not in current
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
    assert len(public)==len(private)==2023 and not set(private)&live
    assert public[-2:]==[first,tip] and private[-2:]==[driver.PIN,PIN]
    assert git(repo,'rev-parse','HEAD').strip().decode()==tip
    selected=read(work/'selected.json')['files']
    names={line[2:] for line in git(repo,'ls-files','-t','-z').decode().split('\0') if line.startswith('H ')}
    assert len(names)==selected['selected']+1 and {CAT,TEST}<=names
    assert trial.summary(n+'\t'+prior_files[n][1] for n in names-{TEST})==selected['names']
    total=selected['bytes']-len(git(view,'show',first+':'+CAT))
    for name in [CAT,TEST]:
        assert (repo/name).read_bytes()==(ROOT/name).read_bytes()==git(repo,'show',tip+':'+name)
        total+=(repo/name).stat().st_size
    result=dict(author=PIN,reader=tip,parent=first,tree=tree,pairs=pairs,objects=len(live),additional=len(added),
                pack=sha256(pack).hexdigest(),transferred=len(pack),reachable=trial.summary(live),commits=len(public),
                catalog=digest(repo/CAT),selected=len(names),bytes=total,
                program=digest(SELF),scanned=scan,blocked=len(excluded),standaloneDelta=True,uploaded=False)
    write(work/'correction.json',result)
    print(result,flush=True)


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    h.b.repo.last.shell()
    work=driver.directory(sys.argv[1])
    assert not (work/'correction.json').exists()
    transfer(work,read(work/'update.json'))
