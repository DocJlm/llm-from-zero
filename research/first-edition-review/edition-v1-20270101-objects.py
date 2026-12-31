"""Build a private, local-only object pack limited to reader IDs absent from the pinned author history."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import shutil
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
OUT=SELF.with_suffix('.json')
history=import_module('edition-v1-20270101-history')
git,trial=history.git,history.trial
anchors=history.run.p.repo.reachable
NAME='reader-only.pack'


def locate(record):
    return ROOT/'tmp'/('llm-from-zero-v1.0.0-'+record['reader'][:12])/NAME


def public_ids(repo,record):
    tip=record['reader']
    ids=anchors(repo,tip)
    assert len(ids)==record['objects'] and trial.summary(ids)==record['reachable']
    assert git(repo,'rev-parse',tip+'^{tree}').decode().strip()==record['tree']
    assert int(git(repo,'rev-list','--count',tip))==record['commits']==2326
    blocked,_=history.run.h.verify.verify()
    assert len(blocked)==34 and not (blocked&ids)
    return ids


def difference(inputs,private):
    reader=public_ids(inputs['repo'],inputs)
    shared=reader & private
    fresh=reader-private
    assert fresh and shared and not (fresh&private)
    assert inputs['reader'] in fresh and inputs['author'] in private
    return fresh,shared


def metadata():
    return dict(script=digest(SELF),project=digest(history.SELF),author=history.PIN,
                base=digest(history.last.OUT),uploaded=False)


def build(work):
    history.paired(work)
    update=read(work/'update.json')
    tip=update['candidate']
    assert not update['uploaded'] and update['private']==history.PIN
    repo=work/'incoming.git'
    assert not git(repo,'remote')
    record=dict(**metadata(),reader=tip,tree=update['tree'],objects=update['objects'],
                reachable=update['reachable'],commits=update['commits'])
    private=anchors(ROOT,history.PIN)
    fresh,shared=difference(dict(record,repo=repo),private)
    # Supply the exact permitted ID list. Path hints let Git group similar versions.
    lines=git(repo,'rev-list','--objects',tip).split(b'\n')
    selected=[v for v in lines if v and v.partition(b' ')[0].decode() in fresh]
    assert len(selected)==len(fresh)
    assert {v.partition(b' ')[0].decode() for v in selected}==fresh
    target=work/NAME
    env={k:v for k,v in os.environ.items() if not k.upper().startswith('GIT_')}
    env.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull,GIT_NO_REPLACE_OBJECTS='1',
               GIT_NO_LAZY_FETCH='1',GIT_ALLOW_PROTOCOL='file')
    with target.open('xb') as f:
        subprocess.run(['git','pack-objects','--stdout','--no-reuse-delta','--threads=2',
                        '--window=20','--window-memory=64m','--no-progress'],
                       input=b'\n'.join(selected)+b'\n',cwd=repo,env=env,stdout=f,check=True)
    size=target.stat().st_size
    print('reader-only objects',len(fresh),'common omitted',len(shared),'bytes',size,flush=True)
    record.update(privateIDs=trial.summary(private),privateCount=len(private),uniqueIDs=trial.summary(fresh),
                  uniqueCount=len(fresh),sharedIDs=trial.summary(shared),sharedCount=len(shared),
                  sha256=digest(target),bytes=size)
    write(work/'reader-only.json',record)
    return record


def restore(record,source,dest):
    assert all(record[k]==v for k,v in metadata().items())
    assert source.resolve(strict=True)==source and source.is_file() and source.stat().st_size==record['bytes']
    assert digest(source)==record['sha256']
    assert dest.resolve(strict=True)==dest and not any(dest.iterdir())
    git(dest,'init','--quiet','--bare','--initial-branch=main')
    assert not git(dest,'remote') and not git(dest,'for-each-ref') and not trial.inventory(dest)
    alt=dest/'objects/info/alternates'
    assert not os.path.lexists(alt)
    with source.open('rb') as f:
        header=f.read(12)
    assert header[:4]==b'PACK' and int.from_bytes(header[8:12],'big')==record['uniqueCount']
    # First verify the pack in isolation. The shared files join only after this inventory.
    env={k:v for k,v in os.environ.items() if not k.upper().startswith('GIT_')}
    env.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull,GIT_NO_REPLACE_OBJECTS='1',
               GIT_NO_LAZY_FETCH='1',GIT_ALLOW_PROTOCOL='file')
    with source.open('rb') as f:
        subprocess.run(['git','index-pack','--stdin','--threads=2'],cwd=dest,stdin=f,env=env,
                       stdout=subprocess.PIPE,check=True)
    pack,=(dest/'objects/pack').glob('*.pack')
    assert digest(pack)==record['sha256'] and not os.path.lexists(alt)
    git(dest,'verify-pack',str(pack.with_suffix('.idx')))
    inventory=trial.inventory(dest)
    assert len(inventory)==record['uniqueCount'] and trial.summary(inventory)==record['uniqueIDs']
    counts=Counter(t for t,_ in inventory.values())
    assert counts['commit']==record['commits']
    private=anchors(ROOT,record['author'])
    assert len(private)==record['privateCount'] and trial.summary(private)==record['privateIDs']
    assert not (private & inventory.keys())
    objdir=Path(git(ROOT,'rev-parse','--path-format=absolute','--git-path','objects').decode().strip()).resolve(strict=True)
    assert objdir.name=='objects'
    with alt.open('xb') as f:f.write((objdir.as_posix()+'\n').encode())
    tip=record['reader']
    fresh,shared=difference(dict(record,repo=dest),private)
    assert inventory.keys()==fresh and len(shared)==record['sharedCount'] and trial.summary(shared)==record['sharedIDs']
    assert not git(dest,'remote') and not git(dest,'for-each-ref')
    git(dest,'fsck','--connectivity-only','--no-dangling',tip)
    assert len(fresh)+len(shared)==record['objects']
    return dict(packed=dict(counts),shared=len(shared),reader=tip,independent=False,remotes=0,uploaded=False)


def trial_restore(index,source,root,compare=None):
    with TemporaryDirectory(prefix='reader-check-',dir=root) as folder:
        dest=Path(folder).resolve(strict=True)
        got=restore(index,source,dest)
        files=history.run.p.step.files(dest,index['reader'])
        if compare:assert files==history.run.p.step.files(compare,index['reader'])
        rows=json.dumps(sorted(files.items()),ensure_ascii=False,separators=(',',':')).encode()
        got.update(paths=len(files),treeMap=sha256(rows).hexdigest())
    assert not os.path.lexists(folder)
    print('restored reader tree',got,flush=True)
    return got


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    history.run.h.b.repo.last.shell()
    if len(sys.argv)==2:
        work=Path(sys.argv[1]).resolve(strict=True)
        history.paired(work)
        report=work/'reader-only.json'
        index=read(report) if report.exists() else build(work)
        evidence=trial_restore(index,work/NAME,work,work/'incoming.git')
        write(work/'reader-restored.json',dict(index,check=evidence))
    else:
        assert len(sys.argv)==1
        index=read(OUT)
        assert trial_restore(index,locate(index),ROOT/'tmp')==index['check']
