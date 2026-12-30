"""In an isolated object store, rebuild a reader lineage without two local profile fields."""
from collections import Counter,defaultdict
from copy import copy
from hashlib import sha256
from importlib import import_module
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import json,os,re,sys,zlib
from part17_reader_zip import ROOT,HERE,read,write,digest

fields=import_module('reader-profile-fields-20261230')
scan=fields.scan
runner=fields.runner
git=runner.git
SELF=Path(__file__).resolve()
REVIEW=HERE/'reader-packages-20261229.json'
ZERO='0'*40


def hexdigest(data):
    return sha256(data).hexdigest()


def material(view,tip):
    files={}
    for relative,spec in read(REVIEW)['archives'].items():
        name='docs/public/'+relative
        fresh=git(view,'show',tip+':'+name)
        assert hexdigest(fresh)==spec['after']
        with ZipFile(BytesIO(fresh)) as z:
            assert not z.testzip()
            for path,rule in spec['changes'].items():
                data=z.read(path)
                assert hexdigest(data)==rule['after'] and len(data)==rule['bytes']
                dest=path.split('/',1)[1]
                assert dest not in files
                files[dest]=(name,path,rule,data)
    assert len(files)==34
    return files


def unchanged_tensors(left,right,old_driver,new_driver):
    # Compare the storage and metadata bytes; no unpickling.
    with ZipFile(BytesIO(left)) as a,ZipFile(BytesIO(right)) as b:
        names=a.namelist()
        assert len(set(names))==len(names) and names==b.namelist() and 'archive/data.pkl' in names
        count=0
        for name in names:
            x,y=a.read(name),b.read(name)
            if name=='archive/data.pkl':
                assert x.count(old_driver)==1 and x.replace(old_driver,new_driver)==y
            elif name=='archive/.data/serialization_id':
                assert len(x)==len(y)==40 and x.isdigit() and y.isdigit()
            else:
                assert x==y
                if name.startswith('archive/data/'):count+=1
        assert count
        return count


def bind(view,active,pattern,files):
    rules={row['before'].encode():row['after'].encode() for _,_,row,_ in files.values()}
    assert len(set(rules.values()))==len(rules)
    driver=files['labs/67-training-profiling/recover_trace.py'][2]
    swaps={}
    stats=Counter()
    pt=[]
    for dest,(_,_,rule,new) in files.items():
        h=active[dest][1]
        old=git(view,'cat-file','blob',h)
        assert hexdigest(old)==rule['before'] and len(new)==len(old)
        assert not fields.matches(new,pattern)
        masked,n=fields.redact(old,pattern)
        assert n==rule['mentions']
        if dest.endswith('.pt'):
            assert n==0
            pt.append(unchanged_tensors(old,new,driver['before'].encode(),driver['after'].encode()))
        else:
            updated=masked
            for a,b in rules.items():updated=updated.replace(a,b)
            assert updated==new,dest
        swaps.setdefault(h,new)
        assert swaps[h]==new
        stats['profile' if n else 'references']+=1
        stats['occurrences']+=n
    assert len(pt)==2 and stats==dict(profile=23,references=11,occurrences=99)
    return swaps,dict(stats,tensorMembers=pt)


def rebuild_zip(original,relative,files):
    patch={path:(rule,data) for name,path,rule,data in files.values() if name==relative}
    assert patch
    buf=BytesIO()
    with ZipFile(BytesIO(original)) as before,ZipFile(buf,'w') as after:
        names=before.namelist()
        assert len(set(names))==len(names) and patch.keys()<=set(names)
        after.comment=before.comment
        for item in before.infolist():
            data=before.read(item)
            if item.filename in patch:
                rule,new=patch[item.filename]
                assert hexdigest(data)==rule['before']
                data=new
            after.writestr(copy(item),data)
    data=buf.getvalue()
    with ZipFile(BytesIO(original)) as before,ZipFile(BytesIO(data)) as after:
        assert before.namelist()==after.namelist() and before.comment==after.comment and after.testzip() is None
        for item in before.infolist():
            replacement=patch.get(item.filename)
            assert after.read(item.filename)==(replacement[1] if replacement else before.read(item))
    evidence=read(REVIEW)['archives'][relative.removeprefix('docs/public/')]
    main=hexdigest(original)==evidence['before']
    assert main==(hexdigest(data)==evidence['after'])
    return data,dict(path=relative,entries=len(names),updated=len(patch),matchedCurrent=main,
                     oldBytes=len(original),newBytes=len(data),before=hexdigest(original),after=hexdigest(data))


