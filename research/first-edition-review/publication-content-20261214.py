"""Read one full local history without checkout, extraction, uploads or displaying matching text."""
from collections import Counter, defaultdict
from hashlib import sha1, sha256
from importlib import import_module
from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile, ZipFile
import argparse
import json
import os
import re
import subprocess
import tarfile
import tempfile

from part17_reader_zip import ROOT, HERE, digest, read, write

inv = import_module('public-inputs-20261214')
REV = '985a96d152d767efa52a9cbbe63f2851ce5dc709'
ZIPS = ('.zip', '.whl')
TARS = ('.tar', '.tgz', '.tar.gz', '.tar.bz2', '.tar.xz')
LAB = 'labs/114-multimodal-evidence/material-b-v1/material-review-v2.json'
SUMS = 'docs/public/labs/archive-checksums.txt'
ROUTES = 'scripts/pages-downloads.json'


def inventory(work):
    inv.REV = REV
    git = inv.git
    assert git('rev-parse', '--is-shallow-repository').strip() == b'false'
    assert git('rev-parse', REV+'^{commit}').decode().strip() == REV
    active, seen, modes = inv.paths()
    print('Paths', len(active), len(seen), modes, flush=True)
    blobs, stats = inv.sizes()
    commits = git('rev-list', REV).decode().splitlines()
    assert len(commits) == len(set(commits)) == stats['objects']['commit']
    assert set(blobs) == set().union(*seen.values())
    print('Objects', stats['objects'], 'blob bytes', sum(blobs.values()), flush=True)
    listing = dict(revision=REV, active=active, seen={k: sorted(v) for k,v in seen.items()},
                   commits=commits, blobs=blobs)
    cache = work/'inventory.json'
    cache.write_bytes(json.dumps(listing, ensure_ascii=False, separators=(',', ':')).encode())
    print('Inventory', digest(cache), flush=True)


# Match only recognisable forms. Capture offsets, never the candidate strings.
RULES = {
    'private_key_header': (b'-----begin ', rb'-----begin [a-z0-9 -]{0,45}private key-----'),
    'provider_shape': ((b'ghp_', b'gho_', b'github_pat_', b'sk-', b'akia', b'asia', b'hf_'),
                       rb'(?<![a-z0-9])(?:gh[po]_[a-z0-9]{32,}|github_pat_[a-z0-9_]{40,}|'
                       rb'sk-(?:proj-)?[a-z0-9_-]{32,}|(?:akia|asia)[a-z0-9]{16}\b|hf_[a-z0-9]{30,})'),
    'literal_assignment': ((b'key', b'token', b'password', b'secret', b'passwd'),
                           rb'(?<![a-z0-9])(?:api[_-]?key|access[_-]?token|auth[_-]?token|'
                           rb'client[_-]?secret|secret[_-]?key|password|passwd|token)["\x27]?'
                           rb'[ \t]{0,12}[:=][ \t]{0,12}["\x27]?[a-z0-9_./+=!@$%-]{16,}'),
    'bearer_literal': (b'bearer', rb'\bbearer[ \t]{1,8}[a-z0-9_.+=/-]{18,}'),
    'url_userinfo': (b'://', rb'[a-z]{2,10}://[^\s/:@#?]{1,96}:[^\s/@#?]{1,192}@'),
}
CHECKS = [(name, (terms,) if isinstance(terms, bytes) else terms, re.compile(pattern))
          for name, (terms, pattern) in RULES.items()]


def local_paths(home):
    if not home or len(home) < 5:
        raise ValueError('No local home path')
    base = home.replace('\\', '/').lower().encode()
    return tuple(sorted({base, base.replace(b'/', b'\\'), base.replace(b'/', b'\\\\')}))


def scan_text(data, homes):
    if data.startswith((b'\xff\xfe', b'\xfe\xff')):
        codec = 'utf-16'
    elif b'\0' in data[:8192]:
        return 'binary', []
    else:
        codec = 'utf-8'
    try:
        text = data.decode(codec)
    except UnicodeDecodeError:
        return 'undecodable', []
    lower = text.encode().lower() if codec == 'utf-16' else data.lower()
    del text
    hits = []
    for name, terms, rule in CHECKS:
        if any(term in lower for term in terms):
            match = rule.search(lower)
            if match:
                hits.append((name, lower.count(b'\n', 0, match.start())+1))
    offsets = [p for path in homes if (p := lower.find(path)) >= 0]
    if offsets:
        hits.append(('local_profile', lower.count(b'\n', 0, min(offsets))+1))
    return codec, hits


