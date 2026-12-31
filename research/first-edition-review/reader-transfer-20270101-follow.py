"""Check the six subsequent maintenance commits, including the updated reader instructions."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

source=import_module('reader-transfer-20270101-source')
last=source.edition
base,prior,run=last.base,last.prior,last.run
m,git,trial=last.m,last.git,last.trial
SELF=Path(__file__).resolve()
OUT=SELF.with_suffix('.json')
receipt=read(source.segments.RECEIPT)
FIRST=last.PIN
PIN='ec8646790fb9ff483a06d6778e1f3d5edff3fd04'
START=receipt['update']['candidate']
EXPECTED=2318
COUNT=6
PROJECT='research/PROJECT.md'


def project(repo,items,pat,blocked):
    # The older projection already masks this document. Apply only the identical two-line addition.
    row,=[r for _,steps in items for r in steps if r[0]==PROJECT]
    key=row[-1]
    assert key not in blocked
    original=git(ROOT,'show',FIRST+':'+PROJECT)
    previous=git(repo,'show',START+':'+PROJECT)
    current=git(ROOT,'show',PIN+':'+PROJECT)
    assert key==m.scan.git_id('blob',current)
    first,extra,tail=current.split(b'\n\n',2)
    assert first+b'\n\n'+tail==original and previous.startswith(first+b'\n\n')
    assert sha256(extra).hexdigest()=='d84bcf172945c3a967b46db02ef2b9bb375f8ced37c3f87dfe5f3ee322e47437'
    assert b'\n' not in extra and len(current)-len(original)==355
    public=first+b'\n\n'+extra+b'\n\n'+previous[len(first)+2:]
    home=trial.history.source.profile()
    clean=trial.tree_trial.trial.prior
    mask=clean.masks(Path(home))
    for before,after in [(original,previous),(current,public)]:
        rebuilt,n=clean.replace_home(before,mask)
        assert n==15 and rebuilt==after and clean.compare(before,after,mask,{})==n
        homes=trial.history.scan.local_paths(home)
        assert not trial.history.scan.scan_text(after,homes)[1]
        assert trial.tree_trial.safe_bytes(after,[PROJECT],trial.history.variants(homes))==0
        assert not m.fields.matches(after,pat) and not m.scan.windows(after)[1]
    return key,public


def append(view,repo):
    work=repo.parent
    items=run.h.his.transitions(git(ROOT,*run.h.his.RAW[:-1],FIRST+'..'+PIN))
    assert len(items)==COUNT and items[-1][0]==PIN
    original=run.p.step.files(ROOT,FIRST)
    active=run.p.step.files(repo,START)
    parent=run.p.repo.reachable(repo,START)
    blocked,_=run.h.verify.verify()
    assert len(blocked)==34 and trial.summary(parent)==receipt['update']['reachable']
    assert not git(ROOT,'diff','--name-only',FIRST,PIN,'--','docs/public','scripts/pages-downloads.json','labs')
    assert digest(last.SELF)==receipt['update']['program']
    pat=m.fields.patterns(view)
    ids={}
    handoffs={k for _,steps in items for name,_,_,_,k in steps if name=='HANDOFF.md'}
    extra=0
    special,cleaned=project(repo,items,pat,blocked)
    ids[special]=m.emit(repo,'blob',cleaned)
    assert special!=ids[special]
    with TemporaryDirectory(dir=work) as temp:
        files,stats=trial.delta(Path(temp),items,{special:ids[special]},blocked)
        assert read(Path(temp)/'delta-fields.json')==[]
        assert stats['objects']==32 and stats['statuses']==33 and stats['members']==0
        assert stats['field_files']==0 and stats['new_handoffs']==1 and stats['mentions']==38
        assert stats['bytes']==2355059
        for h,path in files.items():
            raw=path.read_bytes()
            data,n=m.fields.redact(raw,pat)
            assert n==int(h in handoffs)
            assert not m.fields.matches(data,pat) and not m.scan.windows(data)[1]
            extra+=n
            ids[h]=m.emit(repo,'blob',data) if h in handoffs else m.scan.git_id('blob',data)
    assert extra==len(handoffs)==1 and {k for k,v in ids.items() if k!=v}==handoffs|{special}
    assert not Path(temp).exists()
    person=prior.prev.source.contact()
    deny=prior.prev.source.needles(person)
    local=run.h.his.variants(run.h.his.scan.local_paths(run.h.his.source.profile()))
    git(repo,'read-tree',START)
    left,right=FIRST,START
    pairs=[]
    for rev,steps in items:
        instructions=[]
        for name,oldmode,old,mode,h in steps:
            assert not m.fields.matches(name.encode(),pat)
            assert mode=='100644' and h in ids
            assert original.get(name,('000000',trial.ZERO))==(oldmode,old)
            if name not in ('HANDOFF.md',PROJECT):assert original.get(name)==active.get(name),name
            original[name]=mode,h
            active[name]=mode,ids[h]
            instructions.append((mode+' '+ids[h]+'\t'+name+'\0').encode())
        git(repo,'update-index','-z','--index-info',data=b''.join(instructions))
        tree=git(repo,'write-tree').decode().strip()
        raw=git(ROOT,'cat-file','commit',rev)
        assert raw.splitlines()[1]==b'parent '+left.encode()
        clean=prior.prev.last.mask.render(raw,person,right,deny,tree)
        assert raw.split(b'\n\n',1)[1]==clean.split(b'\n\n',1)[1]
        left,right=rev,m.emit(repo,'commit',clean)
        pairs.append([left,right])
    git(repo,'read-tree','--empty')
    assert original==run.p.step.files(ROOT,PIN)
    assert active==run.p.step.files(repo,right)
    live=run.p.repo.reachable(repo,right)
    initial=run.p.repo.reachable(view,run.TIP)
    # No object removed by the preceding screening may become reachable again.
    assert parent<live and not live.intersection((initial-parent)|blocked|handoffs|{special})
    assert not live.intersection(run.p.repo.reachable(repo,base.OLD)-parent)
    extra_types=Counter()
    for oid,kind,raw in m.scan.stream(repo,sorted(live-parent)):
        assert not prior.prev.source.matched(raw,deny) and not run.h.his.matches(raw,local)
        assert not m.fields.matches(raw,pat) and not m.scan.windows(raw)[1]
        extra_types[kind]+=1
    assert extra_types['commit']==COUNT
    private=prior.prev.source.validate(ROOT,PIN,person)
    public=prior.prev.source.validate(repo,right,prior.prev.source.MASK)
    assert len(public)==len(private)==EXPECTED+COUNT and not set(private)&live
    assert list(map(list,zip(private[-COUNT:],public[-COUNT:],strict=True)))==pairs
    git(repo,'fsck','--connectivity-only','--no-dangling',right)
    assert not git(repo,'remote') and not git(repo,'for-each-ref')
    trace=dict(program=digest(SELF),source=digest(base.SELF),private=PIN,candidate=right,
               start=START,tree=tree,reachable=trial.summary(live),objects=len(live),
               commits=len(public),pairs=pairs,extended=extra_types,baseObjects=len(parent),
               table=sha256(git(repo,'show',right+':'+run.p.MANIFEST)).hexdigest(),
               blocked=len(blocked),stillAbsent=len(initial-parent),scan=stats,
               additional=extra,packages=receipt['update']['packages'],field=[],previous=receipt['update']['program'],uploaded=False)
    assert not git(repo,'diff','--name-only',START,right,'--','docs','scripts','labs','.github','publishing/*.py','tests')
    assert git(repo,'show',right+':'+PROJECT)==cleaned
    assert trace['table']==receipt['update']['table']
    trace['project']=dict(length=len(cleaned),inserted=355,masked=15,sha256=sha256(cleaned).hexdigest())
    write(work/'revision.json',trace)
    print('checked appended commits',right,len(live),extra_types,flush=True)
    return trace


def prepare(work):
    repo,plan,expected=source.verify(work)
    assert START==plan['reader'] and len(expected)==140890
    view,again=base.reopen(work)
    assert repo==again
    return append(view,repo)


def verify(report):
    record=report['revision']
    delivery=report['delivery']
    assert record['program']==digest(SELF) and record['private']==PIN and record['start']==START
    assert record['commits']==EXPECTED+COUNT==2324 and record['baseObjects']==140890
    assert record['candidate']==delivery['last'] and delivery['base']==START
    assert record['objects']-record['baseObjects']==sum(record['extended'].values())==delivery['received']
    assert record['extended']['commit']==COUNT and len(record['pairs'])==COUNT
    assert record['project']['masked']==15 and record['project']['inserted']==355 and record['project']['length']==207903
    assert record['blocked']==34 and record['stillAbsent']==12262 and not record['uploaded']
    assert record['table']==receipt['update']['table'] and len(delivery['ids'])==64
    assert 0<delivery['bytes']<2**31-1 and report['packs']==17
    assert report['verified'] and not report['uploaded'] and report['independent']
    assert report['pathCount']>128129 and report['basis']==digest(source.segments.RECEIPT)
    print('verified extension',record['candidate'],record['objects'],report['pathCount'],delivery['bytes'],flush=True)


def receive(work,repo,dest,report,push,state):
    assert report['reader']==START and report['independent'] and not report['uploaded']
    file=work/'revision.json'
    if not file.exists():prepare(work)
    current=read(file)
    assert current['program']==digest(SELF) and current['private']==PIN
    tip=current['candidate']
    old=run.p.repo.reachable(repo,START)
    full=run.p.repo.reachable(repo,tip)
    added=full-old
    assert trial.summary(full)==current['reachable'] and trial.summary(old)==report['reachable']
    row=dict(base=START,last=tip,counts=current['extended'],ids=trial.summary(added))
    before=state(dest,START)
    delta,seen=push(repo,dest,row)
    after=state(dest,tip)
    assert seen==added and len(before)==16 and len(after)==17
    latest,=after-before
    git(dest,'verify-pack',str(latest.with_suffix('.idx')))
    git(dest,'fsck','--strict','--full','--no-dangling',tip)
    assert run.p.repo.reachable(dest,tip)==full and trial.inventory(dest).keys()==full
    assert git(dest,'rev-parse',tip+'^{tree}').decode().strip()==current['tree']
    paths=run.p.step.files(dest,tip)
    assert paths==run.p.step.files(repo,tip)
    assert not git(dest,'diff','--name-only',START,tip,'--','docs','scripts','labs','.github','publishing/*.py','tests')
    assert sha256(git(dest,'show',tip+':'+PROJECT)).hexdigest()==current['project']['sha256']
    assert state(dest,tip)==after
    result=dict(revision=current,delivery=delta,packs=len(after),pathCount=len(paths),verified=True,
                basis=digest(source.segments.RECEIPT),uploaded=False,independent=True)
    verify(result)
    return result


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    run.h.b.repo.last.shell()
    if len(sys.argv)>1:
        path=Path(sys.argv[1]).resolve(strict=True)
        assert not (path/'revision.json').exists()
        prepare(path)
    else:
        transfer=import_module('reader-transfer-20270101')
        report=read(OUT)
        assert report['released'] and report['transfer']==digest(transfer.SELF)
        transfer.check(read(transfer.OUT))
        verify(report)
