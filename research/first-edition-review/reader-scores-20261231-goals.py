"""Reconcile the 906 original review rows with the actual later reader inputs."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
import json
import subprocess
import sys

from part17_reader_zip import HERE,ROOT,digest,read,write

probes=import_module('reader-integrated-20261230-browser')
previous=import_module('reader-integrated-20261230-goals')
site=import_module('reader-scores-20261231-site')
change=site.build.change
git=site.git
SELF=Path(__file__).resolve()
PREVIOUS=HERE/'course-goals-20261230.json'
REVIEW='research/first-edition-review/'
SLUG='course/12-training-systems/training-profiling'


def sha(raw):
    return sha256(raw).hexdigest()


def connect(repo,mark):
    old=read(PREVIOUS)
    assert digest(PREVIOUS.with_suffix('.mjs'))==old['driver']
    subprocess.run(['node',str(PREVIOUS.with_suffix('.mjs'))],cwd=ROOT,check=True,
                   stdout=subprocess.PIPE,timeout=180)
    original=git(ROOT,'show',old['pin']+':'+site.earlier.CATALOG)
    assert sha(original)==old['catalog']
    catalog=read(repo/site.earlier.CATALOG)
    assert site.catalog_diff(json.loads(original),catalog)==[409,1204]
    records=old['records']
    paths=[]
    for row in records:
        paths.extend([REVIEW+row['note'],REVIEW+row['note'].removesuffix('.md')+'-site.json'])
    assert len(paths)==len(set(paths))==220
    entries=git(repo,'ls-tree','-rz',mark['source'],'--',REVIEW).decode().strip(chr(0)).split(chr(0))
    ids={s.split(chr(9),1)[1]:s.split()[2] for s in entries}
    lookup={ids[p]:p for p in paths}
    assert len(lookup)==220
    notes={}
    for oid,kind,raw in change.m.scan.stream(repo.parent/'incoming.git',sorted(lookup)):
        assert kind=='blob'
        notes[lookup[oid]]=sha(raw)
    for row in records:
        assert notes[REVIEW+row['note']]==row['noteHash']
        assert notes[REVIEW+row['note'].removesuffix('.md')+'-site.json']==row['siteHash']
    def changed(oldtip,now):
        return set(git(ROOT,'diff','--name-only',oldtip,now,'--','docs/zh-cn').decode().splitlines())
    delta=changed(old['pin'],change.PIN)
    earlier={'docs/zh-cn/'+path+'.md' for path in [probes.LESSON,SLUG,'labs/failure-evidence','papers/ultrascale-pipeline']}
    chain=[read(HERE/(key+'.json')) for key in site.UPDATES]
    start=change.previous.FIRST
    covered=set()
    for run in chain:
        assert run['pin']==start or not changed(start,run['pin'])
        newer=run['after']['files']
        assert changed(run['pin'],run['subject'])=={item['path'] for item in newer}
        for item in newer:
            assert sha(git(ROOT,'show',run['pin']+':'+item['path']))==item['before']
            assert sha(git(ROOT,'show',run['subject']+':'+item['path']))==item['after']
            covered.add(item['path'])
        start=run['subject']
    assert not changed(start,change.PIN)
    actual={r['path'] for entry in chain[-3:] for r in entry['after']['files']}
    assert len(actual)==5 and changed(change.FIRST,change.PIN)==actual
    assert delta==earlier|covered and len(delta)==16
    pages={}
    for row in catalog:
        key='docs/zh-cn/'+row['slug']+'.md'
        raw=(repo/key).read_bytes()
        assert raw==(ROOT/key).read_bytes()
        if key not in delta:continue
        previous=git(ROOT,'show',old['pin']+':'+key)
        assert git(repo,'show',mark['source']+':'+key)==raw and raw!=previous
        pages[key]=dict(earlier=sha(previous),reader=sha(raw),goals=len(row.get('goals',[])) if row['kind']=='course' else 0)
    courses=[r for r in catalog if r['kind']=='course']
    updated=sum(row['goals'] for row in pages.values())
    count=sum(len(r['goals']) for r in courses)
    assert len(courses)==180 and count==906 and updated==56 and pages.keys()==delta
    return dict(previous=old['pin'],table=digest(PREVIOUS),ledgers=len(records),evidence=len(notes),
                courses=len(courses),goals=count,changedGoals=updated,changed=pages)



def run(work,cli):
    repo,mark,stage=site.locate(work)
    audit=connect(repo,mark)
    print('matched',audit['ledgers'],audit['changedGoals'],flush=True)
    with patch.object(previous,'change',change):
        shown=previous.cause(repo,mark,stage)
        profile=previous.rates(work,cli,repo,mark,stage)
    write(work/'current-goals.json',dict(**mark,program=digest(SELF),review=audit,profile=profile,
                                        identities=shown,basis=digest(previous.SELF)))
    print('profiler states',profile['states'],flush=True)
