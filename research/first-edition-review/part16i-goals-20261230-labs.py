from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/16-multimodal/speech-recognition.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')

from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import sys,subprocess
PIN='0109384d350f4b6677bb12b8ab6ed3d2622a4052'
NAME='speech-clock'
PATH=f'docs/public/labs/{NAME}/{NAME}.zip'
from part11_proof import git
raw=git(PIN,PATH)
archive=dict(path=PATH,sha256=sha(raw),bytes=len(raw))
assert archive['sha256']+'  '+PATH[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
with ZipFile(BytesIO(raw)) as z:
    names=z.namelist()
    assert len(raw)==5166815 and len(names)==len(set(names))==194 and z.testzip() is None
    assert all(n.startswith(NAME+'/') and '..' not in n and re.fullmatch('[A-Za-z0-9_./-]+',n) and '//' not in n for n in names)
    assert sum(i.file_size for i in z.infolist())==11914834
    files={n[len(NAME)+1:]:z.read(n) for n in names}
sources={k:sha(b) for k,b in files.items()}

import math,wave
import numpy as np
import torch
torch.set_num_threads(1)
vr='research/first-edition-review/part16-audio-record/'
def get(k):return json.loads(files[k+'.json'])
def array(k):return np.load(BytesIO(files[k]),allow_pickle=False)
def values(k):
    with array(k+'.npz') as data:return data['values']
def pcm(k):
    with wave.open(BytesIO(files[k]),'rb') as f:
        assert f.getsampwidth()==2 and f.getcomptype()=='NONE'
        rate=f.getframerate()
        raw=f.readframes(f.getnframes())
        data=np.frombuffer(raw,dtype='<i2').reshape(-1,f.getnchannels())
        assert len(data)==f.getnframes()
    return rate,raw,data.astype('float64')/32768
cpu={}
prefix=HERE/'part16-speech-replay-20261230'
for key in ['basic','asr']:
    path=prefix.with_name(prefix.name+'-'+key+'.json')
    prior=read(path)
    assert prior['archive']==archive and prior['released'] and digest(prefix.with_suffix('.py'))==prior['driver']
    assert not prior['pretrained_forward']
    cpu[key]=digest(path)
lesson=get(vr+'lesson')
assert digest(ROOT/vr/'lesson.json')==sources[vr+'lesson.json']
assets={}

import itertools
base='labs/105-speech-recognition/'
ds='docs/public/labs/clock-asr-samples/'
d=read(ROOT/'docs/.vitepress/theme/data/speech-recognition-examples.json')
units=read(ROOT/'docs/.vitepress/theme/data/transcript-units.json')
def lab(k):return get(base+k)
other='docs/public/labs/seed-audio/seed-audio-v1.zip'
raw_zip=git(PIN,other)
extra=dict(path=other,bytes=len(raw_zip),sha256=sha(raw_zip))
assert extra['sha256']+'  '+other[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
with ZipFile(BytesIO(raw_zip)) as archive2:
    assert len(raw_zip)==32732 and archive2.testzip() is None
    assert any(k.endswith('verify_saved.py') for k in archive2.namelist())
external={}
for ref in d['sources']:
    k=ref['path']
    if k not in files:
        assert k=='research/asr-decoding-rules-acceptance-v1.json'
        external[k]=sha(git(PIN,k))
    assert sources.get(k,external.get(k))==ref['sha256']
assert len(external)==1 and len(d['sources'])==14
cfg=get(vr+'english-v1/model')
assert cfg==get(vr+'reviewed-zh-v1/model')
spec=lab('model-plan-v1')['model']
assert cfg['weights_sha256']==spec['expected_sha256'] and cfg['backend_revision']==spec['code_commit']
assert cfg['dims']==dict(n_mels=80,n_audio_ctx=1500,n_audio_state=384,n_audio_head=6,n_audio_layer=4,
                         n_vocab=51865,n_text_ctx=448,n_text_state=384,n_text_head=6,n_text_layer=4)
for k,v in sources.items():
    if k.startswith(ds) and k.endswith(('.wav','/CREDITS.txt','/SOURCE-LICENSE.txt')):
        assert v==sha(git(PIN,k))
        if (ROOT/k).exists():assert digest(ROOT/k)==v
        assets[k]=v
assert len(assets)==14

# Exhaust the tiny path space independently of the PyTorch loss.
snippets=re.findall(r'```python\n([^\x60]*)```',page)
assert len(snippets)==4
exec(snippets[0])
for r in d['ctc']['checks']['C01']:assert collapse(r['path'])==r['expected']
P=d['ctc']['probabilities']
def enumerate_ctc(matrix,goal):
    entries=[]
    for seq in itertools.product(range(len(matrix[0])),repeat=len(matrix)):
        mass=math.prod(row[k] for row,k in zip(matrix,seq,strict=True))
        entries.append(dict(path=list(seq),label=collapse(seq),probability=mass))
    matching=[x for x in entries if x['label']==goal]
    total=sum(x['probability'] for x in matching)
    posterior=np.zeros_like(matrix,dtype=float)
    for x in matching:
        for i,j in enumerate(x['path']):posterior[i,j]+=x['probability']/total
    return entries,total,posterior
paths,prob,post=enumerate_ctc(P,[1,2])
assert paths==d['ctc']['paths'] and abs(prob-.42)<1e-12
exec(snippets[1])
assert abs(loss.item()+math.log(prob))<1e-12
np.testing.assert_allclose(logits.grad.numpy(),np.array(P)-post,atol=1e-12,rtol=1e-12)
exec(snippets[2])
assert decoder_input[1:]==next_token_target[:-1] and next_token_target[-1]==50257
exec(snippets[3])
np.testing.assert_allclose(losses.detach().numpy(),[-math.log(enumerate_ctc(P,g)[1]) for g in [[1,2],[1]]],atol=1e-12)
losses.sum().backward()
assert torch.count_nonzero(logits.grad[:,3,:])==0
for k,r in d['corpora'].items():
    source=lab('results/transcript-metrics-v1/corpus-reports')[k]
    assert all(source[field]==v for field,v in r.items() if field!='rows')
    for shown,full in zip(r['rows'],source['rows'],strict=True):
        assert set(shown)=={'id','reference','state','selected_attempt','hypothesis'}
        assert shown=={field:full[field] for field in shown}
assert d['pairs']==lab('results/transcript-metrics-v1/pair-comparisons')['pairs']
print('examples checked',prob,flush=True)
def indexed(rows):return {r['id']+'/'+r['condition']:r for r in rows}
whisper=indexed(get(vr+'english-v1/asr')['rows'])
ctc=get(vr+'ctc/ctc')
normal=get(vr+'ctc/normalized')
assert len(whisper)==len(units)==20 and len(normal)==len(ctc['rows'])==16
crows=indexed(ctc['rows'])
scripts={}
aggregates={}
series={}
def verify_edits(ref,hyp,meta,script):
    n,m=len(ref),len(hyp)
    table=np.zeros((n+1,m+1),dtype=int)
    table[0,:]=np.arange(m+1)
    table[:,0]=np.arange(n+1)
    for i,x in enumerate(ref,1):
        for j,y in enumerate(hyp,1):
            table[i,j]=min(table[i-1,j-1]+(x!=y),1+min(table[i-1,j],table[i,j-1]))
    assert table[-1,-1]==meta['distance']==meta['S']+meta['D']+meta['I'] and n==meta['N']
    assert [s['reference_unit'] for s in script if s['reference_unit'] is not None]==ref
    assert [s['hypothesis_unit'] for s in script if s['hypothesis_unit'] is not None]==hyp
    for op,field in [('substitute','S'),('delete','D'),('insert','I')]:
        assert sum(s['op']==op for s in script)==meta[field]
    return [[s['op'],s['reference_index'],s['hypothesis_index']] for s in script]
with array(vr+'ctc/logits.npz') as ar:
    for item in lesson['english']:
        sid=item['id']
        for condition,row in item['conditions'].items():
            key=sid+'/'+condition
            peer=sid+'/'+('silence' if condition=='silence-gated' else condition)
            w=whisper[key]
            current=crows[peer]
            if row['audio']:
                meta=row['audio']
                rate,blob,x=pcm(ds+meta['file'])
                assert assets[ds+meta['file']]==meta['sha256'] and sha(blob)==meta['pcm_sha256']
                assert rate==meta['rate'] and len(x)==meta['samples']
                assert len(x)/rate==meta['seconds']
            else:assert condition.startswith('silence')
            assert w['canonical_float32_sha256']==current['float32_sha256']
            assert w['raw']==row['whisper']['raw'] and current['text']==row['ctc']['text']
            ref=normal[peer]['reference']
            assert ref==w['scores']['normalized']['reference']==units[key]['reference']
            scripts[key]={}
            for model,full,score in [('whisper',w['scores']['normalized'],row['whisper']['scores']['normalized']),
                                     ('ctc',normal[peer],row['ctc']['score'])]:
                hyp=full['hypothesis']
                assert units[key][model]==hyp
                scripts[key][model]=verify_edits(ref,hyp,score,full['alignment']['script'])
                for metric in ['N','distance','S','D','I']:
                    sums=aggregates.setdefault(condition,{}).setdefault(model,{})
                    sums[metric]=sums.get(metric,0)+score[metric]
            if condition=='silence-gated':continue
            values=ar[sid+'-'+condition]
            assert values.shape==(current['frames'],len(ctc['vocab']))
            assert current['frames']==(current['samples']-ctc['receptive_field_samples'])//ctc['stride_samples']+1
            best=values.argmax(axis=1)
            assert int((best==ctc['blank']).sum())==row['ctc']['blanks']
            i=0
            for left,right,label in row['ctc']['runs']:
                assert left==i and right>left and (best[left:right]==best[left]).all()
                assert ctc['vocab'][str(best[left])]==label
                i=right
            assert i==len(best) and collapse(best.tolist())==[e['token'] for e in current['emission']]
            p=torch.from_numpy(values).double().log_softmax(-1)
            target=torch.tensor(current['target_ids'],dtype=torch.long)
            nll=torch.nn.functional.ctc_loss(p,target,torch.tensor(len(p)),torch.tensor(len(target)),blank=0,reduction='none')
            series[peer]=float(nll)
            assert math.isclose(float(nll),current['reference_ctc_nll'],rel_tol=1e-4,abs_tol=1e-4),peer
print(aggregates)

assert len(series)==16
for backend,expected in [('whisper',[9,8,95,4,1]),('ctc',[4,4,94,0,0])]:
    for mode,n in zip(['original','resampled','relabelled','silence','silence-gated'],expected,strict=True):
        totals=aggregates[mode][backend]
        assert totals['distance']==n and totals['N']==(0 if mode.startswith('silence') else 98)
zh=get(vr+'reviewed-zh-v1/asr')
assert len(zh['rows'])==len(lesson['chinese'])==4
for orig,shown in zip(zh['rows'],lesson['chinese'],strict=True):
    assert all(orig[k]==shown[k] for k in ('condition','id','reference','raw'))
    assert len(orig['windows'])==shown['windows']
assert 'Lab114' in zh['reference_origin']
examples=lesson['english']
cases=d
extras=dict(pin=PIN,archive=archive,extra=extra,sources=sources,cpu=cpu,assets=assets,external=external,
            scores=dict(english=examples,units=units,scripts=scripts),aggregates=aggregates,nll=series,
            tiny=cfg,ctc=dict(probability=prob,posterior=post.tolist(),batch=losses.tolist()),released=True)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
