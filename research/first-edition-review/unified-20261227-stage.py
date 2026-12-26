"""Own the disposable, offline candidate and keep it alive through build and transport."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import sys
import time

from part17_reader_zip import HERE,ROOT,digest,read,write

SELF=Path(__file__).resolve()
a=import_module('active-records-20261227-history')
b=a.b
previous=HERE/'active-records-20261227-history.json'
old_receipt=read(previous)
git=b.git
PIN='ec9949134d49f3507a2fd45e680f3ccbb2fc3950'


def baseline(root,logs,old):
    _,names,meta=b.extend(root,logs,old)
    assert meta==a.earlier.prior['projection']
    start=meta['source']
    print('first',start,flush=True)
    with TemporaryDirectory(dir=logs,prefix='recheck-') as t:
        work=Path(t)
        current,intermediate=a.earlier.extend(root,work,start)
        base,proof=a.earlier.replay(root,work,current,intermediate['source'])
        assert base==a.PRE['project']['source'] and proof['corrections']==a.PRE['reader']['corrections']
        patches,validation=a.check_packages(root,work/'zips',base)
        tip,current,pairs,delta=a.extend(root,work,base,patches)
        a.validate(root,work/'zips',tip,current,validation)
        assert validation==old_receipt['validation']
    p=old_receipt['project']
    assert not work.exists() and pairs==p['pairs'] and tip==p['source'] and delta==p['delta']
    assert len(current)==p['entries'] and b.trial.summary(b.repo.reachable(root,tip))==p['reachable']
    assert not git(root,'diff','--cached','--name-only',tip)
    git(root,'update-ref',a.anchor,tip,start)
    for _,changes in b.history.transitions(git(ROOT,*b.history.RAW[:-1],b.PIN+'..'+a.PIN)):
        names.update(k[0] for k in changes)
    assert names<=current.keys()
    write(logs/'known.json',sorted(names))
    print('prior candidate',tip,len(current),flush=True)
    return tip


def main(source,packs,old):
    dest=HERE/'unified-20261227.json'
    assert not dest.exists() and git(ROOT,'rev-parse','HEAD').decode().strip()==PIN
    assert digest(Path(a.__file__))==old_receipt['program']
    assert shutil.disk_usage(packs).free>6_000_000_000
    with TemporaryDirectory(dir=packs,prefix='unified-') as where:
        logs=Path(where)
        print(logs.name,flush=True)
        hashes=b.checksums(source,packs,old)
        assert hashes==old_receipt['packs']
        with b.repo.isolated(source,packs) as (root,assembly,inventory):
            assert inventory==b.repo.reachable(root,assembly['tip'])
            print(root.name,len(inventory),flush=True)
            tip=baseline(root,logs,old)
            start=dict(private=PIN,base=tip,root=root.name,owner=digest(SELF),prior=digest(previous),
                       packs=hashes,names=digest(logs/'known.json'),old=old.name)
            write(logs/'preparing.json',start)
            (logs/'preparing.json').replace(logs/'ready.json')
            deadline=time.monotonic()+3600
            while not (logs/'verified.json').exists():
                if time.monotonic()>deadline:raise TimeoutError('No verified result')
                time.sleep(3)
            result=read(logs/'verified.json')
            assert not result['uploaded'] and result['build']['owner']==start['owner']==digest(SELF)
            assert result['build']['private']==PIN and result['build']['projection']['base']==tip
            assert result['build']['projection']['strict'] and not git(root,'remote')
            b.prev.verify(root,result['build']['source'])
    assert not root.exists() and not logs.exists() and not dest.exists()
    assert git(ROOT,'rev-parse','HEAD').decode().strip()==PIN
    write(dest,result)
    print('released',result['build']['source'],flush=True)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    b.repo.last.shell()
    main(*(Path(s).resolve(strict=True) for s in sys.argv[1:]))
