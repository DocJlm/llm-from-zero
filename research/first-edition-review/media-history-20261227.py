"""Inventory a fixed author history as streams. Never extract a ZIP or evaluate a model or a pickle."""
from collections import Counter,defaultdict
from hashlib import sha256
from importlib import import_module
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import BadZipFile
import json
import os
import sys
from PIL import Image

from part17_reader_zip import HERE,ROOT,read,digest

SELF=Path(__file__).resolve()
REV='104a5b8d307168551a438c54386fe2dfca67bb43'
scan=import_module('publication-content-20261214')
card=import_module('cifar-card-20261227')
prior=import_module('diffusion-pixels-20261227-cifar')
REFERENCE=ROOT/'.references/part16-c-native/reader-assets/cifar-10-binary.tar.gz'
VOICE=ROOT/'research/manifests/part16-kokoro-fixed.json'
VOC=HERE/'voice-files-20261227.json'
TRIALS=HERE/'part16-voice-record/trials.json'
CANDIDATE=HERE/'branches-edition-20261227.json'


def sha(data):return sha256(data).hexdigest()


def setup():
    info=read(card.SELF.with_suffix('.json'))
    assert info['program']==digest(card.SELF)
    assert info['refs']==dict(manifest=digest(card.META),experiment=digest(card.APPROVED),execution=digest(card.NATIVE))
    exact=defaultdict(list)
    sizes=set()
    def track(label,items):
        for name,item in items.items():
            assert len(item['sha256'])==64 and item['bytes']>0
            sizes.add(item['bytes'])
            exact[item['sha256']].append(label+'/'+name)
    track('card',info['samples'])
    track('modelSource',info['texts'])
    track('modelWeights',info['weightsMetadataOnly'])
    track('otherLab108',{x['file']:x for x in read(card.APPROVED) if not x['file'].startswith('model/')})
    track('lab106',{x['name']:x for x in read(VOICE)['files']})
    known,splits=prior.known(REFERENCE)
    assert sum(splits.values())==60000 and len(known)==read(HERE/'diffusion-pixels-20261227-cifar.json')['uniqueReferenceRGB']
    samples={v['rgb'] for v in info['samples'].values()}
    voices=read(VOC)
    assert voices['trials']==digest(TRIALS)
    raw={r['wav_sha256'] for r in read(TRIALS)['trials'] if r.get('wav_sha256')}
    selected={r['flac'] for r in voices['selected'].values()}
    assert len(raw)==62 and len(selected)==29
    gallery=read(card.C/'lesson.json')['routes']
    public={e['pixel_sha256'] for v in gallery.values() for row in v for e in row['frames'].values()}
    assert sum(len(row['frames']) for v in gallery.values() for row in v)==156
    return exact,sizes,samples,known,raw,selected,public


