"""Replay the previous candidate, extend two private commits and reconcile four reader reports."""
from collections import Counter
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write
import reader_active_records as fix

earlier=import_module('zero-recall-20261227-history')
b=earlier.b
trial=b.trial
git=b.git
SELF=Path(__file__).resolve()
PIN='82436e37ea59a08abc32879479ec85443467875f'
PREVIOUS=HERE/'zero-recall-20261227-history.json'
PRE=read(PREVIOUS)
anchor=earlier.anchor
sys.path.insert(0,str(ROOT/'scripts'))
v=import_module('verify-records')
SNAPSHOTS={
    'docs/zh-cn/course/16-multimodal/video-time-evidence.md',
    'docs/zh-cn/course/17-independent-research/assistant-research-project.md',
    'docs/zh-cn/labs/assistant-research.md'
}


def check_packages(root,work,start):
    current=b.step.files(root,start)
    packages={fix.archive(n) for n in fix.GROUPS}
    earlier.export(root,work,packages)
    data={}
    checked=[]
    for n in fix.GROUPS:
        key=fix.archive(n)
        assert trial.identify('blob',(work/key).read_bytes())==current[key][1]
        subset,summary=fix.checked(work/key,n,current)
        assert not set(data)&set(subset)
        data.update(subset)
        checked.append(summary)
    changed=[p for r in checked for p in r['changed']]
    assert len(changed)==7 and set(changed)==SNAPSHOTS|fix.REPORTS,changed
    assert sum(r['compared'] for r in checked)==3166
    assert sum(r['entries'] for r in checked)==330 and sum(r['cases'] for r in checked)==34
    original,masked=fix.inputs()
    actual={k:git(root,'show',start+':'+k) for k in sorted(fix.NAMES)}
    patches,findings=fix.verify(original,masked,actual,data)
    assert set(patches)==fix.REPORTS
    index=v.table((ROOT/v.TABLE).read_bytes())
    old=v.load(root,start,index)
    try:v.verify(index,old)
    except ValueError as exc:
        assert fix.BOOK[0]['report'] in str(exc)
    else:raise AssertionError('pre-repair version accepted')
    print('reports',len(patches),'links',len(findings['fields']),flush=True)
    return patches,dict(before=checked,correction=findings,refusedBefore=True)


def extend(root,logs,start,patches):
    current=b.step.files(root,start)
    changes=b.history.transitions(git(ROOT,*b.history.RAW[:-1],earlier.FIX+'..'+PIN))
    assert [rev for rev,_ in changes]==[fix.BASE,PIN]
    assert [len(batch) for _,batch in changes]==[17,7]
    address=b.prev.source.contact()
    denied=b.prev.source.needles(address)
    home=Path(b.history.source.profile())
    patterns=b.history.variants(b.history.scan.local_paths(str(home)))
    with TemporaryDirectory(dir=logs,prefix='new-') as work:
        blobs,stats=trial.delta(Path(work),changes,{},set())
        assert stats['field_files']==0 and stats['statuses']==24
        assert not any(b.prev.source.matched(f.read_bytes(),denied) for f in blobs.values())
        ids={h:trial.identify('blob',f.read_bytes()) for h,f in blobs.items()}
        trial.store_files(root,'blob',{ids[h]:p for h,p in blobs.items()})
    git(root,'read-tree',start)
    left,right=earlier.FIX,start
    pairs=[]
    for rev,batch in changes:
        request=[]
        for name,oldmode,before,mode,after in batch:
            assert name.split('/')[0] in {'publishing','scripts','tests','research','HANDOFF.md'}
            assert mode=='100644' and after in ids and not b.history.matches(name.encode(),patterns)
            if before==trial.ZERO:
                assert name not in current
            else:
                mapped=ids.get(before,before)
                if name=='HANDOFF.md' and before not in ids:
                    data=git(ROOT,'cat-file','blob',before)
                    masked,count=b.tools.replace_home(data,b.tools.masks(home))
                    assert count>0
                    mapped=trial.identify('blob',masked)
                assert current[name]==(oldmode,mapped),name
            assert (after!=ids[after])==(name=='HANDOFF.md')
            current[name]=(mode,ids[after])
            request.append((mode+' '+ids[after]+'\t'+name+'\0').encode())
        if rev==PIN:
            for name,raw in sorted(patches.items()):
                oid=git(root,'hash-object','-t','blob','-w','--stdin',data=raw).decode().strip()
                assert trial.identify('blob',raw)==oid and current[name][0]=='100644'
                assert oid!=current[name][1] and not b.history.matches(raw,patterns)
                current[name]=('100644',oid)
                request.append(('100644 '+oid+'\t'+name+'\0').encode())
        git(root,'update-index','-z','--index-info',data=b''.join(request))
        tree=git(root,'write-tree').decode().strip()
        raw=git(ROOT,'cat-file','commit',rev)
        assert raw.splitlines()[1]==b'parent '+left.encode()
        converted=b.prev.last.mask.render(raw,address,right,denied,tree)
        assert raw.split(b'\n\n',1)[1]==converted.split(b'\n\n',1)[1]
        assert not b.history.matches(converted,patterns) and not b.prev.source.matched(converted,denied)
        target=git(root,'hash-object','-t','commit','-w','--stdin',data=converted).decode().strip()
        assert trial.identify('commit',converted)==target
        actual=git(root,'diff-tree','-r','--no-commit-id','--name-only',right,target).decode().splitlines()
        assert set(actual)=={k[0] for k in batch}|(set(patches) if rev==PIN else set())
        left,right=rev,target
        pairs.append([left,right])
    assert b.step.files(root,right)==current
    assert not {h for h,vv in ids.items() if h!=vv}&b.repo.reachable(root,right)
    return right,current,pairs,stats


