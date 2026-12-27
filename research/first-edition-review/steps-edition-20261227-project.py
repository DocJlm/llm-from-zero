"""Apply four author revisions on top of the verified reader history, in a temporary repo."""
from importlib import import_module
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from part17_reader_zip import ROOT,HERE,read,write,digest

SELF=Path(__file__).resolve()
stage=import_module('steps-edition-20261227-stage')
a,b,PIN=stage.older.a,stage.b,stage.PIN
BASE=stage.older.PIN
repo,prev,step,trial,git=b.repo,b.prev,b.step,b.trial,b.git
history,tools=b.history,b.tools
START=stage.START


PROGRESS={'HANDOFF.md':38,'research/PROJECT.md':15}


def screen(scratch,delta):
    # Check an assertion in the earlier review against its frozen source and runtime evidence.
    from collections import defaultdict
    field=import_module('application-edition-20261227-field')
    origins=defaultdict(set)
    for _,rows in delta:
        for name,_,_,_,oid in rows:
            assert oid!=trial.ZERO
            origins[oid].add(name)
    assert len(origins)==86 and all(len(v)==1 for v in origins.values())
    files,stats=trial.delta(scratch,delta,{},set())
    assert stats['field_files']==1 and set(files)==set(origins)
    location=Path(field.__file__).relative_to(ROOT).as_posix()
    assert read(scratch/'delta-fields.json')==[dict(paths=[location],member=[],hits=[['literal_assignment',75]])]
    proof,_=field.check_field()
    receipt=Path(field.__file__).with_suffix('.json')
    verified=read(receipt)
    assert all(verified[k]==v for k,v in proof.items())
    assert verified['program']==digest(Path(field.__file__)) and verified['workspace']==BASE
    assert verified['temporaryRemoved'] and verified['execution']['H01-lifecycle']['previousServiceRejected']
    assert all(v['passed'] and not v['modelCalls'] for v in verified['execution'].values())
    assert digest(receipt)==stage.prior['projection']['changes']['fieldReview']
    key,=[oid for oid,paths in origins.items() if paths=={location}]
    assert digest(files[key])==verified['program']
    literal=field.raw(BASE,'labs/96-assistant-delivery/tests/run_http_lifecycle.py').splitlines()[68].strip()
    assert files[key].read_bytes().splitlines()[74].strip()==b'assert test.splitlines()[68].strip()=='+repr(literal).encode()
    stats['fieldReview']=digest(receipt)
    stats['checkedAssertion']=dict(source=location,line=75,originalLine=69,program=verified['program'])
    revisions=0
    first=git(ROOT,'show',BASE+':HANDOFF.md')
    boundary=first.index(b'\n\n')+2
    masks=tools.masks(Path(history.source.profile()))
    masked,n=tools.replace_home(first,masks)
    assert n==tools.compare(first,masked,masks,{})==PROGRESS['HANDOFF.md']
    for oid,names in origins.items():
        body=files[oid].read_bytes()
        if names=={'HANDOFF.md'}:
            raw=git(ROOT,'cat-file','blob',oid)
            assert tools.compare(raw,body,masks,{})==PROGRESS['HANDOFF.md']
            assert raw.startswith(first[:boundary]) and raw.endswith(first[boundary:])
            assert body.startswith(masked[:boundary]) and body.endswith(masked[boundary:])
            assert raw[:-len(first[boundary:])]==body[:-len(masked[boundary:])]
            revisions+=1
        else:
            assert trial.identify('blob',body)==oid and not names.intersection(PROGRESS)
    assert stats['new_handoffs']==revisions==1 and stats['mentions']==38
    assert stats['members']==2476 and stats['bytes']==16066232
    stats['versions']={'HANDOFF.md':revisions}
    return files,stats


def locate(logs):
    assert logs.name.startswith('sync-') and logs.resolve(strict=True)==logs
    meta=read(logs/'ready.json')
    root=logs.parent/meta['root']
    assert root.name.startswith('unpack-') and root.parent==logs.parent and root.resolve(strict=True)==root
    assert meta['owner']==digest(Path(stage.__file__)) and meta['private']==PIN and meta['base']==START
    assert meta['names']==digest(logs/'baseline.json') and meta['prior']==digest(stage.receipt)
    assert not git(root,'remote') and not (root/'.git/objects/info/alternates').exists()
    assert git(ROOT,'rev-parse','HEAD').decode().strip()==PIN
    return root,meta


MANIFEST='scripts/pages-downloads.json'


