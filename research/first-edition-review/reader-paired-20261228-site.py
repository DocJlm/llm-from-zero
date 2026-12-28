"""Audit the actual generated site, including the new bibliography, exercises and search shards."""
from collections import Counter
from hashlib import sha256
from zipfile import ZipFile
import json
from importlib import import_module
from pathlib import Path
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

SELF=Path(__file__).resolve()
history=import_module('reader-paired-20261228-history')
project,proof,receiver=history.pr,history.proof,history.receiver
p,b,his,trial,git,prev=history.p,history.b,history.his,history.trial,history.git,history.prev
PIN,BASE,START=history.PIN,history.BASE,history.START

builder=import_module('reader-paired-20261228-build')
old=import_module('reader-voice-20261228-reader')
sources=import_module('reader-voice-20261228-sources')
visual,http=old.visual,old.http

SourceList,normalized=sources.SourceList,sources.normalized
pairs,voice,reward=old.pairs,old.voice,old.reward


def locate(work):
    root,evidence=builder.locate(work)
    build=read(work/'build.json')
    site,=work.glob('pages-*')
    assert build['builder']==digest(builder.SELF)
    assert build['private']==PIN and build['source']==evidence['candidate']
    assert not build['uploaded'] and not read(site/'manifest.json')['uploaded']
    assert digest(site/'manifest.json')==build['manifest']
    assert build['tests']==882 and build['publishing']==28 and build['projection']==evidence
    return build,site


def preview(work):
    # The browser can exercise the finished immutable site during the transport check.
    # finish() separately requires the complete build and matches every receipt to it.
    if (work/'build.json').exists():
        return locate(work)
    _,evidence=builder.locate(work)
    for name in ('bundle','tests','publish','records'):
        status=read(work/(name+'-success.json'))
        assert status['commit']==evidence['candidate'] and status['exit']==0
        assert digest(work/(name+'.log'))==status['log']
    site,=work.glob('pages-*')
    manifest=read(site/'manifest.json')
    assert not manifest['uploaded'] and manifest['tag']==prev.PREVIEW
    return dict(manifest=digest(site/'manifest.json')),site


def pages(work):
    build,site = locate(work)
    root,_ = builder.locate(work)
    actual=site/'pages'
    names={p.relative_to(actual).with_suffix('').as_posix() for p in (actual/'zh-cn').rglob('*.html')}
    assert len(names)==560
    assert digest(root/'docs/.vitepress/theme/data/catalog.json')==digest(ROOT/'docs/.vitepress/theme/data/catalog.json')
    for slug in names:
        assert digest(root/'docs'/(slug+'.md'))==digest(ROOT/'docs'/(slug+'.md')),slug
    links = visual.runner.qa.prior.check_links(actual,names)
    panels = visual.entries.audit(actual)
    compare = old.author['voice-page']
    assert panels['categories']['course'] and links['links']>0
    nav = pairs.before.ref.qa.walk_site(actual)
    print('navigation and citations',nav['counts'],links,flush=True)
    assert not list(site.rglob('*.flac'))
    assert {f.name for f in (actual/'labs/generated-speech').iterdir()}=={'CREDITS.txt'}
    proof=build['transport']['prepared']
    assert project.b.stream_digest(work/'package'/proof['package'])==proof['gzip_sha256']
    assert proof['manifest_sha256']==build['manifest']
    assert proof['tree_deployed']==build['transport']['read_back'] and not build['transport']['uploaded']
    assert proof['trees']['pages']['bytes'] < 1_000_000_000
    assert proof['trees']['release']['bytes']==sum(f.stat().st_size for f in (site/'release').iterdir())
    moves={r['path']:r for r in read(site/'manifest.json')['release']}
    assert len(moves)==29 and all(x['bytes']<2*1024**3 for x in moves.values())
    lab=pairs.before.ref.lab
    index=read(root/'docs/.vitepress/zip-sizes.json')
    chart=actual/'labs/archive-checksums.txt'
    assert digest(chart)==digest(root/'docs/public/labs/archive-checksums.txt')
    archives, packages = {}, {}
    for line in chart.read_text('utf8').splitlines():
        key,rel=line.split('  ',1)
        url=lab.base+'/'+rel
        file=actual/rel
        assert rel not in packages
        if rel in moves:
            assert not file.exists() and key==moves[rel]['sha256']
            file=site/'release'/moves[rel]['name']
            url=moves[rel]['url']
        assert url not in archives and digest(file)==digest(root/'docs/public'/rel)==key
        with ZipFile(file) as z:
            members=[row for row in z.infolist() if not row.is_dir()]
            assert index[key]==dict(download=file.stat().st_size,unpacked=sum(m.file_size for m in members),
                                    files=len(members))
            if rel==voice.voice:
                assert len(members)==118 and not any(m.filename.lower().endswith(('.flac','.wav')) for m in members)
        packages[rel]=key
        archives[url]=file
    assert len(packages)==len(archives)==201 and set(moves)<=packages.keys()
    assert packages==compare['packages'] and len(list(actual.rglob('*.zip')))==172
    seen=set()
    placements=Counter()
    moved={r['url'] for r in moves.values()}
    for slug in names:
        text=(actual/(slug+'.html')).read_text('utf8')
        urls=[url for url in lab.urls(text) if url in archives]
        assert len(urls)==text.count('class="zip-space"'),slug
        seen.update(urls)
        placements.update('release' if url in moved else 'site' for url in urls)
    assert seen==set(archives)
    result=dict(source=build['source'],transport=True,headings=len(names),nav=nav,links=links,panels=panels,
                manifest=build['manifest'],archives=len(archives),placements=placements,checksums=digest(chart),
                speech=packages[voice.voice],handout=packages[reward.HANDOUT],panelScope="current reader only")
    write(work/'reader-page.json',result)
    print('all linked archives',result['archives'],placements,flush=True)



