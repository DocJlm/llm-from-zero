"""Check one staged candidate, reading from its real files rather than a previous deployment."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import build_opener, ProxyHandler
from urllib.parse import quote
import json
import re
from collections import Counter
from urllib.parse import urlsplit
from zipfile import ZipFile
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
fragments=import_module('reader-fragment-review')
review,scan=fragments.review,fragments.scan
kernel=read(HERE/'notebook-order-20261226-kernel.json')
packages=read(HERE/'notebook-order-20261226-package.json')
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


def references(logs):
    site,data=locate(logs)
    catalog=read(scan.CAT)
    panels=review.panels(site/'pages',{r['id']:r for r in catalog})
    assert panels['panels']==553
    links=scan.links(site,'pages',catalog)
    previous=read(HERE/'reader-links-evidence.json')
    baseline=Counter((*fragments.update(r['url'],frag),page) for r in previous['records'] for page,frag in r['uses'])
    external=Counter((url,frag,page) for url,items in links.items() if not scan.own(url) for page,frag in items)
    assert baseline.total()==5303
    def occurrences(counter):
        return [[*row,n] for row,n in sorted(counter.items())]
    def summarize(counter):
        return dict(places=counter.total(),urls=len({s[0] for s in counter}),
            hosts=len({urlsplit(s[0]).hostname for s in counter}),
            fragments=sum(n for (_,frag,_),n in counter.items() if frag),
            sha256=sha256(json.dumps(occurrences(counter)).encode()).hexdigest())
    diff=sorted({s[0] for s in external}-{s[0] for s in baseline})
    removed=occurrences(baseline-external)
    added=occurrences(external-baseline)
    first=review.RELEASE
    own={k:items for k,items in links.items() if scan.own(k) and not k.startswith(first)}
    assert all(k==scan.OWN or re.match(r'(blob|tree|edit)/main/',k[len(scan.OWN)+1:]) for k in own)
    edits=[p for k,items in own.items() if '/edit/' in k for p,f in items]
    assert sorted(edits)==sorted(r['id'] for r in catalog if r['slug']!='index')
    assert all(k==scan.OWN+'/edit/main/docs/zh-cn/'+r['slug']+'.md'
               for r in catalog if r['slug']!='index'
               for k,items in own.items() if '/edit/' in k and (r['id'],'') in items)
    own_result=dict(placements=sum(map(len,own.values())),addresses=len(own),
                    actions=Counter(urlsplit(x).path.split('/')[3] if x!=scan.OWN else 'home' for x in own))
    assert data['receipt']['repository']['routes']==len(own)-1
    result=dict(manifest=data['manifest'],prior=digest(HERE/'reader-links-evidence.json'),panels=panels,
                internal=own_result,original=summarize(baseline),current=summarize(external),new=diff,
                added=added,removed=removed)
    write(logs/'references.json',result)
    print(panels,own_result,result['current'],len(added),len(removed),len(diff),flush=True)


def examples(site):
    item=ROOT/'docs/.vitepress/theme/data/training-rates.json'
    samples=read(item)
    archive=read(HERE/'part12-bundle.json')
    path=site/'pages'/archive['archive'].removeprefix('docs/public/')
    assert digest(path)==archive['sha256'] and path.stat().st_size==archive['bytes']
    runs=[]
    pages=[]
    with TemporaryDirectory() as scratch,ZipFile(path) as zipped:
        for i,(slug,script) in enumerate(zip(
              ['training-memory-lifecycle','training-profiling','activation-recompute'],
              ['read_memory.py','read_times.py','read_recompute.py'],strict=True)):
            key=build.LABS+slug+'.md'
            raw=(ROOT/key).read_bytes()
            assert raw==build.git(ROOT,'show',build.PIN+':'+key)
            text=raw.decode('utf8')
            refs=Counter(re.findall(r'https://github.com/DocJlm/llm-from-zero/blob/main/([A-Za-z0-9/_.-]+)',text))
            refs={name:count for name,count in refs.items() if name.endswith(('/observed.json','/report.json','/part12-archives.json'))}
            assert sum(refs.values())==[1,4,1][i],refs
            example='python -X utf8 '+script
            assert example in text
            pages.append(dict(slug=slug,example=example,refs=[dict(file=n,count=c) for n,c in refs.items()]))
            snippets=[s for _,s in re.findall(r'(?ms)^(```|~~~)python\r?\n(.*?)^\1\r?$',text)
                      if 'folder = Path("labs/' in s]
            for j,s in enumerate(snippets):
                filename=script if not j else ['','check_rates.py','check_union.py'][i]
                source=Path(scratch)/filename
                source.write_bytes(s.encode())
                folder=re.search(r'folder = Path\("(.*?)"\)',s)[1]
                item=folder+('/observed.json' if i==0 else '/report.json')
                member,=[k for k in zipped.namelist() if k.endswith('/'+item) or k==item]
                data=zipped.read(member)
                assert sha256(data).hexdigest()==archive['members'][item] and item in refs
                assert data==(ROOT/item).read_bytes()
                p=Path(scratch)/item
                p.parent.mkdir(parents=True,exist_ok=True)
                p.write_bytes(data)
                run=subprocess.run([sys.executable,'-B','-X','utf8',filename],cwd=scratch,capture_output=True,check=True)
                assert not run.stderr
                lines=run.stdout.decode('utf8').splitlines()
                if filename=='read_memory.py':
                    assert lines[3].startswith('1 optimizer_step ') and lines[4].startswith('1 zero_grad ')
                    assert "'gradients': 15488" in lines[3] and "'gradients'" not in lines[4]
                    assert all("'optimizer_moments': 30976" in x for x in lines[3:5])
                elif filename=='read_times.py':
                    assert lines[0].startswith('T4 raw ms: [1.9394, ')
                    assert all(samples['reference'][k]==json.loads(data)['shapes'][k]['samples_ns'] for k in ('T4','T8'))
                elif filename=='read_recompute.py':
                    assert lines[0].startswith('complete True ') and all(x.endswith(' True') for x in lines[-8:])
                elif filename=='check_rates.py':
                    assert lines[-2:]==['T4 346.95 次更新/秒 2775.60 个有效目标/秒','T8 293.76 次更新/秒 4700.13 个有效目标/秒']
                    actual=read(HERE/'part12-archives.json')['checks']['67']['shapes']
                    assert all(samples['replay'][k]==actual[k]['samples_ns'] for k in actual)
                else:
                    assert filename=='check_union.py'
                    assert lines==['ordinary 17224 33096 14528 18568 35792','checkpoint 17224 2856 1728 1128 18352']
                runs.append(dict(file=filename,program=digest(source),report=item,sha256=digest(p),
                                 lines=len(lines),stdout=sha256(run.stdout).hexdigest()))
    assert len(runs)==5 and not Path(scratch).exists()
    return dict(examples=runs,python=sys.version.split()[0],pages=pages,samples=samples,
                archive={k:archive[k] for k in ('bytes','sha256')})


def browser(logs,cli):
    site,data=locate(logs)
    program=SELF.with_suffix('.js')
    config=examples(site)
    config.update(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',out=logs.as_posix())
    script=logs/'visit.js'
    script.write_text(program.read_text('utf8').replace('__CHECK__',json.dumps(config)),'utf8')
    with http.serve(logs,site/'pages'):
        result=http.cli_run.exercise(str(cli),script)
    assert not result['errors'],result['errors'][:3]
    assert len(result['visits'])==9 and len(result['pictures'])==3
    for row in result['pictures']:
        row['sha256']=digest(logs/row['file'])
    write(logs/'browser.json',dict(**result,program=digest(program),manifest=data['manifest'],
          python=config['python'],examples=config['examples']))
    print(len(result['visits']),len(config['examples']),flush=True)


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
    assert result['tests']==22 and result['local_http_responses']==30
    assert result['transferred']==receipt['gzip_bytes']+receipt['trees']['release']['bytes']
    write(logs/'transfer.json',result)
    print(result['read_back'],result['transferred'],flush=True)


STYLE = """/* Keep the focused control and its outline below the fixed navigation.
   On small screens the section bar can occupy another 48 pixels. */