def tables(root):
    import json
    from hashlib import sha256
    def sh(data):
        return sha256(data).hexdigest()
    def raw(ref,name):
        return git(ROOT,'show',ref+':'+name)
    table_path='research/first-edition-review/cache-tables-20261227.json'
    table=json.loads(raw(PIN,table_path))
    assert table['readerInput']==START
    assert table['test']==sh(raw(PIN,'tests/reader-revisions.test.mjs'))
    proof=json.loads(raw(PIN,'research/first-edition-review/cache-workbook-20261227.json'))
    steps=[BASE,proof['intermediatePin'],table['author']]
    keys=['previous','intermediate','updated']
    assert proof['base']==BASE and git(ROOT,'merge-base','--is-ancestor',steps[-1],PIN)==b''
    original=raw(BASE,MANIFEST)
    prior=git(root,'show',START+':'+MANIFEST)
    divider=b'  "history": ['
    prefix,past=original.split(divider)
    before,masked=prior.split(divider)
    assert prefix==before
    x,y=map(json.loads,(original,prior))
    changes=[(i,j) for i,j in zip(x['history'],y['history'],strict=True) if i!=j]
    assert len(changes)==4 and all(i['path']==j['path'] and i['sha256']==j['previousSha256'] for i,j in changes)
    assert [i['path'] for i,j in changes]==table['differingHistoricalRows']
    output={}
    pkg='labs/application-retrieval/application-retrieval.zip'
    expected=[proof[k] for k in ('previous','intermediate','current')]
    for i,(ref,key) in enumerate(zip(steps,keys,strict=True)):
        old=raw(ref,MANIFEST)
        active,same=old.split(divider)
        assert same==past
        body=active+divider+masked
        assert sh(old)==table['variants']['author'][key]
        assert sh(body)==table['variants']['reader'][key]
        a=json.loads(old)
        assert json.loads(body)==dict(a,history=y['history'])
        row,=[r for r in json.loads(raw(ref,'docs/.vitepress/application-versions.json')) if r['path']==pkg]
        actual,=[r for r in a['release'] if r['path']==pkg]
        assert row['current']==actual['sha256']==expected[i]
        assert row.get('retired',[])==expected[:i]
        assert row['bytes']==actual['bytes']
        if i:
            diff=[(j,k) for j,k in zip(last,a['release'],strict=True) if j!=k]
            pair,=diff
            assert pair[0]['path']==pair[1]['path']==pkg
            assert pair[0].keys()==pair[1].keys() and {k for k in pair[0] if pair[0][k]!=pair[1][k]}=={'bytes','sha256'}
            data=raw(ref,'docs/public/'+pkg)
            assert len(data)==row['bytes'] and sh(data)==expected[i]
        oid=trial.identify('blob',old)
        assert oid not in output
        output[oid]=body
        last=a['release']
    assert sh(raw(PIN,MANIFEST))==proof['plan']==table['variants']['author']['updated']
    return output


def next_manifest(root):
    return tables(root)[git(ROOT,'rev-parse',PIN+':'+MANIFEST).decode().strip()]


