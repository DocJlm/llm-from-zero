"""Construct two original chimes and count their positions in Voxtral 2507."""
import argparse
from array import array
from dataclasses import dataclass
from io import BytesIO
import json
import sys
import wave

RATE = 16000
CHUNK = 30 * RATE
PULSE = 1280
PERIOD = {'A': 40, 'B': 20}
CASES = ('one-second', 'two-files', 'joined', 'reversed', 'before-boundary',
         'at-boundary', 'past-boundary', 'silent-extension')


@dataclass
class Clip:
    samples: array

    def wav(self):
        pcm = self.samples[:]
        if sys.byteorder != 'little':
            pcm.byteswap()
        buffer = BytesIO()
        with wave.open(buffer, 'wb') as file:
            file.setparams((1, 2, RATE, 0, 'NONE', 'not compressed'))
            file.writeframes(pcm.tobytes())
        return buffer.getvalue()


def chime(name):
    period = PERIOD[name]
    samples = array('h', [0]) * RATE
    for i in range(PULSE):
        samples[1600 + i] = 4096 if i % period < period // 2 else -4096
    return samples


def clips_for(case):
    if case not in CASES:
        raise ValueError(f'Unknown case {case!r}')
    a, b = chime('A'), chime('B')
    if case == 'one-second':
        return [Clip(a)]
    if case == 'two-files':
        return [Clip(a), Clip(b)]
    if case in ('joined', 'reversed'):
        return [Clip(a + b if case == 'joined' else b + a)]
    lengths = {'before-boundary': CHUNK - 1, 'at-boundary': CHUNK,
               'past-boundary': CHUNK + 1, 'silent-extension': 2 * CHUNK}
    return [Clip(a + array('h', [0]) * (lengths[case] - len(a)))]


def read_chimes(samples):
    """Count sign changes in each uninterrupted pulse to identify A and B."""
    names = []
    start = None
    for index, sample in enumerate(samples):
        if sample and start is None:
            start = index
        if not sample and start is not None:
            segment = samples[start:index]
            changes = sum((a > 0) != (b > 0) for a, b in zip(segment, segment[1:]))
            names.append({63: 'A', 127: 'B'}.get(changes, '?'))
            start = None
    if start is not None:
        raise ValueError('The input ends inside a pulse.')
    return names


def layout(case):
    rows = []
    for clip in clips_for(case):
        n = len(clip.samples)
        chunks = (n + CHUNK - 1) // CHUNK
        rows.append(dict(samples=n, padded_samples=chunks * CHUNK, chunks=chunks,
                         mel_frames=chunks * 3000, encoder_positions=chunks * 1500,
                         audio_positions=chunks * 375, chimes=read_chimes(clip.samples)))
    return dict(case=case, files=rows, total_audio_positions=sum(row['audio_positions'] for row in rows),
                reference_order=[name for row in rows for name in row['chimes']])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', choices=CASES)
    args = parser.parse_args()
    print(json.dumps([layout(c) for c in ([args.case] if args.case else CASES)], indent=2))
