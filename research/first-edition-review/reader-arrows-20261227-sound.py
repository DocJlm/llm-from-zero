"""Classify shipped audio by location, payload and matching source entries, without playback."""
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
from importlib import import_module
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import wave
from zipfile import ZipFile

from part17_reader_zip import HERE, digest, read, write

driver=import_module('reader-arrows-20261227-reader')
SELF=Path(__file__).resolve()
prior=HERE/'media-lookup-20261227-materials.json'
FORMATS={'.wav','.flac','.mp3','.m4a','.aac','.aif','.aiff','.opus','.ogg','.mp4','.webm','.mkv','.mov'}


def sha(data):
    return sha256(data).hexdigest()


def walk(name,raw,chain,containers):
    """Descend into PK containers by signature and into tar/gzip by name and header."""
    path=chain+[name]
    assert len(path)<=10 and len(raw)<256*1024**2
    ext=Path(name).suffix.lower()
    if raw.startswith((b'PK\x03\x04',b'PK\x05\x06')) or ext=='.zip':
        containers['pk']+=1
        with ZipFile(BytesIO(raw)) as z:
            for info in z.infolist():
                if not info.is_dir():
                    assert info.file_size<256*1024**2
                    yield from walk(info.filename,z.read(info),path,containers)
    elif name.lower().endswith(('.tar','.tar.gz','.tgz')):
        containers['tar']+=1
        with tarfile.open(fileobj=BytesIO(raw),mode='r:*') as tar:
            for item in tar:
                if item.isfile():
                    assert item.size<256*1024**2
                    yield from walk(item.name,tar.extractfile(item).read(),path,containers)
    elif ext=='.gz' or raw.startswith(b'\x1f\x8b\x08'):
        with gzip.GzipFile(fileobj=BytesIO(raw),mode='rb') as f:
            payload=f.read(256*1024**2)
        containers['gz']+=1
        yield from walk(Path(name).stem,payload,path,containers)
    else:
        typ=None
        if raw[:4] in (b'RIFF',b'RF64',b'RIFX') and raw[8:12]==b'WAVE':
            typ='.wav'
        elif raw[:4]==b'fLaC':
            typ='.flac'
        elif raw[:4]==b'\x1aE\xdf\xa3':
            typ='.mkv'
        elif raw[4:8]==b'ftyp':
            typ='.mp4'
        elif raw[:4]==b'OggS':
            typ='.ogg'
        if typ or ext in FORMATS or Path(name).name in {'samples.json','CREDITS.txt','SOURCE-LICENSE.txt'}:
            yield (path,ext,typ,raw)



def verify_beats(z,folder):
    """Audit the archive in memory. G reads a video, each of seven E tasks reads the original audio."""
    prefix=folder+'data-v1/'
    manifest=json.loads(z.read(prefix+'manifest.json'))
    files=manifest['files']
    for name,meta in files.items():
        raw=z.read(prefix+name)
        assert len(raw)==meta['bytes'] and sha(raw)==meta['sha256'],name
    def data(key):
        return json.loads(z.read(prefix+key))
    def records(key):
        return [json.loads(line) for line in z.read(prefix+key).splitlines()]
    plan=data('plan.json')
    assert files['plan.json']['sha256']==manifest['plan_sha256']
    contract=data('data-contract.json')
    rules=contract['audio']
    worlds=records('worlds.jsonl')
    tasks=records('tasks.jsonl')
    split=data('split.json')
    assert len(worlds)==manifest['world_count']==contract['expected_worlds']==768
    assert len(tasks)==manifest['task_count']==contract['expected_requests']==6144
    templates=plan['split_templates']
    assert sorted(t for group in templates.values() for t in group)==list(range(32))
    counts=Counter()
    ids=defaultdict(list)
    by_task=defaultdict(list)
    originals=set()
    for i,row in enumerate(worlds):
        assert row['world_id']==i and row['template_id'] in templates[row['split']]
        assert row['video_event_frames']==plan['templates'][row['template_id']]
        name=row['source_audio']
        assert files[name]['role']=='source_audio'
        originals.add(files[name]['sha256'])
        ids[row['split']].append(i)
        with wave.open(BytesIO(z.read(prefix+name)),'rb') as w:
            assert [w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getnframes()]==[
                rules[k] for k in ('channels','sample_width','sample_rate','samples')]
        for offset in range(8):
            key=8*i+offset
            job=tasks[key]
            assert [job['world_id'],job['task_id'],job['variant'],job['split']]==[i,key,offset,row['split']]
            if offset==0:
                assert job['family']=='G' and job['input_audio'] is None and job['input_video']==row['video']
                assert job['target_control']==row['source_control']
            else:
                assert job['family']=='E' and job['input_audio']==name and job['input_video'] is None
                assert files[job['target_control']]['role']=='target_control'
            by_task[row['split']].append(key)
            counts[job['family']]+=1
    assert len(originals)==768 and counts=={'G':768,'E':5376}
    assert {k:sorted(v) for k,v in ids.items()}==split['world_ids']
    assert {k:sorted(v) for k,v in by_task.items()}==split['task_ids']
    rest=Counter()
    for name in z.namelist():
        if not name.lower().endswith('.wav') or name.startswith(prefix):
            continue
        data=z.read(name)
        if sha(data) in originals:
            rest['equalToSource']+=1
        elif data[:4]==b'RIFF' and data[8:12]==b'WAVE':
            rest['otherWAV']+=1
        else:
            rest['damagedControl']+=1
    assert rest==dict(equalToSource=32,otherWAV=898,damagedControl=7)
    return dict(manifest=sha(z.read(prefix+'manifest.json')),checkedEntries=len(files),rules=rules,
                worldCounts={k:len(v) for k,v in ids.items()},templates={k:len(v) for k,v in templates.items()},
                requests=counts,originals=len(originals),otherLocations=rest)


