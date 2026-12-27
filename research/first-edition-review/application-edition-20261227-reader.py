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
build=import_module('application-edition-20261227-project')
builder=import_module('application-edition-20261227-build')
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
currentRef=HERE/'application-reader-20261227-retest.json'
originalGraph=read(HERE/'position-check-20261227-offline.json')['graph']
before=read(HERE/'plot-edition-20261227.json')
currentRun=read(currentRef)


def recent_browser(work,cli,case,folder,site,receipt):
    """Run the exact browser programs used with the corresponding authored preview."""
    src=HERE/(checks[case]+'-browser.js')
    reference=read(HERE/(references[case]+'.json'))['browser']
    assert digest(src)==reference['program']
    http=saved.http
    cfg=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=folder.as_posix())
    if case=='positions':
        reader,_=build.locate(work)
        cfg.update(slug='labs/index-pool',recheck=True,
                   evidence=read(reader/'docs/.vitepress/theme/data/indexpool-positions.json'))
    if case=='cards':
        cfg.update(slug='course/15-applications/limited-tools')
    if case=='pixels':
        images=site/'pages/labs/conditional-ddim'
        cfg.update(upload=(images/'S-AE-101-n16-s1-r11-c2s0p1.png').as_posix(),
                   pasted=digest(images/'Z-PIX-c0s1p1.png'),baseline=False)
    code=folder/'inspect.js'
    code.write_text(src.read_text('utf8').replace('__CONFIG__',json.dumps(cfg)),'utf8')
    with http.serve(folder,site/'pages'):
        observed=http.cli_run.exercise(str(cli),code)
    assert not observed['errors'],observed['errors'][:4]
    assert [row['width'] for row in observed['visits']]==[320,390,768,1280]
    for v,earlier in zip(observed['visits'],reference['visits'],strict=True):
        if case=='positions':
            assert v['states']==earlier['states'] and len(v['states'])==7 and v['anchor'] and v['samples']==2
            assert v['offline'] and not v['requests'] and not v.get('failed') and not v['auto']
            assert v['afterClick'] and all(n.startswith('zh-cn_labs_answer-windows.md.') for n in v['afterClick'])
        if case=='cards':
            assert v['states']==earlier['states'] and len(v['states'])==5
            assert v['offline'] and not v['requests'] and v['anchor']
        if case=='pixels':
            assert v['slots']==[514,512,513,515,643,2] and v['controls'] and not v.get('unwantedViewer')
            assert v['file'] and v['hash'] and v['final'] and not v['requests'] and v['offline']
        if case=='gemini':
            assert v['states']==earlier['states'] and len(v['states'])==7 and v['answer'] and v['reset']
            assert len({tuple(x['scores']) for x in v['states']})==6
            assert [r['id'] for r in v['visits']]==[r['id'] for r in earlier['visits']]
        if case=='revisions':
            assert [r['id'] for r in v['visits']]==['da3-version-count','cola-compute']
            assert v['answer'] and v['table']['rows']==3 and v['table']['end'] and v['table']['start']
    for pic in observed['pictures']:
        pic['sha256']=digest(folder/pic['file'])
    assert len(observed['pictures'])==(4 if case=='cards' else 8)
    observed.update(manifest=receipt['manifest'],program=digest(src))
    write(folder/(case+'-browser.json'),observed)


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
    assert updated==currentRun['graph']['versions']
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
    assert len(attached)==10 and attached==currentRun['graph']['chapters']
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
    return dict(attached=attached,cards=digest(card),outputs=text,positions=digest(gate),queries=len(json.loads(raw)['teacher']),
                data=control['data'],totals=out[1:5],plotLabels=plots['labels'],marks=read(reader/marks.with_suffix('.json')),
                script=control['script'],truncatedRejected=True,released=True)


def labs(work):
    task=import_module('application-edition-20261227-labs')
    assert task.git is build.git
    task.project=build
    task.compare(work)


