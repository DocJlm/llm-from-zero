"""Review the exact rehearsal tar and release assets. Never copy candidate text into a report."""
from collections import Counter, defaultdict
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import argparse
import json
import tarfile

from part17_reader_zip import ROOT, HERE, digest, read, write

check = import_module('publication-content-20261214')


def verify(rows, expected):
    keys = sorted([k, size, h] for k, (size, h) in rows.items())
    raw = json.dumps(keys, ensure_ascii=False, separators=(',', ':')).encode()
    assert expected == dict(files=len(rows), bytes=sum(r[1] for r in keys), sha256=sha256(raw).hexdigest())


def inspect(stage, work):
    proof = HERE/'physical-check-20261214.json'
    spec = read(proof)['transport']['prepared']
    assert spec['rehearsal'] and not spec['uploaded']
    archive = stage/'package'/spec['package']
    assert digest(archive) == spec['gzip_sha256']
    folder, = stage.glob('pages-*/release')
    manifest = folder.parent/'manifest.json'
    assert digest(manifest) == spec['manifest_sha256']
    routes = read(manifest)['release']
    assert {r['name'] for r in routes} == {p.name for p in folder.iterdir()}
    labs = {}
    for line in (ROOT/check.SUMS).read_text(encoding='utf-8').splitlines():
        h, path = line.split('  ')
        assert path not in labs
        labs[path] = h
    assert len(labs) == 198
    assert not work.is_relative_to(ROOT) and not work.is_relative_to(stage)
    work.mkdir(exist_ok=True, parents=True)
    homes = check.local_paths(str(Path.home()))
    counts, sizes = defaultdict(Counter), defaultdict(Counter)
    flagged = defaultdict(Counter)
    locations = defaultdict(set)
    objects = defaultdict(set)
    same = Counter()
    clips = {(x['bytes'], x['sha256']):x['id'] for x in read(ROOT/check.LAB)['files']}
    remaining = 0

    def walk(raw, channel, path, chain=()):
        nonlocal remaining
        group = channel+('_member' if chain else '')
        h = sha256(raw).hexdigest()
        where = chain[-1] if chain else path
        flags = []
        if (len(raw), h) in clips:
            flags.append((clips[len(raw), h], None))
        special = check.inv.classify(where.replace('\\', '/'))
        if special:
            flags.append(('name_'+special, None))
        fmt = check.archive_type([where], raw)
        if fmt:
            assert len(chain) < 7
            for name, size, data in check.entries(fmt, raw):
                remaining -= size
                assert remaining >= 0 and len(data) == size
                walk(data, channel, path, chain+(name,))
        else:
            fmt, matches = check.scan_text(raw, homes)
            flags.extend(matches)
        counts[group][fmt] += 1
        sizes[group][fmt] += len(raw)
        for rule, line in flags:
            flagged[group][rule] += 1
            locations[group,rule].add(path)
            objects[group,rule].add(h)
            note = dict(channel=group, root=path, member=chain, sha256=h, rule=rule, line=line)
            events.write(json.dumps(note)+'\n')
        if not chain:
            assert path not in rows
            rows[path] = (len(raw), h)
            if path.endswith('.zip'):
                key = path if channel == 'site' else remote[path]
                assert labs.pop(key) == h
                same[channel] += 1

    with (work/'package-locations.jsonl').open('w', encoding='utf-8') as events:
        rows = {}
        with tarfile.open(archive, 'r:gz') as tf:
            for entry in tf:
                assert entry.isfile() and entry.size <= 128*1024**2
                remaining = 2*1024**3
                with tf.extractfile(entry) as f:
                    data = f.read()
                assert len(data) == entry.size
                walk(data, 'site', entry.name)
        verify(rows, spec['tree_deployed'])
        print('Site verified', len(rows), flush=True)
        rows = {}
        remote = {r['name']:r['path'] for r in routes}
        for name in remote:
            remaining = 2*1024**3
            walk((folder/name).read_bytes(), 'release', name)
        verify(rows, spec['trees']['release'])
    assert not labs and same == {'site':169, 'release':29}
    stats = [dict(group=k, rule=r, top_paths=len(locations[k,r]), distinct_payloads=len(objects[k,r]),
                  files=flagged[k][r]) for k,r in sorted(locations)]
    result = dict(physical=digest(proof), script=digest(Path(__file__)), scanner=digest(Path(check.__file__)),
                  tree=spec['tree_deployed'], release=spec['trees']['release'], packages=same,
                  counts=counts, bytes=sizes, findings=stats, uploaded=False)
    write(work/'package-summary.json', result)
    print('Release verified', len(rows), flush=True)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('work', type=Path)
    args = parser.parse_args()
    inspect(args.stage.resolve(), args.work.resolve())
