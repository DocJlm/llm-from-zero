"""Check direct 32×32 PNG copies and aligned horizontal sheets against the locked CIFAR-10 binary set.
Compares decoded RGB exactly, no unpacking to the filesystem. Covers the web and first level of reader ZIPs.
"""
from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import json
import sys
import tarfile
import numpy as np
from PIL import Image

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
PUBLIC=ROOT/'docs/public'
BINARY='c4a38c50a1bc5f3a1c5537f2155ab9d68f9f25eb1ed8d9ddda3db29a59bca1dd'


def sha(raw):
    return sha256(raw).hexdigest()


def known(path):
    with path.open('rb') as f:
        h=sha256()
        for chunk in iter(lambda:f.read(1<<20),b''):
            h.update(chunk)
    assert h.hexdigest()==BINARY
    batches={f'data_batch_{i}.bin' for i in range(1,6)}|{'test_batch.bin'}
    seen={}
    hashes=set()
    with tarfile.open(path,'r|gz')as src:
        for entry in src:
            name=Path(entry.name).name
            if name not in batches:
                continue
            assert name not in seen and entry.isreg() and entry.size==3073*10000
            stream=src.extractfile(entry)
            counts=Counter()
            for _ in range(100):
                data=np.frombuffer(stream.read(307300),dtype=np.uint8).reshape(100,3073)
                counts.update(int(x) for x in data[:,0])
                for image in data[:,1:].reshape(100,3,32,32):
                    hashes.add(sha(image.transpose(1,2,0).tobytes()))
            assert set(counts)==set(range(10)) and sum(counts.values())==10000
            seen[name]=sum(counts.values())
    assert seen.keys()==batches
    return hashes,seen


def scan(path):
    reference,seen=known(path)
    inventory=[]
    counts={'web':Counter(), 'zip':Counter()}
    hits=[]
    unique=set()
    def inspect(kind,name,data):
        bucket=counts[kind]
        bucket['pngNames']+=1
        key=sha(data)
        if not data.startswith(b'\x89PNG\r\n\x1a\n'):
            bucket['negative']+=1
            inventory.append((name,key,'no-header'))
            return
        with Image.open(BytesIO(data))as im:
            assert im.format=='PNG'
            w,h=im.size
            inventory.append((name,key,im.mode,w,h))
            if h!=32 or w%32:
                bucket['otherSize']+=1
                return
            assert w<=8192 and getattr(im,'n_frames',1)==1
            bucket['single' if w==32 else 'sheet']+=1
            image=im.convert('RGB')
            for x in range(0,w,32):
                mark=sha(image.crop((x,0,x+32,32)).tobytes())
                bucket['tiles']+=1
                unique.add(mark)
                if mark in reference:
                    hits.append([name,x,mark])
    for f in sorted(PUBLIC.rglob('*.png')):
        inspect('web',f.relative_to(PUBLIC).as_posix(),f.read_bytes())
    table=PUBLIC/'labs/archive-checksums.txt'
    digests=set()
    for row in table.read_text('utf8').splitlines():
        check,name=row.split('  ',1)
        file=PUBLIC/name
        assert file.resolve().is_relative_to(PUBLIC/'labs') and file.suffix=='.zip'
        assert sha(file.read_bytes())==check and check not in digests
        digests.add(check)
        with ZipFile(file)as z:
            assert len(z.namelist())==len(set(z.namelist()))
            for member in z.infolist():
                if member.filename.lower().endswith('.png'):
                    assert member.file_size<64*1024**2
                    inspect('zip',name+'!'+member.filename,z.read(member))
    assert counts['web']['pngNames']==1958 and len(digests)==200
    return dict(binary=BINARY,batches=seen,uniqueReferenceRGB=len(reference),counts=counts,
                packages=len(digests),archives=sha(table.read_bytes()),uniqueTiles=len(unique),hits=hits,
                inventory=sha(json.dumps(sorted(inventory),separators=(',',':')).encode()),program=sha(SELF.read_bytes()))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('enable assertions')
    report=scan(Path(sys.argv[1]))
    print(report['counts'],report['uniqueReferenceRGB'],report['uniqueTiles'],len(report['hits']),report['hits'][:3])
    data=(json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode()
    out=SELF.with_suffix('.json')
    if sys.argv[2:]==['--save']:
        with out.open('xb') as stream:
            stream.write(data)
    assert out.read_bytes()==data
