"""Compare the exact article links, directory filters, previous QA queries and offline behavior."""
from collections import Counter
from html import unescape
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import re
import subprocess
import sys
from part17_reader_zip import HERE,ROOT,read,write,digest

SELF=Path(__file__).resolve()
js=SELF.with_name(SELF.stem+'-browser.js')
driver=import_module('model-branches-20261227')
checks=driver.checks
papers=import_module('paper-directory-20261227')
original=import_module('reading-sources-20261227')
recent=import_module('source-six-20261227')
snapshot=HERE/'branches-edition-20261227.json'
path='docs/.vitepress/theme/data/catalog.json'


def locate(work):
    site,=work.glob('pages-*')
    b=read(work/'build.json')
    assert b['driver']==digest(Path(checks.owner.__file__)) and not b['uploaded']
    assert b['manifest']==digest(site/'manifest.json')
    assert b['tests']==840 and b['publishing']==28 and b['assets']==29
    checks.owner.confirm(b['source'])
    return site,b


def graph(work):
    site,b=locate(work)
    root=site/'pages'
    old=read(snapshot)
    assert old['temporaryRemoved'] and not old['uploaded']
    former=old['paperRoutes']
    assert former['source']==original.PIN and digest(papers.EXTRA)==former['acquired']
    raw=subprocess.check_output(['git','show',original.PIN+':'+path],cwd=ROOT)
    now={r['slug']:r for r in read(ROOT/path)}
    before={r['slug']:r for r in json.loads(raw)}
    assert now.keys()==before.keys() and len(now)==560
    assert all(now[k]==before[k] for k in now if now[k]['kind']!='paper')
    edits={k for k in now if now[k]!=before[k]}
    assert edits=={'papers/'+item for item in ('claude56-score-units','numina-aimo','eliza','flash-task-time')}
    titles=read(papers.MORE)['publisher']
    for k in edits:
        entry=json.loads(json.dumps(now[k]))
        if k=='papers/flash-task-time':
            assert entry['originalTitle']==titles[0]['title']
            assert entry['originalUrl']==titles[0]['url']
            assert entry['sources'][1]['directoryLabel']+' | DeepSeek API Docs'==titles[1]['title']
            assert entry['sources'][1]['url']==titles[1]['url']
            entry['originalTitle']=before[k]['originalTitle']
        tags=[s.pop('directoryLabel') for s in entry['sources'] if 'directoryLabel' in s]
        assert len(tags)==1 and tags[0] and entry==before[k]
    # The older network observations concern URLs. Prove the same order and identities before reusing them.
    with TemporaryDirectory(dir=work) as folder:
        tmp=Path(folder)/'catalog.json'
        tmp.write_bytes(raw)
        saved=original.links.CATALOG
        try:
            original.links.CATALOG=tmp
            baseline,p0=papers.metadata()
            model=recent.verify(root)
        finally:
            original.links.CATALOG=saved
    assert not Path(folder).exists() and all(former[k]==v for k,v in baseline.items())
    p1,citations=original.records()
    assert set(p0)==set(p1) and len(citations)==454
    positions=papers.inspect(root,p1)
    assert positions==former['rendered']
    cards=(root/'zh-cn/papers/index.html').read_text('utf8')
    companions={}
    for line in re.findall(r'<li\b[^>]*>(.*?)</li>',cards,re.S):
        match=re.search(r'<a\b[^>]*?href="/llm-from-zero/zh-cn/(papers/[^"#]+)"',line)
        extras=re.findall(r'<small\b[^>]*class="other-reading"[^>]*>\s*<a\b([^>]*)>(.*?)</a>',line,re.S)
        if not extras:continue
        assert match and match[1] in p1 and len(extras)==1
        slug=match[1]
        attrs,label=extras[0]
        url=unescape(re.search(r'\bhref="([^"]+)"',attrs)[1])
        assert 'target="_blank"' in attrs and 'noopener noreferrer' in attrs
        assert url!=p1[slug]['originalUrl'] and url in {s['url'] for s in p1[slug]['sources']}
        assert slug not in companions
        companions[slug]=dict(url=url,label=unescape(label))
    assert len(companions)==32
    assert {k for k in p1 if p1[k]['originalUrl'] not in {s['url'] for s in p1[k]['sources']}}==set(companions)-{'papers/flash-task-time'}
    assert companions['papers/eliza']['url']==papers.detail.LINK
    assert companions['papers/flash-task-time']['url']==papers.detail.SECOND
    # Cross-check the automatic and manual choices independently from the client-side helper.
    for slug,item in companions.items():
        if slug=='papers/flash-task-time':continue
        kind,options=papers.other_routes(p1[slug],{s['url'] for s in p1[slug]['sources']})
        assert kind!='same_address' and item['url'] in options,(slug,options)
        item['route']=kind
    names={p.relative_to(root).with_suffix('').as_posix() for p in (root/'zh-cn').rglob('*.html')}
    assert len(names)==560
    links=checks.qa.prior.check_links(root,names)
    nav=checks.qa.walk_site(root)
    assert (nav['from_first'],nav['courses'],nav['adjacent'],nav['parts'])==(553,180,179,17)
    files,refs=checks.lab.archives(site)
    assert len(files)==len(refs)==200
    print(links,model,len(companions),Counter(v['label'] for v in companions.values()),flush=True)
    write(work/'directory-checked.json',dict(manifest=b['manifest'],prior=digest(snapshot),driver=digest(SELF),
         links=links,nav=nav,model=model,downloads=len(files),original=positions,companions=companions,
         catalog=digest(ROOT/path),temporaryRemoved=True))


