"""Fixed Phi-4 processor on isolated candidate audio. No model weights or remote code fetching."""
from hashlib import sha256
from importlib import import_module
import json
import os
from pathlib import Path
import sys
import wave

os.environ['HF_HUB_OFFLINE']='1'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
LAB=ROOT/'labs/184-audio-frame-ledger'
CHECK=ROOT/'research/phi-vision-pages-v1'
sys.path[:0]=[str(CHECK),str(LAB)]
spec=import_module('check-input-processors')
from run import ledger
np=spec.np
torch=spec.torch


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def run(work):
    for row in spec.MANIFEST['files']:
        assert sha(spec.BASE/row['path'])==row['sha256']
    torch.set_num_threads(1)
    mm=spec.module(spec.MM/'processing_phi4mm.py')
    cfg=json.loads((spec.MM/'preprocessor_config.json').read_bytes())
    model=mm.Phi4MMProcessor(mm.Phi4MMImageProcessor(dynamic_hd=cfg['dynamic_hd']),
            mm.Phi4MMAudioFeatureExtractor(cfg['audio_compression_rate'],cfg['audio_downsample_rate'],cfg['audio_feat_stride']),
            spec.GPT2TokenizerFast.from_pretrained(spec.MM,local_files_only=True))
    choices=json.loads((HERE/'comparison.json').read_bytes())['selected']
    clips=[]
    results=[]
    prompts=['先听<|audio_1|>。','再听<|audio_2|>。']
    for name in ('speech-main','speech-correction'):
        row=choices[name]
        file=work/row['folder']/(name+'.wav')
        assert sha(file)==row['sha256']
        with wave.open(str(file)) as stream:
            assert stream.getnchannels()==1 and stream.getsampwidth()==2 and stream.getframerate()==16000
            a=np.frombuffer(stream.readframes(stream.getnframes()),'<i2').astype(np.float32)/32768
        measured=ledger(len(a),16000)
        assert (len(a),measured['frames'],measured['audio_positions'])==(row['samples'],row['frames'],row['positions'])
        clips.append((a,16000))
        results.append(dict(id=name,sha256=row['sha256'],**measured))
    batch=model(text=prompts,audios=clips,return_tensors='pt')
    longest=max(r['frames'] for r in results)
    assert list(batch['input_audio_embeds'].shape)==[2,longest,80]
    for idx,(clip,prompt,row) in enumerate(zip(clips,prompts,results,strict=True)):
        single=model(text=prompt,audios=[clip],return_tensors='pt')
        frames=row['frames']
        slots=row['audio_positions']
        features=single['input_audio_embeds'][0]
        assert list(features.shape)==[frames,80] and single['audio_attention_mask'] is None
        reference=spec.audio_reference(*clip)
        error=float(np.max(np.abs(reference-features.numpy())))
        assert error<.001,error
        mask=batch['audio_attention_mask'][idx]
        assert mask[:frames].all() and not mask[frames:].any()
        torch.testing.assert_close(features,batch['input_audio_embeds'][idx,:frames])
        ids=single['input_ids'][0]
        tmask=batch['attention_mask'][idx]
        assert torch.equal(ids,batch['input_ids'][idx][tmask])
        assert not tmask[:len(tmask)-len(ids)].any() and tmask[len(tmask)-len(ids):].all()
        assert int((ids==200011).sum())==slots==batch['audio_embed_sizes'][idx].item()
        assert single['audio_embed_sizes'].tolist()==[slots]
        row.update(feature_shape=list(features.shape),max_abs_difference=error,
                   audio_valid=int(mask.sum()),audio_padding=longest-frames,
                   language_length=len(ids),language_padding=len(tmask)-len(ids),token_200011=slots)
        print(row['id'],frames,slots,error,flush=True)
    report=dict(program=sha(Path(__file__)),reference=sha(CHECK/'check-input-processors.py'),
                snapshot_manifest=sha(ROOT/'research/manifests/microsoft-phi-input-processors-20261114.json'),
                length_program=sha(LAB/'run.py'),torch=torch.__version__,transformers=spec.transformers.__version__,
                prompts=prompts,batch_shape=list(batch['input_audio_embeds'].shape),clips=results,
                weights_loaded=False,scope='CPU features, placeholder IDs and masks, no generation')
    (HERE/'processor.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2:
        raise SystemExit('Expected one private directory with the selected WAV files')
    run(Path(sys.argv[1]).resolve(strict=True))
