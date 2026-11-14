"""Exercise two fixed preprocessor modules on CPU. No language/vision/audio weights."""
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import wave

import numpy as np
from PIL import Image
from scipy.signal import resample_poly
import torch
from transformers import GPT2TokenizerFast
import transformers

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MANIFEST = json.loads((ROOT/'research/manifests/microsoft-phi-input-processors-20261114.json').read_bytes())
BASE = ROOT/MANIFEST['snapshot']
PHI3 = BASE/'Phi-3-vision-128k-instruct'
MM = BASE/'Phi-4-multimodal-instruct'


def module(path):
    spec = importlib.util.spec_from_file_location(path.stem,path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def photo_cases():
    source=module(PHI3/'image_processing_phi3_v.py')
    config=json.loads((PHI3/'preprocessor_config.json').read_bytes())
    image_processor=source.Phi3VImageProcessor(**config)
    rows=[]
    for width,height in [(64,64),(320,48),(48,320),(672,336),(336,672),(319,127),(127,319)]:
        w,h=max(width,height),min(width,height)
        # Enumerate feasible grids along the long side, with integer ceiling division.
        cols=max(i for i in range(1,17) if i*((i*h+w-1)//w)<=16)
        fitted_height=cols*336*h//w
        r=(fitted_height+335)//336
        r,c=(r,cols) if width>=height else (cols,r)
        image=Image.new('RGB',(width,height),(32,124,220))
        out=image_processor(images=image,return_tensors='pt')
        pixels=out['pixel_values'][0]
        num=(r*c+1)*144+(r+1)*12+1
        assert out['image_sizes'].tolist()==[[r*336,c*336]]
        assert pixels.shape==(17,3,336,336)
        assert pixels[r*c+1:].count_nonzero()==0
        assert num==int(out['num_img_tokens'][0])==image_processor.calc_num_image_tokens_from_image_size(width,height)
        assert image_processor.calc_num_image_tokens(image)==[num]
        # Compare the central pixel of the assembled local mosaic against the chosen color.
        actual=pixels[1:1+r*c].reshape(r,c,3,336,336).permute(2,0,3,1,4).reshape(3,r*336,c*336)
        expected=(torch.tensor([32,124,220])/255-torch.tensor(config['image_mean']))/torch.tensor(config['image_std'])
        torch.testing.assert_close(actual[:,r*168,c*168],expected)
        rows.append(dict(width=width,height=height,grid=[r,c],views=1+r*c,empty_views=16-r*c,positions=num))
    return rows


def audio_reference(samples,rate):
    # Magnitudes per frequency bin, independent of the published frame extraction code.
    window=rate//40
    hop=rate//100
    fft=512 if rate==16000 else 256
    frames=np.lib.stride_tricks.sliding_window_view(samples,window)[::hop].astype(np.float64)
    earlier=np.concatenate([frames[:,:1],frames[:,:-1]],axis=1)
    emphasized=(frames-.97*earlier)*32768*np.hamming(window)
    spec=np.abs(np.fft.rfft(emphasized,fft))
    if rate==8000:
        spec=np.pad(spec[:,:128],((0,0),(0,129)))
    freq=np.arange(257)*16000/512
    mel=lambda f:1127*np.log1p(f/700)
    centers=np.linspace(0,mel(7690),82)
    left=(mel(freq)[:,None]-centers[:-2])/(centers[1]-centers[0])
    right=(centers[2:]-mel(freq)[:,None])/(centers[1]-centers[0])
    bank=np.maximum(0,np.minimum(left,right))
    bank[int(7690*512/16000+.5):]=0
    return np.log(np.maximum(1,spec**2@bank))


def sound_cases():
    mm=module(MM/'processing_phi4mm.py')
    cfg=json.loads((MM/'preprocessor_config.json').read_bytes())
    audio=mm.Phi4MMAudioFeatureExtractor(cfg['audio_compression_rate'],cfg['audio_downsample_rate'],cfg['audio_feat_stride'])
    processor=mm.Phi4MMProcessor(mm.Phi4MMImageProcessor(dynamic_hd=cfg['dynamic_hd']),
                                 audio,GPT2TokenizerFast.from_pretrained(MM,local_files_only=True))
    inputs=[]
    for rate in (8000,16000):
        for length in (rate//40,rate//40+7*rate//100,rate//40+8*rate//100,rate):
            t=np.arange(length)/rate
            sig=(.14*np.sin(2*np.pi*337*t)+.05*np.cos(2*np.pi*113*t)).astype(np.float32)
            inputs.append((f'tone-{rate}-{length}',sig,rate))
    rec=json.loads((ROOT/'labs/114-multimodal-evidence/material-b-v1/material-review-v2.json').read_bytes())
    for item in rec['files']:
        path=ROOT/item['path']
        assert hashlib.sha256(path.read_bytes()).hexdigest()==item['sha256']
        with wave.open(str(path)) as f:
            assert f.getnchannels()==1 and f.getsampwidth()==2
            inputs.append((item['id'],np.frombuffer(f.readframes(f.getnframes()),'<i2').astype(np.float32)/32768,f.getframerate()))
    rows=[]
    for name,samples,rate in inputs:
        out=processor(text='请读<|audio_1|>。',audios=[(samples,rate)],return_tensors='pt')
        expected=audio_reference(samples,rate)
        valid=len(expected)
        count=(valid+7)//8
        actual=out['input_audio_embeds'][0].numpy()
        assert actual.shape==(valid,80)
        error=float(np.max(np.abs(expected-actual)))
        assert error<.001, (name,error)
        assert out['audio_embed_sizes'].tolist()==[count] and out['input_mode'].tolist()==[2]
        assert int((out['input_ids']==200011).sum())==count and out['audio_attention_mask'] is None
        rows.append(dict(name=name,sample_rate=rate,samples=len(samples),frames=valid,positions=count,max_log_mel_error=error))
    clips=[(a,r) for _,a,r in inputs[-2:]]
    # Check both independent masks in a padded two-prompt batch: feature frames and text positions.
    prompts=['先听<|audio_1|>。','再听<|audio_2|>。']
    batch=processor(text=prompts,audios=clips,return_tensors='pt')
    for idx,((a,r),prompt,row) in enumerate(zip(clips,prompts,rows[-2:],strict=True)):
        item=processor(text=prompt,audios=[(a,r)],return_tensors='pt')
        mask=batch['audio_attention_mask'][idx]
        frames=row['frames']
        assert mask[:frames].all() and not mask[frames:].any()
        features=batch['input_audio_embeds'][idx]
        torch.testing.assert_close(features[:frames],item['input_audio_embeds'][0])
        assert features[frames:].count_nonzero()==0
        text_mask=batch['attention_mask'][idx]
        ids=batch['input_ids'][idx]
        assert torch.equal(ids[text_mask],item['input_ids'][0])
        assert not text_mask[:len(ids)-len(item['input_ids'][0])].any()
    # Probe actual handling of non-integer sampling-rate ratios on one-second clips.
    rates=[]
    for fs in (11025,22050,32000,44100,48000):
        raw=np.zeros(fs,dtype=np.float32)
        direct=audio([(raw,fs)],return_tensors='pt')['input_audio_embeds'].shape[1]
        divisor=math.gcd(fs,16000)
        converted=resample_poly(raw,16000//divisor,fs//divisor)
        canonical=audio([(converted,16000)],return_tensors='pt')['input_audio_embeds'].shape[1]
        target=16000 if fs>16000 else 8000
        assert direct==(math.ceil(fs/(fs//target))-target//40)//(target//100)+1 and canonical==98
        rates.append(dict(rate=fs,direct_frames=direct,explicit_16k_frames=canonical))
    image=Image.new('RGB',(448,448),(32,124,220))
    modes=[]
    for prompt,images,audios,mode in [('一',None,None,0),('看<|image_1|>',[image],None,1),
                                      ('听<|audio_1|>',None,[clips[1]],2),
                                      ('看<|image_1|>听<|audio_1|>',[image],[clips[1]],3)]:
        out=processor(text=prompt,images=images,audios=audios,return_tensors='pt')
        assert out['input_mode'].tolist()==[mode]
        image_slots=int((out['input_ids']==200010).sum())
        audio_slots=int((out['input_ids']==200011).sum())
        # A square image has one global and one local 16x16 merged feature grid,
        # 16 row separators apiece, plus the delimiter between the two views.
        assert image_slots==(545 if images else 0)
        assert audio_slots==(rows[-1]['positions'] if audios else 0)
        modes.append(dict(mode=mode,image_slots=image_slots,audio_slots=audio_slots))
    return dict(clips=rows,rate_checks=rates,modes=modes,batch_mask_frames=batch['audio_attention_mask'].sum(1).tolist())


if __name__=='__main__':
    for entry in MANIFEST['files']:
        assert hashlib.sha256((BASE/entry['path']).read_bytes()).hexdigest()==entry['sha256']
    torch.set_num_threads(1)
    results=dict(transformers=transformers.__version__,torch=torch.__version__,image=photo_cases(),audio=sound_cases())
    (HERE/'input-processors.json').write_bytes((json.dumps(results,indent=2)+'\n').encode())
    print(len(results['image']),results['audio']['clips'][-2:],results['audio']['rate_checks'])
