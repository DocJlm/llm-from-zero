"""Review the staged projection. Reuse the published checks with the new, verified input."""
from collections import Counter
from importlib import import_module
from pathlib import Path
from zipfile import ZipFile
import json
import os
import subprocess
import sys

from part17_reader_zip import HERE,ROOT,digest,read,write

SELF=Path(__file__).resolve()
recent_cases=import_module('catalog-edition-20261227-examples')
NEW=recent_cases.LATEST
catalog=import_module('catalog-edition-20261227-cases')
build=import_module('catalog-edition-20261227-project')
builder=import_module('catalog-edition-20261227-build')
previous=import_module('application-edition-20261227-reader')
previous.build,previous.builder=build,builder
saved=import_module('unified-20261227-reader')
saved.build,saved.builder=build,builder
locate=saved.locate
lab,qa,survey,first,short,old=saved.lab,saved.qa,saved.survey,saved.first,saved.short,saved.old
recent='edge-budget-20261227-site'
counts=read(HERE/'loaded-counts-20261227-site.json')
prior=read(HERE/(recent+'.json'))
base='unified-20261227'
checks={'counts':'loaded-counts-20261227-site','package':'package-lookup-20261227-site',
        'qwen':'qwen4-storage-20261227-site','switch':'smollm-switches-20261227-site',
        'gain':'rank-gain-20261227-site','tensor':'tensor-files-20261227-site','edges':recent}

additional={'gemini':'gemini-choices-20261227-site','revisions':'model-versions-20261227-site',
            'pixels':'diffusion-pixels-20261227-site','cards':'card-inputs-20261227-site',
            'positions':'position-check-20261227-site'}
checks.update(additional)
references={k:v.replace('-site','-offline') if k in ('positions','pixels') else v for k,v in checks.items()}
currentRef=HERE/'acoustic-step-20261227-retest.json'
originalGraph=read(HERE/'position-check-20261227-offline.json')['graph']
before=read(HERE/'application-edition-20261227.json')
currentRun=read(currentRef)


assert previous.saved is saved and previous.checks==checks
assert digest(Path(previous.__file__))==before['program']
labs,intro,browser,capacity=previous.labs,previous.intro,previous.browser,previous.capacity


def applications(work,cli):
    previous.applications(work,cli)
    frames_review(work,cli)


def frames_review(work,cli):
    site,receipt,_=locate(work)
    reader,_=build.locate(work)
    frames=import_module('acoustic-step-20261227')
    app=import_module('application-reader-20261227')
    app.ROOT=reader
    assert frames.http is app.http
    check=read(work/'application-browser.json')
    assert check['manifest']==receipt['manifest'] and not check['errors']
    assert digest(frames.script)==currentRun['browser']['program']
    assert digest(frames.SELF)==currentRun['program']
    assert digest(frames.script)==digest(reader/frames.script.relative_to(ROOT))
    # The reading test also creates first-<width>.png at the top level.
    folder=work/'case-acoustic'
    folder.mkdir(exist_ok=True)
    frames.locate=lambda _:locate(work)[:2]
    frames.browser(folder,cli)
    evidence=read(folder/'step-browser.json')
    assert evidence['manifest']==receipt['manifest'] and evidence['program']==digest(frames.script)
    assert len(evidence['pictures'])==8 and not evidence['errors']
    for item,expected in zip(evidence['visits'],currentRun['browser']['visits'],strict=True):
        assert item==expected and item['fromPaper'] and item['toLab'] and not item['requests']
        assert len(item['states'])==32 and len(item['previous'])==2


