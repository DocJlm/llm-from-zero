"""One-use local edition receiver. Never configure a remote or store a second permanent clone."""
from importlib import import_module
from tempfile import TemporaryDirectory
from pathlib import Path
import shutil
import sys
import time
from part17_reader_zip import HERE,ROOT,read,write,digest

source=import_module('reader-supplements-20261228')
old=import_module('reader-supplements-20261228-verify')
h=source.h
git,his,trial,p,prev,receiver=h.git,h.his,h.trial,h.p,h.prev,h.receiver
PIN='cd0f0c44679a00602755e4da15ca2051caa83f0e'
SELF=Path(__file__).resolve()
NAME=SELF.stem
BEFORE=read(source.SELF.with_suffix('.json'))['projection']


def prepare(config,work):
    old.verify(config)
    view=work/'view.git'
    base=source.previous_view(config,view)
    with h.source_only(view):
        last,tree=source.extend(view,base,source.transitions())
        assert last==BEFORE
        tip=last['tip']
        seen=p.repo.reachable(view,tip)
        excluded,_=h.verify.verify()
        assert git(ROOT,'rev-parse',PIN+'^').decode().strip()==source.PIN
        changes=his.transitions(git(ROOT,*his.RAW[:-1],source.PIN+'..'+PIN))
        [(rev,items)]=changes
        assert rev==PIN and len(items)==7
        assert all(entry[0]=='HANDOFF.md' or entry[0].startswith('research/') for entry in items)
        with TemporaryDirectory(dir=work) as tmp:
            paths,scan=trial.delta(Path(tmp),changes,{},excluded)
            assert not scan['field_files'] and not read(Path(tmp)/'delta-fields.json')
            assert scan['new_handoffs']==1 and scan['members']==0
            ids={key:trial.identify('blob',f.read_bytes()) for key,f in paths.items()}
            assert all((ids[key]!=key)==(name=='HANDOFF.md') for name,*_,key in items)
            trial.store_files(view,'blob',{ids[key]:f for key,f in paths.items() if ids[key]!=key})
        commands=[]
        for name,previous,original,mode,key in items:
            assert mode=='100644' and key!=trial.ZERO
            if original==trial.ZERO:
                assert name not in tree
            else:
                assert tree[name][0]==previous
                assert (tree[name][1]!=original)==(name=='HANDOFF.md')
            tree[name]=(mode,ids[key])
            commands.append((mode+' '+ids[key]+'\t'+name+'\0').encode())
        git(view,'read-tree',tip)
        git(view,'update-index','-z','--index-info',data=b''.join(commands))
        newtree=git(view,'write-tree').decode().strip()
        raw=git(ROOT,'cat-file','commit',PIN)
        addr=prev.source.contact()
        deny=prev.source.needles(addr)
        local=his.variants(his.scan.local_paths(his.source.profile()))
        clean=prev.last.mask.render(raw,addr,tip,deny,newtree)
        assert raw.split(b'\n\n',1)[1]==clean.split(b'\n\n',1)[1]
        key=git(view,'hash-object','-w','-t','commit','--stdin',data=clean).decode().strip()
        assert trial.identify('commit',clean)==key and p.step.files(view,key)==tree
        assert git(view,'rev-parse',key+'^').decode().strip()==tip
        live=p.repo.reachable(view,key)
        assert seen<live and len(excluded)==34 and not live & excluded
        assert not live & {k for k,v in ids.items() if k!=v}
        for oid,kind,raw in trial.raw_items(view,sorted(live-seen)):
            assert oid==trial.identify(kind,raw) and not prev.source.matched(raw,deny) and not his.matches(raw,local)
        authors=p.step.files(ROOT,PIN)
        omitted=set(authors)-tree.keys()
        assert not tree.keys()-authors.keys() and len(omitted)==8
        assert trial.summary(omitted)==h.proof['build']['difference']['omittedDigest']
        assert sum(authors[name]!=tree[name] for name in tree)==1341
        assert git(view,'show',key+':'+p.MANIFEST)==git(view,'show',tip+':'+p.MANIFEST)
        git(view,'fsck','--connectivity-only','--no-dangling',key)
        git(view,'read-tree','--empty')
        git(view,'update-ref','refs/heads/candidate',key,tip)
        info=dict(candidate=key,private=PIN,base=source.rec.READER,tree=newtree,commits=1967,objects=len(live),
                  reachable=trial.summary(live),pairs=last['pairs']+[[PIN,key]],added=len(live-seen),
                  scanned=scan,prior=last,unchangedDownloadTable=True,omitted=8,modified=1341)
    assert not (view/'objects/info/alternates').exists()
    write(work/'source.json',info)
    print('sender',key,len(live),scan,flush=True)


