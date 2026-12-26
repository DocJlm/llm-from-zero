"""Check the eight-commit update, browser and local payload before discarding temporary materials."""
from collections import Counter
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
import json
import os
import re
import shutil
import sys
import subprocess

from part17_reader_zip import ROOT,HERE,read,digest,write

SELF=Path(__file__).resolve()
producer=import_module('tool-queues-20261226-reader')
repo=producer.repo
prior=import_module('repeat-trials-20261226-review')
pilot=prior.pilot
page_check=prior.base
latest=read(HERE/'repeat-trials-20261226.json')
raw_id=latest['source']
previous=read(HERE/'edition-two-packs-20261226-check.json')
flow='labs/111-flow-matching/results/reader-interface-v1/report.json'


LAB='zh-cn/labs/tool-queues'
PAPER='zh-cn/papers/flash-task-time'
KIMI='zh-cn/models/kimi-k3'
DEEP='zh-cn/models/deepseek-shared-history'
COURSE='zh-cn/course/15-applications/agent-control-loop'
CHANGED={KIMI:'flash-teams',DEEP:'flash-files',LAB:'queue-demo',PAPER:'two-clocks',COURSE:'dispatch'}
PACKAGE=read(SELF.with_name(SELF.stem+'-package.json'))
QUERIES=['同一个工位一次只做一件事','十个子助手和两只钟','同名的 48 份文件可以沿用吗','让 Pro 分工','能不能少记一次调用']


def locate(logs):
    stage=Path((logs/'output.txt').read_text('utf8'))
    assert stage==stage.resolve(strict=True) and stage.parent.parent==ROOT/'.references'
    assert stage.parent.name.startswith('queues-proof-')
    root=Path((logs/'source.txt').read_text('utf8'))
    assert root.parent==logs.parent and root.name.startswith('unpack-')
    sub,=stage.glob('pages-*')
    record=read(logs/'build.json')
    assert record['driver']==digest(Path(producer.__file__)) and read(stage/'build.json')==record
    assert record['manifest']==digest(sub/'manifest.json')==digest(logs/'manifest.json')
    tail=read(logs/'tail.json')
    assert tail==record['tail'] and tail['tip']==record['source']
    assert tail['prior']==read(logs.parent/'verified.json')['assembly']['tip']==producer.PRIOR
    assert tail['private_input']==producer.PIN and tail['bundle']==digest(logs/'delta.bundle')
    assert tail['workflow']==read(HERE/'action-versions-20261226.json')['modified']
    assert not record['uploaded'] and not read(sub/'manifest.json')['uploaded']
    assert record['input_digest']==digest(logs/'inputs.json')
    return root,stage,sub,dict(source=record['source'],manifest=record['manifest'])


def authorized_inventories(root,stage,site,mark,logs):
    producer.verify(root,mark['source'])
    pack=stage.parent/'package'
    assert not pack.exists() and shutil.disk_usage(stage).free>560_000_000
    cmd=[sys.executable,'-B','-X','utf8','publishing/prepare.py',str(site),'--source',mark['source'],'--out',str(pack)]
    t=producer.command(root,logs,'prepare',cmd)
    proof=read(pack/'receipt.json')
    assert proof['commit']==mark['source'] and proof['manifest_sha256']==mark['manifest']
    assert proof['rehearsal'] and proof['uploaded'] is False
    assert proof['tag']==producer.PREVIEW and proof['gzip_sha256']==digest(pack/proof['package'])
    assert proof['site']['pages']==560 and proof['site']['local']==171 and proof['site']['remote']==29
    write(logs/'package.json',dict(**mark,time=t,receipt=proof))
    print('local archive',proof['gzip_bytes'],proof['site'],flush=True)


def prepare(logs):
    authorized_inventories(*locate(logs),logs)


def walk_site(folder):
    scope=prior.scope
    items={r['id']:r for r in read(scope.SITE.CATALOG) if r['kind']!='navigation'}
    courses=sorted([k for k,row in items.items() if row['kind']=='course'],key=lambda k:items[k]['order'])
    by_kind=dict(Counter(row['kind'] for row in items.values()))
    assert by_kind==dict(course=180,lab=117,model=103,paper=152,resource=1),by_kind
    assert len({items[c]['part'] for c in courses})==17 and len(items)==553
    links=scope.links_for(folder,items)
    assert all(b in links[a]['pager'] and a in links[b]['pager'] for a,b in zip(courses,courses[1:]))
    channels=['main','prior','related']
    both=scope.walk(courses,links,channels)
    with_pager=scope.walk([courses[0]],links,channels+['pager'])
    assert set(both)==set(with_pager)==set(items)
    assert max(map(len,both.values()))==2
    assert {'lab-repeat-trials','paper-claude56-score-units'}<=set(links['course-comparing-uncertain-scores']['main'])
    assert {'lab-tool-queues','paper-flash-task-time'}<=set(links['course-agent-control-loop']['main'])
    return dict(courses=len(courses),parts=17,from_first=len(with_pager),adjacent=len(courses)-1,
                direct_noncourse=len(both)-len(courses),counts=by_kind,
                sha256=scope.sha256(json.dumps(links,sort_keys=True).encode()).hexdigest())