def exercises(work,site,reader):
    # Use only files actually present in the isolated checkout and the prepared distribution.
    from tempfile import TemporaryDirectory
    from hashlib import sha256
    pages=site/'pages'
    release=site/'release'
    packages={row['name']:row for row in read(site/'manifest.json')['release']}
    plots=read(reader/'research/first-edition-review/plot-labels-20261227.json')
    assert len(plots['plots'])==21 and sum(q['labels'] for q in plots['plots'].values())==536
    for path,saved in plots['plots'].items():
        assert digest(pages/path)==saved['output']
    marks=Path('research/first-edition-review/position-check-20261227-marks.py')
    runner=Path('research/first-edition-review/card-inputs-20261227.py')
    env={k:v for k,v in os.environ.items() if k.upper()!='PYTHONPATH'}
    binary=[sys.executable,'-B','-X','utf8']
    for path in (marks,runner):
        assert digest(reader/path)==digest(ROOT/path)
        subprocess.run(binary+[path],cwd=reader,env=env,check=True,timeout=180)
    old=read(HERE/'card-inputs-20261227-site.json')['graph']
    control=originalGraph
    card=release/'application-retrieval.zip'
    gate=release/'indexpool-v1.zip'
    updated=read(reader/'docs/.vitepress/application-versions.json')
    changed,=[r for r in updated if Path(r['path']).name==card.name]
    assert digest(card)==changed['current']==packages[card.name]['sha256']
    assert changed['previous']==old['bundle']
    prior=previous.currentRun['graph']['versions']
    earlier,=[r for r in prior if Path(r['path']).name==card.name]
    assert changed['retired'][0]==earlier['current']
    assert [r for r in updated if r!=changed]==[r for r in prior if r!=earlier]
    cache=Path('research/first-edition-review/card-cache-20261227.py')
    expected=read(reader/cache.with_suffix('.json'))
    assert changed['current']==expected['book'] and expected['program']==digest(reader/cache)
    assert changed['current']==read(reader/'research/first-edition-review/cache-workbook-20261227.json')['current']
    runtime=ROOT/'.venv/Scripts/python.exe'
    subprocess.run([runtime,'-B','-X','utf8',cache],cwd=reader,env=env,check=True,timeout=180)
    assert read(reader/cache.with_suffix('.json'))==expected and expected['modelCalls']==0
    attached={}
    directory=Path('docs/zh-cn/course/15-applications')
    for row in updated:
        name=Path(row['path']).name
        chosen=release/name if name in packages else pages/row['path']
        assert digest(chosen)==row['current']==digest(reader/'docs/public'/row['path'])
        assert row['bytes']==chosen.stat().st_size
        with ZipFile(chosen) as archive:
            assert archive.testzip() is None
            for k in archive.namelist():
                if not k.startswith(chosen.stem+'/'+directory.as_posix()+'/'):
                    continue
                relative=Path(k).relative_to(chosen.stem)
                data=archive.read(k)
                assert data==(reader/relative).read_bytes()
                attached[relative.stem]=sha256(data).hexdigest()
    assert len(attached)==10 and attached=={Path(k).stem:v for k,v in currentRun['graph']['chapters'].items()}
    assert digest(gate)==control['archive']==packages[gate.name]['sha256']
    assert digest(pages/'labs/indexpool-positions.py.txt')==control['script']
    cardLesson=reader/'docs/zh-cn/course/15-applications/limited-tools.md'
    code=cardLesson.read_text('utf8').split('#### 单步练习')[1].split('```python\n')[1].split('```')[0]
    assert sha256(code.encode()).hexdigest()==old['code']
    with TemporaryDirectory(dir=work,prefix='cases-') as scratch:
        folder=Path(scratch)
        with ZipFile(card) as z:
            for relative,h in old['checked'].items():
                assert Path(relative).name==relative
                data=z.read('application-retrieval/labs/86-limited-tools/'+relative)
                assert sha256(data).hexdigest()==h==digest(reader/'labs/86-limited-tools'/relative)
                (folder/relative).write_bytes(data)
        (folder/'try_cards.py').write_text(code,'utf8')
        text=subprocess.check_output(binary+['try_cards.py'],env=env,cwd=folder).decode().splitlines()
        assert text==old['outputs'] and len(text)==4
        with ZipFile(gate) as z:
            assert z.read('lab133/figures/gate-results.svg')==(pages/'labs/133-index-pool/gate-results.svg').read_bytes()
        (folder/'indexpool-positions.py').write_bytes((pages/'labs/indexpool-positions.py.txt').read_bytes())
        command=binary+['indexpool-positions.py',gate]
        raw=subprocess.check_output(command+['--json'],cwd=folder,env=env,timeout=200).replace(b'\r\n',b'\n')
        assert sha256(raw).hexdigest()==control['data']==digest(reader/'docs/.vitepress/theme/data/indexpool-positions.json')
        assert json.loads(raw)['hits']=={'uniform':1020,'133':1020,'134':1015,'135':1020}
        out=subprocess.check_output(command,cwd=folder,env=env,timeout=200).decode().splitlines()
        assert out==control['lines']
        bad=folder/'truncated.zip'
        bad.write_bytes(gate.read_bytes()[:-1])
        probe=subprocess.run(command[:-1]+[bad],capture_output=True,cwd=folder,env=env,timeout=200)
        assert probe.returncode and '先核对下载摘要' in probe.stderr.decode('utf8')
    assert not folder.exists()
    return dict(cache=expected['cases'],retired=changed['retired'],attached=attached,cards=digest(card),outputs=text,positions=digest(gate),queries=len(json.loads(raw)['teacher']),
                data=control['data'],totals=out[1:5],plotLabels=plots['labels'],marks=read(reader/marks.with_suffix('.json')),
                script=control['script'],truncatedRejected=True,released=True)


