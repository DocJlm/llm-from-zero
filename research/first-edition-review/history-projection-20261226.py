"""Local, independent bare reader trial. Never writes in the source checkout or to a remote."""
from collections import Counter, defaultdict
from hashlib import sha1, sha256
from importlib import import_module
from pathlib import Path
from tempfile import mkdtemp
import json
import os
import shutil
import sys

from part17_reader_zip import ROOT, HERE, digest, read, write

SELF=Path(__file__).resolve()
PIN='3dbac38fad6568f821d809b0e7fcb3e267e1a546'
tree_trial=import_module('history-tree-trial-20261226')
history=tree_trial.history
base=history.recovery
git=base.git
ZERO=history.ZERO
REF='refs/heads/candidate'


def summary(values):
    return sha256(('\n'.join(sorted(values))+'\n').encode()).hexdigest()


def inventory(repo):
    items=git(repo,'cat-file','--batch-all-objects','--unordered','--batch-check='+base.FMT)
    result={}
    for h,t,n in map(str.split,items.decode().splitlines()):
        assert h not in result and t in ('blob','tree','commit')
        result[h]=(t,int(n))
    return result


def fresh(work):
    target=work/'candidate.git'
    assert target.resolve()==target and not target.exists()
    git(work,'init','-q','--bare','--initial-branch=candidate','candidate.git')
    assert not inventory(target)
    return target


def check_repo(work):
    repo=work/'candidate.git'
    assert work.name.startswith('candidate-') and repo.resolve()==repo
    assert not repo.is_relative_to(ROOT) and not repo.samefile(work.parent/'recovered.git')
    assert git(repo,'rev-parse','--is-bare-repository').strip()==b'true'
    assert git(repo,'symbolic-ref','HEAD').decode().strip()==REF and not git(repo,'remote')
    assert Path(git(repo,'rev-parse','--absolute-git-dir').decode().strip()).resolve()==repo
    for name in ('objects/info/alternates','objects/info/http-alternates','info/grafts','shallow','commondir'):
        assert not (repo/name).exists()
    return repo


def original(private):
    repo=private/'recovered.git'
    receipt=read(HERE/'history-recovery-20261226.json')
    trial=read(HERE/'history-tree-trial-20261226.json')
    assert receipt['revision']==trial['revision']==base.PIN
    assert base.independent(repo)==receipt['restore']
    assert digest(Path(base.__file__))==receipt['program']
    assert digest(Path(tree_trial.__file__))==trial['program']
    assert git(ROOT,'merge-base','--is-ancestor',base.PIN,PIN)==b''
    assert git(ROOT,'rev-parse',base.PIN).strip()==git(repo,'rev-parse','HEAD').strip()
    assert git(ROOT,'rev-parse','--show-toplevel').decode().strip() and not private.is_relative_to(ROOT)
    paths=private/'presence-v1'/'positions.jsonl'
    assert digest(paths)==read(HERE/'history-snapshots-20261226.json')['collector']['findings_sha256']
    raw=[json.loads(x) for x in paths.read_bytes().splitlines()]
    voices={r['oid'] for r in raw if r['group'] in ('speech-main','speech-correction')}
    assert len(voices)==3
    mapping,=(p for p in private.glob('trees-*/mapping.json') if digest(p)==trial['mappings'])
    ancestor,=(p for p in private.glob('ancestors-*/mapping.json') if digest(p)==trial['former'])
    changes=read(mapping)
    replacements={h:(ancestor if v['origin'].startswith('past_') else mapping).parent/h
                  for h,v in changes.items()}
    assert len(changes)==1536 and voices.isdisjoint(changes)
    assert {r['oid'] for r in raw if r['group'] in ('profile','former_query_file')}<=changes.keys()
    assert {v['oid'] for v in changes.values()}.isdisjoint(changes.keys()|voices)
    return repo,voices,changes,replacements


