"""Apply the five December changes on top of the verified reader history, in a temporary repo."""
from importlib import import_module
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from part17_reader_zip import ROOT,HERE,read,write,digest

SELF=Path(__file__).resolve()
stage=import_module('unified-20261227-stage')
a,b,PIN=stage.a,stage.b,stage.PIN
repo,prev,step,trial,git=b.repo,b.prev,b.step,b.trial,b.git
history,tools=b.history,b.tools
START=stage.old_receipt['project']['source']


def locate(logs):
    assert logs.name.startswith('unified-') and logs.resolve(strict=True)==logs
    meta=read(logs/'ready.json')
    root=logs.parent/meta['root']
    assert root.name.startswith('unpack-') and root.parent==logs.parent and root.resolve(strict=True)==root
    assert meta['owner']==digest(Path(stage.__file__)) and meta['private']==PIN and meta['base']==START
    assert meta['names']==digest(logs/'known.json') and meta['prior']==digest(stage.previous)
    assert not git(root,'remote') and not (root/'.git/objects/info/alternates').exists()
    assert git(ROOT,'rev-parse','HEAD').decode().strip()==PIN
    return root,meta


def extend(root,logs):
    current=step.files(root,START)
    names=set(read(logs/'known.json'))
    assert git(root,'rev-parse','HEAD').decode().strip()==START
    initial=repo.reachable(root,START)
    delta=history.transitions(git(ROOT,*history.RAW[:-1],a.PIN+'..'+PIN))
    added={name for rev,rows in delta for name,*_ in rows}
    assert len(delta)==5 and len(added)==32 and delta[-1][0]==PIN
    print('previous projection',START,len(initial),flush=True)
    addr=prev.source.contact()
    deny=prev.source.needles(addr)
    pattern=history.variants(history.scan.local_paths(history.source.profile()))
    with TemporaryDirectory(dir=logs,prefix='files-') as tiny:
        blobs,stats=trial.delta(Path(tiny),delta,{},set())
        assert stats['field_files']==0 and stats['objects']==stats['statuses']==37
        assert stats['new_handoffs']==2
        assert not any(prev.source.matched(f.read_bytes(),deny) for f in blobs.values())
        ids={h:trial.identify('blob',f.read_bytes()) for h,f in blobs.items()}
        trial.store_files(root,'blob',{ids[h]:p for h,p in blobs.items()})
    git(root,'read-tree',START)
    left,right=a.PIN,START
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
    assert git(root,'for-each-ref','--format=%(refname)').decode().splitlines()==[a.anchor]
    assert step.files(root,right)==current
    assert not git(root,'remote') and not (root/'.git/objects/info/alternates').exists()
    author=prev.source.validate(ROOT,PIN,addr)
    candidate=prev.source.validate(root,right,prev.source.MASK)
    assert len(author)==len(candidate)==1821
    assert list(map(list,zip(author[-5:],candidate[-5:],strict=True)))==pairs
    reachable=repo.reachable(root,right)
    assert initial<reachable and trial.inventory(root).keys()==reachable and not reachable.intersection(author)
    for oid,kind,data in trial.raw_items(root,sorted(reachable-initial)):
        assert trial.identify(kind,data)==oid and not prev.source.matched(data,deny)
        assert not history.matches(data,pattern)
    assert not any(h in reachable for h,v in ids.items() if h!=v)
    print('checking object integrity',len(reachable),flush=True)
    git(root,'fsck','--full','--strict','--no-reflogs','--no-progress',right)
    git(root,'update-ref',a.anchor,right,START)
    git(root,'read-tree','--empty')
    return current,names|added,dict(source=right,private=PIN,pairs=pairs,base=START,commits=len(candidate),
        changes=stats,paths=len(added),entries=len(current),new=len(reachable-initial),objects=len(reachable),
        reachable=trial.summary(reachable),strict=True,remotes=0,alternates=False)


def compare(root,current,tip):
    author=step.files(ROOT,PIN)
    before=step.files(ROOT,a.PIN)
    last=step.files(root,START)
    missing=sorted(author.keys()-current.keys())
    modified={k for k in current if current[k]!=author[k]}
    assert len(missing)==8 and missing==sorted(before.keys()-last.keys())
    assert not current.keys()-author.keys() and all(k.startswith('labs/114-multimodal-evidence/') and k.endswith('.wav') for k in missing)
    assert len({author[k][1] for k in missing})==2
    assert trial.summary(missing)==a.earlier.prior['visibility']['omittedDigest']
    assert modified=={k for k in last if last[k]!=before[k]}
    assert all((current[k],author[k])==(last[k],before[k]) for k in modified if k!='HANDOFF.md')
    index=a.v.table(git(root,'show',tip+':'+a.v.TABLE))
    reader=a.v.verify(index,a.v.load(root,tip,index))
    assert reader==stage.old_receipt['validation']['reader']
    return dict(private=len(author),omitted=len(missing),modified=len(modified),same=len(current)-len(modified),
                omittedDigest=trial.summary(missing),modifiedDigest=trial.summary(modified),records=reader)


def main(logs):
    root,header=locate(logs)
    if not (logs/'tail.json').exists():
        current,names,tail=extend(root,logs)
        write(logs/'tail.json',tail)
        write(logs/'names.json',sorted(names))
    tail=read(logs/'tail.json')
    tip=tail['source']
    assert tail['private']==PIN and tail['base']==START and tail['strict']
    assert git(root,'rev-parse','HEAD').decode().strip()==tip and not git(root,'remote')
    current=step.files(root,tip)
    diff=compare(root,current,tip)
    print('same, changed, omitted',diff['same'],diff['modified'],diff['omitted'],flush=True)
    names=set(read(logs/'names.json'))
    # Check every fresh source from the actual commits, plus the evidence consumed by Lab92 tests.
    names.update(k for k in current if k.startswith(('labs/90-','labs/91-','labs/92-')))
    names.update(['research/application-rag-eval-lab-freeze.json','research/reading/application-rag-eval-hand-inputs.json',
                  'research/results/application-rag-eval-hand-v1.json'])
    old=logs.parent/header['old']
    assert old.resolve()==old and old.name.startswith('queues-') and old.parent==logs.parent
    if not (logs/'selection.json').exists():
        selected=b.base.base_review.checkout(root,old,current,names,tip)
        write(logs/'selection.json',selected)
    prev.verify(root,tip)
    print('checked out',read(logs/'selection.json')['selected'],tip,flush=True)
    write(logs/'projection.json',dict(projection=tail,difference=diff,driver=digest(SELF),
           selection=read(logs/'selection.json'),owner=header['owner'],packs=header['packs'],prior=header['prior']))


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    repo.last.shell()
    main(Path(sys.argv[1]).resolve(strict=True))