def controls_in_pack(site, manifest, exceptions):
    base='labs/153-beat-preservation/beat-preservation-workflow-v2.zip'
    moved={row['path']:site/'release'/row['name'] for row in manifest['release']}
    folder='153-beat-preservation/'
    tests={
        'protocol-check-v1/fixtures/rehashed-invalid-WAV/inputs/source/w0456.wav':
            ('check-protocol.py',54,b'bad wav'),
        'reference-v1/corrupt-WAV/audio.wav':('reference.py',34,b'not a WAV')}
    for v in (1,2):
        tests[f'recovery-v1/evaluation-check-v{v}/corrupt-one-WAV/E/r003649/audio.wav']=(
            'check-evaluation.py',26,b'corrupt real WAV')
    state='recovery-v1/generation-state-check-v1/'
    tests[state+'changed-completed-WAV/r003648/audio.wav']=('check-generation-state.py',71,b'changed actual artifact')
    for case in ('changed-unrequested-source-WAV','resigned-source-WAV'):
        tests[state+case+'/inputs/source/w0720.wav']=('check-generation-state.py',76,b'changed source media')
    positions={base+'!'+folder+'results/'+k for k in tests}
    assert positions=={r['path'] for r in exceptions if r['type'] is None}
    assert len(positions)==7
    verified={}
    with ZipFile(moved.get(base,site/'pages'/base)) as z:
        beats=verify_beats(z,folder)
        for path,(program,line,expected) in tests.items():
            original=z.read(folder+program)
            assert z.read(folder+'results/'+path)==expected and repr(expected).encode() in original.splitlines()[line-1]
            verified[path]=dict(program=program,sha256=sha(original),line=line)
    return verified,beats


