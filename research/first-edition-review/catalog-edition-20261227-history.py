"""Recheck the reachable reader objects, including old archive members, without checking out their contents."""
from collections import Counter, defaultdict
from hashlib import sha256
from importlib import import_module
import json
import os
from pathlib import Path
import sys
from zipfile import BadZipFile

from part17_reader_zip import HERE, read, write, digest

project = import_module('catalog-edition-20261227-project')
audio = import_module('tool-queues-20261226-recordings')
trial, history = project.trial, project.history
scan = history.scan
SELF = Path(__file__).resolve()


def verify(work, voice):
    target,_ = project.locate(work)
    record = read(work/'projection.json')['projection']
    tip = record['source']
    assert record['strict'] and project.git(target,'rev-parse','HEAD').decode().strip()==tip
    assert not project.git(target,'remote') and not (target/'.git/objects/info/alternates').exists()
    assert not any(k in os.environ for k in ('GIT_DIR','GIT_WORK_TREE','GIT_OBJECT_DIRECTORY',
                                            'GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_COMMON_DIR'))
    os.environ.update(GIT_OPTIONAL_LOCKS='0',GIT_NO_REPLACE_OBJECTS='1',GIT_NO_LAZY_FETCH='1',
                      GIT_ALLOW_PROTOCOL='file')
    controls,refs = audio.sources(voice)
    # Track actual experimental outputs separately from excluded lecture audio.
    provenance=import_module('media-history-20261227')
    ref=read(provenance.SELF.with_suffix('.json'))
    assert ref['program']==digest(provenance.SELF) and not ref['uploaded']
    exact,lengths_of_sources,cards,cifar,waves,selected,gallery=provenance.setup()
    assert len(exact)==23 and len(waves)==62 and len(selected)==29 and len(gallery)==128
    assert set(exact)=={r['sha256'] for r in ref['comparison']}
    assert not (gallery & (cards | cifar))
    places=defaultdict(Counter)
    kinds=defaultdict(set)
    units=Counter()
    seen=defaultdict(set)
    appearances=defaultdict(list)
    def compare_source(oid,data,names,chain):
        from PIL import Image
        from io import BytesIO
        scope=('tip' if oid in latest else 'earlier')+('/member' if chain else '/file')
        if len(data) in lengths_of_sources or data[:4]==b'fLaC' or (data[:4]==b'RIFF' and data[8:12]==b'WAVE'):
            key=sha256(data).hexdigest()
            assert key not in exact and key not in waves, (oid,chain)
            if key in selected:
                places['selectedFLAC'][scope]+=1
                kinds['selectedFLAC'].add(key)
                appearances[key].append([scope,oid, list(chain)])
        def pixels(raw):
            h=sha256(raw).hexdigest()
            units[scope]+=1
            assert h not in cards and h not in cifar, (oid,chain)
            if h in gallery:
                kinds['lessonRGB'].add(h)
                places['lessonRGB'][scope]+=1
                seen[scope].add(oid)
        if data[:8]==b'\x89PNG\r\n\x1a\n':
            w,h=(int.from_bytes(data[n:n+4],'big') for n in (16,20))
            if h==32 and w and w%32==0:
                assert w<=65536
                with Image.open(BytesIO(data)) as image:
                    assert image.size==(w,32) and image.format=='PNG'
                    rgb=image.convert('RGB')
                    for x in range(0,w,32):
                        pixels(rgb.crop((x,0,x+32,32)).tobytes())
        elif len(data)==3072 and any(n.lower().endswith('.rgb') for n in names):
            pixels(data)
    old = read(HERE/'history-projection-20261226.json')['bytes']
    invalid = set(old['invalid_zip_outer_only'])
    assert len(invalid)==2 and len(controls)==16
    scan.ROOT=scan.inv.ROOT=target
    revisions = history.transitions(project.git(target,*history.RAW[:-1],tip))
    assert len(revisions)==record['commits'] and revisions[-1][0]==tip
    files = defaultdict(set)
    for _,changes in revisions:
        for path,_,_,_,h in changes:
            if h!=history.ZERO:
                files[h].add(path)
    tip_files = trial.tip_tree(target,tip)
    everything = trial.inventory(target)
    assert len(everything)==record['objects'] and trial.summary(everything.keys())==record['reachable']
    sizes = {h:n for h,(kind,n) in everything.items() if kind=='blob'}
    assert sizes.keys()==files.keys()
    active = {p:h for p,(_,h) in tip_files.items()}
    listing = dict(commits=[rev for rev,_ in revisions],blobs=sizes,active=active)
    original = scan.fixed_json(listing,scan.LAB)['files']
    redacted = scan.fixed_json(listing,history.QUERIES)['files']
    assert len(original)==2 and all(e['sha256'] in controls for e in original)
    forbidden = {(v['before']['bytes'],v['before']['sha256']) for v in redacted}
    assert len(forbidden)==6
    forbidden.update((len(raw),h) for h,(raw,_) in controls.items())
    lengths = {n for n,_ in forbidden}
    assert len(forbidden)==22
    masks = history.variants(scan.local_paths(history.source.profile()))
    deny = project.prev.source.needles(project.prev.source.contact())
    tracks = [pcm for _,pcm in controls.values()]
    minimum = min(map(len,tracks))
    samples = [(len(c),c[len(c)//3:len(c)//3+32768],c) for c in tracks]

    def match(data):
        return len(data)>=minimum and any(size<=len(data) and fragment in data and clip in data
                                           for size,fragment,clip in samples)

    def safe(data):
        return not history.matches(data,masks) and not project.prev.source.matched(data,deny)

    for h,(raw,clip) in controls.items():
        assert (len(raw),sha256(raw).hexdigest()) in forbidden and match(raw)
        assert match(b'prefix'+clip+b'after')
    assert not safe(project.prev.source.contact())
    assert all(safe(path.encode()) for paths in files.values() for path in paths)
    counts, outer_only = Counter(),set()
    media = Counter()
    extensions = Counter()
    latest = set(active.values())
    def visit(data,chain):
        nonlocal left
        key = kind if not chain else 'member'
        counts[key]+=1
        counts[key+'_bytes']+=len(data)
        if len(data) in lengths:
            assert (len(data),sha256(data).hexdigest()) not in forbidden,oid
        assert safe(data) and not match(data),oid
        if kind=='commit':
            return
        if data[:4]==b'fLaC' or data[:4] in (b'RIFF',b'RF64') and data[8:12]==b'WAVE':
            group='current' if oid in latest else 'historyOnly'
            media[group+('/inner' if chain else '/outer')+('/flac' if data[:4]==b'fLaC' else '/wav')]+=1
        names=[chain[-1]] if chain else files[oid]
        compare_source(oid,data,names,chain)
        fmt=scan.archive_type(names,data)
        if not fmt:
            return
        counts[fmt]+=1
        extensions[fmt+'/'+str(len(chain))]+=1
        assert len(chain)<7
        try:
            for name,size,body in scan.entries(fmt,data):
                left-=size
                assert len(body)==size and left>=0 and safe(name.encode()),oid
                visit(body,chain+(name,))
        except BadZipFile:
            assert oid in invalid and not chain
            outer_only.add(oid)

    for oid,kind,raw in scan.batch(work,listing):
        left=2*1024**3
        visit(raw,())
        del raw
    assert outer_only==invalid
    assert counts['commit']==record['commits'] and counts['blob']==len(files)
    assert len(latest)<=len(files) and len(active)==record['entries']
    result=dict(source=tip,private=record['private'],reachable=record['reachable'],objects=len(everything),
                program=digest(SELF),decoder=digest(Path(scan.__file__)),controls=refs,knownFiles=len(forbidden),
                completePCM=len(tracks),counts=counts,archivesByDepth=extensions,mediaHeaders=media,
                currentPaths=len(active),currentObjects=len(latest),earlierBlobs=len(files)-len(latest),
                originalMatches=0,pcmMatches=0,contactMatches=0,userDirectoryMatches=0,invalidOuterOnly=sorted(outer_only),
                remote=False,uploaded=False)
    assert kinds['selectedFLAC']==selected and kinds['lessonRGB']==gallery
    assert places['selectedFLAC']=={'tip/file':29,'tip/member':29,'earlier/member':58}
    for key, group in appearances.items():
        assert Counter(row[0] for row in group)=={'tip/file':1,'tip/member':1,'earlier/member':2}
        assert len({row[1] for row in group})==4
    # Verify whether the reader-side ZIP rewrite changed the outer identifier.
    containers={oid:sorted(files[oid]) for rows in appearances.values() for _,oid,_ in rows}
    assert all(any(name.endswith(('.flac','.zip')) for name in names) for names in containers.values())
    from io import BytesIO
    from zipfile import ZipFile
    voice_folder='docs/public/labs/generated-speech/'
    credits=project.git(target,'show',tip+':'+voice_folder+'CREDITS.txt')
    assert all(tag in credits.decode('utf8') for tag in
               ('zf_001','af_maple','Kokoro-82M-v1.1-zh','24 kHz','Apache-2.0','模型生成'))
    editions={}
    for key, names in containers.items():
        if not any(name.endswith('.zip') for name in names):
            continue
        with ZipFile(BytesIO(project.git(target,'cat-file','blob',key))) as z:
            prefix='speech-generation/'
            notice=z.read(prefix+voice_folder+'CREDITS.txt')
            assert notice==credits
            waves_in_zip=[p for p in z.namelist() if p.endswith('.flac')]
            assert len(waves_in_zip)==29 and {sha256(z.read(p)).hexdigest() for p in waves_in_zip}==selected
            intake=z.read(prefix+'labs/106-speech-generation/REAL_MODEL_INTAKE_V1.md')
            assert all(x in intake for x in (b'af_maple',b'zf_001',b'Kokoro-82M-v1.1-zh'))
            editions[key]=dict(current=key in latest,credits=sha256(notice).hexdigest(),
                               intake=sha256(intake).hexdigest(),samples=len(waves_in_zip))
    assert len(editions)==3 and sum(r['current'] for r in editions.values())==1
    result['sampleSources']=dict(against=digest(provenance.SELF.with_suffix('.json')),
        knownSources=len(exact), comparisonWAV=len(waves), knownRGB=[len(cards),len(cifar)],
        comparedTiles=units, uniqueLessonImages=len(gallery), matched=places,
        imagesByOuter={k:len(v) for k,v in seen.items()}, files=containers,
        voiceCredits=editions,byAudioDigest={k:sorted(v) for k,v in appearances.items()})
    write(work/'history-scan.json',result)
    print(counts,media,flush=True)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    project.repo.last.shell()
    verify(*(Path(arg).resolve(strict=True) for arg in sys.argv[1:]))
