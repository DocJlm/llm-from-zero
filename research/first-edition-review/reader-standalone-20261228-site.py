"""Review real output of the standalone local build. No network publication."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from zipfile import ZipFile
import json
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

driver=import_module('reader-standalone-20261228')
builder=import_module('reader-standalone-20261228-build')
prior=import_module('reader-paired-20261228-site')
visual,http,git=prior.visual,prior.http,driver.git
SELF=Path(__file__).resolve()
EXTRA=HERE/'reader-standalone-20261228-search.mjs'
OLD=read(HERE/'reader-paired-20261228.json')['previous']
CATALOG='docs/.vitepress/theme/data/catalog.json'
TARGETS={
    'memory':'zh-cn/course/15-applications/task-state-and-memory',
    'service':'zh-cn/course/13-inference-deployment/model-service',
}


def locate(work,finished=True):
    repo,proof=builder.receiver(work)
    root,=work.glob('pages-*')
    assert root.parent==work
    manifest=root/'manifest.json'
    current=read(manifest)
    assert not current['uploaded'] and current['tag']==driver.prev.PREVIEW
    if finished:
        build=read(work/'build.json')
        assert build['builder']==digest(builder.SELF) and build['source']==proof['candidate']
        assert build['private']==driver.PIN and not build['uploaded']
        assert build['transport']['read_back']==build['transport']['prepared']['tree_deployed']
        assert build['manifest']==digest(manifest)
    else:
        build=dict(manifest=digest(manifest),source=proof['candidate'],private=driver.PIN,uploaded=False)
    return repo,build,root


def pages(work):
    repo,build,site=locate(work)
    root=site/'pages'
    site_info=read(site/'manifest.json')
    names={p.relative_to(root).with_suffix('').as_posix() for p in (root/'zh-cn').rglob('*.html')}
    assert names=={'zh-cn/'+e['slug'] for e in read(repo/CATALOG)} and len(names)==560
    assert digest(repo/CATALOG)==digest(ROOT/CATALOG)
    mains=sha256()
    for slug in sorted(names):
        assert digest(repo/'docs'/(slug+'.md'))==digest(ROOT/'docs'/(slug+'.md'))
        page=(root/(slug+'.html')).read_bytes()
        assert page.count(b'<main ')==page.count(b'</main>')==1,slug
        main=page[page.index(b'<main '):page.index(b'</main>')+7]
        assert b'katex-error' not in main
        mains.update(sha256(main).digest())
        if slug==TARGETS['memory']:
            assert b'id="screen-and-messages"' in main and b'class="message-proof"' in main
        if slug==TARGETS['service']:
            assert b'127.0.0.1:18000' in main and b'ssh_config.5#GatewayPorts' in main
    links=visual.runner.qa.prior.check_links(root,names)
    nav=prior.pairs.before.ref.qa.walk_site(root)
    panels=visual.entries.audit(root)
    sources,_=prior.inspect(root,repo/CATALOG)
    assert sum(sources['placements'].values())==2297 and sum(sources['pages'].values())==553
    assert sum(r['authored'] for r in panels['categories'].values())==2+sum(
        r['authored'] for r in OLD['pages']['panels']['categories'].values())
    print('navigation, panels, links',nav['counts'],links,flush=True)
    assert not list(site.rglob('*.flac'))
    assert {f.name for f in (root/'labs/generated-speech').iterdir()}=={'CREDITS.txt'}
    assert site_info['releaseBytes']==738928461
    chart='labs/archive-checksums.txt'
    assert digest(root/chart)==digest(repo/'docs/public'/chart)
    sizes=read(repo/'docs/.vitepress/zip-sizes.json')
    archives={}
    packages={}
    release={e['path']:e for e in site_info['release']}
    moved={x['url'] for x in release.values()}
    assert len(moved)==len(release)==29
    lab=prior.pairs.before.ref.lab
    for line in (root/chart).read_text('utf8').splitlines():
        key,rel=line.split('  ',1)
        assert rel not in packages
        file=root/rel
        url=lab.base+'/'+rel
        if rel in release:
            row=release[rel]
            assert not file.exists() and row['sha256']==key
            file=site/'release'/row['name']
            assert file.stat().st_size==row['bytes']
            url=row['url']
        assert url not in archives and digest(file)==digest(repo/'docs/public'/rel)==key
        with ZipFile(file) as z:
            members=[r for r in z.infolist() if not r.is_dir()]
            assert sizes[key]==dict(download=file.stat().st_size,unpacked=sum(f.file_size for f in members),files=len(members))
            if rel==prior.voice.voice:
                assert len(members)==118 and not any(f.filename.lower().endswith(('.flac','.wav')) for f in members)
        packages[rel]=key
        archives[url]=rel
    assert len(packages)==len(archives)==201 and len(list(root.rglob('*.zip')))==172
    before=dict(prior.old.author['voice-page']['packages'])
    updated=read(repo/driver.source.VERSION)
    for row in updated:
        path=row['path']
        assert path in release and before[path]==row['previous'] and packages[path]==row['current']
        before[path]=row['current']
    assert before==packages
    seen=set()
    uses=Counter()
    for slug in names:
        html=(root/(slug+'.html')).read_text('utf8')
        urls=[url for url in lab.urls(html) if url in archives]
        assert len(urls)==html.count('class="zip-space"'),slug
        uses.update('release' if url in moved else 'site' for url in urls)
        seen.update(urls)
    assert seen==archives.keys()
    assert uses==OLD['pages']['placements']
    proof=build['transport']['prepared']
    assert driver.h.b.stream_digest(work/'package'/proof['package'])==proof['gzip_sha256']
    assert proof['manifest_sha256']==build['manifest'] and proof['trees']['pages']['bytes']==site_info['bytes']
    assert proof['trees']['release']['bytes']==site_info['releaseBytes']
    result=dict(manifest=build['manifest'],main=mains.hexdigest(),count=len(names),nav=nav,links=links,
                panels=panels,sources=sources,archives=len(archives),placements=uses,checksums=digest(root/chart),
                siteBytes=site_info['bytes'],files=site_info['files'],releaseBytes=site_info['releaseBytes'])
    write(work/'checked-pages.json',result)
    print('ZIPs',len(archives),uses,flush=True)


def search(work):
    repo,build,site=locate(work)
    def stored(file):
        name=file.relative_to(ROOT).as_posix()
        assert git(repo,'show',build['source']+':'+name)==file.read_bytes(),name
    for stem in visual.search_stems:
        script=HERE/(stem+'.mjs')
        stored(script)
        if stem in ('lab-directory-20261226',visual.SELF.stem):
            for name in ('routes-search-cases.json','physical-search-20261214.json',read(HERE/'routes-search-cases.json')['baseline'],
                         'course-finder-20261226.json','reader-lessons-20261228.json','catalog-edition-20261227.json'):
                stored(HERE/name)
            cwd=ROOT
        else:
            cwd=repo
        target=cwd/script.relative_to(ROOT)
        assert digest(script)==digest(target)
        subprocess.run(['node',target,work],cwd=cwd,check=True)
    for name in ('search-reuse.mjs','search-tokenizer.mjs'):
        stored(ROOT/'docs/.vitepress'/name)
    stored(HERE/'reader-paired-20261228.json')
    subprocess.run(['node',EXTRA,work],cwd=ROOT,check=True)
    titles=read(work/'catalog-title-check.json')
    questions=read(work/'checked-queries.json')
    rebuilt=read(work/'rebuilt-search.json')
    exact=read(work/'semantic.json')
    sections=[read(work/(name+'-terms.json')) for name in ('chapter','companion')]
    more=read(work/'visual-terms.json')
    extra=read(work/'message-terms.json')
    assert all(x['manifest']==build['manifest'] for x in (titles,questions['info'],rebuilt,exact,more,extra,*sections))
    assert not titles['exceptions'] and titles['pages']==rebuilt['pages']==560
    assert questions['first']==questions['targets']==92 and questions['empty']==OLD['search']['queries']['empty']
    assert titles['entry']==questions['info']['index']==rebuilt['entry']==more['index']==extra['index']
    assert all(x['index']==titles['entry'] for x in sections)
    assert all(row['rank']==1 for group in sections for row in group['rows'])
    assert exact['sections']==rebuilt['documents'] and exact['received']['parts']==rebuilt['parts']==more['parts']
    assert exact['received']['canonical']==exact['serial']['canonical']==exact['aligned']['canonical']
    assert exact['received']['sha256']==exact['aligned']['sha256']==rebuilt['sourceSHA256']
    assert exact['source']==build['source'] and max(exact['averageDifferences'])<1e-9
    assert more['previous']==97 and len(more['replayed'])==10
    assert len(extra['seen'])==44 and len(extra['fresh'])==8
    result=dict(manifest=build['manifest'],titles=titles,queries=questions,rebuilt=rebuilt,semantic=exact,more=more,
                extra=extra,sections=sections,scripts={s:digest(HERE/(s+'.mjs')) for s in visual.search_stems})
    write(work/'search-checked.json',result)
    print('titles, parts, sections',titles['pages'],rebuilt['parts'],rebuilt['documents'],flush=True)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    directory=driver.directory(sys.argv[1])
    for task in sys.argv[2:]:
        {'pages':pages,'search':search}[task](directory)
