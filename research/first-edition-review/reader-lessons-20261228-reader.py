"""Measure one disposable reader tree and its actual distribution, using the frozen author controls."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
NAME='reader-lessons-20261228'
OLD='catalog-edition-20261227'
project=import_module(NAME+'-project')
builder=import_module(NAME+'-build')
ref=import_module(OLD+'-reader')
previous=read(project.stage.receipt)
assert digest(ref.SELF)==previous['program']
author=read(HERE/'endpoints-site-20261228.json')
assert author['program']==digest(HERE/'endpoints-site-20261228.py')
assert not author['uploaded'] and not previous['uploaded']
# Some older entry points set the default inputs when they are first imported.
# Load those before binding all readers to the current checked stage.
for phase in ('sound','swipe','extract'):
    import_module('reader-arrows-20261227-'+phase)
for module in (ref,ref.saved,ref.previous):
    module.build,module.builder=project,builder
locate=ref.locate
audit=import_module(OLD+'-audit')
audit.project=project
check=import_module(OLD+'-cases')
check.project=project
tail=import_module(NAME+'-tail')
http=ref.saved.http


def inspect_archive(work):
    reader,_=project.locate(work)
    tip=read(work/'projection.json')['projection']['source']
    assert project.git(reader,'rev-parse','HEAD').decode().strip()==tip
    if not (work/'last-pack.json').exists():
        tail.test(work,reader)
    if not (work/'sizes.json').exists():
        audit.audit('files',work,[])
    assert read(work/'sizes.json')['source']==tip


def historical(work,voice):
    task=import_module(OLD+'-history')
    assert task.trial is project.trial and task.history is project.history
    assert digest(task.SELF)==previous['historyScan']['program']
    task.project=project
    task.verify(work,voice)


def distribution(work,voice):
    site,record,proof=locate(work)
    for name,fn in [('recordings',lambda:ref.saved.recordings(work,voice)),
                    ('sound',lambda:audit.audit('sound',work,[voice])),
                    ('lab-links',lambda:ref.labs(work)),
                    ('long-zip',lambda:audit.audit('extract',work,[])),
                    ('notices-checked',lambda:import_module(OLD+'-notices').main(work)),
                    ('lab-pair',lambda:check.samples(work,site,project.locate(work)[0],record))]:
        if not (work/(name+'.json')).exists():
            print('checking',name,flush=True)
            fn()
        assert read(work/(name+'.json'))['manifest']==record['manifest']


def graph(work):
    site,record,proof=locate(work)
    pages=site/'pages'
    reader,_=project.locate(work)
    files=project.step.files(reader,record['source'])
    assert project.compare(reader,files,record['source'])==record['difference']
    changed=project.git(ROOT,'diff','--name-only',author['build']['source'],project.PIN,'--',
                        'docs','labs','tests','scripts','publishing','.github','preview.config.mjs',
                        'package.json','package-lock.json')
    assert not changed
    differences=[]
    for key,oid in proof['git_objects'].items():
        if project.git(ROOT,'rev-parse',project.PIN+':'+key).decode().strip()!=oid:differences.append(key)
    assert sorted(differences)==['docs','labs','scripts']
    checked=0
    for name in files:
        if name.startswith('docs/') and name.endswith(('.md','.vue','.mjs')):
            assert (ROOT/name).read_bytes()==(reader/name).read_bytes(),name
            checked+=1
    assert checked>560
    for rel in ('docs/.vitepress/theme/data/catalog.json','docs/.vitepress/zip-sizes.json',
                'docs/.vitepress/theme/utils/handbook-context.mjs','tests/handbook-context.test.mjs',
                'tests/seed-audio.test.mjs','docs/.vitepress/theme/utils/seed-audio.mjs'):
        assert digest(ROOT/rel)==digest(reader/rel)
    for item in author['page']['renders'].values():
        assert digest(reader/item['file'])==item['source']
    names={p.relative_to(pages).with_suffix('').as_posix() for p in (pages/'zh-cn').rglob('*.html')}
    assert len(names)==560
    links=ref.qa.prior.check_links(pages,names)
    assert links==author['page']['links']
    nav=ref.qa.walk_site(pages)
    # The new lessons add five links in the main article text. Removing only
    # those five from a copy must recover the full old four-channel signature.
    added={'course-base-to-assistant':['course-chat-templates-labels','course-learning-from-scores',
                                      'course-lora-low-rank-updates'],
           'course-model-size-openness':['lab-qwen3'],
           'course-choosing-adaptation':['course-prompt-retrieval-finetuning']}
    scope=ref.qa.prior.scope
    items={v['id']:v for v in read(reader/'docs/.vitepress/theme/data/catalog.json') if v['kind']!='navigation'}
    reverse=scope.links_for(pages,items)
    assert sha256(json.dumps(reverse,sort_keys=True).encode()).hexdigest()==nav['sha256']
    for start,ends in added.items():
        for end in ends:reverse[start]['main'].remove(end)
    expected=sha256(json.dumps(reverse,sort_keys=True).encode()).hexdigest()
    assert dict(nav,sha256=expected)==previous['graph']['nav']
    import_module(OLD+'-paths').check(work)
    edges=read(work/'prior-links.json')
    assert edges['links']==870 and edges['signature']==previous['prerequisiteCheck']['signature']
    dirs,archives=ref.lab.archives(site)
    assert len(dirs)==len(archives)==200
    index=read(reader/'docs/.vitepress/zip-sizes.json')
    moved={r['url'] for r in read(site/'manifest.json')['release']}
    assert len(moved)==29 and moved<=archives.keys()
    selected=set()
    totals=Counter()
    for slug in names:
        text=(pages/(slug+'.html')).read_text('utf8')
        items=[url for url in ref.lab.urls(text) if url in archives]
        assert len(items)==text.count('class="zip-space"'),slug
        selected.update(items)
        totals.update('release' if url in moved else 'site' for url in items)
    assert set(archives)==selected
    for file,h in archives.values():
        with ZipFile(file) as archive:
            entries=[p for p in archive.infolist() if not p.is_dir()]
            assert index[h]==dict(download=file.stat().st_size,unpacked=sum(p.file_size for p in entries),files=len(entries))
    examples=ref.exercises(work,site,reader)
    assert examples['queries']==320 and examples['truncatedRejected']
    result=dict(manifest=record['manifest'],source=record['source'],sources=checked,differences=sorted(differences),
                links=links,nav=nav,added=added,priorNavigation=expected,placements=totals,
                archives=len(archives),examples=examples,edges=edges)
    write(work/'graph.json',result)
    print(checked,links,nav['counts'],totals,flush=True)


def search(work):
    site,record,proof=locate(work)
    reader,_=project.locate(work)
    # Rebuild the postings from the isolated reader sources, including the new Lab164 heading.
    tools={}
    for name in ('tool-queues-20261226-titles','tool-queues-20261226','lab-directory-20261226',
                 'model-chapters-20261227','paper-companions-20261227','edition-rebuild-20261226-index'):
        path=HERE/(name+'.mjs')
        target=reader/path.relative_to(ROOT)
        assert digest(target)==digest(path)
        tools[name]=digest(path)
        if name=='lab-directory-20261226':
            # Three query fixtures are intentionally not materialized by sparse checkout.
            plan=read(HERE/'routes-search-cases.json')
            for item in ('routes-search-cases.json','physical-search-20261214.json',plan['baseline']):
                file=HERE/item
                stored=project.git(reader,'show',record['source']+':'+file.relative_to(ROOT).as_posix())
                assert stored==file.read_bytes()
                tools[item]=digest(file)
            subprocess.run(['node',path,work],cwd=ROOT,check=True)
        else:
            subprocess.run(['node',target,work],cwd=reader,check=True)
    titles=read(work/'catalog-title-check.json')
    lookups=read(work/'checked-queries.json')
    index=read(work/'rebuilt-search.json')
    rebuilt=read(work/'semantic.json')
    sections=[read(work/(name+'-terms.json')) for name in ('chapter','companion')]
    assert all(r['manifest']==record['manifest'] for r in [titles,lookups['info'],index,rebuilt,*sections])
    assert not titles['exceptions'] and titles['pages']==index['pages']==560
    assert lookups['first']==lookups['targets']==92 and not lookups['changed']
    assert lookups['ranks']==previous['search']['queries']['ranks'] and len(lookups['empty'])==3
    assert titles['entry']==index['entry']==lookups['info']['index']
    assert all(r['index']==titles['entry'] for r in sections)
    assert [q['rows'] for q in sections]==[q['rows'] for q in author['search']['sections']]
    assert rebuilt['received']['canonical']==rebuilt['serial']['canonical']==rebuilt['aligned']['canonical']
    assert index['sourceSHA256']==rebuilt['aligned']['sha256']==rebuilt['received']['sha256']
    assert index['parts']==rebuilt['received']['parts']==189 and index['documents']==rebuilt['sections']==9674
    assert max(rebuilt['averageDifferences'])<1e-9
    assert rebuilt['received']['canonical']==author['search']['canonical']
    for k in ['terms','documents','pages','parts']:
        assert index[k]==author['search']['rebuilt'][k]
    # Extra queries, including ambiguous terms, use the same version of the client loader.
    for path in ['docs/.vitepress/search-reuse.mjs','docs/.vitepress/search-tokenizer.mjs']:
        assert digest(ROOT/path)==digest(reader/path)
    probe=SELF.with_suffix('.mjs')
    subprocess.run(['node',probe,work],cwd=ROOT,check=True)
    extra=read(work/'lesson-terms.json')
    assert extra['script']==digest(probe) and extra['index']==titles['entry']
    assert extra['manifest']==record['manifest'] and len(extra['rows'])==10
    write(work/'search.json',dict(manifest=record['manifest'],titles=titles,queries=lookups,
        rebuilt=index,sections=sections,equivalentContent=rebuilt,added=extra,drivers=tools))
    print('verified search',titles['pages'],index['documents'],flush=True)


def regression(work):
    site,record,proof=locate(work)
    reader,_=project.locate(work)
    checks={}
    index=read(work/'catalog-title-check.json')['entry']
    for key,stem in ref.checks.items():
        path=HERE/(stem+'.mjs')
        old=previous['search']['sections'][key]
        assert digest(path)==old['script']
        subprocess.run(['node',path,work],cwd=ROOT,check=True)
        current=read(work/(key+'-sections.json'))
        assert current['index']==index and current['manifest']==record['manifest']
        assert current['script']==digest(path)
        prior=old['observations']
        assert [r['query'] for r in prior]==[r['query'] for r in current['rows']]
        changes=[]
        for a,b in zip(prior,current['rows'],strict=True):
            if a!=b:changes.append([a,b])
        checks[key]=dict(script=digest(path),rows=len(prior),digest=digest(work/(key+'-sections.json')),
                         first=sum(r['rank']==1 for r in current['rows']),changes=changes)
    assert sum(v['rows'] for v in checks.values())==97
    write(work/'prior-queries.json',dict(manifest=record['manifest'],groups=checks))
    print('prior queries',sum(v['first'] for v in checks.values()),flush=True)


def test_downloads(work):
    site,record,proof=locate(work)
    reader,_=project.locate(work)
    moved={r['path']:r['name'] for r in read(site/'manifest.json')['release']}
    results={}
    for label,pin,path,folder in [
        ('stock','infilling-ties-20261227','labs/stock-infilling/stock-infilling.zip','stock-infilling'),
        ('clock','stream-endpoints-20261227','labs/seed-audio/seed-audio-v1.zip',''),
        ('last','tail-coverage-20261228','labs/stream-tail/stream-tail.zip','stream-tail')]:
        info=read(HERE/(pin+'.json'))
        archive=site/'release'/moved[path] if path in moved else site/'pages'/path
        assert digest(archive)==info['inputs']['docs/public/'+path]==digest(reader/'docs/public'/path)
        with TemporaryDirectory(dir=work,prefix='lesson-') as d:
            root=Path(d)
            with ZipFile(archive) as z:
                assert not z.testzip()
                for m in z.namelist():
                    assert (root/m).resolve().is_relative_to(root)
                z.extractall(d)
            def call(*args):
                return subprocess.check_output([sys.executable,'-B','-S','-X','utf8',*args],cwd=root/folder,timeout=120)
            if label=='stock':
                before=json.loads(call('verify.py','reference-run'))
                call('run.py','--out','my-run')
                result=json.loads(call('verify.py','my-run'))
                assert before==result==info['report']
            elif label=='clock':
                call('run.py','--out','my-run')
                result=json.loads(call('verify_saved.py','my-run'))
                assert result==json.loads(call('verify_saved.py','reference-run'))==info['experiment']['comparison']
            else:
                call('check.py')
                probe=import_module('tail-coverage-20261228')
                assert digest(probe.SELF)==info['script']
                by_key=lambda r:(r['samples'],r['delay_ms'],r['packet'],r['extend'])
                actual=read(root/folder/'reference.json')
                assert sorted(actual,key=by_key)==sorted([r for r,_ in probe.grid()],key=by_key)
                result={}
                for ending in [False,True]:
                    answer=json.loads(call('run.py','--samples','9001','--packet','uneven','--delay','480',
                                           *(['--extend'] if ending else [])))
                    fields,windows=probe.row(9001,480,'uneven',ending)
                    assert answer.pop('windows')==windows
                    assert all(v==fields[k] for k,v in answer.items())
                    result[str(ending)]=[answer['marker_samples_in_windows'],answer['appended_silence']]
        assert not root.exists()
        results[label]=dict(archive=path,bytes=archive.stat().st_size,checksum=digest(archive),result=result)
    write(work/'replayed.json',dict(manifest=record['manifest'],observed=results))
    print('replayed',list(results),flush=True)


def run_pages(work,cli):
    site,record,proof=locate(work)
    pages=site/'pages'
    reader,_=project.locate(work)
    evidence={}
    for key,fn in [('keyboard',lambda:ref.saved.browser(work,cli)),
                   ('practice',lambda:import_module(OLD+'-practice').audit(work,cli)),
                   ('swipe',lambda:audit.audit('swipe',work,[cli]))]:
        destination={'keyboard':'browser','practice':'answer-controls','swipe':'swipe'}[key]
        if not (work/(destination+'.json')).exists():fn()
        info=read(work/(destination+'.json'))
        assert info['manifest']==record['manifest']
        print(key,flush=True)


def visits(work,cli):
    site,record,proof=locate(work)
    reader,_=project.locate(work)
    older=import_module('budget-display-20261227')
    opening=import_module('endpoints-site-20261228')
    packets=import_module('tail-coverage-20261228')
    pages=site/'pages'
    for fn in [older.JS,opening.JS,packets.JS]:
        assert digest(fn)==digest(reader/fn.relative_to(ROOT))
    for row in (older,opening):
        row.locate=lambda _: (record,site)
    # The original programs each write counts-browser.json. Use separate temporary subdirectories.
    results={}
    for key,program in [('budget',older),('open',opening)]:
        with TemporaryDirectory(dir=work,prefix='visit-') as name:
            tmp=Path(name)
            program.actual(tmp,cli)
            observed=read(tmp/'counts-browser.json')
            assert observed['manifest']==record['manifest'] and observed['browser']==digest(program.JS)
            for pic in observed['visits']['pictures']:
                assert digest(tmp/pic['file'])==pic['sha256']
                file=work/(key+'-'+pic['file'])
                file.write_bytes((tmp/pic['file']).read_bytes())
                assert digest(file)==pic['sha256']
                pic['file']=file.name
            results[key]=observed['visits']
        assert not tmp.exists()
    assert digest(packets.SELF)==read(packets.SELF.with_suffix('.json'))['script']
    tested=packets.browser(work,cli)
    assert tested['manifest']==record['manifest'] and tested['checked']==144
    summary=results['open']
    assert summary['evidence']==author['browser']['visits']['evidence']
    assert summary['cases']==author['browser']['visits']['cases']
    assert summary['tables']==author['browser']['visits']['tables']
    assert summary['reading']==author['browser']['visits']['reading']
    assert all(a['observed']==b['observed'] for a,b in zip(results['budget']['results'],
               read(older.SELF.with_suffix('.json'))['browser']['visits']['results'],strict=True))
    result=dict(manifest=record['manifest'],source=record['source'],visits=results,packets=tested,
        handbook=sum(v['checked'] for v in summary['cases']),
        columns=sum(len(v['observed']['digits']) for v in results['budget']['results']))
    assert result['handbook']==72 and result['columns']==96
    write(work/'lessons.json',result)
    print('exercised',result['handbook'],result['columns'],tested['checked'],flush=True)


def confirm_media(record,history,sound,recordings,footprint):
    assert history['program']==digest(HERE/(OLD+'-history.py'))
    assert history['source']==footprint['source']==sound['source']==recordings['source']==record['source']
    assert history['private']==footprint['private']==record['private']
    assert history['objects']==record['projection']['objects']
    assert history['reachable']==record['projection']['reachable']
    assert history['counts']['commit']==record['projection']['commits']
    assert history['currentPaths']==record['projection']['entries']==footprint['repo']['files']
    assert history['knownFiles']==22 and history['completePCM']==16
    assert history['controls']==recordings['inputs']
    assert not any(history[k] for k in ('contactMatches','userDirectoryMatches','originalMatches',
                                       'pcmMatches','remote','uploaded'))
    assert history['invalidOuterOnly']==previous['historyScan']['invalidOuterOnly']
    assert recordings['matches']==dict(file_hash=0,complete_pcm=0)
    assert not recordings['played'] and not recordings['uploaded']
    assert not sound['uploaded'] and not sound['played'] and not sound['wavErrors']
    assert history['sampleSources']==previous['historyScan']['sampleSources']
    assert footprint['current']==200 and footprint['unique']==history['currentObjects']
    assert footprint['earlier']==history['earlierBlobs'] and footprint['unsafe']==0
    assert footprint['uniqueBytes']+footprint['earlierBytes']==history['counts']['blob_bytes']


def answer_keys(work):
    site,record,proof=locate(work)
    reader,_=project.locate(work)
    module=import_module(OLD+'-answers')
    earlier=read(module.SELF.with_suffix('.json'))
    current=module.solve()
    assert current['program']==digest(module.SELF)==earlier['program']
    assert {k for k in current if current[k]!=earlier[k]}=={'selections'}
    changed=[]
    for i,(row,prior) in enumerate(zip(current['selections'],earlier['selections'],strict=True),1):
        assert row['page']==digest(reader/'docs/zh-cn'/(row['slug']+'.md'))
        if row!=prior:
            assert {k for k in row if row[k]!=prior[k]}=={'page'}
            changed.append(i)
    assert len(current['selections'])==17 and changed==[9,10]
    # These new checks live outside the frozen input. Bind their exact teaching sources
    # and archive bytes to this build before referring to any of their CPU results.
    replay={name:read(HERE/(name+'.json')) for name in
            ['cispo-groups-20261228','latent-rank-20261228']}
    for name,r in replay.items():
        assert (r.get('script') or r.get('test'))==digest(HERE/(name+'.py'))
        assert all(digest(reader/k)==v for k,v in r['pages'].items())
    pieces={'labs/137-cispo-weights/cispo-weights-v2.zip':replay['cispo-groups-20261228']['archive']}
    pieces.update({'labs/latent-index/'+k+'.zip':h for k,h in replay['latent-rank-20261228']['archives'].items()})
    release={r['path']:r['name'] for r in read(site/'manifest.json')['release']}
    for name,h in pieces.items():
        actual=site/'release'/release[name] if name in release else site/'pages'/name
        assert h==digest(reader/'docs/public'/name)==digest(actual)
    write(work/'answer-keys.json',dict(manifest=record['manifest'],source=record['source'],
          matchedArchives=pieces,authorReceipts={k:digest(HERE/(k+'.json')) for k in replay},
          recomputed=current,prior=digest(module.SELF.with_suffix('.json')),changedFiles=changed))
    print('same answers',len(current['selections']),changed,flush=True)


def finish(work):
    site,record,proof=locate(work)
    reader,header=project.locate(work)
    result=dict(source=record['source'],manifest=record['manifest'],build=record,program=digest(SELF),
                uploaded=False,publicationReady=False)
    for key in ('driver','owner','builder'):
        path={'driver':project,'owner':project.stage,'builder':builder}[key]
        assert record[key]==digest(Path(path.__file__))
    for action,item in record['actions'].items():
        assert not item['exit'] and digest(work/(action+'.log'))==item['log']
    assert record['transport']==read(work/'package/transport.json')
    assert record['transport']['local_http_responses']==30 and record['failedTests']==0
    assert record['tests']==844 and record['publishing']==28
    assert project.b.stream_digest(work/'package'/proof['package'])==proof['gzip_sha256']
    assert record['projection']['base']==previous['source'] and len(record['projection']['pairs'])==7
    assert project.git(reader,'rev-parse','HEAD').decode().strip()==record['source']
    # Retain compact data and packet digests. Raw HTML, ZIPs and screenshots stay in the temporary area.
    for stem in ['graph','search','prior-queries','recordings','routes','sound','browser','lessons','replayed',
                 'lab-links','notices-checked','long-zip','lab-pair','swipe','answer-controls','answer-keys']:
        row=read(work/(stem+'.json'))
        assert row['manifest']==record['manifest'],stem
        assert not row.get('uploaded',False)
        if stem=='long-zip':
            assert row['source']=='labs/application-retrieval/application-retrieval.zip'
            assert row['commit']==record['source']
        else:
            assert row.get('source',record['source'])==row.get('commit',record['source'])==record['source']
        result[stem]=row
    assert result['routes']['archives']==171 and not result['routes']['status']['online']
    assert result['routes']['inventory']==previous['routes']['inventory']
    assert result['notices-checked']['downloadLocations']==dict(site=171,attachment=29)
    assert result['notices-checked']['supplements']==previous['distributionNotices']['supplements']
    assert result['lab-links']['assignments']==2097 and result['lab-links']['counts']==previous['labRoutes']['counts']
    assert result['lab-pair']['jsonDigest']==previous['catalogReview']['data']['samples']['jsonDigest']
    assert result['lab-pair']['text']==record['actions']['sample-origins']['log']
    assert result['long-zip']['archive']==result['graph']['examples']['cards']
    assert result['long-zip']['entries']['files']==1238 and result['long-zip']['released']
    assert all(r['complete'] for r in result['long-zip']['trials'].values())
    scan=read(work/'history-scan.json')
    size=read(work/'sizes.json')
    confirm_media(record,scan,result['sound'],result['recordings'],size)
    result['historyScan'],result['sizeAudit']=scan,size
    last=read(work/'last-pack.json')
    assert last['private']==record['private'] and last['source']==record['source']
    assert last['program']==digest(Path(tail.__file__)) and not last['uploaded']
    assert sum(last['added'].values())+last['extra']['repeated']==last['extra']['records']
    result['increment']=last
    result['capacity']=ref.capacity(work,reader,site,last,proof)
    practice=result['answer-controls']
    assert practice['panels']==previous['practice']['panels']
    assert practice['catalog']==result['graph']['edges']['catalog']
    assert len(practice['report']['visits'])==34
    assert len(result['swipe']['visits'])==6
    for name,visits in result['browser']['results'].items():
        assert visits['program']==previous['browser']['results'][name]['program']
        assert not visits['errors']
    shots=[]
    def check_shots(source,directory):
        for r in source['pictures']:
            assert digest(directory/r['file'])==r['sha256']
            shots.append(r['sha256'])
    for item in [*result['lessons']['visits'].values(),practice['report'],*result['browser']['results'].values()]:
        check_shots(item,work)
    check_shots(result['swipe'],work/'swipe')
    result['screens']=len(shots)
    assert result['screens']==33
    assert result['lessons']['packets']['checked']==144
    assert result['lessons']['visits']['open']['evidence']==author['browser']['visits']['evidence']
    result['catalogReview']=dict(manifest=record['manifest'],packageReadback=True,
                                 indexParts=result['search']['rebuilt']['parts'])
    result['references']={name:digest(HERE/name) for name in [
         'catalog-edition-20261227.json','endpoints-site-20261228.json','tail-coverage-20261228.json',
         'budget-display-20261227.json','catalog-edition-20261227-reader.py',
         'opening-site-20261227.js','budget-display-20261227.js','tail-coverage-20261228.js',
         'catalog-edition-20261227-practice.py','catalog-edition-20261227-paths.py',
         'catalog-edition-20261227-cases.py','reader-lessons-20261228-reader.mjs']}
    project.prev.verify(reader,record['source'])
    assert not project.git(reader,'remote')
    write(work/'checked.json',result)
    (work/'checked.json').replace(work/'verified.json')


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    project.repo.last.shell()
    functions={'units':inspect_archive,'history':historical,'files':distribution,'graph':graph,
               'reads':test_downloads,'search':search,'prior':regression,'routes':ref.saved.routes,
               'browser':run_pages,'visits':visits,'keys':answer_keys,'finish':finish}
    functions[sys.argv[1]](*(Path(k).resolve(strict=True) for k in sys.argv[2:]))
