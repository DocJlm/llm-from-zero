"""Inspect authored motion, synchronization and the local SVG application icon inside four packages."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import json
import subprocess
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image

SELF = Path(__file__).resolve()
ROOT = SELF.parents[2]
WEB = ROOT / 'docs/public'
TABLE = WEB / 'labs/archive-checksums.txt'
HASHES = {k: h for h,k in [line.split('  ', 1) for line in TABLE.read_text('utf8').splitlines()]}
VIDEO = 'labs/video-time-evidence/video-time-evidence.zip'
BOAT = 'labs/152-turning-boat/turning-boat-complete-cpu-v1.zip'
APP = 'labs/114-evidence/llm-evidence-assistant-0.1.0.dev2-local.zip'
GRAPH = 'labs/133-index-pool/indexpool-v1.zip'


def digest(raw):
    return sha256(raw).hexdigest()


def package(key):
    data = (WEB/key).read_bytes()
    assert digest(data) == HASHES[key]
    return ZipFile(BytesIO(data))


def boats(z):
    base = '152-turning-boat/data-v1/'
    targets = {}
    for split in ['train','val','test']:
        for line in z.read(base+'private/targets-'+split+'.jsonl').splitlines():
            r = json.loads(line)
            assert r['id'] not in targets
            targets[r['id']] = (r, split)
    assert len(targets) == 2048
    info = json.loads(z.read(base+'visuals/index.json'))
    clips = {}
    for example in info['examples']:
        row, split = targets[example['id']]
        assert row['turn_frame'] == example['turn_frame']
        key = base + example['gif']
        raw = z.read(key)
        assert raw == (ROOT/'labs'/key).read_bytes()
        with Image.open(BytesIO(raw)) as film:
            assert film.format == 'GIF' and film.size == (192,192) and film.n_frames == 13
            assert len(row['target_frames']) == len(row['target_sha256']) == 13
            for i, (name, sha) in enumerate(zip(row['target_frames'],row['target_sha256'],strict=True)):
                film.seek(i)
                assert film.info['duration'] == 100
                data = z.read(base+name)
                assert digest(data) == sha
                with Image.open(BytesIO(data)) as frame:
                    assert frame.size == (32,32)
                    target = np.repeat(np.repeat(np.asarray(frame.convert('RGB')),6,axis=0),6,axis=1)
                assert np.array_equal(target, np.asarray(film.convert('RGB')))
        clips[key] = dict(sha256=digest(raw), split=split, frames=13, durationMs=1300, turn=row['turn_frame'])
    assert len(clips)==8 and set(clips)=={k for k in z.namelist() if k.endswith('.gif')}
    return clips


def run(args):
    return subprocess.check_output(args, stdin=subprocess.DEVNULL)


def frames(source, raw, audio=False):
    opts = ['-map','0:a:0','-f','s16le','-c:a','pcm_s16le'] if audio else [
            '-map','0:v:0','-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo']
    result=run(['ffmpeg','-v','error','-nostdin','-i',source,*opts,'pipe:1'])
    assert raw==result
    return result


def videos(z):
    prefix = 'video-time-evidence/'
    preview = 'docs/public/labs/video-selection/B01-preview.mp4'
    assert z.read(prefix+preview)==(ROOT/preview).read_bytes()
    clips = [n for n in z.namelist() if n.endswith(('.mkv','.mp4','.nut')) and n!=prefix+preview]
    assert len(clips)==6
    facts = {}
    for key in clips:
        path = ROOT/key.removeprefix(prefix)
        raw = z.read(key)
        assert raw==path.read_bytes()
        check = json.loads(z.read(key.rsplit('.',1)[0]+'-check.json'))
        assert check['passed'] and check['id']==path.stem
        orig = check['observations']
        info=json.loads(run(['ffprobe','-v','error','-show_streams','-show_frames','-show_entries',
                             'stream=index,codec_name,codec_type,time_base,sample_rate,channels:frame=pts,stream_index,nb_samples',
                             '-of','json',path]))
        streams={r['codec_type']:r for r in info['streams']}
        assert len(streams)==len(info['streams'])
        def timing(kind):
            stream=streams[kind]
            base=Fraction(stream['time_base'])
            return [(int(r['pts'])*base, r.get('nb_samples')) for r in info['frames'] if r['stream_index']==stream['index']]
        pts=[t for t,n in timing('video')]
        assert [str(t) for t in pts]==orig['video_times']
        pixels=frames(path,z.read(prefix+orig['decoded_raw']['path']))
        assert digest(pixels)==orig['decoded_raw']['sha256']
        rgb=np.frombuffer(pixels,np.uint8).reshape(len(pts),64,96,3)
        lit=[i for i,frame in enumerate(rgb) if int(frame[14,48,1])>128]
        assert lit==orig['lamp_frame_indices'] and len(lit)==1
        lamp=pts[lit[0]]
        item=dict(container=digest(raw),frames=len(pts),decodedRGB=digest(pixels),
                  codec=streams['video']['codec_name'],first=str(pts[0]),lamp=str(lamp))
        if 'audio' in streams:
            assert streams['audio']['codec_name']=='pcm_s16le' and streams['audio']['channels']==1
            rate=int(streams['audio']['sample_rate'])
            assert rate==48000
            audio=frames(path,z.read(prefix+orig['decoded_pcm']['path']),audio=True)
            assert digest(audio)==orig['decoded_pcm']['sha256']
            audio_pts=timing('audio')
            offset=0
            first=audio_pts[0][0]
            for t,n in audio_pts:
                assert t==first+Fraction(offset,rate)
                offset+=int(n)
            assert len(audio)==2*offset
            nonzero=np.flatnonzero(np.frombuffer(audio,'<i2'))
            start=int(nonzero[0])
            end=int(nonzero[-1])+1
            delta=first+Fraction(start,rate)-lamp
            assert [start,end]==orig['alignment']['signal_sample_interval']
            assert str(delta)==orig['alignment']['signal_minus_lamp']
            item.update(pcm=digest(audio),audioFirst=str(first),interval=[start,end],offset=str(delta))
        facts[path.stem]=item
    a,b=facts['B04'],facts['B05']
    assert a['pcm']==b['pcm'] and a['decodedRGB']==b['decodedRGB'] and a['container']!=b['container']
    assert (a['offset'],b['offset'])==('0','1/20')
    return facts


def icons():
    with package(APP) as app:
        wheels=sorted(p for p in app.namelist() if p.endswith('.whl'))
        assert len(wheels)==2
        wheel,=[p for p in wheels if p.startswith('llm_evidence_assistant-')]
        with ZipFile(BytesIO(app.read(next(p for p in wheels if p!=wheel)))) as sibling:
            assert not any(name.endswith('.svg') for name in sibling.namelist())
        with ZipFile(BytesIO(app.read(wheel))) as contents:
            icon,=[p for p in contents.namelist() if p.endswith('.svg')]
            raw=contents.read(icon)
    for folder in ['distribution-v1/ui/src','ui/src']:
        assert (ROOT/'labs/114-multimodal-evidence'/folder/'icon.svg').read_bytes()==raw
    root=ET.fromstring(raw)
    assert [s.tag.rsplit('}',1)[-1] for s in root.iter()]==['svg','rect','path']
    assert all(k in {'viewBox','x','y','width','height','rx','fill','d','stroke','stroke-width'} for e in root.iter() for k in e.attrib)
    with package(GRAPH) as z:
        plot=z.read('lab133/figures/gate-results.svg')
        assert plot==(WEB/'labs/133-index-pool/gate-results.svg').read_bytes()
    return dict(wheel=wheel, member=icon, sha256=digest(raw), gate=digest(plot))


def main():
    report=dict(archives={p:HASHES[p] for p in [APP,BOAT,GRAPH,VIDEO]},icons=icons())
    with package(BOAT) as z:
        report['gifs']=boats(z)
    with package(VIDEO) as z:
        report['video']=videos(z)
    output=SELF.with_suffix('.json')
    if not output.exists():
        output.write_bytes((json.dumps(report,indent=2,ensure_ascii=False)+'\n').encode())
    assert json.loads(output.read_bytes())==report
    print(Counter(x['split'] for x in report['gifs'].values()), [(k,v['frames'],v.get('offset')) for k,v in report['video'].items()])


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    main()
