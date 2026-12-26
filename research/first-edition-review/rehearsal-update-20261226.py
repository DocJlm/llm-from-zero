"""Offline incremental handoff from one pinned local history trial, with a fresh recipient."""
from collections import Counter
from importlib import import_module
from pathlib import Path
from tempfile import mkdtemp
import json
import sys

from part17_reader_zip import ROOT,HERE,digest,read,write

trial=import_module('history-projection-20261226')
git=trial.git
history=trial.history
SELF=Path(__file__).resolve()
LAST='18314a69d47de32a19dab098cf7511aae2c635b8'
RAW='3dbac38fad6568f821d809b0e7fcb3e267e1a546'
BASE='3512d94d04a509729e5b2090aba5237a1083bed2'
REF='refs/heads/trial'
PIN=HERE/'history-projection-20261226.json'
ZERO=trial.ZERO


def base(work):
    audit=read(PIN)
    existing=work/'candidate.git'
    assert work.is_dir() and not existing.is_symlink()
    assert RAW==trial.PIN==audit['source'] and BASE==audit['graph']['tip']
    for name,h in audit['tools'].items():
        assert digest(HERE/name)==h
    assert read(work/'checked-graph.json')==audit['graph']
    assert digest(work/'replacements.json')==audit['plan']['table']
    assert git(existing,'rev-parse',trial.REF).decode().strip()==BASE
    assert not (existing/'objects/info/alternates').exists() and not git(existing,'remote')
    return existing


def borrow(repo,existing):
    assert not git(repo,'remote')
    link=repo/'objects/info/alternates'
    source=(existing/'objects').resolve(strict=True)
    assert source==existing/'objects' and source!=ROOT/'.git/objects'
    with link.open('xb') as out:
        out.write((source.as_posix()+'\n').encode())
    assert git(repo,'cat-file','-t',BASE)==b'commit\n'
    git(repo,'update-ref','refs/heads/base',BASE,ZERO)


def files(repo,key):
    data=git(repo,'ls-tree','-r','-z',key)
    rows={}
    for line in data.split(b'\0')[:-1]:
        meta,raw=line.split(b'\t',1)
        mode,kind,h=meta.decode().split()
        assert kind=='blob' and mode in ('100644','100755')
        name=raw.decode('utf-8')
        assert name not in rows
        rows[name]=(mode,h)
    return rows


def changes():
    steps=history.transitions(git(ROOT,*history.RAW[:-1],RAW+'..'+LAST))
    assert [rev for rev,_ in steps]==git(ROOT,'rev-list','--reverse',RAW+'..'+LAST).decode().splitlines()
    assert len(steps)==9 and steps[-1][0]==LAST
    assert sum(len(c) for _,c in steps)==55
    assert all(mode=='100644' and new!=ZERO for _,c in steps for _,_,_,mode,new in c)
    return steps


def project(work,out):
    existing=base(work)
    repo=out/'writer.git'
    git(out,'init','-q','--bare','--initial-branch=trial',repo.name)
    borrow(repo,existing)
    old=read(work/'replacements.json')
    omissions=read(work/'omissions.json')
    blocked=set(old)|set(omissions['paths'])
    assert len(blocked)==read(PIN)['graph']['excluded_ids']
    steps=changes()
    added,stats=trial.delta(out,steps,{},blocked)
    assert stats['field_files']==0 and not stats['members']
    patched={h:trial.identify('blob',f.read_bytes()) for h,f in added.items()}
    assert not (set(patched.values()) & blocked)
    trial.store_files(repo,'blob',{patched[h]:f for h,f in added.items()})
    raw={h:buf for h,kind,buf in trial.raw_items(ROOT,[c for c,_ in steps]) if kind=='commit'}
    active=files(existing,BASE)
    assert len(active)==read(PIN)['graph']['candidate_files']
    masks=history.variants(history.scan.local_paths(history.source.profile()))
    prior,prev=RAW,BASE
    all_steps=[]
    git(repo,'read-tree',BASE)
    for rev,rows in steps:
        entries=[]
        for name,mode_before,old_id,mode,oid in rows:
            assert not history.matches(name.encode('utf8'),masks)
            assert name.split('/')[0] in {'README.md','HANDOFF.md','docs','research','tests'}
            if old_id==ZERO:
                assert name not in active and mode_before=='000000'
            else:
                expected=old[old_id]['oid'] if old_id in old else patched.get(old_id,old_id)
                assert active[name]==(mode_before,expected),(rev,name)
            active[name]=(mode,patched[oid])
            entries.append((mode+' '+patched[oid]+'\t'+name+'\0').encode())
        git(repo,'update-index','-z','--index-info',data=b''.join(entries))
        tree=git(repo,'write-tree').decode().strip()
        head,description=raw[rev].split(b'\n\n',1)
        original,parent,author,committer=head.split(b'\n')
        assert original.startswith(b'tree ') and parent==b'parent '+prior.encode()
        assert author.startswith(b'author ') and committer.startswith(b'committer ')
        assert not history.matches(raw[rev],masks)
        value=b'\n'.join([b'tree '+tree.encode(),b'parent '+prev.encode(),author,committer,b'',description])
        new=git(repo,'hash-object','-w','-t','commit','--stdin',data=value).decode().strip()
        assert new==trial.identify('commit',value) and new!=rev
        assert git(repo,'cat-file','commit',new)==value
        all_steps.append([rev,new])
        prior,prev=rev,new
    git(repo,'update-ref',REF,prev,ZERO)
    assert files(repo,prev)==active
    artifact=out/'lessons.bundle'
    git(repo,'-c','pack.threads=2','bundle','create',str(artifact),BASE+'..'+REF)
    write(out/'changes.json',dict(stats=stats,mapping=all_steps,keys=patched,
                                   bundle=digest(artifact),size=artifact.stat().st_size))
    print(prev,stats,artifact.stat().st_size,flush=True)