def compare(logs,first,updated,last):
    root,stage,site,mark=locate(logs)
    old,info=page_check.stage(first)
    assert info['manifest']==latest['changes']['baseline']
    assert digest(updated/'gpt-2.html')==latest['changes']['gpt2']
    assert read(last/'complete.json')['summary']==digest(HERE/'repeat-trials-20261226.json')
    assert read(last/'build.json')['source']==raw_id
    assert digest(last/'manifest.json')==latest['manifest']
    manifest=read(logs/'manifest.json')
    initial=read(last/'manifest.json')
    assert initial['release']==manifest['release'] and initial['releaseBytes']==manifest['releaseBytes']
    a={r['path']:r for r in initial['historicalOnly']}
    b={r['path']:r for r in manifest['historicalOnly']}
    assert len(a)==20 and a.keys()==b.keys()
    historic=[n for n in a if a[n]!=b[n]]
    for name in historic:
        assert digest(ROOT/'docs/public'/name)==a[name]['sha256']
        assert digest(root/'docs/public'/name)==b[name]['sha256']
    pages=site/'pages'
    names={n.relative_to(pages).with_suffix('').as_posix() for n in (pages/'zh-cn').rglob('*.html')}
    assert len(names)==560
    assert {p.relative_to(old/'pages').with_suffix('').as_posix() for p in (old/'pages/zh-cn').rglob('*.html')}==names-prior.ADDED-{LAB,PAPER}
    scope=re.compile(rb'(?<= )data-v-[0-9a-f]{8}(?=[ />])')
    newnav=set(latest['changes']['navigation'])
    assert newnav=={'zh-cn/labs/index','zh-cn/models/index','zh-cn/papers/index'}
    original=digest(ROOT/flow)
    replacement=digest(root/flow)
    assert original!=replacement
    count=0
    scopes={}
    diffs=[]
    for name,anchor in CHANGED.items():
        article=page_check.main_body(pages/(name+'.html'))
        assert f'id="{anchor}"'.encode() in article
        if name not in (LAB,PAPER):
            assert f'id="{anchor}"'.encode() not in page_check.main_body(old/'pages'/(name+'.html'))
    for name in sorted(names-newnav-set(CHANGED)):
        if name in prior.EDITED|prior.ADDED:
            path=last/(name.split('/')[-1]+'.html')
            assert digest(path)==latest['steps'][name]['sha256']
        elif name=='zh-cn/papers/gpt-2':
            path=updated/'gpt-2.html'
        else:
            path=old/'pages'/(name+'.html')
        prev=page_check.main_body(path)
        now=page_check.main_body(pages/(name+'.html'))
        if prev!=now:
            diffs.append(name)
        for x,y in zip(scope.findall(prev),scope.findall(now),strict=True):
            assert scopes.setdefault(x,y)==y
        expected=scope.sub(lambda m:scopes[m.group()],prev)
        if name=='zh-cn/course/16-multimodal/flow-matching':
            count=expected.count(original.encode())
            expected=expected.replace(original.encode(),replacement.encode())
        assert expected==now,name
    assert count==6 and len(set(scopes.values()))==len(scopes)
    catalog_hash=digest(root/'docs/.vitepress/theme/data/catalog.json')
    assert digest(pages/'labs/archive-checksums.txt')==digest(ROOT/'docs/public/labs/archive-checksums.txt')
    assert digest(pages/'notices/experiment-packages.txt')==digest(ROOT/'docs/public/notices/experiment-packages.txt')
    assert '◆ tool-queues.zip' in (pages/'notices/experiment-packages.txt').read_text('utf8')
    stored={}
    for row in (pages/'labs/archive-checksums.txt').read_text('utf8').splitlines():
        key,path=row.split('  ',1)
        assert path not in stored
        stored[path]=key
    assert len(stored)==200 and stored['labs/tool-queues/tool-queues.zip']==PACKAGE['sha256']
    prior_sums=repo.git(ROOT,'show',repo.PIN+':docs/public/labs/archive-checksums.txt').decode().splitlines()
    assert {k:v for k,v in stored.items() if k!='labs/tool-queues/tool-queues.zip'}=={
        row.split('  ',1)[1]:row.split('  ',1)[0] for row in prior_sums}
    sent={f['path']:f['name'] for f in manifest['release']}
    assert len(sent)==29 and sent.keys()<=stored.keys()
    for path,h in stored.items():
        if path in sent:
            assert not (pages/path).exists()
            item=site/'release'/sent[path]
        else:
            item=pages/path
        assert digest(item)==h
    for rel in ['.vitepress/theme/data/catalog.json','.vitepress/search-reuse.mjs','.vitepress/search-tokenizer.mjs']:
        assert digest(root/'docs'/rel)==digest(ROOT/'docs'/rel)
    catalog=read(root/'docs/.vitepress/theme/data/catalog.json')
    nav={}
    from urllib.parse import urlsplit
    for kind in ['lab','model','paper']:
        slug='zh-cn/'+kind+'s/index'
        index=page_check.main_body(pages/(slug+'.html')).decode('utf8')
        found={urlsplit(v).path.removesuffix('.html') for v in re.findall(r'<a\b[^>]*?\bhref="([^"]+)"',index)}
        expected={prior.scope.SITE.BASE+row['link'] for row in catalog if row['kind']==kind}
        assert expected<=found,(kind,len(expected),len(found),sorted(expected-found)[:3])
        nav[slug]=len(expected)
    graph=walk_site(pages)
    links=prior.check_links(pages,names)
    assert graph['direct_noncourse']==373 and links['links']>latest['links']['links']
    result=dict(**mark,compared=len(names-newnav-set(CHANGED)),new_or_updated=sorted(CHANGED),catalog_links=nav,source_differences=len(diffs),
                scopes=len(scopes),remapped=sum(a!=b for a,b in scopes.items()),flow_mentions=count,
                raw=original,local=replacement,historical=historic,archives=len(stored),
                catalog=catalog_hash,navigation=graph,links=links)
    write(logs/'compared.json',result)
    print('compared',result,flush=True)


