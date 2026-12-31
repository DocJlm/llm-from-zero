"""Replay the Linux upload action's file-selection flags on staged pages without a second archive."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json, re, subprocess, sys, tarfile
from part17_reader_zip import ROOT,HERE,read,write,digest

SELF=Path(__file__).resolve()
site=import_module('reader-scores-20261231-site')
sys.path.insert(0,str(ROOT/'publishing'))
from prepare import tree

# Repository, tag, target commit and action.yml Git blob, observed on 2026-12-31.
ACTIONS=[
    ('actions/checkout', 'v7.0.1', '3d3c42e5aac5ba805825da76410c181273ba90b1', '5b0524f730db83f9513c18ab31a6c086c7239076'),
    ('actions/upload-pages-artifact', 'v5.0.1', '184611a949513b20f61dfa428290541c8711cfdf', '0226ec8b4614eabf600c1227539e9eb9a044cfbc'),
    ('actions/deploy-pages', 'v5.0.1', '368f82528645a54fb793d4d04e342629a3f51346', '9640517bb026e0790a53bd6d35fd13a94617c48e'),
    ('actions/upload-artifact', 'v7.0.1', '043fb46d1a93c77aae656e7c1c64a875d1fc6a0a', '7cb4d1e81db55320b41217e1a78a1a46e3d2baef'),
]
FLAGS=['--dereference','--hard-dereference','--exclude=.git','--exclude=.github','--exclude=.[^/]*']


def declarations(workflow,online):
    raw=workflow.read_text('utf8')
    pinned=re.findall(r'uses: (actions/[a-z-]+)@([a-f0-9]{40}) # (v[0-9.]+)',raw)
    assert pinned==[(name,commit,tag) for name,tag,commit,blob in ACTIONS[:3]]
    assert 'include-hidden-files:' not in raw and 'artifact_name:' not in raw
    assert 'path: ${{ runner.temp }}/reviewed-site' in raw
    if online:
        for name,tag,commit,blob in ACTIONS:
            ref='refs/tags/'+tag
            result=subprocess.check_output(['git','ls-remote','--exit-code','https://github.com/'+name+'.git',ref,ref+'^{}'],timeout=60)
            assert result.decode().strip().splitlines()[-1].split()[0]==commit,name
    return dict(workflow=digest(workflow),actions=[list(v) for v in ACTIONS],verifiedNow=online)


def stream(directory,binary):
    seen={}
    folders=set()
    with subprocess.Popen([binary,*FLAGS,'-cf','-','.'],cwd=directory,stdout=subprocess.PIPE,
                          stdin=subprocess.DEVNULL,bufsize=1024*1024) as tar:
        try:
            with tarfile.open(fileobj=tar.stdout,mode='r|',bufsize=1024*128,encoding='utf8') as opened:
                for item in opened:
                    path=item.name.removeprefix('./')
                    if path=='.':
                        assert item.isdir()
                        continue
                    assert path and not path.startswith('/') and not any(k.startswith('.') for k in path.split('/')),path
                    if item.isdir():
                        assert path not in folders
                        folders.add(path)
                        continue
                    assert item.isfile() and path not in seen and path not in folders,path
                    h,n=sha256(),0
                    with opened.extractfile(item) as f:
                        for data in iter(lambda:f.read(1024*256),b''):
                            h.update(data)
                            n+=len(data)
                    assert n==item.size
                    seen[path]=(n,h.hexdigest())
            while tar.stdout.read(1024*128):pass
        except BaseException:
            tar.stdout.close()
            raise
        assert tar.wait(timeout=30)==0
    return seen,len(folders)


def probe(binary):
    version=subprocess.check_output([binary,'--version']).decode('utf8','replace').splitlines()[0]
    assert 'GNU tar' in version
    with TemporaryDirectory(prefix='workflow-input-') as name:
        root=Path(name)
        visible=['index.html','assets/a.b.js','二级/读我.txt','a/b/c/entry.html']
        hidden=['.nojekyll','.github/a.yml','.git/config','a/.cache/b','assets/.gitignore']
        for key in visible+hidden:
            dest=root/key
            dest.parent.mkdir(exist_ok=True,parents=True)
            dest.write_bytes(key.encode())
        assert stream(root,binary)[0]=={key:(len(key.encode()),sha256(key.encode()).hexdigest()) for key in visible}
    assert not root.exists()
    return dict(version=version,flags=FLAGS,sampleIncluded=len(visible),sampleExcluded=len(hidden))


def run(work,binary):
    repo,mark,stage=site.locate(work,True)
    prepared=mark['transport']['prepared']
    expected=prepared['tree_deployed']
    workflow=repo/'.github/workflows/pages.yml'
    assert workflow.read_bytes()==site.git(repo,'show',mark['source']+':.github/workflows/pages.yml')
    config=declarations(workflow,False)
    assert digest(repo/'publishing/prepare.py')==digest(ROOT/'publishing/prepare.py')
    sample=probe(binary)
    items,folders=stream(stage/'pages',binary)
    assert tree(items)==expected==mark['transport']['read_back']
    excluded=prepared['excluded']
    assert not set(items)&excluded.keys()
    assert tree({**items,**excluded})==prepared['trees']['pages']
    assert not (set(items)&{r['path'] for r in read(stage/'manifest.json')['release']})
    assert digest(stage/'manifest.json')==mark['manifest']
    result=dict(program=digest(SELF),source=mark['source'],private=mark['private'],manifest=mark['manifest'],
                pins=config,tar=sample,tree=expected,dirs=folders,excluded=sorted(excluded),uploaded=False)
    write(work/'upload-input.json',result)
    print('upload input',sample['version'],expected,folders,len(excluded),flush=True)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    binary=str(Path(sys.argv[2]).resolve(strict=True))
    if sys.argv[1]=='--sample':
        print(probe(binary))
        declarations(ROOT/'.github/workflows/pages.yml','--online' in sys.argv)
    else:run(Path(sys.argv[1]).resolve(strict=True),binary)