def receive(work,out):
    existing=base(work)
    artifact=out/'lessons.bundle'
    summary=read(out/'changes.json')
    assert digest(artifact)==summary['bundle']
    tip=summary['mapping'][-1][1]
    receiver=out/'receiver.git'
    git(out,'init','-q','--bare','--initial-branch=trial',receiver.name)
    assert not git(receiver,'for-each-ref') and not git(receiver,'remote')
    header=artifact.read_bytes().split(b'\n\n',1)[0].splitlines()
    assert sum(row.startswith(b'-') for row in header)==1
    assert any(row.startswith(b'-'+BASE.encode()+b' ') for row in header)
    try:
        git(receiver,'bundle','verify',str(artifact))
    except RuntimeError as exc:
        assert exc.args[0][0]=='bundle' and exc.args[0][1]!=0
    else:
        raise AssertionError('empty receiver unexpectedly accepted the bundle')
    borrow(receiver,existing)
    git(receiver,'bundle','verify',str(artifact))
    refs=git(receiver,'bundle','list-heads',str(artifact))
    assert refs.decode().splitlines()==[tip+' '+REF]
    assert git(receiver,'bundle','unbundle',str(artifact))==refs
    git(receiver,'update-ref',REF,tip,ZERO)
    assert not git(receiver,'remote')
    print('received',tip,flush=True)

def start(work):
    base(work)
    out=Path(mkdtemp(prefix='increment-',dir=work.parent))
    print(out.name,flush=True)
    project(work,out)
    receive(work,out)


ship=import_module('history-projection-20261226-ship')
prior=import_module('history-projection-20261226-links')


def selection(work,out):
    repo=out/'receiver.git'
    tip=read(out/'changes.json')['mapping'][-1][1]
    assert git(repo,'rev-parse',REF).decode().strip()==tip
    allfiles=files(repo,tip)
    review=read(HERE/'history-projection-20261226-report.json')
    assert review['tip']==BASE and review['projection']==digest(PIN)
    for file in ['reader-paths.json','render-inputs.json']:
        assert digest(work/file) in json.dumps(review['checks'])
    names=set(read(work/'reader-paths.json')) | set(read(work/'render-inputs.json'))
    assert len(names)==7450
    names.update(n for _,rows in changes() for n,*_ in rows)
    assert all(n in names for n in allfiles if n.startswith(('docs/','scripts/','tests/','.github/','publishing/')))
    assert not any(n.startswith(('.references/','.git/','node_modules/')) for n in names)
    return {n:allfiles[n][1] for n in sorted(names)}


def extract(work,out):
    import shutil
    root=out/'reader'
    selected=selection(work,out)
    assert shutil.disk_usage(out).free>4_500_000_000 and not root.exists()
    root.mkdir()
    groups={}
    for name,h in selected.items():
        path=root/name
        assert path.resolve()==path and path.is_relative_to(root)
        groups.setdefault(h,[]).append(path)
    count=size=0
    for h,kind,raw in prior.groups(out/'receiver.git',set(groups)):
        assert kind=='blob' and trial.identify('blob',raw)==h
        for path in groups[h]:
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open('xb') as f:
                f.write(raw)
            count+=1
            size+=len(raw)
    assert count==len(selected)
    write(out/'inputs.json',selected)
    print(count,len(groups),size,flush=True)