def batch(work, listing):
    keys = listing['commits'] + list(listing['blobs'])
    with tempfile.TemporaryFile(dir=work) as requests:
        requests.write(('\n'.join(keys)+'\n').encode())
        requests.seek(0)
        with subprocess.Popen(['git', '--no-optional-locks', 'cat-file', '--batch', '--buffer'],
                              cwd=ROOT, stdin=requests, stdout=subprocess.PIPE) as proc:
            try:
                for i, expected in enumerate(keys):
                    oid, kind, n = proc.stdout.readline().strip().decode().split()
                    assert oid == expected and kind == ('blob' if oid in listing['blobs'] else 'commit')
                    size = int(n)
                    assert size <= 128*1024**2
                    if kind == 'blob':
                        assert size == listing['blobs'][oid]
                    raw = proc.stdout.read(size)
                    assert len(raw) == size and proc.stdout.read(1) == b'\n'
                    checksum = sha1(f'{kind} {size}\0'.encode())
                    checksum.update(raw)
                    assert checksum.hexdigest() == oid
                    yield oid, kind, raw
                    del raw
                    if (i+1) % 5000 == 0:
                        print(i+1, '/', len(keys), flush=True)
                assert not proc.stdout.read(1)
                assert proc.wait() == 0
            finally:
                if proc.poll() is None:
                    proc.kill()


def fixed_json(listing, path):
    key = listing['active'][path]
    return json.loads(inv.git('cat-file', 'blob', key))


def routes(listing):
    lines = inv.git('cat-file', 'blob', listing['active'][SUMS]).decode().splitlines()
    expected = {}
    for line in lines:
        h, path = line.split('  ')
        assert path not in expected and path.startswith('labs/') and path.endswith('.zip')
        expected[path] = ('site', h, None)
    spec = fixed_json(listing, ROUTES)
    for label, members in spec.items():
        assert label in ('release', 'history')
        for item in members:
            path = item['path']
            if label == 'history':
                assert path not in expected
            else:
                assert expected[path] == ('site', item['sha256'], None)
            expected[path] = (label, item['sha256'], item['bytes'])
    by_oid = defaultdict(list)
    for path, target in expected.items():
        by_oid[listing['active']['docs/public/'+path]].append(target)
    assert {'docs/public/'+path for path in expected} == {
        path for path in listing['active'] if path.startswith('docs/public/') and path.endswith('.zip')}
    return by_oid


def archive_type(names, raw):
    if any(n.lower().endswith(ZIPS) for n in names) or raw.startswith((b'PK\x03\x04', b'PK\x05\x06')):
        return 'zip'
    if any(n.lower().endswith(TARS) for n in names) or raw[257:262] == b'ustar':
        return 'tar'
    return None


def entries(fmt, raw):
    if fmt == 'zip':
        with ZipFile(BytesIO(raw)) as z:
            for info in z.infolist():
                if info.is_dir():
                    continue
                assert info.file_size <= 128*1024**2 and not info.flag_bits & 1
                assert (info.external_attr >> 16) & 0o170000 != 0o120000
                yield info.filename, info.file_size, z.read(info)
    else:
        with tarfile.open(fileobj=BytesIO(raw), mode='r:*') as t:
            for info in t:
                if info.isdir():
                    continue
                assert info.isfile() and info.size <= 128*1024**2
                with t.extractfile(info) as f:
                    yield info.name, info.size, f.read()


