"""Read-only map from temporary Lab153 and Lab161 copies to a private author commit."""
from hashlib import sha1, sha256
from pathlib import Path
import argparse
import subprocess

ROOT = Path(__file__).resolve().parents[2]
PIN = '69c29f1b3a3c88e4d777fe5b538463cbe2cc6c7c'
LAB = 'labs/153-beat-preservation/data-v1'
REF = 'labs/161-shop-count/reference-run'
COPIES = (
    'tmp/beat-preservation-core-v1/portable/153-beat-preservation/data-v1',
    'tmp/beat-preservation-core-v1/portable/rebuilt-data',
    'tmp/beat-preservation-recovery-v1/portable/153-beat-preservation/data-v1',
    'tmp/beat-preservation-recovery-v1/portable/fresh-workflow/data',
)
SAME = {
    'predictions problems worlds': (
        'controls-v1/blank-row',
        'controls-v1/missing-answer',
        'controls-v1/missing-file',
        'controls-v1/wrong-answer',
        'controls-v1/wrong-predicate',
    ),
    'answers problems worlds': (
        'controls-v1/boolean-prediction',
        'controls-v1/extra-prediction',
        'controls-v1/wrong-prediction',
    ),
    'answers predictions problems worlds': (
        'controls-v1/boolean-score',
        'controls-v1/drop-image-separators',
        'controls-v1/duplicate-JSON-key',
        'controls-v1/extra-file',
        'controls-v1/fake-training-scores',
        'controls-v1/lossless-norm-claim',
        'controls-v1/NaN',
        'controls-v1/numeric-overflow',
        'controls-v1/small-denominator',
        'controls-v1/source-identity',
        'controls-v1/wrong-teacher',
        'restored-v1/outputs/fresh',
        'restored-v1/reference-run',
    ),
    'answers predictions worlds': (
        'controls-v1/boolean-token',
        'controls-v1/duplicate-input',
        'controls-v1/split-leak',
    ),
    'answers predictions': (
        'controls-v1/fully-consistent-new-world',
    ),
    'answers predictions problems': (
        'controls-v1/pair-reassignment',
        'controls-v1/wrong-shop',
    ),
}


def git(*args):
    return subprocess.check_output(['git', '--no-replace-objects', *args], cwd=ROOT)


def objects(path, digest, count):
    assert git('rev-parse', PIN + ':' + path).decode().strip() == digest
    result = {}
    for row in git('ls-tree', '-rz', digest).split(b'\0')[:-1]:
        header, name = row.split(b'\t')
        assert header.startswith(b'100644 blob ')
        result[name.decode()] = header.split()[-1].decode()
    assert len(result) == count
    return result


def entries():
    data = objects(LAB, '0fbb6a15041b1036997caf3bd04129c913fe183f', 6953)
    for name, oid in data.items():
        full_only = name.endswith('.wav') or name in (
            'manifest.json', 'split.json', 'tasks.jsonl', 'worlds.jsonl')
        bases = COPIES[:2] if full_only else COPIES
        yield LAB + '/' + name, oid, [base + '/' + name for base in bases]
    ref = objects(REF, '75f9bc0dfc86be84b5df0904e96b41302b993453', 8)
    for stem in ('answers', 'predictions', 'problems', 'worlds'):
        name = stem + '.jsonl'
        paths = ['tmp/shop-count-cpu-v1/' + base + '/' + name
                 for keys, bases in SAME.items() if stem in keys.split() for base in bases]
        yield REF + '/' + name, ref[name], paths


def verify(missing):
    totals = {LAB: [0, 0], REF: [0, 0]}
    seen = set()
    summary = sha256()
    with subprocess.Popen(['git', '--no-replace-objects', 'cat-file', '--batch'], cwd=ROOT,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as cat:
        for source, oid, copies in entries():
            cat.stdin.write(oid.encode() + b'\n')
            cat.stdin.flush()
            obj, kind, size = cat.stdout.readline().split()
            assert obj.decode() == oid and kind == b'blob'
            data = cat.stdout.read(int(size))
            assert cat.stdout.read(1) == b'\n'
            assert sha1(b'blob ' + size + b'\0' + data).hexdigest() == oid
            digest = sha256(data).hexdigest()
            counter = totals[LAB if source.startswith(LAB + '/') else REF]
            for name in copies:
                assert name not in seen and name.startswith('tmp/') and '..' not in Path(name).parts
                seen.add(name)
                summary.update(f'{name}\t{source}\t{digest}\n'.encode())
                if missing:
                    path = ROOT / name
                    assert not path.exists() and not path.is_symlink(), name
                counter[0] += 1
                counter[1] += len(data)
        cat.stdin.close()
        assert cat.wait() == 0
    assert totals == {LAB: [26268, 188895562], REF: [93, 85708404]}, totals
    assert summary.hexdigest() == '89288f5687f6b4686e0c2c363e822f611771f1e9ad9189e910ccae03fbd41065'
    print(totals, summary.hexdigest())


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('enable assertions')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--missing', action='store_true', help='also check former copies are absent')
    parser.add_argument('--list', action='store_true', help='print old path, source at PIN and object ID')
    args = parser.parse_args()
    if args.list:
        for src, blob, paths in entries():
            for old in paths:
                print(old, PIN + ':' + src, blob, sep='\t')
    else:
        verify(args.missing)
