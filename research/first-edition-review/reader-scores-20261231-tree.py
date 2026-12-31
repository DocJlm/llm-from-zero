"""Measure a packaging stream for the files in one reader tree, without refs or upload."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryFile
import subprocess
import sys
from part17_reader_zip import read,digest,write

SELF=Path(__file__).resolve()
edition=import_module('reader-scores-20261231-history')


def inspect(work):
    edition.paired(work)
    change=read(work/'update.json')
    build=read(work/'build.json')
    tip=build['source']
    assert tip==change['candidate'] and change['private']==edition.PIN
    repo=work/'incoming.git'
    assert not edition.git(repo,'remote')
    assert edition.git(repo,'rev-parse','HEAD').decode().strip()==tip
    tree=edition.git(repo,'rev-parse',tip+'^{tree}').decode().strip()
    assert tree==change['tree']
    entries=edition.git(repo,'ls-tree','-r','-t','-z',tip).strip(b'\0').split(b'\0')
    names,objects=set(),{tree:'tree'}
    kinds=Counter()
    for row in entries:
        data,name=row.split(b'\t',1)
        mode,kind,oid=data.decode().split()
        assert (kind,mode) in [('tree','040000'),('blob','100644'),('blob','100755')],(kind,mode)
        assert name not in names and objects.setdefault(oid,kind)==kind
        names.add(name)
        kinds[kind]+=1
    assert kinds['blob']==sum(build['selection']['files'][k] for k in ('selected','skipped'))
    blocked,_=edition.run.h.verify.verify()
    assert not objects.keys()&blocked
    payload=''.join(k+'\n' for k in sorted(objects)).encode()
    total,h=0,sha256()
    with TemporaryFile(dir=work) as order:
        order.write(payload)
        order.seek(0)
        with subprocess.Popen(['git','--no-replace-objects','pack-objects','--stdout','--no-reuse-delta',
                               '--window=0','--threads=1','--no-progress'],cwd=repo,stdin=order,
                              stdout=subprocess.PIPE) as pack:
            header=pack.stdout.read(12)
            assert header[:4]==b'PACK' and int.from_bytes(header[8:12],'big')==len(objects)
            h.update(header)
            total=len(header)
            for chunk in iter(lambda:pack.stdout.read(2<<20),b''):
                h.update(chunk)
                total+=len(chunk)
            assert pack.wait(timeout=60)==0
    assert total>20
    decision=dict(program=digest(SELF),tip=tip,tree=tree,manifest=build['manifest'],entries=kinds,
                  distinct=Counter(objects.values()),payload=sha256(payload).hexdigest(),bytes=total,
                  stream=h.hexdigest(),singlePushLimit=2**31,commitsIncluded=0,uploaded=False,savedPack=False)
    write(work/'reader-tree-bytes.json',decision)
    print('tree-only stream',kinds,decision['distinct'],total,flush=True)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    inspect(Path(sys.argv[1]).resolve(strict=True))
