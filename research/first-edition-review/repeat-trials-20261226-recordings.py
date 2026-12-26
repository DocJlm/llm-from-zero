"""Look for known prior narration in the staged pages, release assets and nested ZIP members."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys
import wave
from zipfile import ZipFile

from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()


def scan(out):
    stage,=out.glob('pages-*')
    site=read(out/'build.json')
    manifest=read(stage/'manifest.json')
    assert digest(stage/'manifest.json')==site['manifest']
    assert not manifest['uploaded'] and not site['uploaded']
    assert site['source']=='2d6b17ef10f5783c6c400e3fa0d1dcb19a627c03'
    assert manifest['tag']=='first-edition-rehearsal'
    originals=ROOT/'labs/114-multimodal-evidence/material-b-v1'
    review=originals/'speech-format-check.json'
    pilots=HERE/'chaowen-20261226/pilots.json'
    recorded={clip['sha256'] for run in read(pilots)['runs'].values() for clip in run['clips']}
    payloads=[]
    known=set(recorded)
    for example in read(review)['files']:
        identity=example['identity']
        data=(originals/example['file']).read_bytes()
        assert sha256(data).hexdigest()==identity['sha256']
        known.add(identity['sha256'])
        with wave.open(BytesIO(data),'rb') as source:
            samples=source.readframes(source.getnframes())
        assert samples and sha256(samples).hexdigest()==identity['decoded']['payload_sha256']
        payloads.append(samples)
    assert len(payloads)==2 and len(known)==len(recorded)+2
    counts=Counter()
    nested=Counter()
    extensions=Counter()
    def inspect(name,raw,depth):
        assert depth<10
        counts['files' if depth==0 else 'members']+=1
        counts['outer_bytes' if depth==0 else 'member_bytes']+=len(raw)
        if sha256(raw).hexdigest() in known:
            counts['known_recordings']+=1
        for samples in payloads:
            if samples in raw:
                counts['full_original_pcm']+=1
        suffix=Path(name).suffix.lower()
        if suffix in ['.wav','.mp3','.m4a','.ogg','.opus','.aac','.aif','.flac']:
            extensions[suffix]+=1
        if suffix=='.zip' or raw.startswith((b'PK\x03\x04',b'PK\x05\x06')):
            counts['archives' if depth==0 else 'nested']+=1
            if depth:
                nested[suffix or '(no extension)']+=1
            with ZipFile(BytesIO(raw)) as z:
                for entry in z.infolist():
                    assert entry.file_size<256*1024**2
                    if not entry.is_dir():
                        inspect(entry.filename,z.read(entry),depth+1)
    for example in read(review)['files']:
        inspect('renamed.bin',(originals/example['file']).read_bytes(),0)
    assert counts['known_recordings']==counts['full_original_pcm']==2
    for data in payloads:
        inspect('other.bin',b'arbitrary prefix'+data+b'end',0)
    assert counts['known_recordings']==2 and counts['full_original_pcm']==4
    counts.clear()
    for name in ['pages','release']:
        root=stage/name
        for item in root.rglob('*'):
            if item.is_file():
                inspect(item.name,item.read_bytes(),0)
    assert counts['files']==manifest['files']+len(manifest['release']) and counts['archives']==199
    assert counts['known_recordings']==counts['full_original_pcm']==0
    assert len(known)==8
    report=dict(source=site['source'],program=digest(SELF),manifest=site['manifest'],review=digest(review),pilots=digest(pilots),
                known_recordings=len(known),pilot_files=len(recorded),original_payloads=len(payloads),
                matches=dict(file_hash=counts['known_recordings'],complete_pcm=counts['full_original_pcm']),
                counts=dict(counts),by_extension=dict(extensions),nested_extensions=dict(nested),
                controls=dict(renamed_originals=2,wrapped_samples=2),played=False,uploaded=False)
    write(SELF.with_suffix('.json'),report)
    print(report['matches'],report['known_recordings'],dict(counts),dict(extensions))


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2:
        raise SystemExit('Provide the local rehearsal directory and enable assertions')
    scan(Path(sys.argv[1]).resolve(strict=True))