def copy_blobs(source, target, objects):
    # Plain object IDs only. No --revs, alternates, fetch, delta bases from outside the selection or refs.
    assert objects
    prefix=(target/'objects/pack/pack').as_posix()
    ids=('\n'.join(sorted(objects))+'\n').encode()
    name=git(source,'-c','pack.threads=2','-c','core.deltaBaseCacheLimit=64m',
             '-c','pack.compression=1','-c','core.bigFileThreshold=8m',
             'pack-objects','--no-reuse-delta','--window=0','--quiet',prefix,data=ids).decode().strip()
    assert len(name)==40 and int(name,16)>0
    pack=target/'objects/pack'/('pack-'+name+'.pack')
    assert pack.exists() and pack.with_suffix('.idx').exists()
    return dict(objects=len(objects),ids=summary(objects),pack_bytes=pack.stat().st_size,pack=name)


def start(private):
    source,voices,changes,_=original(private)
    assert private.name=='history-local-f25b6793a' and shutil.disk_usage(private).free>17*1024**3
    work=Path(mkdtemp(prefix='candidate-',dir=private))
    print('Created',work.name,flush=True)
    target=fresh(work)
    assert check_repo(work)==target
    blobs={k:v for k,v in inventory(source).items() if v[0]=='blob'}
    assert len(blobs)==106128 and changes.keys()|voices<=blobs.keys()
    wanted={h:v for h,v in blobs.items() if h not in changes and h not in voices}
    report=copy_blobs(source,target,wanted)
    assert inventory(target)==wanted and not git(target,'for-each-ref')
    write(work/'kept.json',dict(source=base.PIN,blocked=len(blobs)-len(wanted),**report))
    print(report,flush=True)


def identify(kind,data):
    return sha1(f'{kind} {len(data)}\0'.encode()+data).hexdigest()


def raw_items(source,objects):
    # Small bounded batches only: metadata and changes since the baseline.
    if not objects:
        return
    data=git(source,'cat-file','--batch',data=('\n'.join(objects)+'\n').encode())
    pos=0
    for name in objects:
        end=data.index(b'\n',pos)
        h,kind,n=data[pos:end].decode().split()
        assert h==name
        pos=end+1
        raw=data[pos:pos+int(n)]
        pos+=len(raw)
        assert data[pos:pos+1]==b'\n' and identify(kind,raw)==name
        pos+=1
        yield name,kind,raw
    assert pos==len(data)


def edits(private):
    src=private/'changes.raw'
    collector=read(private/'presence-v1/collector.json')
    assert digest(src)==collector['changes']
    old=history.transitions(src.read_bytes())
    new=history.transitions(git(ROOT,*history.RAW[:-1],base.PIN+'..'+PIN))
    assert len(old)==1735 and old[-1][0]==base.PIN
    assert len(new)==17 and new[-1][0]==PIN
    assert [c for c,_ in old+new]==git(ROOT,'rev-list','--reverse',PIN).decode().splitlines()
    return old,new


def delta(work,new,known,blocked):
    # Read and inspect every added byte from every intermediate revision, including superseded handoffs.
    by_id=defaultdict(set)
    for _,chunk in new:
        for name,_,_,_,h in chunk:
            if h!=ZERO:
                by_id[h].add(name)
    home=history.source.profile()
    mask=tree_trial.trial.prior.masks(Path(home))
    homes=history.scan.local_paths(home)
    enc=history.variants(homes)
    assert not any(history.matches(p.encode(),enc) for v in by_id.values() for p in v)
    extra=sorted(set(by_id)-known.keys())
    out=work/'delta'
    out.mkdir(exist_ok=True)
    files,fields={},[]
    counts=Counter()
    for h,kind,raw in raw_items(ROOT,extra):
        assert kind=='blob'
        paths=sorted(by_id[h])
        counts['bytes']+=len(raw)
        counts['objects']+=1
        body=raw
        if history.matches(raw,enc):
            assert paths==['HANDOFF.md'],paths
            body,n=tree_trial.trial.prior.replace_home(raw,mask)
            assert tree_trial.trial.prior.compare(raw,body,mask,{})==n>0
            counts['new_handoffs']+=1
            counts['mentions']+=n
        assert h not in blocked
        counts['members']+=tree_trial.safe_bytes(body,paths,enc)
        def visit(blob,names):
            codec,found=history.scan.scan_text(blob,homes)
            if found:
                fields.append(dict(paths=paths,member=names,hits=found))
            fmt=history.scan.archive_type(names or paths,blob)
            if fmt:
                for child,_,part in history.scan.entries(fmt,blob):
                    visit(part,[child])
        visit(body,[])
        item=out/h
        if item.exists():
            assert item.read_bytes()==body
        else:
            with item.open('xb') as f:
                f.write(body)
        files[h]=item
    write(work/'delta-fields.json',fields)
    counts['field_files']=len(fields)
    counts['statuses']=sum(len(v) for v in by_id.values())
    return files,dict(counts)