def validate(root,work,tip,current,proof):
    index=v.table(git(root,'show',tip+':'+v.TABLE))
    original=v.load(ROOT,PIN,index)
    reader=v.load(root,tip,index)
    a=v.verify(index,original)
    c=v.verify(index,reader)
    assert a['version']=='author' and c['version']=='reader' and {**a,'version':'reader'}==c
    diff={k for k in original if original[k]!=reader[k]}
    assert len(diff)==654
    refused=[]
    for name in [*sorted(fix.REPORTS),earlier.fix.REPORT,
                 next(k for k in sorted(diff) if k.startswith(v.BASE) and k.endswith('.stdout.bin'))]:
        for version,other in [(reader,original),(original,reader)]:
            try:v.verify(index,{**version,name:other[name]})
            except ValueError:pass
            else:raise AssertionError(name)
        refused.append(name)
    after=[]
    for n in fix.GROUPS:
        k=fix.archive(n)
        assert trial.identify('blob',(work/k).read_bytes())==current[k][1]
        _,summary=fix.checked(work/k,n,current)
        after.append(summary)
    assert {p for r in after for p in r['changed']}==SNAPSHOTS
    for key in SNAPSHOTS:
        assert trial.identify('blob',git(ROOT,'show',PIN+':'+key))==current[key][1]
    proof.update(after=after,reader=c,author=a,differentPaths=len(diff),rejectedInBothDirections=refused)
    print('verified',c['paths'],'rejected',len(refused)*2,flush=True)


def main(logs):
    assert git(ROOT,'rev-parse','HEAD').decode().strip()==PIN
    assert logs.name.startswith('records-17-') and logs.resolve(strict=True)==logs
    starter=read(logs/'ready.json')
    assert starter['meta']==earlier.prior['projection'] and starter['packs']==PRE['packs']
    assert starter['owner']==digest(HERE/'active-records-20261227-stage.py')
    assert PRE['program']==digest(Path(earlier.__file__))
    root=logs.parent/starter['root']
    assert root.parent==logs.parent and root.name.startswith('unpack-') and root.resolve(strict=True)==root
    start=starter['meta']['source']
    assert git(root,'rev-parse','HEAD').decode().strip()==start and not git(root,'remote')
    assert not (root/'.git/objects/info/alternates').exists()
    with TemporaryDirectory(dir=logs,prefix='verify-') as folder:
        work=Path(folder)
        prior,projection=earlier.extend(root,work,start)
        assert projection['source']==PRE['project']['preRepair']
        base,replayed=earlier.replay(root,work,prior,projection['source'])
        assert base==PRE['project']['source'] and replayed['corrections']==PRE['reader']['corrections']
        assert trial.summary(b.repo.reachable(root,base))==PRE['project']['reachable']
        destination=work/'archives'
        patches,validation=check_packages(root,destination,base)
        tip,current,pairs,stats=extend(root,work,base,patches)
        validate(root,destination,tip,current,validation)
        assert not git(root,'diff','--cached','--name-only',tip)
    assert not work.exists()
    rebuilt=b.prev.source.validate(root,tip,b.prev.source.MASK)
    author=b.prev.source.validate(ROOT,PIN,b.prev.source.contact())
    assert len(rebuilt)==len(author)==1816
    assert list(map(list,zip(author[-2:],rebuilt[-2:],strict=True)))==pairs
    reachable=b.repo.reachable(root,tip)
    assert not set(author)&reachable and trial.inventory(root).keys()==reachable
    new=reachable-b.repo.reachable(root,base)
    deny=b.prev.source.needles(b.prev.source.contact())
    pattern=b.history.variants(b.history.scan.local_paths(b.history.source.profile()))
    counts=Counter()
    for oid,kind,data in trial.raw_items(root,sorted(new)):
        assert trial.identify(kind,data)==oid and not b.prev.source.matched(data,deny)
        assert not b.history.matches(data,pattern)
        counts[kind]+=1
    assert counts['commit']==2
    assert git(root,'for-each-ref','--format=%(refname)').decode().splitlines()==[anchor]
    print('fsck',tip,len(reachable),dict(counts),flush=True)
    git(root,'fsck','--full','--strict','--no-reflogs','--no-progress',tip)
    assert not git(root,'remote') and not (root/'.git/objects/info/alternates').exists()
    assert git(ROOT,'rev-parse','HEAD').decode().strip()==PIN
    summary=dict(base=start,prior=base,private=PIN,source=tip,objects=len(reachable),
                 entries=len(current),commits=len(rebuilt),new=dict(counts),strict=True,
                 reachable=trial.summary(reachable),pairs=pairs,delta=stats,remotes=0,alternates=False)
    proof=dict(program=digest(SELF),owner=starter['owner'],workdir=root.name,repair=digest(Path(fix.__file__)),
               previous=digest(PREVIOUS),packs=starter['packs'],project=summary,validation=validation,uploaded=False)
    write(logs/'review.json',proof)
    git(root,'update-ref',anchor,tip,start)
    (logs/'review.json').replace(logs/'final.json')
    print('finished',tip,flush=True)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    main(Path(sys.argv[1]).resolve(strict=True))
