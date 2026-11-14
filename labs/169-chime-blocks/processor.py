"""Run the pinned Voxtral Mini processor on original PCM. No weights are used."""
import argparse
from base64 import b64encode
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import platform
from urllib.request import urlopen

import numpy as np
import torch
from transformers import VoxtralProcessor, WhisperFeatureExtractor
from transformers.tokenization_mistral_common import MistralCommonTokenizer

from run import CASES, RATE, clips_for, layout

MODEL = 'mistralai/Voxtral-Mini-3B-2507'
REVISION = '3060fe34b35ba5d44202ce9ff3c097642914f8f3'
HERE = Path(__file__).resolve().parent


def prepare(cache):
    hashes = json.loads((HERE / 'assets.json').read_bytes())
    cache.mkdir(parents=True, exist_ok=True)
    for name, digest in hashes.items():
        path = cache / name
        if not path.exists():
            with urlopen(f'https://huggingface.co/{MODEL}/resolve/{REVISION}/{name}', timeout=90) as r:
                raw = r.read()
            if sha256(raw).hexdigest() != digest:
                raise ValueError(f'Download does not match {name}')
            path.write_bytes(raw)
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f'Cached file does not match {name}')
    extractor = WhisperFeatureExtractor.from_dict(json.loads((cache / 'preprocessor_config.json').read_bytes()))
    return VoxtralProcessor(extractor, MistralCommonTokenizer(cache / 'tekken.json'))


def describe(result):
    ids = result.input_ids[0].tolist()
    features = result.input_features
    return dict(shape=list(features.shape), audio_positions=ids.count(24), begin_audio=ids.count(25),
                non_audio_ids=[n for n in ids if n != 24], input_length=len(ids),
                attended=int(result.attention_mask[0].sum()),
                mel_sha256=[sha256(block.numpy().tobytes()).hexdigest() for block in features])


def observe(proc, case):
    clips = clips_for(case)
    content = []
    for clip in clips:
        data = b64encode(clip.wav()).decode('ascii')
        content.append({'type': 'audio', 'base64': 'data:audio/wav;base64,' + data})
    content.append({'type': 'text', 'text': 'In which order do the chimes sound?'})
    chat = describe(proc.apply_chat_template([{'role': 'user', 'content': content}]))
    expected = layout(case)
    assert chat['audio_positions'] == expected['total_audio_positions']
    assert chat['begin_audio'] == len(clips) and chat['input_length'] == chat['attended']
    assert chat['shape'] == [sum(row['chunks'] for row in expected['files']), 128, 3000]
    transcriptions = []
    for clip, row in zip(clips, expected['files'], strict=True):
        waveform = np.asarray(clip.samples, dtype=np.float32) / 32768
        item = describe(proc.apply_transcription_request(language='en', audio=[waveform], model_id=MODEL,
                                                         sampling_rate=RATE, format=['WAV']))
        assert item['non_audio_ids'][-1] == 34 and item['audio_positions'] == row['audio_positions']
        assert item['begin_audio'] == 1 and item['input_length'] == item['attended']
        transcriptions.append(item)
    assert chat['mel_sha256'] == [h for row in transcriptions for h in row['mel_sha256']]
    return dict(case=case, wav_sha256=[sha256(c.wav()).hexdigest() for c in clips],
                chat=chat, transcription_per_file=transcriptions)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    torch.set_num_threads(1)
    with torch.inference_mode():
        proc = prepare(args.cache)
        rows = [observe(proc, c) for c in CASES]
    evidence = dict(model=MODEL, revision=REVISION, python=platform.python_version(),
                    packages={k: version(k) for k in ('torch', 'numpy', 'transformers', 'mistral-common', 'soundfile')},
                    cases=rows)
    args.output.write_bytes((json.dumps(evidence, indent=2) + '\n').encode())
    print(f"Verified {len(rows)} chat requests and {sum(len(row['transcription_per_file']) for row in rows)} transcription inputs.")
