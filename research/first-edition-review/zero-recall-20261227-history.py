"""Add the latest ten private commits to a disposable, filtered Git history. No remotes."""
from importlib import import_module
from pathlib import Path
import reader_lab92_chain as fix
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from collections import Counter
import subprocess
import sys

from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
PIN='d44075ac54251d4f7a15732e6e9b9c01ea9d94e1'
b=import_module('edition-rebuild-20261226')
git=b.git
trial=b.trial
lab=import_module('zero-recall-20261227')
anchor=b.base.ANCHOR
prior=read(HERE/'edition-rebuild-20261226.json')['build']


FIX='d90966d6a7750df0d20f9dddb28cb86c20fc27a2'


def extend(root,logs,start):
    current=b.step.files(root,start)
    initial=b.repo.reachable(root,start)
    changes=b.history.transitions(git(ROOT,*b.history.RAW[:-1],b.PIN+'..'+PIN))
    additions={name for _,batch in changes for name,*_ in batch}
    assert len(changes)==10 and len(additions)==88 and changes[-1][0]==PIN
    address=b.prev.source.contact()
    denied=b.prev.source.needles(address)
    home=Path(b.history.source.profile())
    patterns=b.history.variants(b.history.scan.local_paths(str(home)))
    with TemporaryDirectory(dir=logs,prefix='changed-') as work:
        blobs,stats=trial.delta(Path(work),changes,{},set())
        assert stats['field_files']==0 and stats['statuses']==97
        assert not any(b.prev.source.matched(f.read_bytes(),denied) for f in blobs.values())
        ids={h:trial.identify('blob',f.read_bytes()) for h,f in blobs.items()}
        trial.store_files(root,'blob',{ids[h]:p for h,p in blobs.items()})
    git(root,'read-tree',start)
    left,right=b.PIN,start
    pairs=[]
    for rev,batch in changes:
        request=[]
        for name,oldmode,before,mode,after in batch:
            assert name.split('/')[0] in {'docs','tests','research','HANDOFF.md'}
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
        git(root,'update-index','-z','--index-info',data=b''.join(request))
        tree=git(root,'write-tree').decode().strip()
        raw=git(ROOT,'cat-file','commit',rev)
        assert raw.splitlines()[1]==b'parent '+left.encode()
        converted=b.prev.last.mask.render(raw,address,right,denied,tree)
        assert raw.split(b'\n\n',1)[1]==converted.split(b'\n\n',1)[1]
        assert not b.history.matches(converted,patterns) and not b.prev.source.matched(converted,denied)
        target=git(root,'hash-object','-t','commit','-w','--stdin',data=converted).decode().strip()
        assert trial.identify('commit',converted)==target
        left,right=rev,target
        pairs.append([left,right])
    assert git(root,'for-each-ref','--format=%(refname)').decode().splitlines()==[anchor]
    assert not git(root,'remote') and not (root/'.git/objects/info/alternates').exists()
    assert b.step.files(root,right)==current
    reachable=b.repo.reachable(root,right)
    assert initial<reachable
    original=b.prev.source.validate(ROOT,PIN,address)
    rebuilt=b.prev.source.validate(root,right,b.prev.source.MASK)
    assert len(original)==len(rebuilt)==1813
    assert list(map(list,zip(original[-10:],rebuilt[-10:],strict=True)))==pairs
    assert not set(original)&reachable and not {k for k,h in ids.items() if k!=h}&reachable
    seen=Counter()
    for oid,kind,data in trial.raw_items(root,sorted(reachable-initial)):
        assert trial.identify(kind,data)==oid and not b.prev.source.matched(data,denied)
        assert not b.history.matches(data,patterns)
        seen[kind]+=1
    assert sum(seen.values())==len(reachable-initial) and seen['commit']==10
    print('original filtered history',right,len(current),dict(seen),flush=True)
    return current,dict(private=PIN,source=right,base=start,pairs=pairs,beforeRepairChanges=stats,beforeRepairPaths=len(additions),
                        entries=len(current),commits=len(rebuilt),objects=len(reachable),new=dict(seen),
                        reachable=trial.summary(reachable),strict=False,remotes=0,alternates=False)


def export(root,folder,names):
    assert folder.is_relative_to(root.parent) and folder!=ROOT
    git(root,'checkout-index','--prefix='+folder.as_posix()+'/','-z','--stdin',
        data=('\0'.join(sorted(names))+'\0').encode())