def search(work):
    import subprocess
    build,_=locate(work)
    current=read(HERE/"paired-index-20261228.json")
    # The next author commit only stored the prior index and review notes.
    assert current["pin"]=='a86841ee7f820f976c51dfed8dc48578202b291c'
    git(ROOT,'merge-base','--is-ancestor',current['pin'],PIN)
    assert not git(ROOT,'diff','--name-only',current['pin'],PIN,'--','docs','package.json','package-lock.json')
    reader,_=builder.locate(work)
    for stem in visual.search_stems:
        script=HERE/(stem+'.mjs')
        stored=git(reader,'show',build['source']+':'+script.relative_to(ROOT).as_posix())
        assert stored==script.read_bytes()
        if stem in ('lab-directory-20261226',visual.SELF.stem):
            # The two query runners read fixtures outside the sparse checkout.
            for name in ('routes-search-cases.json','physical-search-20261214.json',
                         read(HERE/'routes-search-cases.json')['baseline'],'course-finder-20261226.json',
                         'reader-lessons-20261228.json','catalog-edition-20261227.json'):
                p=HERE/name
                assert p.read_bytes()==git(reader,'show',build['source']+':'+p.relative_to(ROOT).as_posix())
            for filename in ('search-reuse.mjs','search-tokenizer.mjs'):
                p=Path('docs/.vitepress')/filename
                assert digest(reader/p)==digest(ROOT/p)
            cwd=ROOT
        else:
            cwd=reader
        target=cwd/script.relative_to(ROOT)
        assert digest(target)==digest(script)
        subprocess.run(['node',target,work],cwd=cwd,check=True)
    subprocess.run(['node',SELF.with_suffix('.mjs'),work],cwd=ROOT,check=True)
    titles=read(work/'catalog-title-check.json')
    questions=read(work/'checked-queries.json')
    rebuilt=read(work/'rebuilt-search.json')
    exact=read(work/'semantic.json')
    sections=[read(work/(name+'-terms.json')) for name in ('chapter','companion')]
    more=read(work/'visual-terms.json')
    added=read(work/'paired-terms.json')
    assert all(v['manifest']==build['manifest'] for v in [titles,questions['info'],rebuilt,exact,more,*sections,added])
    assert not titles['exceptions'] and titles['pages']==rebuilt['pages']==560
    assert questions['first']==questions['targets']==92 and len(questions['empty'])==3
    assert titles['entry']==rebuilt['entry']==questions['info']['index']==more['index']==added['index']
    assert all(r['index']==titles['entry'] for r in sections)
    assert all(row['rank']==1 for group in sections for row in group['rows'])
    assert exact['received']['canonical']==exact['serial']['canonical']==exact['aligned']['canonical']
    assert rebuilt['sourceSHA256']==exact['aligned']['sha256']==exact['received']['sha256']
    assert exact['source']==build['source']
    assert rebuilt['parts']==exact['received']['parts']==more['parts']
    assert rebuilt['documents']==exact['sections'] and max(exact['averageDifferences'])<1e-9
    assert all(v['rank']>0 for v in added['rows']+more['rows'])
    assert len(added['rows'])==18 and all(v['rank']==1 for v in added['rows'])
    assert exact['serial']['sha256']==current['serial']
    assert exact['sections']==current['sections'] and titles['pages']==current['pages']
    assert exact['serial']['parts']==current['parts']
    assert all(row['rank']==1 for row in more['replayed'])
    result=dict(manifest=build['manifest'],titles=titles,queries=questions,rebuilt=rebuilt,
        semantic=exact,sections=sections,more=more,added=added,
        scripts={s:digest(HERE/(s+'.mjs')) for s in (*visual.search_stems,SELF.stem)})
    write(work/'paired-search.json',result)
    print('titles, parts, sections',titles['pages'],rebuilt['parts'],rebuilt['documents'],flush=True)




