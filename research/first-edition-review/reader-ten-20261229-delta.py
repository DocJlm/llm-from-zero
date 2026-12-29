"""Exercise a local incremental reader transfer, keeping old objects in one disposable view."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
from collections import Counter
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

driver=import_module('reader-ten-20261229')
builder=import_module('reader-standalone-20261228-build')
git,base,h,p,trial,prev=driver.git,driver.base,driver.h,driver.p,driver.trial,driver.prev
PIN=driver.PIN
SELF=Path(__file__).resolve()
inputs=import_module('reader-parts09-10-20261229')
OLD=driver.eight['link']
START=OLD['reader']
BASE=OLD['author']
assert (BASE,START)==(inputs.BASE,inputs.START) and git(ROOT,'rev-parse',PIN+'^').decode().strip()==inputs.PIN


def project(work):
    assert read(work/'verified.json')==dict(base=START,pin=PIN,program=digest(driver.SELF),replay=driver.eight['replay'])
    view=work/'view.git'
    assert not git(view,'remote') and git(view,'rev-parse','HEAD').strip().decode()==START
    changes=h.his.transitions(git(ROOT,*h.his.RAW[:-1],BASE+'..'+PIN))
    assert len(changes)==23 and changes[-1][0]==PIN and sum(len(c) for _,c in changes)==184
    blocked,_=h.verify.verify()
    source=p.step.files(ROOT,BASE)
    reader=p.step.files(view,START)
    missing=source.keys()-reader.keys()
    diff={n:row for n,row in reader.items() if source[n]!=row}
    assert len(missing)==8 and len(diff)==1341 and trial.summary(missing)==h.proof['build']['difference']['omittedDigest']
    touched={n for _,rows in changes for n,*_ in rows}
    assert len(touched)==162 and touched & diff.keys()=={'HANDOFF.md'},touched & diff.keys()
    assert not touched & missing and p.MANIFEST not in touched
    assert len([n for n in touched if n.startswith('docs/zh-cn/')])==21
    previous=p.repo.reachable(view,START)
    assert len(previous)==OLD['objects'] and trial.summary(previous)==OLD['reachable']
    addr=prev.source.contact()
    deny=prev.source.needles(addr)
    local=h.his.variants(h.his.scan.local_paths(h.his.source.profile()))
    with TemporaryDirectory(dir=work) as temp:
        files,scan=trial.delta(Path(temp),changes,{},blocked)
        assert read(Path(temp)/'delta-fields.json')==[]
        assert scan['new_handoffs']==12 and scan['members']==0 and scan['field_files']==0
        assert scan['objects']==scan['statuses']==184
        audit=read(inputs.SELF.with_suffix('.json'))
        assert audit['base']==BASE and audit['author']==inputs.PIN and audit['reader']==START
        assert audit['driver']==digest(inputs.SELF) and audit['released'] and not audit['uploaded']
        assert audit['lessons']['courses']==21 and audit['lessons']['goals']==89
        check=audit['packages']
        assert len(check)==3
        reviewed=dict(receipt=digest(inputs.SELF.with_suffix('.json')),through=inputs.PIN,fields=[])
        ids={k:trial.identify('blob',v.read_bytes()) for k,v in files.items()}
        assert all((ids[k]!=k)==(name=='HANDOFF.md') for _,rows in changes for name,*_,k in rows)
        trial.store_files(view,'blob',{ids[k]:v for k,v in files.items() if ids[k]!=k})
    git(view,'read-tree',START)
    left,right=BASE,START
    pairs=[]
    for rev,rows in changes:
        commands=[]
        for name,oldmode,original,mode,oid in rows:
            assert mode=='100644' and oid!=trial.ZERO
            if original==trial.ZERO:
                assert name not in source and name not in reader
            else:
                assert source[name]==(oldmode,original)
                assert reader[name]==(oldmode,ids.get(original,diff.get(name,('',original))[1]))
            source[name]=(mode,oid)
            reader[name]=(mode,ids[oid])
            commands.append((mode+' '+ids[oid]+'\t'+name+'\0').encode())
        git(view,'update-index','-z','--index-info',data=b''.join(commands))
        tree=git(view,'write-tree').decode().strip()
        raw=git(ROOT,'cat-file','commit',rev)
        assert raw.splitlines()[1]==b'parent '+left.encode()
        clean=prev.last.mask.render(raw,addr,right,deny,tree)
        assert clean.split(b'\n\n',1)[1]==raw.split(b'\n\n',1)[1]
        key=git(view,'hash-object','-w','-t','commit','--stdin',data=clean).decode().strip()
        assert key==trial.identify('commit',clean)
        assert git(view,'rev-parse',key+'^').decode().strip()==right
        left,right=rev,key
        pairs.append([rev,key])
    assert left==PIN and source==p.step.files(ROOT,PIN) and reader==p.step.files(view,right)
    assert source.keys()-reader.keys()==missing and not reader.keys()-source.keys()
    assert {n for n,v in reader.items() if source[n]!=v}==diff.keys()
    assert all(reader[n]==diff[n] for n in diff.keys()-touched)
    assert reader[h.pr.voice.ZIP][1]==h.pr.blocked['current']
    assert git(view,'show',START+':'+p.MANIFEST)==git(view,'show',right+':'+p.MANIFEST)
    assert not any(n.startswith('docs/public/') for n in touched)
    for path,spec in check.items():
        for tip in (START,right):
            raw=git(view,'show',tip+':docs/public/'+path)
            assert sha256(raw).hexdigest()==spec['sha256'] and len(raw)==spec['download']
    live=p.repo.reachable(view,right)
    added=live-previous
    assert previous<live and len(blocked)==34 and not live & blocked and not live & set(k for k in ids if ids[k]!=k)
    types=Counter()
    for k,t,raw in trial.raw_items(view,sorted(added)):
        assert not prev.source.matched(raw,deny) and not h.his.matches(raw,local) and trial.identify(t,raw)==k
        types[t]+=1
    assert types['commit']==23
    git(view,'read-tree','--empty')
    git(view,'fsck','--connectivity-only','--no-dangling',right)
    print('reader update',right,len(live),types,flush=True)
    # Pack only the exact new objects. The transport is checked without using ANY alternate.
    data=git(view,'pack-objects','--stdout','--no-reuse-delta','--threads=1',
             data=('\n'.join(sorted(added))+'\n').encode())
    assert data[:4]==b'PACK' and int.from_bytes(data[8:12],'big')==len(added)
    dest=work/'incoming.git'
    dest.mkdir()
    git(dest,'init','--quiet','--bare','--initial-branch=edition')
    assert not trial.inventory(dest) and not git(dest,'remote')
    git(dest,'index-pack','--stdin',data=data)
    pack,=(dest/'objects/pack').glob('*.pack')
    assert not (dest/'objects/info/alternates').exists() and not git(dest,'for-each-ref')
    assert digest(pack)==sha256(data).hexdigest() and pack.stat().st_nlink==1
    git(dest,'verify-pack',str(pack.with_suffix('.idx')))
    received=trial.inventory(dest)
    assert received.keys()==added and not received.keys() & previous
    for k,t,raw in trial.raw_items(dest,sorted(added)):
        assert received[k]==(t,len(raw)) and trial.identify(t,raw)==k
    print('standalone delta verified',len(added),len(data),flush=True)
    # Use the old local object store only after independently reading every transmitted object.
    alt=dest/'objects/info/alternates'
    with alt.open('xb') as f:
        f.write(((view/'objects').resolve(strict=True).as_posix()+'\n').encode())
    git(dest,'update-ref',p.a.anchor,right,trial.ZERO)
    assert p.repo.reachable(dest,right)==live and p.step.files(dest,right)==reader
    public=prev.source.validate(dest,right,prev.source.MASK)
    private=prev.source.validate(ROOT,PIN,addr)
    assert len(public)==len(private)==2022 and not set(private)&live
    assert list(map(list,zip(private[-23:],public[-23:],strict=True)))==pairs
    assert not git(dest,'remote') and not git(view,'remote')
    git(dest,'fsck','--connectivity-only','--no-dangling',right)
    result=dict(start=START,private=PIN,candidate=right,pairs=pairs,commits=len(public),objects=len(live),
                reachable=trial.summary(live),tree=tree,changes=len(touched),scan=scan,added=types,
                transferred=len(data),pack=digest(pack),index=digest(pack.with_suffix('.idx')),newIDs=trial.summary(added),
                table=base.BEFORE['table'],reviewed=reviewed,downloads=check,blocked=len(blocked),omitted=len(missing),modified=len(diff),
                baseObjects=len(previous),independentDelta=True,borrowedBase=True,fullIndependent=False,
                remotes=0,program=digest(SELF),uploaded=False)
    write(work/'update.json',result)


def checkout(work,old):
    update=read(work/'update.json')
    tip=update['candidate']
    dest,repo=work/'incoming.git',work/'reader'
    assert not repo.exists() and not git(dest,'remote')
    files=p.step.files(dest,tip)
    changes=h.his.transitions(git(ROOT,*h.his.RAW[:-1],BASE+'..'+PIN))
    names=builder.check.select(dest,old,files,changes)
    names.update(n for n in files if n.startswith('labs/37-data-mixture-packing/outputs/cpu-float64-20260920/')
                 and n.endswith(('vocabulary.json','-events.jsonl')))
    names.update(['labs/54-small-sft/vocabulary.json',
                  'research/first-edition-review/reader-parts01-08-20261229.py',
                  'research/first-edition-review/part17_reader_zip.py','labs/23-language-generation/language_generation.py'])
    assert len(names)>=9462 and not names & h.pr.clips
    git(dest,'worktree','add','--detach','--no-checkout',str(repo),tip)
    assert (repo/'.git').is_file() and not git(repo,'remote')
    selected=base.source.builder.selector.checkout(repo,old,files,names,tip)
    assert selected['selected']==len(names)
    assert digest(repo/p.MANIFEST)==update['table']
    assert digest(repo/h.pr.voice.ZIP)==h.pr.voice.CURRENT
    table=p.a.v.table(git(repo,'show',tip+':'+p.a.v.TABLE))
    records=p.a.v.verify(table,p.a.v.load(repo,tip,table))
    assert records==h.proof['build']['difference']['records'] and records['paths']==4205
    prev.verify(repo,tip)
    write(work/'selected.json',dict(tip=tip,files=selected,records=records,driver=digest(SELF),
            selector=digest(builder.check.SELF),checkout=digest(base.source.builder.selector.SELF)))
    print('checked out',selected,flush=True)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    work=driver.directory(sys.argv[1])
    if not (work/'update.json').exists():
        project(work)
    if not (work/'selected.json').exists():
        checkout(work,Path(sys.argv[2]).resolve(strict=True))