def search(logs,first):
    root,stage,site,mark=locate(logs)
    for name in ['catalog-title-check.json','rehearsal-search.json','rebuilt-search.json']:
        assert not (logs/name).exists()
    for file in ['search-postings.mjs','search-split.mjs','search-tokenizer.mjs','search-reuse.mjs','theme/data/catalog.json']:
        assert digest(root/'docs/.vitepress'/file)==digest(ROOT/'docs/.vitepress'/file)
    for args in [[SELF.with_name(SELF.stem+'-titles.mjs'),stage],
                 [HERE/'compare-rehearsal-search.mjs',first,stage,first/'rehearsal-search.json',
                  *[q['query'] for q in latest['search']['extra']],*QUERIES],
                 [SELF.with_suffix('.mjs'),stage]]:
        subprocess.run(['node',*args],cwd=ROOT,env=producer.clean_env(),check=True)
    titles=read(stage/'catalog-title-check.json')
    assert titles['pages']==560 and not titles['exceptions']
    assert titles['script']==digest(SELF.with_name(SELF.stem+'-titles.mjs'))
    assert titles['commit']==mark['source'] and titles['manifest']==mark['manifest']
    checks=read(stage/'rehearsal-search.json')
    assert checks['current']['commit']==mark['source'] and checks['current']['manifest']==mark['manifest']
    assert checks['current']['index']==titles['entry']
    for k in ['script','before','queries','targets','unrouted','empty','carried']:
        assert checks[k]==latest['search'][k],k
    assert len(checks['extra'])==10
    assert not checks['changedTargets']
    for seen,now in zip(latest['search']['extra'],checks['extra'][:5],strict=True):
        if seen['query']=='十次作答算几次证据':
            # The new article links to the previous lesson by its title, at rank three.
            extra=prior.BASE+PAPER+'#compare-versions'
            assert now==dict(query=seen['query'],hits=seen['hits']+1,
                             top=seen['top'][:2]+[extra]+seen['top'][2:])
        else:
            assert seen==now
    for item,query,route in zip(checks['extra'][5:],QUERIES,[LAB,PAPER,DEEP,KIMI,COURSE],strict=True):
        assert item['query']==query and item['top'][0]==prior.BASE+route+'#'+CHANGED[route],item
    before={r['i']:r for r in latest['search']['deltas']}
    after={r['i']:r for r in checks['deltas']}
    delta=[]
    for key in sorted(before.keys()|after.keys()):
        old=before.get(key,{})
        new=after.get(key,{})
        if old!=new:
            for k in ['add','drop']:
                for url in set(old.get(k,[]))^set(new.get(k,[])):
                    assert url.split('#')[0] in {prior.BASE+slug for slug in CHANGED},(url,key)
            delta.append(key)
    rebuilt=read(stage/'rebuilt-search.json')
    assert rebuilt['script']==digest(SELF.with_suffix('.mjs')) and rebuilt['manifest']==mark['manifest']
    assert rebuilt['entry']==titles['entry'] and rebuilt['commit']==mark['source']
    assert rebuilt['documents']==checks['current']['documents'] and rebuilt['parts']==checks['current']['parts']
    for name in ['catalog-title-check.json','rehearsal-search.json','rebuilt-search.json']:
        shutil.copyfile(stage/name,logs/name)
    write(logs/'search-changes.json',dict(changed=delta,targets=checks['changedTargets']))
    print('compared',checks['queries'],len(checks['carried']),len(checks['extra']),titles['pages'],
          len(delta),checks['changedTargets'][:6],flush=True)