def inspect(pages, catalog):
    tally,forms,titles=Counter(),Counter(),Counter()
    seen=set()
    fragments=0
    signature=sha256()
    probes={}
    for item in read(catalog):
        kind=item['kind']
        path=item['slug']
        sources=[normalized(x) for x in item.get('sources',[])]
        if not sources:
            assert kind=='navigation'
            continue
        doc=(pages/'zh-cn'/(path+'.html')).read_text('utf8')
        start=doc.index('<details class="source-list"')
        assert doc.count('<details class="source-list"')==1
        out=SourceList()
        out.feed(doc[start:doc.index('</details>',start)+10])
        out.close()
        assert out.opened==1 and not out.active and out.search==int(len(sources)>8)
        assert len(out.sources)==len(sources)
        for position,(r,s) in enumerate(zip(out.sources,sources,strict=True)):
            assert r==s,(path,position,r,s)
            seen.add(s['url'].split('#',1)[0])
            fragments+=int('#' in s['url'])
        titles[kind]+=1
        tally[kind]+=len(out.sources)
        signature.update(json.dumps([path,out.sources],sort_keys=True).encode())
        if out.search:
            forms[kind]+=1
        if kind not in probes or len(probes[kind]['sources'])<len(sources):
            probes[kind]={'slug':path,'sources':sources}
    assert sum(titles.values())==553 and tally=={'course':988,'model':482,'paper':462,'lab':360,'resource':5}
    assert len(seen)==1509 and fragments==79 and sum(forms.values())==22
    for slug in ['models/glm53','models/hunyuan-hy4','models/meta-muse',
                 'course/15-applications/retrieval-answer-evaluation']:
        item,=[x for x in read(catalog) if x['slug']==slug]
        probes[slug]=dict(slug=slug,sources=[normalized(t) for t in item['sources']])
    return dict(pages=titles,placements=tally,filterPages=forms,urls=len(seen),fragments=fragments,
                sha256=signature.hexdigest(),catalog=digest(catalog)),list({v['slug']:v for v in probes.values()}.values())





