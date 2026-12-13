"""Run the position exercise in local VitePress output, with a Fraction reference."""
from fractions import Fraction
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
import time
from part17_reader_zip import HERE, ROOT, digest, read, write


def cases():
    for d in range(1,5):
        order='BAC'[:d-1]+'D'+'BAC'[d-1:]
        for k in range(1,5):
            ranks=[i for i,c in enumerate(order[:k],1) if c!='D']
            payments=[Fraction(count,rank) for count,rank in enumerate(ranks,1)]
            gains=[('截断线外' if i>k else '0 · 不相关' if c=='D' else f'{ranks.index(i)+1}/{i}')
                   for i,c in enumerate(order,1)]
            ap=sum(payments,Fraction())/3
            yield dict(d=d,k=k,order=order,gains=gains,ap=str(ap),
                       p=str(Fraction(len(ranks),k)),rr=str(Fraction(1,ranks[0]) if ranks else 0),
                       map=str((ap+1)/2))


def run(work,kind,port,cli):
    assert kind in ['normal','pages'] and __debug__
    build=read(work/(kind+'.json'))
    assert build['kind']==kind and build['driver']==digest(HERE/'attention-preview.mjs')
    assert not any(build[k] for k in ('completeSite','deployable','uploaded'))
    for path,expected in build['hashes'].items():
        assert digest(work/kind/path)==expected
    query=read(HERE/'precision-search-cases.json')['targets'][-1]['query']
    data=dict(work=work.as_posix(),kind=kind,query=query,cases=list(cases()),
              base=f'http://127.0.0.1:{int(port)}/llm-from-zero/')
    program=HERE/'precision-ui.js'
    js=work/(kind+'-browser.js')
    js.write_text(program.read_text('utf8').replace('__CONFIG__',json.dumps(data)),encoding='utf8')
    serve="""import { preview } from 'vite'
    const server=await preview({configFile:'preview.config.mjs',preview:{
      host:'127.0.0.1',port:Number(process.argv[2]),strictPort:true,open:false},
      build:{outDir:process.argv[1]}})
    process.stdin.once('end',()=>server.httpServer.close(()=>process.exit(0)))
    process.stdin.resume()
    console.log('precision-ready')"""
    log=work/(kind+'-server.log')
    with log.open('wb') as stream:
        proc=subprocess.Popen(['node','--input-type=module','-e',serve,str(work/kind),port],
                              stdin=subprocess.PIPE,stdout=stream,stderr=subprocess.STDOUT,cwd=ROOT)
        try:
            start=time.monotonic()
            while b'precision-ready' not in log.read_bytes():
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
        assert entry['checked']==[dict(px=size,states=16) for size in (17,22)]
        entry['shots']={name:digest(work/name) for name in entry['shots']}
        print(kind,entry['width'],entry['math'],entry['returnTo'],entry['checked'])
    write(HERE/f'precision-ui-{kind}.json',dict(build=build,report=report,script=digest(program),
                                               runner=digest(Path(__file__)),uploaded=False))


if __name__=='__main__':
    run(Path(sys.argv[1]).resolve(strict=True),*sys.argv[2:])