def history_files(work):
    private=work.parent
    source,voices,changes,replacements=original(private)
    old,new=edits(private)
    ids=inventory(source)
    known={h:n for h,(kind,n) in ids.items() if kind=='blob'}
    unchanged={h for h in known if h not in voices and h not in changes}
    before=read(work/'kept.json')
    assert before['source']==base.PIN and before['ids']==summary(unchanged)
    extra,counts=delta(work,new,known,voices|changes.keys())
    inputs={**replacements,**extra}
    results={}
    once={}
    sizes={}
    for h,path in inputs.items():
        data=path.read_bytes()
        updated=identify('blob',data)
        fingerprint=sha256(data).hexdigest()
        assert updated not in voices and updated not in changes
        if h in changes:
            v=changes[h]
            assert (v['oid'],v['sha256'],v['bytes'])==(updated,fingerprint,len(data))
        once[updated]=path
        sizes[updated]=len(data)
        if updated!=h:
            results[h]=dict(oid=updated,sha256=fingerprint,bytes=len(data))
    assert not results.keys() & set(once)
    generated={h:f for h,f in once.items() if h not in unchanged}
    write(work/'replacements.json',results)
    report=dict(added=counts,kept=len(unchanged),emitted=len(generated),
                duplicated_ids=len(inputs)-len(generated),voices=len(voices),
                replacements=len(results),table=digest(work/'replacements.json'))
    write(work/'plan.json',report)
    print(report,flush=True)
    return old,new,voices,results,generated,unchanged|set(once)


def store_files(target,kind,files):
    items=sorted(files)
    if not items:
        return
    request=''.join(files[h].resolve(strict=True).as_posix()+'\n' for h in items).encode()
    assert request.count(b'\n')==len(items)
    answer=git(target,'-c','core.compression=1','hash-object','-t',kind,'-w',
               '--stdin-paths','--no-filters',data=request)
    assert answer.decode().splitlines()==items,kind


def persist(folder,h,body):
    dst=folder/h
    if dst.exists():
        assert dst.read_bytes()==body
    else:
        with dst.open('xb') as f:
            f.write(body)
    return dst


