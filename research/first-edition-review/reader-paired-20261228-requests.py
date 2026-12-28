"""Measure which generated assets Chromium requests in two clean browser contexts."""
from collections import Counter
from importlib import import_module
from pathlib import Path
import json
import sys
from part17_reader_zip import read, write, digest

site = import_module('reader-paired-20261228-site')
SELF = Path(__file__).resolve()
JS = SELF.with_suffix('.js')


def inspect(work,cli,stage=None):
    mark,folder=stage if stage is not None else site.preview(work)
    assert folder.parent==work and digest(folder/'manifest.json')==mark['manifest']
    assert not mark.get('uploaded',False) and not read(folder/'manifest.json')['uploaded']
    dist=folder/'pages'
    sizes={f.relative_to(dist).as_posix():f.stat().st_size for f in (dist/'assets').rglob('*')
           if f.is_file() and f.suffix in {'.js','.json'}}
    heavy={n:v for n,v in sorted(sizes.items()) if n.endswith('.js') and v>500000}
    config=dict(base=f'http://127.0.0.1:{site.http.PORT}/llm-from-zero/')
    program=work/'network.js'
    program.write_text(JS.read_text('utf8').replace('__CONFIG__',json.dumps(config)),'utf8')
    with site.http.serve(work,dist):
        result=site.http.cli_run.exercise(str(cli), program)
    assert not result['errors'] and len(result['runs'])==2,result['errors']
    for run in result['runs']:
        timeline=run['stages']
        assert [stage['action'] for stage in timeline]==['article','open','query','jump','repeat','other','chapter']
        seen=set()
        for stage in timeline:
            paths=stage.pop('files')
            assert set(paths)<=sizes.keys(),list(set(paths)-sizes.keys())[:3]
            index=[p for p in paths if p.startswith('assets/chunks/@localSearchIndexroot.')]
            parts=[p for p in paths if p.startswith('assets/search/')]
            stage.update(requests=len(paths),index=len(index),parts=len(parts),
                assetFileBytes=sum(sizes[p] for p in paths),postingsFileBytes=sum(sizes[p] for p in parts),
                newFiles=len(set(paths)-seen),large=[n for n in paths if n in heavy],
                files=sorted(Counter(paths).items()))
            seen.update(paths)
        print(run['width'],[(s['action'],s['requests'],s['index'],s['parts'],s['assetFileBytes']) for s in timeline])
    receipt=dict(result,manifest=mark['manifest'],subject=SELF.stem,large=heavy,program=digest(SELF),probe=digest(JS),
                 measure='Browser requests, generated JS/JSON lengths. Not network transfer bytes.',uploaded=False)
    write(work/'asset-trace.json',receipt)


if __name__=='__main__':
    inspect(site.history.workdir(sys.argv[1]), Path(sys.argv[2]).resolve(strict=True))
