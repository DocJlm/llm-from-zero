"""Read-only inventory of reusable source files in seven retired test trees."""
from importlib import import_module
from hashlib import sha256
from pathlib import Path
import json
import os
import stat
import subprocess
import sys

prev=import_module('preview-files-20261227')
ROOT=prev.ROOT
SELF=Path(__file__).resolve()
HOME=Path(os.environ['LOCALAPPDATA'])/'llm-from-zero'
PIN='f9b707b290253c8527f622232f9c0a6c60fc8e2b'
AREAS=('docs','research','labs','scripts','tests','publishing')


def confirm():
    assert prev.git(ROOT,'remote','get-url','origin').decode().strip()==prev.REMOTE
    assert prev.git(ROOT,'rev-parse','HEAD').decode().strip()==PIN
    assert prev.git(ROOT,'branch','--show-current').strip()==b'main'
    remote=subprocess.check_output(['git','ls-remote','--exit-code','origin',prev.recovery.REF],cwd=ROOT)
    assert remote.split()==[PIN.encode(),prev.recovery.REF.encode()]


def index(ref):
    commit=prev.git(ROOT,'rev-parse','--verify',ref+'^{commit}').decode().strip()
    prev.git(ROOT,'merge-base','--is-ancestor',commit,PIN)
    rows=prev.git(ROOT,'ls-tree','-rz',commit,'--',*AREAS).split(b'\0')[:-1]
    paths={}
    for raw in rows:
        info,name=raw.split(b'\t',1)
        mode,kind,oid=info.decode('ascii').split()
        key=name.decode()
        assert '..' not in key.split('/') and ':' not in key and '\\' not in key
        if mode=='100644' and kind=='blob':
            paths[key]=oid
    return commit,sorted(paths.items())


def bounds(numbers):
    result=[]
    for n in sorted(numbers):
        if not result or n!=result[-1][1]+1:
            result.append([n,n])
        else:result[-1][1]=n
    return result


def folder(group):
    name,prior,ref=prev.FOLDERS[group]
    root=HOME/name
    assert root.resolve(strict=True)==root.absolute() and root.is_relative_to(HOME.resolve())
    assert not (root/'.git').exists()
    return root,prior,ref


def observe(group,identity):
    root,prior,ref=folder(group)
    commit,tree=identity
    assert commit.startswith(ref)
    byname={key:(n,oid) for n,(key,oid) in enumerate(tree)}
    matched=[]
    rest=[]
    for area in AREAS:
        if area==prior or not (root/area).is_dir():continue
        def walk(folder):
            assert folder.resolve(strict=True)==folder.absolute() and not folder.lstat().st_file_attributes & 1024
            with os.scandir(folder) as listing:
                for item in listing:
                    path=Path(item.path)
                    if item.name in {'.git','node_modules','.references','.venv','venv','output','__pycache__'}:continue
                    key=path.relative_to(root).as_posix()
                    if key==prior or key.startswith('docs/public/labs/'):continue
                    info=path.lstat()
                    assert not info.st_file_attributes & 1024
                    if item.is_dir(follow_symlinks=False):
                        walk(path)
                        continue
                    assert stat.S_ISREG(info.st_mode) and info.st_nlink==1,(key,info.st_nlink)
                    oid,size=prev.blob(item)
                    if key in byname and oid==byname[key][1]:
                        matched.append((byname[key][0],key,oid,size))
                    else:rest.append((key,oid,size))
        walk(root/area)
    def digest(items):
        return sha256(json.dumps(sorted(items),ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
    return dict(group=group,source=commit,tree=len(tree),included=bounds(x[0] for x in matched),
                files=len(matched),bytes=sum(x[-1] for x in matched),manifest=digest(matched),
                retained=len(rest),retainedBytes=sum(x[-1] for x in rest),retainedDigest=digest(rest))


def run():
    confirm()
    rows=[]
    known={}
    for group,(_,_,ref) in enumerate(prev.FOLDERS):
        if ref not in known:known[ref]=index(ref)
        row=observe(group,known[ref])
        print(group,row['files'],row['bytes'],row['retained'],row['retainedBytes'],flush=True)
        rows.append(row)
    confirm()
    record=dict(source=PIN,program=prev.recovery.digest(SELF),helper=prev.recovery.digest(prev.SELF),
                groups=rows,files=sum(r['files'] for r in rows),bytes=sum(r['bytes'] for r in rows))
    print(record['files'],record['bytes'],flush=True)
    with SELF.with_suffix('.json').open('x',encoding='utf8') as f:
        json.dump(record,f,indent=2,ensure_ascii=False)
        f.write('\n')


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=1:raise SystemExit('Enable assertions')
    run()
