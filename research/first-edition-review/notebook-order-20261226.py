"""Check one staged candidate, reading from its real files rather than a previous deployment."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import build_opener, ProxyHandler
from urllib.parse import quote
import json
import shutil
import subprocess
import sys

from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
build=import_module(SELF.stem+'-build')
qa=import_module('tool-queues-20261226')
labs=import_module('lab-directory-20261226')
baseline=read(HERE/'lab-directory-20261226.json')
http=qa.page_check.http
kernel=read(SELF.with_name(SELF.stem+'-kernel.json'))
packages=read(SELF.with_name(SELF.stem+'-package.json'))
notebook='labs/notebook-state/notebook-state.zip'


def locate(logs):
    site=Path((logs/'root.txt').read_text('utf8')).resolve(strict=True)
    assert site.parent.parent==logs and site.parent.name.startswith('payload-')
    data=read(logs/'build.json')
    assert data==read(site.parent/'build.json')
    assert data['driver']==digest(Path(build.__file__))
    assert data['source']==data['tail']['source'] and data['tail']['private']==build.PIN
    assert data['receipt']==read(site.parent/'package/receipt.json') and not data['uploaded']
    assert digest(site/'manifest.json')==data['manifest']
    return site,data


def graph(logs):
    site,record=locate(logs)
    root=site/'pages'
    pages={p.relative_to(root).with_suffix('').as_posix() for p in (root/'zh-cn').rglob('*.html')}
    assert len(pages)==560
    links=qa.prior.check_links(root,pages)
    nav=qa.walk_site(root)
    scope=qa.prior.scope
    items={r['id']:r for r in read(scope.SITE.CATALOG) if r['kind']!='navigation'}
    keys={p['order']:p['id'] for p in items.values() if p['kind']=='course'}
    routes=scope.links_for(root,items)
    assert len(scope.walk([keys[101]],routes,['main','prior','related']))==553
    for a,b in [(207,210),(210,204)]:
        routes[keys[a]]['main'].remove(keys[b])
    assert sha256(json.dumps(routes,sort_keys=True).encode()).hexdigest()==baseline['graph']['nav']['sha256']
    catalog=qa.page_check.main_body(root/'zh-cn/labs/index.html').decode('utf8')
    links_in_index=set(labs.urls(catalog))
    assert all('/llm-from-zero'+row['link'] in links_in_index for row in labs.expected())
    central,refs=labs.archives(site)
    for key,h in packages['downloads'].items():
        path,d=refs['/llm-from-zero/'+key]
        assert d==h==digest(path)
        assert path==root/key
    assert digest(root/'notices/experiment-packages.txt')==digest(ROOT/'docs/public/notices/experiment-packages.txt')
    assert digest(root/notebook)==kernel['workbook']['archive']
    note=qa.page_check.main_body(root/'zh-cn'/(items[keys[210]]['slug']+'.html'))
    assert note.count(b'class="cell-row"')==3 and b'id="last-run"' in note
    assert b'/llm-from-zero/labs/notebook-state/notebook-state.zip' in note
    print(links,nav,len(central),flush=True)
    write(logs/'graph.json',dict(links=links,nav=nav,without_pager=553,lab_ids=204,packages=len(central),
          manifest=record['manifest'],shared=packages['downloads']))


def search(logs):
    site,data=locate(logs)
    stage=site.parent
    for name in ('tool-queues-20261226-titles.mjs','tool-queues-20261226.mjs','lab-directory-20261226.mjs'):
        subprocess.run(['node',HERE/name,stage],cwd=ROOT,check=True)
    outputs=['catalog-title-check.json','rebuilt-search.json','checked-queries.json']
    for name in outputs:
        shutil.copyfile(stage/name,logs/name)
    titles,rebuilt,checked=[read(logs/n) for n in outputs]
    assert not titles['exceptions'] and titles['pages']==rebuilt['pages']==560
    assert titles['manifest']==rebuilt['manifest']==checked['info']['manifest']==data['manifest']
    assert titles['entry']==rebuilt['entry']==checked['info']['index']
    assert checked['queries']==758 and checked['targets']==92 and len(checked['empty'])==3
    assert checked['first']==92 and not checked['changed'],checked['changed'][:2]


def browser(logs,cli):
    site,data=locate(logs)
    program=SELF.with_suffix('.js')
    path=site/'pages'/notebook
    config=dict(kernel=kernel,out=logs.as_posix(),base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',
                zip=dict(bytes=path.stat().st_size,sha=digest(path)))
    assert program.read_text('utf8').count('__CHECK__')==1
    script=logs/'visit.js'
    script.write_text(program.read_text('utf8').replace('__CHECK__',json.dumps(config)),'utf8')
    with http.serve(logs,site/'pages'):
        result=http.cli_run.exercise(str(cli),script)
    assert not result['errors'],result['errors'][:3]
    assert len(result['pictures'])==6 and len(result['visits'])==42 and len(result['dialogs'])==3
    for row in result['pictures']:
        row['sha256']=digest(logs/row['file'])
    write(logs/'browser.json',dict(**result,program=digest(program),manifest=data['manifest']))
    print([(r['width'],r['size'],r['metrics']) for r in result['pictures']],flush=True)


def routes(logs):
    site,data=locate(logs)
    receipt=data['receipt']
    package=site.parent/'package'
    direct=build_opener(ProxyHandler({}))
    with http.serve(logs,site/'pages'):
        out=subprocess.check_output([sys.executable,'-B','-X','utf8','publishing/check_site.py',
              str(package),'--local-port',str(http.PORT)],cwd=ROOT)
        report=json.loads(out)
        assert not report['online'] and report['transport']==receipt['gzip_sha256']
        assert report['checker']==digest(ROOT/'publishing/check_site.py')
        excluded={r['path'] for r in read(site/'manifest.json')['release']}
        seen=[]
        for line in (site/'pages/labs/archive-checksums.txt').read_text('utf8').splitlines():
            h,name=line.split('  ',1)
            if name in excluded:
                continue
            url=report['origin']+'/llm-from-zero/'+quote(name,safe='/')
            with direct.open(url,timeout=50) as response:
                assert response.status==200 and response.geturl()==url
                checksum=sha256()
                total=0
                while block:=response.read(1<<20):
                    total+=len(block)
                    checksum.update(block)
            assert checksum.hexdigest()==h and total==(site/'pages'/name).stat().st_size
            seen.append([name,h,total])
    assert len(seen)==len({r[0] for r in seen})==171
    result=dict(manifest=data['manifest'],status=report,archives=len(seen),bytes=sum(s[2] for s in seen),
                inventory=sha256(json.dumps(sorted(seen)).encode()).hexdigest())
    write(logs/'routes.json',result)
    print(result,flush=True)


def receive(logs,linter):
    site,data=locate(logs)
    assert digest(linter)==build.step.ship.LINTER_SHA
    receipt=data['receipt']
    code="""
