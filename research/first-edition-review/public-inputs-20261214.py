"""Inventory paths and reachable objects in one private Git history without publishing it."""
from collections import Counter,defaultdict
from pathlib import Path
import subprocess

from part17_reader_zip import HERE,ROOT,digest,read,write

REV='55c62aba4a87fc92cd78a150346d94901d89bc16'
ZERO='0'*40


def git(*args,data=None):
    return subprocess.check_output(['git','--no-optional-locks',*args],input=data,cwd=ROOT)


def paths():
    active={}
    for line in git('ls-tree','-rz',REV).rstrip(b'\0').split(b'\0'):
        meta,name=line.split(b'\t',1)
        mode,kind,key=meta.decode().split()
        assert mode in ('100644','100755') and kind=='blob'
        active[name.decode()]=key
    events = git('log',REV,'--raw','-z','--full-history','--root','-m',
                 '--format=','--no-abbrev','--no-renames').rstrip(b'\0').split(b'\0')
    assert not len(events)%2
    observed=defaultdict(set)
    modes=Counter()
    for meta,name in zip(events[::2],events[1::2],strict=True):
        a,b,old,new,change=meta.decode().strip().split()
        assert a.startswith(':') and len(old)==len(new)==40
        for mode,key in ((a[1:],old),(b,new)):
            if key!=ZERO:
                modes[mode]+=1
                observed[name.decode()].add(key)
    assert all(key in observed[name] for name,key in active.items())
    return active,observed,sorted(modes)


def classify(name):
    parts=name.lower().split('/')
    base=parts[-1]
    if '.references' in parts:
        return 'upstream_cache'
    if any(s in {'node_modules','__pycache__','.pytest_cache','.ipynb_checkpoints','.playwright-cli'}
           or s=='.venv' or s.startswith('.venv-') for s in parts):
        return 'dependency_or_cache'
    if name.startswith(('docs/.vitepress/cache/','docs/.vitepress/.temp/','docs/.vitepress/dist/')):
        return 'generated_site'
    if base=='.env' or base.startswith('.env.'):
        return 'example_env' if base=='.env.example' else 'environment'
    if base in {'.npmrc','.pypirc','id_ed25519','id_rsa','credentials.json','token.json','kubeconfig'} or (
            base.endswith(('.pem','.pfx','.p12','.key','.kdbx')) or '.ssh' in parts or '.aws' in parts):
        return 'needs_private_file_review'
    return None


def inv(paths):
    flags=Counter(filter(None,map(classify,paths)))
    return dict(paths=len(paths),named_flags=dict(sorted(flags.items())))


def sizes():
    ids=git('rev-list','--objects','--no-object-names',REV)
    info=git('cat-file','--batch-check=%(objectname) %(objecttype) %(objectsize) %(objectsize:disk)',data=ids)
    blobs={}
    types=Counter()
    packed=0
    for h,line in zip(ids.splitlines(),info.splitlines(),strict=True):
        key,kind,raw,stored=line.decode().split()
        assert key==h.decode()
        types[kind]+=1
        packed+=int(stored)
        if kind=='blob':
            blobs[key]=int(raw)
    assert types['blob']==len(blobs)
    return blobs,dict(objects=types,local_disk_estimate=packed)


def run():
    assert __debug__ and git('rev-parse','--is-shallow-repository').strip()==b'false'
    assert git('rev-parse',REV+'^{commit}').decode().strip()==REV
    active,seen,modes=paths()
    print('current',inv(active),'historical union',inv(seen),modes,flush=True)
    blobs,stats=sizes()
    assert set(blobs)==set().union(*seen.values())
    assert int(git('rev-list','--count',REV))==stats['objects']['commit']
    stats.update(**inv(seen),modes=modes,unique_blob_bytes=sum(blobs.values()),
                 objects_over_50_mib=sum(n>50*2**20 for n in blobs.values()),
                 largest_blob=max(blobs.values()),distinct_path_versions=sum(map(len,seen.values())))
    bydir=Counter()
    for name,h in active.items():
        root=name.split('/')[0] if '/' in name else '(root)'
        bydir[root]+=blobs[h]
    current=dict(**inv(active),unique=len(set(active.values())),
                 raw_bytes=sum(bydir.values()),unique_bytes=sum(blobs[k] for k in set(active.values())),
                 bytes_by_directory=dict(sorted(bydir.items())))
    print('totals',current,stats,flush=True)
    proof=read(HERE/'physical-check-20261214.json')['transport']
    spec=proof['prepared']
    package=spec['gzip_bytes']
    stages=read(ROOT/'scripts/pages-downloads.json')['release']
    assert sum(r['bytes'] for r in stages)+package==proof['transferred']
    assert len(stages)+1==proof['local_http_responses']
    largest=max([package]+[r['bytes'] for r in stages])
    assert len(stages)+1<=1000 and largest<2**31
    deployed=proof['read_back']
    assert deployed==spec['tree_deployed'] and deployed['bytes']<=10**9
    reader=dict(files=deployed['files'],bytes=deployed['bytes'],headroom_at_decimal_gb=10**9-deployed['bytes'],
                assets=len(stages)+1,largest=largest,all_assets=proof['transferred'])
    print('reader',reader,flush=True)
    return dict(revision=REV,script=digest(Path(__file__)),physical=digest(HERE/'physical-check-20261214.json'),
                git=git('--version').decode().strip(),checked_names_only=True,read_contents=False,
                current=current,reachable=stats,preview=reader,uploaded=False)


if __name__=='__main__':
    write(HERE/(Path(__file__).stem+'.json'),run())
