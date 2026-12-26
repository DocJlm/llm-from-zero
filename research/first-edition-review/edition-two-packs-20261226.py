"""Rebuild a masked local edition from two physical Git packs, without alternates or network."""
from collections import Counter
from contextlib import contextmanager
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import mkdtemp, TemporaryDirectory
import os
import shutil
import sys

from part17_reader_zip import HERE,ROOT,read,write,digest

SELF=Path(__file__).resolve()
last=import_module('edition-trials-20261226')
trial=last.trial
step=last.step
git=last.git
source=last.src
PIN='50a3b62d0ad33b02fc6d8d992e314d9518b008b6'
PRIOR='b806fdd0ba3e09497a9a4848fe8f6a50f143adff'
BASIS='fca0727598a6fbd53aff693ef0f946e188a5a293fbd2155d2356aaee4dc2e0ac'
ANCHOR='refs/heads/edition'
PREFIX='rebuild-'
SCOPE=['docs','labs','tests','scripts','publishing','.github','package.json','package-lock.json','preview.config.mjs']


def checked(parent):
    assert parent==parent.resolve(strict=True) and not parent.is_relative_to(ROOT)
    assert parent.name=='history-local-f25b6793a'
    return parent


def prior_files(base,previous):
    assert previous.name=='reader.git' and base.name=='candidate.git'
    assert previous.is_relative_to(checked(base.parent.parent))
    assert base==base.resolve(strict=True) and previous==previous.resolve(strict=True)
    old=read(HERE/'edition-trials-20261226.json')
    assert old['source']==last.LAST and old['tip']==PRIOR and old['program']==digest(Path(last.__file__))
    assert git(previous,'rev-parse',ANCHOR).strip().decode()==PRIOR and not git(previous,'remote')
    assert git(base,'rev-parse',step.trial.REF).strip().decode()==step.BASE and not git(base,'remote')
    pack,=(base/'objects/pack').glob('*.pack')
    assert pack.name=='pack-ab5fb29d32b2ec57197e46d5f46bc099a8800de4.pack'
    ids=members(base,pack)
    assert len(ids)==104589 and trial.summary(ids)==BASIS
    assert BASIS in (HERE/'history-projection-20261226.json').read_text('utf8')
    return pack,ids


def members(root,pack):
    assert pack==pack.resolve(strict=True) and pack.is_file()
    index=pack.with_suffix('.idx')
    assert index.resolve(strict=True)==index
    raw=git(root,'show-index',data=index.read_bytes())
    offsets=[(int(a),h) for a,h,*_ in map(str.split,raw.decode().splitlines())]
    with pack.open('rb') as stream:
        assert stream.read(4)==b'PACK' and int.from_bytes(stream.read(4),'big') in (2,3)
        count=int.from_bytes(stream.read(4),'big')
        stream.seek(-20,2)
        assert pack.stem=='pack-'+stream.read(20).hex()
    assert len({a for a,_ in offsets})==len({h for _,h in offsets})==len(offsets)==count
    assert min(offsets)[0]==12 and max(offsets)[0]<pack.stat().st_size-20
    return {h for _,h in offsets}


def extend(repo,work,previous):
    last.attach(repo,previous)
    assert last.REF==ANCHOR and git(repo,'rev-parse',ANCHOR).strip().decode()==last.BASE
    git(repo,'merge-base','--is-ancestor',last.BASE,PRIOR)
    git(repo,'update-ref',ANCHOR,PRIOR,last.BASE)
    assert not git(ROOT,'diff','--name-only',last.SITE,PIN,'--',*SCOPE)
    delta=step.history.transitions(git(ROOT,*step.history.RAW[:-1],last.LAST+'..'+PIN))
    assert len(delta)==2 and delta[-1][0]==PIN
    paths={name for _,rows in delta for name,*_ in rows}
    assert len(paths)==20
    files,stats=trial.delta(work,delta,{},set())
    assert stats['field_files']==stats['members']==0
    address=source.contact()
    needles=source.needles(address)
    masks=step.history.variants(step.history.scan.local_paths(step.history.source.profile()))
    for path in files.values():
        assert not source.matched(path.read_bytes(),needles)
    ids={h:trial.identify('blob',p.read_bytes()) for h,p in files.items()}
    trial.store_files(repo,'blob',{ids[k]:p for k,p in files.items()})
    git(repo,'read-tree',PRIOR)
    active=step.files(previous,PRIOR)
    assert len(active)==125263
    left,right=last.LAST,PRIOR
    mapping=[]
    for rev,rows in delta:
        request=[]
        for name,oldmode,old,mode,new in rows:
            assert name.split('/')[0] in {'HANDOFF.md','README.md','research'}
            assert mode=='100644' and new in ids
            assert not step.history.matches(name.encode(),masks)
            if old==trial.ZERO:
                assert oldmode=='000000' and name not in active
            else:
                expected=ids.get(old,old)
                if name=='HANDOFF.md' and old not in ids:
                    tools=trial.tree_trial.trial.prior
                    masked,n=tools.replace_home(git(ROOT,'cat-file','blob',old),tools.masks(Path(step.history.source.profile())))
                    assert n>0
                    expected=trial.identify('blob',masked)
                assert active[name]==(oldmode,expected),name
            assert ids[new]==new or name=='HANDOFF.md'
            active[name]=(mode,ids[new])
            request.append((mode+' '+ids[new]+'\t'+name+'\0').encode())
        git(repo,'update-index','-z','--index-info',data=b''.join(request))
        tree=git(repo,'write-tree').decode().strip()
        raw=git(ROOT,'cat-file','commit',rev)
        assert raw.splitlines()[1]==b'parent '+left.encode()
        body=last.mask.render(raw,address,right,needles,tree)
        assert not step.history.matches(body,masks) and body.split(b'\n\n',1)[1]==raw.split(b'\n\n',1)[1]
        oid=git(repo,'hash-object','-w','-t','commit','--stdin',data=body).decode().strip()
        assert trial.identify('commit',body)==oid
        left,right=rev,oid
        mapping.append([left,right])
    git(repo,'update-ref',ANCHOR,right,PRIOR)
    assert step.files(repo,right)==active
    return dict(tip=right,pairs=mapping,paths=len(paths),delta=stats,files=len(active))


