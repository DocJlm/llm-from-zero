"""Check references in an isolated copy of the reader inputs. No staging, Git edits or publication."""
from collections import Counter, defaultdict
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from zipfile import ZipFile
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

from part17_reader_zip import ROOT, HERE, digest, read, write

scan = import_module('publication-content-20261214')
profile = import_module('profile-rehearsal-20261214')
PIN = '3ee8ac6ccf97e1876ad60c4388b103445a9176bd'
SCOPE = ['docs', 'scripts', 'tests', 'publishing', 'LICENSE.md', 'THIRD_PARTY_NOTICES.md',
         'README.md', 'package.json', 'package-lock.json']


def inputs(work, dest):
    os.environ.update(GIT_NO_REPLACE_OBJECTS='1', GIT_NO_LAZY_FETCH='1')
    listing = scan.inv.git('ls-tree', '-rlz', PIN, '--', *SCOPE)
    names, sizes = defaultdict(list), {}
    for line in listing.rstrip(b'\0').split(b'\0'):
        attrs, rel = line.split(b'\t',1)
        mode, kind, oid, size = attrs.decode().split()
        assert mode in {'100644','100755'} and kind == 'blob'
        destfile = dest/rel.decode()
        assert destfile.resolve().is_relative_to(dest)
        names[oid].append(destfile)
        sizes[oid] = int(size)
    assert not dest.exists()
    dest.mkdir()
    for oid, kind, raw in scan.batch(work, dict(commits=[], blobs=sizes)):
        for file in names[oid]:
            file.parent.mkdir(parents=True, exist_ok=True)
            with file.open('xb') as f:
                f.write(raw)
    return dict(tree_listing_sha256=sha256(listing).hexdigest(), files=sum(map(len, names.values())),
                unique=len(sizes), bytes=sum(sizes[k]*len(v) for k,v in names.items()))


def verify_copy(snapshot, items, trial, info):
    listing = scan.inv.git('ls-tree', '-rlz', PIN, '--', *SCOPE)
    assert sha256(listing).hexdigest() == info['tree_listing_sha256']
    current = {}
    for line in listing.rstrip(b'\0').split(b'\0'):
        attrs, rel = line.split(b'\t', 1)
        mode, kind, oid, size = attrs.decode().split()
        current[rel.decode()] = oid
    assert items.keys() <= current.keys()
    assert len(current) == info['files']
    maps, counts = {}, Counter()
    mask = profile.masks(Path.home())

    def add(a, b, category):
        assert a != b
        old = sha256(a).hexdigest()
        new = sha256(b).hexdigest()
        assert maps.setdefault(old, new) == new
        counts[category] += 1

    for rel, key in current.items():
        src = snapshot/rel
        original = src.read_bytes()
        assert scan.sha1(b'blob '+str(len(original)).encode()+b'\0'+original).hexdigest() == key
        dst = trial/rel
        assert dst.resolve().is_relative_to(trial)
        dst.parent.mkdir(exist_ok=True, parents=True)
        with dst.open('xb') as out:
            out.write(items[rel].read_bytes() if rel in items else original)
        if rel not in items:
            continue
        if rel.endswith('.zip'):
            with ZipFile(src) as a, ZipFile(dst) as b:
                assert a.namelist() == b.namelist() and len(set(a.namelist())) == len(a.namelist())
                delta = {}
                for k in a.namelist():
                    x,y = a.read(k),b.read(k)
                    if x != y:
                        add(x,y,'members')
                        delta[profile.hexd(x)] = profile.hexd(y)
                for k in a.namelist():
                    x,y = a.read(k),b.read(k)
                    if x != y:
                        counts['paths'] += profile.compare(x, y, mask, delta)
                    else:
                        assert not any(old in y for old in delta)
            add(original, dst.read_bytes(), 'packages')
        else:
            changed = dst.read_bytes()
            counts['paths'] += profile.compare(original, changed, mask, {})
            add(original, changed, 'loose')
    assert counts == {'members':59, 'paths':100, 'packages':16, 'loose':3}
    assert len(maps) == 71
    return maps, counts


def command(root, *args):
    p = subprocess.run(args, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=360)
    if p.returncode:
        raise RuntimeError(f'Local check failed in {args[0]} with status {p.returncode}')
    return sha256(p.stdout).hexdigest()


