"""Exercise sparse checkout transitions in an isolated author/remote pair."""
from importlib import import_module
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

M = import_module('workbook-space-20261227')


def exercise(root):
    remote = root/'remote.git'
    repo = root/'work'
    repo.mkdir()
    M.REMOTE = remote.as_posix()

    def git(*args, data=None):
        return subprocess.check_output(['git', '-c', 'user.name=Local', '-c', 'user.email=local@example.invalid',
                                        '-c', 'commit.gpgSign=false', *args], cwd=repo, input=data)

    def change(name, content):
        p = repo/name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(content)

    def fails(call):
        try:
            call()
        except AssertionError:
            return
        raise RuntimeError('Expected rejection')

    git('init','--bare','-b','main',remote.as_posix())
    git('init','-b','main')
    git('remote','add','origin',M.REMOTE)
    download='docs/public/labs/a/case.zip'
    media='docs/public/labs/a/stream.flac'
    result='labs/01-abc/results/proof.json'
    previous='labs/02-abc/runs/prior.pt'
    tracked={download:b'zip',media:b'f'*32768,result:b'9'*33000,previous:b'p'*35400,
             'labs/01-abc/results/tiny.csv':b's'*32767,'labs/01-abc/solution.py':b'x'*35000,
             'labs/01-abc/results/notes.md':b'n'*45000,'.gitattributes':b'* -text\n'}
    for n, content in tracked.items():
        change(n, content)
    git('add','.')
    git('commit','-m','fixture')
    git('push','origin','main')
    untracked='labs/01-abc/results/private.json'
    change(untracked,b'u'*32768)
    rules=['/*','!/'+previous]
    git('sparse-checkout','set','--no-cone','--stdin',data=('\n'.join(rules+[M.RULE])+'\n').encode())
    path=repo/'.git/info/sparse-checkout'

    def verify(hidden):
        for n,content in tracked.items():
            if n in hidden|{previous}:
                assert not (repo/n).exists(), n
            else:
                assert (repo/n).read_bytes()==content, n
        assert (repo/untracked).read_bytes()==b'u'*32768
        assert not git('status','--porcelain','-uno')

    verify({download})
    M.manage(repo,'check')
    change(result,b'?'*33000)
    fails(lambda: M.manage(repo,'extend'))
    assert (repo/result).read_bytes()==b'?'*33000
    change(result,tracked[result])
    verify({download})
    M.manage(repo,'extend')
    verify({download,media,result})
    M.manage(repo,'check')
    good=path.read_text('utf8').splitlines()
    fails(lambda: M.split_rules(good[:-2]+good[-1:]))
    fails(lambda: M.manage(repo,'extend'))
    M.manage(repo,'open')
    verify(set())
    assert path.read_text('utf8').splitlines()==rules
    git('commit','--allow-empty','-m','not yet pushed')
    fails(lambda: M.manage(repo,'close'))
    verify(set())
    git('push','origin','main')
    M.manage(repo,'close')
    assert path.read_text('utf8').splitlines()==good
    verify({download,media,result})
    M.manage(repo,'open')
    verify(set())
    M.manage(repo,'check')
    print('Verified checkout cycle and four expected rejections')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    with TemporaryDirectory(prefix='lab-checkout-') as folder:
        root=Path(folder).resolve(strict=True)
        assert root.name.startswith('lab-checkout-') and root.is_dir() and not any(root.iterdir())
        exercise(root)
    assert not root.exists()
