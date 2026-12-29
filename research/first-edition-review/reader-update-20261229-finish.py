"""Cross-check one temporary reader build, the incremental pack, and all exercise runs."""
from importlib import import_module
from pathlib import Path
import json
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

SELF=Path(__file__).resolve()
browser=import_module('reader-update-20261229-browser')
routes=import_module('reader-update-20261229-routes')
site=browser.site
builder,driver=site.build,site.driver
git=driver.git
ACTIONS=browser.CASES+browser.PRIOR


def check(data):
    update,build=data['update'],data['build']
    base,tip=update['start'],update['candidate']
    assert data['program']==digest(driver.SELF) and data['join']==digest(SELF)
    assert data['borrowedBase'] and not data['uploaded'] and not data['fullIndependent']
    assert update['independentDelta'] and update['borrowedBase'] and not update['fullIndependent']
    assert update['private']==build['private']==driver.PIN and build['source']==tip
    assert base==driver.prior['candidate'] and update['baseObjects']==driver.prior['objects']
    assert update['commits']==driver.prior['commits']+len(update['pairs'])==1975
    assert update['added']['commit']==len(update['pairs'])==8
    assert sum(update['added'].values())+update['baseObjects']==update['objects']
    assert update['pairs'][-1]==[driver.PIN,tip]
    assert update['remotes']==0 and update['blocked']==34 and update['omitted']==8 and update['modified']==1341
    assert update['table']==driver.base.BEFORE['table'] and not update['uploaded']
    assert update['program']==digest(builder.change.SELF)==build['selection']['driver']
    assert [a for a,b in update['pairs']]==git(ROOT,'rev-list','--reverse',driver.base.PIN+'..'+driver.PIN).decode().splitlines()
    assert build['selection']['records']==driver.old['build']['selection']['records']
    assert build['driver']==digest(builder.SELF) and not build['uploaded'] and build['borrowedBase']
    assert build['tests']==898 and build['publishing']==28 and build['installed']==249
    assert set(build['actions'])==set(driver.old['build']['actions'])|{'greedy-rounding','decoder-calls','mistral-five'}
    for row in build['actions'].values():
        assert row['exit']==0 and row['tip']==tip and row['program']==build['driver']
    checked=build['transport']
    prepared=checked['prepared']
    manifest=build['manifest']
    assert checked['read_back']==prepared['tree_deployed'] and checked['local_http_responses']==30
    assert not checked['uploaded'] and not prepared['uploaded'] and prepared['rehearsal']
    assert prepared['commit']==tip and prepared['manifest_sha256']==manifest
    pages,search,route=data['pages'],data['search'],data['routes']
    assert pages['manifest']==search['manifest']==route['manifest']==manifest
    assert pages['source']==route['source']==tip and pages['script']==search['script']==digest(site.SELF)
    assert pages['siteBytes']==prepared['trees']['pages']['bytes'] and pages['releaseBytes']==prepared['trees']['release']['bytes']
    assert pages['zipCRC']==201 and sum(pages['placements'].values())==423 and len(pages['new'])==7
    assert pages['pages']==prepared['site']['pages']==search['titles']['pages']==560
    assert sum(pages['sources'].values())==2303 and sum(v['authored'] for v in pages['panels']['categories'].values())==2927
    assert route['program']==digest(routes.SELF) and route['metadataGoals']==906
    assert len(route['groups'])==17 and sum(r['lessons'] for r in route['groups'].values())==180
    assert search['extra']['script']==digest(site.EXTRA) and search['extra']['commit']==tip
    assert search['queries']['first']==search['queries']['targets']==92 and not search['titles']['exceptions']
    assert search['rebuilt']['sourceSHA256']==search['semantic']['received']['sha256']
    assert len(search['extra']['seen'])==62 and len(search['extra']['fresh'])==16
    assert all(r['rank']>0 for r in search['extra']['seen'])
    assert [r['query'] for r in search['extra']['fresh'][::4]]==browser.QUERIES
    assert all(r['rank']==1 for r in search['extra']['fresh'][::4])
    assert set(data['browser'])==set(ACTIONS)
    for action,r in data['browser'].items():
        assert r['driver']==digest(browser.SELF if action in browser.CASES else browser.legacy.SELF)
        assert r['tip']==tip and r['manifest']==manifest and r['action']==action
        assert not r['visits'].get('errors')
    visits={k:v['visits'] for k,v in data['browser'].items()}
    assert data['browser']['landing']['script']==digest(browser.JS)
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
    print('verified delta and local site',tip,manifest,len(ACTIONS),flush=True)


def finish(work):
    repo,build,stage=site.locate(work,True)
    update=read(work/'update.json')
    driver.prev.verify(repo,build['source'])
    assert not git(repo,'remote') and not git(work/'view.git','remote')
    assert driver.trial.summary(driver.p.repo.reachable(repo,build['source']))==update['reachable']
    pack,=(work/'delta.git/objects/pack').glob('*.pack')
    assert digest(pack)==update['pack'] and digest(pack.with_suffix('.idx'))==update['index']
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
    data=dict(program=digest(driver.SELF),join=digest(SELF),update=update,build=build,pages=read(work/'pages.json'),
              search=read(work/'search.json'),routes=read(work/'routes.json'),browser=reports,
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
