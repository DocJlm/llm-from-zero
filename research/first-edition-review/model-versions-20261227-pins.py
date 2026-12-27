"""Locate model source revision strings in the recorded author tree. No remote access."""
from collections import defaultdict, Counter
from importlib import import_module
from pathlib import Path
from urllib.parse import urlsplit
import json
import re
import subprocess

base = import_module('model-versions-20261227')
pattern = re.compile(rb'(?<![a-f0-9])[a-f0-9]{40}(?![a-f0-9])')
commit = re.compile(r'/(?:blob|tree|resolve|commit|raw)/([0-9a-f]{40})(?:/|$)')


def git(*args):
    return subprocess.check_output(['git', *args], cwd=base.ROOT)


def sources():
    rows = defaultdict(list)
    data = git('show', base.PIN+':'+base.CATALOG.relative_to(base.ROOT).as_posix())
    for page in json.loads(data):
        if page['kind'] != 'model':
            continue
        for i, source in enumerate(page['sources'], 1):
            u = urlsplit(source['url'])
            if u.netloc not in ('github.com', 'huggingface.co'):
                continue
            match = commit.search(u.path)
            if not match:
                continue
            owner = u.path[1:match.start()]
            key = (u.netloc, owner, match[1])
            rows[key].append((page['slug'], i))
            hints = re.findall(r'(?<![a-zA-Z0-9])[0-9a-f]{7,40}(?![a-zA-Z0-9])', str(source['version']))
            if hints:
                assert any(match[1].startswith(s) for s in hints), (key, hints)
    return rows


def blobs(section):
    files = git('ls-tree', '-r', '-z', base.PIN, 'research/' + section + '/')
    files = [f.split(b'\t', 1) for f in files.split(b'\0') if f.endswith((b'.json',b'.jsonl',b'.md'))]
    with subprocess.Popen(['git','cat-file','--batch'], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, cwd=base.ROOT) as proc:
        for header, name in files:
            oid = header.split()[2]
            proc.stdin.write(oid + b'\n')
            proc.stdin.flush()
            value, kind, size = proc.stdout.readline().split()
            assert value == oid and kind == b'blob'
            data = proc.stdout.read(int(size))
            assert proc.stdout.read(1) == b'\n'
            yield name.decode(), data
        proc.stdin.close()
        assert proc.wait() == 0


def main():
    rows = sources()
    by_oid = defaultdict(list)
    for key in rows:
        by_oid[key[2].encode()].append(key)
    assert sum(map(len,rows.values())) == 212 and len(by_oid) == 189
    hits = defaultdict(list)
    for section in ('manifests', 'reading'):
        for name, data in blobs(section):
            for oid in set(pattern.findall(data)).intersection(by_oid):
                for key in by_oid[oid]:
                    together = key[1].lower().encode() in data.lower()
                    hits[key].append((name,together))
        print(section, len(hits), sum(any(t for _, t in rr) for rr in hits.values()), flush=True)
    classes = Counter()
    for key in sorted(rows):
        result = hits.get(key, [])
        both = [n for n, b in result if b]
        status = 'both' if both else 'revision' if result else 'unlocated'
        classes[status] += 1
        if status != 'both':
            print(status, key, rows[key], result[:2])
    print('groups',len(rows),'units',sum(map(len,rows.values())), 'ids',len(by_oid),dict(classes))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('enable assertions')
    main()