def browser(work,cli):
    site,b=locate(work)
    http=checks.http
    conf=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=work.as_posix())
    launch=work/'directory-check.js'
    launch.write_text(js.read_text('utf8').replace('__CONFIG__',json.dumps(conf)),'utf8')
    with http.serve(work,site/'pages'):
        report=http.cli_run.exercise(str(cli),launch)
    assert not report['errors'],report['errors'][:4]
    assert [r['width'] for r in report['visits']]==[320,390,768,1280]
    for visit in report['visits']:
        assert len(visit['outcomes'])==12 and not visit['requests'] and visit['twoSources']
        assert visit['sizes']['second']==32 and visit['sizes']['links']==184 and not visit['sizes']['bad']
    assert len(report['pictures'])==8
    for pic in report['pictures']:pic['sha256']=digest(work/pic['file'])
    report.update(script=digest(js),manifest=b['manifest'])
    write(work/'directory-browser.json',report)
    print([(v['width'],v['sizes']) for v in report['visits']],flush=True)


def search(work):
    driver.locate=driver.prior.locate=checks.locate=locate
    driver.search(work)
    _,b=locate(work)
    program=SELF.with_suffix('.mjs')
    subprocess.run(['node',program,work],check=True,cwd=ROOT)
    result=read(work/'companion-terms.json')
    assert result['script']==digest(program) and result['manifest']==b['manifest']
    assert result['commit']==b['source'] and result['index']==read(work/'steps-search.json')['titles']['entry']


def finish(work):
    _,b=locate(work)
    report=dict(build=b,program=digest(SELF),uploaded=False)
    for key,stem in [('graph','directory-checked'),('browser','directory-browser'),('search','steps-search'),
                     ('previous','area-sections'),('voice','voice-sections'),('models','revisions-model'),
                     ('reading','companion-terms')]:
        r=read(work/(stem+'.json'))
        assert r['manifest']==b['manifest']
        report[key]=r
    assert report['graph']['driver']==digest(SELF) and report['browser']['script']==digest(js)
    assert report['reading']['script']==digest(SELF.with_suffix('.mjs'))
    assert all(digest(work/r['file'])==r['sha256'] for r in report['browser']['pictures'])
    assert all(digest(work/(k+'.log'))==v['log'] for k,v in b['logs'].items())
    write(work/'directory-done.json',report)
    (work/'directory-done.json').replace(work/'verified.json')


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    {'graph':graph,'search':search,'browser':browser,'finish':finish}[sys.argv[1]](*[Path(v).resolve(strict=True) for v in sys.argv[2:]])