def lessons(reader,root):
    catalog=reader/'docs/.vitepress/theme/data/catalog.json'
    approved=HERE/'approved-models-20261227.json'
    matrix=read(approved)
    from hashlib import sha256
    old_catalog=build.git(ROOT,'show',matrix['private']+':docs/.vitepress/theme/data/catalog.json')
    assert sha256(old_catalog).hexdigest()==matrix['catalog']
    assert digest(catalog)==digest(ROOT/'docs/.vitepress/theme/data/catalog.json')
    before={entry['id']:entry for entry in json.loads(old_catalog)}
    now={entry['id']:entry for entry in read(catalog)}
    assert now.keys()==before.keys() and len(now)==560
    changed={i:sorted(set(now[i]) ^ set(before[i]) | {f for f,v in now[i].items() if before[i].get(f)!=v})
             for i in now if now[i]!=before[i]}
    assert set(changed)=={'model-smollm','paper-bge-m3','lab-graph-paths','course-chat-templates-labels',
                          'course-inference-kv-cache','course-retrieval-answer-evaluation','model-gemini',
                          'model-hunyuan-hy4','model-seed-continuous','model-seed-spatial',
                          'paper-depth-anything-3','paper-cola'} | set(currentRun['graph']['versions']) | set(recent_cases.COVERED) | recent_cases.PAPERS
    labels={'model-gpt5-routing':(1,'GPT-5 System Card，arXiv v1','GPT-5 System Card，arXiv v1 与 v2 的表 1'),
            'model-tulu-post-training':(0,'初代 Tülu 与 Tülu 2 的混合示范、DPO 分支','初代 Tülu、Tülu 1.1 与 Tülu 2 的混合示范和训练分支')}
    assert {k for k,v in changed.items() if 'versions' in v}=={'model-gemini','model-claude-constitutional',*labels}
    for key,(position,old_name,new_name) in labels.items():
        values=list(before[key]['versions'])
        assert values[position]==old_name
        values[position]=new_name
        assert values==now[key]['versions']
    for k,v in changed.items():
        if k in recent_cases.PAPERS:
            assert v==(['originalTitle','sources'] if k=='paper-flash-task-time' else ['sources'])
        else:
            assert set(v)<={'related','sources','sourceChecked','versions'}
    source_counts={group:sum(len(v.get('sources',[])) for v in now.values() if v['kind']==group)
                   for group in ['model','course','paper','lab']}
    assert source_counts=={'course':985,'paper':462,'model':473,'lab':360}
    inspected={}
    for key,check in currentRun['graph']['versions'].items():
        slug=now[key]['slug']
        assert digest(reader/'docs/zh-cn'/(slug+'.md'))==check['source']
        text=(root/'zh-cn'/(slug+'.html')).read_text('utf8')
        assert [x['url'] for x in now[key]['sources'] if x not in before[key]['sources']]==check['links']
        assert all(x in now[key]['sources'] for x in before[key]['sources'])
        assert all(url in text for url in check['links'])
        inspected[key]=check
        if key=='model-voxtral-tts':
            assert text.count('id="one-frame-eight-steps"')==1
            assert all(m in text for m in ('一帧内的八次更新','0.13125','0.26875','class="katex"'))
    assert len(inspected)==7
    assert matrix['table']==digest(approved.with_suffix('.md'))
    articles={a['id']:a for a in read(catalog) if a['kind']!='navigation'}
    assert len(articles)==553
    links=qa.prior.scope.links_for(root,articles)
    direct={k:set().union(*(set(d[c]) for c in ['main','prior','related'])) for k,d in links.items()}
    routes=Counter()
    models={k:v for k,v in articles.items() if v['kind']=='model'}
    assert len(models)==103 and models.keys()==matrix['sources'].keys()
    assert len(matrix['representatives'])==29
    for model,study,lesson in matrix['representatives'].values():
        assert {study,lesson}<=direct[model] and {study,lesson}<=set(models[model]['related'])
        assert (articles[study]['kind'],articles[lesson]['kind'])==('paper','lab')
    for k,v in models.items():
        kinds={articles[j]['kind'] for j in direct[k]}
        assert {'lab','paper','course'}<=kinds
        older=before[k]
        last_record=[older['sourceChecked'][:10],len(older['sources'])]
        assert last_record==matrix['sources'][k][1:]
        current=[v['sourceChecked'][:10],len(v['sources'])]
        if k in currentRun['graph']['versions']:
            extra=currentRun['graph']['versions'][k]['links']
            assert len(extra)==(2 if k=='model-tulu-post-training' else 1)
            assert current==['2026-12-27',last_record[1]+len(extra)]
        elif k in recent_cases.COVERED:
            assert current==['2026-12-27',last_record[1]+recent_cases.COVERED[k]],k
        elif k=='model-smollm':
            assert last_record==['2026-09-19',9] and current==['2026-12-27',13]
        elif k=='model-gemini':
            assert last_record==['2026-12-10',9] and current==['2026-12-27',14]
        elif k in {'model-seed-spatial','model-seed-continuous'}:
            assert last_record[1]==3 and current==['2026-12-27',4]
        else:
            assert current==last_record
        routes.update(kinds)
    assert dict(routes)==matrix['modelsWithLinks']
    exercise=Path('research/first-edition-review/loaded-counts-20261227.py')
    for f in [exercise,exercise.with_suffix('.json')]:
        assert digest(reader/f)==digest(ROOT/f)
    assert digest(reader/exercise.with_suffix('.json'))==counts['graph']['sample']['experiments']
    # Running the original file in place compares all measured values to its existing receipt.
    env={k:v for k,v in os.environ.items() if k.upper()!='PYTHONPATH'}
    subprocess.run([sys.executable,'-B','-X','utf8',exercise],cwd=reader,env=env,timeout=240,check=True)
    paths=Path('research/first-edition-review/edge-budget-20261227-practice.py')
    before_trial=read(reader/paths.with_suffix('.json'))
    assert digest(reader/paths)==before_trial['driver']
    assert digest(reader/paths.with_suffix('.json'))==prior['graph']['experiment']
    subprocess.run([sys.executable,'-B','-X','utf8',paths],cwd=reader,env=env,timeout=120,check=True)
    assert read(reader/paths.with_suffix('.json'))==before_trial
    all_exercises={}
    for name in ('index-tensor-files.py','index-media-packs.py'):
        script=Path('scripts')/name
        assert digest(reader/script)==digest(ROOT/script)
        report=subprocess.run([sys.executable,'-B','-X','utf8',script],cwd=reader,env=env,
                              stdout=subprocess.PIPE,timeout=420,check=True)
        all_exercises[name]=dict(script=digest(reader/script),stdout=sha256(report.stdout).hexdigest())
        if name=='index-tensor-files.py':
            summary=json.loads(report.stdout)
            assert summary['archives']==200 and summary['matched']==36
            reference=read(HERE/'tensor-files-20261227.json')['inventory']
            # The added cases are raw byte inputs. Every other suffix must retain its count.
            assert summary['sequenceSHA256']=='8b922ee5b04ab32fb334bcf6a63701ce25dca519f197a27bf3fec5a1fc6e7996'
            assert summary['counts']['containers']==reference['counts']['containers']
            assert summary['counts']['formats']==dict(reference['counts']['formats'],**{'.bin':145})
            assert reference['counts']['formats']['.bin']==93
            files=reference['counts']['files'].copy()
            files['0']+=116
            assert summary['counts']['files']==files
            assert summary['distinct']==3226
            all_exercises[name]['summary']=summary
    return dict(reportUpdates=inspected,downloadChecks=all_exercises,catalog=digest(catalog),oldCatalog=matrix['catalog'],changed=changed,sourceCounts=source_counts,
                controls=len(before_trial['trials']),lab202=prior['graph']['experiment'],matrix=digest(approved),representatives=len(matrix['representatives']),routes=routes,
                exercise=digest(reader/exercise),sample=counts['graph']['sample'])


