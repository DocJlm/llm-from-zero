"""Verify the saved rehearsal receipts and the exact private patch, without a second checkout."""
from importlib import import_module
from pathlib import Path
import json

from part17_reader_zip import ROOT, HERE, digest, read

SELF = Path(__file__).resolve()
NAME = 'reader-paired-20261228'
driver = import_module(NAME+'-history')
git = driver.git
landing = 'reading-subheads-20261228'


def evidence(older, final, recovery):
    before = older['build']
    after = final['build']
    snap = before['projection']
    patch = after['projection']
    assert before['private']==driver.PIN and snap['candidate']==patch['old']==before['source']
    assert after['private']==patch['private']==recovery['expected']['source']
    assert after['source']==patch['source']==recovery['tip']
    assert not any(s['uploaded'] for s in [older,final,before,after])
    assert snap['strict'] and snap['independent'] and patch['independent'] and final['strict']
    assert snap['removed']==patch['removed']==len(driver.verify.verify()[0])==34
    assert snap['commits']==1961 and patch['commits']==recovery['commits']==1962
    assert snap['objects']+patch['added']==patch['objects']==recovery['objects']
    assert recovery['shared'] + recovery['new']==recovery['objects']
    assert recovery['reachable']==patch['reachable'] and recovery['released']
    assert recovery['converter']==digest(driver.recipe.SELF)
    assert recovery['driver']==digest(HERE/(NAME+'-recover.py'))
    assert recovery['privateInput']==read(HERE/'reader-voice-20261228-recovery.json')['recipe']
    assert git(ROOT,'rev-parse',after['private']+'^').decode().strip()==before['private']
    changed=git(ROOT,'diff','--name-only',before['private'],after['private']).decode().splitlines()
    assert sorted(changed)==sorted(patch['files']) and len(changed)==3
    from hashlib import sha256
    for path,h in patch['files'].items():
        assert sha256(git(ROOT,'show',patch['private']+':'+path)).hexdigest()==h
    assert older['transfer']['ranges']==17 and older['transfer']['tip']==before['source']
    assert older['transfer']['maxBytes']<2_000_000_000 and not older['transfer']['uploaded']
    for receipt, build, tests in [(older,before,882),(final,after,883)]:
        assert all(v['exit']==0 for v in build['actions'].values())
        assert build['tests']==tests and build['installed']==249
        transport=build['transport']
        prep=transport['prepared']
        assert not prep['uploaded'] and not transport['uploaded'] and prep['rehearsal']
        assert transport['local_http_responses']==30 and transport['tests']==28
        assert prep['commit']==build['source'] and prep['manifest_sha256']==build['manifest']
        assert prep['tree_deployed']==transport['read_back']
        assert prep['gzip_bytes']+prep['trees']['release']['bytes']==transport['transferred']
        assert prep['site']['pages']==560 and prep['site']['local']==172 and prep['site']['remote']==29
        for k in ['library','sources','pages','study','search']:
            assert receipt[k]['manifest']==build['manifest'],k
        assert receipt['pages']['nav']['parts']==17 and receipt['pages']['nav']['from_first']==553
        assert len(receipt['study']['answers']['visits'])==34 and not receipt['study']['answers']['errors']
        assert receipt['search']['rebuilt']['documents']==9751
        assert receipt['search']['titles']['pages']==560 and not receipt['search']['titles']['exceptions']
        assert sum(receipt['sources']['report']['placements'].values())==2297
        assert not receipt['sources']['visits']['errors'] and len(receipt['sources']['visits']['cases'])==18
    assert older['pages']['links']==final['pages']['links']
    assert older['pages']['archives']==final['pages']['packages']==201
    assert older['pages']['panels']==final['pages']['panels']
    assert older['search']['semantic']['received']['canonical']==final['search']['exact']['received']['canonical']
    assert len(final['search']['extra']['rows'])==44
    baseline=older['search']
    reference=baseline['added']['rows']+baseline['more']['rows']+[row for s in baseline['sections'] for row in s['rows']]
    assert reference==final['search']['extra']['rows']
    assert [(r['query'],r['rank']) for r in reference if r['rank']!=1]==[('0.16 像素',2)]
    assert len(older['chunk']['visits']['states'])==48 and len(older['family']['visits']['pages'])==12
    for v in older['library']['visits']['controls']:
        assert not v['namesExercise'] and v['heading']>128
    for group, text in [('library','10 道题'),('existing','0.16')]:
        items=final[group]['visits']['controls']
        assert {s['width'] for s in items}=={320,1280}
        for v in items:
            assert v['removed'] and text in v['caption'] and text in v['atLink']
            assert 110<v['heading']<=128 and abs(v['returned']-v['heading'])<5
            assert abs(v['restored']-v['initial'])<7
    network=final['network']
    assert network['manifest']==after['manifest'] and not network['errors']
    for run in network['runs']:
        actions={s['action']:s for s in run['stages']}
        assert not actions['article']['index'] and not actions['article']['parts']
        assert actions['open']['index']==1 and actions['query']['parts']>0
        assert actions['repeat']['requests']==0
    files=[(older['program'],'-site.py'),(before['builder'],'-build.py'),(snap['program'],'-history.py'),
           (final['program'],'-check.py'),(final['js'],'-check.mjs'),(after['program'],'-revision.py'),
           (network['program'],'-requests.py'),(network['probe'],'-requests.js')]
    for content,suffix in files:
        assert content==digest(HERE/(NAME+suffix)),suffix
    for variant,n in [('original',2),('candidate',10),('current',10)]:
        result=read(HERE/(landing+'-'+variant+'.json'))
        assert result['released'] and not result['uploaded']
        assert result['script']==digest(HERE/(landing+'.py')) and result['probe']==digest(HERE/(landing+'.js'))
        assert all(x==n for x in result['counts'].values()) and len(result['result']['visits'])==10
    for variant,ok in [('default',False),('revised',True)]:
        result=read(HERE/(landing+'-library-'+variant+'.json'))
        assert result['script']==digest(HERE/(landing+'-library.py'))
        assert all(('10 道题' in r['atLink'])==ok for r in result['result']['controls'])
    print('verified two reader builds, source, bundles, and return positions',after['source'])


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('enable assertions')
    driver.b.repo.last.shell()
    stages=read(HERE/(NAME+'.json'))
    assert stages['released'] and not stages['uploaded']
    evidence(stages['previous'],stages['revision'],read(HERE/(NAME+'-recovery.json')))
