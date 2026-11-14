"""Check window accounting and deterministic PCM content without third-party packages."""
from itertools import product
import json
from pathlib import Path
from run import DELAYS, LENGTHS, PACKETS, STEP, TAIL, replay

HERE = Path(__file__).resolve().parent


def check():
    summaries = []
    for length, delay, extend in product(LENGTHS, DELAYS, (False, True)):
        baseline = None
        for packet in PACKETS:
            row = replay(length, delay, packet, extend)
            spans = [(w['start'], w['end'], w['sha256']) for w in row['windows']]
            if baseline is None:
                baseline = spans
            assert spans == baseline
            assert len(spans) == max(0, 1 + (length+row['appended_silence']-row['first_required'])//STEP)
            covered = min(length, spans[-1][1]) if spans else 0
            assert row['unwindowed_original_samples'] == length-covered
            assert row['marker_samples_in_windows'] == max(0, min(TAIL, covered-(length-TAIL)))
            if extend:
                assert covered == length
            summaries.append({k: v for k, v in row.items() if k != 'windows'} |
                             dict(window_count=len(spans), first_packet_sample=(
                                 row['windows'][0]['available_at_sample'] if spans else None)))
    assert replay(8999, 480, 'uneven')['marker_samples_in_windows'] == 0
    assert replay(9001, 480, 'uneven')['marker_samples_in_windows'] == 63
    assert replay(10279, 480, 'uneven')['marker_samples_in_windows'] == 0
    assert len(summaries) == 144
    return summaries


if __name__ == '__main__':
    assert check() == json.loads((HERE / 'reference.json').read_bytes())
    print('144 configurations; PCM identities, packet boundaries, tail and padding checked.')
