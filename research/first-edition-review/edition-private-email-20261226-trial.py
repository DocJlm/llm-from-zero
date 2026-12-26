"""Project the complete reviewed chain into a local bare branch, with GitHub's ID-based contact."""
from collections import Counter
from importlib import import_module
from pathlib import Path
from tempfile import mkdtemp, TemporaryDirectory
import sys

from part17_reader_zip import HERE,ROOT,read,write,digest

source=import_module('edition-private-email-20261226')
step=source.step
trial=source.trial
git=source.git
SELF=Path(__file__).resolve()
REF='refs/heads/edition'


def last_change():
    delta=step.history.transitions(git(ROOT,*step.history.RAW[:-1],step.LAST+'..'+source.SOURCE))
    assert len(delta)==1 and delta[0][0]==source.SOURCE and len(delta[0][1])==8
    for name,a,previous,b,oid in delta[0][1]:
        assert name=='HANDOFF.md' or name.startswith('research/first-edition-review/')
        assert b=='100644' and oid!=trial.ZERO
    return delta


def evidence(target,folder):
    record=read(folder/'coverage.json')
    assert record['check']==digest(Path(source.__file__)) and record['reference']==digest(source.BASE_REPORT)
    assert record['commit']==source.PREVIOUS and record['matches']=={}
    assert not read(folder/'mail-matches.json')
    repo=target/'receiver.git'
    assert git(repo,'rev-parse',step.REF).decode().strip()==source.PREVIOUS
    assert not git(repo,'remote') and repo.resolve()==repo
    return repo


def apply_last(repo,where,email):
    delta=last_change()
    rows=delta[0][1]
    # The only modified path carrying a masked directory is the handoff, already masked in the base.
    changes,stats=trial.delta(where,delta,{},set())
    assert stats['field_files']==0 and stats['objects']==8 and stats['new_handoffs']==1
    ids={h:trial.identify('blob',f.read_bytes()) for h,f in changes.items()}
    for path in changes.values():
        assert not source.matched(path.read_bytes(),email)
    trial.store_files(repo,'blob',{ids[h]:f for h,f in changes.items()})
    index=step.files(repo,source.PREVIOUS)
    requests=[]
    for name,previous_mode,old,mode,new in rows:
        if old==trial.ZERO:
            assert name not in index
        elif name=='HANDOFF.md':
            base=trial.tree_trial.trial.prior
            mask=base.masks(Path(step.history.source.profile()))
            masked,n=base.replace_home(git(ROOT,'cat-file','blob',old),mask)
            assert n>0 and index[name]==(previous_mode,trial.identify('blob',masked))
        else:
            assert index[name]==(previous_mode,old)
        index[name]=(mode,ids[new])
        requests.append((mode+' '+ids[new]+'\t'+name+'\0').encode())
    git(repo,'read-tree',source.PREVIOUS)
    git(repo,'update-index','-z','--index-info',data=b''.join(requests))
    root=git(repo,'write-tree').decode().strip()
    assert step.files(repo,root)==index
    return root,stats


def render(body,original,prior,targets,tree=None):
    header,message=body.split(b'\n\n',1)
    rows=header.split(b'\n')
    first,*rest=rows
    assert first.startswith(b'tree ') and len(first)==45
    if prior:
        assert rest[0].startswith(b'parent ') and len(rest)==3
        rest=rest[1:]
    else:
        assert len(rest)==2
    new=[first if tree is None else b'tree '+tree.encode()]
    if prior:
        new.append(b'parent '+prior.encode())
    for line,kind in zip(rest,(b'author ',b'committer '),strict=True):
        prefix=kind+source.USER.encode()+b' <'+original+b'> '
        assert line.startswith(prefix)
        new.append(kind+source.USER.encode()+b' <'+source.MASK+b'> '+line[len(prefix):])
    revised=b'\n'.join(new)+b'\n\n'+message
    assert not source.matched(revised,targets)
    return revised