def emit(repo,kind,data):
    # Write only to our new bare directory. Existing objects are never overwritten.
    key=scan.git_id(kind,data)
    path=repo/'objects'/key[:2]/key[2:]
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        prefix=f'{kind} {len(data)}\0'.encode()
        with path.open('xb') as f:f.write(zlib.compress(prefix+data,3))
    return key


def transform(view,repo,report,active):
    pattern=fields.patterns(view)
    files=material(view,runner.TIP)
    binds,checks=bind(view,active,pattern,files)
    targets=report['targets']
    assert set(binds)-targets.keys() and all(not fields.matches(binds[k],pattern) for k in binds)
    mapping={}
    logs=[]
    counts=Counter()
    stamps={}
    for oid,kind,original in scan.stream(view,sorted(targets.keys()|binds.keys())):
        assert kind=='blob'
        row=targets.get(oid)
        if row and row['locations'][0][0]:
            path,=row['paths']
            assert not row['current']
            updated,line=rebuild_zip(original,path,files)
            logs.append(line)
            counts['packages']+=1
        else:
            if row:
                [trail,n],=row['locations']
                assert not trail and fields.matches(original,pattern)==n>0
                counts['tipDirect' if row['current'] else 'priorDirect']+=1
            if oid in binds:
                updated=binds[oid]
            else:
                updated,changes=fields.redact(original,pattern)
                assert row and changes==n
                if any(p.endswith('.json') for p in row['paths']):
                    assert type(json.loads(updated)) is type(json.loads(original))
                for p in row['paths']:
                    if p.endswith('.py'):compile(updated,p,'exec')
            assert len(original)==len(updated)
        assert original!=updated and not fields.matches(updated,pattern)
        mapping[oid]=emit(repo,'blob',updated)
        stamps[oid]=(hexdigest(original),hexdigest(updated))
    assert len(logs)==5 and sum(r['matchedCurrent'] for r in logs)==3
    return mapping,stamps,dict(inputs=checks,counts=counts,packages=logs)


def project_graph(view,repo,swaps,tip):
    commits=git(view,'rev-list','--reverse',tip).decode().splitlines()
    assert len(commits)==len(set(commits))==2266
    seen={}
    previous=None
    parent=None
    lineage=sha256()
    batch=runner.prior.base.source.rec.recipe.voice.batch
    with batch(view) as fetch:
        def tree(h):
            if h in seen:return seen[h]
            original=fetch(h,'tree')
            pos=0
            body=bytearray()
            while pos<len(original):
                end=original.index(b'\0',pos)+1
                header=original[pos:end]
                mode=header.split(b' ',1)[0]
                assert mode in (b'40000',b'100644',b'100755')
                child=original[end:end+20].hex()
                updated=tree(child) if mode==b'40000' else swaps.get(child,child)
                body.extend(header)
                body.extend(bytes.fromhex(updated))
                pos=end+20
            assert len(body)==len(original)==pos
            seen[h]=h if body==original else emit(repo,'tree',body)
            return seen[h]
        for number,oid in enumerate(commits,1):
            raw=fetch(oid,'commit')
            header,content=raw.split(b'\n\n',1)
            lines=header.splitlines()
            assert lines[0].startswith(b'tree ') and len(lines)==(4 if previous else 3)
            assert lines[-2].startswith(b'author ') and lines[-1].startswith(b'committer ')
            if previous:
                assert lines[1]==b'parent '+previous.encode()
                lines[1]=b'parent '+parent.encode()
            root=tree(lines[0][5:].decode())
            lines[0]=b'tree '+root.encode()
            body=b'\n'.join(lines)+b'\n\n'+content
            parent=oid if body==raw else emit(repo,'commit',body)
            lineage.update((oid+' '+parent+'\n').encode())
            previous=oid
            if number%600==0:print('verified transitions',number,flush=True)
    assert previous==tip and parent!=tip
    return dict(reader=parent,tree=root,commits=len(commits),trees=len(seen),
                changedTrees=sum(k!=v for k,v in seen.items()),ancestry=lineage.hexdigest())


