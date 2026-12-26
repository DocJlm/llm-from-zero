"""Recheck the final small-screen changes on the actual local VitePress server."""
from pathlib import Path
from importlib import import_module
from tempfile import TemporaryDirectory
import json
import subprocess
import sys
import time
from part17_reader_zip import ROOT,HERE,digest,read,write

source=import_module('reader-runs-20261227-site')
SELF=Path(__file__).resolve()
COMPONENT=ROOT/'docs/.vitepress/theme/components/CifarChainsLab.vue'


def check(work,cli):
    params=dict(base='http://127.0.0.1:4418/llm-from-zero/zh-cn/',folder=work.as_posix(),
                targets=source.targets,atlas=read(source.atlas),lesson=read(source.lesson))
    old=source.SELF.with_suffix('.js')
    program=old.read_text('utf8').replace('当前画面对应的数组','数组位置')
    program=program.replace("await p.waitForFunction(n=>getComputedStyle", "await p.locator('main .vp-doc p').first().waitFor();await p.waitForFunction(n=>getComputedStyle")
    program=program.replace('let frames=0','let misaligned=0,broken=0,frames=0')
    program=program.replace('return {values,overflow,pictures,text:',"""
              const tops=[...el.querySelectorAll('figure img')].map(img=>img.getBoundingClientRect().top)
              const isSplit=[...el.querySelectorAll('.route-source dd span')].some(n=>{
                if(!n.textContent.includes('→'))return false
                const r=document.createRange()
                r.selectNodeContents(n)
                return r.getClientRects().length!==1
              })
              return {split:isSplit,offset:Math.max(...tops)-Math.min(...tops),values,overflow,pictures,text:""")
    program=program.replace('maxOverflow=Math.max','misaligned+=Number(data.offset>1);broken+=Number(data.split);maxOverflow=Math.max')
    program=program.replace('frames,maxOverflow,y','frames,broken,misaligned,maxOverflow,y')
    program=program.replace("visits.push({width", """const icon=await p.evaluate(async()=>{
          const link=document.querySelector('head link[rel="icon"]')
          const res=await fetch(link.href)
          const bytes=await res.arrayBuffer()
          const hex=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),v=>v.toString(16).padStart(2,'0')).join('')
          return {path:new URL(link.href).pathname,status:res.status,hex}
        })
        visits.push({icon,width""")
    script=work/'screen.js'
    script.write_text(program.replace('__CFG__',json.dumps(params)),'utf8')
    result=source.http.cli_run.exercise(str(cli),script)
    print(result['visits'],result['errors'][:4],flush=True)
    fallback=['Failed to load resource: the server responded with a status of 404 (Not Found)',
              'http://127.0.0.1:4418/favicon.ico']
    assert result['errors'] in ([],[fallback]) and len(result['pictures'])==8
    assert all(r['icon']==dict(path='/llm-from-zero/favicon.svg',status=200,hex=digest(ROOT/'docs/public/favicon.svg'))
               for r in result['visits'])
    assert [row['width'] for row in result['visits']]==[320,390,768,1280]
    for row in result['visits']:
        assert row['states']==52 and row['frames']==156
        assert row['misaligned']==row['broken']==0,row
    for pic in result['pictures']:
        pic['sha256']=digest(work/pic['file'])
    return dict(**result,driver=digest(SELF),owner=digest(SELF.with_suffix('.mjs')),browser=digest(old),component=digest(COMPONENT))


def serve(base):
    dest=SELF.with_suffix('.json')
    assert not dest.exists()
    with TemporaryDirectory(prefix='layout-108-',dir=base) as t:
        work=Path(t)
        print(work.name,flush=True)
        with (work/'dev.log').open('xb') as log:
            server=subprocess.Popen(['node','--max-old-space-size=3400',SELF.with_suffix('.mjs'),work],
                                     cwd=ROOT,stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT)
            try:
                for _ in range(900):
                    assert server.poll() is None,(work/'dev.log').read_text('utf8','replace')[-1200:]
                    if (work/'checked.json').is_file():break
                    time.sleep(1)
                result=read(work/'checked.json')
                assert result['component']==digest(COMPONENT)
                for pic in result['pictures']:assert pic['sha256']==digest(work/pic['file'])
            finally:
                if server.poll() is None:server.communicate(input=b'close\n',timeout=60)
            assert server.returncode==0
    assert not work.exists()
    write(dest,result)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    base=Path(sys.argv[2]).resolve(strict=True)
    if sys.argv[1]=='serve':serve(base)
    else:
        work,=base.glob('layout-108-*')
        assert (work/'ready').read_text('utf8')=='/llm-from-zero/'
        if sys.argv[1]=='test':
            write(work/'visits.json',check(work,Path(sys.argv[3])))
        elif sys.argv[1]=='finish':
            (work/'visits.json').replace(work/'checked.json')
        else:raise ValueError('unknown action')
