from pathlib import Path
from tempfile import TemporaryDirectory
import os,sys,subprocess,time,json
from importlib import import_module
from urllib.request import build_opener,ProxyHandler
from part17_reader_zip import ROOT,HERE,write,digest,read
m=import_module('tool-queues-20261226')
http=m.page_check.http
prog=HERE/'zip-space-20261226-units.js'
base='http://127.0.0.1:4376/llm-from-zero/zh-cn/'
direct=build_opener(ProxyHandler({}))
try:
 direct.open(base,timeout=1)
except OSError: pass
else: raise RuntimeError('Port in use')
with TemporaryDirectory(dir=Path(os.environ['SCRATCH9']),prefix='units-') as path:
 folder=Path(path)
 with (folder/'dev.log').open('wb') as log:
  proc=subprocess.Popen(['node','--max-old-space-size=4096','node_modules/vitepress/bin/vitepress.js','dev','docs','--host','127.0.0.1','--port','4376','--strictPort'],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
  try:
   for n in range(136):
    if proc.poll() is not None: raise RuntimeError((folder/'dev.log').read_text('utf8','replace')[-720:])
    try:
     with direct.open(base+'resources/',timeout=12) as res:
      assert res.status==200
      break
    except OSError: time.sleep(1)
   else: raise RuntimeError("no dev server")
   target=folder/'dev.js'
   conf=dict(url=base,out=folder.as_posix())
   target.write_text(prog.read_text('utf8').replace('__DATA__',json.dumps(conf)),'utf8')
   data=http.cli_run.exercise(os.environ['PREVIEW_CLI'],target)
   assert not data['errors'] and len(data['checks'])==2,data['errors']
   print([r['top'] for r in data['checks']],data['fallback'],flush=True)
  finally:
   if proc.poll() is None:
    proc.terminate()
    proc.wait(timeout=30)
 for row in data['checks']:
  row['picture']=digest(folder/row['file'])
 data['contents']={k:digest(ROOT/'docs/zh-cn'/(k+'.md')) for k in ['resources/index','labs/operation-order','labs/unified-multimodal']}
 data['program']=digest(prog)
 data['driver']=digest(HERE/'zip-space-20261226-units.py')
 data['mode']='development'
 data['uploaded']=False
 write(folder/'ready.json',data)
 for _ in range(100):
  if (folder/'inspected').is_file():break
  time.sleep(3)
assert not Path(path).exists()
write(prog.with_suffix('.json'),data)
