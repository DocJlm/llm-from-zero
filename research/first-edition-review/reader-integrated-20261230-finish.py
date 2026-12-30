"""Join independent observations for one physical site and check the resulting receipt offline."""
from importlib import import_module
from hashlib import sha256
from pathlib import Path
import json
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

SELF=Path(__file__).resolve()
probes=import_module('reader-integrated-20261230-browser')
browser,routes,site=probes.suite,probes.routes,probes.site
builder,driver=site.build,site.driver
change=builder.change
git=driver.git
ACTIONS=probes.ACTIONS
OUTPUT=HERE/'reader-integrated-20261230.json'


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
    assert recovered['reader']==base==original['tail']['reader']==change.START
    assert recovered['reachable']==original['tail']['reachable']
    assert recovered['tree']==original['tail']['tree']
    assert recovered['matched']==1130 and recovered['replaced']==1141
    assert not recovered['independent'] and not recovered['uploaded']
    assert update['private']==change.PIN==build['private']
    assert update['objects']==140399 and update['baseObjects']==recovered['objects']==140281
    assert update['transportBase']==change.run.TIP and update['bytes']==19444844
    assert update['packed']==dict(tree=8929,blob=1237,commit=2280)
    assert sum(update['packed'].values())==update['received']==12446
    assert update['scan']['field_files']==update['scan']['members']==0
    assert update['scan']['new_handoffs']==update['additional']==2
    assert update['scan']['mentions']==76 and update['scan']['objects']==57
    assert data['borrowedBase'] and not data['uploaded'] and not data['fullIndependent']
    assert update['independentDelta'] and update['borrowedBase'] and not update['fullIndependent']
    assert build['source']==tip=='0f6ffe9a8a10ba31ce88ece7f45ba8239e161063'
    assert update['commits']==change.EXPECTED+len(update['pairs'])==2280
    assert update['extended']==dict(tree=52,blob=57,commit=9)
    assert sum(update['extended'].values())+update['baseObjects']==update['objects']
    assert update['pairs'][-1]==[change.PIN,tip]
    assert update['blocked']==34 and update['stillAbsent']==12262 and not update['uploaded']
    assert update['table']==change.run.edition['update']['table']
    assert update['program']==digest(change.SELF)==build['selection']['driver']
    assert [a for a,b in update['pairs']]==git(ROOT,'rev-list','--reverse',change.FIRST+'..'+change.PIN).decode().splitlines()
    assert build['selection']['records']==driver.old['build']['selection']['records']
    spec=build['additional']
    assert spec['source']==tip and len(spec['inputs'])==4 and spec['bytes']==43044
    assert spec['selected']==build['selection']['files']['selected']+4==10950
    assert build['driver']==digest(builder.SELF) and not build['uploaded'] and build['borrowedBase']
    assert build['tests']==1211 and build['publishing']==33 and build['installed']==249
    assert set(build['actions'])==set(change.run.edition['build']['actions'])|{'profiles'}
    for row in build['actions'].values():
        assert row['exit']==0 and row['tip']==tip and row['program']==build['driver']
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
    assert checked['tests']==33 and records['version']=='reader'
    assert records['experimentPaths']==4205 and records['profilePaths']==346
    assert [(r['location'],r['members']) for r in records['archives']]==[('pages',3),('release',6),('pages',25)]
    assert records['profileTable']==change.base.review.CHART
    assert records['recordTable']==driver.p.a.v.PIN
    pages,search,route=data['pages'],data['search'],data['routes']
    assert pages['manifest']==search['manifest']==route['manifest']==manifest
    assert pages['source']==route['source']==tip and pages['script']==search['script']==digest(site.SELF)
    assert pages['siteBytes']==prepared['trees']['pages']['bytes'] and pages['releaseBytes']==prepared['trees']['release']['bytes']
    assert pages['zipCRC']==201 and pages['placements']==dict(site=383,release=67) and len(pages['new'])==8 and pages['catalogChanges']==[409,1204]
    assert pages['links']==dict(links=334811,with_fragment=12044) and pages['nav']['courses']==180
    assert manifest=='654ce9e6e3f1689fb4201c18721da8491e6f0e77f035ffa3671a5c013ba0bc78'
    assert prepared['repository']['routes']==825 and not prepared['repository']['fixed_revisions']
    assert checked['transferred']==1000313115 and prepared['gzip_bytes']==261384682
    assert prepared['tree_deployed']['files']==6259 and prepared['tree_deployed']['bytes']==774272746
    tests=data['policies']
    assert tests['script']==digest(SELF.with_name('reader-integrated-20261230-policies.py'))
    assert tests['manifest']==manifest and tests['commit']==tip and tests['private']==change.PIN
    assert not tests['uploaded'] and tests['checks']['reader']==dict(rehearsal=records,release=records)
    assert tests['checks']['author']==dict(rehearsal=dict(records,version='author'),release='reader-required')
    audit=data['coverage']
    assert audit['program']==digest(SELF.with_name('reader-integrated-20261230-goals.py'))
    assert audit['manifest']==manifest and audit['source']==tip
    assert audit['review']['table']==digest(HERE/'course-goals-20261230.json')
    assert audit['review']['ledgers']==110 and audit['review']['evidence']==220
    assert audit['review']['courses']==180 and audit['review']['goals']==906
    assert len(audit['review']['changed'])==4 and audit['review']['changedGoals']==9
    assert audit['profile']['states']==108 and len(audit['profile']['links'])==2 and len(audit['profile']['visits'])==4
    assert all(row['author']!=row['reader'] for row in audit['identities'].values()) and len(audit['identities'])==2
    addresses=data['addresses']
    assert addresses['manifest']==manifest and addresses['driver']==digest(SELF.with_name('reader-integrated-20261230-addresses.py'))
    local=addresses['result']
    assert local['commit']==tip and local['transport']==prepared['gzip_sha256'] and not local['online']
    assert local['checks']==sum(local['counts'].values())==765 and sum(local['bytes'].values())==335900331
    assert local['counts']['search_part']==195 and local['checker']==sha(git(ROOT,'show',change.PIN+':publishing/check_site.py'))
    access=data['served']
    assert access['driver']==digest(SELF.with_name('reader-integrated-20261230-served.py'))
    assert access['source']==tip and access['manifest']==manifest and not access['online']
    assert access['tree']==checked['read_back'] and access['clean']==561
    assert access['paths']==sum(access['files'].values())==6259 and access['files']['.zip']==172
    sizes=data['sizes']
    assert sizes['manifest']==manifest and sizes['source']==tip and not sizes['uploaded']
    assert sizes['program']==digest(SELF.with_name('reader-integrated-20261230-sizes.py'))
    assert sizes['script']==digest(SELF.with_name('reader-integrated-20261230-sizes.js'))
    assert sizes['scripts']==1375 and sizes['over500000']==17
    assert len(sizes['visits'])==8 and {(q['width'],q['slug']) for q in sizes['visits']}=={
        (w,slug) for w in (320,1280) for slug in sizes['pages']}
    assert all(not q['fullRequest'] and q['pageChunks']==[sizes['pages'][q['slug']]['lean']]
               and q['overflow']<=1 for q in sizes['visits'])
    transitions=[q['change'] for q in sizes['visits'] if q['change']]
    assert len(transitions)==2 and all(not c['initialFetch'] and sizes['pages'][c['to']]['full'] in c['loaded'] for c in transitions)
    assert route['counts']==dict(related=2515,prerequisite=870,code=314)
    assert pages['pages']==prepared['site']['pages']==search['titles']['pages']==560
    assert sum(pages['sources'].values())==2309 and sum(v['authored'] for v in pages['panels']['categories'].values())==2985
    assert len(pages['revised'])==92 and len(pages['widgets'])==15
    assert {k:r['anchors'] for k,r in pages['revised'].items()}==site.additions()
    assert pages['checksums']==site.BASE['checksums'] and pages['catalog']==sha(git(ROOT,'show',change.PIN+':'+site.earlier.CATALOG))
    assert pages['signature']!=driver.latest['pages']['signature']
    assert route['entry']==digest(routes.SELF) and route['program']==digest(routes.prior.SELF) and route['metadataGoals']==906
    assert len(route['groups'])==17 and sum(r['lessons'] for r in route['groups'].values())==180
    real=data['downloads']
    assert real['source']==tip and real['manifest']==manifest and not real['uploaded'] and real['released']
    assert real['driver']==digest(SELF.with_name('reader-seventeen-20261230-downloads.py'))
    assert real['script']==digest(SELF.with_name('reader-seventeen-20261230-downloads.js'))
    assert len(real['events'])==6 and sum(e[3] for e in real['events'])==2
    assert {(w,path) for w,path,*_ in real['events']}=={(w,path) for w in (320,1280) for path in change.run.edition['update']['downloads']}
    assert real['received']=={str(w)+'-'+Path(path).name:spec['sha256'] for w in (320,1280) for path,spec in change.run.edition['update']['downloads'].items()}
    assert search['extra']['script']==digest(site.EXTRA) and search['extra']['commit']==tip
    assert search['queries']['first']==search['queries']['targets']==92 and not search['titles']['exceptions']
    assert search['rebuilt']['sourceSHA256']==search['semantic']['received']['sha256']
    assert len(search['extra']['seen'])==169 and len(search['extra']['fresh'])==46
    assert all(r['rank']>0 for r in search['extra']['seen'])
    assert all(r['rank']==1 and r['target']==r['first'] for r in search['extra']['fresh'])
    assert {(r['query'],r['first']) for r in search['extra']['fresh']}=={
        (title,'/llm-from-zero/zh-cn/'+slug+'#'+tag) for slug,row in site.additions().items() for tag,title in row.items()} | {('同样填入 10⁻⁸，第一步为什么差了五倍多？','/llm-from-zero/zh-cn/'+probes.LESSON+'#adam-epsilon')}
    return tip,manifest


