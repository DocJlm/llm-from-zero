"""Run the original reader interactions and verify the real stage over loopback."""
from contextlib import contextmanager
from importlib import import_module
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from part17_reader_zip import HERE,ROOT,digest,read,write

transport=import_module('preview-transport')
ui=import_module('routes-ui')
cli_run=import_module('kimi-sparse')
import check_site
import prepare

PORT=4391


@contextmanager
def serve(work,folder):
    source="""import { preview } from 'vite'
    const server=await preview({configFile:'preview.config.mjs',preview:{
      host:'127.0.0.1',port:Number(process.argv[2]),strictPort:true,open:false},
      build:{outDir:process.argv[1]}})
    process.stdin.once('end',()=>server.httpServer.close(()=>process.exit(0)))
    process.stdin.resume()
    console.log('physical-preview-ready')"""
    log=work/'reader.log'
    with log.open('wb') as stream:
        proc=subprocess.Popen(['node','--input-type=module','-e',source,str(folder),str(PORT)],
                              stdin=subprocess.PIPE,stdout=stream,stderr=subprocess.STDOUT,cwd=ROOT)
        try:
            start=time.monotonic()
            while b'physical-preview-ready' not in log.read_bytes():
                if proc.poll() is not None or time.monotonic()-start>120:
                    raise RuntimeError(log.read_text('utf8','replace')[-600:])
                time.sleep(.5)
            yield
        finally:
            proc.stdin.close()
            proc.wait(timeout=60)


def exercise(work,cli):
    program=HERE/'routes-ui.js'
    targets=read(HERE/'routes-search-cases.json')['targets'][-3:]
    cases=list(ui.cases())
    settings=dict(work=work.as_posix(),kind='physical',targets=targets,cases=cases,
                  base=f'http://127.0.0.1:{PORT}/llm-from-zero/')
    js=work/'reader.js'
    js.write_text(program.read_text('utf8').replace('__CONFIG__',json.dumps(settings)),encoding='utf8')
    report=cli_run.exercise(str(cli),js)
    assert not report['errors']
    old=read(HERE/'routes-ui-full-pages.json')
    assert old['script']==digest(program) and old['runner']==digest(Path(ui.__file__))
    assert len(cases)==16 and [v['width'] for v in report['results']]==[320,1280]
    for row,prior in zip(report['results'],old['report']['results'],strict=True):
        assert row['dark']==(row['width']==320)
        assert row['queries']==[v['query'] for v in targets]
        assert abs(row['returnTo']-85)<6
        expected=[[r['strict'],r['steps'],r['edges'],len(r['active'])] for r in cases]
        assert row['checked']==prior['checked']==[dict(px=size,rows=expected) for size in (17,22)]
        assert len(row['shots'])==6
        row['shots']={k:digest(work/k) for k in row['shots']}
        row['different']=[k for k,h in row['shots'].items()
                          if prior['shots'][k.replace('physical-','pages-',1)]!=h]
        print(row['width'],row['returnTo'],row['different'],flush=True)
    return report


def run(out,cli):
    assert __debug__
    stage, = out.glob('pages-*')
    src=stage/'pages'
    package=out/'package'
    proof=read(package/'receipt.json')
    assert proof['rehearsal'] and not proof['uploaded']
    assert proof['manifest_sha256']==digest(stage/'manifest.json')==read(out/'build.json')['manifest']
    os.environ['NO_PROXY']='127.0.0.1,localhost'
    with serve(out,src):
        browser=exercise(out,cli)
        write(out/'reader-browser.json',browser)
        route=check_site.probe(package,PORT)
        assert not route['online'] and route['commit']==proof['commit']
        print('checked reader addresses',route['checks'],flush=True)
        _,planned=check_site.routes(package)
        files={f.relative_to(src).as_posix():(f.stat().st_size,digest(f))
               for f in prepare.payload.enumerate_files(src) if f.name!='.gitignore'}
        assert prepare.tree(files)==proof['tree_deployed']
        rest=transport.remaining(PORT,files,planned)
        print('additional files',rest['files'],flush=True)
    paths=[Path(__file__),Path(transport.__file__),Path(cli_run.__file__),Path(ui.__file__),
           HERE/'routes-ui.js',HERE/'routes-ui-full-pages.json',HERE/'routes-search-cases.json',
           ROOT/'preview.config.mjs',ROOT/'publishing/check_site.py']
    result=dict(source=proof['commit'],receipt=digest(package/'receipt.json'),artifacts=proof['tree_deployed'],
                sources={p.name:digest(p) for p in paths},routes=route,additional=rest,browser=browser,
                browser_cli=digest(cli),local_only=True,uploaded=False)
    write(out/'http.json',result)


if __name__=='__main__':
    run(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
