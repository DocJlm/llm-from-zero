"""Check the two-pack checkout, browser and local payload before discarding temporary materials."""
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
producer=import_module('edition-two-packs-20261226-reader')
repo=producer.repo
prior=import_module('repeat-trials-20261226-review')
pilot=prior.pilot
page_check=prior.base
latest=read(HERE/'repeat-trials-20261226.json')
raw_id=latest['source']
flow='labs/111-flow-matching/results/reader-interface-v1/report.json'


def locate(logs):
    stage=Path((logs/'output.txt').read_text('utf8'))
    assert stage==stage.resolve(strict=True) and stage.parent.parent==ROOT/'.references'
    assert stage.parent.name.startswith('edition-proof-')
    root=Path((logs/'source.txt').read_text('utf8'))
    assert root.parent==logs.parent and root.name.startswith('unpack-')
    sub,=stage.glob('pages-*')
    record=read(logs/'build.json')
    assert record['driver']==digest(Path(producer.__file__)) and read(stage/'build.json')==record
    assert record['manifest']==digest(sub/'manifest.json')==digest(logs/'manifest.json')
    assert record['source']==read(logs.parent/'verified.json')['assembly']['tip']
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
    assert proof['site']['pages']==558 and proof['site']['local']==170 and proof['site']['remote']==29
    write(logs/'package.json',dict(**mark,time=t,receipt=proof))
    print('local archive',proof['gzip_bytes'],proof['site'],flush=True)


def prepare(logs):
    authorized_inventories(*locate(logs),logs)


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
    assert len(names)==558
    assert {p.relative_to(old/'pages').with_suffix('').as_posix() for p in (old/'pages/zh-cn').rglob('*.html')}==names-prior.ADDED
    scope=re.compile(rb'(?<= )data-v-[0-9a-f]{8}(?=[ />])')
    newnav=set(latest['changes']['navigation'])
    assert newnav=={'zh-cn/labs/index','zh-cn/models/index','zh-cn/papers/index'}
    original=digest(ROOT/flow)
    replacement=digest(root/flow)
    assert original!=replacement
    count=0
    scopes={}
    diffs=[]
    for name in sorted(names-newnav):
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
    assert digest(root/'docs/.vitepress/theme/data/catalog.json')==latest['title']['catalog']
    assert digest(pages/'labs/archive-checksums.txt')==latest['archives']['checksums']
    assert digest(pages/'notices/experiment-packages.txt')==latest['archives']['notices']
    stored={}
    for row in (pages/'labs/archive-checksums.txt').read_text('utf8').splitlines():
        key,path=row.split('  ',1)
        assert path not in stored
        stored[path]=key
    assert len(stored)==199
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
    graph=prior.walk_site(pages)
    links=prior.check_links(pages,names)
    assert graph==latest['navigation'] and links==latest['links']
    result=dict(**mark,compared=len(names-newnav),catalog_links=nav,source_differences=len(diffs),
                scopes=len(scopes),remapped=sum(a!=b for a,b in scopes.items()),flow_mentions=count,
                raw=original,local=replacement,historical=historic,archives=len(stored),
                catalog=latest['title']['catalog'],navigation=graph,links=links)
    write(logs/'compared.json',result)
    print('compared',result,flush=True)


def search(logs,first):
    root,stage,site,mark=locate(logs)
    assert not (logs/'catalog-title-check.json').exists()
    commands=[['node',str(HERE/'repeat-trials-20261226-titles.mjs'),str(stage)],
              ['node',str(HERE/'compare-rehearsal-search.mjs'),str(first),str(stage),
               str(first/'rehearsal-search.json'),*[q['query'] for q in latest['search']['extra']]]]
    for args in commands:
        subprocess.run(args,cwd=ROOT,env=producer.clean_env(),check=True)
    titles=read(stage/'catalog-title-check.json')
    before=latest['title']
    for k in ['script','catalog','pages','results','totals','exceptions']:
        assert titles[k]==before[k],k
    assert titles['commit']==mark['source'] and titles['manifest']==mark['manifest']
    checks=read(stage/'rehearsal-search.json')
    assert checks['current']['commit']==mark['source'] and checks['current']['manifest']==mark['manifest']
    assert checks['current']['index']==titles['entry']
    for field in ['script','before','queries','targets','changedTargets','unrouted','empty','carried','extra']:
        assert checks[field]==latest['search'][field],field
    # Worktree and concurrency can change the order of serialized terms. Rebuild every shard.
    script=SELF.with_suffix('.mjs')
    for file in ['search-postings.mjs','search-split.mjs']:
        assert digest(root/'docs/.vitepress'/file)==digest(ROOT/'docs/.vitepress'/file)
    subprocess.run(['node',str(script),str(stage)],cwd=ROOT,env=producer.clean_env(),check=True)
    report=read(stage/'rebuilt-search.json')
    assert report['script']==digest(script) and report['manifest']==mark['manifest']
    assert report['entry']==titles['entry'] and report['commit']==mark['source']
    assert report['documents']==checks['current']['documents']==latest['search']['current']['documents']
    assert report['parts']==checks['current']['parts'] and report['pages']==558
    shutil.copyfile(stage/'rebuilt-search.json',logs/'rebuilt-search.json')
    differences=[]
    a={r['i']:r for r in latest['search']['deltas']}
    b={r['i']:r for r in checks['deltas']}
    for i in sorted(a.keys()|b.keys()):
        if a.get(i)!=b.get(i):
            differences.append(dict(i=i,previous=a.get(i),now=b.get(i)))
    write(logs/'search-changes.json',differences)
    assert not differences,len(differences)
    shutil.copyfile(stage/'catalog-title-check.json',logs/'catalog-title-check.json')
    shutil.copyfile(stage/'rehearsal-search.json',logs/'rehearsal-search.json')
    print('queries',checks['queries'],len(checks['carried']),len(checks['extra']),titles['pages'],flush=True)


