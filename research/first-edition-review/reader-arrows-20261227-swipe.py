"""Use browser touch input to reach both ends of the wide teaching tables."""
from pathlib import Path
from importlib import import_module
import json
import sys
from part17_reader_zip import digest, write

SELF=Path(__file__).resolve()
driver=import_module("reader-arrows-20261227-reader")
http=driver.saved.http


def run(work,cli):
    site,build,_=driver.locate(work)
    src=SELF.with_suffix('.js')
    case=work/'swipe'
    case.mkdir(exist_ok=True)
    plan=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/zh-cn/',folder=case.as_posix())
    program=case/'trial.js'
    program.write_text(src.read_text('utf8').replace('__CFG__',json.dumps(plan)),'utf8')
    with http.serve(case,site/'pages'):
        result=http.cli_run.exercise(str(cli),program)
    assert not result['errors'],result['errors']
    assert len(result['visits'])==6 and len(result['pictures'])==2
    for item in result['visits']:
        assert item['page']==0 and item['back']<=1
        if item['overflow']>1:
            assert item['end']>=item['overflow']-1 and all(item['swipes'])
    for item in result['pictures']:
        item['sha256']=digest(case/item['file'])
    write(work/'swipe.json',dict(**result,program=digest(SELF),browser=digest(src),manifest=build['manifest']))
    print(result['visits'])


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    run(*(Path(f).resolve(strict=True) for f in sys.argv[1:]))
