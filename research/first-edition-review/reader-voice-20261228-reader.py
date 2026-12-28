"""Verify the staged independent reader, its offline checkout, and content served over loopback."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import sys
from part17_reader_zip import HERE,ROOT,digest,read,write

SELF = Path(__file__).resolve()
NAME = 'reader-voice-20261228'
receiver = import_module(NAME+'-copy')
builder = import_module(NAME+'-build')
project, git, b = receiver.project,receiver.git,receiver.b
pairs = import_module('reader-pairs-20261228-reader')
voice = import_module('voice-site-20261228')
reward = import_module('reward-site-20261228')
visual, http = pairs.visual,pairs.http
author = read(HERE/'voice-site-20261228.json')['checks']


def locate(work):
    root,header = receiver.locate(work)
    build = read(work/'build.json')
    site, = work.glob('pages-*')
    assert build['driver']==digest(Path(project.__file__)) and build['builder']==digest(builder.SELF)
    assert build['private']==project.PIN==header['private'] and build['projection']['base']==project.START
    assert build['source']==git(root,'rev-parse','HEAD').decode().strip()==build['projection']['source']
    assert not build['uploaded'] and not read(site/'manifest.json')['uploaded']
    assert digest(site/'manifest.json')==build['manifest']
    assert build['tests']==872 and build['publishing']==28 and build['projection']['independent']
    return build,site


def pages(work):
    build,site = locate(work)
    root,_ = receiver.locate(work)
    actual=site/'pages'
    names={p.relative_to(actual).with_suffix('').as_posix() for p in (actual/'zh-cn').rglob('*.html')}
    assert len(names)==560
    assert digest(root/'docs/.vitepress/theme/data/catalog.json')==digest(ROOT/'docs/.vitepress/theme/data/catalog.json')
    for slug in names:
        assert digest(root/'docs'/(slug+'.md'))==digest(ROOT/'docs'/(slug+'.md')),slug
    links = visual.runner.qa.prior.check_links(actual,names)
    panels = visual.entries.audit(actual)
    compare = author['voice-page']
    assert links==compare['links']
    # The six Lab111 panels show the digest of a path-sanitized receipt.
    # Compare the two real builds field by field; do not normalize arbitrary hashes.
    reference=read(work/'compared.json')
    assert reference['released'] and reference['program']==digest(HERE/(NAME+'-panels.py'))
    assert reference['source']==voice.PIN and reference['manifest']==build['manifest']
    assert reference['sample']==digest(work/'panel-compare.json')
    assert reference['reader']==panels['content_sha256']
    assert reference['author']==reference['expected']==compare['panels']['content_sha256']
    assert dict(panels,content_sha256=reference['author'])==compare['panels']
    field='docs/.vitepress/theme/data/flow-examples.json'
    a=read(ROOT/field)['sources'][1]
    r=read(root/field)['sources'][1]
    assert a['path']==r['path']=='labs/111-flow-matching/results/reader-interface-v1/report.json'
    raw=git(ROOT,'show',voice.PIN+':'+a['path'])
    masked=git(root,'show',build['source']+':'+r['path'])
    assert len(raw)==len(masked)==a['bytes']==r['bytes']
    assert sha256(raw).hexdigest()==a['sha256'] and sha256(masked).hexdigest()==r['sha256']
    mask=project.p.tools.masks(Path(project.his.source.profile()))
    assert project.p.tools.compare(raw,masked,mask,{})==7
    diff=read(work/'panel-compare.json')
    assert len(diff)==reference['count']==6
    for pair in diff:
        assert pair['page']=='course/16-multimodal/flow-matching'
        before,after=pair['author'],pair['reader']
        assert before['body'].count(a['sha256'])==after['body'].count(r['sha256'])==1
        assert dict(before,body=before['body'].replace(a['sha256'],r['sha256']))==after
    assert len({pair['index'] for pair in diff})==6
    reference.update(indices=[pair['index'] for pair in diff],path=a['path'],masked=7,
                     authorSHA256=a['sha256'],readerSHA256=r['sha256'])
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
                speech=packages[voice.voice],handout=packages[reward.HANDOUT],panelComparison=reference)
    write(work/'reader-page.json',result)
    print('all linked archives',result['archives'],placements,flush=True)


def search(work):
    import subprocess
    build,_=locate(work)
    reader,_=receiver.locate(work)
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
                assert p.read_bytes()==project.git(reader,'show',build['source']+':'+p.relative_to(ROOT).as_posix())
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
    assert len(added['rows'])==10 and all(v['rank']==1 for v in added['rows'][5:9])
    assert exact['received']['canonical']==author['visual-search']['semantic']['received']['canonical']
    assert exact['sections']==author['visual-search']['rebuilt']['documents']
    result=dict(manifest=build['manifest'],titles=titles,queries=questions,rebuilt=rebuilt,
        semantic=exact,sections=sections,more=more,added=added,
        scripts={s:digest(HERE/(s+'.mjs')) for s in (*visual.search_stems,NAME+'-reader')})
    write(work/'paired-search.json',result)
    print('titles, parts, sections',titles['pages'],rebuilt['parts'],rebuilt['documents'],flush=True)



def browser(work, cli, step):
    build,site=locate(work)
    root,_=receiver.locate(work)
    # Reuse the lesson interactions, with the server and all displayed files tied to the new build.
    if step=='voice':
        voice.locate=locate
        for name in ('lesson.json','trials.json','roundtrip.json'):
            assert digest(voice.records/name)==digest(root/voice.records.relative_to(ROOT)/name)
        voice.browser(work,cli)
    elif step=='sampling':
        reward.locate=locate
        reward.browser(work,cli)
    elif step=='study':
        visual.locate=locate
        visual.reading(work,cli)
        visual.library(work,cli)
    elif step=='tables':
        js=HERE/(NAME+'-table.js')
        config=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',terms=reward.terms,folder=work.as_posix())
        script=work/'tables.js'
        script.write_text(js.read_text('utf8').replace('__CONFIG__',json.dumps(config)),'utf8')
        with http.serve(work,site/'pages'):
            result=http.cli_run.exercise(str(cli),script)
        assert not result['errors'] and len(result['checks'])==24
        for row in result['checks']:
            if 'file' in row:row['sha256']=digest(work/row['file'])
            if 'equation' in row:row['equationSHA256']=digest(work/row['equation'])
        write(work/'tables.json',dict(manifest=build['manifest'],driver=digest(js),**result))
    elif step=='controls':
        assert pairs.new['program']==digest(pairs.lesson.SELF)
        with TemporaryDirectory(dir=work,prefix='exercises-') as tmp:
            expected=pairs.predictions(Path(tmp),site,root)
        assert not Path(tmp).exists()
        options=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=work.as_posix(),expected=expected)
        script=work/'six-pages.js'
        script.write_text(pairs.js.read_text('utf8').replace('__CONFIG__',json.dumps(options)),'utf8')
        with http.serve(work,site/'pages'):
            result=http.cli_run.exercise(str(cli),script)
        assert not result['errors'],result['errors'][:3]
        assert result['labCases']==610 and result['pairings']==2649 and len(result['shapes'])==14
        assert len(result['screens'])==6 and result['widths']==[320,1280]
        result.update(program=digest(pairs.js),archiveTest=digest(pairs.lesson.SELF),manifest=build['manifest'],
                      expected=sha256(json.dumps(expected).encode()).hexdigest(),
                      images={n:digest(work/n) for n in result['screens']})
        write(work/'paired-browser.json',result)
    else:
        raise ValueError(step)
    print(step,'passed',flush=True)


def finish(work):
    build,site=locate(work)
    root,_=receiver.locate(work)
    result=dict(build=build,script=digest(SELF),uploaded=False)
    for key,stem in [('pages','reader-page'),('search','paired-search'),('browser','paired-browser'),
                     ('voice','voice-browser'),('sampling','reward-browser'),('study','visual-reading'),
                     ('library','visual-library'),('sources','source-list'),('tables','tables')]:
        item=read(work/(stem+'.json'))
        assert item['manifest']==build['manifest']
        result[key]=item
    assert result['sources']['driver']==digest(HERE/(NAME+'-sources.py'))
    assert result['sources']['script']==digest(HERE/(NAME+'-sources.js'))
    assert sum(result['sources']['report']['placements'].values())==2285
    assert len(result['sources']['visits']['cases'])==10 and not result['sources']['visits']['errors']
    assert result['voice']['driver']==digest(voice.SELF.with_suffix('.js'))
    assert result['sampling']['script']==digest(reward.JS)
    assert result['browser']['program']==digest(pairs.js)
    assert result['tables']['driver']==digest(HERE/(NAME+'-table.js'))
    for v in result['tables']['checks']:
        if 'file' in v: assert digest(work/v['file'])==v['sha256']
        if 'equation' in v: assert digest(work/v['equation'])==v['equationSHA256']
    assert all(item['removed'] and abs(item['initial']-item['restored'])<7 and
               abs(item['heading']-item['returned'])<5 for item in result['library']['result']['controls'])
    for which,field in [('voice','screens'),('sampling','pictures'),('browser','images')]:
        for name,h in result[which][field].items():
            assert digest(work/name)==h
    for row in result['voice']['visits']['runs']:
        assert row['sha256']==digest(work/row['download'])==result['pages']['speech']
    for image in result['study']['answers']['pictures']:
        assert image['sha256']==digest(work/image['file'])
    for k,h in result['search']['scripts'].items():
        assert digest(HERE/(k+'.mjs'))==h
    for action,meta in build['actions'].items():
        assert meta['exit']==0 and meta['log']==digest(work/(action+'.log'))
    assert all(not a['errors'] for a in (result['voice']['visits'],result['sampling']['visits'],
               result['study']['answers'],result['library']['result'],result['browser']))
    result['transfer']=read(work/'ranges.json')
    assert result['transfer']['tip']==build['source'] and result['transfer']['objects']==build['projection']['objects']
    assert result['transfer']['complete']
    assert not git(root,'remote') and git(ROOT,'rev-parse','HEAD').decode().strip()==project.PIN
    receiver.prev.verify(root,build['source'])
    write(work/'finished-reader.json',result)
    (work/'finished-reader.json').replace(work/'verified.json')


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    action, folder, *extra=sys.argv[1:]
    work=Path(folder).resolve(strict=True)
    if action in ('pages','search','finish'):
        globals()[action](work)
    else:
        browser(work,Path(extra[0]).resolve(strict=True),action)
