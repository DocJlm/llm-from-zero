"""Check real rendered locations and reader packages. Pass phase, temporary preview, and CLI for browser."""
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256
from html import unescape
from importlib import import_module
from pathlib import Path
import json
import re
import subprocess
import sys
from zipfile import ZipFile

from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
PIN="122afc846df6d8e718322492eb9b57721ac9e4f7"
lab=import_module('lab-directory-20261226')
survey=import_module('reader-link-review')
qa=lab.qa
http=qa.page_check.http
GIT=read(HERE/'selected-labs-20261226.json')
SIZES=ROOT/'docs/.vitepress/zip-sizes.json'


def locate(work):
    site,=work.glob('pages-*')
    record=read(work/'build.json')
    assert record['source']==PIN and not record['uploaded']
    assert record['driver']==digest(HERE/'temporary-pages.py')
    assert record['manifest']==digest(site/'manifest.json')
    assert record['tests']==750 and record['publishing']==22
    return site,record


def label(n):
    if n<1000:
        return str(n)+' B'
    for unit,div in (('KB',1000),('MB',1000000),('GB',1000000000)):
        value=(Decimal(n)/div).quantize(Decimal('0.1'),rounding=ROUND_HALF_UP)
        if value<1000:
            return str(value).removesuffix('.0')+' '+unit
    raise AssertionError(n)


def archives(work):
    site,record=locate(work)
    sizes=read(SIZES)
    central,refs=lab.archives(site)
    stats={}
    for url,(archive,identity) in refs.items():
        length=archive.stat().st_size
        total=0
        count=0
        with ZipFile(archive) as z:
            assert len(set(z.namelist()))==len(central[url])
            for item in z.infolist():
                if item.is_dir():
                    continue
                current=0
                with z.open(item) as stream:
                    while chunk:=stream.read(1<<20):
                        current+=len(chunk)
                assert current==item.file_size
                total+=current
                count+=1
        x=dict(download=length,unpacked=total,files=count)
        assert sizes[identity]==x
        stats[url]=x
    assert len(stats)==len(sizes)==200
    totals={k:sum(x[k] for x in stats.values()) for k in ('download','unpacked','files')}
    largest={k:max(stats,key=lambda url:stats[url][k]).split('/')[-1] for k in totals}
    print(totals,largest,flush=True)
    write(work/'zip.json',dict(manifest=record['manifest'],measured=len(stats),sizes=digest(SIZES),
        totals=totals,largest=largest,sha256=sha256(json.dumps(stats,sort_keys=True).encode()).hexdigest()))


def graph(work):
    site,record=locate(work)
    root=site/'pages'
    names={p.relative_to(root).with_suffix('').as_posix() for p in (root/'zh-cn').rglob('*.html')}
    assert len(names)==560
    links=qa.prior.check_links(root,names)
    nav=qa.walk_site(root)
    items={p['id']:p for p in lab.catalog}
    assert len(items)==560
    panels=survey.panels(root,items)
    scope=qa.prior.scope
    pages={key:r for key,r in items.items() if r['kind']!='navigation'}
    lessons={r['order']:r['id'] for r in pages.values() if r['kind']=='course'}
    edges=scope.links_for(root,pages)
    assert len(scope.walk([lessons[101]],edges,['main','prior','related']))==553
    ids=qa.page_check.main_body(root/'zh-cn/labs/index.html').decode('utf8')
    assert all('/llm-from-zero'+r['link'] in lab.urls(ids) for r in lab.expected())
    sizes=read(SIZES)
    by_path={path:sizes[h] for h,path in (line.split('  ',1) for line in
        (root/'labs/archive-checksums.txt').read_text('utf8').splitlines())}
    moved={r['path']:r['url'] for r in read(site/'manifest.json')['release']}
    urls={moved.get(k,'/llm-from-zero/'+k):k for k in by_path}
    counts=Counter()
    used=set()
    paths=[]
    for row in lab.catalog:
        name=row['slug']
        raw=(ROOT/'docs/zh-cn'/(name+'.md')).read_text('utf8')
        text=(root/'zh-cn'/(name+'.html')).read_text('utf8')
        expected=Counter(re.findall(r'\]\(/(labs/[^)\s]+\.zip)\)',raw))
        actual=Counter()
        for m in re.finditer(r'<a\b[^>]*?\bhref="([^"]+)"[^>]*>.*?</a>',text,re.S):
            url=unescape(m[1])
            if url not in urls:
                continue
            path=urls[url]
            data=by_path[path]
            a,b,c=(data[k] for k in ('download','unpacked','files'))
            tag=(f'<small class="zip-space" title="下载 {a} 字节，解压后 {c} 个文件合计 {b} 字节">'
                 f'<span>ZIP {label(a)}</span> <span>解压 {label(b)}</span></small>')
            assert text.startswith(tag,m.end()),(name,path,text[m.end():m.end()+146])
            actual[path]+=1
            used.add(path)
            paths.append([name,url,tag])
            counts['release' if path in moved else 'site']+=1
        assert actual==expected,(name,expected-actual,actual-expected)
        assert text.count('class="zip-space"')==actual.total()
        assert 'katex-error' not in text
        if actual: counts['pages']+=1
    assert used==by_path.keys()
    assert sum(counts[k] for k in ('release','site'))==422
    summary=dict(manifest=record['manifest'],links=links,nav=nav,panels=panels,lab_ids=len(lab.expected()),
                 sightings=counts,archives=len(used),locations=sha256(json.dumps(paths,sort_keys=True).encode()).hexdigest())
    print(summary,flush=True)
    write(work/'graph.json',summary)