def make(target,folder):
    earlier=evidence(target,folder)
    private=folder.parent
    assert private==target.parent and folder.resolve()==folder and not folder.is_relative_to(ROOT)
    where=Path(mkdtemp(dir=folder,prefix='identity-'))
    print(where.name,flush=True)
    repo=where/'review.git'
    git(where,'init','--bare','-q','--initial-branch=edition',repo.name)
    with (repo/'objects/info/alternates').open('xb') as dest:
        dest.write(((earlier/'objects').as_posix()+'\n').encode())
    assert not git(repo,'remote') and not git(repo,'for-each-ref')
    address=source.contact()
    targets=source.needles(address)
    ids=source.validate(earlier,source.PREVIOUS,address)
    assert len(ids)==1761
    next_tree,stats=apply_last(repo,where,targets)
    commits={oid:b for oid,k,b in trial.raw_items(earlier,ids) if k=='commit'}
    commits[source.SOURCE]=git(ROOT,'cat-file','commit',source.SOURCE)
    tips=[]
    with TemporaryDirectory(dir=where) as temp:
        entries={}
        for i,h in enumerate(ids+[source.SOURCE]):
            prev=tips[-1] if tips else None
            body=render(commits[h],address,prev,targets,next_tree if i==len(ids) else None)
            new=trial.identify('commit',body)
            assert new not in entries and new not in commits
            entries[new]=trial.persist(Path(temp),new,body)
            tips.append(new)
        trial.store_files(repo,'commit',entries)
    assert len(tips)==1762
    git(repo,'update-ref',REF,tips[-1],trial.ZERO)
    write(where/'summary.json',dict(tip=tips[-1],projected=trial.summary(tips),delta=stats))
    print(tips[-1],stats,flush=True)
    return where

