"""Exercise a full build on loopback, with one disposable server per run."""
from contextlib import contextmanager
from importlib import import_module
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from urllib.request import build_opener, ProxyHandler

from part17_reader_zip import HERE, ROOT, digest, read, write

HEAD = '8cecc89035dadaa266c9eda73e4eea116319bb71'
NAME = 'graph-paths'
PUBLIC = ROOT/'docs/public'
ASSETS = [('labs/graph-paths','labs/graph-paths/graph-paths.zip','graph-paths.zip'),
          ('papers/attention-all-you-need','labs/transformer-basics/transformer-basics.zip','transformer-basics.zip'),
          ('resources/','notices/experiment-packages.txt','experiment-packages.txt'),
          ('resources/','notices/BOOK-LICENSE.txt','LICENSE.md'),
          ('resources/','notices/THIRD_PARTY_NOTICES.txt','THIRD_PARTY_NOTICES.md')]


@contextmanager
def local(work, kind, port):
    assert kind in ('normal','pages') and 1024<int(port)<65536
    stamp = work/(kind+'-preview.json')
    proof = read(stamp)
    site = HERE/'local-book-preview.mjs'
    assert proof['commit']==HEAD and proof['kind']==kind and proof['driver']==digest(site)
    assert not proof['uploaded'] and not proof['deployable']
    entry = """import { pathToFileURL } from 'node:url'
process.stdin.once('end',()=>process.exit(0))
process.stdin.resume()
await import(pathToFileURL(process.argv[1]))
console.log('joined-book-ready')"""
    command = ['node','--input-type=module','-e',entry,str(site),'serve',kind,str(work),str(port)]
    log = work/(kind+'-serve.log')
    os.environ['NO_PROXY']='127.0.0.1,localhost'
    with log.open('wb') as handle:
        process = subprocess.Popen(command, cwd=ROOT, stdin=subprocess.PIPE, stdout=handle, stderr=subprocess.STDOUT)
        try:
            start = time.monotonic()
            while b'joined-book-ready' not in log.read_bytes():
                if process.poll() is not None or time.monotonic()-start>90:
                    raise RuntimeError(log.read_text('utf8','replace')[-650:])
                time.sleep(.4)
            origin = 'http://127.0.0.1:'+str(port)
            with build_opener(ProxyHandler({})).open(origin+'/llm-from-zero/zh-cn/',timeout=40) as resp:
                assert resp.read()==(work/kind/'zh-cn/index.html').read_bytes()
            yield origin
        finally:
            process.stdin.close()
            process.wait(timeout=50)


def browser(work, kind, origin, cli):
    # One fresh Playwright profile per version. Do not reuse personal reading records.
    source = HERE/'joined-book.js'
    stamp = work/(kind+'-preview.json')
    plan = read(HERE/'graph-paths-search-cases.json')
    old = read(HERE/'code-review-search-cases.json')
    assert plan['targets'][:len(old['targets'])]==old['targets']
    samples = read(HERE/'graph-paths-expected.json')['changed']
    routes = [p.removeprefix('docs/zh-cn/').removesuffix('.md').replace('/index','/') for p in samples]
    config = dict(origin=origin,work=work.as_posix(),kind=kind,root='/llm-from-zero/',
                  searches=plan['targets'][len(old['targets']):],samples=routes,
                  downloads=[dict(route=r,file=p,name=n) for r,p,n in ASSETS])
    assert len(config['searches'])==13 and len(routes)==16
    runner = work/(kind+'-joined.js')
    runner.write_text(source.read_text('utf8').replace('__CONFIG__',json.dumps(config)),encoding='utf8')
    data = import_module('kimi-sparse').exercise(cli,runner)
    assert not data['errors'],data['errors'][:8]
    assert data['partsSeen']>0 and [x['width'] for x in data['runs']]==[320,1280]
    for row in data['runs']:
        assert row['visits']==routes and row['queries']==[t['query'] for t in config['searches']]
        assert row['dark']==(row['width']==320)
        row['screens'] = {name:digest(work/name) for name in row.pop('shots')}
        files = {}
        for (_,src,name),download in zip(ASSETS,row.pop('downloads'),strict=True):
            assert download==f"{kind}-joined-{row['width']}-{name}"
            assert (PUBLIC/src).read_bytes()==(work/download).read_bytes()
            files[name]=digest(work/download)
        row['downloads']=files
    proof=dict(commit=HEAD,kind=kind,stamp=digest(stamp),local_only=True,
               driver=digest(Path(__file__)),script=digest(source),report=data)
    write(HERE/f'{NAME}-browser-{kind}.json',proof)
    print(kind,data['partsSeen'],[(v['width'],v['returned'],len(v['downloads'])) for v in data['runs']])


def run():
    assert __debug__
    work,kind,port,action,*args = sys.argv[1:]
    work=Path(work).resolve(strict=True)
    with local(work,kind,port) as origin:
        if action=='browser':
            browser(work,kind,origin,args[0])
        elif action=='files':
            for script,label,folder in [('local-preview-downloads.py','downloads' if kind=='normal' else 'pages-downloads',[work/kind]),
                                        ('local-preview-assets.py','assets-'+kind,[work,kind])]:
                subprocess.run([sys.executable,'-B','-X','utf8',HERE/script,*folder,port,
                                HERE/(NAME+'-'+label+'.json')],check=True)
        elif action=='transport' and kind=='pages':
            subprocess.run([sys.executable,'-B','-X','utf8',HERE/'preview-transport.py',work,NAME,port,*args],check=True)
        else:
            raise ValueError('browser, files, or pages transport')


if __name__=='__main__':
    run()
