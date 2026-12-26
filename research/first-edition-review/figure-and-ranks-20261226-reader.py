"""Exercise the edited pages on the local VitePress development server."""
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
import time
from tempfile import TemporaryDirectory
from urllib.request import build_opener, ProxyHandler
from part17_reader_zip import ROOT, HERE, digest, read, write

SELF=Path(__file__).resolve()
book=import_module('figure-and-ranks-20261226')
http=import_module('tool-queues-20261226').page_check.http
URL='http://127.0.0.1:4376/llm-from-zero/zh-cn/course/'
CSS=ROOT/'docs/.vitepress/theme/style.css'


def check(cli,folder):
    original=read(SELF.with_name('figure-and-ranks-20261226.json'))
    for k,h in original['pages'].items():
        assert digest(book.BOOK/(k+'.md'))==h
    applied=import_module('repository-targets-20261226').STYLE
    assert applied in CSS.read_text('utf8')
    entries=[dict(key=k,link=url,summary=s,text=t) for k,url,s,t in zip(book.CHAPTERS,
        [book.PAPER,book.TOC,book.RRF,book.TOC+'#page=2'],
        ['图中折点','','第一次换位',''],['双精度运算峰值','','compare_ranks.py',''],strict=True)]
    cfg=dict(base=URL,out=folder.as_posix(),entries=entries)
    script=SELF.with_suffix('.js')
    dest=folder/'visit.js'
    dest.write_text(script.read_text('utf8').replace('__DATA__',json.dumps(cfg)),'utf8')
    data=http.cli_run.exercise(str(cli),dest)
    assert not data['errors'],data['errors'][:3]
    assert len(data["icons"])==4
    for entry in data["icons"]:
        icon=entry["icon"]
        assert icon and icon["path"]=="/llm-from-zero/favicon.svg" and icon["status"]==200,entry
        assert icon["mime"].startswith("image/svg+xml") and icon["sha256"]==digest(ROOT/"docs/public/favicon.svg"),entry
    assert len(data['tested'])==4 and len(data['lessons'])==8
    pictures={p.name:digest(p) for p in sorted(folder.glob('*.png'))}
    assert len(pictures)==10
    assert len(data['math'])==6 and all(m['metrics'][0]<=m['metrics'][1]+1 for m in data['math']),data['math']
    return dict(program=digest(SELF),driver=digest(script),inputs=digest(SELF.with_name('figure-and-ranks-20261226.json')),
                css=digest(CSS),pictures=pictures,mode="vitepress-dev",online=False,**data)


def visit(cli,folder):
    direct=build_opener(ProxyHandler({}))
    try:
        direct.open(URL,timeout=1)
    except OSError:
        pass
    else:
        raise RuntimeError('Port in use')
    with (folder/'dev.log').open('wb') as log:
        proc=subprocess.Popen(['node','--max-old-space-size=4096','node_modules/vitepress/bin/vitepress.js',
            'dev','docs','--host','127.0.0.1','--port','4376','--strictPort'],cwd=ROOT,
            stdout=log,stderr=subprocess.STDOUT)
        try:
            for _ in range(90):
                if proc.poll() is not None:
                    raise RuntimeError((folder/'dev.log').read_text('utf8','replace')[-660:])
                try:
                    with direct.open(URL,timeout=10) as res:
                        assert res.status==200
                    break
                except OSError:
                    time.sleep(1)
            else:
                raise RuntimeError("no dev server")
            return check(cli,folder)
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=30)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    cli,base=[Path(arg).resolve(strict=True) for arg in sys.argv[1:]]
    with TemporaryDirectory(dir=base,prefix='keyboard-') as org:
        scratch=Path(org)
        result=visit(cli,scratch)
        write(scratch/'tested.json',result)
        print(scratch.name,result['tested'],flush=True)
        for _ in range(180):
            if (scratch/'inspected').is_file():
                break
            time.sleep(2)
    assert not scratch.exists()
    write(SELF.with_suffix('.json'),result)
