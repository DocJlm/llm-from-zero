"""Rebuild a disposable sender and transfer its history to a self-contained local reader.
Run from the pinned private checkout with the previously verified recipe. No remote.
"""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import os,sys,json,time
from part17_reader_zip import ROOT,HERE,read,write,digest
recipe=import_module("reader-voice-20261228-recipe")
receiver=import_module("reader-voice-20261228-copy")
verify=import_module("reader-voice-20261228-verify")
pr=recipe.project
p,b,his,trial,git,prev=pr.p,pr.b,pr.his,pr.trial,pr.git,pr.prev
PIN="55d0c6f1ae901f9476d90a5fd16ead320b0ad22c"
BASE=pr.PIN
proof=read(HERE/'reader-voice-20261228.json')
START=proof['build']['source']

import shutil
from contextlib import contextmanager

SELF = Path(__file__).resolve()
NAME = 'reader-paired-20261228'


def workdir(raw):
    if not __debug__:
        raise RuntimeError('Enable assertions')
    b.repo.last.shell()
    logs = Path(raw).resolve(strict=True)
    assert not logs.is_relative_to(ROOT) and logs.name.startswith('paired-reader-')
    cfg = logs.parent/'reader-e99be2bb4-recipe.json'
    assert digest(cfg) == read(HERE/'reader-voice-20261228-recovery.json')['recipe']
    assert git(ROOT, 'rev-parse', 'HEAD').decode().strip() == PIN
    return logs


def replay(logs):
    assert not list(logs.iterdir()) and shutil.disk_usage(logs).free > 21_000_000_000
    cfg = logs.parent/'reader-e99be2bb4-recipe.json'
    excluded,record = verify.verify()
    assert record['source'] == START and len(excluded) == 34
    status = recipe.replay(read(cfg),logs/'view.git')
    assert status['tip'] == START
    write(logs/'replayed.json',status)


@contextmanager
def source_only(view):
    # Limit read access to the sender. The receiver must have no alternate, even during transfer.
    assert not git(view,'remote') and view.name=='view.git'
    path = view/'objects/info/alternates'
    pointer = ((ROOT/'.git/objects').resolve(strict=True).as_posix()+'\n').encode()
    with path.open('xb') as handle:
        handle.write(pointer)
    try:
        yield
    finally:
        if path.read_bytes() != pointer:
            raise RuntimeError('unexpected sender alternate')
        path.unlink()


def extend(logs):
    view = logs/'view.git'
    excluded,old = verify.verify()
    base = read(logs/'replayed.json')
    assert base['tip']==START==old['source'] and base['commits']==1953
    assert len(excluded)==34 and not (logs/'source.json').exists()
    changes = his.transitions(git(ROOT,*his.RAW[:-1],BASE+'..'+PIN))
    affected = {k for _,rows in changes for k,*_ in rows}
    assert len(changes)==8 and len(affected)==60 and sum(len(rows) for _,rows in changes)==65
    assert not any(n.startswith(('labs/','docs/public/','scripts/','.github/','publishing/')) for n in affected)
    addr=prev.source.contact()
    deny=prev.source.needles(addr)
    local=his.variants(his.scan.local_paths(his.source.profile()))
    with TemporaryDirectory(dir=logs) as scratch:
        paths,stats=trial.delta(Path(scratch),changes,{},excluded)
        assert not stats['field_files'] and not read(Path(scratch)/'delta-fields.json')
        assert all(not prev.source.matched(f.read_bytes(),deny) for f in paths.values())
        ids={h:trial.identify('blob',f.read_bytes()) for h,f in paths.items()}
        assert stats['new_handoffs']==3 and stats['mentions']==114 and not stats['members']
        assert all((ids[h]!=h)==(n=='HANDOFF.md') for _,rows in changes for n,*_,h in rows)
        trial.store_files(view,'blob',{ids[h]:f for h,f in paths.items() if ids[h]!=h})
    before=p.step.files(ROOT,BASE)
    after=p.step.files(ROOT,PIN)
    with source_only(view):
        assert git(view,'rev-parse','HEAD').decode().strip()==START
        current=p.step.files(view,START)
        original={k:current[k] for k in current if current[k]!=before[k]}
        omitted=set(before)-current.keys()
        assert len(omitted)==8 and trial.summary(omitted)==proof['build']['difference']['omittedDigest']
        assert len(original)==1341 and affected.intersection(original)=={'HANDOFF.md'}
        assert not omitted & affected
        seen=p.repo.reachable(view,START)
        assert trial.summary(seen)==base['reachable'] and not seen & excluded
        git(view,'read-tree',START)
        pairs=[]
        left,right=BASE,START
        for rev,rows in changes:
            request=[]
            for name,oldmode,a,mode,h in rows:
                assert not his.matches(name.encode(),local) and h!=trial.ZERO and mode=='100644'
                if a==trial.ZERO:
                    assert name not in current
                else:
                    old=ids.get(a,a)
                    if name in original and a not in ids:
                        assert before[name]==(oldmode,a)
                        old=original[name][1]
                    assert current[name]==(oldmode,old),name
                current[name]=(mode,ids[h])
                request.append((mode+' '+ids[h]+'\t'+name+'\0').encode())
            git(view,'update-index','-z','--index-info',data=b''.join(request))
            tree=git(view,'write-tree').decode().strip()
            raw=git(ROOT,'cat-file','commit',rev)
            assert raw.splitlines()[1]==b'parent '+left.encode()
            masked=prev.last.mask.render(raw,addr,right,deny,tree)
            assert not his.matches(masked,local) and raw.split(b'\n\n',1)[1]==masked.split(b'\n\n',1)[1]
            oid=git(view,'hash-object','-t','commit','-w','--stdin',data=masked).decode().strip()
            assert trial.identify('commit',masked)==oid
            left,right=rev,oid
            pairs.append([left,right])
        assert p.step.files(view,right)==current and left==PIN
        assert set(after)-current.keys()==omitted and not current.keys()-after.keys()
        assert {k for k in current if after[k]!=current[k]}==original.keys()
        assert all(current[k]==original[k] for k in original if k!='HANDOFF.md')
        assert not current.keys() & pr.clips and current[pr.voice.ZIP][1]==pr.blocked['current']
        new=p.repo.reachable(view,right)
        assert seen < new and not new & excluded and not {a for a,v in ids.items() if a!=v} & new
        for oid,kind,data in trial.raw_items(view,sorted(new-seen)):
            assert trial.identify(kind,data)==oid and not prev.source.matched(data,deny)
            assert not his.matches(data,local)
        git(view,'fsck','--connectivity-only','--no-dangling',right)
        git(view,'read-tree','--empty')
        git(view,'update-ref','refs/heads/candidate',right,START)
    result=dict(candidate=right,private=PIN,base=START,commits=base['commits']+len(pairs),pairs=pairs,
                scanned=stats,paths=len(affected),changes=sum(len(rows) for _,rows in changes),
                tree=tree,objects=len(new),reachable=trial.summary(new),omitted=len(omitted),
                modified=len(original),same=len(current)-len(original),new=len(new-seen))
    write(logs/'source.json',result)
    print('screened',result,flush=True)


