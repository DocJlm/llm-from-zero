"""Read back the incremental site independently of the first rehearsal."""
from collections import Counter
from hashlib import sha256
from zipfile import ZipFile
import json
import subprocess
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

revision=import_module('reader-paired-20261228-revision')
review=revision.review
pairs,voice=old.pairs,old.voice


def locate(work):
    reader,logs,parent,author=revision.paths(work.parent)
    assert logs==work
    stage=read(work/'stage.json')
    site,=work.glob('pages-*')
    assert not stage['uploaded'] and not read(site/'manifest.json')['uploaded']
    assert digest(site/'manifest.json')==stage['manifest']!=parent['build']['manifest']
    assert stage['source']==git(reader,'rev-parse','HEAD').decode().strip()==read(work/'next.json')['source']
    assert stage['private']==author and stage['tests']==883
    return reader,stage,site,parent


def tour(work,cli,action):
    root,build,site,earlier=locate(work)
    setup=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/')
    rendered=site/'pages'
    if action=='requests':
        network=import_module('reader-paired-20261228-requests')
        network.inspect(work,cli,(build,site))
        return
    if action=='sources':
        report,setup['probes']=review.inspect(rendered,root/'docs/.vitepress/theme/data/catalog.json')
        assert report==earlier['sources']['report']
        script=sources.JS
    elif action=='library':
        report={}
        script=HERE/'reader-paired-20261228-landing.js'
    elif action=='existing':
        report={}
        script=HERE/'visual-scoring-site-20261228-landing.js'
    elif action=='lessons':
        visual.locate=lambda w: (build,site) if w==work else None
        visual.reading(work,cli)
        return
    else:
        raise ValueError(action)
    attempt=work/(action+'-browser.js')
    attempt.write_text(script.read_text('utf8').replace('__CONFIG__',json.dumps(setup,ensure_ascii=False)), 'utf8')
    with http.serve(work,rendered):
        visits=http.cli_run.exercise(str(cli),attempt)
    assert not visits['errors'],visits['errors'][:3]
    if action=='sources':
        assert visits==earlier['sources']['visits']
    else:
        captions=visits['controls']
        assert len(captions)==2 and {x['width'] for x in captions}=={320,1280}
        for row in captions:
            label='只有 10 道题变了吗' if action=='library' else '0.16'
            assert label in row['atLink'] and label in row['caption'] and row['removed'],row
            assert 110<row['heading']<=128 and abs(row['returned']-row['heading'])<5
            assert abs(row['restored']-row['initial'])<7
            if action=='library':
                assert row['namesExercise'] and label in row['buttonTitle']
        print(action,[(r['width'],r['heading'],r['returned'],r['caption']) for r in captions],flush=True)
    write(work/('check-'+action+'.json'),dict(report=report,manifest=build['manifest'],visits=visits,script=digest(script)))


def pages(work):
    root,mark,site,prior=locate(work)
    earlier,=work.parent.glob('pages-*')
    rendered=site/'pages'
    baseline=earlier/'pages'
    assert digest(earlier/'manifest.json')==prior['build']['manifest']
    names={p.relative_to(rendered).with_suffix('').as_posix() for p in (rendered/'zh-cn').rglob('*.html')}
    assert len(names)==560 and names=={p.relative_to(baseline).with_suffix('').as_posix() for p in (baseline/'zh-cn').rglob('*.html')}
    combined=sha256()
    for slug in sorted(names):
        def body(folder):
            page=(folder/(slug+'.html')).read_bytes()
            assert page.count(b'<main ')==page.count(b'</main>')==1,slug
            return page[page.index(b'<main '):page.index(b'</main>')+7]
        data=body(rendered)
        assert data==body(baseline),slug
        combined.update(sha256(data).digest())
        assert digest(root/'docs'/(slug+'.md'))==digest(ROOT/'docs'/(slug+'.md'))
    links=visual.runner.qa.prior.check_links(rendered,names)
    panels=visual.entries.audit(rendered)
    nav=pairs.before.ref.qa.walk_site(rendered)
    for name,actual in [('links',links),('panels',panels),('nav',nav)]:
        assert json.loads(json.dumps(actual))==prior['pages'][name],name
    assert not list(site.rglob('*.flac')) and {f.name for f in (rendered/'labs/generated-speech').iterdir()}=={'CREDITS.txt'}
    doc=read(site/'manifest.json')
    assert doc['release']==read(earlier/'manifest.json')['release']
    mapping={row['path']:row for row in doc['release']}
    chart=rendered/'labs/archive-checksums.txt'
    assert digest(chart)==prior['pages']['checksums']
    sizes=read(root/'docs/.vitepress/zip-sizes.json')
    packages={}
    for line in chart.read_text('utf8').splitlines():
        sha,path=line.split('  ',1)
        asset=rendered/path
        if path in mapping:
            assert not asset.exists() and mapping[path]['sha256']==sha
            asset=site/'release'/mapping[path]['name']
        assert path not in packages and digest(asset)==sha==digest(root/'docs/public'/path)
        with ZipFile(asset) as z:
            members=[entry for entry in z.infolist() if not entry.is_dir()]
            assert sizes[sha]==dict(download=asset.stat().st_size,unpacked=sum(row.file_size for row in members),files=len(members))
            if path==voice.voice:
                assert len(members)==118 and not any(m.filename.lower().endswith(('.flac','.wav')) for m in members)
        packages[path]=sha
    assert packages==old.author['voice-page']['packages'] and len(mapping)==29 and len(packages)==201
    assert len(list(rendered.rglob('*.zip')))==172
    value=dict(manifest=mark['manifest'],links=links,nav=nav,panels=panels,files=len(names),
               mainSHA256=combined.hexdigest(),packages=len(packages),checksums=digest(chart))
    write(work/'check-pages.json',value)
    print('reader content',value['files'],links,value['packages'],flush=True)


