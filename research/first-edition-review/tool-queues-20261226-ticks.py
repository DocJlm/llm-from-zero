"""Compare pre-fix and post-fix tick wrapping at matched font and viewport settings."""
from importlib import import_module
from pathlib import Path
import json
import sys
from part17_reader_zip import HERE,ROOT,read,digest,write

SELF=Path(__file__).resolve()
http=import_module('animal-prefixes-20261226').prior.http


def check(logs,cli,side):
    stage=Path((logs/'output.txt').read_text('utf8'))
    assert stage==stage.resolve(strict=True) and stage.parent.parent==ROOT/'.references'
    assert stage.parent.name.startswith('queues-proof-')
    root,=stage.glob('pages-*')
    manifest=digest(root/'manifest.json')
    source=read(logs/'build.json')['source']
    assert manifest==read(logs/'build.json')['manifest'] and not read(root/'manifest.json')['uploaded']
    code=SELF.with_suffix('.js')
    config=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',out=logs.as_posix(),side=side)
    driver=logs/'check-ticks.js'
    driver.write_text(code.read_text('utf8').replace('__CONFIG__',json.dumps(config)),'utf8')
    with http.serve(logs,root/'pages'):
        data=http.cli_run.exercise(str(cli),driver)
    seen=data['screens']
    assert [(r['width'],r['size']) for r in seen]==[(w,n) for w in (320,390,1440) for n in (17,22)]
    for row in seen:
        row['sha256']=digest(logs/row['file'])
        assert row['data']['names']==['0','5','10','15','20','25']
        if side=='after':
            details=row['data']
            assert details['lines']==[1]*6 and details['page']<=1
            assert not details['conflict'] and not details['crossing'] and not details['clip'],row
    record=dict(source=source,manifest=manifest,program=digest(SELF),driver=digest(code),results=seen)
    write(logs/(side+'-ticks.json'),record)
    print([(r['width'],r['size'],r['data']['lines'][-1]) for r in seen])


if __name__=='__main__':
    if not __debug__ or sys.argv[1] not in ('before','after'):
        raise SystemExit('before or after, followed by log directory and CLI')
    check(*[Path(n).resolve(strict=True) for n in sys.argv[2:]],sys.argv[1])
