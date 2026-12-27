"""Check the historical download locations in memory. No cleanup and no network calls."""
import argparse
from collections import Counter
from hashlib import sha1, sha256
import json
from pathlib import Path
import subprocess

SELF = Path(__file__).resolve()
ROOT = SELF.parents[2]
HERE = SELF.parent
PIN = 'a80d5df70c630c8ef9ac71c0f85f061630dc530e'


def git(*args):
    return subprocess.check_output(['git', '--no-replace-objects', *args], cwd=ROOT)


def verify_downloads():
    data = json.loads(SELF.with_suffix('.json').read_bytes())
    rows = data['paths']
    assert data['commit'] == PIN
    assert sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest() == data['digest']
    locations = set()
    objects = {}
    groups = Counter()
    for name, (commit, path, oid, size) in rows.items():
        assert path.startswith('docs/public/labs/') and '..' not in Path(name).parts
        assert not Path(name).is_absolute()
        if (commit, path, oid) not in locations:
            git('merge-base', '--is-ancestor', commit, PIN)
            assert git('rev-parse', commit+':'+path).decode().strip() == oid
            locations.add((commit, path, oid))
        if oid not in objects:
            raw = git('cat-file', 'blob', oid)
            assert len(raw) == size and sha1(b'blob '+str(size).encode()+b'\0'+raw).hexdigest() == oid
            objects[oid] = size
        assert objects[oid] == size
        groups[name.split('/')[0] if '/' in name else 'top'] += size
    assert len(objects) == data['objects'] == 22
    assert len(rows) == 91 and sum(groups.values()) == data['bytes'] == 69300756
    print('Historical copies',len(rows),len(objects),sum(groups.values()),dict(groups))


def ranges(path, block, size, expected):
    h = sha256()
    lines = []
    with path.open('rb') as stream:
        while part := stream.read(block):
            h.update(part)
            lines.append(f'{len(lines)} {len(part)} {sha256(part).hexdigest()}\n')
        assert stream.tell() == size and h.hexdigest() == expected
    return len(lines), sha256(''.join(lines).encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--weights', type=Path, help='Optional complete Lab107 weight file')
    parser.add_argument('--test-clean', type=Path, help='Optional complete LibriSpeech test-clean archive')
    options = parser.parse_args()
    verify_downloads()
    if options.test_clean:
        expected = '39fde525e59672dc6d1551919b1478f724438a95aa55f874b576be21967e6c23'
        count, _ = ranges(options.test_clean,8388608,346663984,expected)
        assert count == 42
        print('Archive ranges',count,346663984,expected)
    if options.weights:
        source = HERE/'part16-video-record/weight-identity.json'
        raw = git('show', PIN+':'+source.relative_to(ROOT).as_posix())
        assert source.read_bytes() == raw
        info = json.loads(raw)
        count, key = ranges(options.weights,33554432,info['bytes'],info['sha256'])
        assert count == 127 and key == '2c22d5d00bdcf16a58c1194edd695ec2ed165ad22cd53f1cefb9fcfd8e984799'
        print('Weight ranges',count,info['bytes'],key)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    main()
