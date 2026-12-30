"""Temporarily materialize the exact historical query baseline if omitted in the author checkout."""
from importlib import import_module
from pathlib import Path
from contextlib import contextmanager
from part17_reader_zip import HERE,ROOT,digest,read,write
import sys

site=import_module('reader-seventeen-20261230-site')
SELF=Path(__file__).resolve()

@contextmanager
def baseline(work):
    key='research/first-edition-review/han-titles-pages.json'
    local=ROOT/key
    assert local.parent==HERE==HERE.resolve(strict=True)
    assert read(HERE/'routes-search-cases.json')['baseline']==local.name
    expected=read(HERE/'physical-search-20261214.json')['baseline']
    repo,mark,_=site.locate(work)
    raw=site.git(repo,'show',mark['source']+':'+key)
    assert site.sha256(raw).hexdigest()==expected
    assert raw==site.git(ROOT,'show',site.driver.PIN+':'+key)
    create=not local.exists()
    if create:
        assert site.git(ROOT,'ls-files','-t','--',key).decode().strip()=='S '+key
        with local.open('xb') as f:f.write(raw)
    try:
        assert digest(local)==expected
        yield dict(program=digest(SELF),path=key,bytes=len(raw),sha256=expected,temporary=create)
    finally:
        if create:
            assert local.resolve(strict=True)==local and local.stat().st_nlink==1 and local.read_bytes()==raw
            local.unlink()
            assert not local.exists()

if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    work=site.driver.directory(sys.argv[1])
    with baseline(work) as data:
        site.search(work)
    write(work/'search-origin.json',dict(data,released=True))