def make_trees(work,steps,commits,swaps,voices):
    """Replay all path-level changes, checking every original root before accepting its counterpart."""
    scratch=work/'trees'
    scratch.mkdir(exist_ok=True)
    replacement={h:rec['oid'] for h,rec in swaps.items()}
    assert voices.isdisjoint(replacement)
    active={}
    folders={():{}}
    versions,trees,roots={}, {}, []
    paths=defaultdict(set)
    original_roots=set()
    used=set()
    excluded=set()
    removed=Counter()
    total=Counter()
    for rev,edits_at_rev in steps:
        dirty=set()
        for name,oldmode,old,mode,new in edits_at_rev:
            parts=tuple(name.encode().split(b'/'))
            parent,leaf=parts[:-1],parts[-1]
            for j in range(len(parts)):
                key=parts[:j]
                dirty.add(key)
                folders.setdefault(key,{})
            folder=folders[parent]
            if old==ZERO:
                assert name not in active and leaf not in folder
            else:
                assert active.pop(name)==(oldmode,old)
                assert folder.pop(leaf)[1].hex()==old
                if old in voices:
                    excluded.remove(name)
            if new!=ZERO:
                active[name]=(mode,new)
                after=replacement.get(new,new)
                if new in voices:
                    excluded.add(name)
                    paths[new].add(name)
                    after=None
                elif new in replacement:
                    used.add(new)
                folder[leaf]=(mode.encode()+b' '+leaf+b'\0',bytes.fromhex(new),
                              bytes.fromhex(after) if after else None)
        if excluded:
            total['affected_snapshots']+=1
            removed.update(excluded)
        current_root=None
        for key in sorted(dirty,key=lambda x:(-len(x),x)):
            folder=folders[key]
            if not folder and key:
                del folders[key]
                folders[key[:-1]].pop(key[-1]+b'/',None)
                continue
            entries=[folder[n] for n in sorted(folder)]
            before=tree_trial.tree_id(prefix+h for prefix,h,_ in entries)
            changed=before not in versions
            if changed:
                data=b''.join(prefix+h for prefix,_,h in entries if h is not None)
                new_id=identify('tree',data) if data else None
                versions[before]=bytes.fromhex(new_id) if new_id else None
                if new_id and new_id not in trees:
                    trees[new_id]=persist(scratch,new_id,data)
            alt=versions[before]
            if key:
                folders[key[:-1]][key[-1]+b'/']=(b'40000 '+key[-1]+b'\0',before,alt)
            else:
                assert commits[rev].startswith(b'tree '+before.hex().encode()+b'\n')
                assert alt is not None and before!=alt
                current_root=alt.hex()
                original_roots.add(before)
        assert current_root is not None
        roots.append((rev,current_root))
    assert used==replacement.keys() and paths.keys()==voices
    assert set(removed)==set(read(HERE/'huihui-distribution.json')['direct'])|{
        'docs/public/labs/audio-frame-ledger/audio-frame-ledger.zip'}
    assert excluded==set(read(HERE/'sample-boundary-20261226-audio.json')['direct'])
    total.update(original_trees=len(versions),revised_trees=len(trees),
                 changed_trees=sum(a!=b for a,b in versions.items()),
                 pruned_trees=sum(b is None for b in versions.values()),
                 snapshots=len(roots),distinct_roots=len(original_roots),original_paths=len(active),
                 omitted_now=len(excluded),replaced_now=sum(h in replacement for _,h in active.values()))
    write(work/'omissions.json',dict(occurrences=removed,paths={h:sorted(v) for h,v in paths.items()}))
    write(work/'tree-stats.json',dict(total))
    write(work/'roots.json',roots)
    print(dict(total),flush=True)
    return trees,roots


def make_commits(work,roots,raw):
    scratch=work/'commits'
    scratch.mkdir(exist_ok=True)
    prev,alt=None,None
    objects,ledger={},[]
    patterns=history.variants(history.scan.local_paths(history.source.profile()))
    for orig,root in roots:
        commit=raw[orig]
        header,message=commit.split(b'\n\n',1)
        lines=header.split(b'\n')
        assert lines[0].startswith(b'tree ')
        if prev:
            assert lines[1]==b'parent '+prev.encode()
        metadata=lines[2 if prev else 1:]
        assert [line.split(b' ',1)[0] for line in metadata]==[b'author',b'committer']
        assert not history.matches(commit,patterns)
        # Local fidelity test only. No signing, publication or change to the original author fields.
        prefix=b'tree '+root.encode()+b'\n'
        if prev:
            prefix+=b'parent '+alt.encode()+b'\n'
        body=prefix+b'\n'.join(metadata)+b'\n\n'+message
        new=identify('commit',body)
        assert new!=orig and new not in objects
        objects[new]=persist(scratch,new,body)
        ledger.append([orig,new])
        prev,alt=orig,new
    write(work/'commits.json',ledger)
    return objects,alt


def assemble(work):
    target=check_repo(work)
    assert not git(target,'for-each-ref')
    old,new,voices,swaps,items,blobs=history_files(work)
    assert read(work/'plan.json')['added']['field_files']==0
    raw={}
    for source,steps in ((work.parent/'recovered.git',old),(ROOT,new)):
        for h,kind,body in raw_items(source,[rev for rev,_ in steps]):
            assert kind=='commit' and h not in raw
            raw[h]=body
    assert len(raw)==1752
    trees,roots=make_trees(work,old+new,raw,swaps,voices)
    commits,tip=make_commits(work,roots,raw)
    for kind,objects in [('blob',items),('tree',trees),('commit',commits)]:
        print('Writing private',kind,len(objects),flush=True)
        store_files(target,kind,objects)
    info=inventory(target)
    for kind,objects in [('blob',blobs),('tree',trees),('commit',commits)]:
        assert {k for k,(t,n) in info.items() if t==kind}==set(objects)
    assert not (voices|swaps.keys())&info.keys()
    assert (work/'candidate.git').samefile(target) and not git(target,'for-each-ref')
    git(target,'update-ref',REF,tip,ZERO)
    print('Local trial ready',tip,flush=True)