def reachable(repo,tip):
    rows=git(repo,'rev-list','--objects','--no-object-names',tip).decode().splitlines()
    assert len(set(rows))==len(rows)
    return set(rows)


def assemble(base,previous,work):
    checked(work.parent)
    assert work.resolve(strict=True)==work and work.name.startswith(PREFIX)
    big,ids=prior_files(base,previous)
    writer=last.borrow(work,'writer.git',previous)
    record=extend(writer,work,previous)
    print('appended',record,flush=True)
    scope=reachable(writer,record['tip'])
    assert ids<scope
    extra=scope-ids
    assert len(extra)>27895 and shutil.disk_usage(work).free>1_300_000_000
    lines=('\n'.join(sorted(extra))+'\n').encode()
    # Explicit object names. Do not send a revision walk, tags or source refs.
    output=work/'objects'
    output.mkdir()
    h=git(writer,'-c','pack.threads=2','-c','core.deltaBaseCacheLimit=64m','-c','pack.windowMemory=48m',
          '-c','core.bigFileThreshold=8m','pack-objects','--no-reuse-delta','--quiet',
          (output/'pack').as_posix(),data=lines).decode().strip()
    small=output/('pack-'+h+'.pack')
    assert members(writer,small)==extra and not extra&ids
    hashes=[dict(name=f.name,bytes=f.stat().st_size,objects=len(items),index=digest(f.with_suffix('.idx')),
                 names=trial.summary(items)) for f,items in [(big,ids),(small,extra)]]
    record.update(source=PIN,prior=PRIOR,packs=hashes,objects=len(scope),ids=trial.summary(scope),
                  previous=digest(HERE/'edition-trials-20261226.json'),network=False)
    write(work/'assembly.json',record)
    print('packed',record['tip'],len(extra),small.stat().st_size,flush=True)


def start(base,previous):
    home=checked(base.parent.parent)
    where=Path(mkdtemp(dir=home,prefix=PREFIX))
    print(where.name,flush=True)
    assemble(base,previous,where)


@contextmanager
def isolated(base,work):
    """Use the two packs as immutable media. No Git directory or index is borrowed."""
    assert work.parent==checked(base.parent.parent) and work.name.startswith(PREFIX)
    assert work.resolve(strict=True)==work and base.resolve(strict=True)==base
    record=read(work/'assembly.json')
    assert record['source']==PIN and record['prior']==PRIOR
    assert len(record['packs'])==2
    files=[]
    for item,folder in zip(record['packs'],[base/'objects/pack',work/'objects'],strict=True):
        path=folder/item['name']
        assert path.parent==folder and path.resolve(strict=True)==path and path.suffix=='.pack'
        assert path.stat().st_nlink==1 and path.stat().st_size==item['bytes']
        assert digest(path.with_suffix('.idx'))==item['index']
        files.append(path)
    with TemporaryDirectory(dir=work,prefix='unpack-') as tmp:
        root=Path(tmp).resolve()
        assert root.parent==work and not list(root.iterdir())
        git(root,'init','-q','--initial-branch=edition')
        obj=root/'.git/objects'
        assert not git(root,'remote') and not git(root,'for-each-ref')
        assert not any((root/'.git'/p).exists() for p in
                       ['objects/info/alternates','objects/info/http-alternates','info/grafts','shallow','commondir'])
        observed=set()
        for item,path in zip(record['packs'],files,strict=True):
            dest=obj/'pack'/path.name
            os.link(path,dest)
            assert os.path.samefile(path,dest) and path.stat().st_nlink==2
            shutil.copyfile(path.with_suffix('.idx'),dest.with_suffix('.idx'))
            ids=members(root,dest)
            assert len(ids)==item['objects'] and trial.summary(ids)==item['names']
            assert not observed&ids
            observed.update(ids)
        assert len(observed)==record['objects'] and trial.summary(observed)==record['ids']
        git(root,'update-ref',ANCHOR,record['tip'],trial.ZERO)
        assert git(root,'rev-parse','HEAD').decode().strip()==record['tip']
        assert git(root,'for-each-ref','--format=%(refname)').decode().splitlines()==[ANCHOR]
        yield root,record,observed
    assert all(p.stat().st_nlink==1 for p in files) and not root.exists()


