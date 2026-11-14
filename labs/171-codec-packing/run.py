"""Pack finite indices using either fixed-width fields or a mixed-radix rank."""
from argparse import ArgumentParser
from math import log2

SEMANTIC = 8192
LEVELS = 21
DIMENSIONS = 36
STATES = SEMANTIC * LEVELS**DIMENSIONS
RANK_BITS = (STATES - 1).bit_length()
FIELD_BITS = (SEMANTIC - 1).bit_length() + DIMENSIONS * (LEVELS - 1).bit_length()


def encode(frame, mode):
    if len(frame) != DIMENSIONS + 1 or any(type(i) is not int for i in frame):
        raise ValueError('Expected one semantic integer and 36 acoustic integers.')
    semantic, *acoustic = frame
    if not 0 <= semantic < SEMANTIC or any(i < 0 or i >= LEVELS for i in acoustic):
        raise ValueError('Codebook index out of range.')
    if mode not in ('rank', 'fields'):
        raise ValueError('Unknown coding mode.')
    base = LEVELS if mode == 'rank' else 32
    result = semantic
    for index in acoustic:
        result = result * base + index
    return result


def decode(value, mode):
    if type(value) is not int or value < 0 or mode not in ('rank', 'fields'):
        raise ValueError('Expected a nonnegative integer and a known mode.')
    base = LEVELS if mode == 'rank' else 32
    acoustic = []
    for _ in range(DIMENSIONS):
        value, index = divmod(value, base)
        if index >= LEVELS:
            raise ValueError('Unused acoustic index.')
        acoustic.append(index)
    if value >= SEMANTIC:
        raise ValueError('Unused frame rank or semantic index.')
    return [value, *reversed(acoustic)]


def pack(frames, mode):
    if mode not in ('rank', 'fields'):
        raise ValueError('Unknown coding mode.')
    width = RANK_BITS if mode == 'rank' else FIELD_BITS
    stream = bytearray()
    buffer = bits = 0
    for frame in frames:
        buffer = (buffer << width) | encode(frame, mode)
        bits += width
        while bits >= 8:
            bits -= 8
            stream.append(buffer >> bits)
            buffer &= (1 << bits) - 1
    if bits:
        stream.append(buffer << (8 - bits))
    return bytes(stream)


def unpack(stream, count, mode):
    if type(count) is not int or count < 0 or mode not in ('rank', 'fields'):
        raise ValueError('Invalid frame count or coding mode.')
    width = RANK_BITS if mode == 'rank' else FIELD_BITS
    if len(stream) != (count*width+7)//8:
        raise ValueError('Unexpected byte length.')
    frames = []
    buffer = bits = 0
    for byte in stream:
        buffer = (buffer << 8) | byte
        bits += 8
        if bits >= width:
            bits -= width
            frames.append(decode(buffer >> bits, mode))
            buffer &= (1 << bits)-1
    if buffer != 0:
        raise ValueError('Nonzero trailing fill bits.')
    return frames


def sample_frames(count):
    return [[(7919*t) % SEMANTIC, *[(j+3*t) % LEVELS for j in range(DIMENSIONS)]] for t in range(count)]


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--frames', type=int, default=25, choices=range(0, 126), metavar='0..125')
    parser.add_argument('--mode', choices=['rank', 'fields'], default='rank')
    args = parser.parse_args()
    frames = sample_frames(args.frames)
    stream = pack(frames, args.mode)
    assert unpack(stream, len(frames), args.mode) == frames
    print(f'{len(frames)} frames, {len(frames)/12.5:g} seconds, {len(stream)} payload bytes.')
    print(f'Ideal alphabet capacity {log2(STATES):.5f} bits per frame; rank {RANK_BITS}, fields {FIELD_BITS}.')
