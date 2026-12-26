"""Read-only pack rehearsal. Consume one private temporary pack at a time; no remote operation."""
from collections import Counter
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import shutil
import subprocess
import sys

from part17_reader_zip import HERE,ROOT,digest,read,write

author=import_module('edition-private-email-20261226-trial')
step=author.step
trial=step.trial
git=author.git
SELF=Path(__file__).resolve()
RECORD=Path(author.__file__).with_suffix('.json')
BOUND=900_000_000
LIMIT=2_000_000_000


def reachable(repo,end,before):
    rev=end if before is None else before+'..'+end
    ids=git(repo,'rev-list','--objects','--no-object-names',rev).decode().splitlines()
    assert ids and len(ids)==len(set(ids))
    return set(ids)


def plan(repo,tip):
    steps=step.history.transitions(git(repo,*step.history.RAW[:-1],tip))
    assert len(steps)==1762
    reachable_ids=reachable(repo,tip,None)
    lines=git(repo,'cat-file','--batch-check=%(objectname) %(objecttype) %(objectsize)',
              data=('\n'.join(sorted(reachable_ids))+'\n').encode())
    catalog={h:(kind,int(n)) for h,kind,n in map(str.split,lines.decode().splitlines())}
    assert set(catalog)==reachable_ids
    counts=Counter(k for k,n in catalog.values())
    assert counts==read(RECORD)['objects']
    blobs={h:n for h,(k,n) in catalog.items() if k=='blob'}
    assert sum(blobs.values())==read(RECORD)['blob_bytes'] and max(blobs.values())<100*1024**2
    seen=set()
    span=[]
    size=0
    groups=[]
    peak=0
    for rev,changes in steps:
        added={row[-1] for row in changes if row[-1]!=trial.ZERO}-seen
        amount=sum(blobs[h] for h in added)
        peak=max(peak,amount)
        assert amount<=BOUND
        if size+amount>BOUND:
            groups.append((span,size))
            span=[]
            size=0
        span.append(rev)
        size+=amount
        seen.update(added)
    if span:
        groups.append((span,size))
    assert seen==blobs.keys() and [k for span,n in groups for k in span]==[k for k,c in steps]
    return groups,catalog,peak


def pack(where,repo,end,before,objects,earlier,catalog):
    assert shutil.disk_usage(where).free>2_450_000_000
    env={k:v for k,v in os.environ.items() if not k.upper().startswith('GIT_')}
    env.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull,GIT_NO_REPLACE_OBJECTS='1',
               GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',GIT_ALLOW_PROTOCOL='file')
    spec=end+'\n'+('^'+before+'\n' if before else '')
    with TemporaryDirectory(prefix='range-',dir=where) as temp:
        root=Path(temp).resolve()
        assert root.parent==where and not list(root.iterdir())
        scratch=root/'set.pack'
        with scratch.open('xb') as output:
            subprocess.run(['git','pack-objects','-q','--threads=1','--window=0','--no-reuse-delta',
                            '--stdout','--revs'],input=spec.encode(),stdout=output,cwd=repo,env=env,check=True)
        size=scratch.stat().st_size
        assert 32<size<LIMIT
        with scratch.open('rb') as raw:
            assert raw.read(4)==b'PACK'
            version=int.from_bytes(raw.read(4),'big')
            total=int.from_bytes(raw.read(4),'big')
            assert version in (2,3) and total>=len(objects)
            raw.seek(-20,2)
            expected=raw.read(20).hex()
        actual=git(repo,'index-pack','--strict','--threads=1',str(scratch)).decode().strip()
        assert actual==expected
        index=scratch.with_suffix('.idx')
        entries=git(repo,'show-index',data=index.read_bytes()).decode().splitlines()
        offsets={h:int(offset) for offset,h,*_ in map(str.split,entries)}
        assert len(offsets)==len(entries)==total
        assert objects<=offsets.keys(),(len(objects-offsets.keys()),'missing')
        duplicates=offsets.keys()-objects
        assert duplicates<=earlier and not duplicates&objects
        assert len(set(offsets.values()))==total
        assert min(offsets.values())==12 and max(offsets.values())<size-20
        return dict(bytes=size,sha256=digest(scratch),version=version,records=total,index=digest(index),
                    repeated=len(duplicates),repeated_set=trial.summary(duplicates),
                    repeated_types=dict(Counter(catalog[h][0] for h in duplicates)),
                    repeated_raw_bytes=sum(catalog[h][1] for h in duplicates))

def test(where):
    report=read(RECORD)
    tip=report['tip']
    assert report['program']==digest(Path(author.__file__)) and read(where/'result.json')==report
    repo=where/'review.git'
    assert not repo.is_relative_to(ROOT) and repo.resolve()==repo
    assert not git(repo,'remote') and git(repo,'rev-parse',author.REF).decode().strip()==tip
    spans,catalog,peak=plan(repo,tip)
    partial=where/'checked-closure-packs.json'
    saved=read(partial) if partial.exists() else []
    seen=set()
    before=None
    rows=[]
    for i,(span,size) in enumerate(spans,1):
        end=span[-1]
        # Compare the full closures. A range walk or a sender may revisit some earlier content.
        upto=reachable(repo,end,None)
        assert seen<upto
        diff=upto-seen
        assert not seen.intersection(diff)
        assert sum(catalog[h][1] for h in diff if catalog[h][0]=='blob')==size
        assert {h for h in diff if catalog[h][0]=='commit'}==set(span)
        counts=Counter(catalog[h][0] for h in diff)
        step_info=dict(before=before,last=end,counts=dict(counts),sequence=trial.summary(span),
                       objects=trial.summary(diff),file_bytes=size)
        if len(saved)>=i:
            result=saved[i-1]
            assert result['source']==step_info and result['program']==digest(SELF)
            checked=result['pack']
        else:
            checked=pack(where,repo,end,before,diff,seen,catalog)
        assert checked['records']==len(diff)+checked['repeated'] and checked['bytes']<LIMIT
        rows.append(dict(source=step_info,pack=checked,program=digest(SELF)))
        if len(rows)>len(saved):
            write(partial,rows)
        print(i,len(spans),len(span),len(diff),checked['bytes'],flush=True)
        before=end
        seen.update(diff)
    assert seen==catalog.keys() and before==tip and rows==read(partial)
    data=dict(program=digest(SELF),previous=digest(RECORD),tip=tip,version=git(repo,'version').decode().strip(),
              objects=len(seen),counts=report['objects'],commits=sum(len(s) for s,n in spans),
              largest_commit_files=peak,range_file_budget=BOUND,limit=LIMIT,ranges=len(rows),
              bytes=sum(r['pack']['bytes'] for r in rows),maximum=max(r['pack']['bytes'] for r in rows),
              repeated=sum(r['pack']['repeated'] for r in rows),batches=rows,published=False,remote_operations=False)
    write(SELF.with_suffix('.json'),data)
    print(data['bytes'],data['maximum'],data['objects'],flush=True)


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2:
        raise SystemExit('Please give the path of the local edition trial and leave Python assertions enabled')
    test(Path(sys.argv[1]).resolve(strict=True))
