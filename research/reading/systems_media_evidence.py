"""Bind per-image observations to the fixed systems corpus. Never infer a review from a hash."""
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha1, sha256
from io import BytesIO
import json
from pathlib import Path
import posixpath
import re
from urllib.parse import unquote

from PIL import Image

D = Path(__file__).resolve().parent
ROOT = D.parents[1]
MAN = D.parent/'manifests'
TABLE = D/'systems-corpus-media-audit.jsonl'
COVERAGE = D/'systems-corpus-coverage-audit.jsonl'
MAP = D/'systems-media-map-20261213.json'
COOKBOOK = [f'cookbook-{s}-20261213.jsonl' for s in ('semantic', 'retrieval', 'finetuning', 'figures')]


def read(p):
    return json.loads(p.read_bytes())


def rows(p):
    return [json.loads(line) for line in p.read_bytes().splitlines() if line.strip()]


def digest(raw):
    return sha256(raw).hexdigest()


def blob(raw):
    return sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()


def picture(raw):
    with Image.open(BytesIO(raw)) as im:
        im.load()
        assert getattr(im, 'n_frames', 1) == 1
        return dict(size=list(im.size), encoding=im.format, bytes=len(raw), sha256=digest(raw))


def local(r):
    base = (ROOT/'.references'/r['repository']).resolve()
    p = (base/r['path']).resolve()
    assert p.is_relative_to(base)
    return p


@lru_cache(None)
def tree(repo):
    frozen = read(MAN/(repo.replace('/', '--')+'.json'))
    assert frozen['tree_complete']
    return (dict(commit=frozen['commit'], license_reported=frozen.get('license_reported')),
            {x['path']: x for x in frozen['files']})


def original(r):
    version, files = tree(r['repository'])
    assert r['commit'] == version['commit']
    assert all(r[k] == files[r['path']][k] for k in ('bytes', 'blob_sha')), r['path']


def verified(r):
    original(r)
    raw = local(r).read_bytes()
    assert len(raw) == r['bytes'] and blob(raw) == r['blob_sha'], r['path']
    if r.get('sha256'):
        assert digest(raw) == r['sha256']
    return raw


def anchors(raw, path, target):
    if path.endswith('.ipynb'):
        chunks = enumerate(''.join(cell['source']) for cell in json.loads(raw)['cells'])
    else:
        chunks = [(None, raw.decode('utf-8-sig'))]
    for cell, chunk in chunks:
        for j, line in enumerate(chunk.splitlines(), 1):
            links = re.findall(r'!\[[^\]]*\]\(([^)]+)\)', line)
            links += re.findall(r"""<img\b[^>]*?\bsrc=["']([^"']+)["']""", line, re.I)
            for url in links:
                if '://' in url or url.startswith(('//', 'data:')):
                    continue
                part = unquote(url.strip().strip('<>').split('#')[0].split('?')[0])
                resolved = posixpath.normpath(posixpath.join(posixpath.dirname(path), part)).lstrip('/')
                if resolved == target:
                    yield dict(path=path, cell=cell, line=j)


def progress(files, table):
    frozen = read(MAP)
    todo = {i for i, r in table.items() if r['reading_status'] == 'unrecorded'}
    known = {pair['pending'] for pair in frozen['matching_blobs']}
    groups = frozen['unrecorded_grouped_by_blob']
    grouped = [i for clusters in groups.values() for cluster in clusters for i in cluster]
    assert set(grouped).isdisjoint(known) and len(grouped) == len(set(grouped))
    assert set(grouped) | known == todo and len(todo) == frozen['unrecorded']
    done = set()
    for file in files:
        for note in rows(D/file):
            i = note['row']
            assert i in todo and i not in done and note['path'] == table[i]['path']
            assert note['role'] and note['note'].strip()
            done.add(i)
    return dict(notes={f: digest((D/f).read_bytes()) for f in files}, paths=len(done),
                outside=len(todo-done), by_repository=dict(sorted(Counter(
                    table[i]['repository'] for i in todo-done).items())),
                groups_without_supplement={role: sum(not done.intersection(g) for g in clusters)
                                           for role, clusters in groups.items()},
                remaining_aliases=sorted(i for clusters in groups.values() for g in clusters
                                         if done.intersection(g) for i in g if i not in done),
                same_as_prior_unmapped=sorted(known-done))


class Corpus:
    def __init__(self):
        if not __debug__:
            raise RuntimeError('Run without -O')
        assert digest(TABLE.read_bytes()) == read(MAP)['input_sha256']
        self.media = dict(enumerate(rows(TABLE), 1))
        self.documents = {(r['repository'], r['path']): r for r in rows(COVERAGE)}
        self.used = {}
        self.repos = set()

    def document(self, repo, path):
        r = self.documents[repo, path]
        b = verified(r)
        old = rows(D/r['ledger'])[r['ledger_line']-1]
        assert all(r[k] == old[k] for k in ('commit', 'path'))
        assert old['status'] == r['reading_status']
        self.repos.add(repo)
        self.used[repo, path] = dict(repository=repo, path=path, sha256=digest(b), ledger=r['ledger'],
                                     line=r['ledger_line'], prior=r['reading_status'])
        return b

    def review(self, filename, previous, representatives=None):
        preferred = representatives or {}
        notes = rows(D/filename)
        stats = progress([*previous, filename], self.media)
        known = {p['pending']: p['known'] for p in read(MAP)['matching_blobs']}
        groups = defaultdict(list)
        for note in notes:
            i = note['row']
            r = self.media[i]
            original(r)
            self.repos.add(r['repository'])
            groups[r['blob_sha']].append(i)
        images = []
        for oid, ids in groups.items():
            chosen = preferred.get(ids[0], ids[0])
            base = self.media[chosen]
            assert base['blob_sha'] == oid
            self.repos.add(base['repository'])
            im = picture(verified(base))
            locations = []
            for i in ids:
                r = self.media[i]
                assert r['bytes'] == im['bytes']
                for other in known.get(i, []):
                    original(self.media[other])
                    assert self.media[other]['blob_sha'] == oid
                refs = []
                for ref in r.get('source_references', []):
                    path = ref['path']
                    src = self.document(r['repository'], path)
                    matched = list(anchors(src, path, r['path']))
                    assert matched, (i, path, r['path'])
                    refs.extend(matched)
                locations.append(dict(row=i, refs=refs, matching_earlier_rows=known.get(i, [])))
            images.append(dict(representative=chosen, blob=oid, **im, locations=locations))
        return dict(inputs={repo: tree(repo)[0] for repo in sorted(self.repos)},
                    helper=digest(Path(__file__).read_bytes()), table=digest(TABLE.read_bytes()),
                    sources=list(self.used.values()), images=images, progress=stats)