.vp-doc :where(a[href], button, summary, input, select, textarea, [tabindex="0"]):focus-visible {
  scroll-margin-block-start: min(40vh, calc(var(--vp-nav-height, 64px) + 72px));
}
@media (min-width: 960px) {
  .vp-doc :where(a[href], button, summary, input, select, textarea, [tabindex="0"]):focus-visible {
    scroll-margin-block-start: min(40vh, calc(var(--vp-nav-height, 64px) + 24px));
  }
}"""
FOCUS=SELF.with_name(SELF.stem+'-focus.js')


def focus(logs,cli):
    site,data=locate(logs)
    cfg=dict(url=f'http://127.0.0.1:{http.PORT}/llm-from-zero/zh-cn/course/12-training-systems/training-profiling',
             out=logs.as_posix(),styles=['',STYLE])
    p=logs/'near.js'
    p.write_text(FOCUS.read_text('utf8').strip().replace('__CONFIG__',json.dumps(cfg)),'utf8')
    with http.serve(logs,site/'pages'):
        rows=http.cli_run.exercise(str(cli),p)['tested']
    for r in rows:
        r['sha']=digest(logs/r['file'])
    write(logs/'covered.json',rows)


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
    refs=read(logs/'references.json')
    network=read(logs/'network.json')
    assert refs['manifest']==network['manifest']==record['manifest']
    assert network['added_urls']==refs['new']
    assert network['program']==digest(SELF.with_name(SELF.stem+'-network.py'))
    assert network['reader']==digest(Path(scan.__file__))
    assert not network['missing'] and sorted(r["url"] for r in network["observed"])==refs["new"]
    assert all(r['status']==200 for r in network["observed"])
    check=read(logs/'covered.json')
    assert len(check)==8 and {r['width'] for r in check}=={1280,320,390,960}
    for row in check:
        assert row['sha']==digest(logs/row['file']) and row['hit']['focused']
        assert row['hit']['visible']==bool(row['index'])
    template=FOCUS.read_text('utf8').strip()
    script=(logs/'near.js').read_text('utf8')
    left,right=template.split('__CONFIG__')
    assert script.startswith(left) and script.endswith(right)
    assert json.loads(script[len(left):-len(right)])['styles']==['',STYLE]
    comparison=dict(program=digest(FOCUS),style=sha256(STYLE.encode()).hexdigest(),proposed=True,pictures=check)
    result=dict(source=record['source'],manifest=record['manifest'],build=record,graph=diagram,browser=web,
        titles=titles,rebuilt=rebuilt,queries=queries,routes=status,transfer=transport,uploaded=False,
        program=digest(SELF),references=refs,external=network,focus=comparison)
    write(logs/'checked.json',result)
    (logs/'checked.json').replace(logs/'verified.json')


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    paths=[Path(p).resolve(strict=True) for p in sys.argv[2:]]
    {'graph':graph,'browser':browser,'search':search,'routes':routes,'receive':receive,
     'references':references,'focus':focus,'finish':finish}[sys.argv[1]](*paths)
