"""Cross-check one temporary reader build, the incremental pack, and all exercise runs."""
from importlib import import_module
from pathlib import Path
import json
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

SELF=Path(__file__).resolve()
browser=import_module('reader-eight-20261229-browser')
routes=import_module('reader-eight-20261229-routes')
resume=import_module('reader-eight-20261229-resume')
site=browser.site
builder,driver=site.build,site.driver
git=driver.git
ACTIONS=browser.ACTIONS


def check(data):
    update,build=data['update'],data['build']
    fix=data['correction']
    link=data['link']
    base,tip=update['start'],link['reader']
    assert link['author']==builder.revision.PIN==build['private']
    assert link['parent']==fix['reader'] and link['commits']==1999
    assert link['objects']==link['additional']+fix['objects'] and link['standaloneDelta'] and not link['uploaded']
    assert [a for a,b in link['pairs']]==[builder.revision.LINK,builder.revision.POSITION_COMMIT,link['author']]
    assert link['pairs'][-1][-1]==tip and link['blocked']==34 and link['selected']==fix['selected']==9598
    assert link['program']==digest(builder.revision.SELF)
    assert data['replay']==dict(author=link['author'],reader=tip,commits=24,tree=link['tree'],
                                reachable=link['reachable'],program=digest(resume.SELF))
    assert len({row['pack'] for row in (update,fix,link)})==3
    assert sum(row['transferred'] for row in (update,fix,link))==1994343
    assert fix['parent']==update['candidate'] and fix['program']==digest(builder.revision.previous.SELF)
    assert fix['objects']==fix['additional']+update['objects'] and fix['additional']==8
    assert fix['blocked']==34 and fix['standaloneDelta'] and not fix['uploaded']
    assert fix['commits']==1996 and fix['selected']==build['selection']['files']['selected']+1
    assert fix['author']==builder.revision.previous.PIN
    assert len(fix['failed'])==5 and fix['scanned']['field_files']==0
    assert update['reviewed']['sha256']==builder.change.inputs.TEMPLATE_SHA
    assert update['scan']['field_files']==1 and update['scan']['members']==24
    assert data['program']==digest(driver.SELF) and data['join']==digest(SELF)
    assert data['borrowedBase'] and not data['uploaded'] and not data['fullIndependent']
    assert update['independentDelta'] and update['borrowedBase'] and not update['fullIndependent']
    assert update['private']==driver.PIN and build['source']==tip
    assert base==driver.prior['candidate'] and update['baseObjects']==driver.prior['objects']
    assert update['commits']==driver.prior['commits']+len(update['pairs'])==1995
    assert update['added']['commit']==len(update['pairs'])==20
    assert sum(update['added'].values())+update['baseObjects']==update['objects']
    assert update['pairs'][-1]==[driver.PIN,update['candidate']]
    assert git(ROOT,'rev-parse',fix['author']+'^').decode().strip()==driver.PIN
    assert [a for a,b in link['pairs']]==git(ROOT,'rev-list','--reverse',fix['author']+'..'+link['author']).decode().splitlines()
    assert link['additional']==29 and link['objects']==136508
    assert update['remotes']==0 and update['blocked']==34 and update['omitted']==8 and update['modified']==1341
    assert update['table']==driver.base.BEFORE['table'] and not update['uploaded']
    assert update['program']==digest(builder.change.SELF)==build['selection']['driver']
    assert [a for a,b in update['pairs']]==git(ROOT,'rev-list','--reverse',driver.earlier.PIN+'..'+driver.PIN).decode().splitlines()
    assert build['selection']['records']==driver.old['build']['selection']['records']
    assert build['driver']==digest(builder.SELF) and not build['uploaded'] and build['borrowedBase']
    assert build['tests']==931 and build['publishing']==28 and build['installed']==249
    assert set(build['actions'])==set(driver.record['build']['actions'])|{'media-packs','tensor-files'}
    for row in build['actions'].values():
        assert row['exit']==0 and row['tip']==tip and row['program']==build['driver']
    checked=build['transport']
    prepared=checked['prepared']
    manifest=build['manifest']
    assert checked['read_back']==prepared['tree_deployed'] and checked['local_http_responses']==30
    assert checked['transferred']==prepared['gzip_bytes']+prepared['trees']['release']['bytes']==999304249
    assert prepared['tree_deployed']['files']==6260 and prepared['trees']['release']['files']==29
    assert not checked['uploaded'] and not prepared['uploaded'] and prepared['rehearsal']
    assert prepared['commit']==tip and prepared['manifest_sha256']==manifest
    pages,search,route=data['pages'],data['search'],data['routes']
    assert pages['manifest']==search['manifest']==route['manifest']==manifest
    assert pages['source']==route['source']==tip and pages['script']==search['script']==digest(site.SELF)
    assert pages['siteBytes']==prepared['trees']['pages']['bytes'] and pages['releaseBytes']==prepared['trees']['release']['bytes']
    assert pages['zipCRC']==201 and pages['placements']=={'site':362,'release':63} and len(pages['new'])==7
    assert pages['links']==dict(links=334686,with_fragment=11931)
    assert route['counts']==dict(related=2515,prerequisite=870,code=314)
    assert pages['pages']==prepared['site']['pages']==search['titles']['pages']==560
    assert sum(pages['sources'].values())==2303 and sum(v['authored'] for v in pages['panels']['categories'].values())==2971
    assert len(pages['revised'])==68 and len(pages['widgets'])==7
    assert {k:r['anchors'] for k,r in pages['revised'].items()}==site.additions()
    assert pages['checksums']==update['downloads']['chartAfter']
    assert route['entry']==digest(routes.SELF) and route['program']==digest(routes.prior.SELF) and route['metadataGoals']==906
    assert len(route['groups'])==17 and sum(r['lessons'] for r in route['groups'].values())==180
    assert search['extra']['script']==digest(site.EXTRA) and search['extra']['commit']==tip
    assert search['queries']['first']==search['queries']['targets']==92 and not search['titles']['exceptions']
    assert search['rebuilt']['sourceSHA256']==search['semantic']['received']['sha256']
    assert len(search['extra']['seen'])==78 and len(search['extra']['fresh'])==55
    assert all(r['rank']>0 for r in search['extra']['seen'])
    assert all(r['rank']==1 and r['target']==r['first'] for r in search['extra']['fresh'])
    assert {(r['query'],r['first']) for r in search['extra']['fresh']}=={
        (title,'/llm-from-zero/zh-cn/'+slug+'#'+tag) for slug,row in site.additions().items() for tag,title in row.items()}
    assert set(data['browser'])==set(ACTIONS)
    for action,r in data['browser'].items():
        assert r['driver']==browser.expected_driver(action)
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
    print('verified delta and local site',tip,manifest,len(ACTIONS),flush=True)


