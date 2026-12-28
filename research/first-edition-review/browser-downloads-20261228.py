"""Verify recovery paths for former temporary test downloads. Read only."""
import hashlib,json,re,subprocess,sys
from pathlib import Path

HERE=Path(__file__).resolve()
ROOT=HERE.parents[2]
PIN='a75b2d301a4928aec88c80af9d5425462cbeae24'
EXPECTED='b36497fdc6b565166fae9140bb9a32c0f5be085b5a80565c8cdfbc56900163ae'


def git(*args,stdin=None):
    return subprocess.check_output(['git','--no-replace-objects',*args],cwd=ROOT,input=stdin)


def audit(check):
    raw=HERE.with_suffix('.json').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==EXPECTED
    manifest=json.loads(raw)
    assert manifest['author']==PIN
    rows=manifest['files']
    names={r['copy'] for r in rows}
    total=sum(r['bytes'] for r in rows)
    assert len(rows)==len(names)==203 and total==282233885
    assert sum(r['revision']==PIN for r in rows)==160
    if check:
        assert git('rev-parse','HEAD').strip().decode()==git('rev-parse','origin/main').strip().decode()
        assert set(git('check-ignore','--stdin',stdin=''.join(n+'\n' for n in names).encode()).decode().splitlines())==names
        assert not git('ls-files','--','tmp')
    ancestry=set(git('rev-list',PIN).decode().splitlines())
    inspected=set()
    for row in sorted(rows,key=lambda x:x['object']):
        rev,path,oid=row['revision'],row['source'],row['object']
        assert rev in ancestry and re.fullmatch('docs/public/labs/[a-zA-Z0-9_./-]+[.]zip',path)
        name=row['copy']
        assert re.fullmatch('tmp/[a-zA-Z0-9_./-]+[.]zip',name) and '..' not in Path(name).parts
        if oid not in inspected:
            data=git('show',rev+':'+path)
            assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==oid
            inspected.add(oid)
            key=rev,path
        assert key==(rev,path)
        assert len(data)==row['bytes'] and hashlib.sha256(data).hexdigest()==row['sha256']
        if check:
            p=ROOT/name
            assert p.resolve()==p and not p.is_symlink()
            if check=='--originals':
                assert p.is_file() and p.stat().st_nlink==1 and p.read_bytes()==data
            else:
                assert not p.exists()
    print(len(rows),total,len(inspected),check or 'verified repository objects')


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    if sys.argv[1:] not in ([],['--originals'],['--removed']):raise ValueError('unexpected argument')
    audit(next(iter(sys.argv[1:]),None))