def collect(work):
    inv=scan.inv
    inv.REV=REV
    assert inv.git('rev-parse','--is-shallow-repository').strip()==b'false'
    assert inv.git('rev-parse',REV+'^{commit}').decode().strip()==REV
    assert not any(k in os.environ for k in ('GIT_OBJECT_DIRECTORY','GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_DIR','GIT_WORK_TREE'))
    os.environ.update(GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',GIT_NO_REPLACE_OBJECTS='1',GIT_ALLOW_PROTOCOL='file')
    active,seen,modes=inv.paths()
    print('tree',len(active),len(seen),flush=True)
    paths=defaultdict(set)
    for name,oids in seen.items():
        for oid in oids:paths[oid].add(name)
    latest=set(active.values())
    blobs,stats=inv.sizes()
    assert blobs.keys()==paths.keys() and latest<=blobs.keys()
    assert '100644' in modes and max(blobs.values())<=128*1024**2
    print('objects',stats['objects'],sum(blobs.values()),flush=True)
    exact,sizes,samples,known,raw,selected,public=setup()
    print('references',len(exact),len(known),len(public),flush=True)
    invalid=set(read(CANDIDATE)['historyScan']['invalidOuterOnly'])
    assert len(invalid)==2
    total=Counter()
    broken=set()
    tracked=defaultdict(Counter)
    locations=defaultdict(set)
    filehits=defaultdict(set)
    methods=Counter()
    png=Counter()
    digests=defaultdict(set)
    examples=Counter()
    stream=sha256()
    def matched(tag,h,locus):
        tracked[tag][locus]+=1
        locations[tag].add(oid)
        filehits[tag].add(h)
    def pixels(rgb,locus):
        h=sha(rgb)
        methods[locus]+=1
        digests[locus].add(h)
        if h in known:matched('datasetRGB',h,locus)
        if h in samples:matched('cardRGB',h,locus)
        if h in public:matched('lessonRGB',h,locus)
    def visit(data,chain):
        nonlocal remaining
        locus=('tip' if oid in latest else 'earlier')+('/member' if chain else '/file')
        names=paths[oid] if not chain else [chain[-1]]
        total[locus]+=1
        total[locus+'/bytes']+=len(data)
        sig=data[:4]
        if len(data) in sizes or sig==b'fLaC' or (sig==b'RIFF' and data[8:12]==b'WAVE'):
            key=sha(data)
            for tag in exact.get(key,[]):matched(tag,key,locus)
            if key in selected:matched('selectedFLAC',key,locus)
            if key in raw:matched('originalWAV',key,locus)
        if data[:8]==b'\x89PNG\r\n\x1a\n':
            png[locus+'/png']+=1
            w=int.from_bytes(data[16:20],'big')
            h=int.from_bytes(data[20:24],'big')
            if h==32 and w and w%32==0:
                assert w<=65536
                with Image.open(BytesIO(data)) as im:
                    assert im.format=='PNG' and im.size==(w,h)
                    rgb=im.convert('RGB')
                    for x in range(0,w,32):pixels(rgb.crop((x,0,x+32,32)).tobytes(),locus)
                png[locus+('/sheet' if w>32 else '/single')]+=1
        elif len(data)==3072 and any(n.lower().endswith('.rgb') for n in names):
            pixels(data,locus)
            png[locus+'/packedRGB']+=1
        fmt=scan.archive_type(names,data)
        if not fmt:return
        examples[fmt+'/'+str(len(chain))]+=1
        assert len(chain)<7
        try:
            for n,s,body in scan.entries(fmt,data):
                remaining-=s
                assert len(body)==s and remaining>=0
                visit(body,chain+(n,))
        except BadZipFile:
            assert not chain and oid in invalid
            broken.add(oid)
    for oid,kind,data in scan.batch(work,dict(blobs=blobs,commits=[])):
        assert kind=='blob'
        stream.update(f'{oid} {len(data)}\n'.encode())
        remaining=2*1024**3
        visit(data,())
        del data
    assert broken==invalid
    assert total['tip/file']==len(latest) and total['earlier/file']==len(blobs)-len(latest)
    assert total['tip/file/bytes']+total['earlier/file/bytes']==sum(blobs.values())
    assert filehits['selectedFLAC']==selected and filehits['lessonRGB']==public
    for name in sorted(tracked):
        print(name,dict(tracked[name]),len(locations[name]),len(filehits[name]),flush=True)
    return dict(program=digest(SELF),author=REV,decoder=digest(Path(scan.__file__)),inventory=digest(Path(inv.__file__)),
                refs=dict(card=digest(card.SELF.with_suffix('.json')),cifarReader=digest(prior.SELF),
                          voiceEntries=digest(VOC),voiceInputs=digest(VOICE),audioTrials=digest(TRIALS),
                          candidate=digest(CANDIDATE),lesson=digest(card.C/'lesson.json')),
                comparison=[dict(item=k,sha256=h) for h,names in sorted(exact.items()) for k in names],
                objects=stats['objects'],activePaths=len(active),allPaths=len(seen),order=stream.hexdigest(),
                counts=total,archives=examples,invalidOuterOnly=sorted(broken),png=png,tiles=methods,
                distinctTiles=len(set().union(*digests.values())),knownCifar=len(known),knownSamples=len(samples),
                lessonRGB=len(public),samplesAlsoInDataset=len(known&samples),lessonAlsoInSamples=len(samples&public),
                lessonAlsoInDataset=len(public&known),locations={k:dict(matched=tracked[k],outer=sorted(locations[k]),
                    content=sorted(filehits[k])) for k in sorted(tracked)},uploaded=False)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Use assertions')
    with TemporaryDirectory() as tmp:record=collect(Path(tmp))
    assert not Path(tmp).exists()
    record['temporaryRemoved']=True
    dest=SELF.with_suffix('.json')
    if dest.exists():assert read(dest)==record
    else:
        with dest.open('x',encoding='utf8') as f:
            json.dump(record,f,sort_keys=True,indent=2)
            f.write('\n')
