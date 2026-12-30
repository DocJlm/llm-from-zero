"""Recover the exact already-scanned reader. Keep the match list in its disposable store."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import sys
from part17_reader_zip import ROOT, HERE, read, write, digest

review=import_module('reader-profile-20261230')
tail=review.tail
m=tail.m
run=m.runner
scan=m.scan
git=m.git
SELF=Path(__file__).resolve()
PROOF=read(review.NOTE)
OLD=PROOF['tail']['reader']


def locate(view):
    # This is an identity replay, not another scan of unaffected inputs.
    active,paths,commits,live=scan.catalog(view,run.TIP)
    assert run.trial.summary(set(live))==PROOF['initial']['reachable']
    assert len(commits)==2266 and len(active)==127911
    current={h for _,h in active.values()}
    chart=read(ROOT/tail.TABLE)['records']
    direct={p for r in chart for p in r['paths']}|{'HANDOFF.md'}
    assert len(direct)==347
    archives={o['before']:o['path'] for o in PROOF['projection']['projection']['packages']}
    pat=m.fields.patterns(view)
    targets={}
    checked=set()
    def search(keys):
        for oid,kind,data in scan.stream(view,sorted(keys)):
            assert kind=='blob' and scan.git_id(kind,data)==oid
            assert oid not in checked
            checked.add(oid)
            names=sorted(paths[oid])
            loc=[]
            if set(names)&set(archives.values()):
                key=sha256(data).hexdigest()
                if key not in archives:continue
                assert names==[archives[key]] and oid not in current
                for name,n,raw in scan.archive.entries('zip',data):
                    assert len(raw)==n
                    count=m.fields.matches(raw,pat)
                    if count:loc.append([[name],count])
                assert loc
            else:
                count=m.fields.matches(data,pat)
                if count:loc.append([[],count])
            if loc:targets[oid]=dict(paths=names,current=oid in current,locations=loc)
    names=direct|set(archives.values())
    search({h for h,v in paths.items() if v&names})
    print('mapped by name',len(targets),'of',PROOF['detail']['matchedObjects'],flush=True)
    if len(targets)<PROOF['detail']['matchedObjects']:
        search({h for h in paths.keys()-checked-current
                if any(p.endswith(('.json','.md','.py','.txt','.jsonl','.csv','.tsv','.log','.before')) for p in paths[h])})
    if len(targets)<PROOF['detail']['matchedObjects']:
        search(paths.keys()-checked-current)
    stats=Counter()
    places=Counter()
    for rec in targets.values():
        for trail,count in rec['locations']:
            label=('tip' if rec['current'] else 'prior')+('/member' if trail else '/file')
            stats[label]+=count
            places[label]+=1
    print('mapped',len(targets),places,stats,flush=True)
    assert len(targets)==PROOF['detail']['matchedObjects']
    assert places==PROOF['detail']['locations'] and all(v==PROOF['detail']['fields'][k] for k,v in stats.items())
    return active,dict(targets=targets,examined=len(checked),program=digest(SELF),source=digest(review.NOTE))


def store(view):
    p=view.parent/'screened.git'
    if not p.exists():
        p.mkdir()
        git(p,'init','--quiet','--bare','--initial-branch=edition')
        with (p/'objects/info/alternates').open('xb') as f:
            f.write((view.joinpath('objects').as_posix()+'\n').encode())
    assert p.resolve(strict=True)==p and not git(p,'remote')
    assert git(p,'rev-parse','--is-bare-repository').strip()==b'true' and not git(p,'for-each-ref')
    assert (p/'objects/info/alternates').read_text('utf8')==view.joinpath('objects').as_posix()+'\n'
    return p


def recover(view):
    review.check(PROOF)
    work=view.parent
    repo=store(view)
    active,marks=locate(view)
    write(work/'fields.json',marks)
    swaps,stamps,logs=m.transform(view,repo,marks,active)
    print('verified changed blobs',len(swaps),flush=True)
    assert len(swaps)==1141
    table=m.identities(view,active,swaps,stamps)
    assert table==read(ROOT/tail.TABLE)
    status=m.finalize(view,repo,active,swaps,logs)
    status['identities']=digest(ROOT/tail.TABLE)
    assert status==PROOF['projection']
    result=tail.append(view,repo,status)
    assert result==PROOF['tail']
    live=run.p.repo.reachable(repo,OLD)
    assert not swaps.keys()&live and run.trial.summary(live)==PROOF['repeat']['reachable']
    report=dict(source=digest(review.NOTE),program=digest(SELF),reader=OLD,
                tree=result['tree'],reachable=result['reachable'],objects=len(live),
                selected=marks['examined'],matched=len(marks['targets']),replaced=len(swaps),
                old=run.TIP,uploaded=False,independent=False)
    write(work/'screened.json',report)
    print('restored the checked reader',report,flush=True)


def reopen(path):
    view=run.reopen(Path(path))
    repo=store(view)
    result=read(view.parent/'screened.json')
    assert result['source']==digest(review.NOTE) and result['program']==digest(SELF)
    assert result['reader']==OLD and git(repo,'rev-parse',OLD+'^{tree}').strip().decode()==result['tree']
    return view,repo


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    run.h.b.repo.last.shell()
    recover(run.reopen(Path(sys.argv[1])))
