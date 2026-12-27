"""Compare actual browser resource bodies at page open, search and navigation."""
from importlib import import_module
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from part17_reader_zip import digest,read,write

SELF=Path(__file__).resolve()
SCRIPT=SELF.with_suffix('.js')
audit=import_module('acoustic-step-20261227')
http=audit.http


def run(work,cli):
    site,info=audit.locate(work)
    pages=site/'pages'
    scripts=sorted((p.name,p.stat().st_size) for p in (pages/'assets').rglob('*.js') if p.stat().st_size>=500000)
    sizes=dict(scripts)
    assert len(sizes)==len(scripts)
    index,=[name for name in sizes if name.startswith('@localSearchIndexroot.')]
    parts=list((pages/'assets/search').rglob('*.json'))
    with TemporaryDirectory(dir=work,prefix='load-') as folder:
        root=Path(folder)
        test=root/'measure.js'
        base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/'
        test.write_text(SCRIPT.read_text('utf8').replace('__BASE__',json.dumps(base)),encoding='utf8')
        with http.serve(root,pages):
            result=http.cli_run.exercise(str(cli),test)
    assert not root.exists() and not result['errors'],result['errors']
    assert [r['width'] for r in result['reports']]==[320,1280]
    for row in result['reports']:
        print(row,flush=True)
        assert row['landing']['index']['items']==row['landing']['parts']['items']==0
        assert row['queried']['index']['decoded']==sizes[index]
        assert 0 < row['queried']['parts']['items'] <= len(parts)
        for label in ('landing','opened','queried','arrived'):
            assert all(sizes[n]==v for n,v in row[label]['big'])
    proof=dict(source=info['source'],manifest=info['manifest'],driver=digest(SELF),script=digest(SCRIPT),
               large=sizes,index=index,parts=len(parts),bytes=sum(p.stat().st_size for p in parts),
               observations=result,temporaryRemoved=True,uploaded=False)
    write(SELF.with_suffix('.json'),proof)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    run(*[Path(name).resolve(strict=True) for name in sys.argv[1:]])
