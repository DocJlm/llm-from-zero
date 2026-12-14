"""Materialize only a documented test subset of the local profile trial, with exact blob checks."""
from collections import defaultdict
from importlib import import_module
from pathlib import Path
from tempfile import mkdtemp
import json
import sys

from part17_reader_zip import HERE,ROOT,digest,read,write
trial = import_module('source-profile-trial-20261214')
sandbox = import_module('tree-objects-20261214')


def select(dest, listing):
    traced = {n for f in (dest/'test-inputs').glob('*.json') for n in read(f)}
    names = listing['active']
    assert traced and traced <= names.keys()
    required = {name for name in names if name.startswith(('docs/','scripts/','tests/','publishing/','licenses/','.github/'))
                or '/' not in name}
    catalog = json.loads(trial.scan.inv.git('show',trial.source.PIN+':docs/.vitepress/theme/data/catalog.json'))
    assert len(catalog)==556
    targets = set()
    for row in catalog:
        key = row.get('code')
        if not key:
            continue
        if key in names:
            targets.add(key)
        else:
            # Include a real tracked file under each referenced directory so stat() sees its actual type.
            targets.add(next(n for n in names if n.startswith(key.rstrip('/')+'/')))
    return traced | required | targets,traced


def mirror(dest):
    assert not dest.is_relative_to(ROOT)
    work = dest.parent
    listing, hashes = trial.load(work)
    files, traced = select(dest,listing)
    mapping, proof = read(dest/'mapping.json'),read(dest/'tree.json')
    assert proof['plan'] == digest(dest/'plan.json')
    assert read(dest/'plan.json')['mapping'] == digest(dest/'mapping.json')
    names = listing['active']
    all_files = {name.encode():(listing['modes'][name],mapping[key]['oid'] if key in mapping else key)
                 for name,key in names.items()}
    assert trial.sha256(sandbox.encode(all_files)).hexdigest() == proof['encoded_sha256']
    root = Path(mkdtemp(dir=dest,prefix='reader-'))
    print('Reader folder',root.name,flush=True)
    objects = defaultdict(list)
    subset = {}
    for name in sorted(files):
        objects[names[name]].append(name)
        subset[name.encode()] = all_files[name.encode()]
    scan = dict(commits=[],blobs={h:listing['blobs'][h] for h in objects})
    counts = 0
    for h,_,data in trial.scan.batch(work,scan):
        assert trial.prior.hexd(data).decode()==hashes[h]
        if h in mapping:
            data = (dest/'blobs'/mapping[h]['oid']).read_bytes()
        for name in objects[h]:
            target = (root/name).resolve()
            assert target.is_relative_to(root) and trial.oid(data)==subset[name.encode()][1]
            target.parent.mkdir(exist_ok=True,parents=True)
            with target.open('xb') as f:
                f.write(data)
            counts += len(data)
    result = dict(revision=trial.source.PIN, tree=proof['temporary_tree'],program=digest(Path(__file__)),
                  preload=digest(HERE/'source-test-inputs-20261214.cjs'),paths=len(files),bytes=counts,
                  traced_paths=len(traced),projected_paths=sum(names[k] in mapping for k in files),
                  input_set_sha256=trial.sha256(sandbox.encode(subset)).hexdigest())
    write(dest/'sample.json',result)
    print(result,flush=True)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    mirror(Path(sys.argv[1]).resolve(strict=True))