import check_local as checks
from pathlib import Path
import sys,json
site,output,lint,scratch=map(Path,sys.argv[1:])
proof=json.loads((output/'receipt.json').read_bytes())
files={k:site/'release'/k for k in checks.consumer.contract()['release']}
files[proof['package']]=output/proof['package']
print(json.dumps(checks.transfer(proof,files,scratch,lint)))
"""
    with TemporaryDirectory(dir=logs,prefix='receive-') as scratch:
        out=subprocess.check_output([sys.executable,'-B','-X','utf8','-c',code,str(site),
            str(site.parent/'package'),str(linter),scratch],cwd=ROOT/'publishing',env=build.prev.clean_env())
        result=json.loads(out)
    assert not Path(scratch).exists() and not result['uploaded']
    assert result['prepared']==receipt and result['read_back']==receipt['tree_deployed']
    assert result['tests']==19 and result['local_http_responses']==30
    assert result['transferred']==receipt['gzip_bytes']+receipt['trees']['release']['bytes']
    write(logs/'transfer.json',result)
    print(result['read_back'],result['transferred'],flush=True)


def finish(logs):
    site,record=locate(logs)
    titles,rebuilt,queries,web,diagram,status,transport=[read(logs/(n+'.json')) for n in [
        'catalog-title-check','rebuilt-search','checked-queries','browser','graph','routes','transfer']]
    receipt=record['receipt']
    assert transport['prepared']==receipt and transport['read_back']==receipt['tree_deployed']
    assert digest(site.parent/'package'/receipt['package'])==receipt['gzip_sha256']
    for row in [titles,rebuilt,queries['info'],diagram,status,web]:
        assert row['manifest']==record['manifest']
    assert status['status']['counts']['search_part']==rebuilt['parts']
    assert not titles['exceptions'] and not queries['changed'] and queries['first']==92
    assert web['program']==digest(SELF.with_suffix('.js')) and not web['errors']
    for row in web['pictures']:
        assert row['sha256']==digest(logs/row['file'])
    for key,info in record['results'].items():
        assert info['log']==digest(logs/(key+'.log'))
    assert kernel['program']==digest(SELF.with_name(SELF.stem+'-kernel.py'))
    assert packages['program']==digest(SELF.with_name(SELF.stem+'-package.py'))
    result=dict(source=record['source'],manifest=record['manifest'],build=record,graph=diagram,browser=web,
        titles=titles,rebuilt=rebuilt,queries=queries,routes=status,transfer=transport,uploaded=False,
        program=digest(SELF),kernel=digest(SELF.with_name(SELF.stem+'-kernel.json')),
        archives=digest(SELF.with_name(SELF.stem+'-package.json')))
    write(logs/'checked.json',result)
    (logs/'checked.json').replace(logs/'verified.json')


def report(logs):
    finished=read(logs/'closed.json')
    result=read(logs/'verified.json')
    assert result['program']==digest(SELF) and finished['report']==digest(logs/'verified.json')
    assert result['source']==finished['source'] and result['manifest']==finished['manifest']
    assert not Path((logs/'root.txt').read_text('utf8')).exists()
    write(SELF.with_suffix('.json'),result)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    paths=[Path(p).resolve(strict=True) for p in sys.argv[2:]]
    {'graph':graph,'browser':browser,'search':search,'routes':routes,'receive':receive,
     'finish':finish,'report':report}[sys.argv[1]](*paths)
