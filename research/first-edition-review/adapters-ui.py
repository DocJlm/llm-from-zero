"""Cross-check every interactive budget with dimensions from the archived notebook."""
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
import time
from part17_reader_zip import HERE, ROOT, digest, read, write


def cases():
    ref=read(HERE.parent/'manifests/self-hunyuan-a13b-20261214.json')['architecture']
    for i,routed in enumerate((8,16,64)):
        for j,rank in enumerate((4,8,16)):
            attention=ref['attention_lora']*rank//8
            branch=ref['one_expert_per_layer_lora']*rank//8
            experts=(routed+1)*branch
            total=attention+experts
            omitted=ref['total_lora']*rank//8-total
            note=f'{omitted:,}' if omitted else ('与笔记本' if rank==8 else '改了秩')
            yield dict(selected=[i,3+j],routed=routed,branch=routed+1,note=note,
                       amounts=[f'{x:,}' for x in (attention,experts,total)])


def run(work,kind,port,cli):
    assert kind in ['normal','pages'] and __debug__
    build=read(work/(kind+'.json'))
    assert build['kind']==kind and build['driver']==digest(HERE/'attention-preview.mjs')
    assert not any(build[k] for k in ('completeSite','deployable','uploaded'))
    for path,expected in build['hashes'].items():
        assert digest(work/kind/path)==expected
    query=read(HERE/'adapters-search-cases.json')['targets'][-1]['query']
    data=dict(work=work.as_posix(),kind=kind,query=query,cases=list(cases()),
              base=f'http://127.0.0.1:{int(port)}/llm-from-zero/')
    program=HERE/'adapters-ui.js'
    js=work/(kind+'-browser.js')
    js.write_text(program.read_text('utf8').replace('__CONFIG__',json.dumps(data)),encoding='utf8')
    serve="""import { preview } from 'vite'
    const server=await preview({configFile:'preview.config.mjs',preview:{
      host:'127.0.0.1',port:Number(process.argv[2]),strictPort:true,open:false},
      build:{outDir:process.argv[1]}})
    process.stdin.once('end',()=>server.httpServer.close(()=>process.exit(0)))
    process.stdin.resume()
    console.log('adapters-ready')"""
    log=work/(kind+'-server.log')
    with log.open('wb') as stream:
        proc=subprocess.Popen(['node','--input-type=module','-e',serve,str(work/kind),port],
                              stdin=subprocess.PIPE,stdout=stream,stderr=subprocess.STDOUT,cwd=ROOT)
        try:
            start=time.monotonic()
            while b'adapters-ready' not in log.read_bytes():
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
        assert entry['checked']==[dict(px=size,states=9) for size in (17,22)]
        entry['shots']={name:digest(work/name) for name in entry['shots']}
        print(kind,entry['width'],entry['math'],entry['returnTo'],entry['checked'])
    write(HERE/f'adapters-ui-{kind}.json',dict(build=build,report=report,script=digest(program),
                                               runner=digest(Path(__file__)),uploaded=False))


if __name__=='__main__':
    run(Path(sys.argv[1]).resolve(strict=True),*sys.argv[2:])
