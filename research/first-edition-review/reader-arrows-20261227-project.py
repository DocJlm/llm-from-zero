"""Apply ten author revisions on top of the verified reader history, in a temporary repo."""
from importlib import import_module
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from part17_reader_zip import ROOT,HERE,read,write,digest

SELF=Path(__file__).resolve()
stage=import_module('reader-arrows-20261227-stage')
a,b,PIN=stage.older.a,stage.b,stage.PIN
BASE=stage.older.PIN
repo,prev,step,trial,git=b.repo,b.prev,b.step,b.trial,b.git
history,tools=b.history,b.tools
START=stage.START


PROGRESS={'HANDOFF.md':38,'research/PROJECT.md':15}


def screen(scratch,delta):
    """Only existing, verified directory redactions are permitted in either of the two logs."""
    from collections import Counter
    from hashlib import sha256
    profile=history.source.profile()
    masks=tools.masks(Path(profile))
    paths=history.scan.local_paths(profile)
    variants=history.variants(paths)
    targets={h:name for _,rows in delta for name,_,_,_,h in rows}
    assert len(targets)==sum(len(rows) for _,rows in delta)
    assert trial.ZERO not in targets
    prior={}
    for name,n in PROGRESS.items():
        original=git(ROOT,'show',BASE+':'+name)
        masked,count=tools.replace_home(original,masks)
        assert count==n==tools.compare(original,masked,masks,{})
        prior[name]=(original,masked)
    versions=Counter()
    stats=Counter()
    blobs={}
    for h,kind,data in trial.raw_items(ROOT,sorted(targets)):
        name=targets[h]
        assert kind=='blob' and trial.identify('blob',data)==h
        assert not history.matches(name.encode(),variants)
        body=data
        if name in PROGRESS:
            original,reference=prior[name]
            body,count=tools.replace_home(data,masks)
            assert tools.compare(data,body,masks,{})==count==PROGRESS[name]
            # All local directory mentions belong to the old text after the first heading.
            i=original.index(b'\n\n')+2
            assert data[:i]==original[:i] and data.endswith(original[i:])
            assert body[:i]==reference[:i] and body.endswith(reference[i:])
            assert data[:-len(original[i:])]==body[:-len(reference[i:])]
            stats['mentions']+=count
            versions[name]+=1
        assert not history.matches(body,variants)
        assert not history.scan.scan_text(body,paths)[1],name
        assert not history.scan.archive_type([name],body),name
        assert trial.tree_trial.safe_bytes(body,[name],variants)==0
        stats['bytes']+=len(data)
        stats['objects']+=1
        f=scratch/h
        with f.open('xb') as stream:
            stream.write(body)
        assert sha256(f.read_bytes()).digest()==sha256(body).digest()
        blobs[h]=f
    assert versions=={'HANDOFF.md':6}
    assert stats['mentions']==228 and blobs.keys()==targets.keys()
    return blobs,dict(stats,versions=dict(versions),statuses=len(targets),field_files=0,members=0)


def locate(logs):
    assert logs.name.startswith('sync-') and logs.resolve(strict=True)==logs
    meta=read(logs/'ready.json')
    root=logs.parent/meta['root']
    assert root.name.startswith('unpack-') and root.parent==logs.parent and root.resolve(strict=True)==root
    assert meta['owner']==digest(Path(stage.__file__)) and meta['private']==PIN and meta['base']==START
    assert meta['names']==digest(logs/'baseline.json') and meta['prior']==digest(stage.receipt)
    assert not git(root,'remote') and not (root/'.git/objects/info/alternates').exists()
    assert git(ROOT,'rev-parse','HEAD').decode().strip()==PIN
    return root,meta


