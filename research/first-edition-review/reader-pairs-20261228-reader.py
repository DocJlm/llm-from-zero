"""Read the generated reader site, compare its downloads to the rendered controls, and never upload."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from importlib import import_module
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import runpy
import sys

from part17_reader_zip import HERE,ROOT,read,write,digest

SELF=Path(__file__).resolve()
NAME='reader-pairs-20261228'
project=import_module(NAME+'-project')
builder=import_module(NAME+'-build')
before=import_module('reader-lessons-20261228-reader')
prior=read(project.stage.receipt)
visual=import_module('visual-scoring-site-20261228')
prev=read(HERE/'visual-scoring-site-20261228-final.json')
lesson=import_module('three-comparisons-20261228')
new=read(lesson.SELF.with_suffix('.json'))
http=visual.http
js=HERE/(NAME+'-browser.js')


def locate(work):
    root,header=project.locate(work)
    build=read(work/'build.json')
    site,=work.glob('pages-*')
    assert build['driver']==digest(Path(project.__file__)) and build['builder']==digest(builder.SELF)
    assert build['private']==project.PIN==header['private'] and build['projection']['base']==prior['source']
    assert build['source']==project.git(root,'rev-parse','HEAD').decode().strip()==build['projection']['source']
    assert not build['uploaded'] and not read(site/'manifest.json')['uploaded']
    assert digest(site/'manifest.json')==build['manifest']
    assert build['tests']==854 and build['publishing']==28
    return build,site


def numbers(values):
    return ['%.6f'%v for v in values]


def predictions(tmp,site,reader):
    out={'phi':list(new['phi'].values())}
    for number,(slug,source) in lesson.ARCHIVES.items():
        lab=reader/'labs'/f'{number}-{slug}'
        archive=site/'pages/labs'/slug/(slug+'.zip')
        assert digest(archive)==new['archives'][str(number)]['archive']
        root=tmp/slug
        root.mkdir()
        with ZipFile(archive) as f:
            assert f.testzip() is None
            for name in ('run.py',source):
                path=root/name
                path.write_bytes(f.read(slug+'/'+name))
                key=(lab/name).relative_to(reader)
                saved=project.git(reader,'show','HEAD:'+key.as_posix())
                assert path.read_bytes()==saved==(ROOT/key).read_bytes()
                if (lab/name).is_file():
                    assert (lab/name).read_bytes()==saved
        data=read(root/source)
        fn=runpy.run_path(str(root/'run.py'))
        if number==182:
            rows=[]
            show=lambda ids:('、'.join(ids) or '无')+'。'
            for q in new['archives']['182']['flips']:
                result=fn['compare'](data,Fraction(q))
                counts=[str(g[k])+'/'+str(g['total']) if g['total'] else '无题'
                        for g in result['groups'].values() for k in ('before','after')]
                for card in result['cards']:
                    ans=[card[k] or '练习库为空，交空答案。' for k in ('before','after')]
                    rows.append([[q,card['id']],ans,counts,show(result['removed']),show(card['neighbors'])])
            assert len(rows)==120
            out['cards']=rows
        if number==177:
            rows=[]
            choice=fn['evaluate']()
            name=lambda r:'/'.join(map(str,r['quarters']))
            for key in ('macro','micro','worst'):
                order=sorted(choice['rows'],key=lambda r:r[key])
                for rank,r in enumerate(order,1):
                    title='当前配比得分%.6f，排第%d/15。最低分配比为%s。'%(r[key],rank,name(order[0]))
                    cells=[v for triple in zip(r['domain_nll'],choice['reference_nll'],r['relative_nll']) for v in triple]
                    rows.append([[key,name(r)],title,numbers(cells),['，'.join(numbers(z)) for z in r['probabilities'].values()]])
            assert len(rows)==45
            out['mixture']=rows
        if number==178:
            rows=[]
            fmt=lambda ids:'、'.join(map(str,ids))
            probs=lambda u,v,x:fn['probabilities'](fn['project'](v,fn['hidden'](u,x)))
            teach=lambda x:probs(data['up'],data['down'],x)
            soft=list(map(teach,data['recovery']))
            result=fn['experiment'](data)
            pairs={'/'.join(map(str,r['keep'])):r for r in result['candidates']}
            for cal,mode,i,step in product(data['calibration'],['auto',*pairs],range(5),[False,True]):
                policy=result['calibration'][cal]['keep']
                row=pairs['/'.join(map(str,policy)) if mode=='auto' else mode]
                keep=row['keep']
                u=[data['up'][j] for j in keep]
                v=[[t[j] for j in keep] for t in data['down']]
                if step:
                    v=fn['fit_step'](u,v,data['recovery'],soft,data['learning_rate'])
                x=data['validation'][i]
                losses=numbers(row[k+'_kl_'+('after' if step else 'before')] for k in ('recovery','validation'))
                values=numbers(z for ab in zip(teach(x),probs(u,v,x)) for z in ab)
                title='校准建议'+fmt(policy)+'，当前保留'+fmt(keep)+'。'
                rows.append([[cal,mode,i],step,title,losses,values,['，'.join(numbers(w)) for w in u+v]])
            assert len(rows)==140
            out['prune']=rows
    return out


def browser(work,cli):
    build,site=locate(work)
    reader,_=project.locate(work)
    assert new['program']==digest(lesson.SELF)
    with TemporaryDirectory(dir=work,prefix='exercises-') as folder:
        expected=predictions(Path(folder),site,reader)
    assert not Path(folder).exists()
    options=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=work.as_posix(),expected=expected)
    script=work/'six-pages.js'
    script.write_text(js.read_text('utf8').replace('__CONFIG__',json.dumps(options)),'utf8')
    with http.serve(work,site/'pages'):
        result=http.cli_run.exercise(str(cli),script)
    assert not result['errors'],result['errors'][:3]
    assert result['labCases']==610 and result['pairings']==2649 and len(result['shapes'])==14
    assert len(result['screens'])==6 and result['widths']==[320,1280]
    result.update(program=digest(js),archiveTest=digest(lesson.SELF),manifest=build['manifest'],
                  expected=sha256(json.dumps(expected).encode()).hexdigest(),
                  images={n:digest(work/n) for n in result['screens']})
    write(work/'paired-browser.json',result)
    print('browser',result['pairings'],result['labCases'],flush=True)


def pages(work):
    build,site=locate(work)
    reader,_=project.locate(work)
    mark=build['source']
    files=project.step.files(reader,mark)
    assert project.compare(reader,files,mark)==build['difference']
    for name,h in new['revised'].items():
        assert h==digest(reader/name)==digest(ROOT/name)
    for name in ('docs/.vitepress/theme/components/PhiPairing.vue','docs/.vitepress/theme/utils/phi-pairing.mjs',
                 'tests/phi-pairing.test.mjs','docs/.vitepress/theme/data/catalog.json'):
        assert digest(ROOT/name)==digest(reader/name)
    assert build['manifest']==build['transport']['prepared']['manifest_sha256']
    proof=build['transport']['prepared']
    assert project.b.stream_digest(work/'package'/proof['package'])==proof['gzip_sha256']
    for name,row in build['actions'].items():
        assert row['exit']==0 and row['log']==digest(work/(name+'.log'))
    # Make the previous crop/turn checks read the reader's actual ZIPs.
    visual.ROOT=reader
    visual.locate=locate
    visual.links.update({'papers/phi-textbooks':'paired-passes','labs/catalog-neighbors':'which-cards',
                         'papers/granite-early':'code-share','labs/label-mixture':'largest-gap',
                         'papers/minitron':'equal-budget','labs/label-channel-pruning':'two-losses'})
    visual.page(work)
    rendered=read(work/'visual-page.json')
    assert rendered['packages']==prev['page']['packages']
    actual=site/'pages'
    # Compare like with like: two answers changed since the preceding isolated reader.
    reference=prior['answer-controls']['panels']
    old_card='正确数相加为 12，总数相加为 20，整体得到 60%。即使分片大小或正确率不同，按块合并仍可保留原来的分母。'
    assert old_card in project.git(reader,'show',prior['source']+':docs/zh-cn/labs/document-blocks.md').decode()
    old_answer='表里能读出两个子组的净变化。任一组内部都可能同时发生从对到错、从错到对；精确翻转数需要逐题数据。'
    key='docs/zh-cn/papers/phi-textbooks.md'
    assert old_answer in project.git(reader,'show',prior['source']+':'+key).decode()
    recovered=sha256()
    for item in read(reader/'docs/.vitepress/theme/data/catalog.json'):
        if item['kind'] not in ('paper','model','course','lab'):continue
        slug=item['slug']
        text=(actual/'zh-cn'/(slug+'.html')).read_text('utf8')
        panels=visual.entries.Panels().scan(text.split('<main ',1)[1].split('</main>',1)[0])
        if slug=='papers/phi-textbooks':
            assert '两次都是 83' in panels[1]['title'] and '86 的偶数' in panels[1]['body']
            assert panels[1]['body'] in (reader/key).read_text('utf8')
            panels[1]['body']=old_answer
        if slug=='labs/document-blocks':
            assert '两张卡' in panels[2]['title'] and '只读对 6/15' in panels[2]['body'] and '45%' in panels[2]['body']
            panels[2]['body']=old_card
        recovered.update(json.dumps([slug,panels],ensure_ascii=False).encode())
    assert dict(rendered['panels'],content_sha256=recovered.hexdigest())==reference
    rendered['previousAnswers']=recovered.hexdigest()
    nav=before.ref.qa.walk_site(actual)
    names={p.relative_to(actual).with_suffix('').as_posix() for p in (actual/'zh-cn').rglob('*.html')}
    assert len(names)==560
    lab=before.ref.lab
    moved={r['url'] for r in read(site/'manifest.json')['release']}
    dirs,archives=lab.archives(site)
    assert len(dirs)==len(archives)==200 and len(moved)==29 and moved<=archives.keys()
    index=read(reader/'docs/.vitepress/zip-sizes.json')
    seen=set()
    placements=Counter()
    for slug in names:
        text=(actual/(slug+'.html')).read_text('utf8')
        urls=[url for url in lab.urls(text) if url in archives]
        assert len(urls)==text.count('class="zip-space"'),slug
        seen.update(urls)
        placements.update('release' if url in moved else 'site' for url in urls)
    assert seen==set(archives)
    for file,h in archives.values():
        with ZipFile(file) as z:
            entries=[p for p in z.infolist() if not p.is_dir()]
            assert index[h]==dict(download=file.stat().st_size,unpacked=sum(p.file_size for p in entries),files=len(entries))
    assert build['transport']['read_back']==proof['tree_deployed'] and not build['transport']['uploaded']
    result=dict(**rendered,source=mark,transport=True,headings=len(names),nav=nav,archives=len(archives),placements=placements)
    write(work/'paired-pages.json',result)
    print('navigation',nav['counts'],'downloads',placements,flush=True)


def search(work):
    import subprocess
    build,_=locate(work)
    reader,_=project.locate(work)
    for stem in visual.search_stems:
        script=HERE/(stem+'.mjs')
        stored=project.git(reader,'show',build['source']+':'+script.relative_to(ROOT).as_posix())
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
    result=dict(manifest=build['manifest'],titles=titles,queries=questions,rebuilt=rebuilt,
        semantic=exact,sections=sections,more=more,added=added,
        scripts={s:digest(HERE/(s+'.mjs')) for s in (*visual.search_stems,NAME+'-reader')})
    write(work/'paired-search.json',result)
    print('titles, parts, sections',titles['pages'],rebuilt['parts'],rebuilt['documents'],flush=True)


def finish(work):
    build,site=locate(work)
    reader,_=project.locate(work)
    data=dict(program=digest(SELF),source=build['source'],manifest=build['manifest'],
              build=build,uploaded=False,publicationReady=False,prior=digest(project.stage.receipt))
    for key in ('pages','browser','search'):
        record=read(work/('paired-'+key+'.json'))
        assert record['manifest']==build['manifest']
        data[key]=record
    for key in ('browser','library','reading'):
        outcome=read(work/('visual-'+key+'.json'))
        assert outcome['manifest']==build['manifest']
        data['visual'+key.title()]=outcome
    check=data['visualBrowser']
    assert check['browser']==digest(visual.JS) and not check['visits']['errors']
    for name in ('moves','points','links','meter','regions','history','slider','shapes'):
        assert check['visits'][name]==prev['browser']['visits'][name],name
    for image in check['visits']['pictures']+data['visualReading']['answers']['pictures']:
        assert image['sha256']==digest(work/image['file'])
    assert not data['visualReading']['answers']['errors']
    for row in data['visualLibrary']['result']['controls']:
        assert '0.16' in row['atLink'] and '0.16' in row['caption'] and row['removed']
        assert abs(row['initial']-row['restored'])<7 and abs(row['heading']-row['returned'])<5
    assert data['browser']['program']==digest(js)
    for name,h in data['browser']['images'].items():assert digest(work/name)==h
    for name,h in data['search']['scripts'].items():assert digest(HERE/(name+'.mjs'))==h
    for slug,meta in data['pages']['files'].items():
        assert meta['source']==digest(reader/('docs/zh-cn/'+slug+'.md'))
        assert meta['html']==digest(site/('pages/zh-cn/'+slug+'.html'))
    last=read(work/'last-pack.json')
    assert last['source']==build['source'] and not last['uploaded']
    assert last['program']==digest(HERE/(NAME+'-tail.py'))
    assert sum(last['added'].values())+last['extra']['repeated']==last['extra']['records']
    data['increment']=last
    assert last['previous']==prior['increment']['previous'] and last['priorTip']==prior['increment']['priorTip']
    assert prior['capacity']['sizes'][-1]==prior['increment']['extra']['bytes']
    segments=prior['capacity']['sizes'][:-1]+[last['extra']['bytes']]
    assert len(segments)==18 and max(segments)<2_000_000_000
    tree=build['transport']['prepared']['trees']
    attachments=sorted(p.stat().st_size for p in (site/'release').iterdir() if p.is_file())
    assert len(attachments)==29 and max(attachments)<2*1024**3
    assert sum(attachments)==tree['release']['bytes'] and tree['pages']['bytes']<=1_000_000_000
    lengths=[p.stat().st_size for p in (reader/'.git').rglob('*') if p.is_file()]
    gitbytes=sum(lengths)
    data['capacity']=dict(sizes=segments,sumOfLocalPacks=sum(segments),largest=max(segments),
        gitFiles=len(lengths),gitLogicalBytes=gitbytes,repositoryAbove10GB=gitbytes>10_000_000_000,
        pageMarginDecimalGB=1_000_000_000-tree['pages']['bytes'],largestReleaseFile=max(attachments),
        githubTransfer=False)
    audio=read(work/'audio-compared.json')
    assert audio['manifest']==build['manifest'] and audio['source']==build['source'] and audio['released']
    assert audio['program']==digest(HERE/'audio-boundaries-20261228-site.py') and not audio['uploaded']
    assert audio['script']==digest(HERE/'audio-boundaries-20261228-browser.js')
    assert audio['materials']==digest(HERE/'audio-boundaries-20261228.json')
    assert audio['payloads']==72 and audio['assignments']==20 and audio['chime']==16
    data['audio']=audio
    fit=read(work/'controls-fit.json')
    assert fit['source']==build['source'] and fit['manifest']==build['manifest'] and fit['overlay']
    assert fit['program']==digest(HERE/'paired-controls-20261228.py')
    assert fit['script']==digest(HERE/'paired-controls-20261228.js')
    assert len(fit['checks'])==8 and not fit['errors']
    for name,h in fit['images'].items():assert digest(work/name)==h
    data['stylePreview']=fit
    for task,meta in build['actions'].items():
        assert meta['exit']==0 and meta['log']==digest(work/(task+'.log'))
    project.prev.verify(reader,build['source'])
    write(work/'paired-final.json',data)
    (work/'paired-final.json').replace(work/'verified.json')


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    visual.locate=locate
    {'browser':browser,'pages':pages,'search':search,'finish':finish,'vision':visual.browser,
     'library':visual.library,'reading':visual.reading}[sys.argv[1]](*(Path(v).resolve(strict=True) for v in sys.argv[2:]))
