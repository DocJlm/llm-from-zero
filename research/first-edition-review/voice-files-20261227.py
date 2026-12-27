"""Compare the saved, full Lab106 run with the reader files, three author ZIPs and two earlier demos."""
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from struct import iter_unpack
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import subprocess
import sys
import wave
from part17_reader_zip import ROOT, HERE, digest, read, write

PIN = '5602573ac67d9ae6fe1594c8922991a474a3fbb5'
SELF = Path(__file__).resolve()
RECORD = HERE/'part16-voice-record'
COURSE = 'docs/zh-cn/course/16-multimodal/speech-generation-dialogue.md'
SOUNDS = 'docs/public/labs/generated-speech'
ARCHIVE = 'docs/public/labs/speech-generation/speech-generation.zip'
FULL = ROOT/'.references/part16-voice/full/waves'
DEMO = ['.references/part16-voice/probe-v3', '.references/part16-voice-review/isolated-demo']


def git(*args):
    return subprocess.check_output(['git',*args],cwd=ROOT)


def checked_pcm(h):
    block = (FULL/(h+'.wav')).read_bytes()
    assert sha256(block).hexdigest() == h
    with wave.open(BytesIO(block)) as src:
        assert (src.getnchannels(),src.getsampwidth(),src.getframerate(),src.getcomptype()) == (1,2,24000,'NONE')
        samples = src.getnframes()
        pcm = src.readframes(samples)
    assert len(block) == 44+2*samples and block[44:] == pcm
    return pcm


def decode(path):
    return subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(path),
                                    '-f','s16le','-acodec','pcm_s16le','pipe:1'])


def files():
    source = read(RECORD/'trials.json')
    rows = {r['id']:r for r in source['trials']}
    assert list(rows) == source['plan']['ids'] and len(rows) == len(source['trials']) == 204
    groups = defaultdict(list)
    blocked = []
    for row in rows.values():
        if row['status'] == 'blocked':
            assert row['material']=='T10' and not row['chunks'] and 'wav_sha256' not in row
            blocked.append(row['id'])
        else:
            assert row['status']=='generated' and row['wave_saved']
            groups[row['wav_sha256']].append(row['id'])
    assert len(blocked)==9 and len(groups)==62
    assert {p.stem for p in FULL.glob('*.wav')} == set(groups)
    for h,runs in groups.items():
        pcm = checked_pcm(h)
        for request in runs:
            row = rows[request]
            assert row['samples']*2 == len(pcm) and row['pcm_sha256'] == sha256(pcm).hexdigest()
            assert row['seconds'] == row['samples']/24000 and row['seed']==1610
            assert row['samples'] == sum(c['samples'] for c in row['chunks'])
    assert len({r['pcm_sha256'] for r in rows.values() if r['status']=='generated'}) == len(groups)
    lesson = read(RECORD/'lesson.json')
    assert lesson['sample_rate']==24000
    selected = {}
    for item in lesson['samples']:
        for v in item['variants']:
            r = rows[v['id']]
            assert r['material'] == item['id'] and r['speed']==v['speed'] and r['status']==v['status']
            if r['status']=='blocked':
                assert not v.get('file')
                continue
            assert v['file'] == r['id']+'.flac' and item['voice']==r['voice']
            path = ROOT/SOUNDS/v['file']
            assert path.stat().st_size < 8*1024*1024 and digest(path)==v['file_sha256']
            assert decode(path)==checked_pcm(r['wav_sha256'])
            selected[v['file']]=dict(flac=v['file_sha256'],pcm=r['pcm_sha256'],wav=r['wav_sha256'],
                                      runs=groups[r['wav_sha256']],voice=r['voice'])
    assert {p.name for p in (ROOT/SOUNDS).glob('*.flac')}==set(selected)
    assert len(selected)==len({s['wav'] for s in selected.values()})==29
    counts = Counter(len(group) for group in groups.values())
    assert counts=={1:1,3:54,4:5,6:2}
    assert sum(len(s['runs']) for s in selected.values())==94
    return rows,dict(blocked=blocked,complete=204-len(blocked),wav=len(groups),
                     totalWavBytes=sum((FULL/(h+'.wav')).stat().st_size for h in groups),
                     maximum=max((FULL/(h+'.wav')).stat().st_size for h in groups),
                     requestsPerFile=dict(sorted(counts.items())),selected=selected,
                     voices=dict(Counter(s['voice'] for s in selected.values())))


