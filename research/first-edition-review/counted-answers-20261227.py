"""Check the six edited lessons on real rendered pages and the shipped search index."""
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

SELF=Path(__file__).resolve()
checks=import_module('acoustic-step-20261227')
intro=import_module('answer-mask-20261227')
ORIGINAL='ad67eb2fbf4556eb50a940974fdcfd0a66fa8e3a'
app=SELF.with_suffix('.mjs')
browser=SELF.with_name(SELF.stem+'-browser.js')
pages=['labs/constitutional-feedback','models/claude-constitutional','papers/claude-constitutional',
       'models/hunyuan-t1','models/hunyuan-turbos','models/glm51-glm52']


def graph(work):
    from zipfile import ZipFile
    site,build=checks.locate(work)
    root=site/'pages'
    names={p.relative_to(root).with_suffix('').as_posix() for p in (root/'zh-cn').rglob('*.html')}
    assert len(names)==560
    links=checks.qa.prior.check_links(root,names)
    nav=checks.qa.walk_site(root)
    assert nav['from_first']==553 and nav['adjacent']==179 and nav['parts']==17
    files,refs=checks.lab.archives(site)
    assert len(files)==len(refs)==200
    book=ROOT/intro.ARCHIVE
    evidence=read(Path(intro.__file__).with_suffix('.json'))
    assert digest(book)==evidence['archive']
    assert digest(root/Path(intro.ARCHIVE).relative_to('docs/public'))==digest(book)
    assert intro.check((ROOT/intro.LESSON).read_text('utf8'))==evidence
    with ZipFile(book) as archive:
        assert sha256(archive.read(evidence['member'])).hexdigest()==evidence['code']
    path='docs/.vitepress/theme/data/catalog.json'
    before={p['slug']:p for p in json.loads(intro.read_git(path))}
    now={p['slug']:p for p in read(ROOT/path)}
    assert set(before)==set(now) and len(before)==560
    edits={k:v for k,v in now.items() if before[k]!=v}
    assert set(edits)==set(pages)-{'papers/claude-constitutional'}
    sources={}
    for name in pages:
        r=now[name]
        html=(root/'zh-cn'/(name+'.html')).read_text('utf8')
        assert 'katex-error' not in html and r['id']==before[name]['id']
        old=before[name]['sources']
        urls=[s['url'] for s in r['sources']]
        assert all(s['url'] in urls for s in old)
        sources[name]=[s for s in urls if s not in [r['url'] for r in old]]
        assert all(u in html for u in urls)
        raw=(ROOT/'docs/zh-cn'/(name+'.md')).read_text('utf8')
        for anchor in ('kernel-move','different-stages','who-said-24','platform-dates'):
            if '{#'+anchor+'}' in raw:
                assert html.count('id="'+anchor+'"')==1
    assert sum(map(len,sources.values()))==5
    positions=sum(len(r['sources']) for r in now.values() if r['kind']=='model')
    assert positions==467
    # Reuse the separately recorded HTTP results without making new network calls.
    audit=import_module('model-source-links')
    report=read(HERE/'model-source-links-20261227.json')
    follow=read(HERE/'model-endpoints-20261227.json')
    extra=read(HERE/'revised-links-20261227.json')
    assert extra['catalog']==digest(ROOT/path) and extra['previous']==digest(HERE/'model-endpoints-20261227.json')
    assert follow['sweep']==digest(HERE/'model-source-links-20261227.json')
    for r in follow['retries']:
        entry=report['records'][r['position']]
        assert entry['url']==r['retry']['url']
        report['records'][r['position']]=r['retry']
    report.update(catalog_sha256=extra['catalog'],urls=452,records=report['records']+extra['new'])
    checked=audit.verify_rendered(root,report=report)
    assert checked==extra['rendered']
    result=dict(sourcePositions=checked,manifest=build['manifest'],links=links,nav=nav,archives=len(refs),lessons=pages,
          additions=sources,modelReferences=positions,example=sha256(json.dumps(evidence,sort_keys=True).encode()).hexdigest(),
          numbers=evidence['observed'],catalog=digest(ROOT/path))
    write(work/'areas-graph.json',result)
    print(links,positions,flush=True)


def search(work):
    _,build=checks.locate(work)
    if not (work/'steps-search.json').exists():
        checks.search(work)
    prior=read(work/'steps-search.json')
    assert prior['manifest']==build['manifest']
    subprocess.run(['node',app,work],check=True,cwd=ROOT)
    result=read(work/'area-sections.json')
    assert result['manifest']==build['manifest'] and result['script']==digest(app)
    assert result['index']==prior['titles']['entry'] and result['commit']==build['source']
    assert len(result['rows'])==7 and all(r['rank']==1 for r in result['rows'])


def exercise(work,cli):
    site,build=checks.locate(work)
    http=checks.http
    config=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=work.as_posix())
    script=work/'three.js'
    script.write_text(browser.read_text('utf8').replace('__CONFIG__',json.dumps(config)),'utf8')
    with http.serve(work,site/'pages'):
        result=http.cli_run.exercise(str(cli),script)
    assert not result['errors'],result['errors'][:4]
    assert [r['width'] for r in result['visits']]==[320,390,768,1280]
    assert len(result['pictures'])==4
    evidence=read(Path(intro.__file__).with_suffix('.json'))
    for row in result['visits']:
        assert not row['requests'] and row['branch']
        assert [x['id'] for x in row['lessons']]==['different-stages','who-said-24','platform-dates','kernel-move']
        assert all(row['states'][0]['printed']==v for v in evidence['observed'].values())
    for img in result['pictures']:img['sha256']=digest(work/img['file'])
    result.update(manifest=build['manifest'],script=digest(browser))
    write(work/'area-browser.json',result)
    print([(v['width'],v['states'][0]['overflow']) for v in result['visits']],flush=True)


def finish(work):
    _,build=checks.locate(work)
    result=dict(build=build,program=digest(SELF),uploaded=False)
    for key,name in [('graph','areas-graph'),('search','steps-search'),('newQueries','area-sections'),('browser','area-browser')]:
        part=read(work/(name+'.json'))
        assert part['manifest']==build['manifest']
        result[key]=part
    assert result['browser']['script']==digest(browser) and result['newQueries']['script']==digest(app)
    assert len(result['newQueries']['rows'])==7 and all(r['rank']==1 for r in result['newQueries']['rows'])
    for item in result['browser']['pictures']:
        assert digest(work/item['file'])==item['sha256']
    assert all(digest(work/(k+'.log'))==v['log'] for k,v in build['logs'].items())
    write(work/'areas-ok.json',result)
    (work/'areas-ok.json').replace(work/'verified.json')


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    {'graph':graph,'search':search,'browser':exercise,'finish':finish}[sys.argv[1]](*[Path(v).resolve(strict=True) for v in sys.argv[2:]])
