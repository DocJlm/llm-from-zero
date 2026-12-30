"""Exercise install links, saved files, old ZIPs, individual installers and an unknown hash."""
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from functools import partial
from importlib import import_module
from hashlib import sha256
import json, os, sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
BASE='/llm-from-zero/'
JS=HERE/'browser-notices-20261230-site.js'
run=import_module('kimi-sparse').exercise

def read(path):
    return json.loads(path.read_bytes())

def digest(p):
    return sha256(p.read_bytes()).hexdigest()

class Local(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def do_GET(self):
        target=urlsplit(self.path).path
        if not target.startswith(BASE) or '..' in target or '%' in target or chr(92) in target:
            self.send_error(404)
            return
        self.path=target+('index.html' if target.endswith('/') else '' if Path(target).suffix else '.html')
        super().do_GET()

def check(work,cli):
    report=read(work/'render.json')
    assert not report['completeSite'] and not report['uploaded']
    assert report['driver']==digest(HERE/'browser-notices-20261230-render.mjs')
    revisions=read(ROOT/'docs/.vitepress/application-versions.json')
    records=read(HERE/'browser-notices-20261230.json')['sources'][:3]
    items=[]
    expected={'browser-MIT.txt':digest(ROOT/'docs/public/notices/browser-MIT.txt')}
    for row,app,slug in zip(revisions[1:],('study','evidence'),(
            'course/15-applications/delivering-a-debuggable-assistant','labs/multimodal-evidence-assistant'),strict=True):
        path=row['path']
        assert row['current']==report['copies'][path]==digest(ROOT/'docs/public'/path)
        hashes=[m['sha256'] for r in records if r['package']==path and r['sha256']==row['previous']
                for m in r['installers']]
        assert len(hashes)==2
        name=Path(path).name
        expected[name]=row['current']
        items.append(dict(**row,app=app,name=name,slug='zh-cn/'+slug,hashes=hashes))
    workdir=work/'checks'
    workdir.mkdir(exist_ok=True)
    folder=workdir/'saved'
    folder.mkdir(exist_ok=True)
    assert folder.resolve(strict=True)==folder
    files=work/'llm-from-zero'
    assert files.is_dir() and files.resolve()==files
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Local,directory=work)) as server:
        observer=Thread(target=server.serve_forever,daemon=True)
        observer.start()
        try:
            url='http://127.0.0.1:'+str(server.server_port)+BASE
            setup=dict(base=url,items=items,folder=folder.as_posix())
            script=workdir/'probe.js'
            script.write_text(JS.read_text('utf8').replace('__CONFIG__',json.dumps(setup,ensure_ascii=False)),'utf8')
            os.chdir(workdir)
            visits=run(cli,script)
        finally:
            server.shutdown()
            observer.join()
    assert not visits['errors']
    assert len(visits['events'])==20 and len(visits['downloads'])==16 and len(visits['views'])==26
    entries={}
    for w,tag,name,path in visits['downloads']:
        assert path==f'{w}-{tag}-{name}' and path not in entries
        assert digest(folder/path)==expected[name]
        entries[path]=expected[name]
    assert {w for w,*_ in visits['events']}=={320,1280}
    for width in (320,1280):
        assert sum(w==width and show for w,_,_,show in visits['events'])==6
        assert sum(w==width and k=='browser-MIT.txt' for w,_,k,_ in visits['downloads'])==6
    pictures={p.name:digest(p) for p in folder.glob('*.png')}
    assert len(pictures)==4
    return dict(render=report,verified=entries,screens=pictures,script=digest(JS),
                driver=digest(Path(__file__)),browser=visits)

if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    work=Path(sys.argv[1]).resolve(strict=True)
    result=check(work,Path(sys.argv[2]).resolve(strict=True))
    with (work/'checked.json').open('xb') as out:
        out.write((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    print('browser',len(result['browser']['events']),len(result['verified']),len(result['screens']))
