from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/16-multimodal/diffusion-transformer.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')

from tempfile import TemporaryDirectory
from part16_public import public_files
import subprocess,sys
from part11_proof import *
from io import BytesIO
from zipfile import ZipFile
pin='c57e38a54ec391f03aee1208c8db7f614bc8a2f2'
packages=["docs/public/labs/dit-gradients/dit-gradients.zip","docs/public/labs/dit-gradients/dit-padding.zip","docs/public/labs/dit-resume/dit-resume.zip","docs/public/labs/dit-resume/dit-profile.zip"]
def get(i):
 p=packages[i]
 b=git(pin,p)
 assert sha(b)+'  '+p[12:] in git(pin,'docs/public/labs/archive-checksums.txt').decode().splitlines()
 return ZipFile(BytesIO(b))
lab='labs/110-diffusion-transformer/'
review='research/first-edition-review/'
def archive(i):
 z=get(i)
 return {k.split('/',1)[1]:z.read(k) for k in z.namelist()}

f=HERE/'part16-dit-replay-20261230.json'
cpu=read(f)
assert cpu['pin']==pin and cpu['driver']==digest(f.with_suffix('.py')) and cpu['released']
archives=cpu['archives']
for i,row in enumerate(archives):
    assert packages[i]==row['path'] and len(get(i).namelist())==row['entries']
    raw=git(pin,row['path'])
    assert len(raw)==row['bytes'] and sha(raw)==row['sha256']
a=archive(0)
resume=archive(2)
data=read(ROOT/'docs/.vitepress/theme/data/dit-examples.json')
for src in data['sources']:
    key=src['path']
    v=(ROOT/key).read_bytes() if (ROOT/key).exists() else git(pin,key)
    assert len(v)==src['bytes'] and sha(v)==src['sha256']
    if key in a:assert v==a[key]
names=['docs/public/labs/dit-gradients/gradients.json','docs/public/labs/dit-resume/traces.json']
assets={}
tables=[]
for key,raw in public_files(pin,names):
    assets[key]=sha(raw)
    tables.append(json.loads(raw))
    assert raw==(a[review+'part16-lab110/probe-v1/gradients.json'] if key==names[0] else resume[review+'part16-lab110-resume-lesson.json'])
probe,traces=[v['records'] for v in sorted(tables,key=lambda d:'job' in d)]
r=cpu['results']
assert assets[names[0]]==r['probe']['unchanged']['gradients.json']
assert len(probe)==12
expected=r['probe']['saved']['patterns']
steps=[]
for v in probe:
    assert [s['nonzero'] for s in v['steps']]==expected[v['model']]
    for j,u in enumerate(v['steps']):
        assert len(set(u['nonzero_names']))==u['nonzero'] and u['updates_before']==j
        steps.append([v['model'],v['seed'],j+1,u['nonzero']])
assert len(steps)==len(set(map(tuple,steps)))==36
fields=['target','loss_hex','gradient','weights','adam','ema']
timeline={}
for name,rows in traces.items():
    assert [q['step'] for q in rows]==list(range(8,21))
    timeline[name]=[dict(loss=q['loss'],diff=[q[k]!=b[k] for k in fields]) for q,b in zip(rows,traces['restore'],strict=True)]
    for j,key in enumerate(fields):
        n=next((i for i,v in enumerate(timeline[name],8) if v['diff'][j]),None)
        assert n==r['restored']['divergence'][name][key]
assert timeline['fresh_adam'][0]['diff']==[False]*3+[True]*3
for name,i in [('restore',0),('restore',1),('fresh_adam',1),('fresh_noise',0)]:
    assert format(timeline[name][i]['loss'],'.9f') in page
assert '17/24' in page and '第四个数才会变成 7' in page
old=read(ROOT/'research/dit-answers-check-v1.json')
entry=lab+'a_read_evidence.py'
assert 'python -X utf8 '+entry+' --group foundations --case 1' in page
with TemporaryDirectory(dir=ROOT/'tmp',prefix='dit150-') as tmp:
    work=Path(tmp).resolve()
    files={src['source']['path']:a[src['source']['path']] for src in json.loads(a[lab+'a-evidence-v1.json'])['records']}
    for src in old['sources']:
        key=src['path']
        if key.endswith('candidate.md'):raw=(ROOT/PAGE).read_bytes()
        elif key in a:raw=a[key]
        else:raw=(ROOT/key).read_bytes()
        files[key]=raw
    for key,raw in files.items():
        p=work/key
        assert p.resolve().is_relative_to(work)
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(raw)
    subprocess.run([sys.executable,'-B','-X','utf8','research/check-dit-answers-v1.py'],cwd=work,check=True,timeout=120)
    fresh=read(work/'research/dit-answers-check-v1.json')
    assert fresh['passed'] and fresh['checks']==old['checks'] and fresh['check_count']==9
    assert fresh['sources'][3]['sha256']==digest(ROOT/PAGE)
assert not work.exists()
cases=data
scores=dict(steps=steps,timeline=timeline)
extras=dict(pin=pin,archives=archives,assets=assets,scores=scores,cpu=digest(f),answers=9,
            answer_script=digest(ROOT/'research/check-dit-answers-v1.py'),released=True)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