def exercise(work,out):
    import subprocess
    root=ship.directory(out)
    selected=selection(work,out)
    assert read(out/'inputs.json')==selected
    for name,h in selected.items():
        assert trial.identify('blob',(root/name).read_bytes())==h,name
    for lab in ('144','145'):
        test=[sys.executable,'-IB','-X','utf8','research/verify-records/check.py','lab',lab]
        r=subprocess.run(test+['--json'],cwd=root,env=ship.fresh_env(),capture_output=True)
        assert r.returncode==3 and json.loads(r.stdout)['status']=='revised'
        accepted=subprocess.check_output(test+['--json','--accept-revision'],cwd=root,env=ship.fresh_env())
        assert accepted==r.stdout
        write(out/('lab-'+lab+'.json'),json.loads(accepted))
    ship.isolated_tests(out)
    print('tests finished',flush=True)
    ship.build(out)
    print('build finished',flush=True)


def audit(work,out):
    """Compare every delivered transition with the original history and the permitted substitutions."""
    existing=base(work)
    repo=out/'receiver.git'
    summary=read(out/'changes.json')
    assert summary['bundle']==digest(out/'lessons.bundle')
    assert summary['stats']['field_files']==0 and not read(out/'delta-fields.json')
    assert (repo/'objects/info/alternates').read_text('utf8').splitlines()==[(existing/'objects').as_posix()]
    assert git(repo,'remote')==b'' and git(existing,'remote')==b''
    paired=summary['mapping']
    tip=paired[-1][1]
    assert git(repo,'rev-parse',REF).decode().strip()==tip
    assert git(repo,'rev-list','--count',tip).strip()==b'1761'
    old=read(work/'replacements.json')
    forbidden=set(old)|set(read(work/'omissions.json')['paths'])
    links={k:v['oid'] for k,v in old.items()}
    masks=history.variants(history.scan.local_paths(history.source.profile()))
    slugs=history.source.profile()
    replacements=trial.tree_trial.trial.prior.masks(Path(slugs))
    steps=changes()
    received=history.transitions(git(repo,*history.RAW[:-1],BASE+'..'+tip))
    assert paired==[[r,a] for (r,_),(a,_) in zip(steps,received,strict=True)]
    raw={h:b for h,k,b in trial.raw_items(ROOT,[r for r,_ in steps]) if k=='commit'}
    originals={h:b for h,k,b in trial.raw_items(ROOT,sorted(summary['keys'])) if k=='blob'}
    copies={h:b for h,k,b in trial.raw_items(repo,sorted(set(summary['keys'].values()))) if k=='blob'}
    assert len(raw)==9 and len(originals)==55
    prior_id,before=RAW,BASE
    counts=Counter()
    for (r,changeset),(alt,real) in zip(steps,received,strict=True):
        restored=git(repo,'cat-file','commit',alt)
        assert restored.split(b'\n',2)[1]==b'parent '+before.encode()
        assert raw[r].split(b'\n',2)[1]==b'parent '+prior_id.encode()
        assert restored.split(b'\n',2)[2]==raw[r].split(b'\n',2)[2]
        assert not history.matches(restored,masks)
        for row,actual in zip(changeset,real,strict=True):
            name,old_mode,previous,mode,key=row
            new_id=summary['keys'][key]
            assert actual==(name,old_mode,links.get(previous,previous),mode,new_id)
            assert new_id not in forbidden and key not in forbidden
            raw_body=originals[key]
            if new_id!=key:
                assert name=='HANDOFF.md'
                n=trial.tree_trial.trial.prior.compare(raw_body,copies[new_id],replacements,{})
                assert n>0
                links[key]=new_id
                counts['local_paths']+=n
                counts['masked']+=1
            else:
                assert raw_body==copies[new_id]
                counts['retained']+=1
            assert not history.matches(copies[new_id],masks)
        prior_id,before=r,alt
    assert counts['local_paths']==summary['stats']['mentions'] and counts['masked']==4
    all_new=git(repo,'rev-list','--objects','--no-object-names',BASE+'..'+tip).decode().splitlines()
    assert not forbidden.intersection(all_new)
    assert set(copies)<=set(all_new)
    before_tree=files(ROOT,LAST)
    after=files(repo,tip)
    missing=set(read(HERE/'sample-boundary-20261226-audio.json')['direct'])
    assert set(before_tree)-missing==after.keys() and len(missing)==8
    for name,(mode,h) in after.items():
        rawmode,key=before_tree[name]
        assert mode==rawmode and h==links.get(key,key),name
    names=[n for n in after if before_tree[n]!=after[n]]
    assert len(names)==1333
    for label in ['docs','scripts','tests','labs','.github','publishing','package-lock.json','package.json','preview.config.mjs']:
        assert git(ROOT,'rev-parse',LAST+':'+label)==git(ROOT,'rev-parse','5413a61bc:'+label)
    checked=dict(before=RAW,base=BASE,current=LAST,tip=tip,original_files=len(before_tree),
                 new_files=len(after),distinct_changes=len({n for _,c in steps for n,*_ in c}),
                 modified=len(names),omitted=len(missing),new_objects=len(all_new),changes=dict(counts),
                 inspected=summary['stats'],bundle=summary['bundle'],bytes=summary['size'],commits=len(steps),
                 history=1761,transitions=trial.summary(a+' '+b for a,b in paired),uses_base=True)
    write(out/'observed.json',checked)
    print(checked,flush=True)