def receive(logs):
    reader=logs/'reader'
    info=read(logs/'source.json')
    removed,_=verify.verify()
    assert info['private']==PIN and info['base']==START
    assert not (logs/'view.git/objects/info/alternates').exists()
    if not (logs/'transferred.json').exists():
        receiver.transfer(logs,ROOT,reader,dict(info,excluded=dict.fromkeys(removed)))
    tip=info['candidate']
    assert not git(reader,'remote')
    assert git(reader,'for-each-ref','--format=%(refname)').decode().splitlines()==[p.a.anchor]
    assert git(reader,'rev-parse','HEAD').decode().strip()==tip
    for name in ['objects/info/alternates','objects/info/http-alternates','info/grafts','shallow','commondir']:
        assert not (reader/'.git'/name).exists()
    for f in (reader/'.git/objects').rglob('*'):
        assert not f.is_symlink() and (not f.is_file() or f.stat().st_nlink==1)
    inventory=trial.inventory(reader)
    assert p.repo.reachable(reader,tip)==inventory.keys() and not removed & inventory.keys()
    assert trial.summary(inventory)==info['reachable'] and len(inventory)==info['objects']
    blobs={h for h,(kind,_) in inventory.items() if kind=='blob'}
    largest=max(inventory[h][1] for h in blobs)
    assert largest<100*1024**2
    receiver.scope.check_objects(reader,removed,pr.blocked['current'])
    private=prev.source.validate(ROOT,PIN,prev.source.contact())
    public=prev.source.validate(reader,tip,prev.source.MASK)
    assert len(private)==len(public)==info['commits'] and not set(private)&inventory.keys()
    assert list(map(list,zip(private[-8:],public[-8:],strict=True)))==info['pairs']
    assert git(reader,'rev-parse',tip+'^{tree}').decode().strip()==info['tree']
    packs=read(logs/'ranges.json')
    assert len(packs['rows'])==len(list((reader/'.git/objects/pack').glob('*.pack')))==packs['ranges']
    for row in packs['rows']:
        pack=row['pack']
        path=reader/'.git/objects/pack'/('pack-'+pack['id']+'.pack')
        assert pack['bytes']==path.stat().st_size and digest(path.with_suffix('.idx'))==pack['index']
    print('strict integrity check',len(inventory),flush=True)
    git(reader,'fsck','--full','--strict','--no-reflogs','--no-progress',tip)
    write(logs/'integrity.json',dict(**info,retained=len(blobs),largest=largest,removed=len(removed),
        strict=True,independent=True,remotes=0,alternates=False,program=digest(SELF),copy=digest(receiver.SELF)))
    print('self-contained reader',tip,flush=True)


if __name__=='__main__':
    directory=workdir(sys.argv[1])
    for action in sys.argv[2:]:
        {'replay':replay,'extend':extend,'receive':receive}[action](directory)
