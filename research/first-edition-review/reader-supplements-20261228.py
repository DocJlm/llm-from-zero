"""Local projection only. Borrow author objects while rebuilding and testing, then discard the view."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
from copy import deepcopy
import os
import json
import sys
import subprocess
import shutil
from part17_reader_zip import ROOT,HERE,read,write,digest

rec=import_module('reader-paired-20261228-recover')
builder=import_module('reader-paired-20261228-build')
h=rec.history
git,trial,his,p=h.git,h.trial,h.his,h.p
PIN='fdff735bb7d8a4fcdcb987d0692bd477cb91e67d'
PREVIOUS=read(HERE/'reader-paired-20261228-recovery.json')
SELF=Path(__file__).resolve()
VERSION='docs/.vitepress/notice-versions.json'


def emit(data):
    return (json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode()


def supplement(plan,versions):
    obj=json.loads(plan)
    assert emit(obj)==plan and len(obj['release'])==29 and len(obj['history'])==20
    for a in versions:
        [row]=[r for r in obj['release'] if a['path']==r['path']]
        assert (row['bytes'],row['sha256'])==(a['previousBytes'],a['previous'])
        row.update(bytes=a['bytes'],sha256=a['current'])
    return emit(obj)


def previous_view(config,view):
    old=rec.prepare(config)
    old.update(PREVIOUS['expected'])
    original=rec.recipe.SOURCE
    assert original==rec.BASE and not view.exists()
    try:
        rec.recipe.SOURCE=rec.AUTHOR
        receipt=rec.recipe.replay(old,view)
        assert all(receipt[k]==PREVIOUS[k] for k in ('tip','commits','objects','reachable','new','shared'))
        print('previous',receipt['tip'],receipt['objects'],flush=True)
    finally:
        rec.recipe.SOURCE=original
    return old


def transitions():
    changes=his.transitions(git(ROOT,*his.RAW[:-1],rec.AUTHOR+'..'+PIN))
    assert len(changes)==4 and changes[-1][0]==PIN and sum(len(rows) for _,rows in changes)==77
    assert len({name for _,rows in changes for name,*_ in rows})==75
    return changes


def patch_plan(before,authored,versions):
    # Carry the reader history forward; only four contemporary attachments may change.
    updated=supplement(before,versions)
    baseline=git(ROOT,'show',rec.AUTHOR+':'+p.MANIFEST)
    assert supplement(baseline,versions)==authored
    a,b=map(json.loads,(authored,updated))
    assert list(a)==list(b)==['release','history']
    assert a['release']==b['release'] and a['history']!=b['history']
    assert b['history']==json.loads(before)['history']
    return updated


def extend(view,old,changes):
    blocked,_=h.verify.verify()
    contact=h.prev.source.contact()
    deny=h.prev.source.needles(contact)
    local=his.variants(his.scan.local_paths(his.source.profile()))
    start=rec.READER
    assert git(view,'rev-parse','HEAD').decode().strip()==start
    source=p.step.files(ROOT,rec.AUTHOR)
    target=p.step.files(view,start)
    prior={k:v for k,v in target.items() if v!=source[k]}
    missing=set(source)-target.keys()
    assert len(missing)==8 and len(prior)==1341 and len(blocked)==34
    assert trial.summary(missing)==h.proof['build']['difference']['omittedDigest']
    touched={n for _,rows in changes for n,*_ in rows}
    assert touched & prior.keys()=={'HANDOFF.md',p.MANIFEST} and not touched & missing
    base=p.repo.reachable(view,start)
    assert trial.summary(base)==old['reachable'] and not base & blocked
    versions=json.loads(git(ROOT,'show',PIN+':'+VERSION))
    assert len(versions)==4
    plan=git(view,'show',start+':'+p.MANIFEST)
    with TemporaryDirectory(dir=view.parent) as scratch:
        files,stats=trial.delta(Path(scratch),changes,{},blocked)
        assert not stats['field_files'] and not read(Path(scratch)/'delta-fields.json')
        assert (stats['new_handoffs'],stats['mentions'],stats['members'])==(2,76,9015)
        assert all(not h.prev.source.matched(f.read_bytes(),deny) for f in files.values())
        [oid]=[key for _,rows in changes for n,_,_,_,key in rows if n==p.MANIFEST]
        safe=patch_plan(plan,files[oid].read_bytes(),versions)
        files[oid].write_bytes(safe)
        ids={key:trial.identify('blob',f.read_bytes()) for key,f in files.items()}
        assert all((ids[key]!=key)==(name in prior) for _,rows in changes for name,*_,key in rows)
        trial.store_files(view,'blob',{ids[key]:file for key,file in files.items() if ids[key]!=key})
    git(view,'read-tree',start)
    left,right=rec.AUTHOR,start
    pairs=[]
    for rev,rows in changes:
        commands=[]
        for name,oldmode,old_id,mode,key in rows:
            assert key!=trial.ZERO and mode=='100644'
            if old_id==trial.ZERO:
                assert name not in target and name not in source
            else:
                assert source[name]==(oldmode,old_id)
                expected=ids.get(old_id,prior[name][1] if name in prior else old_id)
                assert target[name]==(oldmode,expected)
            source[name]=mode,key
            target[name]=mode,ids[key]
            commands.append((mode+' '+ids[key]+'\t'+name+'\0').encode())
        git(view,'update-index','-z','--index-info',data=b''.join(commands))
        tree=git(view,'write-tree').decode().strip()
        raw=git(ROOT,'cat-file','commit',rev)
        assert raw.splitlines()[1]==b'parent '+left.encode()
        clean=h.prev.last.mask.render(raw,contact,right,deny,tree)
        assert raw.split(b'\n\n',1)[1]==clean.split(b'\n\n',1)[1] and not his.matches(clean,local)
        right=git(view,'hash-object','-w','-t','commit','--stdin',data=clean).decode().strip()
        assert trial.identify('commit',clean)==right
        left=rev
        pairs.append([left,right])
    assert left==PIN and source==p.step.files(ROOT,PIN) and target==p.step.files(view,right)
    assert set(source)-target.keys()==missing and not target.keys()-source.keys()
    assert {k for k in target if target[k]!=source[k]}==prior.keys()
    assert all(target[k]==prior[k] for k in prior.keys()-touched)
    assert git(view,'show',right+':'+p.MANIFEST)==safe and not target.keys() & h.pr.clips
    assert target[h.pr.voice.ZIP][1]==h.pr.blocked['current']
    now=p.repo.reachable(view,right)
    assert base<now and not now & blocked and not now & {a for a,b in ids.items() if a!=b}
    for key,kind,data in trial.raw_items(view,sorted(now-base)):
        assert trial.identify(kind,data)==key and not h.prev.source.matched(data,deny)
        assert not his.matches(data,local)
    git(view,'fsck','--connectivity-only','--no-dangling',right)
    git(view,'read-tree','--empty')
    git(view,'update-ref','refs/heads/candidate',right,start)
    assert git(view,'rev-list','--count',right).strip()==b'1966'
    authors=p.repo.reachable(ROOT,PIN)
    result=dict(source=PIN,tip=right,commits=1966,objects=len(now),reachable=trial.summary(now),
                inputObjects=len(authors),shared=len(now & authors),pairs=pairs,scanned=stats,omitted=len(missing),
                modified=len(prior),blocked=len(blocked),added=len(now-base),tree=tree,
                originalTable=sha256(plan).hexdigest(),table=sha256(safe).hexdigest(),
                retainedHistory=len(json.loads(safe)['history']),changedAttachments=len(versions))
    print('reader',right,len(now),len(now-base),'table',result['table'],flush=True)
    return result,target


def run(config,old,cpu):
    assert not config.is_relative_to(ROOT) and not old.is_relative_to(ROOT)
    assert digest(config)==PREVIOUS['privateInput'] and shutil.disk_usage(config.parent).free>4000000000
    h.b.repo.last.shell()
    changes=transitions()
    with TemporaryDirectory(prefix='message-reader-',dir=config.parent) as name:
        work=Path(name).resolve()
        view=work/'view.git'
        print('reconstruct',len(changes),'new commits',flush=True)
        baseline=previous_view(config,view)
        with h.source_only(view):
            result,target=extend(view,baseline,changes)
            check=import_module('reader-supplements-20261228-check')
            tests=check.run(work,view,old,target,result,changes,cpu)
        assert not (view/'objects/info/alternates').exists() and not git(view,'remote')
    assert not work.exists()
    return dict(projection=result,tests=tests,program=digest(SELF),check=digest(check.SELF),
                temporary=True,removed=True,authorObjectsBorrowed=True,independentReceiver=False,uploaded=False)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    data=run(*(Path(arg).resolve(strict=True) for arg in sys.argv[1:]))
    out=SELF.with_suffix('.json')
    if out.exists():
        assert read(out)['projection']==data['projection']
    else:
        write(out,data)
    print('verified, temporary files removed',data['projection']['tip'])
