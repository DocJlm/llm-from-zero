"""Reconstruct the preceding reader tree with the verified packs, and own the disposable checkout."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import sys
import time
from part17_reader_zip import HERE, ROOT, digest, read, write

SELF=Path(__file__).resolve()
PIN='571c3928713edbb1911936b1d077eaf2d610face'
older=import_module('catalog-edition-20261227-project')
s=older.stage
b=older.b
git=older.git
receipt=HERE/'catalog-edition-20261227.json'
prior=read(receipt)['build']
START=prior['source']
verification=HERE/'reader-lessons-20261228.json'


def baseline(root,logs,old):
    assert digest(Path(older.__file__))==prior['driver'] and digest(Path(s.__file__))==prior['owner']
    assert prior['private']==older.PIN and prior['projection']['source']==START
    assert read(receipt)['temporaryRemoved'] and not prior['uploaded']
    assert prior['failedTests']==0 and prior['tests']==840 and prior['publishing']==28
    s.baseline(root,logs,old)
    assert git(root,'rev-parse','HEAD').decode().strip()==older.START
    current,names,info=older.extend(root,logs)
    assert info==prior['projection'] and older.compare(root,current,START)==prior['difference']
    assert git(root,'rev-parse','HEAD').decode().strip()==START
    (logs/'baseline.json').rename(logs/'catalog-baseline.json')
    write(logs/'baseline.json',sorted(names))
    print('independent baseline',START,info['commits'],len(current),flush=True)


def main(source,packs,old):
    assert not verification.exists() and git(ROOT,'rev-parse','HEAD').decode().strip()==PIN
    assert shutil.disk_usage(packs).free>6_000_000_000
    with TemporaryDirectory(dir=packs,prefix='sync-') as where:
        logs=Path(where)
        print(logs.name,flush=True)
        hashes=b.checksums(source,packs,old)
        assert hashes==prior['packs']
        with b.repo.isolated(source,packs) as (root,assembly,inventory):
            assert inventory==b.repo.reachable(root,assembly['tip'])
            print(root.name,len(inventory),flush=True)
            baseline(root,logs,old)
            config=dict(private=PIN,base=START,root=root.name,owner=digest(SELF),prior=digest(receipt),
                        packs=hashes,names=digest(logs/'baseline.json'),old=old.name)
            write(logs/'preparing.json',config)
            (logs/'preparing.json').replace(logs/'ready.json')
            deadline=time.monotonic()+10800
            while not (logs/'verified.json').exists():
                if (logs/'abort.json').exists() or time.monotonic()>deadline:
                    raise RuntimeError('No verified result')
                time.sleep(3)
            result=read(logs/'verified.json')
            assert result['build']['failedTests']==0 and result['build']['tests']==844
            assert result['build']['publishing']==28 and result['build']['transport']['local_http_responses']==30
            assert result['build']['manifest']==result['catalogReview']['manifest']
            assert result['catalogReview']['packageReadback'] and result['catalogReview']['indexParts']==189
            assert not result['uploaded'] and result['build']['owner']==config['owner']==digest(SELF)
            assert result['build']['private']==PIN and result['build']['projection']['base']==START
            assert result['build']['projection']['strict'] and not git(root,'remote')
            assert result['lessons']['packets']['checked']==144
            assert result['lessons']['handbook']==72 and result['lessons']['columns']==96
            assert result['lessons']['source']==result['build']['source']
            older.prev.verify(root,result['build']['source'])
    assert not root.exists() and not logs.exists() and not verification.exists()
    assert git(ROOT,'rev-parse','HEAD').decode().strip()==PIN
    result['temporaryRemoved']=True
    write(verification,result)
    print('released',result['build']['source'],flush=True)


if __name__=='__main__':
    if not __debug__: raise RuntimeError('Enable assertions')
    b.repo.last.shell()
    main(*(Path(s0).resolve(strict=True) for s0 in sys.argv[1:]))
