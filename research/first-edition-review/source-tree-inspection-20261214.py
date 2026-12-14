"""Inspect a complete pinned tree offline. Output private object IDs and counts, never matching text."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import json
import os
import re
import sys

from part17_reader_zip import ROOT,HERE,digest,write

scan = import_module('publication-content-20261214')
PIN = '022154bf8c22251c1fffe4ef52c2894593286802'
HASH = re.compile(rb'(?<![a-fA-F0-9])[a-fA-F0-9]{64}(?![a-fA-F0-9])')


def listing(store=None):
    os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_NO_REPLACE_OBJECTS='1')
    tree = scan.inv.git('ls-tree','-rlz',PIN)
    if store is not None:
        store.write_bytes(tree)
    return parse(tree)


def parse(tree):
    names, sizes, modes = {}, {}, {}
    for line in tree.rstrip(b'\0').split(b'\0'):
        attr, name = line.split(b'\t',1)
        mode, kind, oid, size = attr.decode().split()
        name = name.decode()
        assert kind=='blob' and mode in ('100644','100755')
        assert not scan.inv.classify(name)
        assert name not in names and len(oid)==40
        names[name] = oid
        modes[name] = mode
        sizes[oid] = int(size)
    return dict(revision=PIN, commits=[], blobs=sizes, active=names, modes=modes,
                listing=sha256(tree).hexdigest(), seen={k:[v] for k,v in names.items()})


def profile():
    # Match the same profile on other hosts without writing the account name to the report.
    earlier = import_module('reader-paths-20261214')
    raw = earlier.earlier(earlier.PUBLIC+earlier.LOOSE[0])
    names = {r.group().replace(b'\\',b'/').replace(b'//',b'/') for r in earlier.lab.USER.finditer(raw)}
    one, = names
    return Path(one.decode()).as_posix()


def inspect_tree(work, files, edges):
    # The earlier review treats container names and undecodable data separately.
    # Include direct binary matches, but do not parse any model or database formats.
    findings = scan.Review.inspect
    class Inventory(scan.Review):
        def inspect(self, raw, chain):
            names = [chain[-1]] if chain else self.locations
            fmt = scan.archive_type(names,raw)
            if not fmt:
                lower = raw.lower()
                if b'users' in lower and any(s in lower for s in self.homes):
                    binary = b'\0' in raw[:8192]
                    if not binary:
                        try:
                            raw.decode()
                        except UnicodeDecodeError:
                            binary = True
                    if binary:
                        self.record(chain,'profile_binary',None)
                if not chain and b'\0' not in raw[:8192]:
                    refs = sorted({h.decode() for h in HASH.findall(lower)})
                    if refs:
                        edges.write(json.dumps([self.oid,refs],separators=(',',':'))+'\n')
                del lower
            findings(self,raw,chain)
    return Inventory(work,files)


def run(work):
    if not __debug__:
        raise RuntimeError('Assertions required')
    assert not work.is_relative_to(ROOT)
    work.mkdir(parents=True,exist_ok=False)
    scan.REV = PIN
    files = listing(work/'tree.raw')
    print('Pinned',len(files['active']),len(files['blobs']),flush=True)
    signed = sha256()
    with (work/'edges.jsonl').open('x',encoding='ascii',newline='\n') as edges:
        obj = inspect_tree(work,files,edges)
        obj.homes = scan.local_paths(profile())
        with obj.events, (work/'sha256.txt').open('xb') as stream:
            for oid,kind,raw in scan.batch(work,files):
                line = f'{oid} {sha256(raw).hexdigest()}\n'.encode()
                stream.write(line)
                signed.update(line)
                obj.visit(oid,kind,raw)
                del raw
    result = obj.summary()
    result.update(collector=digest(Path(__file__)),listing=files['listing'],objects_sha256=signed.hexdigest(),
                  objects=len(files['blobs']),bytes_total=sum(files['blobs'].values()),
                  edges_sha256=digest(work/'edges.jsonl'),positions_sha256=digest(work/'locations.jsonl'))
    assert result['objects_sha256']==digest(work/'sha256.txt')
    write(work/'tree-summary.json',result)
    print('Tree scan finished', result['hits'],flush=True)


if __name__=='__main__':
    run(Path(sys.argv[1]).resolve())