def finish(work):
    repo,build,stage=site.locate(work,True)
    update=read(work/'update.json')
    fix=read(work/'correction.json')
    assert digest(work/'initial/tests.log')==fix['previousLog']
    link=read(work/'link.json')
    assert link['before']==read(work/'before-link/build.json')['manifest']!=build['manifest']
    driver.prev.verify(repo,build['source'])
    assert not git(repo,'remote') and not git(work/'view.git','remote')
    assert driver.trial.summary(driver.p.repo.reachable(repo,build['source']))==link['reachable']
    packs={digest(p):p for p in (work/'incoming.git/objects/pack').glob('*.pack')}
    assert set(packs)=={update['pack'],fix['pack'],link['pack']}
    assert digest(packs[update['pack']].with_suffix('.idx'))==update['index']
    for r in (update,fix,link):
        assert packs[r['pack']].stat().st_size==r['transferred']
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
    data=dict(program=digest(driver.SELF),join=digest(SELF),update=update,correction=fix,link=link,build=build,pages=read(work/'pages.json'),
              search=read(work/'search.json'),routes=read(work/'routes.json'),browser=reports,replay=read(work/'replay.json'),
              borrowedBase=True,fullIndependent=False,uploaded=False)
    check(data)
    report=json.dumps(data,ensure_ascii=False)
    assert work.name not in report and str(work.parent.name) not in report
    assert not (work/'complete.json').exists()
    write(work/'ready.json',data)
    (work/'ready.json').replace(work/'complete.json')


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    if len(sys.argv)==1:
        result=read(driver.SELF.with_suffix('.json'))
        assert result['released'] and result['removedFiles']>0 and result['removedBytes']>0
        check(result)
    else:
        finish(driver.directory(sys.argv[1]))
