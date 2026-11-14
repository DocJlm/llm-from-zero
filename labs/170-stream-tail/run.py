"""Account for a finite 16 kHz recording delivered to the Realtime 2602 audio buffer."""
import argparse
from array import array
from hashlib import sha256
from itertools import cycle
import json
import sys

RATE = 16000
STEP = 1280
LOOK_BACK = 840
LOOK_AHEAD = 40
DELAYS = (240, 480, 960, 2400)
PACKETS = {'20ms': (320,), 'uneven': (157, 509, 1283), '4096bytes': (2048,)}
LENGTHS = (8999, 9000, 9001, 10279, 10280, 16001)
TAIL = 64


def recording(length):
    """A quiet opening with one square-wave pulse at the very end."""
    if length < TAIL:
        raise ValueError('The recording must contain the full tail.')
    pulse = array('h', [4096 if i % 16 < 8 else -4096 for i in range(TAIL)])
    return array('h', [0]) * (length - TAIL) + pulse


def pcm_hash(samples):
    little = samples[:]
    if sys.byteorder != 'little':
        little.byteswap()
    return sha256(little.tobytes()).hexdigest()


def minimum_extension(length, first):
    if length <= first:
        return first - length
    return (first - length) % STEP


def replay(length, delay, packet, extend=False):
    if delay not in DELAYS or packet not in PACKETS:
        raise ValueError('Unknown delay or packet schedule')
    audio = recording(length)
    first = delay * RATE // 1000 + STEP + LOOK_AHEAD
    silence = minimum_extension(length, first) if extend else 0
    audio.extend(array('h', [0]) * silence)
    arrived = start = covered = packets = 0
    end = first
    windows = []
    for size in cycle(PACKETS[packet]):
        packets += 1
        arrived = min(len(audio), arrived + size)
        while end <= arrived:
            window = audio[start:end]
            windows.append(dict(start=start, end=end, available_at_sample=arrived,
                                packet=packets, sha256=pcm_hash(window)))
            covered = min(end, length)
            start = end - LOOK_AHEAD - LOOK_BACK
            end += STEP
        if arrived == len(audio):
            break
    return dict(samples=length, delay_ms=delay, packet=packet, extend=extend,
                recording_sha256=pcm_hash(audio[:length]), appended_silence=silence,
                first_required=first, packets=packets, windows=windows,
                unwindowed_original_samples=length-covered,
                marker_samples_in_windows=max(0, covered-(length-TAIL)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--samples', type=int, choices=LENGTHS, default=9001)
    parser.add_argument('--delay', type=int, choices=DELAYS, default=480)
    parser.add_argument('--packet', choices=PACKETS, default='20ms')
    parser.add_argument('--extend', action='store_true')
    args = parser.parse_args()
    print(json.dumps(replay(args.samples, args.delay, args.packet, args.extend), indent=2))
