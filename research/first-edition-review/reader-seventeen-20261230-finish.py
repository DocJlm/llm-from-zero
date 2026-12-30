"""Cross-check one temporary reader build, the incremental pack, and all exercise runs."""
from importlib import import_module
from hashlib import sha256
from pathlib import Path
import json
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

SELF=Path(__file__).resolve()
browser=import_module('reader-seventeen-20261230-browser')
routes=import_module('reader-seventeen-20261230-routes')
resume=import_module('reader-seventeen-20261230-resume')
site=browser.site
builder,driver=site.build,site.driver
git=driver.git
ACTIONS=browser.ACTIONS


def sha(data):
    return sha256(data).hexdigest()


def check(data):
    update,build=data['update'],data['build']
    spec=data['additional']
    base,tip=update['start'],update['candidate']
    assert update['private']==builder.revision.PIN==build['private']
    assert update['objects']==140215 and update['baseObjects']==136891
    assert update['transferred']==18779066 and update['changes']==1290
    assert data['replay']==dict(author=driver.PIN,reader=tip,commits=243,tree=update['tree'],
                                reachable=update['reachable'],program=digest(resume.SELF))
    assert spec['program']==digest(SELF.with_name('reader-seventeen-20261230-inputs.py'))
    assert spec['tip']==tip and len(spec['inputs'])==3 and spec['bytes']==41228
    assert spec['selected']==build['selection']['files']['selected']+3==10882
    assert spec['initial']['passed']==1199 and spec['initial']['failed']==2 and spec['initial']['exit']==1
    audit=builder.change.inputs
    assert update['reviewed']==dict(receipt=digest(audit.SELF.with_suffix('.json')),through=audit.PIN,
                                    fields=read(audit.SELF.with_suffix('.json'))['delta']['reviewed'])
    assert update['scan']['field_files']==3 and update['scan']['members']==3758 and update['scan']['new_handoffs']==116
    assert update['scan']['objects']==1534 and update['scan']['statuses']==1536
    assert data['program']==digest(driver.SELF) and data['join']==digest(SELF)
    assert data['borrowedBase'] and not data['uploaded'] and not data['fullIndependent']
    assert update['independentDelta'] and update['borrowedBase'] and not update['fullIndependent']
    assert update['private']==driver.PIN and build['source']==tip
    assert base==builder.change.START and update['baseObjects']==builder.change.OLD['objects']
    assert update['commits']==builder.change.OLD['commits']+len(update['pairs'])==2266
    assert update['added']['commit']==len(update['pairs'])==243
    assert sum(update['added'].values())==3324
    assert sum(update['added'].values())+update['baseObjects']==update['objects']
    assert update['pairs'][-1]==[driver.PIN,update['candidate']]
    assert update['remotes']==0 and update['blocked']==34 and update['omitted']==8 and update['modified']==1341
    assert update['table']=='1dae02ddb89384e1a698f9077b47e68be246b60ab38b8d1f7f192675ca065ac1' and not update['uploaded']
    assert update['program']==digest(builder.change.SELF)==build['selection']['driver']
    assert [a for a,b in update['pairs']]==git(ROOT,'rev-list','--reverse',builder.change.BASE+'..'+driver.PIN).decode().splitlines()
    assert build['selection']['records']==driver.old['build']['selection']['records']
    assert build['driver']==digest(builder.SELF) and not build['uploaded'] and build['borrowedBase']
    assert build['tests']==1203 and build['publishing']==28 and build['installed']==249
    assert set(build['actions'])==set(driver.latest['build']['actions'])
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
    pages,search,route=data['pages'],data['search'],data['routes']
    assert pages['manifest']==search['manifest']==route['manifest']==manifest
    assert pages['source']==route['source']==tip and pages['script']==search['script']==digest(site.SELF)
    assert pages['siteBytes']==prepared['trees']['pages']['bytes'] and pages['releaseBytes']==prepared['trees']['release']['bytes']
    assert pages['zipCRC']==201 and pages['placements']==dict(site=383,release=67) and len(pages['new'])==7
    assert pages['links']==dict(links=334809,with_fragment=12042) and pages['nav']['courses']==180
    assert route['counts']==dict(related=2515,prerequisite=870,code=314)
    assert pages['pages']==prepared['site']['pages']==search['titles']['pages']==560
    assert sum(pages['sources'].values())==2303 and sum(v['authored'] for v in pages['panels']['categories'].values())==2981
    assert len(pages['revised'])==92 and len(pages['widgets'])==14
    assert {k:r['anchors'] for k,r in pages['revised'].items()}==site.additions()
    assert pages['checksums']!=driver.latest['pages']['checksums'] and pages['catalog']==sha(git(ROOT,'show',driver.PIN+':'+site.earlier.CATALOG))
    assert pages['signature']!=driver.latest['pages']['signature']
    assert route['entry']==digest(routes.SELF) and route['program']==digest(routes.prior.SELF) and route['metadataGoals']==906
    assert len(route['groups'])==17 and sum(r['lessons'] for r in route['groups'].values())==180
    real=data['downloads']
    assert real['source']==tip and real['manifest']==manifest and not real['uploaded'] and real['released']
    assert real['driver']==digest(SELF.with_name('reader-seventeen-20261230-downloads.py'))
    assert real['script']==digest(SELF.with_name('reader-seventeen-20261230-downloads.js'))
    assert len(real['events'])==6 and sum(e[3] for e in real['events'])==2
    assert {(w,path) for w,path,*_ in real['events']}=={(w,path) for w in (320,1280) for path in update['downloads']}
    assert real['received']=={str(w)+'-'+Path(path).name:spec['sha256'] for w in (320,1280) for path,spec in update['downloads'].items()}
    baseline=data['baseline']
    assert baseline['program']==digest(SELF.with_name('reader-seventeen-20261230-search.py'))
    assert baseline['sha256']==sha(git(ROOT,'show',driver.PIN+':'+baseline['path']))
    assert baseline['released'] and baseline['bytes']==150593
    assert search['extra']['script']==digest(site.EXTRA) and search['extra']['commit']==tip
    assert search['queries']['first']==search['queries']['targets']==92 and not search['titles']['exceptions']
    assert search['rebuilt']['sourceSHA256']==search['semantic']['received']['sha256']
    assert len(search['extra']['seen'])==169 and len(search['extra']['fresh'])==45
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
    assert len(ACTIONS)==49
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
    courses={p['order'] for p in json.loads(git(ROOT,'show',driver.PIN+':'+site.earlier.CATALOG)) if p['kind']=='course'}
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
    log=extra['initial']['log']
    assert digest(work/('tests-attempt-'+log[:12]+'.log'))==log
    driver.prev.verify(repo,build['source'])
    assert not git(repo,'remote') and not git(work/'view.git','remote')
    assert driver.trial.summary(driver.p.repo.reachable(repo,build['source']))==update['reachable']
    packs={digest(p):p for p in (work/'incoming.git/objects/pack').glob('*.pack')}
    assert set(packs)=={update['pack']}
    assert digest(packs[update['pack']].with_suffix('.idx'))==update['index']
    assert packs[update['pack']].stat().st_size==update['transferred']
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
    data=dict(program=digest(driver.SELF),join=digest(SELF),update=update,additional=extra,build=build,downloads=read(work/'download-check.json'),pages=read(work/'pages.json'),
              search=read(work/'search.json'),baseline=read(work/'search-origin.json'),routes=read(work/'routes.json'),browser=reports,replay=read(work/'replay.json'),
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
