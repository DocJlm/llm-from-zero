"""Create two non-speech PCM16 examples. Only B has one extra zero-valued sample."""
from hashlib import sha256
import io
import json
from pathlib import Path
import struct
import sys
import wave


def pair():
    # Three short, fading bursts of noise. Integer arithmetic fixes all samples.
    signal = [0] * 15759
    seed = 73
    for start, length in [(1200, 2100), (5800, 3100), (13780, 1979)]:
        for i in range(length):
            seed = (1664525 * seed + 1013904223) % (2**32)
            jitter = (seed >> 17) - 16384
            signal[start+i] = jitter * (length-i) // length
    yield 'a', signal
    yield 'b', signal + [0]


def files():
    for key, data in pair():
        buffer = io.BytesIO()
        with wave.open(buffer, 'wb') as f:
            f.setparams((1, 2, 16000, 0, 'NONE', 'not compressed'))
            f.writeframes(struct.pack(f'<{len(data)}h', *data))
        yield f'edge-{key}.wav', buffer.getvalue()


def catalog():
    # Same time intervals for both traces. A's absent final point is never read.
    names = ['样本 A · 15759 点', '样本 B · 15760 点']
    rows = []
    for (name, raw), (key, data), label in zip(files(), pair(), names, strict=True):
        peaks = [max(map(abs, data[i*15760//96:(i+1)*15760//96])) for i in range(96)]
        rows.append(dict(id=key, label=label, file=name, rate=16000, samples=len(data),
                         sha256=sha256(raw).hexdigest(), peaks=peaks))
    assert rows[0]['peaks'] == rows[1]['peaks']
    return rows


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('python boundary.py <新建目录名>')
    dest = Path(sys.argv[1])
    dest.mkdir()
    for name, raw in files():
        (dest / name).write_bytes(raw)
    (dest / 'clips.json').write_bytes((json.dumps(catalog(), ensure_ascii=False, indent=2) + '\n').encode())