def browser(logs,cli):
    root,stage,site,mark=locate(logs)
    http=page_check.http
    code=SELF.with_suffix('.js')
    assert digest(Path(http.cli_run.__file__))==latest['layout']['runner']
    cfg=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',out=logs.as_posix(),
             target=prior.BASE+LAB+'#queue-demo',term=QUERIES[0],zip=[PACKAGE['bytes'],PACKAGE['sha256']],
             reference=read(root/'labs/204-tool-queues/reference.json'))
    driver=logs/'queues.js'
    driver.write_text(code.read_text('utf8').replace('__CONFIG__',json.dumps(cfg)),'utf8')
    with http.serve(logs,site/'pages'):
        data=http.cli_run.exercise(str(cli),driver)
        assert not data['errors'] and len(data['results'])==6 and len(data['pages'])==15
        for x in data['results']:
            x['sha256']=digest(logs/x['file'])
        assert sorted((x['width'],x['size']) for x in data['results'])==[
            (w,f) for w in (320,390,1440) for f in (17,22)]
        lib=HERE/'rehearsal-update-20261226.js'
        assert digest(lib)==latest['library']['program']
        cases=[]
        for n,pages in enumerate([[LAB,PAPER],[PAPER,LAB]]):
            driver=logs/f'library{n}.js'
            block=dict(base=cfg['base'],pages=[prior.BASE+e for e in pages])
            driver.write_text(lib.read_text('utf8').replace('__CONFIG__',json.dumps(block)),'utf8')
            results=http.cli_run.exercise(str(cli),driver)
            assert not results['errors'] and len(results['runs'])==2
            for row,path in zip(results['runs'],block['pages'],strict=True):
                assert row['path']==path and row['removed'] and row['recentRetained']
                assert row['offset']>0 and abs(row['offset']-row['restored'])<=1
                cases.append(row)
    receipt=dict(**mark,tests=digest(code),library_driver=digest(lib),observed=data,cases=cases)
    write(logs/'browser.json',receipt)
    print('checked',[(r['width'],r['size'],r['tested']) for r in data['results']],len(cases),flush=True)