def graph(work):
    site,data,proof=locate(work)
    root=site/'pages'
    catalog.graph(work)
    # Compare the private source and candidate at the paths recorded by publishing/prepare.py.
    author={k:build.git(ROOT,'rev-parse',build.PIN+':'+k).decode().strip() for k in proof['git_objects']}
    differences=sorted(k for k,v in author.items() if v!=proof['git_objects'][k])
    assert differences==['docs','labs','scripts'],differences
    reader,header=build.locate(work)
    files=build.step.files(reader,data['source'])
    check=build.compare(reader,files,data['source'])
    assert check==data['difference']
    unchanged=build.git(ROOT,'diff','--name-only',NEW['build']['source'],build.PIN,'--',
                         'docs','labs','scripts','tests','publishing','.github','package-lock.json','package.json','preview.config.mjs')
    # Both new files are used by the reader. No page or package changed there.
    assert unchanged.decode().splitlines()==['labs/SAMPLE_ORIGINS.md','scripts/verify-sample-origins.py']
    assert not build.git(ROOT,'diff','--name-only',NEW['build']['source'],build.PIN,'--',
                         'docs','scripts/pages-downloads.json','.github','publishing','tests')
    assert digest(reader/'docs/.vitepress/zip-sizes.json')==digest(ROOT/'docs/.vitepress/zip-sizes.json')
    # Independent static rendering and local search use the same text for both inputs.
    for k in files:
        if k.startswith('docs/') and k.endswith(('.md','.vue','.mjs')):
            assert build.trial.identify('blob',(ROOT/k).read_bytes())==files[k][1],k
    names={p.relative_to(root).with_suffix('').as_posix() for p in (root/'zh-cn').rglob('*.html')}
    assert len(names)==560
    links=qa.prior.check_links(root,names)
    nav=qa.walk_site(root)
    items={p['id']:p for p in lab.catalog}
    assert len(items)==560
    panels=survey.panels(root,items)
    assert (nav,links)==tuple(NEW['graph'][k] for k in ('nav','links'))
    assert nav['from_first']==553 and nav['courses']==180 and nav['parts']==17
    examples=lessons(reader,root)
    current={p['id']:p for p in read(reader/'docs/.vitepress/theme/data/catalog.json')}
    changes=recent_cases.inspect_pages(reader,root,current,build)
    tasks=recent_cases.exercises(work,site,reader)
    main=qa.page_check.main_body(root/'zh-cn/labs/index.html').decode('utf8')
    assert all('/llm-from-zero'+r['link'] in lab.urls(main) for r in lab.expected())
    for page,marks in first.targets.items():
        article=(root/'zh-cn'/(page+'.html')).read_text('utf8')
        assert all(article.count('id="'+k+'"')==1 for k in marks)
    dirs,archive=lab.archives(site)
    assert len(dirs)==len(archive)==200
    sizes=read(ROOT/'docs/.vitepress/zip-sizes.json')
    moved={s['url'] for s in read(site/'manifest.json')['release']}
    assert moved<=archive.keys() and len(moved)==29
    locations=Counter()
    labels=set()
    for slug in names:
        f=root/(slug+'.html')
        text=f.read_text('utf8')
        assert 'katex-error' not in text
        assert 'prefetchLinks\\":false' in text,slug
        zips=[url for url in lab.urls(text) if url in archive]
        labels.update(zips)
        assert len(zips)==text.count('class="zip-space"'),slug
        if zips: locations['pages']+=1
        for url in zips:
            locations['external' if url in moved else 'site']+=1
    assert labels==set(archive) and locations['external']+locations['site']>0
    assert len(sizes)==200
    for url,(file,h) in archive.items():
        with ZipFile(file) as z:
            members=[i for i in z.infolist() if not i.is_dir()]
            assert sizes[h]==dict(download=file.stat().st_size,unpacked=sum(i.file_size for i in members),files=len(members))
    result=dict(manifest=data['manifest'],privatePreview=digest(recent_cases.LAST),workedExamples=exercises(work,site,reader),
                changes=changes,examples=tasks,earlierPreview=digest(currentRef),
                treesCompared=len(author),different=differences,checked=check,lessons=examples,siteInputsSame=True,
                links=links,nav=nav,panels=panels,labs=len(lab.expected()),archives=len(archive),locations=locations)
    print(differences,links,locations,flush=True)
    write(work/'graph.json',result)


