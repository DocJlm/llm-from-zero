"""Read-only check of an old bare restore against an already pushed source commit."""
from hashlib import sha256
from importlib import import_module
import json
import os
from pathlib import Path
import subprocess
import sys

recovery = import_module('history-recovery-20261226')
ROOT, PIN, git = recovery.ROOT, recovery.PIN, recovery.git
HERE = Path(__file__).resolve()
REMOTE = 'https://github.com/DocJlm/llm-from-zero.git'
HEAD = 'd75ad3b2fdb8eab29bbc6cabde5d5e34decf82c5'


def main():
    record = json.loads(Path(recovery.__file__).with_suffix('.json').read_bytes())
    assert recovery.digest(Path(recovery.__file__)) == record['program']
    assert record['revision'] == PIN and record['no_extra_objects']
    assert git(ROOT, 'merge-base', '--is-ancestor', PIN, HEAD) == b''
    local = git(ROOT, 'rev-parse', 'HEAD').decode().strip()
    assert git(ROOT, 'merge-base', '--is-ancestor', HEAD, local) == b''
    assert git(ROOT, 'remote', 'get-url', 'origin').strip().decode() == REMOTE
    remote = subprocess.check_output(['git', 'ls-remote', '--exit-code', 'origin', recovery.REF], cwd=ROOT)
    assert remote.split() == [local.encode(), recovery.REF.encode()]
    assert not (ROOT/'.git/objects/info/alternates').exists()
    assert not (ROOT/'.git/objects/info/http-alternates').exists()
    assert git(ROOT, 'rev-parse', '--is-shallow-repository').strip() == b'false'
    expected = record['matching_inventories']
    parent = Path(os.environ['LOCALAPPDATA'])/'llm-from-zero'/('history-local-'+PIN[:9])
    bare = parent/'recovered.git'
    assert bare.resolve(strict=True) == bare.absolute()
    assert recovery.independent(bare) == record['restore']
    objdir = bare/'objects/pack'
    only, = objdir.glob('*.pack')
    idx = only.with_suffix('.idx')
    sizes = {p.name:p.stat().st_size for p in sorted(objdir.iterdir())}
    assert set(sizes) == {only.with_suffix(x).name for x in ('.idx','.pack','.rev')}
    assert sum(sizes.values()) == record['restore']['bytes']
    header = ('# v2 git bundle\n'+PIN+' '+recovery.REF+'\n\n').encode()
    assert len(header)+only.stat().st_size == record['bundle']['bytes']
    copied = sha256(header)
    with only.open('rb') as f:
        while buf := f.read(8*1024*1024):
            copied.update(buf)
    assert copied.hexdigest() == record['bundle']['sha256']
    print('restored pack matches original bundle',sizes,flush=True)
    packed = {row.split()[1] for row in git(bare,'show-index',data=idx.read_bytes()).splitlines()}
    assert len(packed) == expected['all_reachable']
    restored = set(git(bare,'rev-list','--objects','--no-object-names',PIN).splitlines())
    assert packed == restored
    print('reachable on restored side',len(restored),flush=True)
    original = set(git(ROOT,'rev-list','--objects','--no-object-names',PIN).splitlines())
    assert original == restored
    data = b'\n'.join(sorted(original))+b'\n'
    available = git(ROOT,'cat-file','--batch-check=%(objectname)',data=data)
    assert available == data
    assert sha256(git(ROOT,'rev-list','--parents','--topo-order',PIN)).hexdigest() == expected['parents_sha256']
    assert sha256(git(ROOT,'ls-tree','-rz','--full-tree',PIN)).hexdigest() == expected['tip_listing_sha256']
    print(json.dumps(dict(repository='DocJlm/llm-from-zero',revision=PIN,remoteMain=local,
                     files=sizes,bytes=sum(sizes.values()),packWithBundleHeader=copied.hexdigest(),
                     commits=expected['commits'],objects=len(original),objectsSHA256=sha256(data).hexdigest(),
                     tipPaths=expected['tip_paths'],driver=recovery.digest(HERE)),indent=2),flush=True)


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 1:
        raise SystemExit('Run locally before retiring the restore, assertions enabled')
    main()
