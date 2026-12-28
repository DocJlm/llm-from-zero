"""Small isolated trial with a removed file, a reused file and an input-only blob."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
copy=import_module('reader-voice-20261228-copy')
git=copy.git


def test(folder):
    origin=folder/'input'
    origin.mkdir()
    git(origin,'init','--quiet','--initial-branch=test')
    for i,char in enumerate(('A','B','C','A')):
        (origin/'story.txt').write_bytes(char.encode()*100)
        if not i:
            (origin/'old.txt').write_bytes(b'example')
        elif i==1:
            (origin/'old.txt').unlink()
        git(origin,'add','--all')
        git(origin,'-c','user.name=fixture','-c','user.email=fixture@example.invalid','-c','commit.gpgsign=false',
            'commit','--quiet','-m','trial '+str(i))
    hidden=git(origin,'hash-object','-w','--stdin',data=b'never carried').decode().strip()
    head=git(origin,'rev-parse','HEAD').decode().strip()
    view=folder/'view.git'
    view.mkdir()
    git(view,'init','--bare','--quiet','--initial-branch=candidate')
    shared=dict(os.environ,GIT_ALTERNATE_OBJECT_DIRECTORIES=str(origin/'.git/objects'))
    copy.source_cmd(view,shared,'update-ref','refs/heads/candidate',head,copy.trial.ZERO)
    reader=folder/'reader'
    info=dict(candidate=head,excluded={hidden:'trial'},commits=4)
    copy.transfer(folder,origin,reader,info,limit=110)
    report=copy.read(folder/'ranges.json')
    assert report['ranges']==3
    assert hidden not in copy.trial.inventory(reader)
    assert git(reader,'show','HEAD:story.txt')==b'A'*100
    assert git(reader,'show','HEAD~3:old.txt')==b'example'
    assert not (reader/'.git/objects/info/alternates').exists()
    git(reader,'fsck','--full','--strict','--no-progress')
    copy.transfer(folder,origin,reader,info,limit=110)
    assert report==copy.read(folder/'ranges.json')


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    copy.b.repo.last.shell()
    with TemporaryDirectory() as tmp:
        test(Path(tmp).resolve())
    assert not Path(tmp).exists()
