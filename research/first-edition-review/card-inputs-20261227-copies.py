"""Verify that the temporary duplicate inventory can be resolved at the saved Git revision."""
from collections import Counter
from pathlib import Path, PurePosixPath
import json
import subprocess

HERE = Path(__file__).resolve()
ROOT = HERE.parents[2]


def check():
    receipt = json.loads(HERE.with_suffix('.json').read_bytes())
    commit = receipt['revision']
    assert commit == '92f7644deb8a5702c85e1fbade9d9b4cbac8bf44'
    entries = receipt['sourcePaths']
    assert sorted(set(entries)) == entries and len(entries) == 1328
    rows = subprocess.check_output(
        ['git', 'ls-tree', '-rz', commit, '--', 'labs', 'research', 'docs/public'], cwd=ROOT)
    hashes = {}
    for item in rows.split(b'\0'):
        if not item:
            continue
        meta, path = item.split(b'\t', 1)
        mode, kind, oid = meta.split()
        if mode == b'100644' and kind == b'blob':
            hashes[path.decode()] = oid
    objects = [hashes[name] for name in entries]
    assert len(set(objects)) == len(objects)
    lines = subprocess.check_output(['git', 'cat-file', '--batch-check'], cwd=ROOT,
                                    input=b'\n'.join(objects) + b'\n').splitlines()
    lengths = []
    for oid, row in zip(objects, lines, strict=True):
        name, kind, size = row.split()
        assert oid == name and kind == b'blob'
        lengths.append(int(size))
    total = 0
    copies = Counter()
    positions = set()
    for folder, batch in receipt['underTmp'].items():
        subtotal = 0
        assert batch['files'] == len(batch['sources'])
        for relative, number in batch['sources'].items():
            key = PurePosixPath(folder) / relative
            assert not key.is_absolute() and '..' not in key.parts and key not in positions
            assert type(number) is int and 0 <= number < len(entries)
            positions.add(key)
            copies[number] += 1
            subtotal += lengths[number]
        assert subtotal == batch['bytes']
        total += subtotal
    assert len(copies) == len(entries)
    assert len(positions) == receipt['files'] == 5852
    assert total == receipt['bytes'] == 1163224364
    print(len(positions), len(objects), total)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    check()
