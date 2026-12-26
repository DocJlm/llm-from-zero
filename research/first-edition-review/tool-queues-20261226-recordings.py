"""Check known narration files and their complete PCM in pages and download archives."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import sys
import wave

from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
AUDIO=HERE/'chaowen-20261226'
ORIGINAL=ROOT/'labs/114-multimodal-evidence/material-b-v1'
TIP='a85cc8497d41ff45e3439b4907219afaf9e46a28'


def sources(voice):
    a,b=AUDIO/'pilots.json',AUDIO/'comparison.json'
    c=ORIGINAL/'speech-format-check.json'
    assert read(b)['pilots']==digest(a)
    data={}
    def add(p,expected,samples=None,payload=None):
        raw=p.read_bytes()
        h=sha256(raw).hexdigest()
        assert h==expected and h not in data
        with wave.open(BytesIO(raw),'rb') as w:
            assert w.getcomptype()=='NONE'
            assert samples is None or samples==w.getnframes()
            pcm=w.readframes(w.getnframes())
            assert len(pcm)==w.getnframes()*w.getsampwidth()*w.getnchannels()>0
        assert not payload or sha256(pcm).hexdigest()==payload
        data[h]=(raw,pcm)
    for row in read(c)['files']:
        item=row['identity']
        add(ORIGINAL/row['file'],item['sha256'],payload=item['decoded']['payload_sha256'])
    for p in (a,b):
        for folder,meta in read(p)['runs'].items():
            for clip in meta['clips']:
                add(voice/folder/(clip['id']+'.wav'),clip['sha256'],clip['samples'])
    assert len(data)==len({sha256(v[1]).digest() for v in data.values()})==16
    repeats=[p for p in voice.glob('*/*.wav') if 'repeat' in p.parent.name]
    assert len(repeats)==6 and all(digest(p) in data for p in repeats)
    return data,{p.name:digest(p) for p in (a,b,c)}


def check(logs,voice):
    controls,refs=sources(voice)
    out=Path((logs/'output.txt').read_text('utf8'))
    assert out.parent.parent==ROOT/'.references' and out.parent.name.startswith('queues-proof-')
    site,=out.glob('pages-*')
    receipt=read(logs/'package.json')['receipt']
    assert receipt['commit']==TIP and receipt['rehearsal'] and not receipt['uploaded']
    assert digest(site/'manifest.json')==digest(logs/'manifest.json')==receipt['manifest_sha256']
    pcm=[clip for raw,clip in controls.values()]
    def matches(raw):
        return sha256(raw).hexdigest() in controls,any(p in raw for p in pcm)
    for raw,clip in controls.values():
        assert matches(raw)==(True,True)
        assert matches(b'prefix'+clip+b'suffix')==(False,True)
    counts=Counter()
    extensions=Counter()
    depth_count=Counter()
    def visit(name,raw,depth):
        assert depth<10
        suffix=Path(name).suffix.lower()
        depth_count[depth]+=1
        counts['members' if depth else 'files']+=1
        counts['member_bytes' if depth else 'outer_bytes']+=len(raw)
        by_file,by_wave=matches(raw)
        assert not by_file and not by_wave,(name,by_file,by_wave)
        if suffix in ['.wav','.mp3','.m4a','.ogg','.opus','.aac','.aif','.flac']:
            extensions[suffix]+=1
        if suffix=='.zip' or raw.startswith((b'PK\x03\x04',b'PK\x05\x06')):
            counts['nested' if depth else 'archives']+=1
            with ZipFile(BytesIO(raw)) as z:
                for item in z.infolist():
                    if not item.is_dir():
                        assert item.file_size<256*1024**2
                        visit(item.filename,z.read(item),depth+1)
    for kind in ['pages','release']:
        total=size=0
        for p in (site/kind).rglob('*'):
            if p.is_file():
                raw=p.read_bytes()
                visit(p.name,raw,0)
                total+=1
                size+=len(raw)
        part=receipt['trees'][kind]
        assert (total,size)==(part['files'],part['bytes'])
    assert counts['archives']==receipt['site']['local']+receipt['site']['remote']==200
    assert counts['files']==6301 and counts['members']>=129762
    result=dict(source=TIP,manifest=receipt['manifest_sha256'],program=digest(SELF),inputs=refs,
                controls=dict(files=len(controls),wrapped_pcm=len(pcm),repeated_files=6),
                counts=dict(counts),depth=dict(depth_count),extensions=dict(extensions),
                matches=dict(file_hash=0,complete_pcm=0),played=False,uploaded=False)
    write(logs/'recordings.json',result)
    write(SELF.with_suffix('.json'),result)
    print(result,flush=True)


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=3:
        raise SystemExit('Provide the rehearsal log directory and the existing voice-check directory')
    check(*[Path(p).resolve(strict=True) for p in sys.argv[1:]])