def extend(root,logs):
    current=step.files(root,START)
    names=set(read(logs/'baseline.json'))
    assert git(root,'rev-parse','HEAD').decode().strip()==START
    initial=repo.reachable(root,START)
    delta=history.transitions(git(ROOT,*history.RAW[:-1],BASE+'..'+PIN))
    added={name for rev,rows in delta for name,*_ in rows}
    assert len(delta)==4 and len(added)==70 and delta[-1][0]==PIN
    print('previous projection',START,len(initial),flush=True)
    addr=prev.source.contact()
    deny=prev.source.needles(addr)
    pattern=history.variants(history.scan.local_paths(history.source.profile()))
    with TemporaryDirectory(dir=logs,prefix='files-') as tiny:
        blobs,stats=screen(Path(tiny),delta)
        assert stats['field_files']==1 and stats['objects']==stats['statuses']==86
        assert stats['versions']['HANDOFF.md']==1
        versions=tables(root)
        keys=[oid for _,rows in delta for name,_,_,_,oid in rows if name==MANIFEST]
        assert keys==list(versions)[1:] and len(keys)==2
        for key in keys:
            blobs[key].write_bytes(versions[key])
        stats['tableUpdates']=len(keys)
        stats['inheritedHistoryRows']=4
        assert not any(prev.source.matched(f.read_bytes(),deny) for f in blobs.values())
        ids={h:trial.identify('blob',f.read_bytes()) for h,f in blobs.items()}
        trial.store_files(root,'blob',{ids[h]:p for h,p in blobs.items()})
    git(root,'read-tree',START)
    left,right=BASE,START
    pairs=[]
    for rev,rows in delta:
        request=[]
        for name,oldmode,before,mode,after in rows:
            assert name.split('/')[0] in {'docs','scripts','tests','research','labs','HANDOFF.md'}
            assert mode=='100644' and after in ids and not history.matches(name.encode(),pattern)
            if before==trial.ZERO:
                assert name not in current
            else:
                target=ids.get(before,before)
                if name in PROGRESS and before not in ids:
                    raw=git(ROOT,'cat-file','blob',before)
                    masked,n=tools.replace_home(raw,tools.masks(Path(history.source.profile())))
                    assert n==PROGRESS[name] and tools.compare(raw,masked,tools.masks(Path(history.source.profile())),{})==n
                    target=trial.identify('blob',masked)
                if name==MANIFEST and before not in ids:
                    assert before==git(ROOT,'rev-parse',BASE+':'+name).decode().strip()
                    target=git(root,'rev-parse',START+':'+name).decode().strip()
                assert current[name]==(oldmode,target),name
            assert (ids[after]!=after)==(name in PROGRESS or name==MANIFEST)
            current[name]=(mode,ids[after])
            request.append((mode+' '+ids[after]+'\t'+name+'\0').encode())
        git(root,'update-index','-z','--index-info',data=b''.join(request))
        tree=git(root,'write-tree').decode().strip()
        raw=git(ROOT,'cat-file','commit',rev)
        assert raw.splitlines()[1]==b'parent '+left.encode()
        converted=prev.last.mask.render(raw,addr,right,deny,tree)
        assert not history.matches(converted,pattern)
        assert raw.split(b'\n\n',1)[1]==converted.split(b'\n\n',1)[1]
        oid=git(root,'hash-object','-t','commit','-w','--stdin',data=converted).decode().strip()
        assert trial.identify('commit',converted)==oid
        left,right=rev,oid
        pairs.append([left,right])
    assert git(root,'for-each-ref','--format=%(refname)').decode().splitlines()==[a.anchor]
    assert step.files(root,right)==current
    assert not git(root,'remote') and not (root/'.git/objects/info/alternates').exists()
    author=prev.source.validate(ROOT,PIN,addr)
    candidate=prev.source.validate(root,right,prev.source.MASK)
    assert len(author)==len(candidate)==stage.prior['projection']['commits']+len(delta)==1880
    assert list(map(list,zip(author[-len(delta):],candidate[-len(delta):],strict=True)))==pairs
    reachable=repo.reachable(root,right)
    assert trial.summary(initial)==stage.prior['projection']['reachable']
    assert initial<reachable and trial.inventory(root).keys()==reachable and not reachable.intersection(author)
    for oid,kind,data in trial.raw_items(root,sorted(reachable-initial)):
        assert trial.identify(kind,data)==oid and not prev.source.matched(data,deny)
        assert not history.matches(data,pattern)
    assert not any(h in reachable for h,v in ids.items() if h!=v)
    assert len(pairs)==len(delta)
    assert all(git(root,'rev-parse',rev+'^').decode().strip()==parent
               for (_,rev),parent in zip(pairs,[START]+[r for _,r in pairs[:-1]],strict=True))
    print('checking object integrity',len(reachable),flush=True)
    git(root,'fsck','--full','--strict','--no-reflogs','--no-progress',right)
    git(root,'update-ref',a.anchor,right,START)
    git(root,'read-tree','--empty')
    return current,names|added,dict(source=right,private=PIN,pairs=pairs,base=START,commits=len(candidate),
        changes=stats,paths=len(added),entries=len(current),new=len(reachable-initial),objects=len(reachable),
        reachable=trial.summary(reachable),strict=True,remotes=0,alternates=False)