def compare_site(work,out,baseline):
    import re
    import subprocess
    animal=import_module('animal-prefixes-20261226')
    old,proof=animal.prior.stage(baseline)
    assert proof==read(HERE/'animal-prefixes-20261226.json')['stage']
    actual=out/'render-final'
    stage,=actual.glob('pages-*')
    original,after=old/'pages',stage/'pages'
    a,b=read(old/'manifest.json'),read(stage/'manifest.json')
    assert a['tag']==b['tag']=='first-edition-rehearsal' and not (a['uploaded'] or b['uploaded'])
    assert a['release']==b['release'] and a['releaseBytes']==b['releaseBytes'] and len(b['release'])==29
    earlier={i['path']:i for i in a['historicalOnly']}
    assert len(earlier)==len(b['historicalOnly'])==20
    changes=[]
    for item in b['historicalOnly']:
        original_row=earlier[item['path']]
        assert not (after/item['path']).exists()
        if original_row!=item:
            assert item['previousSha256']==original_row['sha256']
            changes.append(item['path'])
    assert len(changes)==4
    send={x['path']:x for x in b['release']}
    sums='labs/archive-checksums.txt'
    assert (original/sums).read_bytes()==(after/sums).read_bytes()
    checked=set()
    for row in (after/sums).read_text('utf8').splitlines():
        h,name=row.split('  ',1)
        assert name not in checked
        checked.add(name)
        for folder in (old,stage):
            path=folder/'pages'/name
            if name in send:
                assert not path.exists() and h==send[name]['sha256']
                path=folder/'release'/send[name]['name']
            assert digest(path)==h
    assert len(checked)==198 and send.keys()<=checked
    assert [p.name for p in (after/'labs/audio-frame-ledger').iterdir()]==['audio-frame-ledger.zip']
    assert not any((after/f).exists() for f in ['labs/audio-frame-ledger/speech-main.wav',
                                               'labs/audio-frame-ledger/speech-correction.wav'])
    def pages(folder):
        return {n.relative_to(folder).as_posix() for n in (folder/'zh-cn').rglob('*.html')}
    paths=pages(after)
    assert len(paths)==556 and paths==pages(original)
    differs=sorted(n for n in paths if animal.prior.main_body(original/n)!=animal.prior.main_body(after/n))
    prior_links=read(work/'checked-links.json')
    assert prior_links==read(PIN)['links'] and digest(work/'reader-versions.json')==prior_links['version_table']
    # Compare all scoped attributes in order and bind the flow-matching source to the two actual records.
    scope=re.compile(rb'(?<= )data-v-[0-9a-f]{8}(?=[ />])')
    pairs={}
    replacements=0
    note='labs/111-flow-matching/results/reader-interface-v1/report.json'
    primary=digest(ROOT/note)
    copy=digest(out/'reader'/note)
    item=read(work/'reader-versions.json')['items'][primary]
    assert primary!=copy and item['copy']==copy and note in item['files']
    for name in sorted(paths):
        before=animal.prior.main_body(original/name)
        now=animal.prior.main_body(after/name)
        for x,y in zip(scope.findall(before),scope.findall(now),strict=True):
            assert pairs.setdefault(x,y)==y
        expected=scope.sub(lambda m:pairs[m.group()],before)
        if name=='zh-cn/course/16-multimodal/flow-matching.html':
            replacements=expected.count(primary.encode())
            expected=expected.replace(primary.encode(),copy.encode())
        assert expected==now,name
        assert b'katex-error' not in now,name
    assert len(set(pairs.values()))==len(pairs) and replacements==6
    def css(folder):
        [path]=(folder/'assets').rglob('*.css')
        return re.sub(rb'data-v-[a-f0-9]{8}',b'ID',path.read_bytes())
    assert css(original)==css(after)
    assert animal.walk_site(after)==read(HERE/'animal-prefixes-20261226.json')['navigation']
    result=read(actual/'result.json')
    assert result['code']==0
    version=read(out/'observed.json')['tip']
    record=dict(source=version,manifest=digest(stage/'manifest.json'),uploaded=False,
                sample=digest(out/'inputs.json'),log=digest(actual/'build.log'),**result)
    write(actual/'build.json',record)
    for command in (['compare-rehearsal-search.mjs',baseline,actual,baseline/'rehearsal-search.json'],
                    ['catalog-title-check-20261215.mjs',actual]):
        subprocess.run(['node',HERE/command[0],*command[1:]],cwd=ROOT,env=ship.fresh_env(),check=True)
    search=read(actual/'rehearsal-search.json')
    titles=read(actual/'catalog-title-check.json')
    assert search['before']==read(baseline/'rehearsal-search.json')['current']
    assert search['current']['manifest']==titles['manifest']==record['manifest']
    assert search['current']['commit']==titles['commit']==version
    assert sum(v['first'] for v in titles['totals'].values())==556
    assert search['queries']==758 and search['targets']==92 and len(search['carried'])==36
    assert search['current']['documents']==search['before']['documents']==9564
    assert not any(search[k] for k in ('changedTargets','unrouted','deltas'))
    result=dict(manifest=record['manifest'],before=proof['manifest'],source=version,files=b['files'],bytes=b['bytes'],
                release=len(send),local=len(checked)-len(send),historical_changes=changes,pages=len(paths),
                raw_main_differences=len(differs),css_scopes=len(pairs),changed_scopes=sum(x!=y for x,y in pairs.items()),
                report_references=replacements,unexplained=0,navigation=animal.walk_site(after),
                search=digest(actual/'rehearsal-search.json'),catalog=digest(actual/'catalog-title-check.json'),
                document_count=9564,queries=758,carried=36,targets=92,titles=titles['totals'])
    assert result['release']==29 and result['local']==169
    write(out/'verified-site.json',result)
    print(len(paths),len(differs),len(changes),len(checked),flush=True)