def search(work):
    site,record,receipt=locate(work)
    for script in ('tool-queues-20261226-titles.mjs','tool-queues-20261226.mjs','lab-directory-20261226.mjs'):
        subprocess.run(['node',HERE/script,work],cwd=ROOT,check=True)
    titles,rebuilt,queries=[read(work/(k+'.json')) for k in ('catalog-title-check','rebuilt-search','checked-queries')]
    assert not titles['exceptions'] and titles['pages']==rebuilt['pages']==560
    assert titles['entry']==rebuilt['entry']==queries['info']['index']
    assert queries['first']==queries['targets']==92 and len(queries['empty'])==3
    assert all(v['manifest']==record['manifest'] for v in (titles,rebuilt,queries['info']))
    assert not queries['changed'],queries['changed']
    sections={}
    for key,stem in checks.items():
        source=HERE/(stem+'.mjs')
        earlier=read(HERE/(references[key]+'.json'))['search']['sections']
        assert earlier['script']==digest(source)
        subprocess.run(['node',source,work],cwd=ROOT,check=True)
        found=read(work/(key+'-sections.json'))
        assert found['commit']==record['source'] and found['manifest']==record['manifest']
        assert found['index']==titles['entry'] and found['script']==digest(source)
        rows=found['rows']
        assert [(v['query'],v['rank'],v['first']) for v in rows]==[
            (v['query'],v['rank'],v['first']) for v in earlier['rows']], key
        sections[key]=dict(script=digest(source),source=stem,observations=rows,
                 changedCounts=[v['query'] for v,was in zip(rows,earlier['rows'],strict=True) if v['hits']!=was['hits']])
    assert sum(len(d['observations']) for d in sections.values())==97
    old=read(build.stage.receipt)['search']['rebuilt']
    differences={k:[old[k],rebuilt[k]] for k in ('bytes','rawBytes','sourceSHA256','parts','entry')
                 if old[k]!=rebuilt[k]}
    differences.update({k:[old[k],rebuilt[k]] for k in ('terms','documents') if old[k]!=rebuilt[k]})
    assert rebuilt['pages']==old['pages']==560
    assert queries['ranks']==before['search']['queries']['ranks']
    probe=HERE/'application-edition-20261227-reader.mjs'
    subprocess.run(['node',probe,work],cwd=ROOT,check=True)
    extra=read(work/'application-sections.json')
    assert extra['commit']==record['source'] and extra['index']==titles['entry']
    assert extra['script']==digest(probe) and extra['manifest']==record['manifest']
    assert len(extra['rows'])==6 and all(q['rank']==1 for q in extra['rows'])
    # Compare every posting to the actual author text, and require the exact serialized
    # hash when using the candidate's section order, in addition to query regression.
    assert extra['rows']==NEW['queries']['extra']['rows']
    probe=HERE/'acoustic-step-20261227.mjs'
    subprocess.run(['node',probe,work],cwd=ROOT,check=True)
    frame=read(work/'steps-sections.json')
    assert frame['manifest']==record['manifest'] and frame['commit']==record['source']
    assert frame['script']==digest(probe) and frame['index']==titles['entry']
    assert frame['rows']==NEW['queries']['sections']['rows'] and len(frame['rows'])==8
    assert all(r['rank']==1 for r in frame['rows'])
    for group,row in sections.items():
        assert row['observations']==NEW['queries']['regression'][group],group
    assert before['searchRegression']==dict(checked=97,matched=96,failed='版本检查 暂存',needsRetest=True)
    assert before['search']['sections']['cards']['observations'][-1]['rank']==0
    for q in ('版本检查 暂存','调用缓存 执行器'):
        row,=[r for r in sections['cards']['observations'] if r['query']==q]
        assert row['rank']==1 and row['first'].endswith('#replay-card-inputs')
    subprocess.run(['node',HERE/'edition-rebuild-20261226-index.mjs',work],cwd=ROOT,check=True)
    evidence=read(work/'semantic.json')
    assert evidence['manifest']==record['manifest'] and evidence['source']==record['source']
    assert evidence['program']==digest(HERE/'edition-rebuild-20261226-index.mjs')
    for k in ['serial','aligned','received']:
        assert evidence[k]['canonical']==evidence['received']['canonical']
    for k in ['aligned','received']:
        assert evidence[k]['sha256']==rebuilt['sourceSHA256'] and evidence[k]['parts']==rebuilt['parts']
        assert evidence[k]['terms']==rebuilt['terms'] and evidence[k]['rawBytes']==rebuilt['rawBytes']
    assert evidence['sections']==rebuilt['documents'] and evidence['pages']==rebuilt['pages']
    assert max(evidence['averageDifferences'])<1e-9
    reader,_=build.locate(work)
    latest=recent_cases.queries(work,record,titles,reader)
    catalog.terms(work,reader,record,titles)
    write(work/'search.json',dict(manifest=record['manifest'],titles=titles,rebuilt=rebuilt,queries=queries,recent=latest,
          equivalentContent=evidence,applications=extra,models=frame,sections=sections,changesFromPrior=differences,byteIdenticalToPrior=not differences))