class Review:
    def __init__(self, work, listing):
        self.listing = listing
        self.homes = local_paths(str(Path.home()))
        self.names = defaultdict(list)
        self.current = defaultdict(list)
        for path, keys in listing['seen'].items():
            for key in keys:
                self.names[key].append(path)
        for path, key in listing['active'].items():
            self.current[key].append(path)
        clips = fixed_json(listing, LAB)['files']
        assert len(clips) == 2
        self.want = {(r['bytes'], r['sha256']): r['id'] for r in clips}
        self.lengths = {r['bytes'] for r in clips}
        self.clips = defaultdict(Counter)
        self.audio = defaultdict(set)
        self.expected = routes(listing)
        self.checked = Counter()
        self.types = defaultdict(Counter)
        self.sizes = defaultdict(Counter)
        self.archives = defaultdict(Counter)
        self.alerts = defaultdict(Counter)
        self.depth = 0
        self.events = (work/'locations.jsonl').open('w', encoding='utf-8')

    def visit(self, oid, kind, raw):
        active = self.current.get(oid, [])
        self.remaining = 2*1024**3
        self.scope = 'commit' if kind == 'commit' else ('current' if active else 'past_only')
        self.oid = oid
        self.locations = self.names.get(oid, [])
        self.labels = self.expected.get(oid, [])
        if self.labels:
            h = sha256(raw).hexdigest()
            for label, expected, n in self.labels:
                assert h == expected and (n is None or n == len(raw))
                self.checked[label] += 1
        self.inspect(raw, ())

    def record(self, chain, rule, line):
        scope = self.scope + ('_member' if chain else '')
        self.alerts[scope][rule] += 1
        record = dict(object=self.oid, scope=scope, member=chain, rule=rule, line=line)
        self.events.write(json.dumps(record)+'\n')

    def inspect(self, raw, chain):
        scope = self.scope + ('_member' if chain else '')
        names = [chain[-1]] if chain else self.locations
        if len(raw) in self.lengths:
            clip = self.want.get((len(raw), sha256(raw).hexdigest()))
            if clip:
                self.clips[scope][clip] += 1
                self.audio[scope].add(self.oid)
                self.record(chain, clip, None)
        fmt = archive_type(names, raw)
        if fmt:
            self.types[scope][fmt] += 1
            self.sizes[scope][fmt] += len(raw)
            self.archives[scope][fmt] += 1
            assert len(chain) < 7
            try:
                self.depth = max(self.depth, len(chain)+1)
                for path, size, data in entries(fmt, raw):
                    self.remaining -= size
                    assert self.remaining >= 0 and size == len(data)
                    member = chain+(path,)
                    flag = inv.classify(path.replace('\\', '/'))
                    if flag:
                        self.record(member, 'name_'+flag, None)
                    self.inspect(data, member)
            except (BadZipFile, tarfile.ReadError, EOFError) as exc:
                self.record(chain, 'unreadable_'+type(exc).__name__, None)
            return
        codec, hits = scan_text(raw, self.homes)
        self.types[scope][codec] += 1
        self.sizes[scope][codec] += len(raw)
        for rule, line in hits:
            self.record(chain, rule, line)

    def summary(self):
        a = self.listing['active']
        assert self.checked == {'site':169, 'release':29, 'history':20}
        assert sum(self.types['current'].values()) == len(set(a.values()))
        assert sum(self.types['commit'].values()) == len(self.listing['commits'])
        assert sum(sum(self.types[k].values()) for k in ('current', 'past_only')) == len(self.names)
        assert sum(sum(self.sizes[k].values()) for k in ('current', 'past_only')) == sum(self.listing['blobs'].values())
        copies = {}
        for scope, ids in self.audio.items():
            copies[scope] = dict(objects=len(ids), active_paths=sum(len(self.current[k]) for k in ids),
                                 historical_paths=len(set().union(*(self.names[k] for k in ids))))
        return dict(revision=REV, script=digest(Path(__file__)), inventory_script=digest(Path(inv.__file__)),
                    git=inv.git('--version').decode().strip(), paths=len(a), union_paths=len(self.listing['seen']),
                    versions=sum(map(len, self.listing['seen'].values())), manifest_oids={k:a[k] for k in (SUMS, ROUTES, LAB)},
                    packages_by_path=self.checked, rules=list(RULES)+['local_profile'], counts=self.types,
                    bytes=self.sizes, containers=self.archives, deepest_container=self.depth,
                    hits=self.alerts, audio=self.clips, audio_locations=copies,
                    extracted_to_disk=False, published=False)


def run(work):
    listing = read(work/'inventory.json')
    assert listing['revision'] == REV
    review = Review(work, listing)
    with review.events:
        for oid, kind, raw in batch(work, listing):
            try:
                review.visit(oid, kind, raw)
            except Exception as e:
                print('Review interrupted', oid, type(e).__name__, flush=True)
                raise
            del raw
    report = review.summary()
    write(work/'summary.json', report)
    print('Complete', report['packages_by_path'], flush=True)


def cli():
    if not __debug__:
        raise RuntimeError('Assertions required')
    os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_NO_REPLACE_OBJECTS='1')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path, help='private temporary directory outside this checkout')
    parser.add_argument('--index', action='store_true')
    parser.add_argument('--check-index', metavar='SHA256')
    args = parser.parse_args()
    work = args.work.resolve()
    assert not work.is_relative_to(ROOT)
    work.mkdir(exist_ok=True, parents=True)
    if args.check_index:
        assert not args.index and digest(work/'inventory.json') == args.check_index
    else:
        inventory(work)
    if not args.index:
        run(work)


if __name__ == '__main__':
    cli()
