"""Drive the live VitePress routes and compare the displayed commands with the two tested scripts."""
from importlib import import_module
from pathlib import Path
import json
import subprocess
import sys
import time

from part17_reader_zip import ROOT,HERE,digest,read,write

review=import_module('reader-144-145-review-20261215')
cli_run=import_module('kimi-sparse')
PORT=4387
SERVER="""import { createServer } from 'vitepress'
const server=await createServer('docs',{host:'127.0.0.1',port:4387,strictPort:true,open:false})
await server.listen()
process.stdin.once('end',()=>server.close().then(()=>process.exit(0)))
process.stdin.resume()
console.log('reader-dev-ready')
"""


def visit(work,cli):
    receipt=HERE/'reader-144-145-review-20261215.json'
    checked=read(receipt)
    assert checked['validator']==digest(Path(review.__file__))
    programs=[]
    for driver in review.runners:
        page=checked['results'][driver.ID]
        assert page['lesson']==digest(driver.PAGE)
        assert page['lesson_replay']['input']==driver.PROGRAM
        programs.append(driver.blocks())
    log=work/'dev-server.log'
    path=Path(__file__).with_suffix('.js')
    settings=dict(base=f'http://127.0.0.1:{PORT}/llm-from-zero/zh-cn/labs/',
                  work=work.as_posix(),programs=programs)
    run=work/'exercise.js'
    run.write_text(path.read_text(encoding='utf8').replace('__CONFIG__',json.dumps(settings)),encoding='utf8')
    with log.open('wb') as f:
        proc=subprocess.Popen(['node','--max-old-space-size=4096','--input-type=module','-e',SERVER],
                              stdin=subprocess.PIPE,stdout=f,stderr=subprocess.STDOUT,cwd=ROOT)
        try:
            start=time.monotonic()
            while 'reader-dev-ready' not in log.read_text('utf8','replace'):
                if time.monotonic()-start>480 or proc.poll() is not None:
                    raise RuntimeError(log.read_text('utf8','replace')[-650:])
                time.sleep(.5)
            report=cli_run.exercise(str(cli),run)
        finally:
            proc.stdin.close()
            proc.wait(timeout=75)
    assert not report['errors'],report['errors']
    assert [(r['width'],r['dark']) for r in report['visits']]==[(320,True),(1280,False)]
    for row in report['visits']:
        assert [s['commands'] for s in row['exercises']]==[17,16]
        row['shots']={name:digest(work/name) for name in row['shots']}
    write(Path(__file__).with_suffix('.json'),dict(script=digest(Path(__file__)),ui=digest(path),
          check=digest(receipt),server='VitePress dev over loopback',**report))
    print(report)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    visit(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