def finish(work):
    site,record,proof=locate(work)
    result=dict(source=record['source'],manifest=record['manifest'],build=record,program=digest(SELF),uploaded=False)
    for name in ('graph','search','recordings','routes','browser','literals'):
        row=read(work/(name+'.json'))
        assert row['manifest']==record['manifest']
        result[name]=row
    mapped=read(work/'lab-links.json')
    assert mapped['source']==record['source'] and mapped['manifest']==record['manifest']
    assert mapped['program']==digest(HERE/'application-edition-20261227-labs.py')
    assert mapped['withSource']==203 and len(mapped['manual'])==8
    assert mapped['counts']=={'current':2090,'earlier':4,'substitution':3}
    assert mapped['assignments']==2097 and mapped['archiveCount']==200
    result['labRoutes']=mapped
    packing=read(work/'last-pack.json')
    assert packing['source']==record['source'] and packing['private']==record['private']
    assert packing['program']==digest(HERE/'catalog-edition-20261227-tail.py')
    assert sum(packing['added'].values())+packing['extra']['repeated']==packing['extra']['records']
    assert not packing['uploaded'] and not packing['repackedEarlier']
    result['increment']=packing
    scan=result['literals']
    assert scan['program']==digest(HERE/(old+'-literals.py')) and not scan['uploaded']
    assert not (set(scan['matches'])-{'projectOrStage'})
    for this,other in [('outer','files'),('outerBytes','outer_bytes'),('members','members'),('memberBytes','member_bytes'),
                       ('zip','archives'),('nested','nested')]:
        assert scan['counts'][this]==result['recordings']['counts'][other]
    assert result['search']['equivalentContent']['program']==digest(HERE/(old+'-index.mjs'))
    for name,row in record['actions'].items():
        assert digest(work/(name+'.log'))==row['log']
    for key,path in [('reading',old+'-reader.js'),('keyboard',short+'-site.js'),('touch',short+'-touch.js')]:
        out=result['browser']['results'][key]
        assert out['program']==digest(HERE/path)
        for pic in out['pictures']:assert digest(work/pic['file'])==pic['sha256']
    assert build.b.stream_digest(work/'package'/proof['package'])==proof['gzip_sha256']
    assert record['transport']==read(work/'package/transport.json')
    trial=read(work/'initial.json')
    assert trial['source']==record['source'] and trial['manifest']==record['manifest']
    assert trial['script']==digest(HERE/'unified-20261227-first.py') and trial['temporaryReleased']
    assert len(trial['calls'])==5 and sum(i.get('tests',0) for i in trial['calls'])==20
    result['intro']=trial
    result['sharedChecks']=digest(Path(saved.__file__))
    shots={}
    preceding=read(build.stage.receipt)
    assert preceding['source']==record['projection']['base']
    paired={}
    allpics=set()
    result['additional']={}
    for key in ['reading','keyboard','touch',*checks]:
        if key in checks:
            ref=references[key]+'.json'
            before=read(HERE/ref)['browser']
            folder=work/('case-'+key)
            observed=read(folder/(key+'-browser.json'))
            assert observed['manifest']==record['manifest']
            expected='application-edition-20261227-tensor.js' if key=='tensor' else checks[key]+'-browser.js'
            assert observed['program']==digest(HERE/expected)
            result['additional'][key]=observed
        else:
            folder=work
            ref=base+'.json'
            before=read(HERE/ref)['browser']['results'][key]
            observed=result['browser']['results'][key]
        if key=='tensor':
            assert before['program']==digest(HERE/(checks[key]+'-browser.js'))
            assert before['program']!=observed['program']
        else:
            assert before['program']==observed['program']
        old_set={r['file']:r['sha256'] for r in before['pictures']}
        new_set={r['file']:r['sha256'] for r in observed['pictures']}
        assert set(old_set)==set(new_set)
        for item,h in new_set.items():
            assert digest(folder/item)==h
        files={folder/name for name in new_set}
        assert not allpics.intersection(files)
        allpics.update(files)
        different=sorted(k for k in new_set if new_set[k]!=old_set[k])
        shots[key]=dict(previous=ref,proof=digest(HERE/ref),total=len(new_set),different=different)
        last=preceding['additional'][key] if key in checks else preceding['browser']['results'][key]
        pairs={r['file']:r['sha256'] for r in last['pictures']}
        assert pairs.keys()==new_set.keys() and last['program']==observed['program']
        fields='results' if key=='touch' else 'visits'
        paired[key]=dict(compared=len(new_set),statesUnchanged=observed[fields]==last[fields],
                         differences=sorted(name for name,h in new_set.items() if pairs[name]!=h))
    assert len(allpics)==110
    result['comparedToPreceding']=paired
    chart=read(HERE/'plot-labels-20261227.json')['archive']
    for row in result['additional']['package']['visits']:
        assert [s[1] for s in row['states'] if s[0]=='current'].count(chart['current'][:12])==1
    result['updatedBrowserInput']=chart
    result['screens']=shots
    earlier=HERE/'relocation-20261226.json'
    explanation=read(earlier)
    assert scan['review']==read(HERE/'edition-rebuild-20261226.json')['literals']['review']
    assert scan['review']['recordsDigest']==explanation['recordsDigest']
    originals=explanation['filesByKey']
    for key,row in originals.items():
        assert row['bytes']==(site/key).stat().st_size and row['sha256']==digest(site/key)
    items={(row['path'],row['sha256']) for k,row in originals.items() if k.endswith('.zip')}
    copy,header=build.locate(work)
    helpfile=copy/'docs/.vitepress/recorded-paths.json'
    assert {(i['path'],i['hash']) for i in read(helpfile)}==items
    assert len(originals)==37 and len(read(helpfile))==len(items)==24
    result['recordedPaths']=dict(inventory=digest(earlier),hints=digest(helpfile),files=len(originals),
                                 archived=len(items),unchanged=True,historicalPathsPresent=True)
    result['capacity']=capacity(work,copy,site,packing,proof)
    history=read(work/'history-scan.json')
    assert history['program']==digest(HERE/'catalog-edition-20261227-history.py')
    assert len(history['sampleSources']['byAudioDigest'])==29
    assert history['sampleSources']['uniqueLessonImages']==128
    assert history['source']==record['source'] and history['private']==record['private']
    assert history['objects']==record['projection']['objects']
    assert history['reachable']==record['projection']['reachable']
    assert history['counts']['commit']==record['projection']['commits']
    assert history['currentPaths']==record['projection']['entries']
    assert history['knownFiles']==22 and history['completePCM']==16
    assert history['controls']==result['recordings']['inputs']
    assert not history['uploaded'] and not history['remote']
    assert not any(history[k] for k in ('contactMatches','userDirectoryMatches','originalMatches','pcmMatches'))
    result['historyScan']=history
    sound=read(work/'sound.json')
    assert sound['program']==digest(HERE/'reader-arrows-20261227-sound.py')
    assert sound['source']==record['source'] and sound['manifest']==record['manifest']
    assert not sound['uploaded'] and not sound['played'] and not sound['wavErrors']
    assert sound['prior']==digest(HERE/'media-lookup-20261227-materials.json')
    assert sound['containers']['pk']==scan['counts']['zip']+scan['counts']['nested']
    for ext,n in result['recordings']['extensions'].items():
        assert sound['byExtension'][ext]==n
    result['sound']=sound
    footprint=read(work/'sizes.json')
    assert footprint['source']==record['source'] and footprint['repo']['files']==history['currentPaths']
    assert footprint['program']==digest(HERE/'reader-arrows-20261227-files.py')
    assert footprint['current']==result['graph']['archives'] and footprint['unique']==history['currentObjects']
    assert footprint['earlier']==history['earlierBlobs'] and footprint['unsafe']==0
    size=footprint['uniqueBytes']+footprint['earlierBytes']
    assert size==history['counts']['blob_bytes']
    extract=read(work/'long-zip.json')
    assert extract['base']==digest(HERE/'reader-arrows-20261227-extract.py')
    assert extract['program']==digest(HERE/'catalog-edition-20261227-audit.py')
    assert extract['entries']['files']==1238 and extract['archive']==result['graph']['workedExamples']['cards']
    assert extract['commit']==record['source'] and extract['manifest']==record['manifest'] and extract['released']
    assert extract['entries']['longest']==footprint['deepestPath']
    assert extract['trials']['compact']['complete'] and extract['syntheticRejections']==13
    result['sizeAudit']=footprint
    result['longZip']=extract
    assert result['graph']['workedExamples']['queries']==320
    assert result['graph']['workedExamples']['truncatedRejected']
    result['auditProgram']=digest(HERE/'catalog-edition-20261227-audit.py')
    swipe=read(work/'swipe.json')
    assert swipe['manifest']==record['manifest'] and not swipe['errors']
    assert swipe['program']==digest(HERE/'reader-arrows-20261227-swipe.py')
    assert swipe['browser']==digest(HERE/'reader-arrows-20261227-swipe.js')
    assert len(swipe['visits'])==6 and len(swipe['pictures'])==2
    assert {v['width'] for v in swipe['visits']}=={320,390}
    for pic in swipe['pictures']:
        assert pic['sha256']==digest(work/'swipe'/pic['file'])
    result['swipe']=swipe
    extra=read(work/'application-browser.json')
    assert extra['manifest']==record['manifest'] and not extra['errors']
    assert extra['program']==digest(HERE/'application-reader-20261227-browser.js')
    assert len(extra['visits'])==len(extra['pictures'])==4
    for row in extra['visits']:
        assert row['fromLabDirectory'] and row['answerOpened'] and not row['requests']
        assert len(row['states'])==5 and len(row['lessons'])==4
    for image in extra['pictures']:
        assert digest(work/image['file'])==image['sha256']
    assert record['failedTests']==0 and record['tests']==840 and record['totalTests']==840
    result['applicationBrowser']=extra
    result['fieldReview']=read(HERE/'application-edition-20261227-field.json')
    source=read(HERE/'steps-edition-20261227.json')
    assert digest(HERE/'application-edition-20261227-field.json')==source['build']['projection']['changes']['fieldReview']
    assert result['fieldReview']==read(build.stage.receipt)['fieldReview']
    assert record['projection']['changes']['field_files']==0
    assert digest(HERE/'samples-author-range-20261227.json')==record['projection']['changes']['prefix']
    assert record['projection']['base']==build.stage.prior['source'] and len(record['projection']['pairs'])==16
    matched=result['search']['sections']
    rows=[q for group in matched.values() for q in group['observations']]
    assert len(rows)==97 and sum(q['rank']==1 for q in rows)==96
    third,=[r for r in rows if r['rank']!=1]
    assert third['query']=='每种语言等权' and third['rank']==3 and third['target'].endswith('#query-weights')
    assert all(row['rank']==1 and row['first'].endswith('#replay-card-inputs')
               for row in matched['cards']['observations'] if row['query'] in ('版本检查 暂存','调用缓存 执行器'))
    result['searchRegression']=dict(checked=97,matched=97,first=96,third=third['query'],
                                  previousFailure=read(build.stage.receipt)['searchRegression'],needsRetest=False)
    frame=read(work/'case-acoustic/step-browser.json')
    assert frame['manifest']==record['manifest'] and frame['program']==digest(HERE/'acoustic-step-20261227-browser.js')
    assert not frame['errors'] and len(frame['visits'])==4 and len(frame['pictures'])==8
    for visit in frame['visits']:
        assert visit['previous']==result['graph']['workedExamples']['retired']
        assert visit['zip']==extract['archive'] and not visit['requests'] and len(visit['states'])==32
    for image in frame['pictures']:
        picture=work/'case-acoustic'/image['file']
        assert picture not in allpics and digest(picture)==image['sha256']
    assert frame['visits']==currentRun['browser']['visits']
    result['acousticBrowser']=frame
    result['applicationChecks']=digest(Path(previous.__file__))
    recent_cases.collect(work,result)
    papers=read(work/'paper-links.json')
    assert papers['source']==build.PIN and papers['reader']==record['source']
    assert papers['manifest']==record['manifest'] and papers['entries']==614
    assert papers['program']==digest(HERE/'paper-directory-20261227.py')
    assert papers['checked']['publisher403']==1
    assert papers['rendered']['placements']==462 and sum(papers['rendered']['primary'].values())==152
    result['paperRoutes']=papers
    result['catalogReview']=catalog.collect(work,result)
    credits=read(work/'notices-checked.json')
    assert credits['program']==digest(HERE/'catalog-edition-20261227-notices.py')
    assert credits['commit']==record['source'] and credits['manifest']==record['manifest']
    assert sum(credits['active'].values())==200 and credits['history']==20
    assert not credits['uploaded'] and len(credits['packages'])==63
    result['distributionNotices']=credits
    panels=read(work/'answer-controls.json')
    assert panels['driver']==digest(HERE/'catalog-edition-20261227-practice.py')
    assert panels['browser']==digest(HERE/'catalog-edition-20261227-practice.js')
    assert panels['source']==record['source'] and panels['manifest']==record['manifest']
    assert len(panels['report']['visits'])==34 and not panels['report']['errors']
    assert all(digest(work/p['file'])==p['sha256'] for p in panels['report']['pictures'])
    result['practice']=panels
    companion=HERE/'catalog-edition-20261227-answers.json'
    selected=read(companion)
    assert selected['program']==digest(companion.with_suffix('.py'))
    assert selected['probes']==panels['driver'] and selected['catalog']==panels['catalog']
    assert len(selected['selections'])==17 and not selected['modelsRun']
    live, _=build.locate(work)
    for example in selected['selections']:
        assert digest(live/'docs/zh-cn'/(example['slug']+'.md'))==example['page']
        assert sum(v['slug']==example['slug'] for v in panels['report']['visits'])==2
    result['answerReview']=digest(companion)
    paths=read(work/'prior-links.json')
    assert paths['program']==digest(HERE/'catalog-edition-20261227-paths.py')
    assert paths['source']==record['source'] and paths['manifest']==record['manifest']
    assert paths['links']==870 and paths['catalog']==panels['catalog']
    result['prerequisiteCheck']=paths
    network=read(work/'local-load.json')
    assert network['driver']==digest(HERE/'catalog-edition-20261227-load.py')
    assert network['script']==digest(HERE/'catalog-edition-20261227-load.js')
    assert network['source']==record['source'] and network['manifest']==record['manifest']
    assert network['parts']==result['search']['rebuilt']['parts'] and not network['uploaded']
    result['network']=network
    counts=read(work/'budget-preview.json')
    assert counts['source']==record['source'] and counts['manifest']==record['manifest']
    assert counts['program']==digest(HERE/'budget-display-20261227.js')
    tests=counts['info']
    assert not tests['errors'] and len(tests['results'])==16
    assert all(digest(work/p['file'])==p['sha256'] for p in tests['pictures'])
    assert sum(bool(r['observed']['split']) for r in tests['results'])==13
    assert all(not any(r['preview'][k] for k in ['split','clipped','pageOverflow','tableOverflow','outside'])
               for r in tests['results'])
    result['beforeBudgetRepair']=counts
    result['publicationReady']=False
    write(work/'checked.json',result)
    (work/'checked.json').replace(work/'verified.json')


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    paths=[Path(x).resolve(strict=True) for x in [sys.argv[1],*sys.argv[3:]]]
    {'catalog':catalog.browsers,'new':recent_cases.browsers,'applications':applications,'frames':frames_review,'browser':browser,'graph':graph,'search':search,'finish':finish,'labs':labs,'intro':intro,
     'routes':saved.routes,'recordings':saved.recordings}[sys.argv[2]](*paths)