def regenerate(trial, base, plan, separate):
    base_info = base/'original-notices.json'
    if not base_info.exists():
        command(base/'snapshot', sys.executable, '-B', '-X', 'utf8', 'scripts/experiment-notices.py',
                '--report', str(base_info))
    before = read(base_info)
    meta = trial/scan.ROUTES
    assert before['plan'] == digest(meta) and before['checksums'] == digest(trial/scan.SUMS)
    updates = 0
    for item in plan['release']:
        path = trial/'docs/public'/item['path']
        h = digest(path)
        if h != item['sha256']:
            assert path.name in separate
            updates += 1
            item.update(sha256=h, bytes=path.stat().st_size)
    assert updates == 4
    write(meta, plan)
    script = "import {writeZipChecksums} from './scripts/build-zip-checksums.mjs'; await writeZipChecksums()"
    command(trial, 'node', '--input-type=module', '-e', script)
    report = trial/'notices.json'
    cmd = [sys.executable, '-B', '-X', 'utf8', 'scripts/experiment-notices.py']
    command(trial, *cmd, '--write', '--report', str(report))
    command(trial, *cmd)
    after = read(report)
    assert before['history'] == after['history'] and len(after['history']) == 20
    assert len(before['active']) == len(after['active']) == 198
    assert before['counts'] == after['counts'] and before['wheels'] == after['wheels']
    changed, evidence = [], []
    for a,b in zip(before['active'], after['active'], strict=True):
        assert a['path'] == b['path']
        if a != b:
            changed.append(b['path'])
            if a.get('evidence') != b.get('evidence'):
                evidence.append(b['path'])
            assert {k:v for k,v in a.items() if k not in ('bytes','sha256','evidence')} == {
                k:v for k,v in b.items() if k not in ('bytes','sha256','evidence')}
            assert set(a['evidence']) == set(b['evidence'])
    assert len(changed) == 16
    return dict(updated_attachments=updates, updated_active=changed, altered_evidence=evidence,
                original=before['outputs'], revised=after['outputs'], active=198, historical=20,
                checksums=after['checksums'], plan=after['plan'])

def references(trial, changed, history):
    hex64 = re.compile(rb'[a-fA-F0-9]{64}')
    totals, hits = Counter(), Counter()
    locations = defaultdict(set)
    homes = scan.local_paths(str(Path.home()))

    def visit(rel, names, data, depth):
        fmt = scan.archive_type(names, data)
        group = 'member' if depth else 'file'
        totals[group] += 1
        if fmt:
            assert depth < 7
            totals['containers'] += 1
            for name, size, child in scan.entries(fmt, data):
                assert size == len(child)
                visit(rel, [name], child, depth+1)
        else:
            if b'\0' in data[:8192]:
                totals['binary'] += 1
                return
            if any(home in data.lower() for home in homes):
                hits['profile_paths'] += 1
                locations['profile_paths'].add(rel)
            for match in hex64.finditer(data):
                h = match.group().decode().lower()
                if h in changed:
                    hits[group] += 1
                    locations[group].add(rel)
                    refs.write(json.dumps([rel, names[0], h])+'\n')

    with (trial/'remaining.jsonl').open('x', encoding='utf8') as refs:
        for item in sorted(trial.rglob('*')):
            if not item.is_file():
                continue
            rel = item.relative_to(trial).as_posix()
            if rel in ('notices.json','remaining.jsonl') or rel in history:
                continue
            visit(rel, [rel], item.read_bytes(), 0)
    return dict(read=totals, occurrences=hits, top_paths={k:sorted(v) for k,v in locations.items()})


def run(work, base, copies):
    snap = base/'snapshot'
    proof = read(base/'inputs.json')
    plan = read(snap/scan.ROUTES)
    separate = {Path(r['path']).name:r['path'] for r in plan['release']}
    history = {'docs/public/'+r['path'] for r in plan['history']}
    items = {}
    for path in sorted(copies.rglob('*')):
        if path.is_file():
            rel = path.relative_to(copies)
            assert rel.parts[0] in ('pages', 'release') and not path.is_symlink()
            name = separate[path.name] if rel.parts[0] == 'release' else rel.as_posix().split('/', 1)[1]
            items['docs/public/'+name] = path
    assert len(items) == 19 and not items.keys() & history
    trial = Path(tempfile.mkdtemp(dir=base, prefix='trial-'))
    print('Trial', trial.name, flush=True)
    mapping, counts = verify_copy(snap, items, trial, proof)
    print('Verified', counts, flush=True)
    evidence = regenerate(trial, base, plan, separate)
    for name in (scan.SUMS, scan.ROUTES, 'docs/public/notices/experiment-packages.txt'):
        old, new = digest(snap/name), digest(trial/name)
        assert old != new and old not in mapping
        mapping[old] = new
    write(base/(trial.name+'-map.json'), mapping)
    print('Rebuilt notices and indexes', flush=True)
    findings = references(trial, mapping, history)
    print('Reference counts', findings['occurrences'], flush=True)
    result = dict(revision=PIN, script=digest(Path(__file__)), scanner=digest(Path(scan.__file__)),
                  comparison=digest(Path(profile.__file__)), input_scope=SCOPE, inputs=proof,
                  checked=counts, notices=evidence, prior_digests=len(mapping), remaining=findings,
                  node=subprocess.check_output(['node','--version']).decode().strip(), published=False)
    write(base/'outer.json', result)


def cli():
    if not __debug__:
        raise RuntimeError('Assertions required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('copies', type=Path, help='private-diff directory from profile-rehearsal')
    parser.add_argument('--prepare', action='store_true')
    parser.add_argument('--resume', type=Path)
    args = parser.parse_args()
    work, copies = args.work.resolve(), args.copies.resolve()
    assert not work.is_relative_to(ROOT) and copies.parent == work and copies.name.startswith('private-diff-')
    if args.resume:
        base = args.resume.resolve()
        assert base.parent == work and base.name.startswith('check-profile-')
    else:
        base = Path(tempfile.mkdtemp(dir=work, prefix='check-profile-'))
        print('Private scratch', base.name, flush=True)
        result = inputs(work, base/'snapshot')
        write(base/'inputs.json', result)
        print(result, flush=True)
    if not args.prepare:
        run(work, base, copies)


if __name__ == '__main__':
    cli()
