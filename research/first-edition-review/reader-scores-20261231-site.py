"""Audit the staged reader site and replay the published client against the same manifest."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile
import json
import subprocess
import sys
from part17_reader_zip import HERE,ROOT,read,write,digest

SELF=Path(__file__).resolve()
EXTRA=SELF.with_suffix('.mjs')
build=import_module('reader-scores-20261231-build')
last=import_module('reader-delivery-20261230-site')
old=import_module('reader-integrated-20261230-site')
earlier,prior,git,visual,driver=old.earlier,old.prior,old.git,old.visual,build.driver
additions,catalog_diff=old.additions,old.catalog_diff
BASE=build.change.receipt['pages']
LESSON='course/15-applications/retrieval-answer-evaluation'
WIDGETS={**last.WIDGETS,1510:'paired-hits',606:'position-rows',1112:'study score-counts'}
ANCHORS={**last.ANCHORS,LESSON:['prefix-or-rerun']}
ANCHORS.update({'course/02-computer-python/exceptions-and-debugging':['first-log-setting'],
                'course/02-computer-python/notebooks-and-scripts':['log-in-kernel'],
                'course/05-text-language/next-token-objective':['window-holes'],
                'course/11-reinforcement/evaluating-reasoning-training':['score-counts']})
key='course/06-transformer/decoder-block'
ANCHORS[key]=[*ANCHORS[key],'unused-position-rows']
ORIGINS=['labs/chime-blocks/chime-blocks-origin.txt','labs/study-controls/study-controls-origin.txt']
UPDATES=('batch-perplexity-20261230-search','rag-prefix-20261230-search','signal-sources-20261230-search',
         'position-rows-20261231-search','log-settings-20261231-search','score-counts-20261231-search')


def locate(work,finished=False):
    with patch.object(old,'build',build):
        return old.locate(work,finished)


def pages(work):
    repo,mark,stage=locate(work)
    output=stage/'pages'
    catalog=repo/earlier.CATALOG
    assert digest(catalog)==digest(ROOT/earlier.CATALOG)==sha256(git(ROOT,'show',build.revision.PIN+':'+earlier.CATALOG)).hexdigest()
    before=git(ROOT,'show',build.change.FIRST+':'+earlier.CATALOG)
    assert sha256(before).hexdigest()==BASE['catalog']
    original=json.loads(before)
    assert original==read(catalog)
    changes=[]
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
        if slug=='course/11-reinforcement/evaluating-reasoning-training':
            assert b'63.375%' in main and b'69.53%' in main and '从 50% 到 100%'.encode() in main
        if slug==LESSON:
            assert '只保住 64 题'.encode() in main and '需要新命中 12 题'.encode() in main
        if slug=='resources/index':
            assert '提示音能查到'.encode() in main
            assert all(name.encode() in main for name in ORIGINS)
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
    assert signature_before.hexdigest()==BASE['signature'] and signature.hexdigest()==BASE['signature']
    assert sources==Counter(BASE['sources'])
    assert filters==Counter(BASE['filters'])
    assert sum(sources.values())==2309
    assert len(new)==16 and sum(map(len,ANCHORS.values()))==18
    assert len(widgets)==len(WIDGETS) and Counter(widgets.values())==Counter(WIDGETS.values()) and set(updated)==set(extra)
    panels=visual.entries.audit(output)
    for key,v in panels['categories'].items():
        assert v['authored']==BASE['panels']['categories'][key]['authored']+dict(course=6).get(key,0),key
    nav=prior.pairs.before.ref.qa.walk_site(output)
    assert nav['counts']==BASE['nav']['counts'] and nav['parts']==17 and nav['courses']==180
    links=visual.runner.qa.prior.check_links(output,slugs)
    print('all pages',nav['counts'],links,flush=True)
    chart='labs/archive-checksums.txt'
    changed=build.change.run.edition['update']['downloads']
    previous=git(repo,'show',build.change.START+':docs/public/'+chart)
    assert sha256(previous).hexdigest()==BASE['checksums']
    assert (output/chart).read_bytes()==previous
    assert digest(output/chart)==digest(repo/'docs/public'/chart)==BASE['checksums']
    notice='notices/browser-MIT.txt'
    notes={f:digest(output/f) for f in [notice,'notices/THIRD_PARTY_NOTICES.txt',*ORIGINS]}
    assert all(h==digest(repo/'docs/public'/path) for path,h in notes.items())
    assert notes[notice]==BASE['notice']
    assert notes['notices/THIRD_PARTY_NOTICES.txt']==read(repo/'docs/.vitepress/archived-notices.json')['notice']
    sizes=read(repo/'docs/.vitepress/zip-sizes.json')
    total=sum(row['download'] for row in sizes.values())
    assert len(sizes)==201 and total==882863663,total
    info=read(stage/'manifest.json')
    moved={v['path']:v for v in info['release']}
    assert len(moved)==29 and info['releaseBytes']==BASE['releaseBytes']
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
    assert uses==BASE['placements'] and seen==archive.keys(),uses
    assert archive[lab.base+'/labs/text-language/text-language.zip']=='labs/text-language/text-language.zip'
    for path,spec in changed.items():
        f=stage/'release'/moved[path]['name'] if path in moved else output/path
        assert digest(f)==spec['sha256'] and f.stat().st_size==spec['download']
    result=dict(**mark,main=mains.hexdigest(),catalog=digest(catalog),pages=len(slugs),sources=sources,filters=filters,
                signature=signature.hexdigest(),panels=panels,links=links,nav=nav,new=new,placements=uses,checksums=digest(output/chart),
                credits=notes,revised=updated,widgets=widgets,catalogChanges=changes,notice=digest(output/notice),zipBytes=total,
                files=info['files'],siteBytes=info['bytes'],releaseBytes=info['releaseBytes'],zipCRC=len(archive),script=digest(SELF))
    write(work/'pages.json',result)
    print('verified archives',len(archive),uses,flush=True)


def search(work):
    repo,mark,stage=locate(work,True)
    with patch.object(old,'build',build):
        old.search(work)
    previous=read(work/'search.json')
    assert previous['script']==digest(old.SELF)
    texts=[]
    for stem in UPDATES:
        saved=HERE/(stem+'.json')
        assert saved.read_bytes()==git(repo,'show',mark['source']+':'+saved.relative_to(ROOT).as_posix())
        texts.append(read(saved)['after'])
    assert previous['semantic']['serial']['sha256']==texts[-1]['serial']
    assert previous['semantic']['sections']==texts[-1]['documents']==9910
    subprocess.run(['node',EXTRA,work],cwd=ROOT,check=True)
    latest=read(work/'latest-terms.json')
    assert latest['manifest']==mark['manifest'] and latest['commit']==mark['source']
    assert latest['index']==previous['rebuilt']['entry'] and latest['script']==digest(EXTRA)
    assert len(latest['fresh'])==32 and all(r['rank']==1 for r in latest['fresh'])
    assert latest['fresh'][-5:]==texts[-1]['fresh']
    write(work/'delivery-search.json',dict(**previous,latest=latest,driver=digest(SELF)))


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    directory=build.change.base.reopen(sys.argv[1])[0].parent
    for command in sys.argv[2:]:
        {'pages':pages,'search':search}[command](directory)
