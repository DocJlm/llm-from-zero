from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/16-multimodal/multimodal-evidence-assistant.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')

from part16_public import public_files
from PIL import Image
from part11_proof import *
from io import BytesIO
from zipfile import ZipFile
pin='e76549f0d266faf2a21d5a3cb812df18139ab6fe'
packages=['docs/public/labs/'+s for s in ['114-evidence/llm-evidence-assistant-0.1.0.dev2-local.zip','114-evidence/version-walkthrough-v2.zip','evidence-transcripts/evidence-transcripts.zip','multimodal-plan-inputs/multimodal-plan-inputs.zip']]
def get(i):
 p=packages[i]
 b=git(pin,p)
 assert sha(b)+'  '+p[12:] in git(pin,'docs/public/labs/archive-checksums.txt').decode().splitlines()
 return ZipFile(BytesIO(b))

f=HERE/'part16-evidence-replay-20261230.json'
cpu=read(f)
assert cpu['pin']==pin and cpu['driver']==digest(f.with_suffix('.py')) and cpu['released']
archives=cpu['archives']
for i,row in enumerate(archives):
    key=row['path']
    assert packages[i]==key
    raw=git(pin,key)
    assert sha(raw)==row['sha256'] and len(raw)==row['bytes']
    with get(i) as z:
        assert z.testzip() is None and len(z.namelist())==row['entries']
        if i!=3:assert not any(k.lower().endswith(('.mp3','.wav','.ogg','.m4a')) for k in z.namelist())
assert cpu['locators']==49 and cpu['commands']==26 and cpu['checks']==9 and cpu['sessions']==2
assert cpu['reason']=='source_stale' and cpu['rejected']==14 and not cpu['model_loaded']
assert cpu['deps']['pillow']=='12.3.0'
cases=read(ROOT/'docs/.vitepress/theme/data/evidence-notebook-examples.json')
for source in cases['sources']:assert digest(ROOT/source['path'])==source['sha256']
prefix='docs/public/labs/114-evidence/page-'
names=[prefix+k+'.png' for k in ('01','02','01-context','01-number','summary','correction')]
raw=dict(public_files(pin,names))
assets={k:sha(b) for k,b in raw.items()}
for p in names[:-1]:assert p.removeprefix('docs/public') in page
a,b,context,number,summary,corrected=[Image.open(BytesIO(raw[k])) for k in names]
assert a.size==b.size==(800,1300) and context.size==(400,260) and number.size==(110,70)
assert summary.size==corrected.size==(1200,1600) and assets[names[-1]]!=assets[names[-2]]
# Inspect the archived view without rewriting it. Recheck every edge pixel and every source mapping.
for x in range(400):
    for y in range(260):
        pixel=(255,255,255)
        if 20<=x<380 and 10<=y<250:pixel=a.getpixel((2*(x-20)+1,361+2*(y-10)))
        assert context.getpixel((x,y))==pixel
with get(1) as z:
    for name in names[-2:]:
        assert raw[name]==z.read('labs/114-multimodal-evidence/material-b-v1/'+Path(name).name)
with get(3) as z:
    for i in [1,2]:
        assert raw[names[i-1]]==z.read(f'multimodal-plan-inputs/labs/101-image-resolution/document-inputs-v1/P{i}.png')
asr=read(ROOT/'docs/.vitepress/theme/data/evidence-asr.json')
with get(2) as z:assert asr==json.loads(z.read('evidence-transcripts/docs/.vitepress/theme/data/evidence-asr.json'))
for row in cpu['transcripts']:
    v=asr[row['clip']]
    q=row['quote']
    hits=[[i,i+len(q)] for i in range(len(v['transcript'])) if v['transcript'].startswith(q,i)]
    assert hits==row['matches'] and row['parent_sample_frames']==v['frames']
    assert row['word_timestamps'] is None and v['word_times'] is None
assert cpu['transcripts'][4]['matches']==[[23,27]] and not cpu['transcripts'][5]['matches']
assert F(asr['B6']['frames'][1],asr['B6']['rate'])==F('13.74')
assert len(cases['geometry'])==4 and len(cases['clock'])==5
for v in cases['clock']:
    local=[-(-F(v['input'][key])*16000//1) for key in ['start','end']]
    if v.get('error'):assert local[0]==local[1]
    else:assert [8000+value for value in local]==v['result']['source_sample_frames']
assert page.count('~~~powershell')==4 and '不含讲解录音' in page
scores=dict(asr=asr)
extras=dict(pin=pin,archives=archives,assets=assets,scores=scores,cpu=digest(f),pixels=400*260,commands=4,released=True)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