def intro(work):
    task=import_module(base+'-first')
    task.project=build
    task.check(work)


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
                          'paper-depth-anything-3','paper-cola'}
    assert all(set(v)<={'related','sources','sourceChecked'}|({'versions'} if k=='model-gemini' else set())
               for k,v in changed.items())
    source_counts={group:sum(len(v.get('sources',[])) for v in now.values() if v['kind']==group)
                   for group in ['model','course','paper','lab']}
    assert source_counts=={'course':985,'paper':461,'model':455,'lab':360}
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
        if k=='model-smollm':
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
    return dict(downloadChecks=all_exercises,catalog=digest(catalog),oldCatalog=matrix['catalog'],changed=changed,sourceCounts=source_counts,
                controls=len(before_trial['trials']),lab202=prior['graph']['experiment'],matrix=digest(approved),representatives=len(matrix['representatives']),routes=routes,
                exercise=digest(reader/exercise),sample=counts['graph']['sample'])


def graph(work):
    site,data,proof=locate(work)
    root=site/'pages'
    # Compare the private source and candidate at the paths recorded by publishing/prepare.py.
    author={k:build.git(ROOT,'rev-parse',build.PIN+':'+k).decode().strip() for k in proof['git_objects']}
    differences=sorted(k for k,v in author.items() if v!=proof['git_objects'][k])
    assert differences==['docs','labs','scripts'],differences
    reader,header=build.locate(work)
    files=build.step.files(reader,data['source'])
    check=build.compare(reader,files,data['source'])
    assert check==data['difference']
    unchanged=build.git(ROOT,'diff','--name-only',currentRun['build']['source'],build.PIN,'--',
                         'docs','labs','scripts','tests','publishing','.github','package-lock.json','package.json','preview.config.mjs')
    assert not unchanged,unchanged[:300]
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
    assert (nav,links)==tuple(currentRun['graph'][k] for k in ('nav','links'))
    assert nav['from_first']==553 and nav['courses']==180 and nav['parts']==17
    examples=lessons(reader,root)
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
    result=dict(manifest=data['manifest'],privatePreview=digest(currentRef),workedExamples=exercises(work,site,reader),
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
        if key=='cards':
            # Preserve the failure on this version. The search program checks
            # all eight positions before writing a success receipt.
            failure=subprocess.run(['node',source,work],cwd=ROOT,capture_output=True)
            assert failure.returncode==1 and 'AssertionError [ERR_ASSERTION]: 版本检查 暂存' in failure.stderr.decode()
            lines=failure.stdout.decode().strip().splitlines()
            assert len(lines)==len(earlier['rows'])==8
            rows=[]
            for i,(line,was) in enumerate(zip(lines,earlier['rows'],strict=True)):
                query,rank,hits,url=line.rsplit(' ',3)
                assert query==was['query']
                if i==7:
                    assert (query,rank,hits,url)==('版本检查 暂存','0','0','undefined')
                    assert was['rank']==1 and was['first'].endswith('#replay-card-inputs')
                else:
                    assert int(rank)==was['rank']==1 and url==was['first']
                rows.append(dict(query=query,rank=int(rank),hits=int(hits),first=None if url=='undefined' else url))
            sections[key]=dict(script=digest(source),source=stem,observations=rows,
                       changedCounts=[v['query'] for v,was in zip(rows,earlier['rows'],strict=True) if v['hits']!=was['hits']],
                       exit=failure.returncode,passed=False,failedQuery=rows[-1]['query'])
            print('frozen regression',rows[-1],flush=True)
            continue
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
    old=before['search']['rebuilt']
    differences={k:[old[k],rebuilt[k]] for k in ('bytes','rawBytes','sourceSHA256','parts','entry')
                 if old[k]!=rebuilt[k]}
    differences.update({k:[old[k],rebuilt[k]] for k in ('terms','documents') if old[k]!=rebuilt[k]})
    assert rebuilt['pages']==old['pages']==560
    assert queries['ranks']==before['search']['queries']['ranks']
    probe=SELF.with_suffix('.mjs')
    subprocess.run(['node',probe,work],cwd=ROOT,check=True)
    extra=read(work/'application-sections.json')
    assert extra['commit']==record['source'] and extra['index']==titles['entry']
    assert extra['script']==digest(probe) and extra['manifest']==record['manifest']
    assert len(extra['rows'])==6 and all(q['rank']==1 for q in extra['rows'])
    # Compare every posting to the actual author text, and require the exact serialized
    # hash when using the candidate's section order, in addition to query regression.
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
    write(work/'search.json',dict(manifest=record['manifest'],titles=titles,rebuilt=rebuilt,queries=queries,
          equivalentContent=evidence,applications=extra,sections=sections,changesFromPrior=differences,byteIdenticalToPrior=not differences))


def browser(work,cli):
    site,receipt,proof=locate(work)
    reader,_=build.locate(work)
    if not (work/'browser.json').exists():
        saved.browser(work,cli)
    assert read(work/'browser.json')['manifest']==receipt['manifest']
    for k,name in checks.items():
        path=work/('case-'+k)
        path.mkdir(exist_ok=True)
        output=path/(k+'-browser.json')
        if not output.exists():
            print('checking',k,flush=True)
            if k in additional:
                recent_browser(work,cli,k,path,site,receipt)
            else:
                step=import_module(name)
                step.locate=lambda _:locate(work)[:2]
                # Only the reader checkout has the complete set of ZIPs.
                step.ROOT=reader
                if k=='package':
                    # This browser test predates the chart repair. Supply the
                    # checksum of the newly built download after checking both
                    # identities. Never write into the archived prior report.
                    chart=read(HERE/'plot-labels-20261227.json')['archive']
                    path0=HERE/'package-origins-20261227.json'
                    file=site/'release'/Path(chart['path']).name
                    assert digest(file)==chart['current'] and file.stat().st_size==chart['bytes']
                    assert digest(reader/'docs/public'/chart['path'])==digest(file)
                    def actual(source):
                        content=read(source)
                        if source==path0:
                            rows=content['sources']
                            old=rows[file.name]
                            assert old['path']==chart['path'] and old['sha256']==chart['previous']
                            old['sha256']=chart['current']
                            for item in rows.values():
                                assert item['sha256']==digest(reader/'docs/public'/item['path'])
                        return content
                    assert step.read is read
                    try:
                        step.read=actual
                        step.browser(path,cli)
                    finally:
                        step.read=read
                elif k=='tensor':
                    # Keep the previous JS probe intact. Its workbook input now
                    # contains 52 additional byte samples. Check all three counts.
                    old=step.browser_js
                    src=old.read_text('utf8')
                    check="['36 处','n35-response.bin','1 处在内层']"
                    replacement="['88 处','85 份','n35-response.bin','1 处在内层']"
                    assert src.count(check)==1 and digest(old)==read(HERE/(name+'.json'))['browser']['program']
                    probe=SELF.with_name('application-edition-20261227-tensor.js')
                    assert probe.read_text('utf8').strip()==src.replace(check,replacement).strip()
                    step.browser_js=probe
                    try:
                        step.browser(path,cli)
                    finally:
                        step.browser_js=old
                else:
                    step.browser(path,cli)
        info=read(output)
        expected=HERE/('application-edition-20261227-tensor.js' if k=='tensor' else name+'-browser.js')
        assert info['manifest']==receipt['manifest'] and info['program']==digest(expected)
        for pic in info['pictures']:
            assert digest(path/pic['file'])==pic['sha256']


def applications(work,cli):
    site,record,_=locate(work)
    reader,_=build.locate(work)
    app=import_module('application-reader-20261227')
    assert digest(app.SELF)==currentRun['program'] and digest(app.script)==currentRun['browser']['program']
    assert digest(app.script)==digest(reader/app.script.relative_to(ROOT))
    app.locate=lambda w:locate(w)[:2]
    app.ROOT=reader
    app.browser(work,cli)
    check=read(work/'application-browser.json')
    assert check['manifest']==record['manifest']
    for left,right in zip(check['visits'],currentRun['browser']['visits'],strict=True):
        assert left['width']==right['width'] and left['states']==right['states']
        assert left['answerOpened'] and left['fromLabDirectory']
        assert not left['requests'] and left['lessons']==right['lessons']


def capacity(work,reader,site,pack,proof):
    oldpacks=HERE/'edition-local-packs-20261226.json'
    former=read(oldpacks)
    assert pack['previous']==digest(oldpacks) and pack['reusedBoundaries']==len(former['batches'])==17
    packs=[r['pack']['bytes'] for r in former['batches']]
    assert sum(packs)==former['bytes'] and max(packs)==former['maximum']
    packs.append(pack['extra']['bytes'])
    assert max(packs)<2_000_000_000
    stats={k:int(v) for k,v in (line.split(': ') for line in
           build.git(reader,'count-objects','-v').decode().splitlines())}
    assert stats['garbage']==stats['prune-packable']==0
    packed=[p for p in (reader/'.git/objects/pack').glob('*.pack')]
    assert len(packed)==stats['packs']
    files=[p.stat().st_size for p in packed]
    release=[p.stat().st_size for p in (site/'release').rglob('*') if p.is_file()]
    assert len(release)==29 and sum(release)==proof['trees']['release']['bytes']
    assert max(release)<2*1024**3
    assert (work/'package'/proof['package']).stat().st_size==proof['gzip_bytes']
    pages=proof['trees']['pages']['bytes']
    assert pages<10**9
    return dict(sizes=packs,sumOfLocalPacks=sum(packs),largest=max(packs),objects=stats,
                physicalPackLengths=sorted(files),repositoryAbove10GB=sum(files)>10**10,
                pageMarginDecimalGB=10**9-pages,largestReleaseFile=max(release),githubTransfer=False)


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
    assert packing['program']==digest(HERE/'application-edition-20261227-tail.py')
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
    assert len(allpics)==110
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
    assert history['program']==digest(HERE/'reader-arrows-20261227-history.py')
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
    assert extract['program']==digest(HERE/'application-edition-20261227-audit.py')
    assert extract['entries']['files']==1238 and extract['archive']==result['graph']['workedExamples']['cards']
    assert extract['commit']==record['source'] and extract['manifest']==record['manifest'] and extract['released']
    assert extract['entries']['longest']==footprint['deepestPath']
    assert extract['trials']['compact']['complete'] and extract['syntheticRejections']==13
    result['sizeAudit']=footprint
    result['longZip']=extract
    assert result['graph']['workedExamples']['queries']==320
    assert result['graph']['workedExamples']['truncatedRejected']
    result['auditProgram']=digest(HERE/'application-edition-20261227-audit.py')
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
    assert record['failedTests']==0 and record['tests']==823
    result['applicationBrowser']=extra
    result['fieldReview']=read(HERE/'application-edition-20261227-field.json')
    assert digest(HERE/'application-edition-20261227-field.json')==record['projection']['changes']['fieldReview']
    lost=result['search']['sections']['cards']
    assert lost['exit']==1 and not lost['passed']
    result['searchRegression']=dict(checked=97,matched=96,failed=lost['failedQuery'],needsRetest=True)
    result['publicationReady']=False
    write(work/'checked.json',result)
    (work/'checked.json').replace(work/'verified.json')


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    paths=[Path(x).resolve(strict=True) for x in [sys.argv[1],*sys.argv[3:]]]
    {'applications':applications,'browser':browser,'graph':graph,'search':search,'finish':finish,'labs':labs,'intro':intro,
     'routes':saved.routes,'recordings':saved.recordings}[sys.argv[2]](*paths)
