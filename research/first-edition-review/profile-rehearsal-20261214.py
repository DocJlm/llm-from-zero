"""Build private comparison copies of the affected files. Never change source or release inputs."""
from collections import Counter, defaultdict
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from zipfile import ZipFile
import argparse
import copy
import json
import re
import tempfile

from part17_reader_zip import ROOT, HERE, digest, read, write

scan = import_module('publication-content-20261214')


def hexd(data):
    return sha256(data).hexdigest().encode()


def masks(home):
    parent = {p for p in scan.local_paths(str(home.parent))}
    assert home.name.isascii() and len(home.name) > 0
    paths = scan.local_paths(str(home))
    assert all(any(p.startswith(q) for q in parent) for p in paths)
    return re.compile(b'|'.join(map(re.escape, paths)), re.I), len(home.name)


def replace_home(data, mask):
    pattern, length = mask
    def replace(match):
        return match.group()[:-length]+b'_'*length
    changed, count = pattern.subn(replace, data)
    assert len(data) == len(changed) and not pattern.search(changed)
    return changed, count


def compare(a, b, mask, mapping):
    expected, occurrences = replace_home(a, mask)
    for old, new in mapping.items():
        expected = expected.replace(old, new)
    assert b == expected and len(a) == len(b)
    return occurrences


def rewrite(items, direct, mask):
    # Never rewrite a digest without a matching member in this very archive.
    data = dict(items)
    changes = {}
    counts = Counter()
    for key, source in direct.items():
        assert hexd(items[key]).decode() == source
        data[key], n = replace_home(items[key], mask)
        assert n > 0
        counts['paths'] += n
    for _ in range(len(items)+1):
        affected = {hexd(items[k]):hexd(v) for k,v in data.items() if items[k] != v}
        assert not affected.keys() & affected.values()
        if changes == affected:
            break
        changes = affected
        for key, raw in items.items():
            new = replace_home(raw, mask)[0] if key in direct else raw
            for old, dest in changes.items():
                if old in new:
                    assert key.lower().endswith('.json')
                    new = new.replace(old, dest)
            data[key] = new
    else:
        raise ValueError('Circular references')
    for name, raw in items.items():
        edited = data[name]
        if edited == raw:
            counts['unchanged_members'] += 1
            continue
        counts['path_members' if name in direct else 'digest_only_members'] += 1
        assert compare(raw, edited, mask, changes) > 0 or name not in direct
        counts['digest_updates'] += sum(raw.count(old) for old in changes)
        assert not any(old in edited for old in changes)
        if name.endswith('.json'):
            before, after = json.loads(raw), json.loads(edited)
            assert shape(before) == shape(after)
            counts['json_verified'] += 1
    return data, changes, counts


def shape(obj):
    if isinstance(obj, list):
        return tuple(map(shape, obj))
    if isinstance(obj, dict):
        return {key:shape(value) for key, value in obj.items()}
    if isinstance(obj, str):
        return str
    return type(obj), obj


def repack(src, dest, direct, mask):
    with ZipFile(src) as archive:
        names = archive.namelist()
        assert len(set(names)) == len(names)
        records = {k:archive.read(k) for k in names}
        data, mapping, counts = rewrite(records, direct, mask)
        with ZipFile(dest, 'x') as out:
            out.comment = archive.comment
            for item in archive.infolist():
                out.writestr(copy.copy(item), data[item.filename])
        with ZipFile(dest) as reopened:
            assert reopened.namelist() == names and reopened.comment == archive.comment
            for name in names:
                raw = reopened.read(name)
                assert raw == data[name]
                assert not any(old in raw for old in mapping)
                assert not any(p in raw.lower() for p in scan.local_paths(str(Path.home())))
                if raw != records[name]:
                    compare(records[name], raw, mask, mapping)
    return counts, mapping


def review(stage, work):
    assert not work.is_relative_to(ROOT) and not work.is_relative_to(stage)
    folder, = stage.glob('pages-*/release')
    proof = read(HERE/'physical-check-20261214.json')['transport']['prepared']
    assert digest(folder.parent/'manifest.json') == proof['manifest_sha256']
    pack = read(work/'package-summary.json')
    assert pack['tree'] == proof['tree_deployed'] and pack['release'] == proof['trees']['release']
    assert pack['scanner'] == digest(Path(scan.__file__)) and not pack['uploaded']
    assert pack['physical'] == digest(HERE/'physical-check-20261214.json')
    chart = {k:v for v,k in (line.split('  ') for line in (ROOT/scan.SUMS).read_text().splitlines())}
    separate = {r['name']:r['path'] for r in read(folder.parent/'manifest.json')['release']}
    events = [json.loads(line) for line in (work/'package-locations.jsonl').read_bytes().splitlines()]
    jobs = defaultdict(dict)
    for event in events:
        if event['rule'] == 'local_profile':
            dest = 'release' if event['channel'].startswith('release') else 'pages'
            chain = event['member']
            assert len(chain) <= 1
            jobs[dest,event['root']][chain[0] if chain else None] = event['sha256']
    assert len(jobs) == 19 and sum(map(len,jobs.values())) == 43
    mask = masks(Path.home())
    output = Path(tempfile.mkdtemp(prefix='private-diff-', dir=work))
    hashes = {}
    totals = Counter()
    for (dest, rel), members in sorted(jobs.items()):
        source = folder.parent/dest/rel
        assert source.resolve().is_relative_to(folder.parent.resolve())
        target = output/dest/rel
        assert target.resolve().is_relative_to(output)
        target.parent.mkdir(exist_ok=True, parents=True)
        if rel.endswith('.zip'):
            assert digest(source) == chart[separate[rel] if dest=='release' else rel]
            counts, mapping = repack(source, target, members, mask)
            totals.update(counts)
            totals[dest+'_zips'] += 1
            for old, new in mapping.items():
                assert hashes.setdefault(old, new) == new
        else:
            assert dest == 'pages' and rel.endswith('.json') and set(members) == {None}
            a = source.read_bytes()
            assert hexd(a).decode() == members[None]
            b, n = replace_home(a, mask)
            assert n > 0 and shape(json.loads(a)) == shape(json.loads(b))
            with target.open('xb') as f:
                f.write(b)
            assert compare(a, target.read_bytes(), mask, {}) == n
            assert hashes.setdefault(hexd(a), hexd(b)) == hexd(b)
            totals['paths'] += n
            totals['loose_json'] += 1
        assert digest(source) != digest(target)
    assert totals['paths'] == 100 and totals['path_members'] == 40 and totals['loose_json'] == 3
    assert totals['pages_zips'] == 12 and totals['release_zips'] == 4
    report = dict(scanner=digest(Path(scan.__file__)), script=digest(Path(__file__)),
                  packages=digest(work/'package-summary.json'), changed_payload_pairs=len(hashes),
                  totals=totals, staged=False, published=False, original_inputs_changed=False)
    write(work/'profile-summary.json', report)
    print(totals, flush=True)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('work', type=Path)
    args = parser.parse_args()
    review(args.stage.resolve(), args.work.resolve())