def check(work,voice):
    site,record,receipt=driver.locate(work)
    reader,_=driver.build.locate(work)
    manifest=read(site/'manifest.json')
    mapping={row['name']:row['path'] for row in manifest['release']}
    assert len(mapping)==29
    controls,_=driver.saved.audio.sources(voice)
    control_pcm={sha(data) for _,data in controls.values()}
    material=read(prior)
    sample=reader/'research/first-edition-review/part16-voice-record/lesson.json'
    assert digest(sample)==material['synthetic']['lesson']
    speech={t['file_sha256']:row['voice'] for row in read(sample)['samples'] for t in row['variants']
            if t.get('file') and t.get('status')=='generated'}
    assert Counter(speech.values())==material['synthetic']['byVoice']
    corpus={v['sha256']:v for row in material['recordings']['rows'] for v in row['metadata'].values()}
    assert len(corpus)==12 and len(speech)==29 and not speech.keys() & corpus.keys()
    notes={h:(row['archive'],name) for row in material['notices'] for name,h in row['notes'].items()}
    found=defaultdict(list)
    containers,by_code,errors=Counter(),Counter(),[]
    video={}
    sequence=sha256()
    location=defaultdict(Counter)
    files=defaultdict(set)
    counts=Counter()
    copies=defaultdict(list)
    outside=[]
    for part in ('pages','release'):
        base=site/part
        total=size=0
        for f in sorted(base.rglob('*')):
            if not f.is_file():
                continue
            name=f.relative_to(base).as_posix()
            archive=mapping[name] if part=='release' else name
            raw=f.read_bytes()
            size+=len(raw)
            total+=1
            for chain,ext,signature,blob in walk(archive,raw,[],containers):
                ident=sha(blob)
                if ident in notes:
                    found[ident].append('!'.join(chain))
                if not signature and ext not in FORMATS:
                    continue
                if not signature or signature!=ext:
                    outside.append(dict(path='!'.join(chain),sha256=ident,bytes=len(blob),type=signature))
                signature=signature or 'unrecognized'
                origin=archive if len(chain)>1 else '/'.join(name.split('/')[:-1])+'/'
                assert ident not in controls
                if signature=='.wav':
                    try:
                        with wave.open(BytesIO(blob),'rb') as wav:
                            payload=wav.readframes(wav.getnframes())
                            assert len(payload)==wav.getnframes()*wav.getnchannels()*wav.getsampwidth()
                            assert sha(payload) not in control_pcm
                            if ident in corpus:
                                assert sha(payload)==corpus[ident]['pcm_sha256']
                                assert wav.getframerate()==corpus[ident]['rate']
                    except (wave.Error,EOFError,AssertionError) as problem:
                        errors.append(dict(path='!'.join(chain),sha256=ident,reason=type(problem).__name__))
                if signature in ('.mp4','.mkv') and ident not in video:
                    result=subprocess.run(['ffprobe','-v','error','-protocol_whitelist','pipe','-show_entries',
                        'stream=codec_name,codec_type,width,height','-of','json','-i','pipe:0'],input=blob,
                        capture_output=True,check=True,timeout=40)
                    video[ident]=json.loads(result.stdout)['streams']
                category='text-to-speech' if ident in speech else 'test-clean' if ident in corpus else signature
                if ident in speech or ident in corpus:
                    copies[ident].append(origin)
                counts[signature]+=1
                by_code[ext]+=1
                location[origin][category]+=1
                files[origin].add(ident)
                sequence.update(json.dumps([chain,len(blob),signature,ident],ensure_ascii=False).encode()+b'\n')
        assert total==receipt['trees'][part]['files'] and size==receipt['trees'][part]['bytes']
    assert len(copies)==41 and all(len(v)==2 for v in copies.values())
    for h, origins in copies.items():
        pair=['labs/generated-speech/','labs/speech-generation/speech-generation.zip'] if h in speech else [
              'labs/clock-asr-samples/','labs/speech-clock/speech-clock.zip']
        assert sorted(origins)==sorted(pair),origins
    assert notes.keys()==found.keys() and all(len(v)==2 for v in found.values())
    for h, (archive,filename) in notes.items():
        assert any('/'+archive+'.zip!' in p for p in found[h]) and all(p.endswith('/'+filename) for p in found[h])
    assert not errors,errors[:3]
    invalid,beats=controls_in_pack(site,manifest,outside)
    assert counts['unrecognized']==7 and len(video)==4
    assert not any(e['type'] and e['type']!='.wav' for e in outside)
    assert all(len(streams)>0 and all(s['codec_type']=='video' for s in streams) for streams in video.values())
    groups={k:dict(counts=v,distinct=len(files[k])) for k,v in sorted(location.items())}
    report=dict(source=record['source'],manifest=record['manifest'],program=digest(SELF),prior=digest(prior),
                containers=containers,byExtension=by_code,bySignature=counts,groups=groups,exceptions=outside,
                negativeTests=invalid,beats=beats,wavErrors=errors,controls=len(controls),recordings=len(corpus),speech=len(speech),notes=found,
                video=video,sequence=sequence.hexdigest(),played=False,uploaded=False)
    write(work/'sound.json',report)
    print(containers,by_code,counts,len(outside),list(groups),flush=True)


if __name__=='__main__':
    if not __debug__: raise RuntimeError('Enable assertions')
    check(*(Path(s).resolve(strict=True) for s in sys.argv[1:]))
