"""Test the author build with four new sections. Files from upstream are never run."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import json
import sys
import subprocess
from part17_reader_zip import HERE,ROOT,read,write,digest

site=import_module('reader-standalone-20261228-site')
preview=import_module('temporary-pages')
old=read(HERE/'reader-standalone-20261228.json')['pages']
SELF=Path(__file__).resolve()
STAMP=HERE/'mistral-five-20261229.json'
TITLES=['models/mistral-general-models','papers/mistral-general','labs/revision-ledger']
ANCHORS=[['mistral-five-overlap'],['large4-two-kinds'],['positions-versus-values','two-sets']]


def locate(work):
    stage,=work.glob('pages-*')
    build=read(work/'build.json')
    assert work.name.startswith('book-'+build['source'][:9]+'-') and not work.is_relative_to(ROOT)
    assert build['driver']==digest(preview.SELF) and digest(stage/'manifest.json')==build['manifest']
    assert not build['uploaded'] and build['assets']==29 and build['tests']==892 and build['publishing']==28
    assert not read(stage/'manifest.json')['uploaded']
    return build,stage/'pages'


def pages(work):
    build,actual=locate(work)
    catalog=read(ROOT/site.CATALOG)
    names={'zh-cn/'+e['slug'] for e in catalog}
    assert len(names)==560 and names=={p.relative_to(actual).with_suffix('').as_posix() for p in (actual/'zh-cn').rglob('*.html')}
    sources=Counter()
    filters=Counter()
    checks=sha256()
    for entry in catalog:
        slug=entry['slug']
        page=(actual/'zh-cn'/(slug+'.html')).read_text('utf8')
        assert page.count('<main ')==page.count('</main>')==1 and 'katex-error' not in page
        if slug in TITLES:
            for anchor in ANCHORS[TITLES.index(slug)]:
                assert page.count('id="'+anchor+'"')==1
        kind=entry['kind']
        refs=[site.prior.normalized(x) for x in entry.get('sources',[])]
        if not refs:
            assert kind=='navigation'
            continue
        start=page.index('<details class="source-list"')
        assert page.count('<details class="source-list"')==1
        out=site.prior.SourceList()
        out.feed(page[start:page.index('</details>',start)+10])
        out.close()
        assert out.opened==1 and not out.active and out.search==int(len(refs)>8)
        assert refs==out.sources,slug
        if out.search:
            filters[kind]+=1
        sources[kind]+=len(refs)
        checks.update(json.dumps([slug,refs],sort_keys=True).encode())
    assert sources==Counter(old['sources']['placements'])+Counter(model=3,paper=2,lab=1)
    assert filters==Counter(old['sources']['filterPages'])+Counter(model=1)
    panels=site.visual.entries.audit(actual)
    increments={'model':1,'paper':1,'lab':2}
    for key,v in panels['categories'].items():
        assert v['authored']==old['panels']['categories'][key]['authored']+increments.get(key,0),key
    nav=site.prior.pairs.before.ref.qa.walk_site(actual)
    assert nav['counts']==old['nav']['counts']
    links=site.visual.runner.qa.prior.check_links(actual,names)
    assert digest(actual/'labs/archive-checksums.txt')==old['checksums']
    result=dict(nav=nav,panels=panels,links=links,sources=sources,filters=filters,
                signature=checks.hexdigest(),catalog=digest(ROOT/site.CATALOG),manifest=build['manifest'])
    write(work/'lessons-site.json',result)
    print('checked',sources,links,flush=True)


def search(work):
    build,_=locate(work)
    for step in [HERE/(s+'.mjs') for s in site.visual.search_stems[:3]]+[SELF.with_suffix('.mjs')]:
        subprocess.run(['node',str(step),str(work)],check=True,cwd=ROOT)
    titles=read(work/'catalog-title-check.json')
    questions=read(work/'checked-queries.json')
    index=read(work/'rebuilt-search.json')
    terms=read(work/'three-lessons.json')
    assert titles['entry']==index['entry']==terms['entry']==questions['info']['index']
    assert all(x['manifest']==build['manifest'] and x['commit']==build['source'] for x in (titles,questions['info'],index))
    assert titles['pages']==index['pages']==560 and not titles['exceptions']
    assert questions['first']==questions['targets']==92
    assert len(terms['rows'])==10
    assert all(row['rank']==1 for row in terms['rows'])
    write(work/'lessons-search.json',dict(manifest=build['manifest'],index=index,titles=titles,questions=questions,terms=terms))


def browser(work,cli,mode):
    build,actual=locate(work)
    folder=work/'output/playwright'/mode
    folder.mkdir(exist_ok=True,parents=True)
    http=site.http
    script=SELF.with_suffix('.js')
    config=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=folder.as_posix())
    if mode=='sources':
        script=site.prior.sources.JS
        config['probes']=[dict(slug=e['slug'],sources=[site.prior.normalized(x) for x in e['sources']])
                         for e in read(ROOT/site.CATALOG) if e['slug'] in TITLES]
        assert len(config['probes'])==3
    else:
        assert mode=='expert'
        config['rows']=read(STAMP)['overlap']
    program=work/(mode+'.js')
    program.write_text(script.read_text('utf8').replace('__CONFIG__',json.dumps(config,ensure_ascii=False)),encoding='utf8')
    with http.serve(work,actual):
        report=http.cli_run.exercise(str(cli),program)
    assert not report['errors'],report['errors'][:4]
    if mode=='expert':
        cases=report['cases']
        assert len(report['short'])==4 and all(t['from']<5<t['to'] for t in report['short'])
        assert len(cases)==176 and len(report['links'])==16
        assert {(w,px,m,n) for w,px,m,n,*_ in cases}=={
            (w,px,m,n) for w in [320,390,768,1280] for px in [17,22] for m in ['Nano','Flash'] for n in range(11)}
        assert min(row[6] for row in cases if row[1]==22)>max(row[6] for row in cases if row[1]==17)
        shots={k:digest(folder/k) for k in report['screens']}
        assert len(shots)==8
        report['screens']=shots
    else:
        assert len(report['cases'])==6
        for x in report['cases']:
            assert len(x['counts'])==(4 if x['entries']>8 else 0)
    write(work/('lessons-'+mode+'.json'),dict(manifest=build['manifest'],script=digest(script),report=report))
    print(mode,len(report['cases']),flush=True)


def finish(work):
    build,_=locate(work)
    parts={k:read(work/('lessons-'+k+'.json')) for k in ['site','search','expert','sources']}
    assert all(x['manifest']==build['manifest'] for x in parts.values())
    assert parts['expert']['script']==digest(SELF.with_suffix('.js'))
    assert parts['search']['terms']['driver']==digest(SELF.with_suffix('.mjs'))
    assert parts['sources']['script']==digest(site.prior.sources.JS)
    assert parts['site']['catalog']==parts['search']['titles']['catalog']==digest(ROOT/site.CATALOG)
    parts['network']=read(work/'asset-trace.json')
    assert parts['network']['manifest']==build['manifest'] and not parts['network']['uploaded']
    for run in parts['network']['runs']:
        events={e['action']:e for e in run['stages']}
        assert not events['article']['index'] and not events['article']['parts']
        assert events['open']['index']==1 and events['query']['parts']>0 and not events['repeat']['requests']
    assert all(row['rank']==1 for row in parts['search']['terms']['rows'])
    for name,check in parts['expert']['report']['screens'].items():
        assert digest(work/'output/playwright/expert'/name)==check
    preview.confirm(build['source'])
    write(work/'final.json',dict(build=build,**parts,driver=digest(SELF),uploaded=False))
    (work/'final.json').replace(work/'verified.json')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    folder=Path(sys.argv[1]).resolve(strict=True)
    tasks=sys.argv[2:]
    if any(step in ('expert','sources','network') for step in tasks):
        cli=Path(tasks.pop()).resolve(strict=True)
        assert cli.is_file()
    assert tasks
    for step in tasks:
        if step in ('expert','sources'):
            browser(folder,cli,step)
        elif step=='network':
            build,actual=locate(folder)
            import_module('reader-paired-20261228-requests').inspect(folder,cli,(build,actual.parent))
        else:
            {'pages':pages,'search':search,'finish':finish}[step](folder)
