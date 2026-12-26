"""Find snapshots containing known input bytes. Keep the location index outside the project."""
from collections import Counter, defaultdict
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from zipfile import BadZipFile
import json
import os
import sys

from part17_reader_zip import HERE, ROOT, read, write, digest

recovery = import_module('history-recovery-20261226')
scan = import_module('publication-content-20261214')
source = import_module('source-tree-inspection-20261214')
PIN = recovery.PIN
ZERO = '0'*40
SELF = Path(__file__).resolve()
RAW = ('log','--raw','-z','--full-history','--root','--format=%x00%H',
       '--no-abbrev','--no-renames','--reverse',PIN)
QUERIES = 'research/first-edition-review/reference-queries-20261214.json'


def transitions(raw):
    parts = raw.split(b'\0')
    assert parts.pop() == b''
    steps = []
    for header, value in zip(parts[::2],parts[1::2],strict=True):
        if header == b'':
            assert len(value)==40
            steps.append((value.decode(),[]))
            continue
        oldmode,newmode,old,new,flag = header.strip().decode().split()
        assert oldmode.startswith(':') and flag in {'A','M','D'}
        assert (old==ZERO)==(flag=='A') and (new==ZERO)==(flag=='D')
        assert oldmode[1:] in ('000000','100644','100755') and newmode in ('000000','100644','100755')
        steps[-1][1].append((value.decode(),oldmode[1:],old,newmode,new))
    return steps


def load(path):
    def git(*args):
        return recovery.git(path,*args)
    raw = git(*RAW)
    steps = transitions(raw)
    commits = [h for h,_ in steps]
    assert commits == git('rev-list','--reverse',PIN).decode().splitlines()
    assert len(commits)==1735 and not git('rev-list','--merges',PIN)
    seen, state = defaultdict(set), {}
    for _,edits in steps:
        for name,oldmode,old,newmode,new in edits:
            assert state.get(name,('000000',ZERO))==(oldmode,old)
            if new==ZERO:
                del state[name]
            else:
                state[name] = (newmode,new)
                seen[name].add(new)
    expected = {}
    for row in git('ls-tree','-rz','--full-tree',PIN).rstrip(b'\0').split(b'\0'):
        meta,name = row.split(b'\t',1)
        mode,kind,key = meta.decode().split()
        assert kind=='blob'
        expected[name.decode()] = mode,key
    assert expected == state
    active = {n:value for n,(_,value) in state.items()}
    listed = git('cat-file','--batch-all-objects','--unordered','--batch-check='+recovery.FMT)
    blobs = {}
    for row in listed.decode().splitlines():
        oid,kind,size = row.split()
        if kind=='blob':
            blobs[oid]=int(size)
    assert set(blobs)==set().union(*seen.values())
    return steps,dict(active=active,seen=seen,commits=commits,blobs=blobs),sha256(raw).hexdigest()


def variants(homes):
    # The fixed Windows prefix consists of ASCII characters.
    assert all(b'users' in h and h.isascii() for h in homes)
    return {codec:(('users').encode(codec),[h.decode().encode(codec) for h in homes])
            for codec in ('ascii','utf-16-le','utf-16-be')}


def matches(raw, encodings):
    lower = raw.lower()
    return [codec for codec,(needle,prefixes) in encodings.items()
            if needle in lower and any(p in lower for p in prefixes)]


def inspect(work, listing, home):
    names = defaultdict(list)
    for name,versions in listing['seen'].items():
        for oid in versions:
            names[oid].append(name)
    queries = scan.fixed_json(listing,QUERIES)['files']
    clips = scan.fixed_json(listing,scan.LAB)['files']
    assert len(queries)==6 and len(clips)==2
    pairs = {(x['before']['bytes'],x['before']['sha256']):'former_query_file' for x in queries}
    pairs.update({(x['bytes'],x['sha256']):x['id'] for x in clips})
    assert len(pairs)==8
    lengths = {n for n,_ in pairs}
    masks = variants(scan.local_paths(home))
    assert all(not matches(name.encode(),masks) for group in names.values() for name in group)
    found = set()
    count = Counter()
    with (work/'positions.jsonl').open('x',encoding='ascii',newline='\n') as log:
        def hit(group, chain, **detail):
            log.write(json.dumps(dict(oid=oid,group=group,member=chain,**detail))+'\n')

        def walk(raw, chain):
            nonlocal remaining
            count['members' if chain else kind] += 1
            if len(raw) in lengths:
                key = (len(raw),sha256(raw).hexdigest())
                if key in pairs:
                    found.add(key)
                    hit(pairs[key],chain)
            direct = matches(raw,masks)
            if direct:
                hit('profile',chain,encodings=direct)
            if kind=='commit':
                return
            fmt = scan.archive_type([chain[-1]] if chain else names[oid],raw)
            if not fmt:
                return
            count[fmt] += 1
            assert len(chain)<7
            try:
                for item,size,data in scan.entries(fmt,raw):
                    remaining -= size
                    assert size==len(data) and remaining>=0
                    if matches(item.encode(),masks):
                        hit('profile_name',chain+(item,))
                    walk(data,chain+(item,))
            except BadZipFile:
                hit('invalid_zip',chain)

        for oid,kind,body in scan.batch(work,listing):
            remaining = 2*1024**3
            walk(body,())
            del body
    assert found==pairs.keys()
    assert count['blob']==len(listing['blobs']) and count['commit']==len(listing['commits'])
    return dict(count)


def prepare(private):
    bare = private/'recovered.git'
    recovery.independent(bare)
    assert not any(k in os.environ for k in ('GIT_DIR','GIT_WORK_TREE','GIT_OBJECT_DIRECTORY',
                                             'GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_COMMON_DIR'))
    os.environ.update(GIT_OPTIONAL_LOCKS='0',GIT_NO_REPLACE_OBJECTS='1',GIT_NO_LAZY_FETCH='1',
                      GIT_ALLOW_PROTOCOL='file')
    scan.ROOT = scan.inv.ROOT = bare
    steps,listing,change_hash = load(bare)
    work = private/'presence-v1'
    assert work.resolve()==work and not work.is_relative_to(ROOT)
    return work,steps,listing,change_hash


def collect(private):
    work,steps,listing,change_hash = prepare(private)
    work.mkdir()
    home = source.profile()
    print(len(steps),len(listing['blobs']),change_hash,flush=True)
    count = inspect(work,listing,home)
    info = dict(revision=PIN,changes=change_hash,objects=count,
                findings_sha256=digest(work/'positions.jsonl'),
                code=digest(SELF),reader=digest(Path(scan.__file__)))
    write(work/'collector.json',info)
    print(count,flush=True)


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2:
        raise SystemExit('Expected one private directory, assertions enabled')
    collect(Path(sys.argv[1]).resolve(strict=True))