def routes(logs):
    from urllib.request import build_opener,ProxyHandler,Request
    from urllib.parse import quote
    root,stage,site,mark=locate(logs)
    assert digest(root/'preview.config.mjs')==digest(ROOT/'preview.config.mjs')
    package=stage.parent/'package'
    proof=read(package/'receipt.json')
    assert proof==read(logs/'package.json')['receipt']
    http=page_check.http
    release={v['path'] for v in read(site/'manifest.json')['release']}
    saved=[]
    direct=build_opener(ProxyHandler({}))
    with http.serve(logs,site/'pages'):
        out=subprocess.check_output([sys.executable,'-B','-X','utf8','publishing/check_site.py',str(package),
                 '--local-port',str(http.PORT)],cwd=root,env=producer.clean_env())
        status=json.loads(out)
        assert status['checker']==digest(root/'publishing/check_site.py') and not status['online']
        assert status['transport']==proof['gzip_sha256'] and status['commit']==mark['source']
        assert sum(status['counts'][k] for k in ('navigation','resource','course','paper','lab','model'))==560
        assert status['counts']['search_part']==read(logs/'rebuilt-search.json')['parts']
        for row in (site/'pages/labs/archive-checksums.txt').read_text('utf8').splitlines():
            expected,path=row.split('  ',1)
            if path in release:
                continue
            url=status['origin']+prior.BASE+quote(path,safe='/')
            request=Request(url,headers={'Accept-Encoding':'identity'})
            with direct.open(request,timeout=60) as response:
                assert response.geturl()==url and response.status==200
                h=sha256()
                size=0
                for block in iter(lambda:response.read(1<<20),b''):
                    h.update(block)
                    size+=len(block)
            assert h.hexdigest()==expected and size==(site/'pages'/path).stat().st_size
            saved.append((path,expected,size))
    assert len(saved)==len({p for p,h,b in saved})==171
    proof=dict(**mark,status=status,archives=len(saved),bytes=sum(b for _,_,b in saved),
               inventory=sha256(json.dumps(sorted(saved),separators=(',',':')).encode()).hexdigest())
    write(logs/'routes.json',proof)
    print(proof,flush=True)


def handoff(logs):
    root,stage,site,mark=locate(logs)
    producer.verify(root,mark['source'])
    package=stage.parent/'package'
    proof=read(package/'receipt.json')
    assert proof==read(logs/'package.json')['receipt']
    assert read(logs/'compared.json')['manifest']==read(logs/'browser.json')['manifest']==mark['manifest']
    assert read(logs/'catalog-title-check.json')['manifest']==mark['manifest']
    assert read(logs/'rehearsal-search.json')['current']['manifest']==mark['manifest']
    assert read(logs/'search-changes.json')['targets']==read(logs/'rehearsal-search.json')['changedTargets']
    assert read(logs/'routes.json')['manifest']==mark['manifest']
    # Reopen the checkout and stage using the exact same validation functions as check_local.inspect.
    # Finish source-side checks before releasing the checkout disk space used by the receiver.
    validate=r"""
from pathlib import Path
import check_local as checks
import sys,json
stage,out=map(Path,sys.argv[1:])
checks.payload.plain(out)
checks.payload.plain(out/'receipt.json')
proof=json.loads((out/'receipt.json').read_bytes())
checks.local_tag(proof)
current,files=checks.inspect_stage(stage,proof['commit'])
for field,val in current.items():
    checks.consumer.need(proof[field]==val,'Changed input '+field)
archive=out/current['package']
checks.payload.plain(archive)
assert archive.stat().st_size==proof['gzip_bytes'] and checks.consumer.digest(archive)==proof['gzip_sha256']
checks.payload.replay(archive,files,proof['tar_bytes'])
print(json.dumps({'objects':current['git_objects'],'files':len(files),'package':proof['gzip_sha256']}))
"""
    output=subprocess.check_output([sys.executable,'-B','-X','utf8','-c',validate,str(site),str(package)],
                                   cwd=root/'publishing',env=producer.clean_env())
    status=json.loads(output)
    assert status['objects']==proof['git_objects'] and status['files']==proof['tree_deployed']['files']
    assert status['package']==proof['gzip_sha256']
    sample=read(logs/'inputs.json')
    receiver=logs/'receiver'
    # Use only published source inputs read from the rehearsal, including the actual workflow.
    paths=[name for name in sample if name.startswith('publishing/')]
    paths.extend(['.github/workflows/pages.yml','scripts/pages-downloads.json','docs/.vitepress/theme/data/catalog.json',
                  'docs/public/labs/archive-checksums.txt','research/first-edition-review/pages-payload.py',
                  'research/first-edition-review/part17_reader_zip.py'])
    assert len(paths)==len(set(paths))==13
    for p in paths:
        src=root/p
        dest=receiver/p
        assert repo.trial.identify('blob',src.read_bytes())==sample[p]
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(src,dest)
        assert digest(src)==digest(dest)
    assert not (logs/'source-reviewed.json').exists()
    # A complete marker is consumed by the owner of the temporary checkout.
    write(logs/'checked-fields.json',dict(**mark,preflight=status,receiver=sorted(paths)))
    (logs/'checked-fields.json').replace(logs/'source-reviewed.json')
    print('preflight',status['files'],len(paths),flush=True)