def check(data):
    tip,manifest=check_build(data)
    assert set(data['browser'])==set(ACTIONS)
    for action,r in data['browser'].items():
        assert r['driver']==(digest(probes.SELF) if action in probes.MORE else browser.expected_driver(action))
        assert r['tip']==tip and r['manifest']==manifest and r['action']==action
        assert not r['visits'].get('errors')
    visits={k:v['visits'] for k,v in data['browser'].items()}
    assert data['browser']['landing']['script']==digest(browser.prior.JS)
    assert len(visits['landing']['checks'])==8 and all(c['offset']<5 and c['named'] and c['removed'] and c['history']
                                                    for c in visits['landing']['checks'])
    for landing in visits['landing']['observed']:
        assert landing['query'] in landing['title'] and landing['query'] in landing['label']
        assert abs(landing['restored']-landing['y'])<5
    assert len(visits['rounding']['checks'])==96 and len(visits['calls']['tests'])==16
    assert len(visits['expert']['cases'])==176 and len(visits['sources']['cases'])==14
    assert len(visits['messages']['cases'])==48 and len(visits['notices']['controls'])==2
    assert len(visits['lessons']['answers']['visits'])==34 and len(visits['lessons']['routes']['results'])==2
    assert not visits['lessons']['answers']['errors'] and not visits['lessons']['routes']['errors']
    assert len(visits['requests']['runs'])==2
    for run in visits['requests']['runs']:
        stages={r['action']:r for r in run['stages']}
        assert not stages['article']['index'] and not stages['article']['parts']
        assert stages['query']['parts']>0 and stages['open']['index']==1 and not stages['repeat']['requests']
    assert data['browser']['lab13']['script']==digest(browser.LAB13)
    assert {r['width'] for r in visits['lab13']['checks'] if 95<=r['top']<128.5 and r['overflow']<=1
            and '重复一百次' in r['heading'] and '重复一百次' in r['title']}=={320,1280}
    for k in browser.LANDINGS:
        records=visits[k]
        assert len(records['observed'])==len(records['checks'])==8
        expected={(w,tag) for w in (320,1280) for _,tag,_ in browser.anchors(k)}
        assert {(r['width'],r['tag']) for r in records['checks']}==expected
        assert {(r['width'],r['tag']) for r in records['observed']}==expected
        assert all(95<=r['y']<128.5 and abs(r['y']-r['restored'])<5 for r in records['observed'])
        assert all(r['removed'] and r['named'] and r['history'] and r['offset']<5 for r in records['checks'])
        assert all(r['query'] in r['title'] and r['query'] in r['label'] for r in records['observed'])
    for i,action in enumerate(browser.COURSES,1):
        src=HERE/f'part{i:02d}-goals-20261229-site.js'
        assert data['browser'][action]['script']==digest(src)
        row=visits[action]
        assert row['matchedFixture'] and row['worstOverflow']<=1
        assert row['pages']==[8,11,14,13,6,6,4,6][i-1] and row['views']==4*row['pages']
        assert row['states']==[24,16,40,104,192,96,96,152][i-1]
        assert row['links']==[0,16,24,16,14,12,8,14][i-1]
    assert len(ACTIONS)==52
    assert len(visits['epsilon']['runs'])==4
    assert all(v['states']==54 and v['status']['errors']==0 and v['status']['font']==str(v['font'])+'px'
               and max(v['status']['overflow'],v['overflow'])<=1 for v in visits['epsilon']['runs'])
    assert sum(len(v['counts']) for v in visits['revised-sources']['cases'])==8
    assert len(visits['revised-sources']['cases'])==6 and len(visits['new-landing']['checks'])==2
    assert all(v['named'] and v['history'] and v['removed'] and v['offset']<5 for v in visits['new-landing']['checks'])
    for i,action in enumerate(browser.BATCHES):
        src=HERE/(action+'-goals-20261229-site.js')
        assert data['browser'][action]['script']==digest(src)
        row=visits[action]
        assert row['matchedFixture'] and row['worstOverflow']<=1
        assert (row['views'],row['states'],row['links'])==[
            (8,40,4),(8,136,4),(8,208,4),(8,392,4),(12,140,6),
            (12,308,10),(8,240,6),(8,72,4),(4,76,2),(8,548,4)][i]
        assert row['views']==4*row['pages']
        assert row['stagedRelease']==sum(r[2]==browser.RELEASE for r in read(src.with_suffix('.json'))['links'])
    walk=[]
    for case in browser.SWEEPS:
        row=data['browser'][case]
        assert row['script']==digest(browser.WALK)
        assert len(row['visits']['visits'])==45
        walk.extend(row['visits']['visits'])
    courses={p['order'] for p in json.loads(git(ROOT,'show',change.PIN+':'+site.earlier.CATALOG)) if p['kind']=='course'}
    assert len(walk)==360 and {(r[0],r[1],r[2]) for r in walk}=={(i,w,z) for i in courses for w,z in [(320,22),(1280,17)]}
    assert max(max(r[3:5]) for r in walk)<=1 and sum(r[7] for r in walk)==90
    assert all(r[5:] == next(q[5:] for q in walk if q[0]==r[0] and q[1]!=r[1]) for r in walk)
    print('verified delta and local site',tip,manifest,len(ACTIONS),flush=True)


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
    packs={digest(p):p for p in (work/'incoming.git/objects/pack').glob('*.pack')}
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
    data=dict(program=digest(change.base.SELF),probe=digest(probes.SELF),join=digest(SELF),update=update,
              recovery=read(work/'screened.json'),build=build,sizes=read(work/'sizes.json'),
              policies=read(work/'policies.json'),coverage=read(work/'current-goals.json'),
              addresses=read(work/'addresses.json'),served=read(work/'served.json'),
              downloads=read(work/'download-check.json'),
              pages=read(work/'pages.json'),search=read(work/'search.json'),routes=read(work/'routes.json'),browser=reports,
              borrowedBase=True,fullIndependent=False,uploaded=False)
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