def screens(out,cli):
    """Drive the actual production site and compare its observations to the reviewed exercise."""
    lesson=import_module('animal-prefixes-20261226')
    http=lesson.prior.http
    actual=out/'render-final'
    stage,=actual.glob('pages-*')
    audit=read(out/'verified-site.json')
    assert audit['manifest']==digest(stage/'manifest.json')
    base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/'
    before=read(HERE/'animal-prefixes-20261226.json')
    old=before['ui']
    first,second=lesson.ROUTES
    cfg=dict(base=base,out=actual.as_posix(),rows=read(out/'reader'/lesson.DATA.relative_to(ROOT)),
             first=first,firstQuery=old['queries'][0],second=second,secondQuery=old['queries'][1])
    checks={}
    for suffix,values in [('',cfg),('-layout',dict(url=f'http://127.0.0.1:{http.PORT}'+second))]:
        name=lesson.SELF.stem+suffix+'.js'
        src=HERE/name
        assert digest(src)==digest(out/'reader'/src.relative_to(ROOT))
        driver=actual/name
        driver.write_text(src.read_text('utf8').replace('__CONFIG__',json.dumps(values)),'utf8')
        with http.serve(actual,stage/'pages'):
            run=http.cli_run.exercise(str(cli),driver)
        assert not run['errors']
        if not suffix:
            assert len(run['visits'])==2
            identical=0
            for a,b in zip(run['visits'],old['visits'],strict=True):
                assert a['environment']==b['environment'] and a['width']==b['width'] and a['dark']==b['dark']
                for view,saved in zip(a['quiz'],b['quiz'],strict=True):
                    assert view=={k:v for k,v in saved.items() if k!='sha256'}
                    assert len(view['states'])==11
                    view['sha256']=digest(actual/view['shot'])
                    identical+=int(view['sha256']==saved['sha256'])
            checks.update(views=2,exercises=4,states=44,same_png=identical)
        else:
            rows=run['screens']
            assert len(rows)==60 and {(a,b,c) for a,b,c,*_ in rows}=={
               (size,width,mode) for size in (17,22) for width in (320,360,390,480,760,768,960,1024,1280,1440)
               for mode in range(3)}
            for _,width,mode,lines,tokens,excess,page in rows:
                assert lines==[1,1,1,1] and excess==page==0
                if width<=760:
                    assert tokens==([[4],[4]] if mode==0 else [[4,3],[4,3]])
            checks.update(layout_cases=len(rows),wrapped=0,overflow=0)
        result=actual/(name+'.json')
        write(result,run)
        checks[name]=dict(script=digest(src),run=digest(result))
    write(out/'screens.json',checks)
    print(checks,flush=True)


