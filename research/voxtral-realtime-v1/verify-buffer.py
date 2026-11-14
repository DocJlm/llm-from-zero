"""Replay the pinned vLLM CPU buffering generator with real tokenizer and supplied feedback."""
import argparse
import ast
import asyncio
from hashlib import sha256
from importlib.metadata import version
from itertools import cycle, product
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
from mistral_common.audio import Audio
from mistral_common.protocol.instruct.chunk import RawAudio
from mistral_common.protocol.transcription.request import StreamingMode, TranscriptionRequest
from mistral_common.tokens.tokenizers.mistral import MistralTokenizer

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'labs/170-stream-tail'))
from run import DELAYS, LENGTHS, PACKETS, RATE, STEP, recording, replay

manifest = json.loads((ROOT / 'research/manifests/voxtral-realtime-serving-20261114.json').read_bytes())
source = ROOT / manifest['snapshot']
for name in ('tekken.json', 'vllm--model_executor--models--voxtral_realtime.py'):
    assert sha256((source/name).read_bytes()).hexdigest() == manifest['files'][name]['sha256']
tokenizer = MistralTokenizer.from_file(str(source/'tekken.json'))
config = tokenizer.instruct_tokenizer.audio_encoder.audio_config
assert config.transcription_delay_ms == 480 and config.n_left_pad_tokens == 32


def upstream_generator():
    # Execute the exact class and generator, leaving GPU engine construction outside the probe.
    path = source / 'vllm--model_executor--models--voxtral_realtime.py'
    tree = ast.parse(path.read_bytes())
    buffer = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'VoxtralRealtimeBuffer')
    owner = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'VoxtralRealtimeGeneration')
    generator = next(n for n in owner.body if getattr(n, 'name', None) == 'buffer_realtime_audio')
    constant = next(n for n in tree.body if isinstance(n, ast.Assign) and any(
        getattr(t, 'id', '') == '_PRE_ALLOCATE_BUFFER_SIZE_IN_S' for t in n.targets))
    import __future__
    namespace = dict(np=np, asyncio=asyncio, Audio=Audio, TranscriptionRequest=TranscriptionRequest,
                     RawAudio=RawAudio, StreamingMode=StreamingMode, TokensPrompt=dict,
                     VLLM_ENGINE_ITERATION_TIMEOUT_S=3,
                     cached_tokenizer_from_config=lambda _: SimpleNamespace(
                         mistral=tokenizer, instruct=tokenizer.instruct_tokenizer))
    module = ast.Module(body=[constant, buffer, generator], type_ignores=[])
    exec(compile(module, str(path), 'exec', flags=__future__.annotations.compiler_flag), namespace)
    return namespace['buffer_realtime_audio'].__func__


async def observe(generate, length, delay, packet, extend):
    expected = replay(length, delay, packet, extend)
    pcm = np.asarray(recording(length), dtype=np.float32) / 32768
    pcm = np.pad(pcm, (0, expected['appended_silence']))
    arrived = 0

    async def packets():
        nonlocal arrived
        for size in cycle(PACKETS[packet]):
            start = arrived
            arrived = min(arrived+size, len(pcm))
            yield pcm[start:arrived]
            if arrived == len(pcm):
                break

    config.transcription_delay_ms = delay
    feedback = asyncio.Queue()
    seen = []
    async for prompt in generate(None, packets(), feedback, None):
        audio, channel = prompt['multi_modal_data']['audio']
        assert channel is None and len(seen) < len(expected['windows'])
        predicted = expected['windows'][len(seen)]
        assert arrived == predicted['available_at_sample']
        ids = prompt['prompt_token_ids']
        if not seen:
            pad = config.n_left_pad_tokens * STEP
            assert np.all(audio[:pad] == 0)
            assert ids == [1] + [32] * (32 + delay//80), ids
            audio = audio[pad:]
        else:
            assert ids == [1000+len(seen)]
        assert np.array_equal(audio, pcm[predicted['start']:predicted['end']])
        actual_hash = sha256((audio*32768).astype('<i2').tobytes()).hexdigest()
        assert actual_hash == predicted['sha256']
        seen.append(dict(arrived=arrived, window_sha256=actual_hash, ids=ids))
        # A deterministic stand-in for the previous engine output, never a predicted word.
        feedback.put_nowait([1000+len(seen)])
    assert len(seen) == len(expected['windows'])
    return dict(samples=length, delay_ms=delay, packet=packet, extend=extend, windows=seen)


async def main():
    generate = upstream_generator()
    results = []
    try:
        for args in product(LENGTHS, DELAYS, PACKETS, (False, True)):
            results.append(await observe(generate, *args))
    finally:
        config.transcription_delay_ms = 480
    return dict(scope='Original vLLM generator and real tokenizer, end-of-iterator input, injected feedback, no model/server/socket.',
                mistral_common=version('mistral-common'), numpy=version('numpy'),
                source_sha256=manifest['files']['vllm--model_executor--models--voxtral_realtime.py']['sha256'],
                cases=results)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = asyncio.run(main())
    args.output.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(len(result['cases']), 'cases;', sum(len(r['windows']) for r in result['cases']), 'actual generator yields.')