def difference(rows):
    a,b = [rows[k] for k in ('D02-0002','D02-0015')]
    assert a['condition']['phase']=='cold_process' and b['condition']['phase']=='warm'
    for r in (a,b):
        assert r['material']=='E01' and r['condition']['threads']==1 and r['samples']==90000 and r['speed']==1.0
    left,right = (iter_unpack('<h',checked_pcm(x['wav_sha256'])) for x in (a,b))
    pairs = [(i,u,v) for i,((u,),(v,)) in enumerate(zip(left,right,strict=True)) if u!=v]
    assert len(pairs)==197 and pairs[0]==(7288,810,811) and all(abs(u-v)==1 for _,u,v in pairs)
    return dict(cold=a['id'],warm=b['id'],points=a['samples'],changed=len(pairs),
                firstZeroBased=pairs[0],largestAbsolute=1)


def probes(rows):
    expected = {r['id']:r for r in read(RECORD/'demo.json')['conditions']}
    result = []
    for relative in DEMO:
        old = ROOT/relative
        assert {p.stem for p in old.glob('D03-????.json')} == expected.keys()
        hashes = set()
        for request,first in expected.items():
            row = read(old/(request+'.json'))
            for key in ('material','speed','voice','status','wav_sha256','pcm_sha256','samples'):
                assert row.get(key)==first.get(key)==rows[request].get(key)
            if row['status']=='generated':
                h = row['wav_sha256']
                assert digest(old/'waves'/(h+'.wav'))==h
                hashes.add(h)
        assert len(hashes)==6 and {p.stem for p in (old/'waves').glob('*.wav')} == hashes
        result.append(dict(saved=relative,requests=list(expected),matched=sorted(hashes)))
    return result

def history(rows,selected):
    def versions(path):
        return git('log','--format=%H',PIN,'--',path).decode().split()
    direct, = versions(SOUNDS)
    target = {f:x['flac'] for f,x in selected.items()}
    names = git('ls-tree','-r','--name-only',direct,'--',SOUNDS).decode().splitlines()
    assert {Path(name).name:sha256(git('show',direct+':'+name)).hexdigest()
            for name in names if name.endswith('.flac')} == target
    snippet = git('show',PIN+':'+COURSE).decode().split('{#wave-requests}',1)[1].split('```python\n',1)[1].split('```',1)[0]
    times = {r:round(rows[r]['pcm_ready_seconds'],3) for r in selected['D03-0011.flac']['runs']}
    assert len(times)==6 and min(times.values())==3.193 and max(times.values())==3.32
    versions_checked = []
    for pin in versions(ARCHIVE):
        raw = git('show',pin+':'+ARCHIVE)
        with ZipFile(BytesIO(raw)) as z:
            paths = [n for n in z.namelist() if n.lower().endswith('.flac')]
            assert len(paths)==29 and set(paths)=={'speech-generation/'+SOUNDS+'/'+f for f in target}
            assert {Path(name).name:sha256(z.read(name)).hexdigest() for name in paths}==target
            for path in [RECORD/'trials.json',RECORD/'lesson.json',ROOT/SOUNDS/'CREDITS.txt']:
                member = path.relative_to(ROOT).as_posix()
                assert z.read('speech-generation/'+member)==path.read_bytes(),member
            with TemporaryDirectory() as tmp:
                member = (RECORD/'trials.json').relative_to(ROOT)
                dest = Path(tmp)/member
                dest.parent.mkdir(parents=True)
                dest.write_bytes(z.read('speech-generation/'+member.as_posix()))
                (Path(tmp)/'find_runs.py').write_text(snippet,encoding='utf8')
                out = subprocess.check_output([sys.executable,'-B','-I','find_runs.py'],cwd=tmp).decode().splitlines()
                assert out == ['204 195 62']+[f'{key} {v}' for key,v in times.items()]
            versions_checked.append(dict(source=pin,sha256=sha256(raw).hexdigest(),size=len(raw),flac=len(paths)))
    assert len(versions_checked)==3
    return dict(directCommit=direct,archives=versions_checked,snippet=sha256(snippet.encode()).hexdigest(),
                output=out,executions=len(versions_checked))


def main():
    rows,report = files()
    report.update(source=PIN,script=digest(SELF),trials=digest(RECORD/'trials.json'),
                  lesson=digest(RECORD/'lesson.json'),credits=digest(ROOT/SOUNDS/'CREDITS.txt'),
                  ffmpeg=subprocess.check_output(['ffmpeg','-version']).decode('utf8').splitlines()[0].split()[2],
                  savedDemos=probes(rows),E01=difference(rows),versions=history(rows,report['selected']))
    write(SELF.with_suffix('.json'),report)
    print(report['voices'],report['totalWavBytes'],report['E01'],report['versions']['output'])


if __name__=='__main__':
    if not __debug__: raise RuntimeError('Enable assertions')
    main()
