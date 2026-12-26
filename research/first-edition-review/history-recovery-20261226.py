"""Compare a pinned private main with an isolated bare restore. No ref updates or network."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import os
import subprocess
import sys

from part17_reader_zip import ROOT, digest, write

PIN = 'f25b6793a0cbeb7385995a2d722540cc18ddaf15'
REF = 'refs/heads/main'
SELF = Path(__file__).resolve()
FMT = '%(objectname) %(objecttype) %(objectsize)'


def git(root, *args, data=b'', require_silent=False):
    env = {k:v for k,v in os.environ.items() if not k.upper().startswith('GIT_')}
    env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
               GIT_NO_REPLACE_OBJECTS='1', GIT_OPTIONAL_LOCKS='0',
               GIT_NO_LAZY_FETCH='1', GIT_ALLOW_PROTOCOL='file')
    proc = subprocess.run(['git', *args], input=data, capture_output=True, cwd=root, env=env)
    if proc.returncode or (require_silent and (proc.stdout or proc.stderr)):
        raise RuntimeError((args[0], proc.returncode, len(proc.stdout), len(proc.stderr)))
    return proc.stdout


def checksum(path):
    result = sha256()
    with path.open('rb') as f:
        while chunk := f.read(8*1024**2):
            result.update(chunk)
    return result.hexdigest()


def independent(path):
    assert not path.is_relative_to(ROOT)
    assert git(path, 'rev-parse', '--is-bare-repository').strip() == b'true'
    assert Path(git(path, 'rev-parse', '--absolute-git-dir').decode().strip()).samefile(path)
    assert git(path, 'rev-parse', '--is-shallow-repository').strip() == b'false'
    assert git(path, 'for-each-ref', '--format=%(objectname) %(refname)').splitlines() == [
        (PIN+' '+REF).encode()]
    assert git(path, 'symbolic-ref', 'HEAD').strip() == REF.encode()
    assert not git(path, 'remote')
    for name in ('objects/info/alternates', 'objects/info/http-alternates', 'info/grafts', 'shallow'):
        assert not (path/name).exists()
    files = []
    for item in (path/'objects').rglob('*'):
        assert item.resolve() == item.absolute() and not item.is_symlink()
        if item.is_file():
            assert item.stat().st_nlink == 1 and item.suffix != '.promisor'
            files.append(item)
    assert files
    return dict(files=len(files), bytes=sum(x.stat().st_size for x in files),
                alternates=False, remotes=0, hardlinked_files=0, shallow=False)


def inventory(path, *, isolated):
    assert git(path, 'rev-parse', PIN+'^{commit}').strip() == PIN.encode()
    parents = git(path, 'rev-list', '--parents', '--topo-order', PIN)
    commits = parents.splitlines()
    assert len(commits) == 1735 and commits[0].split()[0] == PIN.encode()
    for new, old in zip(commits, commits[1:]):
        assert new.split()[1:] == old.split()[:1]
    root, = commits[-1].split()
    tree = git(path, 'ls-tree', '-rz', '--full-tree', PIN)
    keys = git(path, 'rev-list', '--objects', '--no-object-names', PIN).splitlines()
    assert len(set(keys)) == len(keys)
    lines = git(path, 'cat-file', '--batch-check='+FMT, data=b'\n'.join(sorted(keys))+b'\n')
    types, sizes = Counter(), Counter()
    for oid, row in zip(sorted(keys), lines.splitlines(), strict=True):
        found, kind, length = row.decode('ascii').split()
        assert found == oid.decode() and kind in ('commit', 'tree', 'blob')
        types[kind] += 1
        sizes[kind] += int(length)
    assert types['commit'] == len(commits)
    if isolated:
        every = git(path, 'cat-file', '--batch-all-objects', '--batch-check='+FMT)
        assert sorted(every.splitlines()) == lines.splitlines()
    return dict(root=root.decode(), commits=len(commits), parents_sha256=sha256(parents).hexdigest(),
                tip_tree=git(path, 'rev-parse', PIN+'^{tree}').strip().decode(),
                tip_paths=tree.count(b'\0'), tip_listing_sha256=sha256(tree).hexdigest(),
                all_reachable=len(keys), types=types, content_bytes=sizes,
                ordered_object_type_size_sha256=sha256(lines).hexdigest())


def compare(private):
    private = private.resolve(strict=True)
    assert not private.is_relative_to(ROOT)
    bundle = private/('main-'+PIN[:9]+'.bundle')
    assert bundle.resolve(strict=True) == bundle and bundle.stat().st_nlink == 1
    bare = (private/'recovered.git').resolve(strict=True)
    assert bare.parent == private
    isolated = independent(bare)
    start = bundle.stat()
    assert git(bare, 'bundle', 'list-heads', str(bundle)).splitlines() == [(PIN+' '+REF).encode()]
    with bundle.open('rb') as f:
        assert f.readline().strip() == b'# v2 git bundle'
        assert f.readline().strip() == (PIN+' '+REF).encode()
        assert f.readline() == b'\n' and f.read(4) == b'PACK'
    print('Verifying full restored object database', flush=True)
    git(bare, 'fsck', '--full', '--strict', '--no-progress', require_silent=True)
    actual = inventory(bare, isolated=True)
    print('Comparing pinned source inventory', flush=True)
    assert actual == inventory(ROOT, isolated=False)
    assert isolated == independent(bare)
    result = dict(revision=PIN, program=digest(SELF), git=git(bare,'--version').decode().strip(),
                  bundle=dict(bytes=start.st_size, sha256=checksum(bundle), prerequisites=0, refs=[REF]),
                  restore=isolated, strict_fsck_silent=True, no_extra_objects=True,
                  matching_inventories=actual, published=False)
    assert start.st_mtime_ns == bundle.stat().st_mtime_ns and start.st_size == bundle.stat().st_size
    write(SELF.with_suffix('.json'), result)
    print('Verified', actual['types'], actual['tip_paths'], result['bundle']['sha256'])


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit('Run with assertions enabled and one private directory argument')
    compare(Path(sys.argv[1]))
