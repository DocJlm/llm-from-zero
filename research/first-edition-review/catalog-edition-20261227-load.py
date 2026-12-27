"""Measure local traffic through the reading directory, its filter, global search and a chapter."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys
from part17_reader_zip import digest,read,write

SELF=Path(__file__).resolve()
SCRIPT=SELF.with_suffix('.js')
driver=import_module('catalog-edition-20261227-reader')


def run(work,cli):
    site,meta,_=driver.locate(work)
    http=driver.saved.http
    pages=site/'pages'
    sizes={p.name:p.stat().st_size for p in (pages/'assets').rglob('*.js') if p.stat().st_size>=500000}
    index,=[name for name in sizes if name.startswith('@localSearchIndexroot.')]
    parts=list((pages/'assets/search').rglob('*.json'))
    assert len(parts)==188
    with TemporaryDirectory(dir=work,prefix='timings-') as folder:
        root=Path(folder)
        test=root/'opened.js'
        base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/'
        test.write_text(SCRIPT.read_text('utf8').replace('__BASE__',json.dumps(base)),encoding='utf8')
        with http.serve(root,pages):
            result=http.cli_run.exercise(str(cli),test)
    assert not root.exists() and not result['errors']
    assert [v['width'] for v in result['reports']]==[320,1280]
    for visit in result['reports']:
        for k in ('landing','filtered','opened','queried','arrived'):
            point=visit[k]
            assert all(sizes[name]==n for name,n in point['big'])
            if k in ('landing','filtered'):
                assert not point['index']['items'] and not point['parts']['items']
        assert visit['queried']['index']['decoded']==sizes[index]
        assert 0<visit['queried']['parts']['items']<=len(parts)
        print(visit['width'],[visit[k]['parts']['items'] for k in ('landing','filtered','opened','queried','arrived')])
    write(work/'local-load.json',dict(source=meta['source'],manifest=meta['manifest'],
          driver=digest(SELF),script=digest(SCRIPT),large=sizes,index=index,parts=len(parts),
          bytes=sum(p.stat().st_size for p in parts),observations=result,temporaryRemoved=True,uploaded=False))


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    run(*[Path(name).resolve(strict=True) for name in sys.argv[1:]])
