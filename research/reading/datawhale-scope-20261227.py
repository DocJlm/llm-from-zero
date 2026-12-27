"""Inspect path-level evidence within a frozen author commit. No reading credit is generated."""
import argparse
from collections import Counter, defaultdict
from importlib import import_module
import json
from pathlib import Path

T = import_module('datawhale-texts-20261227')
B = T.BOOKS
PIN = '574b1d4a58bd96c2546300ab5d071a6eea88dde4'
SELF = Path(__file__).resolve()
OUT = T.MANIFEST / (SELF.stem + '.json')
NONE = 'no-direct-note'


def counted(k, item, records):
    statuses = set()
    for rec, file, line in records:
        assert rec['read_scope'], (file, line)
        for field in ('blob_sha', 'bytes', 'sha256'):
            if field in rec and item.get(field) is not None:
                assert rec[field] == item[field], (k, field, file, line)
        if rec['status'] == B.FULL:
            assert rec.get('observation') or all(rec.get(f) for f in
                ('knowledge_points', 'writing_observations', 'technical_caveats')), (file, line)
        statuses.add(rec['status'])
    if len(statuses) > 1:
        statuses.discard('partial')
    assert len(statuses) <= 1, (k, statuses)
    return next(iter(statuses), NONE)


def collect():
    # Reuse the historical parser. Do not update its reference revision on disk.
    B.PIN = PIN
    groups, docs = B.sources()
    rows, nlogs = B.logs(docs)
    files = {(r, f['path']): f for r, d in docs.items() for f in d['files']}
    assert sum(len(d['files']) for d in docs.values()) == len(files)
    assert set(rows) <= files.keys()
    status = {k: counted(k, v, rows.get(k, ())) for k, v in files.items()}
    categories = defaultdict(Counter)
    repos = defaultdict(Counter)
    activities = Counter()
    isolated = []
    for (r, p), mark in sorted(status.items()):
        ext = T.suffix(p)
        family = 'text' if ext in T.TYPES else 'notebook' if ext == '.ipynb' else 'other'
        categories[family][mark] += 1
        repos[r][mark] += 1
        if B.named_task(p):
            activities[mark] += 1
        if mark == 'partial':
            isolated.append([r, p, [[f, i] for _, f, i in rows[r, p]]])

    books = B.frozen('research/manifests/datawhale-notebooks-20261227.json')
    texts = B.frozen('research/manifests/datawhale-texts-20261227.json')
    assert categories['text'] == texts['direct']
    assert categories['notebook'] == books['notebooks']['status']
    assert activities == books['namedTasks']['status']
    # Check that both path sets still match. A repeated exercise is only one file.
    indexes = {}
    for r, bundle in books['sources'].items():
        assert docs[r]['commit'] == bundle['commit']
        for f in bundle['files']:
            k = r, f['path']
            assert k not in indexes and status[k] == f['status']
            assert f['namedTask'] == B.named_task(k[1])
            indexes[k] = f
    assert set(indexes) == {k for k in files if T.suffix(k[1]) == '.ipynb' or B.named_task(k[1])}
    overlap = sum(f['namedTask'] and T.suffix(k[1]) == '.ipynb' for k, f in indexes.items())
    assert overlap == books['namedTasks']['overlap']

    extra = {}
    for export, source, mark in texts['literalCopies']:
        matches = [(r, p) for r, p in files if p == export and status[r, p] == NONE]
        assert len(matches) == 1
        k, = matches
        target = k[0], source
        assert status[target] == mark and k not in extra
        assert files[k]['blob_sha'] == files[target]['blob_sha']
        extra[k] = {'sameBlob': source, 'sourceStatus': mark}
    assert len(extra) == categories['text'][NONE]
    math = B.frozen('research/reading/datawhale-entries-20261227-math.json')
    r = math['repository']
    assert docs[r]['commit'] == math['commit']
    for p, ref in math['entries'].items():
        k = r, p
        assert status[k] == 'non_tutorial' and k not in extra
        assert files[k]['blob_sha'] == ref['blob'] and files[k]['bytes'] == ref['bytes']
        assert [[f, i] for _, f, i in rows[k]] == ref['previous']
        extra[k] = {'alsoRead': 'datawhale-entries-20261227-math.md'}
    assert sum(map(sum, (c.values() for c in categories.values()))) == len(files)
    summary = dict(author=PIN, program=B.sha(SELF.read_bytes()), loaders={
        Path(m.__file__).name: B.sha(Path(m.__file__).read_bytes()) for m in (B, T)},
        logFiles=nlogs, matchedLines=sum(map(len, rows.values())), directPaths=len(rows),
        pathCount=len(files), statuses=Counter(status.values()), families=categories,
        repeatedPaths=sum(len(x)>1 for x in rows.values()),
        partialWithOther=sum(status[k]!='partial' and any(o['status']=='partial' for o,_,_ in x)
                             for k,x in rows.items()),
        partialOnly=isolated, namedTasks=activities, overlap=overlap, bookOrNamedTask=len(indexes),
        literalExports=len(texts['literalCopies']), additionalMathReadings=len(math['entries']),
        repositories={r: dict(group=groups[r], commit=docs[r]['commit'], counts=repos[r])
                      for r in docs}, assignedReading=False)
    return summary, status, rows, extra


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run without -O')
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument('--write', action='store_true')
    actions.add_argument('--find', nargs=2, metavar=('REPOSITORY', 'PATH'))
    args = parser.parse_args()
    summary, status, rows, extra = collect()
    raw = (json.dumps(summary, sort_keys=True, ensure_ascii=False, indent=2)+'\n').encode()
    if args.write:
        OUT.write_bytes(raw)
    else:
        assert OUT.read_bytes() == raw, 'Snapshot mismatch'
    if args.find:
        key = tuple(args.find)
        if key not in status:
            parser.error('No such path in the selected upstream snapshots')
        report = dict(author=PIN, upstream=summary['repositories'][key[0]]['commit'],
                      repository=key[0], path=key[1], status=status[key],
                      notes=[[f, n, o['status'], o['read_scope']] for o, f, n in rows.get(key, ())],
                      additional=extra.get(key))
    else:
        report = {k: summary[k] for k in ('pathCount','matchedLines','directPaths','families','repeatedPaths')}
    print(json.dumps(report, ensure_ascii=False, indent=2))
