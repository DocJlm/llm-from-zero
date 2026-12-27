"""Inventory byte-identical lab files in the old test copies. No cleanup actions."""
from hashlib import sha1, sha256
from importlib import import_module
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

recovery = import_module('history-recovery-20261226')
ROOT, git = recovery.ROOT, recovery.git
SELF = Path(__file__).resolve()
PIN = 'd75ad3b2fdb8eab29bbc6cabde5d5e34decf82c5'
REMOTE = 'https://github.com/DocJlm/llm-from-zero.git'
FOLDERS = [
  [
    "content-review-20261214/check-profile-js5x9zfq/snapshot",
    "docs/public/labs",
    "022154bf8"
  ],
  [
    "content-review-20261214/check-profile-js5x9zfq/trial-znhps9vx",
    "docs/public/labs",
    "022154bf8"
  ],
  [
    "content-review-20261214/source-022154bf8/variant-r_5wkvh3/reader-vx66vy5j",
    "docs/public/labs",
    "022154bf8"
  ],
  [
    "content-review-20261214/reader-022b97d4c/reader",
    "docs/public/labs",
    "022b97d4c"
  ],
  [
    "history-local-f25b6793a/candidate-rrkxgl69/reader",
    "docs/public/labs",
    "3dbac38fa"
  ],
  [
    "history-local-f25b6793a/increment-ci5ly2bl/reader",
    "docs/public/labs",
    "18314a69d"
  ],
  [
    "history-local-f25b6793a/candidate-rrkxgl69/shipping",
    "labs",
    "3dbac38fa"
  ]
]


def confirmed():
    assert git(ROOT,'remote','get-url','origin').decode().strip() == REMOTE
    remote = subprocess.check_output(['git','ls-remote','--exit-code','origin',recovery.REF],cwd=ROOT)
    assert remote.split() == [PIN.encode(),recovery.REF.encode()]
    assert git(ROOT,'rev-parse','HEAD').decode().strip() == PIN


def files(ref,area):
    commit = git(ROOT,'rev-parse','--verify',ref+'^{commit}').decode().strip()
    git(ROOT,'merge-base','--is-ancestor',commit,PIN)
    members = {}
    for row in git(ROOT,'ls-tree','-rz',commit,'--',area).split(b'\0')[:-1]:
        info,path = row.split(b'\t',1)
        mode,kind,oid = info.decode('ascii').split()
        name = path.decode()
        assert name.startswith(area+'/') and name not in members
        assert not {'..','.git'}.intersection(name.split('/')) and '\\' not in name and ':' not in name
        if mode == '100644' and kind == 'blob':
            members[name] = oid
    assert members
    return commit, sorted(members.items())


def blob(entry):
    info = os.stat(entry.path,follow_symlinks=False)
    assert stat.S_ISREG(info.st_mode) and not info.st_file_attributes & 1024
    assert info.st_nlink == 1
    h = sha1(b'blob '+str(info.st_size).encode()+b'\0')
    with open(entry.path,'rb') as stream:
        while block := stream.read(1024**2):
            h.update(block)
    return h.hexdigest(),info.st_size


def inspect(folder,area,ref):
    home = Path(os.environ['LOCALAPPDATA'])/'llm-from-zero'
    root = home/folder
    base = root/area
    assert base.resolve(strict=True) == base.absolute() and base.is_relative_to(home)
    commit,tree = files(ref,area)
    index = dict(tree)
    selected = {}
    other = 0
    def visit(d):
        nonlocal other
        with os.scandir(d) as entries:
            for e in entries:
                assert not e.stat(follow_symlinks=False).st_file_attributes & 1024
                if e.is_dir(follow_symlinks=False):
                    assert e.name != '.git'
                    visit(e.path)
                else:
                    name = Path(e.path).relative_to(root).as_posix()
                    if name in index:
                        oid,n = blob(e)
                        if oid == index[name]:
                            selected[name] = n
                            continue
                    other += 1
    visit(base)
    ignored = [i for i,(name,_) in enumerate(tree) if name not in selected]
    marker = ''.join(f'{oid} {selected[n]} {n}\n' for n,oid in tree if n in selected)
    return dict(folder=folder,area=area,commit=commit,count=len(selected),bytes=sum(selected.values()),
                unmatchedLocal=other,treeSize=len(tree),excludedIndices=ignored,
                manifest=sha256(marker.encode()).hexdigest())


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 1:
        raise SystemExit('Use Python with assertions enabled')
    confirmed()
    items = []
    for args in FOLDERS:
        row = inspect(*args)
        print(row['folder'],row['count'],row['bytes'],row['unmatchedLocal'],len(row['excludedIndices']),flush=True)
        items.append(row)
    confirmed()
    receipt = dict(remoteMain=PIN,program=recovery.digest(SELF),groups=items,
                   files=sum(v['count'] for v in items),bytes=sum(v['bytes'] for v in items))
    print(receipt['files'],receipt['bytes'])
    with SELF.with_suffix('.json').open('x',encoding='utf8') as stream:
        json.dump(receipt,stream,ensure_ascii=False,indent=2)
        stream.write('\n')
