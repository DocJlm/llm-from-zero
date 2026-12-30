"""Repeat Lab94 using the current outer ZIP while retaining the earlier run identity."""
from hashlib import sha1, sha256
from importlib import import_module
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile
import json
import os
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LEGACY=HERE/'message-visibility-20261228.py'
ARCHIVE='docs/public/labs/assistant-workbook/assistant-workbook.zip'
VERSION='docs/.vitepress/application-versions.json'
CHECKS='docs/public/labs/archive-checksums.txt'
NOTICE='docs/public/notices/browser-MIT.txt'
PREFIX='assistant-workbook/labs/94-task-state/'
CURRENT='44c580bd2e1c8ca5338c73a8073b3a165d3fe07bec58d1314b8920f06955397a'


def sha(raw):
    return sha256(raw).hexdigest()


def git(*args):
    return subprocess.check_output(['git','--no-replace-objects',*args],cwd=ROOT,
        env=dict(os.environ,GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',GIT_ALLOW_PROTOCOL='file'))


def check():
    tip=git('rev-parse','HEAD').decode().strip()
    paths=[ARCHIVE,VERSION,CHECKS,NOTICE,'labs/94-task-state',LEGACY.relative_to(ROOT).as_posix(),
           LEGACY.with_suffix('.json').relative_to(ROOT).as_posix()]
    tree={p:header.split()[2] for header,p in (line.split('\t',1) for line in
        git('ls-tree','-r','-z',tip,'--',*paths).decode().rstrip('\0').split('\0'))}
    index={p:header.split() for header,p in (line.split('\t',1) for line in
        git('ls-files','-t','--stage','-z','--',*paths).decode().rstrip('\0').split('\0'))}
    hidden=[]
    def load(name,member=None):
        p=ROOT/name
        assert p.resolve()==p and p.is_relative_to(ROOT) and not p.is_symlink()
        flag,mode,oid,stage=index[name]
        assert mode=='100644' and oid==tree[name] and flag in ('S','H') and stage=='0'
        if not os.path.lexists(p):
            assert flag=='S'
            hidden.append(name)
            raw=git('cat-file','blob',oid)
        else:
            raw=p.read_bytes()
        assert sha1(b'blob '+str(len(raw)).encode()+bytes([0])+raw).hexdigest()==oid
        if member is not None:
            assert raw==member
        return raw

    assert sha(load(paths[-2]))=='c8887d7ed3a1b90fd437901a68262e888958e79a05a24e29c902e550061fcc7f'
    raw=load(paths[-1])
    assert sha(raw)=='ed40642f9c38e26abb69e563d535e7c3d96af6f2685116d8053ec32fccfbe8e7'
    previous=json.loads(raw)
    sys.path.insert(0,str(HERE))
    original=import_module(LEGACY.stem)
    assert Path(original.__file__).resolve()==LEGACY and original.ZIP==ARCHIVE
    path=ARCHIVE.removeprefix('docs/public/')
    revision,=[r for r in json.loads(load(VERSION)) if r['path']==path]
    assert revision['previous']==original.ARCHIVE==previous['archive']
    archive=load(ARCHIVE)
    assert revision['current']==sha(archive)==CURRENT and len(archive)==revision['bytes']
    assert [l for l in load(CHECKS).decode().splitlines() if l.endswith('  '+path)]==[CURRENT+'  '+path]
    with TemporaryDirectory(prefix='lab94-check-') as directory:
        temp=Path(directory).resolve(strict=True)
        # Work on a separate copy of the 71 approved inputs. The original extractor will
        # compare these again with the archive and run exactly its previous scenarios.
        mirror=temp/'reference'
        with ZipFile(BytesIO(archive)) as z:
            assert len(set(z.namelist()))==len(z.namelist()) and z.testzip() is None
            assert z.read(revision['browserMember'])==load(NOTICE)
            members=[k for k in z.namelist() if k.startswith(PREFIX)]
            assert len(members)==71
            for item in members:
                name=item.removeprefix('assistant-workbook/')
                data=load(name,z.read(item))
                dest=mirror/name
                assert dest.resolve()==dest and dest.is_relative_to(mirror)
                dest.parent.mkdir(parents=True,exist_ok=True)
                with dest.open('xb') as out:out.write(data)
        zip_path=mirror/ARCHIVE
        zip_path.parent.mkdir(parents=True)
        with zip_path.open('xb') as out:out.write(archive)
        with patch.object(original,'ROOT',mirror),patch.object(original,'ARCHIVE',CURRENT):
            result=original.probe(temp)
        assert result==dict(previous,archive=CURRENT) and len(result['runs'])==6
    assert not temp.exists() and git('rev-parse','HEAD').decode().strip()==tip
    print(json.dumps(dict(commit=tip,archive=CURRENT,previous=revision['previous'],
        saved=sha(raw),members=len(members),fromGit=sorted(hidden),released=True,
        runs=result['runs'],revalidation=result['revalidation'],model=False),ensure_ascii=False))


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    check()