def delivery(work,out,linter):
    import os
    import shutil
    import subprocess
    from tempfile import TemporaryDirectory
    assert digest(linter)==ship.LINTER_SHA
    selected=selection(work,out)
    assert read(out/'inputs.json')==selected
    report=read(out/'observed.json')
    repo=out/'receiver.git'
    tip=report['tip']
    assert git(repo,'rev-parse',REF).decode().strip()==tip
    inputs=read(out/'inputs.json')
    env={k:v for k,v in ship.fresh_env().items() if not k.upper().startswith('GIT_')
         and k.upper() not in {'HTTP_PROXY','HTTPS_PROXY','ALL_PROXY'}}
    env.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull,GIT_ALLOW_PROTOCOL='file',
               GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',NO_PROXY='localhost,127.0.0.1',
               GIT_CONFIG_COUNT='1',GIT_CONFIG_KEY_0='core.longpaths',GIT_CONFIG_VALUE_0='true')
    package=out/'package'
    transport=out/'transport.json'
    render=out/'render-final'
    stage,=render.glob('pages-*')
    assert read(render/'result.json')['code']==0
    assert read(stage/'manifest.json')['uploaded'] is False
    def invoke(root,*args):
        subprocess.run([sys.executable,'-B','-X','utf8',*args],env=env,cwd=root,stdout=subprocess.DEVNULL,check=True)
    if not transport.exists():
        assert shutil.disk_usage(out).free>2_900_000_000
        staging=ROOT/'.references'
        assert staging.is_dir() and staging.resolve()==staging
        assert shutil.disk_usage(staging).free>2_000_000_000
        # This checkout is disposable. It reads only the receiver and its audited base.
        with TemporaryDirectory(dir=out,prefix='source-') as scratch:
            root=Path(scratch).resolve()
            assert root.parent==out and not list(root.iterdir())
            ship.git(root,'init','-q','--initial-branch=trial')
            alt=root/'.git/objects/info/alternates'
            with alt.open('xb') as f:
                f.write(((repo/'objects').as_posix()+'\n').encode())
            assert not ship.git(root,'remote')
            ship.git(root,'update-ref',REF,tip,ZERO)
            assert ship.git(root,'rev-parse','HEAD').decode().strip()==tip
            groups=['docs','tests','scripts','publishing','.github','licenses']
            rules=['/'+group+'/' for group in groups]
            for name in selected:
                if name.split('/')[0] in groups:
                    continue
                assert '\n' not in name and '\\' not in name
                rules.append('/'+''.join(('\\' if ch in '*?[]' else '')+ch for ch in name))
            payload=('\n'.join(rules)+'\n').encode()
            ship.git(root,'sparse-checkout','set','--no-cone','--stdin',data=payload)
            ship.git(root,'read-tree','-m','-u','HEAD')
            statuses=ship.git(root,'ls-files','-t','-z').decode().split('\0')[:-1]
            assert len(statuses)==report['new_files'] and {l[:2] for l in statuses}=={'H ','S '}
            actual={l[2:] for l in statuses if l.startswith('H ')}
            assert actual==selected.keys(),(len(actual),sorted(actual^selected.keys())[:5])
            assert not ship.git(root,'diff','--name-only',tip)
            assert not ship.git(root,'ls-files','--others','--exclude-standard')
            for name in sorted(actual):
                assert trial.identify('blob',(root/name).read_bytes())==selected[name]
            print('Rechecked inputs',len(actual),flush=True)
            if not package.exists():
                invoke(root,'publishing/prepare.py',stage,'--source',tip,'--out',package)
            write(out/'source.json',dict(head=tip,selected=digest(out/'inputs.json'),
                  checked=len(actual),outside=len(statuses)-len(actual),paths=trial.summary(actual)))
            # Both programs independently inspect the Git commit. Keep the verified checkout until both exit.
            with TemporaryDirectory(dir=staging,prefix='local-replay-') as spare:
                assert Path(spare).resolve().parent==staging
                invoke(root,'publishing/check_local.py',stage,package,linter,'--scratch',spare,'--report',transport)
    checked=read(out/'source.json')
    assert checked['head']==tip and checked['selected']==digest(out/'inputs.json')
    receipt=read(package/'receipt.json')
    assert receipt['commit']==tip and receipt['rehearsal'] and not receipt['uploaded']
    assert receipt['manifest_sha256']==digest(stage/'manifest.json')
    assert digest(package/receipt['package'])==receipt['gzip_sha256']
    result=read(transport)
    assert result['prepared']==receipt and result['read_back']==receipt['tree_deployed']
    assert result['tests']==19 and result['local_http_responses']==30 and not result['uploaded']
    print('Local transfer',result['transferred'],result['read_back'],flush=True)


def values(data):
    if isinstance(data,dict):
        yield data
        for v in data.values():
            yield from values(v)
    elif isinstance(data,list):
        for v in data:
            yield from values(v)


