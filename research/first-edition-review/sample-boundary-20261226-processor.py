"""Measure the effects of the last PCM sample on real Phi-4 frontend outputs."""
from importlib import import_module
from pathlib import Path
import io
import json
import os
import sys
import wave
import zipfile

from part17_reader_zip import ROOT, HERE, read, digest, write

os.environ['HF_HUB_OFFLINE']='1'
sys.path.insert(0,str(ROOT/'research/phi-vision-pages-v1'))
spec=import_module('check-input-processors')
pack=import_module('sample-boundary-20261226-pack')
torch=spec.torch
np=spec.np


def check():
    for f in spec.MANIFEST['files']:
        assert digest(spec.BASE/f['path'])==f['sha256']
    torch.set_num_threads(1)
    receipt=pack.verify(pack.PACK,pack.payload())
    clips=[]
    with zipfile.ZipFile(pack.PACK) as z:
        for name in ('edge-a.wav','edge-b.wav'):
            with wave.open(io.BytesIO(z.read('audio-frame-ledger/'+name))) as reader:
                values=np.frombuffer(reader.readframes(reader.getnframes()),'<i2')
                assert reader.getnchannels()==1 and reader.getsampwidth()==2 and reader.getframerate()==16000
                clips.append((values.astype(np.float32)/32768,16000))
    assert np.array_equal(clips[0][0],clips[1][0][:-1]) and clips[1][0][-1]==0
    mm=spec.module(spec.MM/'processing_phi4mm.py')
    config=read(spec.MM/'preprocessor_config.json')
    engine=mm.Phi4MMProcessor(mm.Phi4MMImageProcessor(dynamic_hd=config['dynamic_hd']),
        mm.Phi4MMAudioFeatureExtractor(config['audio_compression_rate'],config['audio_downsample_rate'],
                                       config['audio_feat_stride']),
        spec.GPT2TokenizerFast.from_pretrained(spec.MM,local_files_only=True))
    single=[engine(text='检查<|audio_1|>。',audios=[clip],return_tensors='pt') for clip in clips]
    rows=[]
    for item,clip,truth in zip(single,clips,receipt['answers'],strict=True):
        features=item['input_audio_embeds'][0]
        assert list(features.shape)==[truth['frames'],80] and item['audio_attention_mask'] is None
        independent=spec.audio_reference(*clip)
        error=float(np.max(np.abs(features.numpy()-independent)))
        assert error<.001, error
        slots=int((item['input_ids']==200011).sum())
        assert slots==truth['audio_positions'] and item['audio_embed_sizes'].tolist()==[slots]
        rows.append(dict(samples=len(clip[0]),shape=list(features.shape),max_abs_error=error,token_200011=slots))
    prefix=single[0]['input_audio_embeds'][0]
    longer=single[1]['input_audio_embeds'][0]
    torch.testing.assert_close(prefix,longer[:96])
    added_nonzero=int((longer[96]!=0).sum())
    assert added_nonzero>0
    joint=[]
    for order in ((0,1),(1,0)):
        batched=engine(text=['检查<|audio_1|>。','检查<|audio_2|>。'],
                       audios=[clips[k] for k in order],return_tensors='pt')
        assert list(batched['input_audio_embeds'].shape)==[2,97,80]
        for i,k in enumerate(order):
            truth=single[k]
            n=rows[k]['shape'][0]
            valid=batched['audio_attention_mask'][i]
            assert valid[:n].all() and not valid[n:].any()
            torch.testing.assert_close(batched['input_audio_embeds'][i,:n],truth['input_audio_embeds'][0])
            mask=batched['attention_mask'][i]
            assert torch.equal(batched['input_ids'][i][mask],truth['input_ids'][0])
            assert batched['audio_embed_sizes'][i].item()==rows[k]['token_200011']
        joint.append(dict(order=['AB'[k] for k in order],valid_frames=batched['audio_attention_mask'].sum(1).tolist(),
                          valid_text=batched['attention_mask'].sum(1).tolist(),
                          slots=batched['audio_embed_sizes'].tolist()))
    return dict(program=digest(Path(__file__)),package_script=digest(Path(pack.__file__)),
                inputs=digest(ROOT/'research/manifests/microsoft-phi-input-processors-20261114.json'),
                reference=digest(Path(spec.__file__)),torch=torch.__version__,transformers=spec.transformers.__version__,
                package=receipt,features=rows,common_96_frames_max_diff=float((prefix-longer[:96]).abs().max()),
                frame_97_nonzero_features=added_nonzero,paired=joint,model_generation=False)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    report=check()
    print(report['features'],report['paired'],report['frame_97_nonzero_features'])
    write(Path(__file__).with_suffix('.json'),report)
