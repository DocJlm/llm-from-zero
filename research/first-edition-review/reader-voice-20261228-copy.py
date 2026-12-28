"""Stream the new tip to an empty reader object store. The input packs never enter that store."""
from importlib import import_module
from pathlib import Path
from time import monotonic
import os
import shutil
import subprocess
import sys
from part17_reader_zip import HERE,ROOT,digest,read,write

SELF = Path(__file__).resolve()
project = import_module('reader-voice-20261228-project')
scope = import_module('voice-scope-20261228')
b,p,git = project.b,project.p,project.git
trial, prev = p.trial,p.prev
prior = project.prior


def locate(logs):
    source, header = project.locate(logs)
    reader = logs/'reader'
    assert reader.resolve()==reader
    return reader, header


def source_cmd(view,env,*args,data=None):
    return subprocess.check_output(['git','--no-replace-objects',*args],cwd=view,input=data,env=env)


def spans(view,env,tip,limit):
    # Bound each range by the full length of file objects first seen in that range.
    def call(*args,data=None):
        return source_cmd(view,env,*args,data=data)
    ids = call('rev-list','--objects','--no-object-names',tip)
    rows = call('cat-file','--batch-check',data=ids).decode().splitlines()
    inventory = {h:(kind,int(n)) for h,kind,n in map(str.split,rows)}
    changes = p.history.transitions(call(*p.history.RAW[:-1],tip))
    assert len(changes) == sum(kind=='commit' for kind,n in inventory.values())
    assert len(inventory)==len(rows)==len(ids.splitlines())
    out,group,seen=[],[],set()
    size = 0
    for rev,entries in changes:
        added = {h for *_,h in entries if h!=trial.ZERO}-seen
        amount = sum(inventory[h][1] for h in added)
        assert amount <= limit
        if size+amount > limit:
            out.append((group,size))
            group,size = [],0
        seen.update(added)
        size += amount
        group.append(rev)
    out.append((group,size))
    assert seen == {k for k,(kind,n) in inventory.items() if kind=='blob'}
    return out,inventory


def send_range(logs,view,env,reader,ids,known,previous,end,num):
    logpath = logs/f'pack-{num}.log'
    start=monotonic()
    # Pipe one self-contained pack at a time. No second copy on disk in the sender.
    with logpath.open('ab') as log:
        send=['git','--no-replace-objects','pack-objects','--quiet','--revs','--stdout',
              '--threads=1','--window=0','--no-reuse-delta']
        receive=['git','--no-replace-objects','index-pack','--stdin','--strict','--threads=2']
        rev=end+'\n'+('^'+previous+'\n' if previous else '')
        with subprocess.Popen(send,cwd=view,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log,env=env) as sender:
            sender.stdin.write(rev.encode())
            sender.stdin.close()
            with subprocess.Popen(receive,cwd=reader,stdin=sender.stdout,stdout=subprocess.PIPE,stderr=log) as receiver:
                sender.stdout.close()
                result=receiver.communicate()[0]
                if receiver.returncode:
                    raise RuntimeError(logpath.read_text('utf8','replace')[-600:])
            if sender.wait():
                raise RuntimeError(logpath.read_text('utf8','replace')[-600:])
    pack_id=result.split()[-1].decode()
    path=reader/'.git/objects/pack'/('pack-'+pack_id+'.pack')
    index=path.with_suffix('.idx')
    assert path.stat().st_nlink==index.stat().st_nlink==1
    size=path.stat().st_size
    assert 32<size<2_000_000_000
    with path.open('rb') as f:
        assert f.read(4)==b'PACK' and int.from_bytes(f.read(4),'big') in (2,3)
        count=int.from_bytes(f.read(4),'big')
        f.seek(-20,2)
        assert f.read(20).hex()==pack_id
    rows=git(reader,'show-index',data=index.read_bytes()).decode().splitlines()
    offsets={h:int(pos) for pos,h,*_ in map(str.split,rows)}
    assert len(rows)==len(offsets)==len(set(offsets.values()))==count
    assert min(offsets.values())==12 and max(offsets.values())<size-20
    assert ids<=offsets.keys() and offsets.keys()-ids<=known
    assert not offsets.keys() & project.blocked['excluded'].keys()
    return dict(id=pack_id,bytes=size,index=digest(index),seconds=round(monotonic()-start,1),
                repeated=count-len(ids),records=count)