def compare(root,current,tip):
    author=step.files(ROOT,PIN)
    before=step.files(ROOT,BASE)
    last=step.files(root,START)
    missing=sorted(author.keys()-current.keys())
    modified={k for k in current if current[k]!=author[k]}
    assert len(missing)==8 and missing==sorted(before.keys()-last.keys())
    assert not current.keys()-author.keys() and all(k.startswith('labs/114-multimodal-evidence/') and k.endswith('.wav') for k in missing)
    assert len({author[k][1] for k in missing})==2
    assert trial.summary(missing)==a.earlier.prior['visibility']['omittedDigest']
    assert modified=={k for k in last if last[k]!=before[k]}
    assert all((current[k],author[k])==(last[k],before[k]) for k in modified if k not in PROGRESS and k!=MANIFEST)
    assert MANIFEST in modified and git(root,'show',tip+':'+MANIFEST)==next_manifest(root)
    assert set(PROGRESS)<=modified
    for k,n in PROGRESS.items():
        assert tools.compare(git(ROOT,'show',PIN+':'+k),git(root,'show',tip+':'+k),
                             tools.masks(Path(history.source.profile())),{})==n
    index=a.v.table(git(root,'show',tip+':'+a.v.TABLE))
    reader=a.v.verify(index,a.v.load(root,tip,index))
    assert reader==stage.prior['difference']['records']
    return dict(private=len(author),omitted=len(missing),modified=len(modified),same=len(current)-len(modified),
                omittedDigest=trial.summary(missing),modifiedDigest=trial.summary(modified),records=reader)


def main(logs):
    root,header=locate(logs)
    if not (logs/'tail.json').exists():
        current,names,tail=extend(root,logs)
        write(logs/'tail.json',tail)
        write(logs/'names.json',sorted(names))
    tail=read(logs/'tail.json')
    tip=tail['source']
    assert tail['private']==PIN and tail['base']==START and tail['strict']
    assert git(root,'rev-parse','HEAD').decode().strip()==tip and not git(root,'remote')
    current=step.files(root,tip)
    diff=compare(root,current,tip)
    print('same, changed, omitted',diff['same'],diff['modified'],diff['omitted'],flush=True)
    names=set(read(logs/'names.json'))
    # Use the recorded checkout plus new files and lab-specific fixtures.
    names.update(k for k in current if k.startswith(('labs/90-','labs/91-','labs/92-')))
    names.update(['research/application-rag-eval-lab-freeze.json','research/reading/application-rag-eval-hand-inputs.json',
                  'research/results/application-rag-eval-hand-v1.json'])
    names.update(['labs/15-batches-loss-optimization/batches_loss_optimization.py'])
    names.update(k for k in current if k.startswith('labs/202-graph-paths/'))
    assert {'research/reading/rag-arrows-20261227.json','docs/.vitepress/tensor-files.json',
            'research/first-edition-review/edge-budget-20261227-practice.py'} <= names
    assert {'research/reading/qwen4-shards-20261227.json','research/reading/qwen4-pieces-20261227.json',
            'research/first-edition-review/axis-inputs-20261227.json','START_HERE.md'}<=names
    table='research/bge-m3-v1/paper.json'
    names.add(table)
    old=logs.parent/header['old']
    assert old.resolve()==old and old.name.startswith('queues-') and old.parent==logs.parent
    names.update({'labs/30-first-lm-training/outputs/formal-20260920/evaluation.csv',
                  'labs/86-limited-tools/replay.py','labs/86-limited-tools/task.json',
                  'labs/86-limited-tools/cards.json','labs/86-limited-tools/parameters.json',
                  'labs/86-limited-tools/answer.schema.json','labs/86-limited-tools/fixtures.jsonl',
                  'labs/86-limited-tools/requirements.txt'})
    names.update({'research/first-edition-review/reader-revision-index-20261214.json',
                  'research/first-edition-review/application-recall-20261227.json',
                  'research/first-edition-review/application-packs-20261227.json',
                  'research/first-edition-review/application-tables-20261227.json',
                  'research/first-edition-review/application-reader-20261227-retest.json',
                  'research/first-edition-review/plot-edition-20261227.json',
                  'labs/96-assistant-delivery/tests/run_http_lifecycle.py',
                  'labs/96-assistant-delivery/src/llm_study_assistant/server.py'})
    assert names<=current.keys()
    if not (logs/'selection.json').exists():
        selected=b.base.base_review.checkout(root,old,current,names,tip)
        write(logs/'selection.json',selected)
    selected=read(logs/'selection.json')
    assert selected['selected']>stage.prior['selection']['selected']
    assert selected['selected']+selected['skipped']==len(current)
    assert digest(root/table)==read(root/'research/reading/rank-gain-20261227-miracl.json')['table']
    prev.verify(root,tip)
    print('checked out',read(logs/'selection.json')['selected'],tip,flush=True)
    write(logs/'projection.json',dict(projection=tail,difference=diff,driver=digest(SELF),
           selection=read(logs/'selection.json'),owner=header['owner'],packs=header['packs'],prior=header['prior']))


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    repo.last.shell()
    main(Path(sys.argv[1]).resolve(strict=True))