def compare_tree(root,tip,base):
    raw=step.files(ROOT,PIN)
    revised=step.files(root,tip)
    omitted=read(HERE/'sample-boundary-20261226-audio.json')['direct']
    assert len(omitted)==8 and set(raw)-revised.keys()==set(omitted) and set(revised)<=raw.keys()
    original=read(HERE/'history-projection-20261226.json')
    table=base.parent/'replacements.json'
    assert digest(table)==original['plan']['table']
    replacements={k:v['oid'] for k,v in read(table).items()}
    count=Counter()
    for name,(mode,h) in revised.items():
        srcmode,key=raw[name]
        assert srcmode==mode
        if h==key:
            count['identical']+=1
        elif name=='HANDOFF.md':
            tools=trial.tree_trial.trial.prior
            result,changes=tools.replace_home(git(ROOT,'cat-file','blob',key),
                           tools.masks(Path(step.history.source.profile())))
            assert changes>0 and trial.identify('blob',result)==h
            count['handoff']+=1
        else:
            assert h==replacements[key],name
            count['revised']+=1
    assert count['revised']==1332 and count['handoff']==1
    assert all(revised[n]==raw[n] for n in revised if n.startswith('docs/zh-cn/'))
    assert not any(n.startswith(('.references/','.venv/','node_modules/')) for n in revised)
    return dict(original=len(raw),received=len(revised),omitted=len(omitted),**count)


def inspect(base,work):
    with isolated(base,work) as (root,record,expected):
        tip=record['tip']
        forbidden=set(read(base.parent/'replacements.json'))|set(read(base.parent/'omissions.json')['paths'])
        assert len(forbidden)==1552
        print('checking objects',len(expected),flush=True)
        inventory=trial.inventory(root)
        assert expected==inventory.keys()==reachable(root,tip)
        assert not expected&forbidden
        assert not any(p.suffix=='.promisor' or p.is_symlink() for p in (root/'.git/objects').rglob('*'))
        original=source.validate(ROOT,PIN,source.contact())
        revised=source.validate(root,tip,source.MASK)
        assert len(revised)==len(original)==1773
        assert not set(original)&expected
        assert {h for h,(k,n) in inventory.items() if k=='commit'}==set(revised)
        before={h:b for h,k,b in trial.raw_items(ROOT,original) if k=='commit'}
        after={h:b for h,k,b in trial.raw_items(root,revised) if k=='commit'}
        contact=source.contact()
        targets=source.needles(contact)
        for i,(a,b) in enumerate(zip(original,revised,strict=True)):
            new_tree=after[b].splitlines()[0][5:].decode()
            if i:
                assert before[a].splitlines()[1]==b'parent '+original[i-1].encode()
            assert after[b]==last.mask.render(before[a],contact,revised[i-1] if i else None,targets,new_tree)
        tree=compare_tree(root,tip,base)
        assert tree['received']==record['files']
        print('matched',tree,flush=True)
        assert git(root,'fsck','--strict','--full','--no-progress',require_silent=True)==b''
        print('strict fsck passed',flush=True)
        packs=sorted((root/'.git/objects/pack').glob('*.pack'))
        assert len(packs)==2
        checks={}
        for f in packs:
            h=sha256()
            with f.open('rb') as raw:
                for chunk in iter(lambda:raw.read(4<<20),b''):
                    h.update(chunk)
            checks[f.name]=h.hexdigest()
        result=dict(program=digest(SELF),assembly=record,git=git(root,'--version').decode().strip(),
                    objects=dict(Counter(k for k,n in inventory.values())),sha256=checks,
                    tree=tree,commit_pairs=len(original),excluded=len(forbidden),strict_fsck=True,
                    all_reachable=True,alternates=False,remotes=0,temporary_pack_links=2,uploaded=False)
    result['pack_link_counts_restored']=True
    write(work/'verified.json',result)
    write(SELF.with_suffix('.json'),result)
    print('verified',tip,result['objects'],flush=True)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run with assertions')
    last.shell()
    paths=[Path(x).resolve(strict=True) for x in sys.argv[2:]]
    {'start':start,'inspect':inspect}[sys.argv[1]](*paths)