def transfer(logs,linter):
    root,stage,site,mark=locate(logs)
    assert not root.exists() and read(logs/'source-closed.json')==mark
    handed=read(logs/'source-reviewed.json')
    verified=read(logs/'inputs.json')
    receiver=logs/'receiver'
    assert digest(linter)==repo.step.ship.LINTER_SHA
    for n in handed['receiver']:
        assert repo.trial.identify('blob',(receiver/n).read_bytes())==verified[n]
    package=stage.parent/'package'
    proof=read(package/'receipt.json')
    assert proof==read(logs/'package.json')['receipt']
    assert handed['preflight']['package']==proof['gzip_sha256']
    assert shutil.disk_usage(logs).free>proof['gzip_bytes']+proof['tree_deployed']['bytes']+125_000_000
    receive=r"""
from pathlib import Path
import check_local as checks
import json,sys
site,package,lint,scratch=map(Path,sys.argv[1:])
proof=json.loads((package/'receipt.json').read_bytes())
files={k:site/'release'/k for k in checks.consumer.contract()['release']}
files[proof['package']]=package/proof['package']
result=checks.transfer(proof,files,scratch,lint)
print(json.dumps(result))
"""
    with TemporaryDirectory(dir=logs,prefix='transport-') as scratch:
        assert Path(scratch).resolve().parent==logs
        out=subprocess.check_output([sys.executable,'-B','-X','utf8','-c',receive,
                str(site),str(package),str(linter),scratch],cwd=receiver/'publishing',env=producer.clean_env())
        result=json.loads(out)
    assert not result['uploaded'] and result['prepared']==proof
    assert result['read_back']==proof['tree_deployed']
    assert result['tests']==19 and result['local_http_responses']==30
    assert result['transferred']==proof['gzip_bytes']+proof['trees']['release']['bytes']
    write(logs/'transport.json',result)
    print('returned',result['read_back'],result['transferred'],flush=True)


def course_walk(logs,cli):
    root,stage,site,mark=locate(logs)
    http=page_check.http
    courses=sorted([r for r in read(root/'docs/.vitepress/theme/data/catalog.json')
                    if r['kind']=='course'],key=lambda row:row['order'])
    assert len(courses)==180 and len({r['part'] for r in courses})==17
    origin=f'http://127.0.0.1:{http.PORT}/llm-from-zero/zh-cn/'
    series=['course/',*[r['slug'] for r in courses],'models/']
    items=[dict(slug=r['slug'],order=r['order'],prev=origin+series[i],next=origin+series[i+2])
           for i,r in enumerate(courses)]
    code=SELF.with_name(SELF.stem+'-course.js')
    math={}
    for row in courses:
        body=page_check.main_body(site/'pages/zh-cn'/(row['slug']+'.html'))
        math[row['order']]=[body.count(b'class="katex"'),body.count(b'class="katex-display"')]
    info={}
    with http.serve(logs,site/'pages'):
        for direction,width in [('next',360),('prev',1280)]:
            args=dict(root=origin,items=items,width=width,direction=direction)
            runner=logs/(direction+'.js')
            runner.write_text(code.read_text('utf8').replace('__CONFIG__',json.dumps(args)),'utf8')
            result=http.cli_run.exercise(str(cli),runner)
            trace=logs/(direction+'.json')
            write(trace,result)
            steps=result['steps']
            assert [v['order'] for v in steps]==[r['order'] for r in (items if direction=='next' else items[::-1])]
            assert result['end']==origin+('models/' if direction=='next' else 'course/')
            issues=[r['order'] for r in steps if r['overflow']>1 or r['formulaErrors'] or r['failed'] or r['clipped']
                    or r['reached']!=r['wide'] or [r['math'],r['display']]!=math[r['order']]]
            totals={n:sum(r[n] for r in steps) for n in ['math','display','wide','reached','images','answers']}
            print(direction,totals,issues[:12],result['errors'][:2],flush=True)
            assert not issues and not result['errors']
            info[direction]=dict(width=width,orders=len(steps),visits=len(steps)+1,trace=digest(trace),**totals)
    for field in ['math','display','images','answers']:
        assert info['next'][field]==info['prev'][field],field
    write(logs/'course-walk.json',dict(**mark,program=digest(code),walks=info))