def browser(logs,cli):
    root,stage,site,mark=locate(logs)
    http=page_check.http
    code=pilot.SELF.with_suffix('.js')
    assert digest(code)==latest['layout']['program']
    assert digest(Path(http.cli_run.__file__))==latest['layout']['runner']
    cfg=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',out=logs.as_posix(),target=pilot.ANCHOR,
             term=latest['search']['extra'][0]['query'],zip=[pilot.PACKAGE['bytes'],pilot.PACKAGE['sha256']],
             reference=read(root/'labs/203-repeat-trials/reference.json')['rows'])
    driver=logs/'trials.js'
    driver.write_text(code.read_text('utf8').replace('__CONFIG__',json.dumps(cfg)),'utf8')
    with http.serve(logs,site/'pages'):
        data=http.cli_run.exercise(str(cli),driver)
        assert not data['errors'] and len(data['results'])==6 and len(data['pages'])==18
        matches=[]
        for x,y in zip(data['results'],latest['layout']['results'],strict=True):
            assert x['width']==y['width'] and x['size']==y['size']
            assert x['steps']==y['steps'] and x['zip']==y['zip']
            assert x['data']==y['data']
            x['sha256']=digest(logs/x['file'])
            matches.append(x['sha256']==y['sha256'])
        assert data['pages']==latest['layout']['pages']
        lib=HERE/'rehearsal-update-20261226.js'
        assert digest(lib)==latest['library']['program']
        cases=[]
        for n,pages in enumerate([[pilot.LAB,pilot.PAPER],[pilot.PAPER,pilot.LAB]]):
            driver=logs/f'library{n}.js'
            block=dict(base=cfg['base'],pages=[prior.BASE+e for e in pages])
            driver.write_text(lib.read_text('utf8').replace('__CONFIG__',json.dumps(block)),'utf8')
            results=http.cli_run.exercise(str(cli),driver)
            assert not results['errors'] and len(results['runs'])==2
            for row,path in zip(results['runs'],block['pages'],strict=True):
                assert row['path']==path and row['removed'] and row['recentRetained']
                assert row['offset']>0 and abs(row['offset']-row['restored'])<=1
                cases.append(row)
    receipt=dict(**mark,tests=digest(code),library_driver=digest(lib),observed=data,cases=cases,same_images=matches)
    write(logs/'browser.json',receipt)
    print('screenshot bytes',matches,'library',len(cases),flush=True)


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
        assert sum(status['counts'][k] for k in ('navigation','resource','course','paper','lab','model'))==558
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
    assert len(saved)==len({p for p,h,b in saved})==170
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
    assert not read(logs/'search-changes.json')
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


def finish(logs):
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
    assert not read(logs/'search-changes.json')
    assert read(logs/'source-reviewed.json')['preflight']['objects']==receipt['git_objects']
    assert digest(logs.parent/'verified.json')==digest(Path(repo.__file__).with_suffix('.json'))
    for slug in sorted(prior.ADDED|prior.EDITED):
        p=site/'pages'/(slug+'.html')
        shutil.copyfile(p,logs/p.name)
        assert digest(p)==digest(logs/p.name)
    result=dict(program=digest(SELF),packs=digest(logs.parent/'verified.json'),build=data,
                baseline=digest(HERE/'repeat-trials-20261226.json'),compared=read(logs/'compared.json'),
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
    assert paths[0].name.startswith('preview-') and paths[0].parent.name.startswith(repo.PREFIX)
    repo.checked(paths[0].parent.parent)
    {'prepare':prepare,'compare':compare,'search':search,'browser':browser,
     'routes':routes,'handoff':handoff,'transfer':transfer,'finish':finish,'report':publish_report}[sys.argv[1]](*paths)
