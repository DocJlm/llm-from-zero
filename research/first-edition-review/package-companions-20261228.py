"""Reproduce four offline ZIP updates from the private pre-change revision.

With --write, start on that clean revision with the four ZIPs materialized.
Without arguments, compare a checkout (or its sparse HEAD) with the originals.
No archive is extracted or executed.
"""
import argparse
from copy import copy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
from subprocess import check_output
from zipfile import ZipFile

BASE = '32a8ecf1d32a512f1b481bdb7eb2a81a713a0788'
ROOT = Path(__file__).resolve().parents[2]
PLAN = 'scripts/pages-downloads.json'
INDEX = 'docs/.vitepress/notice-versions.json'
RECORDED = 'docs/.vitepress/recorded-paths.json'
NOTICE = 'THIRD_PARTY_NOTICES.md'
CASES = {
    'labs/154-star-surface/star-surface-workflow-v1.zip': ('154-star-surface/PACKAGE_MANIFEST.json', 'members'),
    'labs/155-doorway-world/doorway-assets-v1.zip': ('manifest.json', 'files'),
    'labs/155-doorway-world/doorway-evaluation-v1.zip': ('155-doorway-world/PACKAGE_MANIFEST.json', 'members'),
    'labs/156-reservation-translation/translation-source-v1.zip': ('package-manifest.json', 'files'),
}


def original(name, rev=BASE):
    return check_output(['git', 'show', rev+':'+name], cwd=ROOT)


def current(name):
    f = ROOT/name
    return f.read_bytes() if f.is_file() else original(name, 'HEAD')


def digest(b):
    return sha256(b).hexdigest()


def render(data):
    return (json.dumps(data, ensure_ascii=False, indent=2)+'\n').encode()


def check(z, manifest, field):
    names = z.namelist()
    obj = json.loads(z.read(manifest))
    assert render(obj) == z.read(manifest)
    rows = obj[field]
    keys = [str(PurePosixPath(manifest).parent / row['path']) for row in rows]
    assert len(set(names)) == len(names) == len(keys)+1
    assert set(keys) == set(names)-{manifest}
    for name, entry in zip(keys, rows, strict=True):
        raw = z.read(name)
        assert (len(raw), digest(raw)) == (entry['bytes'], entry['sha256']), name
    return obj


def revise(raw, manifest, field, notice):
    license_path = str(PurePosixPath(manifest).with_name('BOOK-LICENSE.txt'))
    target = str(PurePosixPath(manifest).with_name(NOTICE))
    out = BytesIO()
    with ZipFile(BytesIO(raw)) as old:
        assert target not in old.namelist() and old.read(license_path) == original('LICENSE.md')
        data = check(old, manifest, field)
        rows = data[field]
        [lic] = [r for r in rows if r['path']=='BOOK-LICENSE.txt']
        new = dict(lic, path=NOTICE, bytes=len(notice), sha256=digest(notice))
        if 'source' in new:
            assert new['source'] == 'LICENSE.md'
            new['source'] = NOTICE
        rows.insert(rows.index(lic)+1, new)
        with ZipFile(out, 'w') as dest:
            dest.comment = old.comment
            infos = old.infolist()
            assert infos[0].header_offset == 0
            for idx, entry in enumerate(infos):
                clone = copy(entry)
                if entry.filename == manifest:
                    dest.writestr(clone, render(data), compresslevel=9)
                    continue
                # Preserve even compressed payloads, including the embedded archives.
                end = infos[idx+1].header_offset if idx+1 < len(infos) else old.start_dir
                assert entry.header_offset < end
                clone.header_offset = out.tell()
                out.write(raw[entry.header_offset:end])
                dest.filelist.append(clone)
                dest.NameToInfo[clone.filename] = clone
                dest.start_dir = out.tell()
            added = copy(old.getinfo(license_path))
            added.filename = added.orig_filename = target
            dest.writestr(added, notice, compresslevel=9)
        with ZipFile(out) as updated:
            assert updated.namelist() == old.namelist()+[target]
            assert updated.read(target) == notice
            assert check(updated, manifest, field) == data
            for key in old.namelist():
                if key != manifest:
                    assert old.read(key) == updated.read(key), key
            print(manifest, 'unchanged', len(rows)-1, 'members now', len(updated.namelist()))
    return out.getvalue(), target


def main(write):
    notice = original(NOTICE)
    assert current(NOTICE) == notice and current('LICENSE.md') == original('LICENSE.md')
    plan = json.loads(original(PLAN))
    assert render(plan) == original(PLAN)
    versions = []
    pending = {RECORDED:original(RECORDED)}
    for path, (manifest, field) in CASES.items():
        name = 'docs/public/'+path
        [entry] = [e for e in plan['release'] if e['path']==path]
        raw = original(name)
        previous = digest(raw)
        assert (entry['bytes'], entry['sha256']) == (len(raw), previous)
        revised, member = revise(raw, manifest, field, notice)
        pending[name] = revised
        entry.update(bytes=len(revised), sha256=digest(revised))
        versions.append(dict(path=path, previous=previous, previousBytes=len(raw), current=digest(revised),
                             bytes=len(revised), member=member, manifest=manifest))
        sidecars = [] if path.startswith('labs/156-') else [str(PurePosixPath(name).with_name('SHA256SUMS.txt'))]
        if not path.startswith('labs/155-'):
            sidecars.append(RECORDED)
        for file in sidecars:
            if file not in pending:
                pending[file] = original(file)
            assert pending[file].count(previous.encode()) == 1
            pending[file] = pending[file].replace(previous.encode(), digest(revised).encode())
    pending[PLAN] = render(plan)
    pending[INDEX] = render(versions)
    if write:
        assert check_output(['git','rev-parse','HEAD'], cwd=ROOT).decode().strip() == BASE
        assert not (ROOT/INDEX).exists()
        for file in pending:
            if file != INDEX:
                assert (ROOT/file).read_bytes() == original(file), file
        for file, result in pending.items():
            (ROOT/file).write_bytes(result)
    for file, result in pending.items():
        assert current(file) == result, file
    print('checked', len(pending), 'files, index', digest(pending[INDEX]))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    main(parser.parse_args().write)