def provisional(view,repo,report):
    assert report['driver']==digest(fields.SELF) and report['tip']==runner.TIP
    assert report['first']==digest(scan.SELF)
    assert repo.parent==view.parent and repo.name=='screened.git'
    if not repo.exists():
        repo.mkdir()
        git(repo,'init','--bare','--quiet','--initial-branch=edition')
        with (repo/'objects/info/alternates').open('xb') as f:
            f.write((view.joinpath('objects').as_posix()+'\n').encode())
    assert repo.resolve(strict=True)==repo and not git(repo,'remote')
    assert not git(repo,'for-each-ref') and git(repo,'rev-parse','--is-bare-repository').strip()==b'true'
    assert (repo/'objects/info/alternates').read_bytes()==(view.joinpath('objects').as_posix()+'\n').encode()
    active=runner.p.step.files(view,runner.TIP)
    mapping,stamps,stats=transform(view,repo,report,active)
    print('rewritten',len(mapping),stats['counts'],flush=True)
    return active,mapping,stamps,stats


def finalize(view,repo,active,mapping,stats):
    status=project_graph(view,repo,mapping,runner.TIP)
    new=status['reader']
    files=runner.p.step.files(repo,new)
    assert {p:(mode,mapping.get(h,h)) for p,(mode,h) in active.items()}==files
    changed={k for k in files if active[k]!=files[k]}
    assert not [k for k in changed if k.startswith(('docs/','scripts/','publishing/','.github/','tests/','licenses/'))]
    print('changed tip paths',len(changed),flush=True)
    before=runner.p.repo.reachable(view,runner.TIP)
    live=runner.p.repo.reachable(repo,new)
    blocked,_=runner.h.verify.verify()
    assert not (blocked & live) and not (mapping.keys() & live) and mapping.keys()<=before
    assert set(mapping.values())<=live
    assert len(live)<=len(before)
    git(repo,'fsck','--connectivity-only','--no-dangling',new)
    assert not git(repo,'remote') and not git(view,'remote')
    return dict(**status,base=runner.TIP,objects=len(live),added=len(live-before),
                reachable=runner.trial.summary(live),replacements=len(mapping),removed=len(before-live),
                modifiedPaths=len(changed),modifiedObjects=len(set(active[p][1] for p in changed)),
                projection=stats,program=digest(SELF),archived=digest(REVIEW),uploaded=False)


def identities(view,active,mapping,stamps):
    # The root handoff is still being edited and is not a frozen experiment input.
    nonconstant={'HANDOFF.md'}
    source=runner.p.step.files(ROOT,runner.edition['update']['private'])
    selected=defaultdict(list)
    for path,(_,oid) in active.items():
        if oid in mapping and path not in nonconstant:selected[oid].append(path)
    files=material(view,runner.TIP)
    records=[]
    for oid,paths in sorted(selected.items()):
        original,public=stamps[oid]
        previous={source[k][1] for k in paths}
        assert len(previous)==1
        author,=previous
        base=original
        if author!=oid:
            assert all(k.startswith('labs/96-assistant-delivery/') for k in paths)
            base=hexdigest(git(ROOT,'cat-file','blob',author))
        record=dict(paths=sorted(paths),author=base,reader=public)
        if original!=base:record['earlierReader']=original
        for key in sorted(set(paths)&files.keys()):
            package,member,rule,data=files[key]
            assert hexdigest(data)==public and rule['before']==base
            record.setdefault('copies',{})[key]=dict(archive=package,member=member)
        records.append(record)
    assert len(records)==337 and sum(len(r['paths']) for r in records)==346
    assert sum('earlierReader' in r for r in records)==9 and sum(len(r.get('copies',{})) for r in records)==34
    assert sum(len(r.get('copies',{}))==2 for r in records)==4
    return dict(schema=1,records=records)


def main(view,prepare=False):
    work=view.parent
    report=read(work/'fields.json')
    repo=work/'screened.git'
    active,mapping,stamps,stats=provisional(view,repo,report)
    if prepare:
        print('prepared',len(mapping),flush=True)
        return
    table=identities(view,active,mapping,stamps)
    write(work/'identities.json',table)
    status=finalize(view,repo,active,mapping,stats)
    status['identities']=digest(work/'identities.json')
    write(work/'projection.json',status)
    print(status['reader'],status['reachable'],flush=True)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    runner.h.b.repo.last.shell()
    main(runner.reopen(Path(sys.argv[1])), '--prepare' in sys.argv)