def extend(root,logs):
    current=step.files(root,START)
    names=set(read(logs/'baseline.json'))
    assert git(root,'rev-parse','HEAD').decode().strip()==START
    initial=repo.reachable(root,START)
    delta=history.transitions(git(ROOT,*history.RAW[:-1],BASE+'..'+PIN))
    added={name for rev,rows in delta for name,*_ in rows}
    assert len(delta)==10 and len(added)==104 and delta[-1][0]==PIN
    print('previous projection',START,len(initial),flush=True)
    addr=prev.source.contact()
    deny=prev.source.needles(addr)
    pattern=history.variants(history.scan.local_paths(history.source.profile()))
    with TemporaryDirectory(dir=logs,prefix='files-') as tiny:
        blobs,stats=screen(Path(tiny),delta)
        assert stats['field_files']==0 and stats['objects']==stats['statuses']==121
        assert stats['versions']['HANDOFF.md']==6
        assert not any(prev.source.matched(f.read_bytes(),deny) for f in blobs.values())
        ids={h:trial.identify('blob',f.read_bytes()) for h,f in blobs.items()}
        trial.store_files(root,'blob',{ids[h]:p for h,p in blobs.items()})
    git(root,'read-tree',START)
    left,right=BASE,START
    pairs=[]
    for rev,rows in delta:
        request=[]
        for name,oldmode,before,mode,after in rows:
            assert name.split('/')[0] in {'docs','scripts','tests','research','README.md','HANDOFF.md','START_HERE.md'}
            assert mode=='100644' and after in ids and not history.matches(name.encode(),pattern)
            if before==trial.ZERO:
                assert name not in current
            else:
                target=ids.get(before,before)
                if name in PROGRESS and before not in ids:
                    raw=git(ROOT,'cat-file','blob',before)
                    masked,n=tools.replace_home(raw,tools.masks(Path(history.source.profile())))
                    assert n==PROGRESS[name] and tools.compare(raw,masked,tools.masks(Path(history.source.profile())),{})==n
                    target=trial.identify('blob',masked)
                assert current[name]==(oldmode,target),name
            assert (ids[after]!=after)==(name in PROGRESS)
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
    assert len(author)==len(candidate)==stage.prior['projection']['commits']+len(delta)==1854
    assert list(map(list,zip(author[-len(delta):],candidate[-len(delta):],strict=True)))==pairs
    reachable=repo.reachable(root,right)
    assert trial.summary(initial)==stage.prior['projection']['reachable']
    assert initial<reachable and trial.inventory(root).keys()==reachable and not reachable.intersection(author)
    for oid,kind,data in trial.raw_items(root,sorted(reachable-initial)):
        assert trial.identify(kind,data)==oid and not prev.source.matched(data,deny)
        assert not history.matches(data,pattern)
    assert not any(h in reachable for h,v in ids.items() if h!=v)
    assert len(pairs)==len(delta)
    assert all(git(root,'rev-parse',rev+'^').decode().strip()==parent
               for (_,rev),parent in zip(pairs,[START]+[r for _,r in pairs[:-1]],strict=True))
    print('checking object integrity',len(reachable),flush=True)
    git(root,'fsck','--full','--strict','--no-reflogs','--no-progress',right)
    git(root,'update-ref',a.anchor,right,START)
    git(root,'read-tree','--empty')
    return current,names|added,dict(source=right,private=PIN,pairs=pairs,base=START,commits=len(candidate),
        changes=stats,paths=len(added),entries=len(current),new=len(reachable-initial),objects=len(reachable),
        reachable=trial.summary(reachable),strict=True,remotes=0,alternates=False)


def compare(root,current,tip):
    author=step.files(ROOT,PIN)
    before=step.files(ROOT,BASE)
    last=step.files(root,START)
    missing=sorted(author.keys()-current.keys())
    modified={k for k in current if current[k]!=author[k]}
    assert len(missing)==8 and missing==sorted(before.keys()-last.keys())
    assert not current.keys()-author.keys() and all(k.startswith('labs/114-multimodal-evidence/') and k.endswith('.wav') for k in missing)
    assert len({author[k][1] for k in missing})==2
    assert trial.summary(missing)==a.earlier.prior['visibility']['omittedDigest']
    assert modified=={k for k in last if last[k]!=before[k]}
    assert all((current[k],author[k])==(last[k],before[k]) for k in modified if k not in PROGRESS)
    assert set(PROGRESS)<=modified
    for k,n in PROGRESS.items():
        assert tools.compare(git(ROOT,'show',PIN+':'+k),git(root,'show',tip+':'+k),
                             tools.masks(Path(history.source.profile())),{})==n
    index=a.v.table(git(root,'show',tip+':'+a.v.TABLE))
    reader=a.v.verify(index,a.v.load(root,tip,index))
    assert reader==stage.prior['difference']['records']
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
    # Use the recorded checkout plus new files and lab-specific fixtures.
    names.update(k for k in current if k.startswith(('labs/90-','labs/91-','labs/92-')))
    names.update(['research/application-rag-eval-lab-freeze.json','research/reading/application-rag-eval-hand-inputs.json',
                  'research/results/application-rag-eval-hand-v1.json'])
    names.update(['labs/15-batches-loss-optimization/batches_loss_optimization.py'])
    names.update(k for k in current if k.startswith('labs/202-graph-paths/'))
    assert {'research/reading/rag-arrows-20261227.json','docs/.vitepress/tensor-files.json',
            'research/first-edition-review/edge-budget-20261227-practice.py'} <= names
    assert {'research/reading/qwen4-shards-20261227.json','research/reading/qwen4-pieces-20261227.json',
            'research/first-edition-review/axis-inputs-20261227.json','START_HERE.md'}<=names
    table='research/bge-m3-v1/paper.json'
    names.add(table)
    old=logs.parent/header['old']
    assert old.resolve()==old and old.name.startswith('queues-') and old.parent==logs.parent
    if (logs/'selection.json').exists() and not (root/table).exists():
        # Keep the earlier checkout receipt. Retry this step without replaying Git history.
        first=read(logs/'selection.json')
        assert first['selected']==8574 and read(logs/'projection.json')['projection']==tail
        for name in ('selection','projection'):
            target=logs/(name+'-before-bge.json')
            assert not target.exists()
            (logs/(name+'.json')).rename(target)
    if not (logs/'selection.json').exists():
        selected=b.base.base_review.checkout(root,old,current,names,tip)
        write(logs/'selection.json',selected)
    assert read(logs/'selection.json')['selected']==8575
    assert digest(root/table)==read(root/'research/reading/rank-gain-20261227-miracl.json')['table']
    prev.verify(root,tip)
    print('checked out',read(logs/'selection.json')['selected'],tip,flush=True)
    write(logs/'projection.json',dict(projection=tail,difference=diff,driver=digest(SELF),
           selection=read(logs/'selection.json'),owner=header['owner'],packs=header['packs'],prior=header['prior']))


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    repo.last.shell()
    main(Path(sys.argv[1]).resolve(strict=True))
