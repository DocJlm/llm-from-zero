"""Join receipts from one independent, temporary receiver and authorize its release."""
from importlib import import_module
from pathlib import Path
import sys
from part17_reader_zip import HERE, ROOT, digest, read, write

browser=import_module('reader-standalone-20261228-browser')
site=browser.site
driver=site.driver
SELF=Path(__file__).resolve()


def check(result):
    proof,build=result['integrity'],result['build']
    assert proof['strict'] and proof['independent'] and not proof['alternates'] and proof['remotes']==0
    assert proof['driver']==digest(driver.SELF) and build['builder']==digest(site.builder.SELF)
    assert proof['blocked']==34 and proof['commits']==1967
    assert build['source']==proof['candidate'] and build['private']==driver.PIN==proof['private']
    assert not result['uploaded'] and not build['uploaded']
    assert build['tests']==889 and build['publishing']==28
    assert len(build['actions'])==12
    for act in build['actions'].values():
        assert act['tip']==proof['candidate'] and act['exit']==0 and act['driver']==build['builder']
    transport=build['transport']
    prepared=transport['prepared']
    assert not transport['uploaded'] and not prepared['uploaded'] and prepared['rehearsal']
    assert transport['read_back']==prepared['tree_deployed'] and transport['local_http_responses']==30
    assert prepared['commit']==build['source'] and prepared['manifest_sha256']==build['manifest']
    pages,search=result['pages'],result['search']
    assert pages['manifest']==search['manifest']==build['manifest']
    assert pages['archives']==201 and sum(pages['placements'].values())==423
    assert pages['count']==search['titles']['pages']==560 and not search['titles']['exceptions']
    assert search['queries']['first']==search['queries']['targets']==92
    assert search['semantic']['source']==build['source']
    assert search['rebuilt']['sourceSHA256']==search['semantic']['received']['sha256']
    assert search['extra']['script']==digest(site.EXTRA)
    assert not search['extra']['changed'] and len(search['extra']['fresh'])==8
    assert all(row['rank']>0 for row in search['extra']['fresh'])
    assert set(result['browser'])==set(browser.ACTIONS)
    for action,item in result['browser'].items():
        assert item['action']==action and item['driver']==digest(browser.SELF)
        assert item['manifest']==build['manifest'] and item['tip']==build['source']
        assert not item['visits'].get('errors')
    assert len(result['browser']['messages']['visits']['cases'])==48
    assert result['browser']['sources']['report']==pages['sources']
    answers=result['browser']['lessons']['visits']
    assert not answers['answers']['errors'] and not answers['routes']['errors']
    assert len(answers['answers']['visits'])==34 and len(answers['routes']['results'])==2
    assert result['siteDriver']==digest(site.SELF) and result['join']==digest(SELF)
    assert driver.git(ROOT,'rev-parse',driver.PIN).decode().strip()==driver.PIN
    print('verified',build['source'],pages['count'],search['rebuilt']['documents'],flush=True)


def finish(work):
    repo,build,stage=site.locate(work)
    driver.prev.verify(repo,build['source'])
    for key,row in build['actions'].items():
        assert digest(work/(key+'.log'))==row['log']
    reports={}
    for action in browser.ACTIONS:
        item=read(work/('browser-'+action+'.json'))
        folder=work/'output/playwright'/action
        assert item['screens']=={p.name:digest(p) for p in folder.glob('*.png')}
        if action=='lessons':
            for pic in item['visits']['answers']['pictures']:
                assert digest(work/pic['file'])==pic['sha256']
        reports[action]=item
    result=dict(integrity=read(work/'integrity.json'),build=build,pages=read(work/'checked-pages.json'),
                search=read(work/'search-checked.json'),browser=reports,siteDriver=digest(site.SELF),
                join=digest(SELF),uploaded=False)
    check(result)
    assert not (work/'complete.json').exists()
    pending=work/'validated.json'
    write(pending,result)
    pending.replace(work/'complete.json')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    if len(sys.argv)==1:
        result=read(driver.SELF.with_suffix('.json'))
        assert result['released'] and result['removedFiles']>0 and result['removedBytes']>0
        check(result)
    else:
        finish(driver.directory(sys.argv[1]))