def repair_commit(root,logs,commit,updates):
    changes=b.history.transitions(git(ROOT,*b.history.RAW[:-1],PIN+'..'+FIX))
    assert len(changes)==1 and changes[0][0]==FIX
    assert sorted(name for name,*_ in changes[0][1])==[
        'research/first-edition-review/reader_lab92_chain.md','research/first-edition-review/reader_lab92_chain.py']
    address=b.prev.source.contact()
    deny=b.prev.source.needles(address)
    pattern=b.history.variants(b.history.scan.local_paths(b.history.source.profile()))
    request=[]
    current=b.step.files(root,commit)
    for name,_,before,mode,after in changes[0][1]:
        assert before==trial.ZERO and name not in current and mode=='100644'
        new=git(ROOT,'cat-file','blob',after)
        assert new==(ROOT/name).read_bytes()
        updates[name]=new
    for name,content in updates.items():
        assert not b.history.matches(content,pattern) and not b.prev.source.matched(content,deny)
        oid=git(root,'hash-object','-w','--stdin',data=content).decode().strip()
        assert oid==trial.identify('blob',content)
        current[name]=('100644',oid)
        request.append(('100644 '+oid+'\t'+name+'\0').encode())
    git(root,'update-index','-z','--index-info',data=b''.join(request))
    tree=git(root,'write-tree').decode().strip()
    raw=git(ROOT,'cat-file','commit',FIX)
    assert raw.splitlines()[1]==b'parent '+PIN.encode()
    converted=b.prev.last.mask.render(raw,address,commit,deny,tree)
    assert raw.split(b'\n\n',1)[1]==converted.split(b'\n\n',1)[1]
    assert not b.history.matches(converted,pattern) and not b.prev.source.matched(converted,deny)
    tip=git(root,'hash-object','-t','commit','-w','--stdin',data=converted).decode().strip()
    assert tip==trial.identify('commit',converted)
    assert b.step.files(root,tip)==current
    actual=git(root,'diff-tree','-r','--no-commit-id','--name-only',commit,tip).decode().splitlines()
    assert set(actual)==set(updates) and len(actual)==7
    return tip,current


def replay(root,work,current,commit):
    key='docs/public/'+lab.ZIP
    before=work/'before'
    export(root,before,{key})
    package=before/key
    assert digest(package)==lab.PIN and lab.PIN==fix.PIN
    with ZipFile(package) as z:
        entries={str(Path(*Path(n).parts[1:]).as_posix()):n for n in z.namelist()}
        rows={k:n for k,n in entries.items() if k.startswith(('labs/90-','labs/91-','labs/92-','research/application-rag-eval-lab-freeze.json',
              'research/reading/application-rag-eval-hand-inputs.json','research/results/application-rag-eval-hand-v1.json'))}
        assert len(rows)==558 and rows.keys()<=current.keys()
        selected=set(rows)|{'tests/recall-denominator.test.mjs','package.json',
            'docs/zh-cn/course/02-computer-python/functions-and-dictionaries.md',
            'docs/zh-cn/course/05-text-language/next-token-objective.md',
            'docs/zh-cn/course/15-applications/retrieval-answer-evaluation.md',
            'docs/.vitepress/theme/utils/recall-denominator.mjs','docs/.vitepress/theme/data/recall-denominator.json',
            'docs/public/labs/archive-checksums.txt',
            'research/first-edition-review/zero-recall-20261227.json',
            'research/first-edition-review/zero-recall-20261227-examples.json'}
        assert selected<=current.keys()
        export(root,before,selected)
        for k in selected:assert trial.identify('blob',(before/k).read_bytes())==current[k][1],k
        diffs=sorted(k for k,n in rows.items() if (before/k).read_bytes()!=z.read(n))
    assert diffs==sorted(fix.PATHS)
    old={k:git(ROOT,'show',PIN+':'+k) for k in fix.PATHS+[fix.LEAF]}
    candidate={k:(before/k).read_bytes() for k in old}
    clean=fix.archived(package)
    assert fix.sha(candidate[fix.LEAF])!=read(before/fix.REPORT)['artifacts'][69]['sha256']
    # This check alone previously passed even though an upstream artifact reference was stale.
    wrong_report,wrong_run=lab.exercise(before)
    corrections,refs=fix.reconcile(old,candidate,clean)
    failures=[]
    for key2 in old:
        try:
            fix.reconcile(old,{**candidate,key2:candidate[key2]+b'\n'},clean)
        except AssertionError:failures.append(key2)
    assert sorted(failures)==sorted(old)
    tip,projected=repair_commit(root,work,commit,dict(corrections))
    updated=work/'after'
    export(root,updated,selected|{key})
    assert digest(updated/key)==lab.PIN
    with ZipFile(updated/key) as z:
        for k in selected:
            assert trial.identify('blob',(updated/k).read_bytes())==projected[k][1],k
        remaining=[k for k,n in rows.items() if (updated/k).read_bytes()!=z.read(n)]
    assert remaining==[],remaining
    _,_,_,leaf=lab.lineage(updated)
    receipt=read(updated/'research/first-edition-review/zero-recall-20261227.json')
    assert digest(leaf)==receipt['lineage']['recorded'][-1]['download']
    report,replay=lab.exercise(updated)
    assert replay==receipt['replay']
    assert lab.canonical(report['math_cases'])==receipt['example']['mathCases']
    fields=lab.compare(wrong_report,report,['/input_file_hashes/12/sha256','/source_file_hashes/65/sha256','/artifacts/13/sha256'])
    tests=subprocess.run(['node','--test','tests/recall-denominator.test.mjs'],cwd=updated,capture_output=True,
                         encoding='utf8',timeout=90)
    if tests.returncode:raise ValueError(tests.stdout[-900:],tests.stderr[-400:])
    assert '# tests 5' in tests.stdout and '# pass 5' in tests.stdout and '# fail 0' in tests.stdout
    # Only corrupt an ephemeral copy of the reader output, after all the success cases.
    original=leaf.read_bytes()
    leaf.write_bytes(original+b'\n')
    try:
        lab.verified(leaf.parent,read(updated/fix.REPORT)['artifacts'][69])
    except AssertionError:refused=True
    else:raise AssertionError('stale artifact accepted')
    assert not git(root,'diff','--cached','--name-only',tip)
    print('reader',len(rows),'links',len(refs),'repaired',tip,flush=True)
    return tip,dict(selected=len(selected)+1,compared=len(rows),before=diffs,different=remaining,
                    archive=digest(package),lastLink=fix.sha(original),replay=replay,
                    mathCases=lab.canonical(report['math_cases']),tests=5,unchangedScoreFieldsExcept=fields,
                    inputRefusals=failures,refusedDamagedCopy=refused,corrections=refs,initialRun=wrong_run)