def tip_tree(source,key):
    data=git(source,'ls-tree','-r','-z','--full-tree',key)
    result={}
    for row in data.rstrip(b'\0').split(b'\0'):
        meta,path=row.split(b'\t',1)
        mode,kind,h=meta.decode().split()
        name=path.decode()
        assert kind=='blob' and mode in ('100644','100755') and name not in result
        result[name]=(mode,h)
    return result


def revised(work):
    target=check_repo(work)
    records=read(work/'commits.json')
    assert len(records)==len(dict(records))==1752 and records[-1][0]==PIN
    tip=records[-1][1]
    assert git(target,'for-each-ref','--format=%(objectname) %(refname)').splitlines()==[(tip+' '+REF).encode()]
    assert git(target,'rev-parse','HEAD').decode().strip()==tip
    return target,records


def graph(work):
    target,records=revised(work)
    source,voices,_,_=original(work.parent)
    old,new=edits(work.parent)
    swaps=read(work/'replacements.json')
    opening=read(work/'kept.json')
    assert opening['source']==base.PIN
    assert digest(work/'replacements.json')==read(work/'plan.json')['table']
    blocked=voices|swaps.keys()
    assert not blocked & {row['oid'] for row in swaps.values()}
    def pair(mode,h):
        if h in voices:
            return '000000',ZERO
        return mode,swaps[h]['oid'] if h in swaps else h
    # Compare the complete history obtained from Git with a transformed path-by-path change list.
    # If a step is tree-identical, --raw still has to contain its header.
    raw=git(target,*history.RAW[:-1],REF)
    actual=history.transitions(raw)
    assert len(actual)==len(records)
    counts=Counter()
    allowed=Counter()
    visible=set()
    touched=set()
    for (h,changes),(rev,entries),(a,b) in zip(old+new,actual,records,strict=True):
        assert (h,rev)==(a,b)
        expected=[]
        for name,om,old_id,nm,new_id in changes:
            before=pair(om,old_id)
            after=pair(nm,new_id)
            if before!=after:
                expected.append((name,*before,*after))
            else:
                allowed['collapsed' if old_id not in voices and new_id not in voices else 'omitted']+=1
            if old_id in voices or new_id in voices:
                touched.add(name)
        assert entries==expected,(a,b,len(entries),len(expected))
        if not entries:
            counts['empty']+=1
        counts['original_path_edits']+=len(changes)
        counts['candidate_path_edits']+=len(entries)
        visible.update(row[4] for row in entries if row[4]!=ZERO)
    assert touched==set(read(work/'omissions.json')['occurrences'])
    assert counts['original_path_edits']==counts['candidate_path_edits']+sum(allowed.values())
    # Re-read the exact commit payloads from each store. Only tree and parent identities may differ.
    before={}
    for path,steps in ((source,old),(ROOT,new)):
        for h,kind,body in raw_items(path,[c for c,_ in steps]):
            assert kind=='commit'
            before[h]=body
    prev=None
    roots=read(work/'roots.json')
    for (h,k,body),(a,b),(prior,tree) in zip(raw_items(target,[b for a,b in records]),records,roots,strict=True):
        assert k=='commit' and h==b and prior==a
        lines=before[a].split(b'\n')
        lines[0]=b'tree '+tree.encode()
        if prev:
            assert lines[1]==b'parent '+prev[0].encode()
            lines[1]=b'parent '+prev[1].encode()
        assert body==b'\n'.join(lines)
        prev=(a,b)
    tip=tip_tree(target,REF)
    existing=tip_tree(ROOT,PIN)
    expected={p:pair(mode,h) for p,(mode,h) in existing.items() if h not in voices}
    assert tip==expected
    assert set(existing)-tip.keys()==read(HERE/'sample-boundary-20261226-audio.json')['direct'].keys()
    same=sum(v==existing[p] for p,v in tip.items())
    assert len(tip)-same==1333
    current='docs/public/labs/audio-frame-ledger/audio-frame-ledger.zip'
    assert tip[current]==existing[current]
    assert all(v==existing[p] for p,v in tip.items() if p.startswith('docs/zh-cn/'))
    assert len([p for p in tip if p.startswith('docs/public/labs/') and p.endswith('.zip')])==218
    info=inventory(target)
    reachable=set(git(target,'rev-list','--objects','--no-object-names',REF).decode().splitlines())
    assert not blocked & info.keys()
    assert reachable==info.keys()
    assert visible=={h for h,(t,n) in info.items() if t=='blob'}
    assert len(info)==len(visible)+len(records)+read(work/'tree-stats.json')['revised_trees']
    for f in (target/'objects').rglob('*'):
        assert f.absolute()==f.resolve() and not f.is_symlink()
        if f.is_file():
            assert f.stat().st_nlink==1 and f.suffix!='.promisor'
    assert git(target,'fsck','--strict','--full','--no-progress',require_silent=True)==b''
    report=dict(tip=records[-1][1],git=git(target,'--version').decode().strip(),
                object_inventory=Counter(t for t,n in info.values()),fsck_strict=True,
                all_objects_reachable=True,excluded_ids=len(blocked),blocked_objects_retained=0,
                metadata_compared=len(records),source_graph=summary(before),trial_graph=summary(reachable),
                pairs=digest(work/'commits.json'),paths=counts,removed=allowed,revision_log=sha256(raw).hexdigest(),
                original_files=len(existing),candidate_files=len(tip),identical_files=same,
                modified_files=len(tip)-same,omitted_files=len(existing)-len(tip),
                no_alternates=True,no_remotes=True,no_hardlinks=True)
    write(work/'checked-graph.json',report)
    print(report,flush=True)


