"""One reader manifest across page, ZIP, search, and browser checks."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from zipfile import ZipFile
import json
import re
import subprocess
import sys
from part17_reader_zip import HERE,ROOT,read,write,digest

SELF=Path(__file__).resolve()
EXTRA=SELF.with_name('reader-seventeen-20261230-search.mjs')
build=import_module('reader-seventeen-20261230-build')
driver=build.driver
earlier=import_module('reader-standalone-20261228-site')
recent=import_module('mistral-five-20261229-site')
prev=read(recent.SELF.with_suffix('.json'))
visual,prior,git=earlier.visual,earlier.prior,earlier.git
BASE=driver.latest['pages']
WIDGETS={901:'length-cost',904:'second-block',906:'hybrid-paths',908:'future-tokens',911:'denoising-steps',
         1002:'chat-labels',1003:'sft-answers',1004:'study opt-objects',1005:'nf4-costs',
         1006:'study preference-weights',1007:'study preference-weights',1008:'study prefix-gradient',
         1009:'study retained-scores',1010:'study retained-scores'}
ROUTES={'05-text-language/sampling':'greedy-rounding',
        '06-transformer/residual-normalization-ffn':'variance-divisor',
        '06-transformer/decoder-block':'count-dropout-calls',
        '14-evaluation-reliability/calibrating-confidence':'calibration-rounding'}
ANCHORS={**dict(zip(recent.TITLES,recent.ANCHORS,strict=True)),**{'course/'+key:[anchor] for key,anchor in ROUTES.items()}}


def locate(work,finished=False):
    repo,update,_=build.checked(work)
    stage,=work.glob('pages-*')
    manifest=stage/'manifest.json'
    actual=read(manifest)
    assert actual['tag']==driver.prev.PREVIEW and not actual['uploaded']
    stamp=read(work/'bundle-ok.json')
    assert stamp['tip']==update['candidate'] and stamp['program']==digest(build.SELF)
    assert digest(work/'bundle.log')==stamp['log'] and not stamp['exit']
    mark=dict(manifest=digest(manifest),source=update['candidate'],private=build.revision.PIN,uploaded=False)
    if finished:
        run=read(work/'build.json')
        assert all(run[key]==val for key,val in mark.items())
        assert run['driver']==digest(build.SELF) and run['tests']>981
        assert run['transport']['prepared']['manifest_sha256']==mark['manifest']
        assert run['transport']['read_back']==run['transport']['prepared']['tree_deployed']
        return repo,run,stage
    return repo,mark,stage


def additions():
    diff=git(ROOT,'diff','--unified=0',build.change.BASE,build.revision.PIN,'--','docs/zh-cn').decode()
    result={}
    for line in diff.splitlines():
        if line.startswith('+++ b/docs/zh-cn/'):
            slug=line.removeprefix('+++ b/docs/zh-cn/').removesuffix('.md')
            assert slug not in result
            result[slug]={}
        heading=re.fullmatch(r'\+#{2,4} (.+?) \{#([-a-z0-9]+)\}',line)
        if heading:
            title,anchor=heading.groups()
            assert anchor not in result[slug]
            result[slug][anchor]=title
    assert len(result)==92 and sum(map(len,result.values()))==45
    return result


def pages(work):
    repo,mark,stage=locate(work)
    output=stage/'pages'
    catalog=repo/earlier.CATALOG
    assert digest(catalog)==digest(ROOT/earlier.CATALOG)==sha256(git(ROOT,'show',build.driver.PIN+':'+earlier.CATALOG)).hexdigest()
    before=git(ROOT,'show',build.change.BASE+':'+earlier.CATALOG)
    assert sha256(before).hexdigest()==BASE['catalog']
    changes=[(x['order'],sorted(k for k in x.keys()|y.keys() if x.get(k)!=y.get(k)))
             for x,y in zip(json.loads(before),read(catalog),strict=True) if x!=y]
    assert changes==[(1609,['sources'])]
    original=json.loads(before)
    signature_before=sha256()
    lessons=read(catalog)
    slugs={'zh-cn/'+r['slug'] for r in lessons}
    assert slugs=={f.relative_to(output).with_suffix('').as_posix() for f in (output/'zh-cn').rglob('*.html')}
    assert len(slugs)==560 and {'zh-cn/'+s for s in ANCHORS}<=slugs
    mains,signature=sha256(),sha256()
    sources,filters=Counter(),Counter()
    new={}
    extra=additions()
    updated={}
    widgets={}
    catalog_sites={r['slug'] for r in lessons if r['kind']=='course' and 1100<r['order']<1800}
    assert set(extra)==catalog_sites
    for old,item in zip(original,lessons,strict=True):
        slug=item['slug']
        assert old['slug']==slug
        if old.get('sources'):
            signature_before.update(json.dumps([slug,[prior.normalized(r) for r in old['sources']]],sort_keys=True).encode())
        path='docs/zh-cn/'+slug+'.md'
        assert digest(repo/path)==digest(ROOT/path),slug
        raw=(output/'zh-cn'/(slug+'.html')).read_bytes()
        assert raw.count(b'<main ')==raw.count(b'</main>')==1 and b'katex-error' not in raw,slug
        main=raw[raw.index(b'<main '):raw.index(b'</main>')+7]
        mains.update(sha256(main).digest())
        if slug in extra:
            for tag in extra[slug]:
                assert main.count(('id="'+tag+'"').encode())==1,(slug,tag)
            updated[slug]=dict(source=digest(repo/path),main=sha256(main).hexdigest(),anchors=extra[slug])
        if item['kind']=='course' and item['order'] in WIDGETS:
            widget=WIDGETS[item['order']]
            assert main.count(('class="'+widget+'"').encode())==1,(slug,widget)
            widgets[slug]=widget
        if slug in ANCHORS:
            for tag in ANCHORS[slug]:
                assert main.count(('id="'+tag+'"').encode())==1,tag
            new[slug]=dict(source=digest(repo/path),main=sha256(main).hexdigest(),anchors=ANCHORS[slug])
        if slug.endswith('/sampling'):
            assert b'greedy-demo' in main and b'sampling-lab' in main
        if slug.endswith('/task-state-and-memory'):
            assert b'id="screen-and-messages"' in main and b'class="message-proof"' in main
        kind=item['kind']
        refs=[prior.normalized(x) for x in item.get('sources',[])]
        if not refs:
            assert kind=='navigation'
            continue
        html=raw.decode()
        start=html.index('<details class="source-list"')
        assert html.count('<details class="source-list"')==1
        out=prior.SourceList()
        out.feed(html[start:html.index('</details>',start)+10])
        out.close()
        assert out.opened==1 and not out.active and out.search==int(len(refs)>8)
        assert refs==out.sources,slug
        if out.search:
            filters[kind]+=1
        sources[kind]+=len(refs)
        signature.update(json.dumps([slug,refs],sort_keys=True).encode())
    assert signature_before.hexdigest()==BASE['signature'] and signature.hexdigest()!=BASE['signature']
    assert sources==prev['site']['sources'] and filters==prev['site']['filters']
    assert len(new)==7 and sum(map(len,ANCHORS.values()))==8
    assert len(widgets)==len(WIDGETS) and Counter(widgets.values())==Counter(WIDGETS.values()) and set(updated)==set(extra)
    panels=visual.entries.audit(output)
    for key,v in panels['categories'].items():
        assert v['authored']==BASE['panels']['categories'][key]['authored']+(9 if key=='course' else 0),key
    nav=prior.pairs.before.ref.qa.walk_site(output)
    assert nav['counts']==BASE['nav']['counts'] and nav['parts']==17 and nav['courses']==180
    links=visual.runner.qa.prior.check_links(output,slugs)
    print('all pages',nav['counts'],links,flush=True)
    chart='labs/archive-checksums.txt'
    changed=read(work/'update.json')['downloads']
    assert digest(output/chart)==digest(repo/'docs/public'/chart)!=BASE['checksums']
    sizes=read(repo/'docs/.vitepress/zip-sizes.json')
    info=read(stage/'manifest.json')
    moved={v['path']:v for v in info['release']}
    assert len(moved)==29 and info['releaseBytes']==BASE['releaseBytes']-28
    assert {p.name for p in (output/'labs/generated-speech').iterdir()}=={'CREDITS.txt'}
    assert not list(stage.rglob('*.flac'))
    lab=prior.pairs.before.ref.lab
    archive={}
    for row in (output/chart).read_text('utf8').splitlines():
        key,path=row.split('  ',1)
        f=output/path
        url=lab.base+'/'+path
        if path in moved:
            entry=moved[path]
            assert not f.exists() and key==entry['sha256']
            f=stage/'release'/entry['name']
            url=entry['url']
            assert f.stat().st_size==entry['bytes']
        assert url not in archive and digest(f)==digest(repo/'docs/public'/path)==key
        with ZipFile(f) as z:
            members=[m for m in z.infolist() if not m.is_dir()]
            assert sizes[key]==dict(download=f.stat().st_size,unpacked=sum(m.file_size for m in members),files=len(members))
            assert z.testzip() is None,path
            if path==prior.voice.voice:
                assert len(members)==118 and not any(m.filename.lower().endswith(('.wav','.flac')) for m in members)
        archive[url]=path
    assert len(archive)==201 and len(list(output.rglob('*.zip')))==172
    seen,uses=set(),Counter()
    for slug in slugs:
        html=(output/(slug+'.html')).read_text('utf8')
        urls=[u for u in lab.urls(html) if u in archive]
        assert len(urls)==html.count('class="zip-space"'),slug
        seen.update(urls)
        uses.update('release' if archive[u] in moved else 'site' for u in urls)
    assert sum(uses.values())==sum(BASE['placements'].values())+25 and seen==archive.keys(),uses
    assert archive[lab.base+'/labs/text-language/text-language.zip']=='labs/text-language/text-language.zip'
    for path,spec in changed.items():
        f=stage/'release'/moved[path]['name'] if path in moved else output/path
        assert digest(f)==spec['sha256'] and f.stat().st_size==spec['download']
    result=dict(**mark,main=mains.hexdigest(),catalog=digest(catalog),pages=len(slugs),sources=sources,filters=filters,
                signature=signature.hexdigest(),panels=panels,links=links,nav=nav,new=new,placements=uses,checksums=digest(output/chart),
                revised=updated,widgets=widgets,
                files=info['files'],siteBytes=info['bytes'],releaseBytes=info['releaseBytes'],zipCRC=len(archive),script=digest(SELF))
    write(work/'pages.json',result)
    print('verified archives',len(archive),uses,flush=True)


def search(work):
    repo,mark,stage=locate(work,True)
    def pinned(file):
        assert git(repo,'show',mark['source']+':'+file.relative_to(ROOT).as_posix())==file.read_bytes()
    for stem in visual.search_stems:
        script=HERE/(stem+'.mjs')
        pinned(script)
        if stem in ('lab-directory-20261226',visual.SELF.stem):
            for name in ('routes-search-cases.json','physical-search-20261214.json',read(HERE/'routes-search-cases.json')['baseline'],
                         'course-finder-20261226.json','reader-lessons-20261228.json','catalog-edition-20261227.json'):
                pinned(HERE/name)
            cwd=ROOT
        else:
            cwd=repo
        target=cwd/script.relative_to(ROOT)
        assert digest(script)==digest(target)
        subprocess.run(['node',target,work],cwd=cwd,check=True)
    for script in [ROOT/'docs/.vitepress/search-reuse.mjs',ROOT/'docs/.vitepress/search-tokenizer.mjs',
                   driver.base.SELF.with_suffix('.json'),recent.SELF.with_suffix('.json'),driver.earlier.driver.SELF.with_suffix('.json'),driver.resume.driver.SELF.with_suffix('.json'),driver.ten.driver.SELF.with_suffix('.json')]:
        pinned(script)
    write(work/'section-plan.json',dict(source=mark['source'],manifest=mark['manifest'],
                                        revised={k:dict(anchors=v) for k,v in additions().items()}))
    subprocess.run(['node',EXTRA,work],cwd=ROOT,check=True)
    titles=read(work/'catalog-title-check.json')
    questions=read(work/'checked-queries.json')
    index=read(work/'rebuilt-search.json')
    exact=read(work/'semantic.json')
    sections=[read(work/(name+'-terms.json')) for name in ('chapter','companion')]
    more=read(work/'visual-terms.json')
    terms=read(work/'update-terms.json')
    assert all(r['manifest']==mark['manifest'] for r in (titles,questions['info'],index,exact,more,terms,*sections))
    assert titles['pages']==index['pages']==560 and not titles['exceptions']
    assert questions['first']==questions['targets']==92 and questions['empty']==driver.old['search']['queries']['empty']
    assert titles['entry']==questions['info']['index']==index['entry']==more['index']==terms['index']
    assert all(r['index']==titles['entry'] for r in sections)
    assert all(row['rank']==1 for group in sections for row in group['rows'])
    assert exact['sections']==index['documents'] and exact['received']['parts']==index['parts']==more['parts']
    assert exact['received']['canonical']==exact['serial']['canonical']==exact['aligned']['canonical']
    assert exact['received']['sha256']==exact['aligned']['sha256']==index['sourceSHA256']
    assert exact['source']==mark['source'] and max(exact['averageDifferences'])<1e-9
    assert more['previous']==97 and len(more['replayed'])==10
    assert len(terms['seen'])==169 and len(terms['fresh'])==45
    assert terms['script']==digest(EXTRA) and all(r['rank']==1 for r in terms['fresh'])
    write(work/'search.json',dict(manifest=mark['manifest'],titles=titles,queries=questions,rebuilt=index,
        semantic=exact,more=more,extra=terms,sections=sections,script=digest(SELF),
        probes={s:digest(HERE/(s+'.mjs')) for s in visual.search_stems}))
    print('verified search',index['pages'],index['documents'],index['parts'],flush=True)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    directory=driver.directory(sys.argv[1])
    for command in sys.argv[2:]:
        {'pages':pages,'search':search}[command](directory)