def audit(target,folder,where):
    existing=evidence(target,folder)
    repo=where/'review.git'
    summary=read(where/'summary.json')
    assert where.parent==folder and where.resolve()==where and repo.resolve()==repo
    assert (repo/'objects/info/alternates').read_text('utf8').splitlines()==[(existing/'objects').as_posix()]
    tip=summary['tip']
    assert git(repo,'for-each-ref','--format=%(objectname) %(refname)').decode().splitlines()==[tip+' '+REF]
    assert git(repo,'rev-parse','HEAD').decode().strip()==tip and not git(repo,'remote')
    original=source.contact()
    targets=source.needles(original)
    prior=source.validate(existing,source.PREVIOUS,original)
    ids=source.validate(repo,tip,source.MASK)
    assert trial.summary(ids)==summary['projected']
    assert len(ids)==1762 and len(prior)==len(ids)-1
    private=source.validate(ROOT,source.SOURCE,original)
    assert len(private)==len(ids) and not set(ids)&set(private+prior)
    old={h:b for h,k,b in trial.raw_items(existing,prior) if k=='commit'}
    old[source.SOURCE]=git(ROOT,'cat-file','commit',source.SOURCE)
    new={h:b for h,k,b in trial.raw_items(repo,ids) if k=='commit'}
    pairs=[]
    for i,(a,b) in enumerate(zip(prior+[source.SOURCE],ids,strict=True)):
        head,description=old[a].split(b'\n\n',1)
        now,text=new[b].split(b'\n\n',1)
        assert text==description
        fields,updated=head.split(b'\n'),now.split(b'\n')
        assert len(fields)==len(updated)==(4 if i else 3)
        if i:
            assert updated[1]==b'parent '+ids[i-1].encode()
            assert fields[1]==b'parent '+(prior[i-1] if a!=source.SOURCE else step.LAST).encode()
        if a!=source.SOURCE:
            assert fields[0]==updated[0]
        for before,after in zip(fields[-2:],updated[-2:],strict=True):
            assert after.replace(b'<'+source.MASK+b'>',b'<'+original+b'>')==before
        assert not source.matched(new[b],targets)
        pairs.append(a+' '+b)
    projected=step.files(repo,tip)
    baseline=step.files(existing,source.PREVIOUS)
    pristine=step.files(ROOT,source.SOURCE)
    assert set(pristine)-projected.keys()==set(read(HERE/'sample-boundary-20261226-audio.json')['direct'])
    assert set(projected)<=pristine.keys()
    diff={n for n in projected if baseline.get(n)!=projected[n]}
    assert diff=={row[0] for row in last_change()[0][1]}
    homes=step.history.scan.local_paths(step.history.source.profile())
    for n in diff:
        assert not source.matched(n.encode(),targets)
        body=git(repo,'cat-file','blob',projected[n][1])
        assert not source.matched(body,targets) and not step.history.matches(body,step.history.variants(homes))
        if n=='HANDOFF.md':
            masks=trial.tree_trial.trial.prior.masks(Path(step.history.source.profile()))
            assert trial.tree_trial.trial.prior.compare(git(ROOT,'cat-file','blob',pristine[n][1]),body,masks,{})>0
        else:
            assert pristine[n]==projected[n]
    assert len([k for k in projected if projected[k]!=pristine[k]])==1333
    reachable=set(git(repo,'rev-list','--objects','--no-object-names',tip).decode().splitlines())
    assert not reachable.intersection(set(prior+private))
    keys=list(sorted(reachable))
    raw=git(repo,'cat-file','--batch-check=%(objectname) %(objecttype) %(objectsize)',
            data=('\n'.join(keys)+'\n').encode())
    objects=[(h,k,int(n)) for h,k,n in map(str.split,raw.decode().splitlines())]
    assert [h for h,_,_ in objects]==keys
    assert {h for h,k,n in objects if k=='commit'}==set(ids)
    measured=read(folder/'coverage.json')
    counts=Counter(k for h,k,n in objects)
    assert counts['blob']==measured['checked']['blob']+len(diff)
    blobs=[n for h,k,n in objects if k=='blob']
    assert max(blobs)<100*1024**2
    assert all(not source.matched(n.encode('utf8'),targets) for n in projected)
    git(repo,'fsck','--connectivity-only','--no-dangling','--no-reflogs',tip)
    roots=['docs','labs','tests','scripts','publishing','package.json','package-lock.json',
           'preview.config.mjs','.github','licenses','research/verify-records']
    assert git(existing,'rev-parse',*[source.PREVIOUS+':'+d for d in roots])==git(repo,'rev-parse',*[tip+':'+d for d in roots])
    report=dict(source=source.SOURCE,base=source.PREVIOUS,tip=tip,program=digest(SELF),coverage=measured,
                inputs=digest(source.BASE_REPORT),identity=dict(username=source.USER,account=source.ACCOUNT,
                form='ID+USERNAME@users.noreply.github.com',original_contact_in_projected_headers=False,
                commits=len(ids),fields=len(ids)*2,unchanged_messages=len(ids),unchanged_trees=len(prior),
                single_parent_links=len(ids)-1,mapping=trial.summary(pairs)),
                publication_input_dirs_unchanged=roots,objects=dict(counts),files=len(projected),
                blob_bytes=sum(blobs),largest_blob=max(blobs),over_50_mib=sum(n>50*1024**2 for n in blobs),
                tail=summary['delta'],prior_commits_reachable=0,alternate_objects=True,standalone=False,
                source_branch_updated=False,uploaded=False)
    write(where/'result.json',report)
    write(SELF.with_suffix('.json'),report)
    print(tip,counts,len(projected),max(blobs),flush=True)


if __name__=='__main__':
    if not __debug__ or len(sys.argv) not in (3,4):
        raise SystemExit('REHEARSAL_DIR PRIVATE_DIR [EXISTING_TRIAL]')
    target,folder=[Path(f).resolve(strict=True) for f in sys.argv[1:3]]
    path=make(target,folder) if len(sys.argv)==3 else Path(sys.argv[3]).resolve(strict=True)
    audit(target,folder,path)