def receive(logs,base):
    assert read(logs/'source-closed.json')['source']==read(logs/'tail.json')['tip']
    tail=read(logs/'tail.json')
    artifact=logs/'delta.bundle'
    assert digest(artifact)==tail['bundle'] and artifact.stat().st_size==tail['bytes']
    tip=tail['tip']
    anchor=repo.ANCHOR
    git=repo.git
    with repo.isolated(base,logs.parent) as (target,previous,full):
        assert git(target,'rev-parse','HEAD').decode().strip()==tail['prior']==previous['tip']
        git(target,'bundle','verify',str(artifact))
        refs=git(target,'bundle','unbundle',str(artifact))
        assert refs.decode().splitlines()==[tip+' '+anchor]
        git(target,'update-ref',anchor,tip,tail['prior'])
        assert not git(target,'remote')
        assert git(target,'for-each-ref','--format=%(refname)').decode().splitlines()==[anchor]
        authorized=repo.reachable(target,tip)
        assert full<authorized and authorized==repo.trial.inventory(target).keys()
        omitted=read(HERE/'sample-boundary-20261226-audio.json')['direct']
        rejected=set(read(base.parent/'omissions.json')['paths'])|set(read(base.parent/'replacements.json'))
        assert len(rejected)==1552 and not rejected&authorized
        raw=repo.step.files(ROOT,producer.PIN)
        changed=repo.step.files(target,tip)
        assert len(changed)==tail['files'] and set(raw)-set(omitted)==changed.keys() and len(omitted)==8
        links={k:v['oid'] for k,v in read(base.parent/'replacements.json').items()}
        author=repo.source.contact()
        original=repo.source.validate(ROOT,producer.PIN,author)
        masked=repo.source.validate(target,tip,repo.source.MASK)
        assert len(original)==len(masked)==1781 and not set(original)&authorized
        assert [[a,b] for a,b in zip(original[-8:],masked[-8:],strict=True)]==tail['pairs']
        count=0
        for name,(mode,h) in changed.items():
            src_mode,raw_id=raw[name]
            assert src_mode==mode
            if name=='HANDOFF.md':
                tools=repo.trial.tree_trial.trial.prior
                buf,n=tools.replace_home(git(ROOT,'cat-file','blob',raw_id),
                    tools.masks(Path(repo.step.history.source.profile())))
                assert n>0 and repo.trial.identify('blob',buf)==h
            else:
                assert h==links.get(raw_id,raw_id),name
            count+=int(raw_id!=h)
        assert count==1333
        checkout=read(logs/'inputs.json')
        assert all(changed[k][1]==v for k,v in checkout.items())
        assert sha256(git(target,'show',tip+':.github/workflows/pages.yml')).hexdigest()==tail['workflow']
        new=sorted(authorized-full)
        got=0
        for oid,kind,data in repo.trial.raw_items(target,new):
            assert repo.trial.identify(kind,data)==oid
            assert not repo.source.matched(data,repo.source.needles(author))
            got+=1
        assert got==len(new)
        info=dict(commit=tip,bundle=tail['bundle'],objects=len(authorized),increment=got,original=len(raw),
                  received=len(changed),different=count,identical=len(changed)-count,omitted=len(omitted),
                  checkout=len(checkout),commits=len(masked),no_alternates=True,remotes=0)
    write(logs/'restored-tail.json',info)
    print(info,flush=True)


def compare_ticks(logs,old):
    assert old.parent==logs.parent and old!=logs and old.name.startswith('queues-')
    assert read(old/'complete.json')['sha256']==digest(old/'summary.json')
    assert read(old/'closed.json')['source']==read(old/'build.json')['source']
    old_report=read(old/'summary.json')
    assert old_report['program']==digest(old/'code'/SELF.name)
    assert old_report['build']['driver']==digest(old/'code'/Path(producer.__file__).name)
    current=read(logs/'build.json')
    assert old_report['build']['tail']['pairs']==current['tail']['pairs'][:6]
    before=read(old/'before-ticks.json')
    after=read(logs/'after-ticks.json')
    for data,folder in [(before,old),(after,logs)]:
        assert data['program']==digest(SELF.with_name(SELF.stem+'-ticks.py'))
        assert data['driver']==digest(SELF.with_name(SELF.stem+'-ticks.js'))
        assert data['manifest']==digest(folder/'manifest.json')
        assert data['source']==read(folder/'build.json')['source']
        for r in data['results']:
            assert r['sha256']==digest(folder/r['file'])
    pairs=[]
    for first,last in zip(before['results'],after['results'],strict=True):
        assert (first['width'],first['size'])==(last['width'],last['size'])
        n=1 if first['width']==1440 and first['size']==17 else 2
        assert first['data']['lines']==[1]*5+[n]
        assert last['data']['lines']==[1]*6
        assert first['data']['crossing']==n-1 and not last['data']['crossing']
        assert not last['data']['clip'] and not last['data']['conflict']
        pairs.append(dict(width=first['width'],size=first['size'],before=n,after=1))
    assert len(pairs)==6
    return dict(before=before,after=after,pairs=pairs,old_summary=digest(old/'summary.json'),
                old_zip=old_report['transport']['prepared']['gzip_sha256'])


