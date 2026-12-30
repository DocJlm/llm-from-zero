"""Reapply five private changes to the screened view in a disposable bare repository."""
from collections import Counter
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

m=import_module('reader-profile-project-20261230')
runner=m.runner
git=runner.git
scan=m.scan
fields=m.fields
SELF=Path(__file__).resolve()
PIN='d8cf8f225d65953db81fe4e80d548f2c21a3d820'
TABLE='research/first-edition-review/reader-path-records-v1.json'


def append(view,repo,projection):
    assert view.parent==repo.parent and repo.name=='screened.git' and repo.resolve(strict=True)==repo
    assert not git(repo,'remote') and not git(repo,'for-each-ref')
    assert git(repo,'rev-parse','--is-bare-repository').strip()==b'true'
    assert (repo/'objects/info/alternates').read_bytes()==(view.joinpath('objects').as_posix()+'\n').encode()
    assert projection['program']==digest(m.SELF) and projection['base']==runner.TIP
    assert projection['identities']==digest(ROOT/TABLE)
    base=runner.edition['update']['private']
    changes=runner.h.his.transitions(git(ROOT,*runner.h.his.RAW[:-1],base+'..'+PIN))
    assert len(changes)==5 and changes[-1][0]==PIN
    start=projection['reader']
    blocked,_=runner.h.verify.verify()
    pat=fields.patterns(view)
    previous=runner.p.repo.reachable(repo,start)
    assert runner.trial.summary(previous)==projection['reachable']
    original=runner.p.repo.reachable(view,runner.TIP)
    targets=read(view.parent/'fields.json')['targets']
    assert len(targets)==1130 and targets.keys()<=original-previous
    before=runner.p.step.files(view,runner.TIP)
    active=runner.p.step.files(repo,start)
    changed={p for p in before if before[p]!=active[p]}
    assert len(changed)==347
    protected={before[k][1] for k in changed}|targets.keys()
    assert len(protected)==1141 and protected<=original-previous
    source=runner.p.step.files(ROOT,base)
    ids={}
    fixed={}
    with TemporaryDirectory(dir=repo.parent) as tmp:
        files,stats=runner.trial.delta(Path(tmp),changes,{},blocked)
        assert stats['field_files']==0 and not read(Path(tmp)/'delta-fields.json')
        assert stats['objects']==42 and stats['members']==0
        for oid,path in files.items():
            data,n=fields.redact(path.read_bytes(),pat)
            if n:fixed[oid]=n
            ids[oid]=m.emit(repo,'blob',data) if scan.git_id('blob',data)!=oid else oid
            assert not fields.matches(data,pat)
            if scan.windows(data)[1]:
                assert data==scan.SELF.read_bytes()
                assert [v for v in scan.win.RX.findall(data) if not scan.win.MASK.fullmatch(v)]==[b'placeholder']
    assert not Path(tmp).exists()
    handoffs={oid for _,step in changes for key,_,_,_,oid in step if key=='HANDOFF.md'}
    assert set(fixed)==handoffs=={k for k,v in ids.items() if k!=v} and sum(fixed.values())==1
    prev=runner.prior.prev
    addr=prev.source.contact()
    deny=prev.source.needles(addr)
    left,right=base,start
    git(repo,'read-tree',start)
    pairs=[]
    for rev,rows in changes:
        commands=[]
        for name,oldmode,old,mode,oid in rows:
            assert mode=='100644' and oid in ids and not fields.matches(name.encode(),pat)
            assert source.get(name,('000000',runner.trial.ZERO))==(oldmode,old)
            if name!='HANDOFF.md':assert source.get(name)==active.get(name)
            source[name]=(mode,oid)
            active[name]=(mode,ids[oid])
            commands.append((mode+' '+ids[oid]+'\t'+name+'\0').encode())
        git(repo,'update-index','-z','--index-info',data=b''.join(commands))
        tree=git(repo,'write-tree').decode().strip()
        raw=git(ROOT,'cat-file','commit',rev)
        assert raw.splitlines()[1]==b'parent '+left.encode()
        body=prev.last.mask.render(raw,addr,right,deny,tree)
        assert body.split(b'\n\n',1)[1]==raw.split(b'\n\n',1)[1]
        left,right=rev,m.emit(repo,'commit',body)
        pairs.append([left,right])
    assert source==runner.p.step.files(ROOT,PIN) and active==runner.p.step.files(repo,right)
    assert {p for p in active if before.get(p)!=active[p] and p.startswith('docs/')}=={
        'docs/.vitepress/theme/data/catalog.json','docs/zh-cn/course/12-training-systems/training-profiling.md',
        'docs/zh-cn/labs/failure-evidence.md'}
    live=runner.p.repo.reachable(repo,right)
    assert previous<live and not live.intersection(blocked|protected|handoffs)
    types=Counter()
    for oid,kind,raw in scan.stream(repo,sorted(live-previous)):
        assert not prev.source.matched(raw,deny) and not fields.matches(raw,pat)
        types[kind]+=1
    assert types['commit']==5 and len(blocked)==34
    git(repo,'read-tree','--empty')
    git(repo,'fsck','--connectivity-only','--no-dangling',right)
    return dict(base=base,author=PIN,reader=right,tree=tree,pairs=pairs,fields=stats,additional=sum(fixed.values()),
                protected=len(protected),excluded=len(blocked),objects=len(live),added=types,
                reachable=runner.trial.summary(live),driver=digest(SELF),uploaded=False)


