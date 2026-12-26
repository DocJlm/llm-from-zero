"""Read all reachable candidate files from the new object store, including supported inner archives."""
from collections import Counter,defaultdict
from hashlib import sha256
from importlib import import_module
import json
import os
from pathlib import Path
import sys
from zipfile import BadZipFile

from part17_reader_zip import ROOT, HERE, digest, read, write

trial=import_module('history-projection-20261226')
history=trial.history
scan=history.scan
SELF=Path(__file__).resolve()


def verify(work):
    target,records=trial.revised(work)
    assert not any(k in os.environ for k in ('GIT_DIR','GIT_WORK_TREE','GIT_OBJECT_DIRECTORY',
                                             'GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_COMMON_DIR'))
    os.environ.update(GIT_OPTIONAL_LOCKS='0',GIT_NO_REPLACE_OBJECTS='1',GIT_NO_LAZY_FETCH='1',
                      GIT_ALLOW_PROTOCOL='file')
    scan.ROOT=scan.inv.ROOT=target
    steps=history.transitions(trial.git(target,*history.RAW[:-1],trial.REF))
    assert [c for c,_ in steps]==[b for _,b in records]
    names=defaultdict(set)
    for _,changes in steps:
        for path,_,_,_,h in changes:
            if h!=history.ZERO:
                names[h].add(path)
    tip=trial.tip_tree(target,trial.REF)
    latest=defaultdict(set)
    for name,(_,h) in tip.items():
        latest[h].add(name)
    inventory=trial.inventory(target)
    sizes={h:n for h,(kind,n) in inventory.items() if kind=='blob'}
    assert names.keys()==sizes.keys()
    listing=dict(commits=[b for _,b in records],blobs=sizes,active={p:h for p,(_,h) in tip.items()})
    voice=scan.fixed_json(listing,scan.LAB)['files']
    previous=scan.fixed_json(listing,history.QUERIES)['files']
    assert len(voice)==2 and len(previous)==6
    forbidden={(r['bytes'],r['sha256']) for r in voice}
    forbidden.update((r['before']['bytes'],r['before']['sha256']) for r in previous)
    assert len(forbidden)==8
    lengths={n for n,_ in forbidden}
    homes=scan.local_paths(history.source.profile())
    masks=history.variants(homes)
    assert not any(history.matches(path.encode(),masks) for paths in names.values() for path in paths)
    anomalies={r['oid'] for r in map(json.loads,(work.parent/'presence-v1/positions.jsonl').read_bytes().splitlines())
               if r['group']=='invalid_zip'}
    assert len(anomalies)==2
    counts=Counter()
    broken=set()
    def walk(raw,chain):
        nonlocal left
        counts[kind if not chain else 'members']+=1
        counts['inner_bytes' if chain else 'outer_bytes']+=len(raw)
        if len(raw) in lengths:
            assert (len(raw),sha256(raw).hexdigest()) not in forbidden,h
        assert not history.matches(raw,masks),h
        if kind=='commit':
            return
        fmt=scan.archive_type([chain[-1]] if chain else names[h],raw)
        if not fmt:
            return
        counts[fmt]+=1
        assert len(chain)<7
        try:
            for member,n,body in scan.entries(fmt,raw):
                left-=n
                assert len(body)==n and left>=0
                assert not history.matches(member.encode(),masks)
                walk(body,chain+(member,))
        except BadZipFile:
            assert h in anomalies and not chain
            broken.add(h)
    for h,kind,data in scan.batch(work,listing):
        left=2*1024**3
        walk(data,())
        del data
    assert broken==anomalies
    assert counts['blob']==len(names) and counts['commit']==len(records)
    result=dict(program=digest(SELF),reader=digest(Path(scan.__file__)),pin=trial.PIN,
                tip=records[-1][1],all_objects=counts,current_distinct_files=len(latest),
                invalid_zip_outer_only=sorted(broken),excluded_profiles_found=0,originals_checked=len(forbidden),
                excluded_original_matches=0,published=False)
    write(work/'checked-bytes.json',result)
    print(result,flush=True)


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2:
        raise SystemExit('Expected private candidate folder')
    verify(Path(sys.argv[1]).resolve(strict=True))