def visit(work,cli,subject):
    build,site=preview(work)
    root,_=builder.locate(work)
    target=site/'pages'
    inputs=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/')
    pictures=work/'output/playwright'/subject
    pictures.mkdir(parents=True,exist_ok=True)
    inputs['folder']=pictures.as_posix()
    info={}
    if subject=='library':
        script=HERE/'reader-paired-20261228-landing.js'
    elif subject=='sources':
        catalog=root/'docs/.vitepress/theme/data/catalog.json'
        info,inputs['probes']=inspect(target,catalog)
        script=sources.JS
    elif subject=='chunk':
        script=HERE/'chunk-order-20261228-site.js'
        inputs['rows']=read(root/'research/manifests/rag-chunk-order-20261228.json')['same_settings']
    elif subject=='family':
        script=HERE/'family-december-20261228-site.js'
    else:
        raise ValueError(subject)
    generated=work/(subject+'-exercise.js')
    generated.write_text(script.read_text('utf8').replace('__CONFIG__',json.dumps(inputs,ensure_ascii=False)),'utf8')
    with http.serve(work,target):
        visits=http.cli_run.exercise(str(cli),generated)
    assert not visits['errors'],visits['errors'][:4]
    if subject=='sources':
        assert len(visits['cases'])==len(inputs['probes'])*2
        for item in visits['cases']:
            assert len(item['counts'])==(4 if item['entries']>8 else 0)
    if subject=='family':
        assert len(visits['pages'])==12 and len(visits['counts'])==36 and len(visits['weights'])==16
    if subject=='chunk':
        assert len(visits['pages'])==4 and len(visits['states'])==48
    if subject=='library':
        assert len(visits['controls'])==2
        print(visits['controls'],flush=True)
    screens={k:digest(pictures/k) for k in visits.get('screens',[])}
    save=work/('paired-'+subject+'.json')
    assert not save.exists()
    write(save,dict(manifest=build['manifest'],report=info,visits=visits,script=digest(script),screens=screens))
    print(subject,{k:len(v) for k,v in visits.items()},flush=True)


def lessons(work,cli):
    visual.locate=preview
    visual.reading(work,cli)
    visual.library(work,cli)


def finish(work,cli):
    build,site=locate(work)
    result=dict(build=build,program=digest(SELF),uploaded=False,transfer=read(work/'ranges.json'),
                foundation=read(work/'replayed.json'),prior=digest(HERE/'reader-voice-20261228.json'),
                recipe=digest(HERE/'reader-voice-20261228-recipe.py'))
    for k,stem in [('pages','reader-page'),('search','paired-search'),('study','visual-reading'),
                   ('existing','visual-library'),('sources','paired-sources'),('family','paired-family'),
                   ('chunk','paired-chunk'),('library','paired-library')]:
        check=read(work/(stem+'.json'))
        assert check['manifest']==build['manifest']
        result[k]=check
        for picture,value in check.get('screens',{}).items():
            assert digest(work/'output/playwright'/k/picture)==value
    for k,item in build['actions'].items():
        assert item['exit']==0 and item['log']==digest(work/(k+'.log'))
    assert result['transfer']['tip']==result['search']['semantic']['source']==build['source']
    assert result['transfer']['objects']==build['projection']['objects']==135819
    assert result['pages']['archives']==201 and result['pages']['headings']==560
    assert result['search']['rebuilt']['documents']==9751
    assert sum(result['sources']['report']['placements'].values())==2297
    for entry in result['study']['answers']['pictures']:
        assert digest(work/entry['file'])==entry['sha256']
    assert all(not result[k]['visits']['errors'] for k in ('sources','family','chunk','library'))
    assert not result['study']['answers']['errors'] and not result['existing']['result']['errors']
    history.verify.verify()
    root,_=builder.locate(work)
    prev.verify(root,build['source'])
    assert git(ROOT,'rev-parse','HEAD').decode().strip()==PIN
    write(work/'all-checked.json',result)
    print('all checks tied to',build['source'],flush=True)


if __name__=='__main__':
    action,where,*other=sys.argv[1:]
    directory=history.workdir(where)
    if action=='pages':
        pages(directory)
    elif action=='search':
        search(directory)
    elif action=='finish':
        finish(directory,None)
    elif action=='lessons':
        lessons(directory,Path(other[0]).resolve(strict=True))
    else:
        visit(directory,Path(other[0]).resolve(strict=True),action)