def lab_records(work,out):
    """Resolve the remaining indexed laboratory records without relying on equal filename suffixes."""
    from importlib.util import module_from_spec,spec_from_file_location
    from pathlib import PurePosixPath
    spec=spec_from_file_location('lab_provenance',out/'reader/research/verify-records/check.py')
    helper=module_from_spec(spec)
    assert trial.identify('blob',Path(spec.origin).read_bytes())==read(out/'inputs.json')['research/verify-records/check.py']
    spec.loader.exec_module(helper)
    index=helper.load_index()
    source=read(PIN)
    assert source['links']['references']==digest(work/'citation-map.json')
    assert source['links']['version_table']==digest(work/'reader-versions.json')
    edges=read(work/'citation-map.json')
    table=read(work/'reader-versions.json')['items']
    copy_to_old={v['copy']:key for key,v in table.items() if v['copy']}
    repo=out/'receiver.git'
    current=files(repo,REF)
    previous=files(work/'candidate.git',BASE)
    assert {n:v for n,v in current.items() if n.startswith('labs/')}=={
        n:v for n,v in previous.items() if n.startswith('labs/')}
    pairs=[(name,k,h) for name,(_,oid) in current.items()
           if name.startswith('labs/') and not name.startswith('labs/94-')
           for k,group in edges.items() for h in group.get(oid,[])]
    assert Counter(t for n,t,h in pairs)==dict(original=20,copy=1,omitted=22)
    needed={current[n][1] for n,t,h in pairs}
    data={oid:raw for oid,kind,raw in prior.groups(repo,needed) if kind=='blob'}
    counts=Counter()
    results=[]
    for n,kind,h in sorted(pairs):
        raw=data[current[n][1]]
        assert h.encode() in raw
        item=dict(record=n,version=kind)
        if kind=='omitted':
            assert n.startswith(('labs/114-','labs/123-')) and table[h]['copy'] is None
            paths=table[h]['files']
            assert len(paths)==4 and all(p not in current and p.endswith('.wav') for p in paths)
            for name in paths:
                assert helper.check_file(index,out/'reader',name,h)['status']=='omitted'
            if '/state-diagnostics-' in n:
                use='diagnostic'
            elif '/material-b-v1/' in n:
                use='preparation'
            elif n.endswith('catalog.json'):
                use='import'
            else:
                assert '/distribution-' in n or '/web-first-' in n
                use='saved_response'
            item.update(use=use,sample='B5' if any(p.endswith('/speech-main.wav') for p in paths) else 'B6')
        else:
            original=copy_to_old[h] if kind=='copy' else h
            destinations=table[original]['files']
            matches=[r for r in values(json.loads(raw)) if r.get('sha256')==h or r.get('results_sha256')==h]
            assert matches,n
            targets=set()
            for r in matches:
                if 'results_sha256' in r:
                    assert n.endswith('138-prefix-requests/model-check-v1/provenance.json')
                    path='results.json'
                else:
                    path=r.get('path') or r.get('report')
                assert isinstance(path,str) and '..' not in path.split('/')
                alternatives={path,(PurePosixPath(n).parent/path).as_posix()}
                [target]=alternatives.intersection(destinations)
                targets.add(target)
                file=(out/'reader' if kind=='copy' else ROOT)/target
                if 'bytes' in r:
                    assert r['bytes']==file.stat().st_size
                assert digest(file)==h
            [name]=targets
            assert helper.check_file(index,ROOT,name,original)['status']=='original'
            result=helper.check_file(index,out/'reader',name,original)
            assert result['status']=='revised' and result['actual']==table[original]['copy']
            assert trial.identify('blob',(out/'reader'/name).read_bytes())==current[name][1]
            use='current_index' if kind=='copy' else 'original_run'
            item.update(use=use,fields=len(matches),target=name)
        counts[use]+=1
        results.append(item)
    assert len({r['record'] for r in results})==28
    linked=[r for r in results if r.get('target','').endswith('/a-solvers-sd3-v1.json')]
    assert Counter(r['use'] for r in linked)==dict(original_run=2,current_index=1)
    assert sum(r['fields'] for r in linked)==5
    body=dict(pairs=len(pairs),records=28,counts=dict(counts),items=results,
              files=len({row['target'] for row in results if 'target' in row}),
              fields=sum(row.get('fields',0) for row in results))
    write(out/'lab-records.json',body)
    print(counts,body['files'],body['fields'],flush=True)



def library(out,cli):
    lesson=import_module('animal-prefixes-20261226')
    http=lesson.prior.http
    actual=out/'render-final'
    stage,=actual.glob('pages-*')
    page=read(out/'verified-site.json')
    assert page['manifest']==digest(stage/'manifest.json')
    js=SELF.with_suffix('.js')
    cfg=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',
             pages=[url.split('#')[0] for url in lesson.ROUTES])
    driver=out/'library.js'
    driver.write_text(js.read_text('utf8').replace('__CONFIG__',json.dumps(cfg)),'utf8')
    with http.serve(out,stage/'pages'):
        data=http.cli_run.exercise(str(cli),driver)
    assert not data['errors'] and len(data['runs'])==2
    for row,url in zip(data['runs'],cfg['pages'],strict=True):
        assert row['path']==url and row['removed'] and row['recentRetained']
        assert row['offset']>0 and abs(row['offset']-row['restored'])<=1
    data.update(manifest=page['manifest'],program=digest(js))
    write(out/'library.json',data)
    print(data['runs'])


