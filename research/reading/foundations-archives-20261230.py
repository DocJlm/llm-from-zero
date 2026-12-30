"""Check literal external identifiers in the staged downloads or stream the same bytes from Git."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import gzip
import json
import subprocess
import sys

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
ORIGINAL=SELF.with_name('foundations-boundaries-20261230.json')
PIN='e5d61b0f82a471cdb27e9afb97c819a031695030'
INDEX='docs/public/labs/archive-checksums.txt'
HASH='638e701d9f0a043e747e27e0523e6d7ce71dd8120a9969df3383c2dc1e3fe4c8'
LIMIT=256*1024*1024


def sha(raw):
    return sha256(raw).hexdigest()


def audit(stage=None):
    original=ORIGINAL.read_bytes()
    assert original==subprocess.check_output(['git','show',PIN+':'+ORIGINAL.relative_to(ROOT).as_posix()],cwd=ROOT)
    tokens=json.loads(original)['identifiers']
    assert len(set(tokens))==9
    needles=[(key,key.encode('ascii')) for key in tokens]
    def find(raw):
        return [key for key,needle in needles if needle in raw]
    assert all(find(b'['+needle+b']')==[key] for key,needle in needles)
    chart=subprocess.check_output(['git','show',PIN+':'+INDEX],cwd=ROOT)
    assert sha(chart)==HASH
    paths={k:h for h,k in [line.split('  ',1) for line in chart.decode().splitlines()]}
    assert len(paths)==201 and all(p.startswith('labs/') and p.endswith('.zip') and '..' not in p for p in paths)
    moved={}
    if stage:
        manifest=stage/'manifest.json'
        meta=json.loads(manifest.read_bytes())
        assert not meta['uploaded'] and (stage/'pages/labs/archive-checksums.txt').read_bytes()==chart
        moved={v['path']:v for v in meta['release']}
        assert len(moved)==29 and all(paths[p]==r['sha256'] for p,r in moved.items())
    counts=Counter()
    formats=Counter()
    hits=[]
    series=sha256()
    def scan(name,raw,depth):
        assert depth<=6 and len(raw)<=LIMIT
        counts['expanded']+=len(raw)
        assert counts['expanded']<=5_000_000_000
        header=json.dumps([name,sha(raw),len(raw)],ensure_ascii=False,separators=(',',':')).encode()
        series.update(header+b'\n')
        for item,keys in (('name',find(name[-1].encode())),('body',find(raw))):
            if keys:hits.append((name,item,keys))
        if raw.startswith((b'PK\x03\x04',b'PK\x05\x06')):
            formats[Path(name[-1]).suffix.lower()]+=1
            unpack(name,raw,depth+1)
        elif raw.startswith(b'\x1f\x8b\x08'):
            counts['gzip']+=1
            with gzip.GzipFile(fileobj=BytesIO(raw)) as f:
                child=f.read(LIMIT+1)
            scan([*name,'gzip-payload'],child,depth+1)
        elif raw.startswith((b'BZh',b'\xfd7zXZ\x00',b'\x28\xb5\x2f\xfd',b'7z\xbc\xaf\x27\x1c')):
            counts['otherSignature']+=1

    def unpack(name,raw,depth):
        with ZipFile(BytesIO(raw)) as folder:
            for member in folder.infolist():
                if member.is_dir():continue
                assert len(name)<8 and member.file_size<=LIMIT
                counts['direct' if depth==1 else 'nested']+=1
                if depth==1:counts['directBytes']+=member.file_size
                child=folder.read(member)
                assert len(child)==member.file_size
                scan([*name,member.filename],child,depth)
    def record(path,raw):
        assert sha(raw)==paths[path]
        assert not find(path.encode())
        counts['downloads']+=1
        counts['bytes']+=len(raw)
        unpack([path],raw,1)
    if stage:
        for path in sorted(paths):
            item=stage/'release'/moved[path]['name'] if path in moved else stage/'pages'/path
            assert item.resolve(strict=True)==item and item.is_relative_to(stage)
            record(path,item.read_bytes())
    else:
        with subprocess.Popen(['git','cat-file','--batch'],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as batch:
            for path in sorted(paths):
                batch.stdin.write((PIN+':docs/public/'+path+'\n').encode())
                batch.stdin.flush()
                _,kind,length=batch.stdout.readline().split()
                assert kind==b'blob' and int(length)<=LIMIT
                raw=batch.stdout.read(int(length))
                assert len(raw)==int(length) and batch.stdout.read(1)==b'\n'
                record(path,raw)
            batch.stdin.close()
            assert batch.wait()==0
    assert counts['direct']==65946 and counts['directBytes']==1922669442 and counts['bytes']==882863663
    return dict(pin=PIN,program=sha(SELF.read_bytes()),identifiers=sha(original),chart=sha(chart),
                entries=series.hexdigest(),counts=dict(counts),nested=dict(formats),matches=hits)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    if len(sys.argv)==1:
        assert audit()==json.loads(SELF.with_suffix('.json').read_bytes())
        print('archive checks agree')
    else:
        assert len(sys.argv)==2
        print(json.dumps(audit(Path(sys.argv[1]).resolve(strict=True)),ensure_ascii=False,indent=2))