def transfer(logs,source,reader,info,limit=900_000_000):
    if not reader.exists():
        reader.mkdir()
        git(reader,'init','--quiet','--initial-branch=edition')
        assert not trial.inventory(reader)
    assert not git(reader,'remote')
    view=logs/'view.git'
    tip=info['candidate']
    assert not git(view,'remote') and git(view,'rev-parse','HEAD').decode().strip()==tip
    assert not os.environ.get('GIT_ALTERNATE_OBJECT_DIRECTORIES')
    env=dict(os.environ,GIT_ALTERNATE_OBJECT_DIRECTORIES=str(source/'.git/objects'))
    groups,inventory=spans(view,env,tip,limit)
    assert len(groups)>1 and len(inventory)>0 and info['commits']==sum(len(g) for g,_ in groups)
    assert not inventory.keys() & info['excluded'].keys()
    progress=logs/'ranges-in-progress.json'
    saved=read(progress) if progress.exists() else []
    seen=set()
    previous=None
    results=[]
    for i,(group,amount) in enumerate(groups,1):
        end=group[-1]
        current=set(source_cmd(view,env,'rev-list','--objects','--no-object-names',end).decode().splitlines())
        added=current-seen
        assert seen<current and {k for k in added if inventory[k][0]=='commit'}==set(group)
        assert sum(inventory[k][1] for k in added if inventory[k][0]=='blob')==amount
        metadata=dict(before=previous,last=end,commits=len(group),objects=trial.summary(added),
                      sequence=trial.summary(group),new=len(added),raw=amount)
        if i<=len(saved):
            row=saved[i-1]
            assert row['source']==metadata and row['program']==digest(SELF)
        else:
            assert shutil.disk_usage(logs).free>4_000_000_000
            pack=send_range(logs,view,env,reader,added,seen,previous,end,i)
            row=dict(source=metadata,pack=pack,program=digest(SELF))
        assert p.repo.reachable(reader,end)==current
        assert row['pack']['records']==len(added)+row['pack']['repeated']
        results.append(row)
        if i>len(saved):
            write(logs/'ranges-tmp.json',results)
            (logs/'ranges-tmp.json').replace(progress)
        print('read back',i,len(group),row['pack']['bytes'],len(current),flush=True)
        seen,previous=current,end
    assert previous==tip and seen==inventory.keys() and read(progress)==results
    assert trial.inventory(reader)==inventory
    if not git(reader,'for-each-ref'):
        git(reader,'update-ref',p.a.anchor,tip,trial.ZERO)
    assert git(reader,'rev-parse','HEAD').decode().strip()==tip
    report=dict(tip=tip,objects=len(seen),commits=info['commits'],complete=True,limit=limit,
                bytes=sum(r['pack']['bytes'] for r in results),maxBytes=max(r['pack']['bytes'] for r in results),
                ranges=len(groups),rows=results,uploaded=False)
    write(logs/'ranges.json',report)
    write(logs/'transferred.json',{k:v for k,v in report.items() if k!='rows'})
    print('new reader packs',len(groups),report['bytes'],flush=True)


def verify(logs,reader,record):
    result = record['filter']
    tip = result['candidate']
    assert git(reader,'rev-parse','HEAD').decode().strip()==tip
    assert not any((reader/'.git'/p).exists() for p in
                   ['objects/info/alternates','objects/info/http-alternates','info/grafts','shallow','commondir'])
    assert not git(reader,'remote')
    assert git(reader,'for-each-ref','--format=%(refname)').decode().splitlines()==[p.a.anchor]
    for file in (reader/'.git/objects').rglob('*'):
        assert not file.is_symlink() and (not file.is_file() or file.stat().st_nlink==1)
    seen = trial.inventory(reader)
    assert set(seen)==p.repo.reachable(reader,tip)
    blobs = {oid for oid,(kind,size) in seen.items() if kind=='blob'}
    assert len(blobs)==result['retainedBlobs'] and trial.summary(blobs)==result['reachable']
    assert max(seen[k][1] for k in blobs) < 100*1024**2
    excluded = set(result['excluded']) | set(project.blocked['excluded'])
    scope.check_objects(reader,excluded,project.blocked['current'])
    assert not excluded & seen.keys()
    assert git(reader,'rev-parse',tip+'^{tree}').decode().strip()==result['tree']
    before = prev.source.validate(ROOT,project.PIN,prev.source.contact())
    after = prev.source.validate(reader,tip,prev.source.MASK)
    assert len(before)==len(after)==result['commits'] and not set(before)&seen.keys()
    assert project.compare_trees(logs.parent/read(logs/'ready.json')['root'],record['delta']['source'])==record['difference']
    assert p.step.files(reader,tip)==p.step.files(logs.parent/read(logs/'ready.json')['root'],record['delta']['source'])
    pack = read(logs/'transferred.json')
    rows = read(logs/'ranges.json')['rows']
    assert len(rows)==pack['ranges']==len(list((reader/'.git/objects/pack').glob('*.pack')))
    for row in rows:
        value = row['pack']
        path = reader/'.git/objects/pack'/('pack-'+value['id']+'.pack')
        assert value['bytes']==path.stat().st_size and digest(path.with_suffix('.idx'))==value['index']
    print('validating',len(seen),'objects',flush=True)
    git(reader,'fsck','--full','--strict','--no-progress','--no-reflogs',tip)
    return dict(source=tip, private=project.PIN, base=project.START, commits=len(after), objects=len(seen),
                reachable=trial.summary(seen), retained=len(blobs), removed=len(excluded),
                largest=max(seen[k][1] for k in blobs), strict=True, independent=True,
                remotes=0, alternates=False, pack=pack, lastPairs=list(zip(before[-28:],after[-28:],strict=True)))


def main(logs):
    source, header = project.locate(logs)
    reader, _ = locate(logs)
    record = read(logs/'view.json')
    assert record['driver']==digest(Path(project.__file__)) and record['owner']==header['owner']
    assert record['delta']['private']==project.PIN and record['delta']['base']==project.START
    if not (logs/'transferred.json').exists():
        transfer(logs,source,reader,record['filter'])
    if not (logs/'integrity.json').exists():
        write(logs/'integrity.json',dict(projection=verify(logs,reader,record),transfer=digest(SELF)))
    print('independent object store verified',flush=True)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('enable assertions')
    b.repo.last.shell()
    main(Path(sys.argv[1]).resolve(strict=True))
