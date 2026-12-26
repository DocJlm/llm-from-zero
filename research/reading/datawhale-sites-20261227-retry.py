"""Read a missing file by the frozen file object ID. Never substitute a different revision."""
from concurrent.futures import ThreadPoolExecutor
from importlib import import_module
from pathlib import Path
from urllib.request import Request,urlopen
import json
import sys
import time

book=import_module('datawhale-sites-20261227')


def fill(folder):
    docs=book.files()
    catalog=book.sources(docs)
    expected={f['blob_sha']:(k,f) for (k,p),f in catalog.items()}
    missing=json.loads((folder/'ready').read_bytes())
    assert len(missing)==len(set(missing)) and set(missing)<=expected.keys()
    def backup(h):
        k,f=expected[h]
        path=folder/h
        if path.is_file():
            book.verify(path.read_bytes(),f)
            return
        url='https://api.github.com/repos/'+docs[k]['repository']+'/git/blobs/'+h
        request=Request(url,headers={'Accept':'application/vnd.github.raw+json'})
        with urlopen(request,timeout=30) as res:
            assert res.status==200
            data=res.read(f['bytes']+1)
        book.verify(data,f)
        with path.open('xb') as out:
            out.write(data)
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs={h:pool.submit(backup,h) for h in missing}
        for h,task in jobs.items():
            try:
                task.result()
            except Exception as exc:
                print('still missing',h,type(exc).__name__,getattr(exc,'code',''),flush=True)
    print(len(expected),len(missing),sum(not (folder/h).is_file() for h in expected),flush=True)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    folder=Path(sys.argv[1]).resolve(strict=True)
    assert folder.name.startswith('dw-sites-')
    for _ in range(300):
        if (folder/'ready').is_file():
            break
        time.sleep(2)
    fill(folder)
