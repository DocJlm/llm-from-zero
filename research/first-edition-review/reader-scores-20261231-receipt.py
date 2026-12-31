"""Verify the new staged site, explicitly distinguishing independent delta checks from its borrowed history."""
from importlib import import_module
from hashlib import sha256
from pathlib import Path
import json
import sys
from unittest.mock import patch
from part17_reader_zip import ROOT,HERE,read,write,digest

SELF=Path(__file__).resolve()
probes=import_module('reader-integrated-20261230-browser')
browser,routes=probes.suite,probes.routes
previous=import_module('reader-integrated-20261230-finish')
current=import_module('reader-delivery-20261230-check')
latest_suite=import_module('reader-probes-20261231')
browser_probe=import_module('reader-scores-20261231-browser')
site=browser_probe.site
builder,driver=site.build,site.driver
change=builder.change
git=driver.git
ACTIONS=probes.ACTIONS
OUTPUT=SELF.with_suffix('.json')


def sha(data):
    return sha256(data).hexdigest()


def check_build(data):
    update,build=data['update'],data['build']
    base,tip=update['start'],update['candidate']
    recovered=data['recovery']
    original=change.base.PROOF
    assert data['join']==digest(SELF) and data['probe']==digest(probes.SELF)
    assert data['program']==digest(change.base.SELF)==recovered['program']==update['source']
    assert recovered['source']==digest(change.base.review.NOTE)
    assert recovered==change.receipt['recovery']
    assert recovered['reader']==original['tail']['reader']
    assert base==change.START==change.receipt['update']['candidate']
    assert recovered['reachable']==original['tail']['reachable']
    assert recovered['tree']==original['tail']['tree']
    assert recovered['matched']==1130 and recovered['replaced']==1141
    assert not recovered['independent'] and not recovered['uploaded']
    assert update['private']==change.PIN==build['private']
    assert update['baseObjects']==change.receipt['update']['objects']==140719
    assert update['bytes']>0 and update['packed']['commit']==change.COUNT==15
    assert update['packed']==update['extended'] and update['transportBase']==base
    assert sum(update['packed'].values())==update['received']==update['objects']-update['baseObjects']
    assert update['scan']==dict(bytes=6642114,objects=84,members=0,new_handoffs=4,mentions=152,field_files=0,statuses=84)
    assert update['field']==[] and update['additional']==4
    for report in [data,build,update]:
        assert report['borrowedBase'] and report['independentDelta'] and not report['uploaded'] and not report['fullIndependent']
    assert build['source']==tip==update['pairs'][-1][1]=='5ae2b2eb1316829c634514e70e133e3ecf000746'
    assert update['received']==171 and update['bytes']==1256190 and update['objects']==140890
    assert update['commits']==change.EXPECTED+len(update['pairs'])==2318
    assert update['extended']['blob']==84 and update['extended']['tree']>0
    assert sum(update['extended'].values())+update['baseObjects']==update['objects']
    assert update['pairs'][-1]==[change.PIN,tip]
    assert update['blocked']==34 and update['stillAbsent']==12262 and not update['uploaded']
    assert update['table']==change.run.edition['update']['table']
    assert update['program']==digest(change.SELF)==build['selection']['driver']
    assert [a for a,b in update['pairs']]==git(ROOT,'rev-list','--reverse',change.FIRST+'..'+change.PIN).decode().splitlines()
    assert build['selection']['records']==driver.old['build']['selection']['records']
    spec=build['additional']
    assert spec['source']==tip and len(spec['inputs'])==4 and spec['bytes']==43044
    assert spec['selected']==build['selection']['files']['selected']+4>11002
    assert build['driver']==digest(builder.SELF) and not build['uploaded'] and build['independentDelta']
    assert set(build['lessonSources'])=={'labs/20-text-tokenization/text_tokenization.py','labs/21-language-objectives/language_objectives.py'}
    assert all(sha(git(ROOT,'show',change.PIN+':'+n))==h for n,h in build['lessonSources'].items())
    assert build['tests']==1231 and build['publishing']==41 and build['installed']==249
    assert set(build['actions'])==set(change.receipt['build']['actions'])|{'archive-fixtures','notices-index'}
    msg=build['messages']
    assert msg['commit']==tip and msg['members']==71 and msg['fromGit']==[] and not msg['model']
    assert msg['archive']==update['packages'][change.companion.STUDY]['current']
    identity=read(HERE/'message-visibility-20261228.json')
    assert msg['runs']==identity['runs'] and msg['revalidation']==identity['revalidation'] and msg['released']
    assert sorted(v['unchanged'] for v in update['packages'].values())==[4,1057]
    for path,row in update['packages'].items():
        assert row['current']==sha(git(ROOT,'show',change.FIRST+':docs/public/'+path))
        assert row['current']==sha(git(ROOT,'show',change.PIN+':docs/public/'+path))
    for action,row in build['actions'].items():
        assert row['exit']==0 and row['tip']==tip
        if row['program']!=build['driver']:
            assert action in builder.EARLY and row['program']==builder.FIRST_DRIVER
    checked=build['transport']
    prepared=checked['prepared']
    manifest=build['manifest']
    assert checked['read_back']==prepared['tree_deployed'] and checked['local_http_responses']==30
    assert checked['transferred']==prepared['gzip_bytes']+prepared['trees']['release']['bytes'] and prepared['gzip_bytes']>0
    assert prepared['excluded']==driver.latest['build']['transport']['prepared']['excluded']
    assert prepared['tree_deployed']['files']+len(prepared['excluded'])==data['pages']['files']
    assert prepared['tree_deployed']['bytes']+sum(n for n,_ in prepared['excluded'].values())==data['pages']['siteBytes']
    assert prepared['trees']['release']['files']==29
    assert not checked['uploaded'] and not prepared['uploaded'] and prepared['rehearsal']
    assert prepared['commit']==tip and prepared['manifest_sha256']==manifest
    records=prepared['records']
    assert checked['tests']==41 and records['version']=='reader'
    assert records['experimentPaths']==4205 and records['profilePaths']==346
    assert [(r['location'],r['members']) for r in records['archives']]==[('pages',3),('release',6),('pages',25)]
    assert records['profileTable']==change.base.review.CHART
    assert records['recordTable']==driver.p.a.v.PIN
    pages,search,route=data['pages'],data['search'],data['routes']
    assert pages['manifest']==search['manifest']==route['manifest']==manifest
    assert pages['source']==route['source']==tip and pages['script']==search['driver']==digest(site.SELF)
    assert search['script']==digest(site.old.SELF)
    assert pages['siteBytes']==prepared['trees']['pages']['bytes'] and pages['releaseBytes']==prepared['trees']['release']['bytes']
    assert pages['zipCRC']==201 and pages['placements']==dict(site=383,release=67) and len(pages['new'])==16 and not pages['catalogChanges']
    assert pages['links']['links']>=334811 and pages['links']['with_fragment']>=12044 and pages['nav']['courses']==180
    assert pages['zipBytes']==882863663 and pages['releaseBytes']==738928433
    assert prepared['repository']['routes']>=825 and not prepared['repository']['fixed_revisions']
    assert manifest!=change.receipt['build']['manifest'] and manifest==checked['prepared']['manifest_sha256']
    tests=data['policies']
    assert tests['script']==digest(SELF.with_name('reader-integrated-20261230-policies.py'))
    assert tests['manifest']==manifest and tests['commit']==tip and tests['private']==change.PIN
    assert not tests['uploaded'] and tests['checks']['reader']==dict(rehearsal=records,release=records)
    assert tests['checks']['author']==dict(rehearsal=dict(records,version='author'),release='reader-required')
    audit=data['coverage']
    assert audit['program']==digest(SELF.with_name('reader-scores-20261231-goals.py'))
    assert audit['manifest']==manifest and audit['source']==tip
    assert audit['review']['table']==digest(HERE/'course-goals-20261230.json')
    assert audit['review']['ledgers']==110 and audit['review']['evidence']==220
    assert audit['review']['courses']==180 and audit['review']['goals']==906
    assert len(audit['review']['changed'])==16 and audit['review']['changedGoals']==56
    assert audit['profile']['states']==108 and len(audit['profile']['links'])==2 and len(audit['profile']['visits'])==4
    assert all(row['author']!=row['reader'] for row in audit['identities'].values()) and len(audit['identities'])==2
    addresses=data['addresses']
    assert addresses['manifest']==manifest and addresses['driver']==digest(SELF.with_name('reader-delivery-20261230-http.py'))
    local=addresses['result']
    assert local['commit']==tip and local['transport']==prepared['gzip_sha256'] and not local['online']
    assert local['checks']==sum(local['counts'].values())>=560 and sum(local['bytes'].values())>0
    assert local['counts']['search_part']==search['rebuilt']['parts'] and local['checker']==sha(git(ROOT,'show',change.PIN+':publishing/check_site.py'))
    access=data['served']
    assert access['driver']==digest(SELF.with_name('reader-delivery-20261230-http.py'))
    assert access['source']==tip and access['manifest']==manifest and not access['online']
    assert access['tree']==checked['read_back'] and access['clean']==561
    assert access['paths']==sum(access['files'].values())==prepared['tree_deployed']['files'] and access['files']['.zip']==172
    sizes=data['sizes']
    assert sizes['manifest']==manifest and sizes['source']==tip and not sizes['uploaded']
    assert sizes['program']==digest(SELF.with_name('reader-integrated-20261230-sizes.py'))
    assert sizes['script']==digest(SELF.with_name('reader-integrated-20261230-sizes.js'))
    assert sizes['scripts']==access['files']['.js'] and sizes['over500000']>0
    assert len(sizes['visits'])==8 and {(q['width'],q['slug']) for q in sizes['visits']}=={
        (w,slug) for w in (320,1280) for slug in sizes['pages']}
    assert all(not q['fullRequest'] and q['pageChunks']==[sizes['pages'][q['slug']]['lean']]
               and q['overflow']<=1 for q in sizes['visits'])
    transitions=[q['change'] for q in sizes['visits'] if q['change']]
    assert len(transitions)==2 and all(not c['initialFetch'] and sizes['pages'][c['to']]['full'] in c['loaded'] for c in transitions)
    assert route['counts']==dict(related=2515,prerequisite=870,code=314)
    assert pages['pages']==prepared['site']['pages']==search['titles']['pages']==560
    assert sum(pages['sources'].values())==2309 and sum(v['authored'] for v in pages['panels']['categories'].values())==2996
    assert len(pages['revised'])==92 and len(pages['widgets'])==19
    assert {k:r['anchors'] for k,r in pages['revised'].items()}==site.additions()
    assert pages['checksums']==sha(git(ROOT,'show',change.PIN+':docs/public/labs/archive-checksums.txt'))==site.BASE['checksums'] and pages['catalog']==sha(git(ROOT,'show',change.PIN+':'+site.earlier.CATALOG))
    assert pages['signature']==site.BASE['signature']!=driver.latest['pages']['signature']
    assert route['entry']==digest(routes.SELF) and route['program']==digest(routes.prior.SELF) and route['metadataGoals']==906
    assert len(route['groups'])==17 and sum(r['lessons'] for r in route['groups'].values())==180
    viewport=data['viewport']
    import_module('reader-viewport-20261231').check(viewport)
    assert viewport['manifest']==manifest and viewport['source']==tip and viewport['private']==change.PIN
    assert all(row['initial']['visible'] for row in viewport['ui']['checks'])
    assert {row['sha'] for row in viewport['items']}=={r['sha256'] for r in data['exercises']['archive']['data']['rows']
              if Path(r['path']).name in ('beat-preservation-workflow-v1.zip','two-counter-score-v2.zip')}
    origin=data['companion']
    assert origin['author']==change.PIN and origin['reader']==tip and origin['manifest']==manifest
    assert origin['program']==digest(SELF.with_name('reader-scores-20261231-browser.py'))
    assert origin['before']=='bae4bb8ab38e84f3afa087773b0d5f029d5d6796'
    assert origin['after']=='b026ff9b59fe5a508deaa720fdb66d1ca133c6aa'
    table=json.loads(git(ROOT,'show',change.PIN+':docs/.vitepress/notice-versions.json'))
    assert (origin['path'],origin['previous'],origin['latest'])==tuple(table[1][k] for k in ('path','previous','current'))
    real=data['downloads']
    assert real['source']==tip and real['manifest']==manifest and not real['uploaded'] and real['released']
    assert real['driver']==digest(SELF.with_name('reader-seventeen-20261230-downloads.py'))
    assert real['script']==digest(SELF.with_name('reader-seventeen-20261230-downloads.js'))
    assert len(real['events'])==6 and sum(e[3] for e in real['events'])==2
    assert {(w,path) for w,path,*_ in real['events']}=={(w,path) for w in (320,1280) for path in change.run.edition['update']['downloads']}
    assert real['received']=={str(w)+'-'+Path(path).name:spec['sha256'] for w in (320,1280) for path,spec in change.run.edition['update']['downloads'].items()}
    assert search['extra']['script']==digest(site.old.EXTRA) and search['extra']['commit']==tip
    assert search['queries']['first']==search['queries']['targets']==92 and not search['titles']['exceptions']
    assert search['rebuilt']['sourceSHA256']==search['semantic']['received']['sha256']
    assert len(search['extra']['seen'])==169 and len(search['extra']['fresh'])==46
    assert all(r['rank']>0 for r in search['extra']['seen'])
    assert all(r['rank']==1 and r['target']==r['first'] for r in search['extra']['fresh'])
    assert {(r['query'],r['first']) for r in search['extra']['fresh']}=={
        (title,'/llm-from-zero/zh-cn/'+slug+'#'+tag) for slug,row in site.additions().items() for tag,title in row.items()} | {('同样填入 10⁻⁸，第一步为什么差了五倍多？','/llm-from-zero/zh-cn/'+probes.LESSON+'#adam-epsilon')}
    current_inputs=read(HERE/'score-counts-20261231-search.json')['after']
    assert search['semantic']['serial']['sha256']==current_inputs['serial']
    assert search['semantic']['sections']==current_inputs['documents']==9910
    latest=search['latest']
    assert latest['commit']==tip and latest['manifest']==manifest and latest['script']==digest(site.EXTRA)
    assert latest['fresh'][-5:]==current_inputs['fresh'] and all(r['rank']==1 for r in latest['fresh'])
    assert len(latest['fresh'])==32 and latest['index']==search['rebuilt']['entry']
    assert pages['notice']==sha(git(ROOT,'show',change.PIN+':docs/public/notices/browser-MIT.txt'))
    extra=data['additional']
    assert extra.keys()==set(current.extra)
    for action,row in extra.items():
        assert row['action']==action and row['manifest']==manifest and row['source']==tip
        assert row['driver']==digest(current.SELF) and not row['uploaded'] and not row['visits']['errors']
        js='browser-notices-20261230-site.js' if action=='versions' else 'batch-perplexity-20261230.js'
        assert row['script']==digest(HERE/js)
        assert all(h==sha(git(ROOT,'show',change.PIN+':'+p)) for p,h in row['inputs'].items())
    versions=extra['versions']
    assert len(versions['visits']['events'])==20 and len(versions['visits']['views'])==26
    assert len(versions['screens'])==4 and len(versions['verified'])==16
    sources={Path(p).name:r['current'] for p,r in update['packages'].items()}
    sources['browser-MIT.txt']=pages['notice']
    assert versions['verified']=={path:sources[key] for _,_,key,path in versions['visits']['downloads']}
    assert sum(h==pages['notice'] for h in versions['verified'].values())==12
    trials=extra['rankings']['visits']['checks']
    assert len(trials)==4 and len(extra['rankings']['screens'])==8
    assert {(r['width'],r['font']) for r in trials}=={(w,f) for w in (320,1280) for f in (17,22)}
    assert all(r['states']==390 and r['swaps']==3 and r['overflow']<=1 for r in trials)
    other=data['laterSizes']
    assert other['program']==digest(SELF.with_name('reader-delivery-20261230-sizes.py'))
    assert all(other[k]==sizes[k] for k in ('source','manifest','private','script','largest','over500000','scripts','uploaded'))
    names={p['path'][5:-3] for p in read(HERE/'batch-perplexity-20261230-search.json')['after']['files']}
    assert set(other['pages'])==names and len(other['visits'])==12
    assert {(v['width'],v['slug']) for v in other['visits']}=={(w,n) for n in names for w in (320,1280)}
    assert all(not q['fullRequest'] and q['pageChunks']==[other['pages'][q['slug']]['lean']]
               and q['overflow']<=1 for q in other['visits'])
    assert set(data['exercises'])=={'prefix','signals','archive'}
    def checked_action(name,js):
        item=data['exercises'][name]
        assert not item['uploaded'] and item['source']==tip and item['manifest']==manifest and item['private']==change.PIN
        assert item['program']==digest(latest_suite.SELF)
        assert item['script']==sha(git(ROOT,'show',change.PIN+':research/first-edition-review/'+js))
        assert not item['data']['errors']
        return item['data']
    prefix=checked_action('prefix','rag-prefix-20261230.js')
    assert len(prefix['checks'])==4 and len(prefix['screens'])==4
    for test in prefix['checks']:
        assert test['returned'] and test['depths']==[1,3] and test['prompt']['visible']
        assert test['prompt']['count']==3 and test['state']['formulas']==44
        assert max(test['prompt']['overflow'],test['state']['page'],test['state']['overflow'])<=1
    signals=checked_action('signals','signal-sources-20261230.js')
    reference=read(HERE/'signal-sources-20261230.json')
    assert all(signals[k]==reference[k] for k in ('visits','exercises','downloads'))
    assert len(signals['visits'])==22 and len(signals['downloads'])==4
    for p in site.ORIGINS:
        assert pages['credits'][p]==sha(git(ROOT,'show',change.PIN+':docs/public/'+p))
    archive=checked_action('archive','archived-notices-20261231.js')
    reference=read(HERE/'archived-notices-20261231.json')
    assert archive['rows']==reference['rows'] and archive['saved']==reference['saved']
    assert len(archive['visits'])==82 and len(archive['saved'])==18
    plan=latest_suite.archive.PLAN
    chart=latest_suite.archive.CHART
    author_plan=git(ROOT,'show',change.PIN+':'+plan)
    assert sha(author_plan)==reference['inputs'][plan]
    before=json.loads(author_plan)
    after=archive['readerPlan']
    assert archive['changes']==latest_suite.compare_plans(before,after,json.loads(git(ROOT,'show',change.PIN+':'+chart)))
    assert archive['planDigest']==update['table']==sha((json.dumps(after,ensure_ascii=False,indent=2)+'\n').encode())
    for alt in [archive,archive['alternate']]:
        assert len(alt['screens'])==4 and not alt['errors']
        assert alt['saved']==reference['saved'] and alt['rows']==reference['rows']
        for obs,prev in zip(alt['visits'],reference['visits'],strict=True):
            assert obs['overflow']<=1 and all(obs[k]==prev[k] for k in ('width','font','mode','name','kind','visible'))
    uploaded_input=data['uploadInput']
    verifier=import_module('reader-scores-20261231-upload')
    assert uploaded_input['program']==digest(verifier.SELF)
    assert uploaded_input['source']==tip and uploaded_input['manifest']==manifest and not uploaded_input['uploaded']
    assert uploaded_input['private']==change.PIN and uploaded_input['tree']==prepared['tree_deployed']
    assert uploaded_input['excluded']==sorted(prepared['excluded']) and uploaded_input['tar']['flags']==verifier.FLAGS
    assert uploaded_input['pins']==verifier.declarations(ROOT/'.github/workflows/pages.yml',False)
    assert uploaded_input['tar']['sampleIncluded']==4 and uploaded_input['tar']['sampleExcluded']==5
    graph=data['graph']
    assert graph['program']==digest(SELF.with_name('reader-scores-20261231-coverage.py'))
    assert graph['mappings']==digest(SELF.with_name('reader-scores-20261231-pairings.json'))
    assert graph['reference']==digest(HERE/'approved-models-20261227.json')
    assert graph['source']==tip and graph['private']==change.PIN and graph['manifest']==manifest and not graph['uploaded']
    assert graph['groups']==read(HERE/'approved-models-20261227.json')['counts'] and len(graph['groups'])==29
    assert all(graph['modelLinks'][kind]==103 for kind in ('paper','course','lab'))
    assert not graph['unreachable'] and graph['depth']=={'0':180,'1':373}
    assert graph['articles']==dict(course=180,paper=152,lab=117,model=103,resource=1)
    assert len(graph['paperLinks'])==152 and sum(t[0]=='manual' for t in graph['paperLinks'].values())==7
    audio=data['audio']
    assert audio['source']==tip and audio['manifest']==manifest and audio['private']==change.PIN
    assert audio['program']==digest(SELF.with_name('reader-scores-20261231-audio.py'))
    assert not audio['played'] and not audio['uploaded'] and audio['controls']==16
    assert audio['blocked']==34 and audio['excludedLab114']==2 and audio['matches']==0
    assert audio['asrPositions']==24 and audio['containers']['zip']>=201
    for key in ('pages','release'):
        assert all(prepared['trees'][key][k]==n for k,n in audio['inventory'][key].items())
    assert int(audio['depth']['0'])==pages['files']+29
    page_test=data['scores']
    assert page_test['manifest']==manifest and page_test['source']==tip and page_test['private']==change.PIN
    assert not page_test['uploaded'] and not page_test['report']['errors']
    assert page_test['program']==digest(browser_probe.SELF) and page_test['script']==digest(browser_probe.SELF.with_suffix('.js'))
    windows=page_test['report']['cases']
    assert len(windows)==4 and {(v['width'],v['font']) for v in windows}=={(w,n) for w in (320,1280) for n in (17,22)}
    for case in windows:
        assert case['trials']==9 and case['overflow']<=1
        assert len(case['found'])==5 and {t['id'] for t in case['found']}=={
            'score-counts','first-log-setting','log-in-kernel','window-holes','unused-position-rows'}
        for result in case['found']:
            assert result['heading']['visible'] and result['heading']['size']==str(case['font'])+'px'
            assert any(hit['query']==result['query'] and hit['first'].endswith('#'+result['id']) for hit in latest['fresh'])
    return tip,manifest



