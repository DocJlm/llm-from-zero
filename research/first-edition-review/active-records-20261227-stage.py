"""Create the checked two-pack baseline and wait for the isolated extension receipt."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import time
from part17_reader_zip import HERE,read,write,digest

baseline=import_module('edition-rebuild-20261226')
SELF=Path(__file__).resolve()


def main(source,packs,old):
    previous=read(HERE/'edition-rebuild-20261226.json')['build']
    destination=HERE/'active-records-20261227-history.json'
    assert not destination.exists()
    with TemporaryDirectory(dir=packs,prefix='records-17-') as t:
        logs=Path(t)
        print(logs.name,flush=True)
        hashes=baseline.checksums(source,packs,old)
        assert hashes==previous['packs']
        with baseline.repo.isolated(source,packs) as (root,assembly,inventory):
            assert inventory==baseline.repo.reachable(root,assembly['tip'])
            print(root.name,len(inventory),flush=True)
            _,_,meta=baseline.extend(root,logs,old)
            assert previous['projection']==meta
            print('baseline',meta['source'],meta['objects'],flush=True)
            write(logs/'starting.json',dict(root=root.name,meta=meta,packs=hashes,owner=digest(SELF)))
            (logs/'starting.json').replace(logs/'ready.json')
            deadline=time.monotonic()+1800
            while not (logs/'final.json').is_file():
                if time.monotonic()>deadline:raise TimeoutError('Missing extension verification')
                time.sleep(2)
            result=read(logs/'final.json')
            assert result['owner']==digest(SELF) and result['packs']==hashes and not result['uploaded']
            assert root.name==result.pop('workdir') and result['project']['base']==meta['source']
            tip=result['project']['source']
            assert baseline.git(root,'rev-parse','HEAD').decode().strip()==tip
            assert not baseline.git(root,'remote') and result['project']['strict']
    assert not root.exists() and not logs.exists()
    write(destination,result)
    print('released',tip,flush=True)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    main(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
