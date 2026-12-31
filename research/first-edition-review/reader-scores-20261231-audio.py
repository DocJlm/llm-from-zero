"""Read only. Match the staged site to the source tree and check known withheld audio by content."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from io import BytesIO
from pathlib import Path
import gzip
import sys
import tarfile
from zipfile import ZipFile

from part17_reader_zip import HERE,ROOT,digest,read,write

site=import_module('reader-scores-20261231-site')
ref=import_module('tool-queues-20261226-recordings')
SELF=Path(__file__).resolve()
LIMIT=256*1024*1024


def inspect(work,voice):
    reader,mark,stage=site.locate(work)
    tip=mark['source']
    checked=site.build.change
    withheld,_=checked.run.h.verify.verify()
    history=checked.run.p.repo.reachable(work/'incoming.git',tip)
    assert len(withheld)==34 and not history.intersection(withheld)
    files=checked.run.p.step.files(reader,tip)
    banned=['labs/114-multimodal-evidence/material-b-v1/speech-'+k+'.wav' for k in ('main','correction')]
    for name in banned:
        assert name not in files and not (reader/name).exists()
        old=site.git(ROOT,'rev-parse',mark['private']+':'+name).decode().strip()
        assert old not in history
    controls,refs=ref.sources(voice)
    pcm=[b for a,b in controls.values()]
    def match(raw):
        return sha256(raw).hexdigest() in controls, any(track in raw for track in pcm if len(track)<=len(raw))
    for a,b in controls.values():
        assert match(a)==(True,True) and match(b'before'+b+b'after')==(False,True)
    head=read(stage/'manifest.json')
    assert not head['uploaded'] and head['tag']==site.driver.prev.PREVIEW
    released={r['name']:r['path'] for r in head['release']}
    assert len(released)==29
    locations=Counter()
    signatures=Counter()
    containers=Counter()
    corpus=read(HERE/'media-lookup-20261227-materials.json')['recordings']['rows']
    placements={item['sha256']:[] for row in corpus for item in row['metadata'].values()}
    assert len(placements)==12
    def visit(raw,path):
        assert len(path)<=10 and len(raw)<LIMIT
        name=path[-1].lower()
        locations[len(path)-1]+=1
        assert match(raw)==(False,False),path
        if raw[:4] in (b'PK\x03\x04',b'PK\x05\x06') or name.endswith('.zip'):
            containers['zip']+=1
            with ZipFile(BytesIO(raw)) as z:
                for entry in z.infolist():
                    if not entry.is_dir():
                        assert entry.file_size<LIMIT
                        visit(z.read(entry),path+[entry.filename])
        elif name.endswith(('.tar','.tgz','.tar.gz')):
            containers['tar']+=1
            with tarfile.open(fileobj=BytesIO(raw),mode='r:*') as z:
                for item in z:
                    if item.isfile():
                        assert item.size<LIMIT
                        visit(z.extractfile(item).read(),path+[item.name])
        elif name.endswith('.gz') or raw[:3]==b'\x1f\x8b\x08':
            containers['gzip']+=1
            with gzip.GzipFile(fileobj=BytesIO(raw)) as f:
                visit(f.read(LIMIT),path+[Path(name).stem])
        else:
            key=sha256(raw).hexdigest()
            if key in placements:placements[key].append(path[0])
            if raw[:4]==b'RIFF' and raw[8:12]==b'WAVE':
                signatures['wave']+=1
            elif raw[:4]==b'fLaC' or name.endswith('.flac'):
                raise AssertionError('unexpected FLAC in package')
    inventory={}
    for part in ['pages','release']:
        n=size=0
        original=stage/part
        for f in sorted(original.rglob('*')):
            if not f.is_file():continue
            assert f.resolve(strict=True)==f and not f.is_symlink()
            rel=f.relative_to(original).as_posix()
            raw=f.read_bytes()
            n+=1
            size+=len(raw)
            visit(raw,[rel if part=='pages' else released[rel]])
        inventory[part]=dict(files=n,bytes=size)
    assert inventory['pages']==dict(files=head['files'],bytes=head['bytes'])
    assert inventory['release']==dict(files=29,bytes=head['releaseBytes'])
    assert all(len(v)==2 and any(name.startswith('labs/clock-asr-samples/') for name in v)
               and 'labs/speech-clock/speech-clock.zip' in v for v in placements.values())
    assert digest(stage/'manifest.json')==mark['manifest']
    result=dict(**mark,program=digest(SELF),controls=len(controls),references=refs,blocked=len(withheld),
                excludedLab114=len(banned),matches=0,played=False,depth=dict(sorted(locations.items())),
                containers=containers,inventory=inventory,headers=signatures,asrPositions=sum(map(len,placements.values())))
    write(work/'checked-audio.json',result)
    print('nested scan',inventory,locations,containers,signatures,flush=True)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    inspect(*(Path(v).resolve(strict=True) for v in sys.argv[1:]))
