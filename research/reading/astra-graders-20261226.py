"""Check finite set bounds for the classroom exercise. Uses no report inputs or model responses."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json

SELF = Path(__file__).resolve()


def interval(total, left, right):
    assert 0 <= left <= total and 0 <= right <= total
    return range(max(left, right), min(total, left + right) + 1)


def exhaustive(limit):
    groups = tables = 0
    for total in range(limit + 1):
        outcomes = defaultdict(set)
        for overlap in range(total + 1):
            for left_only in range(total - overlap + 1):
                for right_only in range(total - overlap - left_only + 1):
                    tagged = overlap + left_only + right_only
                    outcomes[overlap + left_only, overlap + right_only].add(tagged)
                    tables += 1
        assert len(outcomes) == (total + 1)**2
        for (left, right), found in outcomes.items():
            assert found == set(interval(total, left, right))
        groups += len(outcomes)
    return dict(limit=limit, groups=groups, tables=tables)


def exercise():
    all_cards = set(range(1000))
    left = set(range(21))
    rows = []
    for k in range(22):
        right = set(range(k)) | set(range(21, 46 - k))
        assert len(right) == 25
        union = left | right
        counts = [len(left & right), len(left - right), len(right - left), len(all_cards - union)]
        assert counts == [k, 21 - k, 25 - k, 954 + k]
        assert sum(counts) == 1000 and len(union) == 46 - k
        rows.append(counts + [len(union)])
    assert {row[-1] for row in rows} == set(interval(1000, 21, 25))
    return dict(program=sha256(SELF.read_bytes()).hexdigest(), data='constructed', exhaustive=exhaustive(8),
                columns=['both', 'left_only', 'right_only', 'neither', 'union'], rows=rows)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    print(json.dumps(exercise(), indent=2))
