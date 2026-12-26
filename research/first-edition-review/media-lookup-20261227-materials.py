"""Cross-check the public teaching material index, original recording data and distributed credits."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from importlib import import_module
import json
import sys
import wave

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
PUBLIC=ROOT/'docs/public'
ARCHIVE=ROOT/'.references/part16-audio/test-clean.tar.gz'
SOURCE='39fde525e59672dc6d1551919b1478f724438a95aa55f874b576be21967e6c23'
sys.path.insert(0,str(ROOT/'scripts'))
loader=import_module('index-media-packs')


def digest(raw):
    return sha256(raw).hexdigest()


def read(p):
    return json.loads(p.read_bytes())


def same_files(paths):
    raw=[(PUBLIC/name).read_bytes() for name in paths]
    assert raw and all(a==raw[0] for a in raw)
    return dict(paths=paths,bytes=len(raw[0]),sha256=digest(raw[0]))


def wav(raw):
    with wave.open(BytesIO(raw),'rb') as w:
        assert (w.getnchannels(),w.getsampwidth(),w.getcomptype())==(1,2,'NONE')
        count=w.getnframes()
        pcm=w.readframes(count)
        assert len(pcm)==2*count
        return dict(rate=w.getframerate(),samples=count,sha256=digest(raw),pcm_sha256=digest(pcm))


def reproduce():
    with ARCHIVE.open('rb') as f:
        assert sha256_stream(f)==SOURCE
    clock=import_module('part16-speech-samples')
    folder=PUBLIC/'labs/clock-asr-samples'
    originals=read(folder/'samples.json')
    with TemporaryDirectory(prefix='clock-recheck-') as t:
        target=Path(t)/'samples'
        clock.prepare(ARCHIVE,target)
        fresh=read(target/'samples.json')
        assert fresh['archive_sha256']==originals['archive_sha256']==SOURCE
        assert fresh.keys()==originals.keys()
        assert {k for k in fresh if fresh[k]!=originals[k]}<={'ffmpeg'}
        assert sorted(p.name for p in target.iterdir())==sorted(p.name for p in folder.iterdir())
        for p in target.iterdir():
            if p.name!='samples.json':assert p.read_bytes()==(folder/p.name).read_bytes(),p.name
    assert not Path(t).exists()
    credits=(folder/'CREDITS.txt').read_text('utf8')
    assert originals['license']=='https://creativecommons.org/licenses/by/4.0/'
    assert originals['license'] in credits
    records=[]
    for row in originals['rows']:
        label=' · '.join(row[k] for k in ('id','reader','title'))
        assert label in credits
        details={}
        for key,info in row['audio'].items():
            stats=wav((folder/info['file']).read_bytes())
            assert all(info[k]==v for k,v in stats.items())
            assert abs(info['seconds']-stats['samples']/stats['rate'])<1e-8
            details[key]=stats
        a,b,c=[details[k] for k in ('original','resampled','relabelled')]
        assert (a['rate'],b['rate'],c['rate'])==(16000,8000,8000)
        assert a['samples']==c['samples'] and b['samples']==(a['samples']+1)//2
        assert a['pcm_sha256']==c['pcm_sha256']!=b['pcm_sha256'] and a['sha256']!=c['sha256']
        records.append(dict(id=row['id'],file=row['source_member'],source=row['flac_sha256'],metadata=details))
    return dict(rows=records,archive=SOURCE,extractor=digest(Path(clock.__file__).read_bytes()),
                ffmpeg=fresh['ffmpeg'],sameMetadata=fresh==originals,released=True)


def sha256_stream(stream):
    h=sha256()
    for piece in iter(lambda:stream.read(1048576),b''):h.update(piece)
    return h.hexdigest()


def voices():
    rec=SELF.parent/'part16-voice-record/lesson.json'
    lesson=read(rec)
    folder=PUBLIC/'labs/generated-speech'
    count=Counter()
    seen=set()
    rates=set()
    for sample in lesson['samples']:
        for v in sample['variants']:
            if v['status']!='generated':
                assert v['status']=='blocked' and not v.get('file')
                continue
            name=v['file']
            assert name not in seen
            seen.add(name)
            raw=(folder/name).read_bytes()
            assert digest(raw)==v['file_sha256'] and raw.startswith(b'fLaC')
            assert raw[4]&127==0 and int.from_bytes(raw[5:8],'big')==34
            stream_info=int.from_bytes(raw[18:26],'big')
            assert stream_info>>44==lesson['sample_rate']==24000
            assert (stream_info>>41)&7==0
            assert stream_info&((1<<36)-1)==v['samples']==sum(v['chunk_samples'])
            assert abs(v['seconds']-v['samples']/24000)<1e-6
            count[sample['voice']]+=1
            rates.add(v['speed'])
    assert seen=={p.name for p in folder.glob('*.flac')}
    assert count=={'zf_001':17,'af_maple':12}
    assert all(k in (folder/'CREDITS.txt').read_text('utf8') for k in count)
    return dict(lesson=digest(rec.read_bytes()),byVoice=dict(count),speed=sorted(rates),generatedNow=False)


def notices():
    findings=[]
    for name,folder,expected in [('speech-clock','clock-asr-samples',15),('speech-generation','generated-speech',30)]:
        archive=PUBLIC/'labs'/name/(name+'.zip')
        notes={}
        base=PUBLIC/'labs'/folder
        with ZipFile(archive) as z:
            for p in base.iterdir():
                path=name+'/docs/public/labs/'+folder+'/'+p.name
                assert z.namelist().count(path)==1 and z.read(path)==p.read_bytes()
                if p.suffix in ('.json','.txt'):notes[p.name]=digest(p.read_bytes())
        assert len(list(base.iterdir()))==expected
        findings.append(dict(archive=name,files=expected,notes=notes))
    return findings


def main():
    index,summary=loader.index()
    assert index==read(loader.DEST)
    pairs=[same_files(['images/resolution/P1.png','labs/114-evidence/page-01.png'])]
    for names in [('alias_3k_8k','alias_5k_8k'),('mono_mean','silence')]:
        pairs.append(same_files(['labs/104-audio/'+f+'.wav' for f in names]))
    output=dict(script=digest(SELF.read_bytes()),generator=digest(Path(loader.__file__).read_bytes()),
                mapping=digest(loader.DEST.read_bytes()),summary=summary,examples=pairs,
                recordings=reproduce(),synthetic=voices(),notices=notices())
    dest=SELF.with_suffix('.json')
    if dest.exists():assert read(dest)==output
    else:dest.write_bytes((json.dumps(output,ensure_ascii=False,indent=2)+'\n').encode())
    print(summary,output['synthetic'],flush=True)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    main()