def search(work):
    reader,build,site,parent=locate(work)
    stage=read(work/'build.json')
    assert stage['manifest']==build['manifest'] and stage['source']==build['source']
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

    extra=read(work/'additional.json')
    assert all(x['manifest']==build['manifest'] for x in (titles,questions['info'],rebuilt,exact,more,extra,*sections))
    assert not titles['exceptions'] and titles['pages']==rebuilt['pages']==560
    assert questions['first']==questions['targets']==92 and questions['empty']==parent['search']['queries']['empty']
    assert titles['entry']==rebuilt['entry']==questions['info']['index']==more['index']==extra['index']
    assert exact['sections']==rebuilt['documents']==9751 and all(x['index']==titles['entry'] for x in sections)
    assert exact['received']['canonical']==exact['serial']['canonical']==exact['aligned']['canonical']
    assert exact['received']['canonical']==parent['search']['semantic']['received']['canonical']
    assert exact['received']['sha256']==exact['aligned']['sha256']==rebuilt['sourceSHA256']
    assert exact['serial']['sha256']==parent['search']['semantic']['serial']['sha256']
    assert exact['source']==stage['source'] and max(exact['averageDifferences'])<1e-9
    assert len(extra['rows'])==44 and more['previous']==97
    write(work/'check-search.json',dict(manifest=stage['manifest'],titles=titles,questions=questions,rebuilt=rebuilt,
        exact=exact,more=more,extra=extra,sections=sections,scripts={k:digest(HERE/(k+'.mjs')) for k in visual.search_stems}))
    print('verified',titles['pages'],exact['sections'],rebuilt['parts'],flush=True)


def finish(work):
    reader,stage,site,first=locate(work)
    build=read(work/'build.json')
    assert stage['manifest']==build['manifest'] and build['projection']['independent']
    delivery=build['transport']
    assert delivery['prepared']['manifest_sha256']==build['manifest']
    assert not delivery['uploaded'] and delivery['read_back']==delivery['prepared']['tree_deployed']
    assert delivery['prepared']['commit']==stage['source']==build['source']
    assert len(build['testsChecked'])==43 and delivery['tests']==28 and build['tests']==883
    assert build['program']==digest(Path(revision.__file__))
    for name,r in build['actions'].items():
        assert r['exit']==0 and r['log']==digest(work/(name+'.log'))
    result=dict(build=build,program=digest(SELF),js=digest(SELF.with_suffix('.mjs')),uploaded=False)
    for key in ('pages','library','existing','sources','search','study'):
        record=read(work/('visual-reading.json' if key=='study' else 'check-'+key+'.json'))
        assert record['manifest']==stage['manifest']
        result[key]=record
    for row in result['study']['answers']['pictures']:
        assert row['sha256']==digest(work/row['file'])
    assert not result['study']['answers']['errors'] and len(result['study']['answers']['visits'])==34
    assert all(not result[key]['visits']['errors'] for key in ['sources','library','existing'])
    for before,after in zip(first['library']['visits']['controls'],result['library']['visits']['controls'],strict=True):
        assert not before['namesExercise'] and after['namesExercise'] and before['width']==after['width']
    assert result['search']['extra']['script']==result['js']
    result['network']=read(work/'asset-trace.json')
    assert result['network']['manifest']==stage['manifest'] and not result['network']['errors']
    assert result['network']['program']==digest(HERE/'reader-paired-20261228-requests.py')
    check=build['projection']
    tip=check['source']
    prev.verify(reader,tip)
    assert git(reader,'rev-parse','HEAD').decode().strip()==tip
    assert not git(reader,'remote')
    ids=p.repo.reachable(reader,tip)
    assert trial.summary(ids)==check['reachable'] and ids==trial.inventory(reader).keys()
    assert not history.verify.verify()[0].intersection(ids)
    assert all(digest(ROOT/f)==digest(reader/f)==h for f,h in check['files'].items())
    assert len(prev.source.validate(reader,tip,prev.source.MASK))==check['commits']
    assert not set(prev.source.validate(ROOT,stage['private'],prev.source.contact())).intersection(ids)
    print('final strict history check',len(ids),flush=True)
    git(reader,'fsck','--full','--strict','--no-reflogs','--no-progress',tip)
    write(work/'accepted-locally.json',dict(result,strict=True))
    print('complete local delivery',tip,flush=True)


if __name__=='__main__':
    action,base,*other=sys.argv[1:]
    work=Path(base).resolve(strict=True)/'changed'
    if action in ('pages','search','finish'):
        globals()[action](work)
    else:
        tour(work,Path(other[0]).resolve(strict=True),action)
