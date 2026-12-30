"""Check the saved profile review offline. Only the disposable reader stores contain raw matches."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import json
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

tail=import_module('reader-profile-tail-20261230')
both=import_module('reader-profile-both-20261230')
tests=import_module('reader-profile-inputs-20261230')
runner=tail.runner
scan=tail.scan
fields=tail.fields
SELF=Path(__file__).resolve()
WEB=HERE/'reader-profile-links-20261230.mjs'
NOTE=SELF.with_suffix('.json')
ORIGINAL='314ca06e4ea11296279d1b04f22b9d3644fdbbd6'
PROJECTED='c9e90dabab24240e6b000a2dfaa653bb6938ba3a'
SCREENED='d0c8689d083787065936af0225edd3339e123c82'
CHART='44be0235d9551e8d2ae8fac3d71e7a3d82ecd8e8dad6136839222327245911d7'


def summary(raw):
    # Do not save a directory name from a matched field, or a digest of an account name.
    counts={k:{'bytes':v['bytes'],'places':v['counts'],'referenceEntries':len(v['source'])}
            for k,v in raw['imports'].items()}
    return dict({k:v for k,v in raw.items() if k not in ('matches','imports')},imports=counts,
                broadObjects=len(raw['matches']))


def references(view,repo,first,second):
    active=runner.p.step.files(view,ORIGINAL)
    files=runner.p.step.files(repo,PROJECTED)
    affected={active[k][1] for k,v in files.items() if active[k]!=v}
    assert len(affected)==338
    edges=second['links']
    old={oid for h in affected for oid in edges.get(h,[])}-affected
    refs=[p for p,(_,oid) in active.items() if oid in old]
    groups=Counter(k.split('/')[0]+Path(k).suffix for k in refs)
    assert len(old)==368 and len(refs)==370
    assert [k for k in refs if k.endswith('.py')]==[both.FIG]
    assert all(k.endswith(('/archived-cases-v1.json','/invariants.json')) for k in refs if k.startswith('labs/'))
    assert {k for k in refs if k.startswith('docs/')}=={
        'docs/public/labs/119-failure-evidence/archived-cases-v1.json',
        'docs/.vitepress/theme/data/failure-evidence-examples.json'}
    target=second['targets']
    types=Counter(('tip' if r['current'] else 'prior')+('/member' if chain else '/file')
                  for r in target.values() for chain,n in r['locations'])
    return dict(driver=second['driver'],fields=second['totals'],matchedObjects=len(target),
                locations=types,broadOnly=len(first['matches'].keys()-target.keys()),
                fieldOnly=len(target.keys()-first['matches'].keys()),dependencies=len(old),
                paths=len(refs),categories=groups)


def assemble(work):
    load=lambda name:read(work/(name+'.json'))
    view=runner.reopen(work)
    first,second=load('scan'),load('fields')
    info=references(view,work/'screened.git',first,second)
    again=load('repeat')
    original=load('tail')
    current=load('tail-reviewed') if (work/'tail-reviewed.json').is_file() else original
    assert {**original,'driver':current['driver']}==current
    broad=tail.audit_remaining(view,work/'screened.git',current)
    broad.update(scanDriver=original['driver'],logSHA256=digest(work/'repeat.json'))
    return dict(program=digest(SELF),initial=summary(first),detail=info,projection=load('projection'),
                tensor=load('tensor'),tail=current,exceptions=broad,repeat=summary(again),both=load('both'),
                web=load('web'),render=digest(WEB),knownFieldsRemaining=0,uploaded=False)


def check(d):
    assert d['program']==digest(SELF) and not d['uploaded'] and d['knownFieldsRemaining']==0
    a,b=d['initial'],d['repeat']
    assert a['tip']==ORIGINAL==runner.TIP and b['tip']==SCREENED
    assert a['objects']=={'commit':2266,'tree':27643,'blob':110306} and a['paths']==127911
    assert a['bytes']==14041109581 and a['broadObjects']==1130
    assert b['objects']=={'commit':2271,'tree':27665,'blob':110345} and b['broadObjects']==6
    review=d['exceptions']
    assert review['objects']==6 and review['example']==review['markdown']==2 and review['ellipsis']==review['test']==1
    assert review['scanDriver'] in (digest(tail.SELF),'2461d98e779831b44b9c78e322a2c5796bd598484b796cd104b0e2ed73977cb1')
    assert review['logSHA256']=='5b8ba739baadd5a90f9a91e9d55ed1ff7693ae83146055cd02b4c7091012378a'
    assert b['files']['tip/member']==421296 and b['files']['prior/member']==66227
    assert a['reachable']==runner.edition['replay']['reachable']
    for k in ('program','downloads','media','inputs','invalidOuterOnly','references','compared','tiles','imports'):
        assert a[k]==b[k],k
    assert a['program']==digest(scan.SELF)
    assert a['inputs']=={k:digest(HERE/k) for k in a['inputs']}
    assert len(a['references'])==29 and len(a['invalidOuterOnly'])==2
    assert a['downloads']==dict(site=172,history=20,release=29)
    assert a['media']==dict(lessonRGB=dict(distinct=128,counts={'tip/file':128,'tip/member':12}))
    assert sum(a['tiles'].values())==39408 and sorted(t['bytes'] for t in a['imports'].values())==[1,2,297,1245,6584,11357,17717]
    assert a['compared']==dict(materials=23,samples=4,data=60000,wav=62,flac=29,lesson=128)
    q=d['detail']
    assert q['driver']==digest(fields.SELF) and q['matchedObjects']==1130
    assert q['fields']=={'outer':110306,'members':491281,'prior/file':798,'prior/member':183,'tip/file':766}
    assert q['locations']=={'prior/file':798,'prior/member':33,'tip/file':327}
    assert q['broadOnly']==q['fieldOnly']==3 and q['dependencies']==368 and q['paths']==370
    p=d['projection']
    assert p['program']==digest(tail.m.SELF) and p['archived']==digest(tail.m.REVIEW)
    assert p['base']==ORIGINAL and p['reader']==PROJECTED and not p['uploaded']
    assert p['modifiedPaths']==347 and p['modifiedObjects']==338 and p['replacements']==1141
    assert p['identities']==digest(ROOT/tail.TABLE)==CHART
    assert p['projection']['inputs']==dict(profile=23,occurrences=99,references=11,tensorMembers=[150,150])
    zips=p['projection']['packages']
    assert len(zips)==5 and sum(e['matchedCurrent'] for e in zips)==3
    z=d['tensor']
    assert z['reader']==PROJECTED and z['released'] and z['tests']==3
    assert z['test']==digest(ROOT/tests.TEST) and z['tool']==digest(ROOT/tests.PYTHON) and z['program']==digest(tests.SELF)
    assert z['scan']['archives']==201 and z['scan']['gitBlobs']==330 and not z['scan']['rebound']
    assert z['records']==runner.edition['build']['selection']['records']
    u=d['tail']
    assert u['driver']==digest(tail.SELF) and not u['uploaded']
    assert u['author']==tail.PIN and u['base']==runner.edition['update']['private']
    assert u['reader']==b['tip'] and u['tree']==b['tree'] and u['reachable']==b['reachable']
    assert u['objects']==sum(b['objects'].values())==140281
    assert u['protected']==1141 and u['excluded']==34 and u['additional']==1
    assert u['fields']['mentions']==38 and u['fields']['field_files']==0
    data=d['both']
    assert data['program']==digest(both.SELF)
    assert all(digest(ROOT/f)==h for f,h in data['inputs'].items())
    r,s=data['rows']
    assert r['commit']==SCREENED and s['commit']==tail.PIN
    assert r['samples']==s['samples'] and all(r['drawing'][k]==s['drawing'][k] for k in ('svg_sha256','png'))
    for item in (r,s):
        assert item['records']==346 and item['tests']==12 and item['negatives']==5 and item['temporaryRemoved']
    assert d['web']['pin']==tail.PIN and d['web']['catalog']==560 and d['render']==digest(WEB)
    assert [sum(row[k] for row in d['web']['details']) for k in ('local','anchors','assets','repo')]==[12,7,12,5]
    print('offline checks passed',u['reader'],u['objects'],b['files']['tip/member']+b['files']['prior/member'])


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    if len(sys.argv)>1:
        work=Path(sys.argv[1]).resolve(strict=True)
        result=assemble(work)
        check(result)
        assert not NOTE.exists()
        write(NOTE,result)
    check(read(NOTE))