def finish(logs,old):
    root,stage,site,mark=locate(logs)
    assert not root.exists() and read(logs/'source-closed.json')==mark
    package=stage.parent/'package'
    transport=read(logs/'transport.json')
    receipt=transport['prepared']
    assert receipt==read(package/'receipt.json')==read(logs/'package.json')['receipt']
    assert digest(package/receipt['package'])==receipt['gzip_sha256']
    assert digest(site/'manifest.json')==receipt['manifest_sha256']==mark['manifest']
    assert receipt['commit']==mark['source'] and receipt['rehearsal'] and not receipt['uploaded']
    assert transport['read_back']==receipt['tree_deployed'] and not transport['uploaded']
    assert transport['files']['pages.yml']==read(HERE/'action-versions-20261226.json')['modified']
    for item in read(logs/'manifest.json')['release']:
        assert digest(site/'release'/item['name'])==item['sha256']
    data=read(logs/'build.json')
    for name,entry in data['runs'].items():
        assert digest(logs/(name+'.log'))==entry['log']
    assert digest(logs/'prepare.log')==read(logs/'package.json')['time']['log']
    observations=read(logs/'browser.json')
    for r in observations['observed']['results']:
        assert digest(logs/r['file'])==r['sha256']
    search=read(logs/'rehearsal-search.json')
    titles=read(logs/'catalog-title-check.json')
    assert titles['manifest']==observations['manifest']==search['current']['manifest']==mark['manifest']
    assert search['current']['index']==titles['entry']
    assert read(logs/'search-changes.json')['targets']==read(logs/'rehearsal-search.json')['changedTargets']
    assert read(logs/'source-reviewed.json')['preflight']['objects']==receipt['git_objects']
    assert digest(logs.parent/'verified.json')==digest(Path(repo.__file__).with_suffix('.json'))
    for slug in sorted(CHANGED):
        p=site/'pages'/(slug+'.html')
        shutil.copyfile(p,logs/p.name)
        assert digest(p)==digest(logs/p.name)
    restored=read(logs/'restored-tail.json')
    assert restored['commit']==mark['source'] and restored['bundle']==data['tail']['bundle']
    tour=read(logs/'course-walk.json')
    assert tour['manifest']==mark['manifest'] and tour['program']==digest(SELF.with_name(SELF.stem+'-course.js'))
    result=dict(tour=tour,ticks=compare_ticks(logs,old),restored=restored,program=digest(SELF),packs=digest(logs.parent/'verified.json'),build=data,
                baseline=digest(HERE/'repeat-trials-20261226.json'),
                changes=read(logs/'search-changes.json'),compared=read(logs/'compared.json'),
                browser=observations,search=search,headings=titles,routes=read(logs/'routes.json'),
                rebuilt=read(logs/'rebuilt-search.json'),package=read(logs/'package.json')['time'],
                source_check=read(logs/'source-reviewed.json'),transport=transport,uploaded=False)
    write(logs/'summary.json',result)
    write(logs/'accepted.json',dict(**mark,sha256=digest(logs/'summary.json')))
    assert not (logs/'complete.json').exists()
    (logs/'accepted.json').replace(logs/'complete.json')
    print('verified',mark,flush=True)


def publish_report(logs):
    closed=read(logs/'closed.json')
    summary=read(logs/'summary.json')
    assert read(logs/'complete.json')==dict(**closed,sha256=digest(logs/'summary.json'))
    assert closed['manifest']==summary['build']['manifest'] and closed['source']==summary['build']['source']
    assert not Path((logs/'output.txt').read_text('utf8')).exists()
    assert not Path((logs/'source.txt').read_text('utf8')).exists()
    assert summary['program']==digest(SELF)
    write(SELF.with_suffix('.json'),summary)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    paths=[Path(s).resolve(strict=True) for s in sys.argv[2:]]
    assert paths[0].name.startswith('queues-') and paths[0].parent.name.startswith(repo.PREFIX)
    repo.checked(paths[0].parent.parent)
    {'prepare':prepare,'compare':compare,'search':search,'browser':browser,
     'routes':routes,'walk':course_walk,'receive':receive,'handoff':handoff,'transfer':transfer,'finish':finish,'report':publish_report}[sys.argv[1]](*paths)
