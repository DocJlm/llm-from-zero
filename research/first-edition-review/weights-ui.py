"""Check each score against independent enumeration of unmeasured answers."""
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
import time
from part17_reader_zip import HERE, ROOT, digest, read, write


def cases():
    from fractions import Fraction
    def percent(x):
        return f'{float(x*100):.2f}'.rstrip('0').rstrip('.')+'%'
    for missing in [False,True]:
        for tick in range(61):
            direct=Fraction(tick,60)
            rest=(1-direct)/2
            options=range(4) if missing else [None]
            a=[direct+rest*Fraction(1+(1 if t is None else t),3) for t in options]
            b=[direct/2+rest*Fraction(2+(2 if t is None else t),3) for t in options]
            verdict=('甲领先' if min(a)>max(b) else '乙领先' if min(b)>max(a)
                     else '两者同分' if min(a)==max(a)==min(b)==max(b) else '还无法排定名次')
            def label(v):
                return percent(min(v))+(' – '+percent(max(v)) if max(v)!=min(v) else '')
            yield dict(tick=tick,missing=missing,weights=[percent(direct),percent(rest)],
                       labels=[label(a),label(b)],verdict=verdict,
                       bounds=[[float(min(v)),float(max(v)-min(v))] for v in [a,b]])


def run(work,kind,port,cli):
    assert kind in ['normal','pages'] and __debug__
    build=read(work/(kind+'.json'))
    assert build['kind']==kind and build['driver']==digest(HERE/'attention-preview.mjs')
    assert not any(build[k] for k in ('completeSite','deployable','uploaded'))
    for path,expected in build['hashes'].items():
        assert digest(work/kind/path)==expected
    query=read(HERE/'weights-search-cases.json')['targets'][-1]['query']
    data=dict(work=work.as_posix(),kind=kind,query=query,cases=list(cases()),
              base=f'http://127.0.0.1:{int(port)}/llm-from-zero/')
    program=HERE/'weights-ui.js'
    js=work/(kind+'-browser.js')
    js.write_text(program.read_text('utf8').replace('__CONFIG__',json.dumps(data)),encoding='utf8')
    serve="""import { preview } from 'vite'
    const server=await preview({configFile:'preview.config.mjs',preview:{
      host:'127.0.0.1',port:Number(process.argv[2]),strictPort:true,open:false},
      build:{outDir:process.argv[1]}})
    process.stdin.once('end',()=>server.httpServer.close(()=>process.exit(0)))
    process.stdin.resume()
    console.log('weights-ready')"""
    log=work/(kind+'-server.log')
    with log.open('wb') as stream:
        proc=subprocess.Popen(['node','--input-type=module','-e',serve,str(work/kind),port],
                              stdin=subprocess.PIPE,stdout=stream,stderr=subprocess.STDOUT,cwd=ROOT)
        try:
            start=time.monotonic()
            while b'weights-ready' not in log.read_bytes():
                if proc.poll() is not None or time.monotonic()-start>90:
                    raise RuntimeError(log.read_text('utf8','replace')[-600:])
                time.sleep(.4)
            report=import_module('kimi-sparse').exercise(cli,js)
        finally:
            proc.stdin.close()
            proc.wait(timeout=50)
    assert not report['errors'],report['errors'][:5]
    assert [r['width'] for r in report['results']]==[320,1280]
    for entry in report['results']:
        assert entry['dark']==(entry['width']==320) and entry['rank']==1
        assert entry['checked']==[dict(px=size,states=122) for size in (17,22)]
        entry['shots']={name:digest(work/name) for name in entry['shots']}
        print(kind,entry['width'],entry['math'],entry['returnTo'],entry['checked'])
    write(HERE/f'weights-ui-{kind}.json',dict(build=build,report=report,script=digest(program),
                                               runner=digest(Path(__file__)),uploaded=False))


if __name__=='__main__':
    run(Path(sys.argv[1]).resolve(strict=True),*sys.argv[2:])
