from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/16-multimodal/speech-generation-dialogue.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')


from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import sys,subprocess
PIN='a5d93965d4bcc282562e4b98f9d4e3a76904adfb'
NAME='speech-generation'
PATH=f'docs/public/labs/{NAME}/{NAME}.zip'
from part11_proof import git
raw=git(PIN,PATH)
archive=dict(path=PATH,sha256=sha(raw),bytes=len(raw))
assert archive['sha256']+'  '+PATH[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
with ZipFile(BytesIO(raw)) as z:
    names=z.namelist()
    assert len(raw)==800462 and len(names)==len(set(names))==118 and z.testzip() is None
    assert all(n.startswith(NAME+'/') and '..' not in n and re.fullmatch('[A-Za-z0-9_./-]+',n) and '//' not in n for n in names)
    assert sum(i.file_size for i in z.infolist())==6620931
    files={n[len(NAME)+1:]:z.read(n) for n in names}
sources={k:sha(b) for k,b in files.items()}

import torch
torch.set_num_threads(1)
base='labs/106-speech-generation/'
folder='research/first-edition-review/part16-voice-record/'
def data(k):return json.loads(files[k+'.json'])
def lab(k):return data(base+'results/'+k)
def voice(k):return data(folder+k)
assert not any(k.endswith(('.flac','.wav','.mp3')) for k in files)
other='docs/public/labs/seed-audio/seed-audio-v1.zip'
b=git(PIN,other)
extra=dict(path=other,bytes=len(b),sha256=sha(b))
assert sha(b)+'  '+other[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
with ZipFile(BytesIO(b)) as z:
    assert len(set(z.namelist()))==len(z.namelist())==16 and z.testzip() is None
    key='reference-run/mechanisms.json'
    assert z.read(key)==files[base+'seed-audio-v1/'+key]
credits='docs/public/labs/generated-speech/CREDITS.txt'
assets={credits:sources[credits]}
assert digest(ROOT/credits)==assets[credits]
cpu=HERE/'part16-playback-replay-20261230.json'
pipe=cpu.with_name(cpu.stem+'-pipe.json')
a=read(cpu)
assert a['driver']==digest(cpu.with_suffix('.py')) and a['archive']==archive and a['released'] and not a['synthesis']
p=read(pipe)
assert p['identity']==dict(driver=digest(ROOT/base/'training_pipe.py'),inputs=sources[base+'training-inputs-v1.json'],probe=sources[base+'training_probe.py'])
assert p['temporary_data_released'] and not p['ddp'] and p['exact_resume'] and p['updates']==2
assert [w['global_counts'] for w in p['windows']]==a['training']['single_counts']==[[7,6],[1,0],[0,0]]
for w in p['windows']:
    assert [sum(c) for c in zip(*w['local_counts'])]==w['global_counts']
    assert w['skipped']==(not any(w['global_counts']))
    assert max(w['gradient_max_abs'],w['state_max_abs'])<=p['tolerance']

d=read(ROOT/'docs/.vitepress/theme/data/speech-generation-examples.json')
assert len({r['path'] for r in d['sources']})==len(d['sources'])==9
for r in d['sources']:
    assert len(files[r['path']])==r['bytes'] and sources[r['path']]==r['sha256']
for run,table,n in [('condition-duration',d['baseline_checks']['A1'],6),('codec-schedule',d['baseline_checks']['A2'],4),('quality-coverage',d['quality']['results'],7)]:
    checks=lab(run+'-v1/report')['checks']
    assert len(table)==n and {r['id']:r['observed'] for r in checks if r['passed'] and r['id'] in table}==table
alignment=lab('training-v1/alignment')
assert all(alignment[k]==v for k,v in d['training'].items())
duration=d['duration']
x=torch.tensor(duration['features'],dtype=torch.float64,requires_grad=True)
out=torch.repeat_interleave(x,torch.tensor(duration['counts']),dim=0)
loss=out.square().mean()
loss.backward()
g=d['baseline_checks']['A1']['G05']
assert loss.item()==g['loss']==4/3 and x.grad.tolist()==g['analytic']==g['scatter']
assert out.shape==(6,2) and x.grad[1].tolist()==[0,0]
traces=lab('playback-events-v1/traces')
assert len(d['playback'])==8
for key,scene in d['playback'].items():
    assert scene['config']['sample_rate']==24000
    for row,source in zip(scene['actual'],traces[key]['generations'],strict=True):
        assert {k:source[k] for k in row}==row
        assert sum((end-start)*24 for start,end in row['content_spans_ms'])==row['played_samples']

for k in ['asr-preview','trials','roundtrip','lesson']:
    assert digest(ROOT/folder/(k+'.json'))==sources[folder+k+'.json']
rows=voice('trials')['trials']
trials={r['id']:r for r in rows}
done=[r for r in rows if r['status']=='generated']
assert len(rows)==len(trials)==204 and len(done)==195 and sum(r['status']=='blocked' for r in rows)==9
assert len({r['wav_sha256'] for r in done})==62
chunks=0
for r in done:
    for c in r['chunks']:
        assert c['samples']==600*sum(c['duration_units'])
        chunks+=1
    assert sum(c['samples'] for c in r['chunks'])==r['samples'] and r['seconds']==r['samples']/24000
assert chunks==267
lookup={}
for key in ['D03-0011','D02-0002','D02-0015','D02-0005']:
    h=trials[key]['wav_sha256']
    lookup[key]=dict(hash=h,runs=[[r['id'],r['pcm_ready_seconds']] for r in done if r['wav_sha256']==h])
snippet,=re.findall(r'^'+'\x60'*3+r'python\n(.*?)\n'+'\x60'*3,page,re.M|re.S)
lines=subprocess.check_output([sys.executable,'-B','-X','utf8','-c',snippet],cwd=ROOT).decode().splitlines()
assert lines==['204 195 62']+[f'{i} {round(t,3)}' for i,t in lookup['D03-0011']['runs']] and len(lines)==7
lesson=voice('lesson')['samples']
asr=voice('asr-preview')
roundtrip={r['id']:r for r in voice('roundtrip')['rows']}
seen=set()
for sample in lesson:
    for variant in sample['variants']:
        key=variant['id']
        assert key not in seen
        seen.add(key)
        r,t=trials[key],roundtrip[key]
        assert variant['status']==r['status']==t['synthesis_status']
        assert r['material']==sample['id']==t['material'] and variant['speed']==r['speed']==t['speed']
        if r['status']=='blocked':
            assert key not in asr and sample['id']=='T10' and not variant.get('file')
            continue
        assert t['status']=='transcribed' and t['file_sha256']==variant['file_sha256']
        assert variant['chunk_samples']==[c['samples'] for c in r['chunks']]
        assert variant['samples']==r['samples']==600*variant['units']
        u=t['alignment']
        assert asr[key]==dict(text=t['text'],edits=u['distance'],units=u['N'])
        assert u['distance']==u['I']+u['D']+u['S']
assert len(lesson)==20 and len(seen)==32 and seen==roundtrip.keys() and len(asr)==29
scores=dict(lesson=lesson,lookup=lookup,pipe=p,asr=asr,lines=lines,requests=len(rows),chunks=chunks,waves=62)
cases=d
extras=dict(pin=PIN,archive=archive,sources=sources,cpu=digest(cpu),pipe=digest(pipe),scores=scores,extra=extra,assets=assets,released=True)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
