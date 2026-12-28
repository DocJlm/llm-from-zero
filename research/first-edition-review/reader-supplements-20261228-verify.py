"""Check the local projection receipt and independently rebuild its attachment table, without a checkout."""
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import sys
from part17_reader_zip import ROOT,HERE,read,digest

project=import_module('reader-supplements-20261228')
checks=import_module('reader-supplements-20261228-check')
rec,p,trial,git=project.rec,project.p,project.trial,project.git
MANIFEST=p.MANIFEST
PIN=project.PIN


def table(config):
    # Use the rule for the *pre-change* reader, not a copy of today's private metadata.
    baseline=rec.prepare(config)
    old=git(ROOT,'show',rec.AUTHOR+':'+MANIFEST)
    [pair]=[(oid,rule) for oid,(before,rule) in baseline['instructions'].items()
            if before==trial.identify('blob',old)]
    masks=p.tools.masks(Path(project.his.source.profile()))
    prior=rec.recipe.converted(old,pair[1],masks)
    assert trial.identify('blob',prior)==pair[0]
    assert sha256(prior).hexdigest()=='4ff7fbfe14a7b3cc51f7f8292e9e1bc5a827eaa3b9e41182746c7d927df103f3'
    current=json.loads(git(ROOT,'show',PIN+':'+MANIFEST))
    previous=json.loads(prior)
    versions=json.loads(git(ROOT,'show',PIN+':'+project.VERSION))
    edits=[(a,b) for a,b in zip(previous['release'],current['release'],strict=True) if a!=b]
    assert len(edits)==len(versions)==4
    for (a,b),v in zip(edits,versions,strict=True):
        assert a==dict(path=v['path'],bytes=v['previousBytes'],sha256=v['previous'])
        assert b==dict(path=v['path'],bytes=v['bytes'],sha256=v['current'])
        key='docs/public/'+b['path']
        raw=git(ROOT,'show',PIN+':'+key)
        assert len(raw)==b['bytes'] and sha256(raw).hexdigest()==b['sha256']
    delta=set()
    for a,b in zip(current['history'],previous['history'],strict=True):
        if a==b:
            continue
        delta.add(b['path'])
        assert {k for k in a.keys()|b.keys() if a.get(k)!=b.get(k)}=={'sha256','bytes','previousSha256'}
        assert b['previousSha256']==a['sha256']
    assert len(delta)==4
    # Independent join by collection (all current release rows + only the earlier reader history).
    raw=(json.dumps(dict(release=current['release'],history=previous['history']),ensure_ascii=False,indent=2)+'\n').encode()
    expect=sha256(raw).hexdigest()
    assert expect=='be85b592338b4eb18c933d0542d49ec2226fadd01770194b990bf7541ddd9450'
    return expect


def verify(config):
    t=table(config)
    proof=read(project.SELF.with_suffix('.json'))
    assert proof['removed'] and proof['temporary'] and proof['authorObjectsBorrowed']
    assert not proof['independentReceiver'] and not proof['uploaded']
    assert proof['program']==digest(project.SELF) and proof['check']==digest(checks.SELF)
    result=proof['projection']
    assert result['source']==PIN and result['table']==t
    assert result['retainedHistory']==20 and result['changedAttachments']==4
    assert [k for k,_ in result['pairs']]==[k for k,_ in project.transitions()]
    assert result['tip']==result['pairs'][-1][1]
    assert result['objects']==project.PREVIOUS['objects']+result['added']
    assert result['commits']==project.PREVIOUS['commits']+4 and result['blocked']==34
    assert (result['modified'],result['omitted'])==(1341,8)
    assert result['scanned']['field_files']==0
    assert result['scanned']['members']==9015 and result['scanned']['mentions']==76
    assert result['tip']=='4e25e2903e10610c8ff083522ca9d4880a7a11fd'
    assert result['objects']==135948 and result['added']==119
    assert result['originalTable']=='4ff7fbfe14a7b3cc51f7f8292e9e1bc5a827eaa3b9e41182746c7d927df103f3'
    tests=proof['tests']
    assert tests['tests']==889 and tests['publishing']==28
    assert tests['displays']==6 and tests['active']==201 and tests['history']==20
    assert tests['clean'] and tests['offlineInstall'] and not tests['siteBuild']
    assert tests['linkedWorktree'] and tests['records']==4205 and tests['selected']==9409
    assert tests['bytes']==1348582916
    site=json.loads(git(ROOT,'show',PIN+':research/first-edition-review/message-visibility-20261228-site.json'))
    assert site['fixtureOnly'] and not site['uploaded'] and site['released'] and not site['errors']
    for name,digest_value in site['inputs'].items():
        assert sha256(git(ROOT,'show',PIN+':'+name)).hexdigest()==digest_value,name
    runs=json.loads(git(ROOT,'show',PIN+':research/first-edition-review/message-visibility-20261228.json'))['runs']
    assert len(runs)==6 and len(site['checks'])==48
    expected={(w,px,r['mode'],r['note'],visible,r['sha256'],r['bytes'])
              for w in (320,1280) for px in (17,22) for r in runs for visible in (False,True)}
    assert expected=={(c['width'],c['px'],c['mode'],c['note'],c['hidden'],c['sha256'],c['bytes'])
                      for c in site['checks'] if c['overflow']==0}
    print('checked receipt, 48 displayed payloads and attachment merge',result['tip'],t)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    verify(Path(sys.argv[1]).resolve(strict=True))
