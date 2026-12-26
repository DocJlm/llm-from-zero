"""Check the palette after the scoped CSS change, including the actual keyboard focus."""
from importlib import import_module
from pathlib import Path
import json
import subprocess
import sys
import time
from tempfile import TemporaryDirectory
from part17_reader_zip import ROOT, digest, write

SELF=Path(__file__).resolve()
http=import_module('tool-queues-20261226').page_check.http
COMPONENT=ROOT/'docs/.vitepress/theme/components/QwenStorage.vue'
PIN='eee546c6b67d79cc9a8d849ad38e03b8a59bba0a'
NODE="""
import {resolveConfig,createServer} from 'vitepress'
import {join} from 'node:path'
const config=await resolveConfig('docs')
config.cacheDir=join(process.argv[1],'cache')
const server=await createServer('docs',{host:'127.0.0.1',port:4376,strictPort:true},undefined,config)
await server.listen()
console.log('palette-ready')
"""


def check(cli,base):
    version=subprocess.check_output(['git','show',PIN+':'+COMPONENT.relative_to(ROOT).as_posix()],cwd=ROOT)
    assert version.count(b':global(.dark) .storage')==1
    assert COMPONENT.read_bytes()==version.replace(b':global(.dark) .storage',b'.dark .storage')
    url='http://127.0.0.1:4376/llm-from-zero/zh-cn/models/qwen-hybrid-state#same-label'
    driver=SELF.with_suffix('.js')
    with TemporaryDirectory(dir=base,prefix='palette-') as tmp:
        folder=Path(tmp)
        log=folder/'dev.log'
        with log.open('xb') as out:
            proc=subprocess.Popen(['node','--max-old-space-size=4096','--input-type=module','-e',NODE,tmp],
                                  cwd=ROOT,stdout=out,stderr=subprocess.STDOUT)
            try:
                for _ in range(120):
                    if proc.poll() is not None:
                        raise RuntimeError(log.read_text('utf8','replace')[-700:])
                    if 'palette-ready' in log.read_text('utf8','replace'):
                        break
                    time.sleep(1)
                else:
                    raise TimeoutError('no preview')
                script=folder/'view.js'
                cfg=json.dumps(dict(url=url,folder=folder.as_posix()))
                script.write_text(driver.read_text('utf8').replace('__CONFIG__',cfg),'utf8')
                result=http.cli_run.exercise(str(cli),script)
            finally:
                if proc.poll() is None:
                    proc.terminate()
                proc.wait(timeout=35)
        assert not result['errors'] and len(result['visits'])==4,result['errors']
        result.update(scope='vitepress-dev',previous=PIN,component=digest(COMPONENT),program=digest(SELF),
                      driver=digest(driver),screens={f.name:digest(f) for f in sorted(folder.glob('*.png'))})
        assert len(result['screens'])==4
        print(folder.name,[(r['width'],r['scheme'],r['modes'][0]['contrast']) for r in result['visits']],flush=True)
        for _ in range(150):
            if (folder/'inspected').is_file():
                break
            time.sleep(2)
    assert not folder.exists()
    result['temporaryRemoved']=True
    assert not SELF.with_suffix('.json').exists()
    write(SELF.with_suffix('.json'),result)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    check(*[Path(x).resolve(strict=True) for x in sys.argv[1:]])
