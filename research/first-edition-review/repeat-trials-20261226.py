"""Review the staged lesson, other rendered pages, search, cross-links and package bytes."""
from importlib import import_module
from pathlib import Path
import json
import os
import shutil
import sys

from part17_reader_zip import HERE,ROOT,read,digest,write

SELF=Path(__file__).resolve()
build=import_module(SELF.stem+'-stage')
REV=build.REV
base=build.base
scope=import_module('scope-paths-20261214')
LAB='zh-cn/labs/repeat-trials'
PAPER='zh-cn/papers/claude56-score-units'
GPT='zh-cn/models/gpt6-factuality'
CLAUDE='zh-cn/models/claude-repairs'
COURSE='zh-cn/course/14-evaluation-reliability/comparing-uncertain-scores'
ANCHOR='/llm-from-zero/'+LAB+'#move-one'
ZIP='labs/repeat-trials/repeat-trials.zip'
PACKAGE=read(SELF.with_name(SELF.stem+'-package.json'))


def ui(out,cli):
    stage,stamp=base.stage(out)
    assert stamp['source']==REV
    term='保持答对总数不变'
    code=SELF.with_suffix('.js')
    reference=read(ROOT/'labs/203-repeat-trials/reference.json')['rows']
    assert len(reference)==111
    cfg=dict(base=f'http://127.0.0.1:{base.http.PORT}/llm-from-zero/',out=out.as_posix(),target=ANCHOR,
             term=term,zip=[PACKAGE['bytes'],PACKAGE['sha256']],reference=reference)
    driver=out/'exercise.js'
    driver.write_text(code.read_text('utf8').replace('__CONFIG__',json.dumps(cfg)),'utf8')
    with base.http.serve(out,stage/'pages'):
        steps=base.http.cli_run.exercise(str(cli),driver)
    assert not steps['errors'],steps['errors'][:3]
    assert [(r['width'],r['size']) for r in steps['results']]==[
        (w,s) for w in [320,390,1440] for s in [17,22]]
    for row in steps['results']:
        row['sha256']=digest(out/row['file'])
        assert row['zip']==cfg['zip'] and row['data']['heights']==reference[55][3:]
    assert len(steps['pages'])==18
    assert max(x['steps'] for x in steps['results'])==110
    steps.update(program=digest(code),manifest=stamp['manifest'],runner=digest(Path(base.http.cli_run.__file__)))
    write(out/'observations.json',steps)
    print([(r['width'],r['size'],r['data']['overflow']) for r in steps['results']],flush=True)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    ui(*[Path(item).resolve() for item in sys.argv[1:]])
