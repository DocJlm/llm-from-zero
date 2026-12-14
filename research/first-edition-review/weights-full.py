"""Exercise a full build on loopback, with one disposable server per run."""
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys

from part17_reader_zip import HERE, ROOT, digest, read, write

HEAD = 'c4b23bcb705677ea7c9a894525f47a1d1bad0235'
NAME = 'weights'
PUBLIC = ROOT/'docs/public'
baseline = import_module('joined-book')
baseline.HEAD = HEAD
local = baseline.local
ASSETS = [*baseline.ASSETS,
          ('course/14-evaluation-reliability/designing-task-evaluation',
           'labs/evaluation-reliability/evaluation-reliability.zip','evaluation-reliability.zip')]


def controls(work,kind,origin,cli):
    cfg=dict(work=work.as_posix(),kind=kind,base=origin+'/llm-from-zero/',
             query=read(HERE/'weights-search-cases.json')['targets'][-1]['query'],
             cases=list(import_module('weights-ui').cases()))
    source=HERE/'weights-ui.js'
    runner=work/(kind+'-controls.js')
    runner.write_text(source.read_text('utf8').replace('__CONFIG__',json.dumps(cfg)),encoding='utf8')
    report=import_module('kimi-sparse').exercise(cli,runner)
    verify_controls(report)
    for item in report['results']:
        item['shots']={name:digest(work/name) for name in item['shots']}
    return dict(report=report,script=digest(source),cases=digest(HERE/'weights-ui.py'))


def verify_controls(report):
    assert not report['errors'],report['errors'][:5]
    assert [r['width'] for r in report['results']]==[320,1280]
    for r in report['results']:
        assert r['dark']==(r['width']==320) and r['rank']==1 and abs(r['returnTo']-85)<6
        assert r['math']==91 and len(r['shots'])==2
        assert r['checked']==[dict(px=size,states=122) for size in (17,22)]


def browser(work, kind, origin, cli):
    # One fresh Playwright profile per version. Do not reuse personal reading records.
    source = HERE/'joined-book.js'
    stamp = work/(kind+'-preview.json')
    plan = read(HERE/'weights-search-cases.json')
    old = read(HERE/'graph-paths-search-cases.json')
    assert plan['targets'][:len(old['targets'])]==old['targets']
    samples = read(HERE/'weights-expected.json')['changed']
    routes = [p.removeprefix('docs/zh-cn/').removesuffix('.md').replace('/index','/') for p in samples]
    config = dict(origin=origin,work=work.as_posix(),kind=kind,root='/llm-from-zero/',
                  searches=plan['targets'][len(old['targets']):],samples=routes,
                  downloads=[dict(route=r,file=p,name=n) for r,p,n in ASSETS])
    assert len(config['searches'])==7 and len(routes)==7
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
               driver=digest(Path(__file__)),script=digest(source),report=data,
               local_driver=digest(HERE/'joined-book.py'),controls=controls(work,kind,origin,cli))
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
