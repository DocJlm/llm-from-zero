"""Check identities, task labels, and both observed processor modes without dependencies."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import wave
from run import CASES, RATE, clips_for, layout

HERE = Path(__file__).resolve().parent
references = json.loads((HERE / 'reference.json').read_bytes())
observations = json.loads((HERE / 'processor-results.json').read_bytes())['cases']
assert references == [layout(c) for c in CASES]
expected = [
    (['A'], 375), (['A', 'B'], 750), (['A', 'B'], 375), (['B', 'A'], 375),
    (['A'], 375), (['A'], 375), (['A'], 750), (['A'], 750)
]
for ref, obs, (order, positions) in zip(references, observations, expected, strict=True):
    assert ref['case'] == obs['case']
    assert ref['total_audio_positions'] == obs['chat']['audio_positions'] == positions
    assert ref['reference_order'] == order
    clips = clips_for(ref['case'])
    assert len(clips) == obs['chat']['begin_audio'] == len(obs['transcription_per_file'])
    for clip, item, digest, tr in zip(clips, ref['files'], obs['wav_sha256'], obs['transcription_per_file'], strict=True):
        wav = clip.wav()
        assert sha256(wav).hexdigest() == digest
        with wave.open(BytesIO(wav)) as f:
            assert (f.getnchannels(), f.getframerate(), f.getsampwidth(), f.getnframes()) == (1, RATE, 2, item['samples'])
        assert tr['audio_positions'] == item['audio_positions']
        assert tr['shape'] == [item['chunks'], 128, 3000] and tr['begin_audio'] == 1
        assert tr['attended'] == tr['input_length'] == tr['audio_positions'] + len(tr['non_audio_ids'])
    chat = obs['chat']
    assert chat['attended'] == chat['input_length'] == positions + len(chat['non_audio_ids'])
by_case = {r['case']: r['chat'] for r in observations}
assert by_case['one-second']['mel_sha256'] == by_case['at-boundary']['mel_sha256']
assert by_case['past-boundary']['mel_sha256'] == by_case['silent-extension']['mel_sha256']
assert by_case['joined']['mel_sha256'] != by_case['reversed']['mel_sha256']
print('8 original cases, both task modes, PCM identities, padding and order checked.')
