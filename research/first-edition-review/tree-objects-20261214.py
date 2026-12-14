"""Materialize a complete local Git tree in a scratch object store. Never write commits or refs."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import mkdtemp
import os
import subprocess
import sys

from part17_reader_zip import HERE,ROOT,digest,read,write

trial = import_module('source-profile-trial-20261214')
PIN = trial.source.PIN


class Sandbox:
    def __init__(self,directory):
        assert directory.is_absolute() and not directory.is_relative_to(ROOT)
        objects = directory/'objects'
        objects.mkdir()
        hooks = directory/'hooks'
        hooks.mkdir()
        index = directory/'index'
        primary = Path(trial.scan.inv.git('rev-parse','--path-format=absolute','--git-path','objects').decode().strip())
        assert primary.is_absolute() and primary.is_dir() and objects.resolve() != primary.resolve()
        self.cmd = ['git','--no-optional-locks','-c','core.fsmonitor=false','-c','core.splitIndex=false',
                    '-c','core.hooksPath='+str(hooks),'-c','maintenance.auto=false','-c','gc.auto=0']
        self.env = {**os.environ, 'GIT_OBJECT_DIRECTORY':str(objects),'GIT_INDEX_FILE':str(index),
                    'GIT_ALTERNATE_OBJECT_DIRECTORIES':str(primary),
                    'GIT_NO_LAZY_FETCH':'1','GIT_NO_REPLACE_OBJECTS':'1'}
        for label,required in [('index',index),('objects',objects)]:
            reported = self.git('rev-parse','--path-format=absolute','--git-path',label)
            assert Path(reported.decode().strip()).resolve()==required.resolve()
        assert not index.exists()
        assert self.git('cat-file','-t',PIN)==b'commit\n'

    def git(self,*args,raw=None):
        return subprocess.check_output([*self.cmd,*args],input=raw,env=self.env,cwd=ROOT)

    def read_tree(self,tree):
        records = {}
        raw = self.git('ls-tree','-rz',tree)
        for line in raw.rstrip(b'\0').split(b'\0'):
            attrs,path = line.split(b'\t',1)
            mode,kind,key = attrs.decode().split()
            assert kind=='blob' and path not in records
            records[path] = (mode,key)
        return records


def encode(records):
    return b''.join((mode+' '+oid+'\t').encode()+name+b'\0' for name,(mode,oid) in sorted(records.items()))


def build(dest):
    work = dest.parent
    inspection = read(work/'tree-summary.json')
    plan = read(dest/'plan.json')
    assert plan['revision'] == PIN == inspection['revision']
    assert plan['review'] == digest(work/'tree-summary.json')
    assert plan['mapping'] == digest(dest/'mapping.json')
    assert plan['script'] == digest(Path(trial.__file__))
    assert plan['tools'] == digest(Path(trial.source_tool_paths.__file__))
    assert digest(work/'tree.raw') == inspection['listing']
    data = trial.source.parse((work/'tree.raw').read_bytes())
    expected = {n.encode():(data['modes'][n],key) for n,key in data['active'].items()}
    mapping = read(dest/'mapping.json')
    assert set(mapping) <= set(data['blobs'])
    objects = {}
    home = trial.prior.masks(Path(trial.source.profile()))
    for item in mapping.values():
        key = item['oid']
        file = (dest/'blobs'/key).resolve()
        assert file.parent == dest/'blobs'
        raw = file.read_bytes()
        assert len(raw)==item['size'] and trial.oid(raw)==key and trial.prior.hexd(raw).decode()==item['sha256']
        assert not home[0].search(raw)
        objects[key] = file
    tmp = Path(mkdtemp(dir=dest,prefix='git-'))
    print('Scratch',tmp.name,flush=True)
    git = Sandbox(tmp)
    original = git.git('rev-parse',PIN+'^{tree}').decode().strip()
    assert git.read_tree(original) == expected
    git.git('read-tree','--no-sparse-checkout',PIN)
    assert git.git('write-tree').decode().strip() == original
    keys = sorted(objects)
    payload = ''.join(objects[k].as_posix()+'\n' for k in keys).encode('utf8')
    result = git.git('hash-object','--no-filters','-w','--stdin-paths',raw=payload)
    assert result.decode().splitlines() == keys
    changed = {n:(mode,mapping[h]['oid']) for n,(mode,h) in expected.items() if h in mapping}
    assert len(changed)==plan['counts']['changed_paths']
    git.git('update-index','-z','--index-info',raw=encode(changed))
    new = git.git('write-tree').decode().strip()
    assert new != original and git.git('cat-file','-t',new)==b'tree\n'
    actual = git.read_tree(new)
    assert actual == expected | changed
    assert len(expected)==len(actual)==inspection['paths']
    states = git.git('diff-tree','-r','-z','--no-renames','--name-status',original,new).rstrip(b'\0').split(b'\0')
    assert len(states)==2*len(changed) and set(states[::2])=={b'M'} and set(states[1::2])==changed.keys()
    assert git.git('write-tree').decode().strip()==new
    summary = dict(revision=PIN, plan=digest(dest/'plan.json'),script=digest(Path(__file__)),
                   original=original,temporary_tree=new,objects_supplied=len(objects),
                   paths=len(actual),changed=len(changed),unchanged=len(actual)-len(changed),added=0,deleted=0,
                   encoded_sha256=sha256(encode(actual)).hexdigest(),committed_tree=False,uploaded=False)
    write(dest/'tree.json',summary)
    print('Tree',new,len(actual),len(changed),flush=True)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    build(Path(sys.argv[1]).resolve(strict=True))
