"""Recalculate reference values independently and check the rendered controls."""
import math
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
import time
from part17_reader_zip import HERE, ROOT, digest, read, write


def cases():
    for i,n in enumerate((1,2,4)):
        for multi in (False,True):
            for temp in (1,.5):
                weights=[math.exp(s/temp) for s in [2,1,3,0][:n]]
                accepted=[0,2] if n==4 and multi else [0]
                total=sum(weights)
                positive=sum(weights[k] for k in accepted)
                rows=[]
                for k,doc in enumerate(('T01','T03','T05','T02')):
                    p=None
                    if k>=n:
                        values=[f'在第 {k//n+1} 批，未参与这次比较']
                    else:
                        p=weights[k]/total
                        grad=(p-(weights[k]/positive if k in accepted else 0))/temp
                        action='压低' if grad>0 else '推高' if grad<0 else '不变'
                        label='正例' if k in accepted else '负例'
                        sign='+' if grad>0 else ''
                        values=[f'{label} · {p:.1%}',f'梯度 {sign}{grad:.4f} · {action}']
                    rows.append(dict(id=doc,values=values,width=p))
                hint=f'分成 {4//n} 批，合计更新一次。第一问能比较 {n} 份资料。'
                note='只有 T01' if n==1 else '下一批' if n==2 else '转为负' if multi else '当作负例'
                yield dict(selected=[i,3+int(multi),5+int(temp==.5)],rows=rows,note=note,hint=hint,
                           totals=[f'{positive/total:.1%}',f'{math.log(total/positive):.4f}'])


def run(work,kind,port,cli):
    assert kind in ['normal','pages'] and __debug__
    build=read(work/(kind+'.json'))
    assert build['kind']==kind and build['driver']==digest(HERE/'attention-preview.mjs')
    assert not any(build[k] for k in ('completeSite','deployable','uploaded'))
    for path,expected in build['hashes'].items():
        assert digest(work/kind/path)==expected
    query=read(HERE/'candidates-search-cases.json')['targets'][-1]['query']
    data=dict(work=work.as_posix(),kind=kind,query=query,cases=list(cases()),
              base=f'http://127.0.0.1:{int(port)}/llm-from-zero/')
    program=HERE/'candidates-ui.js'
    js=work/(kind+'-browser.js')
    js.write_text(program.read_text('utf8').replace('__CONFIG__',json.dumps(data)),encoding='utf8')
    serve="""import { preview } from 'vite'
    const server=await preview({configFile:'preview.config.mjs',preview:{
      host:'127.0.0.1',port:Number(process.argv[2]),strictPort:true,open:false},
      build:{outDir:process.argv[1]}})
    process.stdin.once('end',()=>server.httpServer.close(()=>process.exit(0)))
    process.stdin.resume()
    console.log('candidates-ready')"""
    log=work/(kind+'-server.log')
    with log.open('wb') as stream:
        proc=subprocess.Popen(['node','--input-type=module','-e',serve,str(work/kind),port],
                              stdin=subprocess.PIPE,stdout=stream,stderr=subprocess.STDOUT,cwd=ROOT)
        try:
            start=time.monotonic()
            while b'candidates-ready' not in log.read_bytes():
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
        assert entry['checked']==[dict(px=size,states=12) for size in (17,22)]
        entry['shots']={name:digest(work/name) for name in entry['shots']}
        print(kind,entry['width'],entry['math'],entry['returnTo'],entry['checked'])
    write(HERE/f'candidates-ui-{kind}.json',dict(build=build,report=report,script=digest(program),
                                               runner=digest(Path(__file__)),uploaded=False))


if __name__=='__main__':
    run(Path(sys.argv[1]).resolve(strict=True),*sys.argv[2:])
