"""Rebuild the previously verified reader tip in an isolated local repository. No remote."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import sys
import time
from part17_reader_zip import HERE, ROOT, digest, read, write

SELF=Path(__file__).resolve()
PIN='ad67eb2fbf4556eb50a940974fdcfd0a66fa8e3a'
older=import_module('application-edition-20261227-project')
s=older.stage
b=older.b
git=older.git
receipt=HERE/'application-edition-20261227.json'
prior=read(receipt)['build']
START=prior['source']
verification=HERE/'steps-edition-20261227.json'


def pinned_table(root):
    """Replay the old table against the exact versions of the index and tests at that time."""
    from hashlib import sha256
    import json
    def raw(name):
        return git(ROOT,'show',older.PIN+':'+name)
    a=git(ROOT,'show',older.BASE+':'+older.MANIFEST)
    b=git(root,'show',older.START+':'+older.MANIFEST)
    c=raw(older.MANIFEST)
    sep=b'  "history": ['
    left,past=a.split(sep)
    original,masked=b.split(sep)
    after,same=c.split(sep)
    assert left==original and same==past
    x,y,z=map(json.loads,(a,b,c))
    changes=[(i,j) for i,j in zip(x['history'],y['history'],strict=True) if i!=j]
    assert len(changes)==4 and all(i['path']==j['path'] and i['sha256']==j['previousSha256'] for i,j in changes)
    pair,=[(i,j) for i,j in zip(x['release'],z['release'],strict=True) if i!=j]
    row,=[r for r in json.loads(raw('docs/.vitepress/application-versions.json')) if r['path']==pair[1]['path']]
    assert pair[0]['path']==pair[1]['path']=='labs/application-retrieval/application-retrieval.zip'
    assert pair[0]['sha256']==row['previous'] and pair[1]['sha256']==row['current']
    assert pair[1]['bytes']==row['bytes']
    table=json.loads(raw('research/first-edition-review/application-tables-20261227.json'))
    assert table['oldReader']==older.START and table['oldAuthor']==older.BASE
    assert table['test']==sha256(raw('tests/reader-revisions.test.mjs')).hexdigest()
    out=after+sep+masked
    assert json.loads(out)==dict(z,history=y['history'])
    for mode,old,new in [('author',a,c),('reader',b,out)]:
        assert sha256(old).hexdigest()==table['variants'][mode]['previous']
        assert sha256(new).hexdigest()==table['variants'][mode]['updated']
    return out


def baseline(root,logs,old):
    assert digest(Path(older.__file__))==prior['driver']
    assert digest(Path(s.__file__))==prior['owner']
    assert prior['private']==older.PIN and prior['projection']['source']==START
    assert read(receipt)['temporaryRemoved'] and not prior['uploaded']
    assert prior['failedTests']==0 and prior['tests']==823
    assert read(receipt)['searchRegression']==dict(checked=97,matched=96,failed='版本检查 暂存',needsRetest=True)
    s.baseline(root,logs,old)
    assert git(root,'rev-parse','HEAD').decode().strip()==older.START
    original=older.next_manifest
    try:
        older.next_manifest=pinned_table
        current,names,info=older.extend(root,logs)
        assert info==prior['projection']
        diff=older.compare(root,current,START)
    finally:
        older.next_manifest=original
    assert diff==prior['difference']
    assert git(root,'rev-parse','HEAD').decode().strip()==START
    (logs/'baseline.json').rename(logs/'application-baseline.json')
    write(logs/'baseline.json',sorted(names))
    print('independent baseline',START,info['commits'],len(current),flush=True)


def main(source,packs,old):
    assert not verification.exists() and git(ROOT,'rev-parse','HEAD').decode().strip()==PIN
    assert shutil.disk_usage(packs).free>6_000_000_000
    with TemporaryDirectory(dir=packs,prefix='sync-') as where:
        logs=Path(where)
        print(logs.name,flush=True)
        hashes=b.checksums(source,packs,old)
        assert hashes==prior['packs']
        with b.repo.isolated(source,packs) as (root,assembly,inventory):
            assert inventory==b.repo.reachable(root,assembly['tip'])
            print(root.name,len(inventory),flush=True)
            baseline(root,logs,old)
            config=dict(private=PIN,base=START,root=root.name,owner=digest(SELF),prior=digest(receipt),
                        packs=hashes,names=digest(logs/'baseline.json'),old=old.name)
            write(logs/'preparing.json',config)
            (logs/'preparing.json').replace(logs/'ready.json')
            deadline=time.monotonic()+4800
            while not (logs/'verified.json').exists():
                if time.monotonic()>deadline:
                    raise TimeoutError('No verified result')
                time.sleep(3)
            result=read(logs/'verified.json')
            assert result['build']['failedTests']==0 and result['build']['tests']==829
            assert not result['uploaded'] and result['build']['owner']==config['owner']==digest(SELF)
            assert result['build']['private']==PIN and result['build']['projection']['base']==START
            assert result['build']['projection']['strict'] and not git(root,'remote')
            older.prev.verify(root,result['build']['source'])
    assert not root.exists() and not logs.exists() and not verification.exists()
    assert git(ROOT,'rev-parse','HEAD').decode().strip()==PIN
    result['temporaryRemoved']=True
    write(verification,result)
    print('released',result['build']['source'],flush=True)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    b.repo.last.shell()
    main(*(Path(s0).resolve(strict=True) for s0 in sys.argv[1:]))