def check(data):
    # Run the unchanged 52 browser assertions, with this edition's build preconditions.
    assert data['browserBasis']==digest(previous.SELF)==change.receipt['browserBasis']
    with patch.multiple(previous,check_build=check_build,site=site,change=change):
        previous.check(data)


def finish(work):
    repo,build,stage=site.locate(work,True)
    update=read(work/'update.json')
    extra=read(work/'additional.json')
    for path,value in extra['inputs'].items():
        assert digest(repo/path)==value==sha(git(repo,'show',build['source']+':'+path))
    assert extra==build['additional']
    driver.prev.verify(repo,build['source'])
    assert not git(repo,'remote') and not git(work/'view.git','remote')
    assert driver.trial.summary(driver.p.repo.reachable(repo,build['source']))==update['reachable']
    change.paired(work)
    packs={builder.h.b.stream_digest(p):p for p in (work/'incoming.git/objects/pack').glob('*.pack')}
    assert set(packs)=={update['pack']}
    assert digest(packs[update['pack']].with_suffix('.idx'))==update['index']
    assert packs[update['pack']].stat().st_size==update['bytes']
    assert read(work/'previous.json')==driver.prior
    assert not git(work/'delta.git','remote')
    for key,row in build['actions'].items():
        assert row['log']==digest(work/(key+'.log'))
    for f in [stage/'manifest.json']:
        assert digest(f)==build['manifest']
    reports={}
    for name in ACTIONS:
        item=read(work/('browser-'+name+'.json'))
        folder=work/'output/playwright'/name
        assert item['screens']=={p.name:digest(p) for p in folder.glob('*.png')}
        if name=='lessons':
            for pic in item['visits']['answers']['pictures']:
                assert digest(work/pic['file'])==pic['sha256']
        reports[name]=item
    assert not git(work/'screened.git','remote')
    for name,checksum in read(work/'current-goals.json')['profile']['screens'].items():
        assert digest(work/'output/playwright/profile-rates'/name)==checksum
    extras={}
    for action in current.extra:
        row=read(work/('additional-'+action+'.json'))
        folder=work/'output/playwright'/action
        assert row['screens']=={f.name:digest(f) for f in folder.glob('*.png')}
        assert all(digest(folder/k)==h for k,h in row['verified'].items())
        extras[action]=row
    assert read(work/'continuation.json')=={k:change.last.receipt['update'][k] for k in read(work/'continuation.json')}
    assert read(work/'latest.json')=={k:change.receipt['update'][k] for k in read(work/'latest.json')}
    assert read(work/'score-history.json')=={k:update[k] for k in read(work/'score-history.json')}
    cases={}
    for name in ('archive','prefix','signals'):
        row=read(work/('checked-'+name+'.json'))
        folder=work/('checked-'+name)/'output/playwright'
        detail=row['data']
        if name!='signals':
            assert detail['screens']=={p.name:digest(p) for p in folder.glob('*.png')}
        if name=='archive':
            plan=repo/latest_suite.archive.PLAN
            assert detail['planDigest']==digest(plan)==update['table'] and detail['readerPlan']==read(plan)
            for root,obs in [(folder,detail),(work/'checked-archive/reader/output/playwright',detail['alternate'])]:
                assert obs['screens']=={p.name:digest(p) for p in root.glob('*.png')}
                assert all((root/key).read_bytes()==(repo/'THIRD_PARTY_NOTICES.md').read_bytes() for key in obs['saved'])
        if name=='signals':
            assert all(digest(folder/key)==h for key,h in detail['downloads'].items())
        cases[name]=row
    companion=read(work/'reader-companion.json')
    assert digest(work/'output/playwright/notices/renamed.zip')==companion['previous']
    assert digest(stage/'release'/Path(companion['path']).name)==companion['latest']
    viewport=read(work/'viewport.json')
    for prop in ('pictures','files'):
        for k,h in viewport[prop].items():
            assert Path(k).name==k and digest(work/'full-viewport/output/playwright'/k)==h
    data=dict(exercises=cases,companion=companion,viewport=viewport,additional=extras,
              laterSizes=read(work/'updated-sizes.json'),browserBasis=digest(previous.SELF),
              program=digest(change.base.SELF),probe=digest(probes.SELF),join=digest(SELF),update=update,
              recovery=read(work/'screened.json'),build=build,sizes=read(work/'sizes.json'),
              policies=read(work/'policies.json'),coverage=read(work/'current-goals.json'),
              addresses=read(work/'addresses.json'),served=read(work/'served.json'),
              downloads=read(work/'download-check.json'),
              pages=read(work/'pages.json'),search=read(work/'delivery-search.json'),routes=read(work/'routes.json'),browser=reports,
              graph=read(work/'reader-coverage.json'),uploadInput=read(work/'upload-input.json'),scores=read(work/'reader-scores.json'),audio=read(work/'checked-audio.json'),borrowedBase=True,fullIndependent=False,independentDelta=True,uploaded=False)
    check(data)
    report=json.dumps(data,ensure_ascii=False)
    assert work.name not in report and work.parent.name not in report
    assert not change.base.m.fields.matches(report.encode(),change.base.m.fields.patterns(work/'view.git'))
    return data


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    if len(sys.argv)==1:
        data=read(OUTPUT)
        assert data['released'] and data['removedBytes']>0 and data['removedFiles']>0
        check(data)
    else:
        view,_=change.base.reopen(sys.argv[1])
        data=finish(view.parent)
        assert not OUTPUT.exists()
        with OUTPUT.open('x',encoding='utf8',newline='\n') as archive:
            json.dump(dict(data,released=False),archive,ensure_ascii=False,indent=2,allow_nan=False)
            archive.write('\n')
        print('held',digest(OUTPUT),flush=True)
