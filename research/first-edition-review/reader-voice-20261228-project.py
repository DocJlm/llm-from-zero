"""Replay the author delta and rebuild the former reader history without the retired clips."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
from part17_reader_zip import HERE, ROOT, digest, read, write

SELF = Path(__file__).resolve()
stage = import_module('reader-voice-20261228-stage')
p, b, prior = stage.p, stage.b, stage.prior
PIN, BASE, START = stage.PIN, stage.BASE, stage.START
git, trial, prev, his = p.git, p.trial, p.prev, p.history
voice = import_module('voice-reader-20261228')
blocked = read(HERE/'voice-reader-20261228.json')
clips = {name for name in blocked['excluded'].values() if name.endswith('.flac')}
assert len(clips) == 29


def locate(logs):
    header = read(logs/'ready.json')
    assert logs.name.startswith('voice-') and logs.resolve(strict=True) == logs
    assert header['private'] == PIN and header['base'] == START
    assert header['owner'] == digest(Path(stage.__file__))
    assert header['prior'] == digest(stage.receipt) and header['names'] == digest(logs/'baseline.json')
    assert git(ROOT,'rev-parse','HEAD').decode().strip() == PIN
    root = logs.parent/header['root']
    assert root.parent == logs.parent and root.name.startswith('unpack-') and root.resolve(strict=True) == root
    assert not git(root,'remote') and not (root/'.git/objects/info/alternates').exists()
    return root, header


def delta_files(logs, root, changes):
    addr = prev.source.contact()
    deny = prev.source.needles(addr)
    pattern = his.variants(his.scan.local_paths(his.source.profile()))
    assert not any(his.matches(k.encode(),pattern) for _,rows in changes for k,*_ in rows)
    with TemporaryDirectory(dir=logs,prefix='inspect-') as work:
        paths, stats = trial.delta(Path(work),changes,{},set(blocked['excluded']))
        assert stats['field_files'] == 0 and not read(Path(work)/'delta-fields.json')
        assert stats['objects'] == stats['statuses'] == 348 and stats['members'] == 176
        assert stats['mentions'] == 342 and stats['new_handoffs'] == 9
        assert not any(prev.source.matched(f.read_bytes(),deny) for f in paths.values())
        ids = {h:trial.identify('blob',f.read_bytes()) for h,f in paths.items()}
        for _,rows in changes:
            for name,_,_,_,h in rows:
                if h != trial.ZERO:
                    assert (ids[h]!=h) == (name=='HANDOFF.md'), name
        trial.store_files(root,'blob',{ids[h]:f for h,f in paths.items()})
    return ids, stats


def extend(logs, root):
    current = p.step.files(root,START)
    initial = p.repo.reachable(root,START)
    assert trial.summary(initial) == prior['projection']['reachable']
    changes = his.transitions(git(ROOT,*his.RAW[:-1],BASE+'..'+PIN))
    affected = {name for rev,rows in changes for name,*_ in rows}
    removed = [name for rev,rows in changes for name,*_,h in rows if h==trial.ZERO]
    assert len(removed)==len(clips) and set(removed)==clips
    assert len(affected)==338 and len(changes)==28 and sum(len(r) for _,r in changes)==377
    assert p.MANIFEST not in affected
    author = p.step.files(ROOT,BASE)
    original = {k:current[k] for k in current if current[k]!=author[k]}
    assert set(original).intersection(affected) == {'HANDOFF.md'}, set(original).intersection(affected)
    assert len(original)==prior['difference']['modified']
    addr = prev.source.contact()
    deny = prev.source.needles(addr)
    pattern = his.variants(his.scan.local_paths(his.source.profile()))
    print('reviewing all new blobs',flush=True)
    ids, stats = delta_files(logs,root,changes)
    git(root,'read-tree',START)
    pairs = []
    left, right = BASE, START
    for rev, rows in changes:
        request = []
        for name, oldmode, before, mode, after in rows:
            assert name.split('/')[0] in {'docs','scripts','tests','research','labs','HANDOFF.md','README.md'}
            if before == trial.ZERO:
                assert name not in current
            else:
                old = ids.get(before,before)
                if name in original and before not in ids:
                    assert author[name] == (oldmode,before)
                    old = original[name][1]
                assert current[name] == (oldmode,old),name
            if after == trial.ZERO:
                assert name in clips and mode=='000000' and before in blocked['excluded']
                del current[name]
                target = trial.ZERO
            else:
                assert mode == '100644'
                target = ids[after]
                current[name] = (mode,target)
            request.append((mode+' '+target+'\t'+name+'\0').encode())
        git(root,'update-index','-z','--index-info',data=b''.join(request))
        tree = git(root,'write-tree').decode().strip()
        raw = git(ROOT,'cat-file','commit',rev)
        assert raw.splitlines()[1] == b'parent '+left.encode()
        converted = prev.last.mask.render(raw,addr,right,deny,tree)
        assert not his.matches(converted,pattern)
        assert raw.split(b'\n\n',1)[1] == converted.split(b'\n\n',1)[1]
        oid = git(root,'hash-object','-t','commit','-w','--stdin',data=converted).decode().strip()
        assert trial.identify('commit',converted) == oid
        left,right = rev,oid
        pairs.append([left,right])
    assert p.step.files(root,right)==current
    before = prev.source.validate(ROOT,PIN,addr)
    after = prev.source.validate(root,right,prev.source.MASK)
    assert len(before)==len(after)==prior['projection']['commits']+len(changes)==1953
    assert list(map(list,zip(before[-len(changes):],after[-len(changes):],strict=True)))==pairs
    reachable = p.repo.reachable(root,right)
    assert initial < reachable and trial.inventory(root).keys()==reachable and not reachable.intersection(before)
    for oid,kind,data in trial.raw_items(root,sorted(reachable-initial)):
        assert trial.identify(kind,data)==oid and not prev.source.matched(data,deny)
        assert not his.matches(data,pattern)
    assert not any(h in reachable for h,v in ids.items() if h!=v)
    assert git(root,'for-each-ref','--format=%(refname)').decode().splitlines()==[p.a.anchor]
    assert git(root,'rev-parse','HEAD').decode().strip()==START
    git(root,'read-tree','--empty')
    return dict(source=right, base=START, private=PIN, pairs=pairs, scanned=stats,
                paths=len(affected), changes=sum(len(r) for _,r in changes),
                commits=len(after), objects=len(reachable), reachable=trial.summary(reachable))


def compare_trees(root,tip):
    author = p.step.files(ROOT,PIN)
    before = p.step.files(ROOT,BASE)
    last = p.step.files(root,START)
    current = p.step.files(root,tip)
    missing = sorted(author.keys()-current.keys())
    assert not current.keys()-author.keys()
    assert len(missing)==8 and missing==sorted(before.keys()-last.keys())
    assert trial.summary(missing)==prior['difference']['omittedDigest']
    modified = {k for k in current if current[k]!=author[k]}
    assert modified=={k for k in last if last[k]!=before[k]}
    assert all((current[k],author[k])==(last[k],before[k]) for k in modified if k!='HANDOFF.md')
    masks = p.tools.masks(Path(his.source.profile()))
    assert p.tools.compare(git(ROOT,'show',PIN+':HANDOFF.md'),git(root,'show',tip+':HANDOFF.md'),masks,{})==38
    assert git(root,'show',tip+':'+p.MANIFEST)==p.next_manifest(root)
    assert not current.keys() & clips and current[voice.ZIP][1]==blocked['current']
    index = p.a.v.table(git(root,'show',tip+':'+p.a.v.TABLE))
    reader = p.a.v.verify(index,p.a.v.load(root,tip,index))
    assert reader == prior['difference']['records']
    return dict(private=len(author),omitted=len(missing),modified=len(modified),same=len(current)-len(modified),
                omittedDigest=trial.summary(missing),modifiedDigest=trial.summary(modified),records=reader)


def main(logs):
    root, header = locate(logs)
    if not (logs/'delta.json').exists():
        write(logs/'delta.json',extend(logs,root))
    delta = read(logs/'delta.json')
    assert delta['base']==START and delta['private']==PIN
    tip = delta['source']
    difference = compare_trees(root,tip)
    print('extended input',tip,difference['same'],difference['modified'],flush=True)
    dest = logs/'view.git'
    if not (logs/'view.json').exists():
        info = voice.view(root,tip,dest)
        assert set(info['excluded'].values()) == set(blocked['excluded'].values())
        assert info['removed']==32 and info['commits']==delta['commits']
        assert info['current']==blocked['current'] and info['tree']==git(root,'rev-parse',tip+'^{tree}').decode().strip()
        write(logs/'view.json',dict(filter=info,delta=delta,difference=difference,driver=digest(SELF),
                                   owner=header['owner'],prior=header['prior'],packs=header['packs']))
    print('view',read(logs/'view.json')['filter']['candidate'],flush=True)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('enable assertions')
    b.repo.last.shell()
    main(Path(sys.argv[1]).resolve(strict=True))
