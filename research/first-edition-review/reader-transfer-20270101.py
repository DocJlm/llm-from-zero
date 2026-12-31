"""Rehearse the 16 real Git pushes to an empty local receiver. Never set a remote."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import re
import shutil
import sys
from part17_reader_zip import ROOT,digest,read,write

SELF=Path(__file__).resolve()
source=import_module('reader-transfer-20270101-source')
edition,segments=source.edition,source.segments
trial,git=source.trial,source.git
REF='refs/heads/main'
CAP=2**31-1
SETTINGS={'receive.unpackLimit':'1','receive.fsckObjects':'true','receive.maxInputSize':str(CAP),
          'receive.denyNonFastForwards':'true','receive.autogc':'false','gc.auto':'0','maintenance.auto':'false'}
OPTIONS=['-c','pack.threads=2','-c','pack.windowMemory=64m','-c','pack.useBitmaps=false',
         'push','--porcelain','--no-thin']
OUT=SELF.with_suffix('.json')


def sha_file(path):
    h=sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(4<<20),b''):
            h.update(chunk)
    return h.hexdigest()


def setup(path):
    assert path.resolve(strict=True)==path and not any(path.iterdir())
    git(path,'init','--quiet','--bare','--initial-branch=main')
    for key,value in SETTINGS.items():git(path,'config','--local',key,value)
    for key,value in SETTINGS.items():
        assert git(path,'config','--local','--get',key).decode().strip()==value
    assert not trial.inventory(path)
    return state(path,None)


def state(dest,last):
    edition.last.isolation(dest)
    assert git(dest,'rev-parse','--is-bare-repository').strip()==b'true'
    assert git(dest,'symbolic-ref','HEAD').decode().strip()==REF
    refs=git(dest,'for-each-ref','--format=%(refname) %(objectname)').decode().splitlines()
    assert refs==([] if last is None else [REF+' '+last])
    assert not any(p.is_symlink() for p in (dest/'objects/pack').iterdir())
    return set((dest/'objects/pack').glob('*.pack'))


def push(repo,dest,row):
    assert not git(repo,'remote') and not git(repo,'for-each-ref')
    head=row['last']
    assert re.fullmatch('[a-f0-9]{40}',head)
    base=row['base']
    packs=state(dest,base)
    # The source is bare with no refs. Only the selected commit, never --all/--mirror.
    output=git(repo,*OPTIONS,dest.as_posix(),head+':'+REF).decode()
    after=state(dest,head)
    assert packs<after and len(after)==len(packs)+1
    pack,=after-packs
    idx=pack.with_suffix('.idx')
    for p in (pack,idx):
        assert p.is_file() and not p.is_symlink() and p.stat().st_nlink==1
    size=pack.stat().st_size
    assert 32<size<CAP
    data=git(dest,'show-index',data=idx.read_bytes())
    offsets={oid:int(off) for off,oid,*_ in map(str.split,data.decode().splitlines())}
    assert min(offsets.values())==12 and max(offsets.values())<size-20
    with pack.open('rb') as f:
        header=f.read(12)
    assert header[:4]==b'PACK' and int.from_bytes(header[8:12],'big')==len(offsets)==len(data.splitlines())
    rev=head if base is None else base+'..'+head
    ids=edition.run.p.repo.reachable(dest,rev)
    assert trial.summary(ids)==row['ids'] and len(ids)==sum(row['counts'].values()),('tip delta',len(ids))
    # A transmitted pack can also repeat objects already reachable at its parent.
    # Admit exactly that case. Check both the complete tip and the physical index.
    prior=edition.run.p.repo.reachable(dest,base) if base else set()
    cumulative=edition.run.p.repo.reachable(dest,head)
    packed=set(offsets)
    duplicates=packed & prior
    print('index',len(packed),'delta',len(ids),'earlier',len(duplicates),
          'missing',len(ids-packed),'unrelated',len(packed-cumulative),flush=True)
    assert not prior & ids and prior|ids==cumulative
    assert packed-prior==ids and packed==ids|duplicates
    assert packed<=cumulative and duplicates<=prior
    assert git(dest,'rev-list','--count',rev).decode().strip()==str(row['counts']['commit'])
    assert git(dest,'rev-parse',head+'^{tree}')==git(repo,'rev-parse',head+'^{tree}')
    if base:git(dest,'merge-base','--is-ancestor',base,head)
    assert REF in output
    return dict(last=head,base=base,received=len(ids),ids=trial.summary(ids),
                entries=len(packed),reused=len(duplicates),reusedIDs=trial.summary(duplicates),
                indexIDs=trial.summary(packed),tipIDs=trial.summary(cumulative),
                bytes=size,pack=sha_file(pack),index=digest(idx)),ids

def exercise(repo,dest,plan,expected):
    assert not setup(dest)
    seen=set()
    rows=[]
    for i,row in enumerate(plan['segments'],1):
        assert shutil.disk_usage(dest).free>row['rawTotal']+5_000_000_000
        result,ids=push(repo,dest,row)
        assert not seen&ids and ids<=expected
        rows.append(result)
        seen.update(ids)
        assert result['tipIDs']==trial.summary(seen)
        print('received',i,result['bytes'],len(seen),flush=True)
    assert seen==expected
    head=plan['reader']
    packs=state(dest,head)
    assert len(packs)==len(rows)
    # Retry without changing history and check that no pack or ref appears.
    git(repo,*OPTIONS,dest.as_posix(),head+':'+REF)
    assert state(dest,head)==packs
    print('verify full receiver',flush=True)
    git(dest,'fsck','--strict','--full','--no-dangling',head)
    received=trial.inventory(dest)
    assert received.keys()==expected==edition.run.p.repo.reachable(dest,head)
    assert git(dest,'rev-parse',head+'^{tree}').decode().strip()==plan['tree']
    files=edition.run.p.step.files(dest,head)
    assert files==edition.run.p.step.files(repo,head)
    assert len(files)==read(segments.TREE)['entries']['blob']
    assert not git(dest,'remote') and not git(repo,'remote')
    counts=Counter(kind for kind,_ in received.values())
    totals=Counter()
    for kind,n in received.values():totals[kind]+=n
    assert counts==sum((Counter(s['counts']) for s in plan['segments']),Counter())
    assert totals==sum((Counter(s['raw']) for s in plan['segments']),Counter())
    assert sum(totals.values())==plan['raw']
    assert state(dest,head)==packs
    return dict(reader=head,tree=plan['tree'],objects=len(seen),reachable=trial.summary(seen),
                paths=len(files),counts=counts,raw=totals,segments=rows,bytes=sum(r['bytes'] for r in rows),
                maximum=max(r['bytes'] for r in rows),settings=SETTINGS,options=OPTIONS,
                repeated=True,fsck=True,uploaded=False,independent=True,protocol='file')


def check(data):
    plan=read(segments.OUTPUT)
    joined=read(segments.RECEIPT)
    segments.check(plan,joined['update'])
    assert joined['released'] and not joined['uploaded'] and joined['build']['source']==data['reader']
    assert data['script']==digest(SELF) and data['source']==digest(source.SELF)
    assert data['plan']==digest(segments.OUTPUT) and data['basis']==digest(segments.RECEIPT)
    assert all(data[k]==plan[k] for k in ('reader','tree','objects','reachable'))
    assert data['paths']==read(segments.TREE)['entries']['blob']==128129
    assert data['settings']==SETTINGS and data['options']==OPTIONS
    assert data['protocol']=='file' and not data['uploaded'] and data['independent'] and data['fsck'] and data['repeated']
    assert data['released'] and data['removedBytes']>=data['bytes'] and data['removedFiles']>=32
    assert data['counts']==sum((Counter(s['counts']) for s in plan['segments']),Counter())
    assert data['raw']==sum((Counter(s['raw']) for s in plan['segments']),Counter())
    assert len(data['segments'])==len(plan['segments'])==16
    for a,b in zip(data['segments'],plan['segments'],strict=True):
        assert all(a[k]==b[k] for k in ('last','base','ids'))
        assert 32<a['bytes']<CAP and a['received']==sum(b['counts'].values())
        assert a['entries']==a['received']+a['reused'] and a['reused']>=0
        assert (a['indexIDs']==a['ids'])==(a['reused']==0)
        assert all(re.fullmatch('[a-f0-9]{64}',a[k]) for k in ('pack','index','tipIDs','reusedIDs','indexIDs'))
    parts=data['segments']
    assert len({a['pack'] for a in parts})==len({a['index'] for a in parts})==16
    assert sum(a['received'] for a in parts)==plan['objects']
    assert data['bytes']==sum(a['bytes'] for a in parts)
    assert data['maximum']==max(a['bytes'] for a in parts)
    print('verified',len(parts),data['bytes'],data['maximum'],flush=True)


def run(work):
    repo,plan,expected=source.verify(work)
    root=ROOT/'.references'
    assert root.resolve(strict=True)==root and root.is_dir()
    assert shutil.disk_usage(root).free>plan['raw']+8_000_000_000
    with TemporaryDirectory(dir=root,prefix='local-segment-trial-') as folder:
        dest=Path(folder)
        assert dest.parent==root and dest.resolve(strict=True)==dest
        assert git(ROOT,'check-ignore',dest.relative_to(ROOT).as_posix()+'/HEAD')
        report=exercise(repo,dest,plan,expected)
        write(work/'initial-transfer.json',report)
        follow=import_module('reader-transfer-20270101-follow')
        extension=follow.receive(work,repo,dest,report,push,state)
        write(work/'incoming-follow.json',extension)
        files=[p.stat().st_size for p in dest.rglob('*') if p.is_file()]
        result=dict(report,script=digest(SELF),source=digest(source.SELF),plan=digest(segments.OUTPUT),
                    basis=digest(segments.RECEIPT),git=git(repo,'--version').decode().strip(),
                    removedBytes=sum(files),removedFiles=len(files))
        print('removing local receiver',len(files),sum(files),flush=True)
    assert not os.path.lexists(dest)
    result['released']=True
    check(result)
    write(work/'segments-received.json',result)
    write(work/'accepted-follow.json',dict(extension,transfer=digest(SELF),released=True))


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    edition.run.h.b.repo.last.shell()
    if len(sys.argv)==1:check(read(OUT))
    else:run(Path(sys.argv[1]).resolve(strict=True))