def finish(work,out):
    import re
    import os
    audit(work,out)
    report=read(out/'observed.json')
    selected=selection(work,out)
    assert read(out/'inputs.json')==selected
    lab_records(work,out)
    root=ship.directory(out)
    remaining=set(selected)
    total=0
    for path,dirs,names in os.walk(root,followlinks=False):
        if Path(path)==root:
            dirs.remove('node_modules')
        for d in dirs:
            assert (Path(path)/d).resolve()==(Path(path)/d)
        for filename in names:
            file=Path(path)/filename
            name=file.relative_to(root).as_posix()
            assert name in remaining and file.resolve()==file
            remaining.remove(name)
            data=file.read_bytes()
            assert trial.identify('blob',data)==selected[name],name
            total+=len(data)
    assert not remaining
    tests=out/'candidate.log'
    log=tests.read_text('utf8')
    actual={k:int(v) for k,v in re.findall(r'^# (tests|pass|fail|cancelled|skipped|todo) (\d+)$',log,re.M)}
    assert actual=={'tests':724,'pass':724,'fail':0,'cancelled':0,'skipped':0,'todo':0}
    assert 'the quiz hides the label' in log
    assert re.search(r'Ran 19 tests in [\d.]+s\s+OK$',(out/'publish.log').read_text('utf8').strip())
    for lab in ['144','145']:
        assert read(out/('lab-'+lab+'.json'))['status']=='revised'
    latest=out/'render-final'
    stage,=latest.glob('pages-*')
    site=read(out/'verified-site.json')
    assert site['source']==report['tip'] and digest(stage/'manifest.json')==site['manifest']
    assert digest(latest/'rehearsal-search.json')==site['search'] and digest(latest/'catalog-title-check.json')==site['catalog']
    journal=read(out/'library.json')
    assert journal['program']==digest(SELF.with_suffix('.js')) and journal['manifest']==site['manifest']
    assert not journal['errors'] and len(journal['runs'])==2
    ui=read(out/'screens.json')
    for name,entry in ui.items():
        if name.endswith('.js'):
            assert digest(HERE/name)==entry['script']
            assert digest(latest/(name+'.json'))==entry['run']
    for visit in read(latest/'animal-prefixes-20261226.js.json')['visits']:
        for view in visit['quiz']:
            assert digest(latest/view['shot'])==view['sha256']
    checkout=read(out/'source.json')
    assert checkout['head']==report['tip'] and checkout['selected']==digest(out/'inputs.json')
    transfer=read(out/'transport.json')
    package=read(out/'package/receipt.json')
    assert package['commit']==report['tip'] and package['manifest_sha256']==site['manifest']
    assert package['rehearsal'] and not any(row['uploaded'] for row in (
        package,transfer,read(stage/'manifest.json'),read(latest/'build.json')))
    assert transfer['prepared']==package and transfer['read_back']==package['tree_deployed']
    assert transfer['tests']==19 and transfer['local_http_responses']==30
    assert digest(out/'package'/package['package'])==package['gzip_sha256']
    used=['observed.json','changes.json','inputs.json','source.json','candidate.log','publish.log',
          'lab-144.json','lab-145.json','lab-records.json','verified-site.json','screens.json',
          'render-final/result.json','render-final/build.log','transport.json','package/receipt.json']
    scripts=[SELF,Path(trial.__file__),Path(ship.__file__),Path(prior.__file__),
             HERE/'animal-prefixes-20261226.py',HERE/'compare-rehearsal-search.mjs',HERE/'catalog-title-check-20261215.mjs']
    result=dict(scripts={s.name:digest(s) for s in scripts},previous=digest(PIN),history=report,
                receipts={f:digest(out/f) for f in used},sample=dict(files=len(selected),bytes=total),
                record_examples=read(out/'lab-records.json'),node=actual,publishing=19,checkout=checkout,
                site=site,build=read(latest/'result.json'),browser=ui,library=journal,
                loopback={k:transfer[k] for k in ('tests','local_http_responses','transferred','read_back')},
                submitted=False,uploaded=False)
    write(SELF.with_suffix('.json'),result)
    print(result['sample'],result['loopback'])


if __name__=='__main__':
    if not __debug__ or len(sys.argv)<3:
        raise SystemExit('start WORK or extract|audit|lab_records|exercise|compare_site|screens|library|delivery|finish WORK OUT [input]')
    task=sys.argv[1]
    args=[Path(f).resolve(strict=True) for f in sys.argv[2:]]
    if task=='start':
        start(*args)
    else:
        assert args[1].parent==args[0].parent and args[1].name.startswith('increment-')
        if task in ('screens','library'):
            {'screens':screens,'library':library}[task](*args[1:])
        else:
            tasks=(extract,audit,lab_records,exercise,compare_site,delivery,finish)
            {fn.__name__:fn for fn in tasks}[task](*args)
