"""Check the two original formats at bit, byte, alphabet and empty-stream boundaries."""
from hashlib import sha256
import json
from run import DIMENSIONS, FIELD_BITS, RANK_BITS, SEMANTIC, STATES, decode, encode, pack, sample_frames, unpack

assert (RANK_BITS, FIELD_BITS) == (172, 193)
observations = []
for mode, width in [('rank', RANK_BITS), ('fields', FIELD_BITS)]:
    for count in (0, 1, 2, 7, 8, 13, 25, 125):
        frames = sample_frames(count)
        payload = pack(frames, mode)
        assert unpack(payload, count, mode) == frames
        assert len(payload) == (count*width+7)//8
        observations.append(dict(mode=mode, frames=count, bytes=len(payload), sha256=sha256(payload).hexdigest()))
    extremes = [[0]+[0]*DIMENSIONS, [SEMANTIC-1]+[20]*DIMENSIONS]
    assert unpack(pack(extremes, mode), 2, mode) == extremes
    for frame in [[0]+[21]*DIMENSIONS, [SEMANTIC]+[0]*DIMENSIONS, [0]*DIMENSIONS]:
        try:
            encode(frame, mode)
        except ValueError:
            continue
        raise AssertionError('Invalid frame accepted')
for invalid, mode in [(STATES, 'rank'), (21, 'fields'), (-1, 'rank')]:
    try:
        decode(invalid, mode)
    except ValueError:
        continue
    raise AssertionError('Invalid code accepted')
for stream, count in [(b'', 1), (bytes(22), 0), (bytes(21)+b'\x01', 1)]:
    try:
        unpack(stream, count, 'rank')
    except ValueError:
        continue
    raise AssertionError('Invalid payload accepted')
print(json.dumps(observations, indent=2))