def receive(work):
    info=read(work/'source.json')
    tip=info['candidate']
    dest=work/'reader'
    blocked,_=h.verify.verify()
    assert info['private']==PIN and not (work/'view.git/objects/info/alternates').exists()
    assert not git(work/'view.git','remote')
    if not (work/'transferred.json').exists():
        receiver.transfer(work,ROOT,dest,dict(info,excluded=dict.fromkeys(blocked)))
    assert git(dest,'rev-parse','HEAD').decode().strip()==tip
    assert not git(dest,'remote') and git(dest,'for-each-ref','--format=%(refname)').decode().splitlines()==[p.a.anchor]
    for name in ['objects/info/alternates','objects/info/http-alternates','info/grafts','shallow','commondir']:
        assert not (dest/'.git'/name).exists()
    for f in (dest/'.git/objects').rglob('*'):
        assert not f.is_symlink() and not f.is_junction() and (not f.is_file() or f.stat().st_nlink==1)
    inventory=trial.inventory(dest)
    assert p.repo.reachable(dest,tip)==inventory.keys() and not blocked & inventory.keys()
    assert trial.summary(inventory)==info['reachable'] and len(inventory)==info['objects']
    blobs=[v for kind,v in inventory.values() if kind=='blob']
    assert max(blobs)<100*1024**2
    receiver.scope.check_objects(dest,blocked,h.pr.blocked['current'])
    private=prev.source.validate(ROOT,PIN,prev.source.contact())
    public=prev.source.validate(dest,tip,prev.source.MASK)
    assert len(private)==len(public)==info['commits'] and not set(private)&inventory.keys()
    assert list(map(list,zip(private[-5:],public[-5:],strict=True)))==info['pairs']
    assert git(dest,'rev-parse',tip+'^{tree}').decode().strip()==info['tree']
    packs=read(work/'ranges.json')
    assert len(packs['rows'])==len(list((dest/'.git/objects/pack').glob('*.pack')))==packs['ranges']
    for row in packs['rows']:
        pack=row['pack']
        path=dest/'.git/objects/pack'/('pack-'+pack['id']+'.pack')
        assert pack['bytes']==path.stat().st_size and digest(path.with_suffix('.idx'))==pack['index']
    print('strict full object check',len(inventory),flush=True)
    git(dest,'fsck','--full','--strict','--no-reflogs','--no-progress',tip)
    write(work/'integrity.json',dict(**info,blobs=len(blobs),largest=max(blobs),blocked=len(blocked),
          packs=packs,strict=True,independent=True,remotes=0,alternates=False,copy=digest(receiver.SELF),driver=digest(SELF)))
    print('self-contained reader',tip,flush=True)


def directory(path):
    root=Path(path).resolve(strict=True)
    assert not root.is_relative_to(ROOT) and root.name.startswith('new-edition-')
    assert digest(root.parent/'reader-e99be2bb4-recipe.json')==source.PREVIOUS['privateInput']
    return root


def run(config):
    assert not config.is_relative_to(ROOT) and digest(config)==source.PREVIOUS['privateInput']
    assert shutil.disk_usage(config.parent).free>21_000_000_000
    with TemporaryDirectory(dir=config.parent,prefix='new-edition-') as name:
        work=directory(name)
        print(work.name,flush=True)
        prepare(config,work)
        receive(work)
        # Other checks run separately against this same temporary, unlinked receiver.
        deadline=time.monotonic()+7200
        while not (work/'complete.json').is_file():
            if time.monotonic()>deadline:
                raise TimeoutError('Temporary review expired')
            if (work/'stop-review').exists():
                raise RuntimeError('Review stopped')
            time.sleep(2)
        final=read(work/'complete.json')
        assert final['integrity']==read(work/'integrity.json') and not final['uploaded']
        stats=[f.stat().st_size for f in work.rglob('*') if f.is_file()]
        print('releasing',len(stats),sum(stats),flush=True)
    assert not work.exists()
    write(SELF.with_suffix('.json'),dict(**final,released=True,removedFiles=len(stats),removedBytes=sum(stats)))
    print('released',flush=True)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    h.b.repo.last.shell()
    run(Path(sys.argv[1]).resolve(strict=True))