def search(work):
    site,record=locate(work)
    for script in ('tool-queues-20261226-titles.mjs','tool-queues-20261226.mjs','lab-directory-20261226.mjs'):
        subprocess.run(['node',HERE/script,work],cwd=ROOT,check=True)
    titles,rebuilt,queries=[read(work/(k+'.json')) for k in ('catalog-title-check','rebuilt-search','checked-queries')]
    assert not titles['exceptions'] and titles['pages']==rebuilt['pages']==560
    assert titles['entry']==rebuilt['entry']==queries['info']['index']
    assert queries['first']==queries['targets']==92 and len(queries['empty'])==3
    assert all(v['manifest']==record['manifest'] for v in (titles,rebuilt,queries['info']))
    assert not queries['changed'],queries['changed']
    write(work/'search.json',dict(manifest=record['manifest'],titles=titles,rebuilt=rebuilt,queries=queries))


def browser(work,cli):
    site,record=locate(work)
    program=SELF.with_suffix('.js')
    snippet='02-computer-python/git-and-reading-projects'
    cases=[('course/'+snippet,'first-four-labs.zip'),
           ('resources/','first-four-labs.zip'),
           ('labs/operation-order','operation-order-v1.zip'),
           ('labs/beat-preservation','beat-preservation-workflow-v2.zip'),
           ('course/16-multimodal/latent-image-generation','conditional-ddim.zip')]
    moved={r['path']:r['url'] for r in read(site/'manifest.json')['release']}
    sizes=read(SIZES)
    paths={path:sizes[h] for h,path in (line.split('  ',1) for line in
        (site/'pages/labs/archive-checksums.txt').read_text('utf8').splitlines())}
    checks=[]
    for page,name in cases:
        key,=[k for k in paths if k.endswith('/'+name)]
        item=paths[key]
        a,b,c=(item[k] for k in ('download','unpacked','files'))
        checks.append(dict(page=page,name=name,href=moved.get(key,'/llm-from-zero/'+key),
                           labels=['ZIP '+label(a),'解压 '+label(b)],
                           title=f'下载 {a} 字节，解压后 {c} 个文件合计 {b} 字节'))
    commands=['git '+' '.join(GIT['commands'][0]),'git sparse-checkout set labs/04-practice-audit',
              'git sparse-checkout add labs/01-one-parameter','git sparse-checkout list']
    for r in GIT['exercises'][1:]:
        commands.append('python -B -X utf8 '+' '.join(r['args']))
    params=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/zh-cn/',folder=work.as_posix(),
                checks=checks,commands=commands,samples=GIT['small'])
    js=work/'read.js'
    js.write_text(program.read_text('utf8').replace('__CFG__',json.dumps(params)),'utf8')
    with http.serve(work,site/'pages'):
        result=http.cli_run.exercise(str(cli),js)
    assert len(result['rows'])==20 and len(result['packages'])==len(result['found'])==4
    assert not result['errors'],result['errors'][:3]
    for row in result['pictures']:
        row['sha256']=digest(work/row['file'])
    print(len(result['rows']),result['found'],result['errors'],flush=True)
    write(work/'browser.json',dict(**result,program=digest(program),manifest=record['manifest']))


def finish(work):
    site,record=locate(work)
    result=dict(build=record,program=digest(SELF),uploaded=False,git=digest(HERE/'selected-labs-20261226.json'))
    for name in ('graph','search','browser','zip'):
        row=read(work/(name+'.json'))
        assert row['manifest']==record['manifest']
        result[name]=row
    for name,row in record['logs'].items():
        assert digest(work/(name+'.log'))==row['log']
    assert result['browser']['program']==digest(SELF.with_suffix('.js'))
    for pic in result['browser']['pictures']:
        assert digest(work/pic['file'])==pic['sha256']
    assert result['zip']['measured']==result['graph']['archives']
    assert result['zip']['sizes']==digest(SIZES)
    write(work/'checked.json',result)
    (work/'checked.json').replace(work/'verified.json')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    paths=[Path(x).resolve(strict=True) for x in sys.argv[2:]]
    {'archives':archives,'browser':browser,'graph':graph,'search':search,'finish':finish}[sys.argv[1]](*paths)