def main(logs):
    assert git(ROOT,'rev-parse','HEAD').decode().strip()==FIX
    assert logs.name.startswith('chain-92-') and logs.resolve(strict=True)==logs
    starter=read(logs/'ready.json')
    assert starter['meta']==prior['projection'] and starter['packs']==prior['packs']
    assert starter['owner']==digest(HERE/'zero-recall-20261227-stage.py')
    root=logs.parent/starter['root']
    assert root.parent==logs.parent and root.name.startswith('unpack-') and root.resolve(strict=True)==root
    start=starter['meta']['source']
    assert git(root,'rev-parse','HEAD').decode().strip()==start and not git(root,'remote')
    assert not (root/'.git/objects/info/alternates').exists()
    with TemporaryDirectory(dir=logs,prefix='compare-') as folder:
        work=Path(folder)
        current,projection=extend(root,work,start)
        assert projection['source']=='b67282f2ef6e3251f6844c822202a53263a9e9b2'
        tip,reader=replay(root,work,current,projection['source'])
    assert not work.exists()
    rebuilt=b.prev.source.validate(root,tip,b.prev.source.MASK)
    author=b.prev.source.validate(ROOT,FIX,b.prev.source.contact())
    assert len(rebuilt)==len(author)==1814 and rebuilt[-2:]==[projection['source'],tip]
    assert author[-2:]==[PIN,FIX]
    reachable=b.repo.reachable(root,tip)
    assert not set(author)&reachable and trial.inventory(root).keys()==reachable
    new=reachable-b.repo.reachable(root,start)
    deny=b.prev.source.needles(b.prev.source.contact())
    pattern=b.history.variants(b.history.scan.local_paths(b.history.source.profile()))
    counts=Counter()
    for oid,kind,data in trial.raw_items(root,sorted(new)):
        assert trial.identify(kind,data)==oid and not b.prev.source.matched(data,deny)
        assert not b.history.matches(data,pattern)
        counts[kind]+=1
    assert counts['commit']==11
    print('fsck',tip,len(reachable),dict(counts),flush=True)
    git(root,'fsck','--full','--strict','--no-reflogs','--no-progress',tip)
    assert not git(root,'remote') and not (root/'.git/objects/info/alternates').exists()
    assert git(ROOT,'rev-parse','HEAD').decode().strip()==FIX
    projection.update(preRepair=projection['source'],private=FIX,source=tip,objects=len(reachable),
        entries=len(b.step.files(root,tip)),commits=len(rebuilt),new=dict(counts),strict=True,
        reachable=trial.summary(reachable),pairs=projection['pairs']+[[FIX,tip]])
    proof=dict(program=digest(SELF),owner=starter['owner'],workdir=root.name,repair=digest(Path(fix.__file__)),
               previous=digest(HERE/'edition-rebuild-20261226.json'),packs=starter['packs'],project=projection,
               reader=reader,uploaded=False)
    write(logs/'review.json',proof)
    git(root,'update-ref',anchor,tip,start)
    (logs/'review.json').replace(logs/'final.json')
    print('finished',tip,flush=True)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    main(Path(sys.argv[1]).resolve(strict=True))
