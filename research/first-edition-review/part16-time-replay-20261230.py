"""Replay Lab107's delivered timeline, media probes and saved D02 inputs without fetching a model."""
from pathlib import Path
from fractions import Fraction
from part11_proof import ROOT, HERE, sha, digest, read
import re, json, platform
import numpy as np
import PIL
from PIL import Image

SELF=Path(__file__).resolve()
if not __debug__:raise ValueError('Enable assertions')

from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import sys,subprocess
PIN='8ee0c49bfea6373c0996ded759e012e6c87a1f79'
NAME='video-time-evidence'
PATH=f'docs/public/labs/{NAME}/{NAME}.zip'
from part11_proof import git
raw=git(PIN,PATH)
archive=dict(path=PATH,sha256=sha(raw),bytes=len(raw))
assert archive['sha256']+'  '+PATH[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
with ZipFile(BytesIO(raw)) as z:
    names=z.namelist()
    assert len(raw)==5152260 and len(names)==len(set(names))==340 and z.testzip() is None
    assert all(n.startswith(NAME+'/') and '..' not in n and re.fullmatch('[A-Za-z0-9_./-]+',n) and '//' not in n for n in names)
    assert sum(i.file_size for i in z.infolist())==44186153
    files={n[len(NAME)+1:]:z.read(n) for n in names}
sources={k:sha(b) for k,b in files.items()}

lab='labs/107-video-time-evidence/'
prefix='research/first-edition-review/part16-video-'
site='docs/public/labs/video-selection/'
exes=[lab+'timeline_probe.py',lab+'media_probe.py',prefix+'check.py',prefix+'media.py']
record=prefix+'record/'
assert all(sources[k]==digest(ROOT/k) for k in exes)
def saved(k):return json.loads(files[k])
def execute(*cmd):
    p=subprocess.run([sys.executable,'-B','-X','utf8',*cmd],cwd=work,capture_output=True,timeout=180)
    if p.returncode:raise RuntimeError((p.stdout+p.stderr).decode('utf8','replace')[-1450:])
    print(cmd[0],p.stdout.decode('utf8').strip()[:130],flush=True)
def pixel_hash(path):
    with Image.open(path) as image:
        return sha(image.convert('RGB').tobytes())
with TemporaryDirectory(prefix='verify107-',dir=ROOT/'tmp') as folder:
    work=Path(folder).resolve()
    for k,v in files.items():
        p=work/k
        assert p.resolve().is_relative_to(work) and not p.exists()
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(v)
    time=lab+'results/my-timeline'
    execute(exes[0],'--output',time)
    a=read(work/time/'report.json')
    assert a['passed'] and a['passed_cases']==23 and a['passed_rejections']==22
    t=digest(work/time/'results.json')
    assert t==sources[lab+'results/first-run-v1/results.json']
    timeline=dict(cases=a['passed_cases'],rejected=a['passed_rejections'],results=t)
    execute(exes[2])
    lesson=saved(record+'lesson.json')
    plan=saved(lab+'d-plan-v1.json')
    assert len(plan['jobs'])==114
    assert [v['id'] for v in lesson['views']]==[j['id'] for j in plan['jobs'] if j['group']=='D02']
    views=[]
    for view,n in zip(lesson['views'],[13,8,4],strict=True):
        ids=list(range(13)) if n==13 else [((2*i+1)*13+n-1)//(2*n) for i in range(n)]
        assert ids==view['indices'],(ids,view['indices'])
        lamp=[i for i in ids if lesson['frames'][i]['content_id']=='slot-light']
        assert view['reference']==('B' if lamp else 'C') and view['raw']=='B'
        assert view['visual_positions']==6*((n+1)//2) and len(view['time_strings'])==(n+1)//2
        views.append(dict(**view,lamp=lamp))
    execute(exes[3],'--out','my-preview')
    preview=read(work/'my-preview/media.json')
    reference=saved(site+'media.json')
    assert preview['source']==reference['source']==sources[lab+'results/media-first-v1/B01.mkv']
    assert len(preview['images'])==4 and preview['images'].keys()==reference['images'].keys()
    for k,img in preview['images'].items():
        new=work/'my-preview'/img['file']
        old=work/site/reference['images'][k]['file']
        assert pixel_hash(new)==pixel_hash(old)==img['pixel_sha256']==reference['images'][k]['pixel_sha256']
        assert digest(new)==img['png_sha256']
    clip=preview['preview']
    assert digest(work/'my-preview'/clip['file'])==clip['sha256']
    assert clip['pts_ms']==reference['preview']['pts_ms']==[v['ms'] for v in lesson['frames']]
    assert clip['decoded_nearest_states']==reference['preview']['decoded_nearest_states']==[v['content_id'] for v in lesson['frames']]
    media=lab+'results/my-media'
    execute(exes[1],'--output',media)
    report=read(work/media/'report.json')
    old=saved(lab+'results/media-first-v1/report.json')
    assert report['passed'] and len(report['cases'])==7 and report['previews_complete'] and len(report['previews'])==9
    differences={}
    observations={}
    for r,prior in zip(report['cases'],old['cases'],strict=True):
        k=r['id']
        assert k==prior['id'] and r['passed'] and prior['passed']
        item=r['observations']
        ref=prior['observations']
        if k=='B07':
            keys=['actual_interval_times','precise_full_frame_indices','precise_times','interval_equals_precise']
            assert not item['interval_equals_precise'] and item['precise_full_frame_indices']==[5,6]
        else:
            keys=['video_times','lamp_frame_indices']
            if k=='B03':keys+=['packet_times','b_frame_count','packet_pts_not_monotonic','some_pts_ne_dts']
            if k in ('B04','B05','B06'):
                keys+=['alignment']
                row=item['alignment']
                audio=Fraction(row['audio_first_time'])+Fraction(row['signal_sample_interval'][0],48000)
                lamp=Fraction(item['video_times'][item['lamp_frame_indices'][0]])
                assert audio==Fraction(row['signal_absolute_start']) and lamp==Fraction(row['lamp_absolute_start'])
                assert audio-lamp==Fraction(row['signal_minus_lamp'])
                differences[k]=int(1000*(audio-lamp))
        observations[k]={field:item[field] for field in keys}
        for field in keys:assert item[field]==ref[field],(k,field)
        for field in ('decoded_raw','decoded_pcm'):
            if field not in item:continue
            blob=item[field]
            assert digest(work/blob['path'])==blob['sha256']==ref[field]['sha256']==sources[ref[field]['path']]
            observations[k][field]=blob['sha256']
    assert differences==dict(B04=0,B05=50,B06=0)
    for row,prev in zip(report['previews'],old['previews'],strict=True):
        assert row['passed'] and row['frame_index']==prev['frame_index']
        assert pixel_hash(work/row['file']['path'])==pixel_hash(work/prev['file']['path'])
    tools={v['name']:v['sha256'] for v in report['tools']}
    assert all(digest(work/k)==v for k,v in sources.items())
assert not work.exists()
receipt=dict(driver=digest(SELF),helper=digest(HERE/'part11_proof.py'),pin=PIN,archive=archive,
             scripts={k:sources[k] for k in exes},python=platform.python_version(),pillow=PIL.__version__,
             numpy=np.__version__,tools=tools,timeline=timeline,observations=observations,offset_ms=differences,
             previews=9,review='decoded pixels only',preview=preview,views=views,model_forward=False,released=True)
if '--record' in sys.argv:
    with SELF.with_suffix('.json').open('x',encoding='utf8',newline='\n') as f:
        json.dump(receipt,f,ensure_ascii=False,indent=2,allow_nan=False)
        f.write('\n')
print('released',differences,'H264 bytes equal',clip['sha256']==reference['preview']['sha256'])
