from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/16-multimodal/audio-inputs.md'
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

base='labs/104-audio-inputs/'
r=base+'results/'
theme=ROOT/'docs/.vitepress/theme/data'
cases=read(theme/'audio-input-examples.json')
ext='docs/public/labs/neural-networks/neural-networks-v1.zip'
b=git(PIN,ext)
extra=dict(path=ext,bytes=len(b),sha256=sha(b))
assert extra['sha256']+'  '+ext[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
with ZipFile(BytesIO(b)) as z:
    assert len(b)==87099 and z.testzip() is None
    assert any('labs/16-validation-checkpoints/' in f for f in z.namelist())
for key,identity in sources.items():
    if key.startswith('docs/public/labs/104-audio/') and key.endswith('.wav'):
        assert identity==sha(git(PIN,key))
        if (ROOT/key).exists():assert digest(ROOT/key)==identity
        assets[key]=identity
assert len(assets)==13
def close(x,y):np.testing.assert_allclose(x,y,rtol=1e-8,atol=1e-10)
for f in get(base+'materials/reference-v1/manifest')['files']:
    k=base+'materials/reference-v1/'+f['path']
    rate,blob,samples=pcm(k)
    assert f['sha256']==sources[k] and f['payload_sha256']==sha(blob) and len(blob)==f['payload_bytes']
    assert samples.shape==(f['sample_frames'],f['channels']) and f['scalar_samples']==samples.size
    assert f['duration_seconds']==len(samples)/rate
waves={}
for key,row in cases['audio'].items():
    path='docs/public'+row['url']
    rate,blob,w=pcm(path)
    assert assets[path]==row['source']['sha256']==sources[row['source']['path']]
    assert sha(blob)==row['payload_sha256'] and (rate,w.shape)==(row['sample_rate_hz'],(row['sample_frames'],row['channels']))
    assert w[:len(row['preview_samples'])].tolist()==row['preview_samples']
    waves[key]=w
    if key.startswith(('tone','relabel','alias')):
        hz=rate*np.argmax(abs(np.fft.rfft(w[:,0])))/len(w)
        assert hz==(3000 if key.startswith('alias') else 500 if key.startswith('relabel') else 1000)
for a,b in [('tone_1k_16k','relabel_8k'),('alias_3k_8k','alias_5k_8k')]:
    np.testing.assert_array_equal(waves[a],waves[b])
st=waves['stereo_opposed']
np.testing.assert_array_equal(st.mean(axis=1),waves['mono_mean'][:,0])
close(np.sqrt((st*st).mean(axis=0)),cases['channels']['input_channel_rms'])
assert not np.any(waves['mono_mean'])
for name,peaks in [('low_then_high',[400,2000]),('high_then_low',[2000,400])]:
    rate,_,values2=pcm('docs/public/labs/104-audio/'+name+'.wav')
    assert rate==16000
    assert [int(np.argmax(abs(np.fft.rfft(values2[i:i+400,0]*np.hanning(401)[:-1])))*40) for i in (3200,19200)]==peaks

measured=cases['resample']['observed']
assert get(r+'resample-v1/report')['checks'][2]['observed']==measured
def amplitude(data,hz):
    a,b=measured['measurement_sample_range_half_open']
    return abs(np.dot(data[a:b],np.exp(-2j*np.pi*hz*np.arange(a,b)/16000)))*2/(b-a)
for k,clip in cases['resample']['clips'].items():
    x=array(r+'resample-v1/arrays/'+k+'.npy')
    i=clip['start_sample']
    close(x[i:i+len(clip['values'])],clip['values'])
    if '16k' in k:
        close(amplitude(x,4000),measured[k.split('_')[1]+'_4k_amplitude'])
close(20*np.log10(measured['filtered_4k_amplitude']/measured['naive_4k_amplitude']),measured['alias_change_db'])
front=r+'frontend-v1/arrays/'
x=values(front+'F02_explicit_waveform')
np.testing.assert_array_equal(x,waves['tone_1k_16k'][:,0])
asset=ROOT/'.references/multimodal-audio/whisper/code/whisper/assets/mel_filters.npz'
assert digest(asset)==cases['mel']['filter_asset_sha256']
with np.load(asset,allow_pickle=False) as banks:bank=banks['mel_80']
frames=np.lib.stride_tricks.sliding_window_view(np.pad(x,(200,200),mode='reflect'),400)[::160]
assert frames.shape==(101,400) and bank.shape==(80,201)
power=np.abs(np.fft.rfft(frames*np.hanning(401)[:-1],axis=-1))**2
log=np.log10(np.maximum(bank@power[:-1].T,1e-10))
rebuilt=(np.maximum(log,log.max()-8)+4)/4
error=float(np.max(abs(rebuilt-values(front+'F02_array_mel'))))
assert error<1e-5
print('maximum log-Mel difference',error)
centers=np.arange(3000)*160
rules={'center':centers<16000,'whole_window':(centers>=200)&(centers+200<=16000),'overlap':centers-200<16000}
for policy,mask in rules.items():
    assert np.array_equal(mask,values(front+'F13_'+policy+'_mask'))
    assert np.flatnonzero(mask).tolist()==cases['masks']['saved_policies'][policy]['valid_indices']
with array(r+'length-contract-v1/authored-convolution-masks.npz') as conv:
    for k,policy in [('all_center','center'),('all_whole','whole_window'),('any_center','center')]:
        windows=np.lib.stride_tricks.sliding_window_view(np.pad(rules[policy],(2,2)),5)[::2]
        actual=windows.any(axis=1) if k.startswith('any_') else windows.all(axis=1)
        assert np.array_equal(actual,conv[k]),k
codes=cases['codec']['packing']
packed=sum(n<<(10*i) for i,n in enumerate(codes['values_time_then_codebook'])).to_bytes(10,'little')
assert packed.hex()==codes['hex'] and packed==files[r+'codec-v1/authored-eight-codes.bin']
for rate,filename in [('24k','authored-24k-container.bin'),('48k','authored-48k-segmented-container.bin')]:
    c=cases['codec']['container_'+rate]
    size=(c['fixed_header_bytes']+c['json_bytes']+c['payload_bytes'] if rate=='24k' else
          c['header_bytes']+sum(row['scale_bytes']+row['payload_bytes'] for row in c['segments']))
    assert c['total_bytes']==len(files[r+'codec-v1/'+filename])==size

snippets=re.findall(r'```python\n([^\x60]*)```',page)
assert len(snippets)==2
y_soft=torch.tensor([.8,.2],requires_grad=True)
y_hard=torch.tensor([1.,0.])
exec(snippets[0])
(y*torch.tensor([2.,3.])).sum().backward()
torch.testing.assert_close(y,y_hard)
assert y_soft.grad.tolist()==[2.,3.]
for tag,valid,values in [('ok',[1,1,0],[[2],[4],[np.nan]]),('empty',[0],[[0]]),('nonfinite',[1],[[np.inf]])]:
    valid=np.array(valid,dtype=bool)
    values=np.array(values,float)
    try:exec(snippets[1])
    except ValueError:
        assert tag!='ok'
    else:assert tag=='ok' and pooled.tolist()==[3.]
example=json.loads(re.findall(r'```json\n([^\x60]*)```',page)[0])
assert cases['traces']==get(r+'length-contract-v1/saved-input-traces')
for item in cases['traces']:
    k=r+'resample-frontend-v1/'+item['id']+'.npz'
    assert sources[k]==item['source_npz_sha256']
    w=item['prepared_waveform']
    ft=item['features']
    if item['id']==example['id']:
        for key in ('prepared_waveform','features'):
            assert all(v==item[key][t] for t,v in example[key].items())
    with array(k) as ar:
        samples=ar['waveform']
        assert samples.dtype.str==w['dtype'] and samples.size==w['sample_frames']
        assert w['sample_frames']/16000==w['valid_duration_seconds'] and sha(samples.tobytes())==w['sha256']
        for kind in ('raw','padded'):
            features=ar[kind+'_mel']
            assert sha(features.tobytes())==ft[kind+'_sha256']
            assert list(features.shape)==ft[kind+'_shape']==[80,len(samples)//160 if kind=='raw' else 3000]
def deltas(ar,pair):
    result=dict(left=pair['left'],right=pair['right'])
    for k,count,axis in [('mel',pair['mel_frames'],0),('encoder',pair['positions'],1)]:
        u,v=[ar[pair[p]+'_'+k] for p in ['left','right']]
        n=min(u.shape[1-axis],v.shape[1-axis])
        assert n==count
        diff=np.abs((u[:,:n]-v[:,:n]) if k=='mel' else (u[:n]-v[:n]))
        assert float(diff.mean())==pair[k+'_mean_abs']
        result[k]=[round(float(x),8) for x in diff.mean(axis=axis)]
    return result
with array(vr+'signal/activations.npz') as ar:
    series=[deltas(ar,pair) for pair in lesson['signal']]
    assert series==read(theme/'signal-deltas.json')
    for item in get(vr+'signal/signal')['rows']:
        key=item['id']
        assert item['source_sha256']==sources[base+'materials/reference-v1/'+key+'.wav']
        if item['mel_frames'] and item['encoder_positions']:
            assert ar[key+'_mel'].shape==(80,item['mel_frames'])
            assert ar[key+'_encoder'].shape==(item['encoder_positions'],384)
assert sum(len(row['mel'])+len(row['encoder']) for row in series)==1050
extras=dict(pin=PIN,archive=archive,extra=extra,sources=sources,cpu=cpu,scores=dict(series=series,signal=lesson['signal']),
            assets=assets,count=1050,max_abs_mel=error,released=True)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