def repeat(view,repo,tail):
    pattern=fields.patterns(view)
    original=scan.windows
    def checked(raw):
        assert fields.matches(raw,pattern)==0
        return original(raw)
    log=view.parent/'repeat.json'
    with patch.object(scan,'windows',checked):
        scan.collect(repo,tail['reader'],log)
    print('broad matches',audit_remaining(view,repo,tail),flush=True)


def audit_remaining(view,repo,tail):
    data=read(view.parent/'repeat.json')
    assert data['tip']==tail['reader'] and data['tree']==tail['tree']
    assert data['program']==digest(scan.SELF) and data['reachable']==tail['reachable']
    pattern=fields.patterns(view)
    # A path ending at a Markdown backtick can make the broad regex cross into the next clause.
    expected={fields.DEMO:'Lin',fields.DUMMY:'...',scan.SELF.relative_to(ROOT).as_posix():'placeholder',
              'research/reading/training-systems-sharding-results-root-record.md':'___________` 以Python',
              'research/reading/training-systems-expert-parallel-results-root-record.md':'___________` 用解释器'}
    seen=Counter()
    for oid,hit in data['matches'].items():
        name,=hit['paths']
        assert name in expected and not hit['members']
        raw=git(repo,'cat-file','blob',oid)
        assert scan.git_id('blob',raw)==oid and not fields.matches(raw,pattern)
        broad=[v.decode() for v in scan.win.RX.findall(raw) if not scan.win.MASK.fullmatch(v)]
        assert broad==[expected[name]],name
        seen[name]+=1
    assert seen==Counter({p:2 if p==fields.DEMO else 1 for p in expected})
    return dict(objects=sum(seen.values()),example=2,ellipsis=1,test=1,markdown=2)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    runner.h.b.repo.last.shell()
    view=runner.reopen(Path(sys.argv[1]))
    work=view.parent
    repo=work/'screened.git'
    proof=append(view,repo,read(work/'projection.json'))
    print('verified tail',proof['reader'],proof['added'],flush=True)
    if '--review' in sys.argv:
        # Preserve how the stream was actually obtained before the original post-check stopped.
        old=read(work/'tail.json')
        assert old['driver']=='2461d98e779831b44b9c78e322a2c5796bd598484b796cd104b0e2ed73977cb1'
        assert {**old,'driver':proof['driver']}==proof
        assert digest(work/'repeat.json')=='5b8ba739baadd5a90f9a91e9d55ed1ff7693ae83146055cd02b4c7091012378a'
        print('broad matches',audit_remaining(view,repo,proof),flush=True)
        write(work/'tail-reviewed.json',proof)
    else:
        write(work/'tail.json',proof)
    if '--repeat' in sys.argv:repeat(view,repo,proof)
