"""Trace real FLAC features through a small convolution proxy. No pretrained parameters."""
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess

os.environ.update(OMP_NUM_THREADS='1', MKL_NUM_THREADS='1')
import numpy as np
import torch
from torch.nn import functional as F

HERE = Path('.references/self-qwen-audio-20261214')
SOURCE = HERE/'1272-128104-0000.flac'
FILTERS = HERE/'mel_filters.npz'


def digest(buf):
    return sha256(buf).hexdigest()


def features(signal, filters):
    row = signal[:480000]
    padded = F.pad(row,(0,480000-len(row)))
    bins = torch.stft(padded, n_fft=400, hop_length=160, window=torch.hann_window(400), return_complex=True)
    power = bins[:, :-1].abs().square()
    raw = (filters @ power).clamp_min(1e-10).log10()
    mel = (raw.clamp_min(raw.max()-8)+4)/4
    assert torch.isfinite(mel).all() and mel.shape == (80,3000)
    return bins.shape[-1], mel


def sizes(n):
    frames = min(n,480000)//160
    second = (frames+1)//2
    pool = second//2
    return dict(samples=n, spectrogram_frames=frames, conv_frames=second, pooled=pool, with_edges=pool+2)


def main():
    torch.set_num_threads(1)
    assert digest(SOURCE.read_bytes()) == '4e25e22555cd16e90edb0a3b49fdcf1fe652b2a1250ab643634db33895c75b41'
    assert digest(FILTERS.read_bytes()) == 'dd2cc75e70e36fcbdd8ffbc2499062f30094093e6bf2cbafa9859f59972b420b'
    raw = subprocess.check_output(['ffmpeg','-v','error','-nostdin','-xerror','-protocol_whitelist','file,pipe',
                                   '-i',str(SOURCE),'-ac','1','-ar','16000','-f','s16le','pipe:1'])
    audio = torch.from_numpy(np.frombuffer(raw,'<i2').astype('float32'))/32768
    with np.load(FILTERS, allow_pickle=False) as bank:
        filters = torch.from_numpy(bank['mel_80'])
    assert filters.shape == (80,201)
    n_bins, mel = features(audio,filters)
    length = sizes(len(audio))
    assert len(audio)==93680 and n_bins==3001
    assert [length[k] for k in ('spectrogram_frames','conv_frames','pooled','with_edges')] == [585,293,146,148]
    # One channel suffices for checking the time axis. Use fixed coefficients.
    first = F.conv1d(mel.unsqueeze(0),torch.ones(1,80,3)/240,padding=1)
    second = F.conv1d(first,torch.ones(1,1,3)/3,padding=1,stride=2)
    assert (first.size(-1),second.size(-1))==(3000,1500)
    short = second[..., :length['conv_frames']]
    pooled = F.avg_pool1d(short,2,2)
    batch = F.avg_pool1d(second,2,2)
    assert pooled.size(-1)==146 and batch.size(-1)==750
    assert torch.equal(pooled,batch[..., :146])
    # Compare two longer signals that differ only beyond the 30 s boundary.
    prefix = audio.repeat(6)[:480000]
    _, quiet = features(torch.cat([prefix,torch.zeros(16000)]),filters)
    _, loud = features(torch.cat([prefix,torch.ones(16000)]),filters)
    assert torch.equal(quiet,loud)
    # Demonstrate why a cut must include the identity of the source recording.
    a = audio[8000:24000]
    b = audio.flip(0)[8000:24000]
    assert not torch.equal(a,b)
    result = dict(driver=digest(Path(__file__).read_bytes()),python=platform.python_version(),
                  torch=torch.__version__, numpy=np.__version__, ffmpeg=subprocess.check_output(
                      ['ffmpeg','-version']).decode().split()[2],
                  pcm=digest(raw),audio=length,stft_columns=n_bins,mel=list(mel.shape),
                  mel_sha256=digest(mel.contiguous().numpy().tobytes()),
                  convolution_proxy=[first.size(-1),second.size(-1),short.size(-1),pooled.size(-1)],
                  synthetic=[sizes(n) for n in [319,320,479,480,640,479999,480000,496000]],
                  same_mel_after_30s=torch.equal(quiet,loud),
                  different_cuts=[digest(t.numpy().tobytes()) for t in [a,b]])
    (HERE/'cpu.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(length,result['convolution_proxy'],result['mel_sha256'])


if __name__ == '__main__':
    main()
