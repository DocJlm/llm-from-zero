"""Use a staged author site and real files. Rehearsal only, with no publication."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys

from part17_reader_zip import ROOT,HERE,digest,read,write
http=import_module('physical-http-20261214')
repair=import_module('package-companions-20261228')
SELF=Path(__file__).resolve()
PROBE=SELF.with_suffix('.js')


def run(site, cli):
    pages=site/'pages'
    assets=site/'release'
    layout=read(site/'manifest.json')
    assert layout['uploaded'] is False and layout['tag']=='first-edition-rehearsal'
    versions=read(ROOT/repair.INDEX)
    assert len(list((pages/'zh-cn').rglob('*.html')))==560
    for row in versions:
        package=assets/Path(row['path']).name
        assert package.stat().st_size==row['bytes'] and digest(package)==row['current']
        assert not (pages/row['path']).exists()
    table=(pages/'labs/archive-checksums.txt').read_text('utf8').splitlines()
    checks={v:k for k,v in (line.split('  ') for line in table)}
    assert len(checks)==len(table)==201
    for path,value in checks.items():
        f=pages/path
        alt=assets/Path(path).name
        assert f.is_file() != alt.is_file() and digest(f if f.is_file() else alt)==value
    assert len(list(assets.glob('*.zip')))==len(layout['release'])==29
    original=read(HERE/'reader-paths-20261214.json')['archives'][versions[0]['path']]['original']
    with TemporaryDirectory(prefix='check-',dir=site) as tmp:
        work=Path(tmp)
        name=Path(versions[1]['path']).name
        earlier=work/'renamed.zip'
        earlier.write_bytes(repair.original('docs/public/'+versions[1]['path']))
        assert digest(earlier)==versions[1]['previous']
        unknown=work/name
        unknown.write_bytes(b'Different content, same name.\n')
        examples=dict(older=earlier.as_posix(),current=(assets/name).as_posix(),
                      unknown=unknown.as_posix(),unknownHash=digest(unknown))
        settings=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',versions=versions,
                      examples=examples,folder=work.as_posix(),original=original,
                      special=checks['labs/neural-networks/neural-networks-v1.zip'])
        script=work/'check.js'
        script.write_text(PROBE.read_text('utf8').replace('__CONFIG__',json.dumps(settings)),'utf8')
        with http.serve(work,pages):
            visits=http.cli_run.exercise(str(cli),script)
        assert not visits['errors'] and [c['width'] for c in visits['controls']]==[320,1280],visits
        for control in visits['controls']:
            f=work/(str(control['width'])+'.md')
            assert f.read_bytes()==(ROOT/repair.NOTICE).read_bytes()
            control.update(download=digest(f))
            assert len(control['checks'])==13
    assert not work.exists()
    return dict(driver=digest(SELF),probe=digest(PROBE),manifest=digest(site/'manifest.json'),
        versions=digest(ROOT/repair.INDEX),checksums=digest(pages/'labs/archive-checksums.txt'),
        files=layout['files'],bytes=layout['bytes'],release=29,release_bytes=layout['releaseBytes'],
        pages=560,active=len(checks),uploaded=False,visits=visits)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    result=run(*[Path(x).resolve(strict=True) for x in sys.argv[1:]])
    print(result)
    write(SELF.with_suffix('.json'),result)
