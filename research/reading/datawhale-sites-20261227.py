"""Read fixed source bytes without executing the HTML or any of its scripts."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from hashlib import sha1, sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from time import sleep
from urllib.parse import quote
from urllib.request import urlopen
import json
import sys

HERE=Path(__file__).resolve()
ROOT=HERE.parents[2]
REF=ROOT/'.references'
PIN='3b5ae56ad8f1a1871365c08bf5f22ddb23d19207'
BOOKS=('easy-grokking-deep-learning','thorough-pytorch')


def sha(data):
    return sha256(data).hexdigest()


def files():
    plan=json.loads((ROOT/'research/datawhale-repos.json').read_bytes())
    docs={}
    for group in plan['groups'].values():
        for name in group:
            manifest=ROOT/'research/manifests'/('datawhalechina--'+name+'.json')
            doc=json.loads(manifest.read_bytes())
            assert doc['tree_complete'] and doc['repository']=='datawhalechina/'+name
            docs[name]=doc
    assert len(docs)==29
    return docs


def sources(docs):
    return {(n,f['path']):f for n,d in docs.items() for f in d['files']
            if f['path'].endswith('.html') or
            (n in BOOKS and f['path'].endswith(('.po','.js','.md.txt','.rst.txt')))}


def verify(b,f):
    assert len(b)==f['bytes']
    assert sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==f['blob_sha']
    assert not f.get('sha256') or sha(b)==f['sha256']


def load(doc,f):
    source=REF/doc['repository']/f['path']
    if source.is_file():
        data=source.read_bytes()
        verify(data,f)
        return data
    url='https://raw.githubusercontent.com/'+doc['repository']+'/'+doc['commit']+'/'+quote(f['path'])
    assert f['bytes']<=8500000
    for i in range(4):
        try:
            with urlopen(url,timeout=25) as res:
                assert res.status==200
                data=res.read(f['bytes']+1)
            verify(data,f)
            return data
        except (OSError,AssertionError) as ex:
            if i==3:
                raise RuntimeError(f['path'],type(ex).__name__,getattr(ex,'code',None)) from None
            sleep(i+1)


def acquire(target):
    docs=files()
    unique={}
    for (n,p),f in sources(docs).items():
        unique.setdefault(f['blob_sha'],(n,f))
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs={pool.submit(load,docs[n],f):h for h,(n,f) in unique.items()}
        missing=[]
        for i,task in enumerate(as_completed(jobs),1):
            h=jobs[task]
            try:
                data=task.result()
            except Exception as ex:
                print('missing',str(ex)[:130],flush=True)
                missing.append(h)
                continue
            (target/h).write_bytes(data)
            if i%40==0 or i==len(jobs):
                print(i,len(jobs),flush=True)
    return missing


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    parent=Path(sys.argv[1]).resolve(strict=True)
    with TemporaryDirectory(dir=parent,prefix='dw-sites-') as tmp:
        target=Path(tmp)
        print(target.name,flush=True)
        missing=acquire(target)
        print('ready',len(missing),flush=True)
        (target/'ready').write_text(json.dumps(missing),'utf8')
        for _ in range(1200):
            if (target/'release').is_file():
                break
            sleep(3)
    assert not target.exists()
    print('released')