def receipt(work):
    repo,rows=revised(work)
    g=read(work/'checked-graph.json')
    stats=read(work/'tree-stats.json')
    plan=read(work/'plan.json')
    links=read(work/'checked-links.json')
    objects=read(work/'checked-bytes.json')
    assert rows[-1]==[PIN,g['tip']] and g['pairs']==digest(work/'commits.json')
    assert objects['program']==digest(HERE/(SELF.stem+'-bytes.py'))
    assert objects['tip']==g['tip'] and objects['pin']==PIN
    assert objects['reader']==digest(Path(history.scan.__file__))
    assert plan['table']==digest(work/'replacements.json')
    assert plan['replacements']+plan['voices']==g['excluded_ids']
    assert g['candidate_files']==g['identical_files']+stats['replaced_now']
    assert g['original_files']==g['candidate_files']+stats['omitted_now']
    assert plan['added']['field_files']==0 and not read(work/'delta-fields.json')
    assert links['version_table']==digest(work/'reader-versions.json')
    assert links['references']==digest(work/'citation-map.json')
    checks=links['checks']
    assert checks['verified_copies']==checks['altered_hash_rejected']==stats['replaced_now']
    assert checks['omitted']==stats['omitted_now']
    counts=objects['all_objects']
    assert all(counts[k]==g['object_inventory'][k] for k in ('blob','commit'))
    assert stats['revised_trees']==g['object_inventory']['tree']
    omitted=read(work/'omissions.json')
    assert len(omitted['occurrences'])==11 and len(omitted['paths'])==3
    assert g['fsck_strict'] and g['all_objects_reachable'] and not g['blocked_objects_retained']
    assert not objects['excluded_original_matches'] and not objects['excluded_profiles_found']
    assert git(ROOT,'rev-parse',PIN+'^{commit}').decode().strip()==PIN
    tools={p.name:digest(p) for p in [SELF,HERE/(SELF.stem+'-links.py'),HERE/(SELF.stem+'-bytes.py')]}
    detail=dict(source=PIN,base=base.PIN,tools=tools,kept=read(work/'kept.json'),plan=plan,
                graph=g,history=stats,bytes=objects,links=links,omissions=omitted['occurrences'],
                source_repo_rewritten=False,offline_only=True,published=False)
    write(SELF.with_suffix('.json'),detail)
    print('Bound local candidate',g['tip'],stats['snapshots'],counts['members'],flush=True)


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=3 or sys.argv[1] not in ('start','assemble','graph','receipt'):
        raise SystemExit('Expected start PRIVATE_PARENT or assemble|graph|receipt WORK')
    command={'start':start,'assemble':assemble,'graph':graph,'receipt':receipt}[sys.argv[1]]
    command(Path(sys.argv[2]).resolve(strict=True))
