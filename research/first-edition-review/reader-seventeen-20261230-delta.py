"""Exercise a local incremental reader transfer, keeping old objects in one disposable view."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
from collections import Counter
import sys,json
from part17_reader_zip import ROOT,HERE,read,write,digest

driver=import_module('reader-seventeen-20261230')
builder=import_module('reader-standalone-20261228-build')
git,base,h,p,trial,prev=driver.git,driver.base,driver.h,driver.p,driver.trial,driver.prev
PIN=driver.PIN
SELF=Path(__file__).resolve()
inputs=import_module('reader-parts11-17-20261230')
OLD=driver.latest['correction']
START=OLD['reader']
BASE=OLD['author']
assert (BASE,START)==(inputs.BASE,inputs.START) and git(ROOT,'rev-parse',PIN+'^').decode().strip()==inputs.PIN


def project(work):
    assert read(work/'verified.json')==dict(base=START,pin=PIN,program=digest(driver.SELF),replay=driver.latest['replay'])
    view=work/'view.git'
    assert not git(view,'remote') and git(view,'rev-parse','HEAD').strip().decode()==START
    changes=h.his.transitions(git(ROOT,*h.his.RAW[:-1],BASE+'..'+PIN))
    assert len(changes)==243 and changes[-1][0]==PIN and sum(len(c) for _,c in changes)==1537
    blocked,_=h.verify.verify()
    source=p.step.files(ROOT,BASE)
    reader=p.step.files(view,START)
    missing=source.keys()-reader.keys()
    diff={n:row for n,row in reader.items() if source[n]!=row}
    assert len(missing)==8 and len(diff)==1341 and trial.summary(missing)==h.proof['build']['difference']['omittedDigest']
    touched={n for _,rows in changes for n,*_ in rows}
    assert len(touched)==1290 and touched & diff.keys()=={'HANDOFF.md',p.MANIFEST},touched & diff.keys()
    assert not touched & missing and p.MANIFEST in touched
    assert len([n for n in touched if n.startswith('docs/zh-cn/')])==92
    previous=p.repo.reachable(view,START)
    assert len(previous)==OLD['objects'] and trial.summary(previous)==OLD['reachable']
    addr=prev.source.contact()
    deny=prev.source.needles(addr)
    local=h.his.variants(h.his.scan.local_paths(h.his.source.profile()))
    with TemporaryDirectory(dir=work) as temp:
        files,scan=trial.delta(Path(temp),changes,{},blocked)
        fields=inputs.review_hits(read(Path(temp)/'delta-fields.json'))
        audit=read(inputs.SELF.with_suffix('.json'))
        assert audit['base']==BASE and audit['author']==inputs.PIN and audit['reader']==START
        assert audit['driver']==digest(inputs.SELF) and audit['released'] and not audit['uploaded']
        assert audit['delta']['reviewed']==fields and scan['field_files']==3
        assert scan['new_handoffs']==116 and scan['members']==3758
        assert scan['objects']==1534 and scan['statuses']==1536
        check=audit['packages']
        assert len(check)==3
        reviewed=dict(receipt=digest(inputs.SELF.with_suffix('.json')),through=inputs.PIN,fields=fields)
        before=git(view,'show',START+':'+p.MANIFEST)
        assert sha256(before).hexdigest()==driver.latest['update']['table']
        path='labs/reinforcement-experiments/reinforcement-experiments.zip'
        spec=check[path]
        byte_count=spec['download']
        author=git(ROOT,'show',BASE+':'+p.MANIFEST)
        old,=[r for r in json.loads(author)['release'] if r['path']==path]
        assert old==dict(path=path,bytes=8848137,sha256=spec['previous'])
        def patch(raw):
            for a,b in [(str(old['bytes']),str(byte_count)),(old['sha256'],spec['sha256'])]:
                assert raw.count(a.encode())==1
                raw=raw.replace(a.encode(),b.encode())
            return raw
        entry,=[oid for _,rows in changes for name,_,_,_,oid in rows if name==p.MANIFEST]
        assert patch(author)==files[entry].read_bytes()
        revised=patch(before)
        table=sha256(revised).hexdigest()
        expected=json.loads(before)
        target,=[item for item in expected['release'] if item['path']==path]
        assert target==old
        target.update(bytes=byte_count,sha256=spec['sha256'])
        assert json.loads(revised)==expected and sum(row['bytes'] for row in expected['release'])==738928433
        assert table=='1dae02ddb89384e1a698f9077b47e68be246b60ab38b8d1f7f192675ca065ac1'
        files[entry].write_bytes(revised)
        ids={k:trial.identify('blob',v.read_bytes()) for k,v in files.items()}
        assert all((ids[k]!=k)==(name in {'HANDOFF.md',p.MANIFEST}) for _,rows in changes for name,*_,k in rows if k!=trial.ZERO)
        trial.store_files(view,'blob',{ids[k]:v for k,v in files.items() if ids[k]!=k})
    git(view,'read-tree',START)
    left,right=BASE,START
    pairs=[]
    for rev,rows in changes:
        commands=[]
        for name,oldmode,original,mode,oid in rows:
            if mode=='000000':
                assert oid==trial.ZERO and [name]==audit['delta']['deleted']
                assert source.pop(name)==(oldmode,original) and reader.pop(name)==(oldmode,ids[original])
                commands.append(('0 '+trial.ZERO+'\t'+name+'\0').encode())
                continue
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
    assert git(view,'show',right+':'+p.MANIFEST)==revised
    assert {n for n in touched if n.startswith('docs/public/') and n.endswith('.zip')}=={'docs/public/'+k for k in check}
    for path,spec in check.items():
        for tip in (START,right):
            raw=git(view,'show',tip+':docs/public/'+path)
            assert sha256(raw).hexdigest()==spec['previous' if tip==START else 'sha256']
            if tip==right:assert len(raw)==spec['download']
    live=p.repo.reachable(view,right)
    added=live-previous
    assert previous<live and len(blocked)==34 and not live & blocked and not live & set(k for k in ids if ids[k]!=k)
    types=Counter()
    for k,t,raw in trial.raw_items(view,sorted(added)):
        assert not prev.source.matched(raw,deny) and not h.his.matches(raw,local) and trial.identify(t,raw)==k
        types[t]+=1
    assert types['commit']==243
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
    assert len(public)==len(private)==2266 and not set(private)&live
    assert list(map(list,zip(private[-243:],public[-243:],strict=True)))==pairs
    assert not git(dest,'remote') and not git(view,'remote')
    git(dest,'fsck','--connectivity-only','--no-dangling',right)
    result=dict(start=START,private=PIN,candidate=right,pairs=pairs,commits=len(public),objects=len(live),
                reachable=trial.summary(live),tree=tree,changes=len(touched),scan=scan,added=types,
                transferred=len(data),pack=digest(pack),index=digest(pack.with_suffix('.idx')),newIDs=trial.summary(added),
                table=table,reviewed=reviewed,downloads=check,blocked=len(blocked),omitted=len(missing),modified=len(diff),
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
    # The selector for the previous version predates one intermediate file deletion.
    choose=builder.check
    names=choose.builder.baseline_names(h.p.step.files(dest,choose.h.START),old)
    history=h.his.transitions(git(ROOT,*h.his.RAW[:-1],choose.h.BASE+'..'+PIN))
    assert history[-len(changes):]==changes
    names.update(path for _,rows in history for path,*_ in rows)
    removed=read(inputs.SELF.with_suffix('.json'))['delta']['deleted']
    assert names-files.keys()==set(removed)
    names.difference_update(removed)
    names.update(n for n in files if n.startswith('labs/94-task-state/') and '/results/' not in n)
    assert all(n in names for n in files if n.split('/')[0] in ['docs','scripts','tests','licenses','publishing','.github'])
    assert 'research/first-edition-review/message-visibility-20261228.py' in names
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
    h.b.repo.last.shell()
    work=driver.directory(sys.argv[1])
    if not (work/'update.json').exists():
        project(work)
    if not (work/'selected.json').exists():
        checkout(work,Path(sys.argv[2]).resolve(strict=True))
