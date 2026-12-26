"""Test the exported website and reader materials without a private checkout or upstream cache."""
import os
from pathlib import Path
from collections import Counter
import json
import re
import subprocess
import sys
from importlib import import_module

from part17_reader_zip import ROOT, HERE, digest, read, write

trial=import_module('history-projection-20261226')
prior=import_module('source-reader-replay-20261215')
linked=prior.linked
SELF=Path(__file__).resolve()


def suite(log):
    text=log.read_text('utf8')
    metrics={k:int(v) for k,v in re.findall(r'^# (tests|pass|fail|cancelled|skipped|todo) (\d+)$',text,re.M)}
    assert metrics==dict(tests=720,**{'pass':720},fail=0,cancelled=0,skipped=0,todo=0),metrics
    assert 'original historical ZIPs still direct readers' in text
    return dict(metrics=metrics,log=digest(log))


def selection(work,target,tree):
    trace={name for f in (work/'test-inputs').glob('*.json') for name in read(f)}
    assert trace
    original=trial.tip_tree(ROOT,trial.PIN)
    modified={p for p in tree if tree[p]!=original[p]}
    assert len(modified)==1333 and len(original)-len(tree)==8
    files={p for p in tree if '/' not in p or p.startswith(('docs/','scripts/','tests/','publishing/',
               'licenses/','.github/','labs/184-audio-frame-ledger/','research/first-edition-review/part16-lab114-speech/'))}
    files.update(trace|modified|prior.RECORDS.keys()|{
        linked.INDEX,linked.READER,'research/first-edition-review/part17_reader_zip.py',
        'research/first-edition-review/pages-payload.py','labs/114-multimodal-evidence/check_transcript.py'})
    def doc(name):
        return json.loads(trial.git(target,'cat-file','blob',tree[name][1]))
    files.update(linked.BASE+r['report'] for r in doc(linked.INDEX)['groups'])
    catalog=doc('docs/.vitepress/theme/data/catalog.json')
    assert len(catalog)==556
    for entry in catalog:
        key=entry.get('code')
        if key:
            files.add(key if key in tree else next(p for p in tree if p.startswith(key.rstrip('/')+'/')))
    unknown=files-tree.keys()
    assert not unknown,sorted(unknown)[:8]
    assert not any(p.startswith(('.references/','node_modules/','.git/')) for p in files)
    assert not set(read(HERE/'sample-boundary-20261226-audio.json')['direct'])&files
    return {p:tree[p][1] for p in sorted(files)},len(trace)


def select(work):
    target,pairs=trial.revised(work)
    suite(work/'primary.log')
    tree=trial.tip_tree(target,trial.REF)
    selected,n=selection(work,target,tree)
    root=work/'reader'
    root.mkdir(exist_ok=True)
    by_hash={}
    for name,h in selected.items():
        dest=root/name
        assert dest.resolve()==dest and dest.is_relative_to(root)
        by_hash.setdefault(h,[]).append(dest)
    sizes=trial.inventory(target)
    keys=[]
    amount=0
    written=0
    def export(chunk):
        total=0
        for h,kind,data in trial.raw_items(target,chunk):
            assert kind=='blob'
            for dest in by_hash[h]:
                dest.parent.mkdir(parents=True,exist_ok=True)
                if dest.exists():
                    assert dest.read_bytes()==data
                else:
                    with dest.open('xb') as f:
                        f.write(data)
                total+=len(data)
        return total
    for h in by_hash:
        size=sizes[h][1]
        if keys and (amount+size>48*1024**2 or len(keys)>=1200):
            written+=export(keys)
            keys=[]
            amount=0
        keys.append(h)
        amount+=size
    written+=export(keys)
    write(work/'reader-paths.json',selected)
    record=dict(files=len(selected),bytes=written,traced=n,manifest=digest(work/'reader-paths.json'),
                distinct=len(by_hash),tip=pairs[-1][1])
    write(work/'reader-inputs.json',record)
    print(record,flush=True)


def compare(work,root):
    target,_=trial.revised(work)
    selected,traced=selection(work,target,trial.tip_tree(target,trial.REF))
    record=read(work/'reader-inputs.json')
    assert read(work/'reader-paths.json')==selected and traced==record['traced']
    assert digest(work/'reader-paths.json')==record['manifest']
    found={}
    size=0
    for folder,dirs,names in os.walk(root,followlinks=False):
        if Path(folder)==root:
            dirs[:]=[n for n in dirs if n!='node_modules']
        assert all((Path(folder)/n).resolve().is_relative_to(root) for n in dirs)
        for name in names:
            file=Path(folder)/name
            key=file.relative_to(root).as_posix()
            assert file.resolve()==file and key in selected,key
            blob=file.read_bytes()
            h=trial.identify('blob',blob)
            assert h==selected[key],key
            found[key]=h
            size+=len(blob)
    assert found==selected and size==record['bytes']
    return record


def reader(work):
    root=work/'reader'
    assert not (root/'.git').exists() and not (root/'.references').exists()
    assert (root/'node_modules').resolve()==(ROOT/'node_modules').resolve()
    primary=suite(work/'primary.log')
    own=suite(work/'candidate.log')
    log=(work/'publish.log').read_text('utf8').strip()
    assert re.search(r'Ran 19 tests in [\d.]+s\s+OK$',log)
    plan=read(HERE/'source-reader-replay-20261215.json')['projection']
    flow=prior.run_reader(root,plan)
    cases=[]
    def run(*args):
        return subprocess.check_output([sys.executable,'-I','-S','-B','-X','utf8',*args],cwd=root)
    script='labs/114-multimodal-evidence/check_transcript.py'
    for cli,result in [(('B5','6除以9'),[[23,27]]),(('B6','6改為七'),[]),(('B6','6改為期'),[[3,7]])]:
        data=json.loads(run(script,'--clip',cli[0],'--quote',cli[1]))
        assert data['matches']==result and data['word_timestamps'] is None
        cases.append(dict(clip=cli[0],quote=cli[1],matches=result,words=None))
    channel=json.loads(subprocess.check_output([sys.executable,'-B','-X','utf8','labs/184-audio-frame-ledger/check.py'],
                                              cwd=root,env={k:v for k,v in os.environ.items() if k!='PYTHONPATH'}))
    assert channel==read(HERE/'sample-boundary-20261226-processor.json')['package']['tests']
    lookup=json.loads(subprocess.check_output(['node','--input-type=module','-e',prior.LOOKUP],cwd=root))
    assert lookup==dict(excluded=49,release=29,aliases=4,hashes=247,
                        counts=dict(current=198,original=16,retired=21,member=12))
    inputs=compare(work,root)
    report=dict(primary=primary,isolated=own,publishing=dict(tests=19,hash=digest(work/'publish.log')),
                sample=inputs,flow=flow,quotes=cases,ledger=channel,lookup=lookup)
    write(work/'checked-reader.json',report)
    print('Approved checks',inputs['files'],lookup,flush=True)


def render_inputs(work):
    from fnmatch import fnmatchcase
    repo,_=trial.revised(work)
    tree=trial.tip_tree(repo,trial.REF)
    base=read(work/'reader-paths.json')
    root=work/'reader'
    assert digest(work/'reader-paths.json')==read(work/'reader-inputs.json')['manifest']
    files={}
    patterns=Counter()
    regex=re.compile(r"""['"]((?:\.\./)+(?:labs|research|output|licenses)/[^'"\n ]+)['"]""")
    for name,h in base.items():
        if not name.startswith('docs/') or name.startswith('docs/public/'):
            continue
        path=root/name
        if path.suffix not in ('.js','.mjs','.ts','.mts','.md','.vue','.jsx','.tsx','.cjs'):
            continue
        raw=path.read_bytes()
        assert trial.identify('blob',raw)==h
        for hit in regex.finditer(raw.decode()):
            # Resolve only repository-relative imports. Expand single-directory globs on the frozen Git tree.
            key=(path.parent/hit[1]).resolve().relative_to(root).as_posix()
            if key in base:
                continue
            if hit.string[hit.end():].lstrip().startswith('+'):
                assert any(p.startswith(key) and name in v['by'] for p,v in files.items()),(key,name)
                continue
            if '*' in key:
                matches=[p for p in tree if p.count('/')==key.count('/') and fnmatchcase(p,key)]
                patterns[key]=len(matches)
            else:
                matches=[key] if key in tree else []
            assert matches,(name,key)
            for item in matches:
                assert not item.startswith(('.references/','node_modules/','.git/'))
                if item not in base:
                    files.setdefault(item,dict(oid=tree[item][1],by=[]))['by'].append(name)
    assert 'labs/20-text-tokenization/corpus.json' in files
    assert not set(files)&set(read(HERE/'sample-boundary-20261226-audio.json')['direct'])
    data={h:raw for h,k,raw in trial.raw_items(repo,sorted({x['oid'] for x in files.values()})) if k=='blob'}
    size=0
    for name,item in files.items():
        src=data[item['oid']]
        p=root/name
        assert p.resolve()==p and p.is_relative_to(root)
        p.parent.mkdir(parents=True,exist_ok=True)
        if p.exists():
            assert p.read_bytes()==src
        else:
            with p.open('xb') as f:
                f.write(src)
        size+=len(src)
    write(work/'render-inputs.json',files)
    info=dict(added=len(files),bytes=size,globs=patterns,manifest=digest(work/'render-inputs.json'),
              prefix=Counter(n.split('/')[0] for n in files),refs=sum(len(x['by']) for x in files.values()))
    print(info,flush=True)
    write(work/'render-input-counts.json',info)


def rendered(work,baseline):
    old=import_module('evidence-slots-site-20261215')
    prior_stage,stamp=old.stage(baseline)
    expected=read(HERE/'sample-boundary-20261226.json')['stage']
    assert stamp==expected and not stamp['uploaded']
    new=work/'render-final'
    stage,=new.glob('pages-*')
    stats=read(new/'result.json')
    assert stats['code']==0
    previous,current=prior_stage/'pages',stage/'pages'
    a,b=read(prior_stage/'manifest.json'),read(stage/'manifest.json')
    assert a['tag']==b['tag']=='first-edition-rehearsal' and not a['uploaded'] and not b['uploaded']
    assert a['releaseBytes']==b['releaseBytes'] and a['release']==b['release']
    assert len(b['release'])==29
    assert len(b['historicalOnly'])==len(a['historicalOnly'])==20
    previous_history={x['path']:x for x in a['historicalOnly']}
    swapped=[]
    for record in b['historicalOnly']:
        earlier=previous_history[record['path']]
        if earlier!=record:
            assert earlier['sha256']==record['previousSha256']
            swapped.append(record['path'])
        assert not (current/record['path']).exists()
    assert len(swapped)==4
    counts=Counter()
    for item in b['release']:
        for folder in [prior_stage,stage]:
            file=folder/'release'/item['name']
            assert file.stat().st_size==item['bytes'] and digest(file)==item['sha256']
            assert not (folder/'pages'/item['path']).exists()
        counts['release']+=1
    check='labs/archive-checksums.txt'
    assert (current/check).read_bytes()==(previous/check).read_bytes()
    outside={x['path'] for x in b['release']}
    for line in (current/check).read_text('utf8').splitlines():
        h,name=line.split('  ')
        if name not in outside:
            assert digest(current/name)==h==digest(previous/name)
            counts['inside']+=1
    assert counts['inside']==169
    def names(p):
        return {x.relative_to(p).as_posix() for x in (p/'zh-cn').rglob('*.html')}
    pages=names(current)
    assert len(pages)==556 and pages==names(previous)
    changes=[key for key in sorted(pages) if old.main_body(current/key)!=old.main_body(previous/key)]
    contents=[p.as_posix() for p in (current/'labs/audio-frame-ledger').iterdir()]
    assert len(contents)==1 and contents[0].endswith('/audio-frame-ledger.zip')
    assert not (current/'labs/audio-frame-ledger/speech-main.wav').exists()
    assert not (current/'labs/audio-frame-ledger/speech-correction.wav').exists()
    old_count=read(work/'reader-inputs.json')
    extra=read(work/'render-input-counts.json')
    assert extra['manifest']==digest(work/'render-inputs.json')
    files=read(work/'reader-paths.json')
    assert old_count['manifest']==digest(work/'reader-paths.json')
    files.update({p:v['oid'] for p,v in read(work/'render-inputs.json').items()})
    assert len(files)==old_count['files']+extra['added']
    root=work/'reader'
    n=0
    for name,key in files.items():
        data=(root/name).read_bytes()
        assert trial.identify('blob',data)==key,name
        n+=len(data)
    assert n==old_count['bytes']+extra['bytes']
    failed=work/'render/build.log'
    assert 'Could not resolve "../../../../labs/20-text-tokenization/corpus.json"' in failed.read_text('utf8')
    report=dict(before=stamp['manifest'],manifest=digest(stage/'manifest.json'),log=digest(new/'build.log'),
                previous_failed=digest(failed),render_inputs=extra,total_inputs=len(files),input_bytes=n,
                build=stats,raw_pages=b['files'],bytes=b['bytes'],articles=len(pages),main_changes=changes,
                verified_downloads=counts,historical_changes=sorted(swapped),uploaded=False)
    write(work/'checked-site.json',report)
    print(len(pages),len(changes),changes[:6],counts)


def browse(work,baseline,cli):
    sample=import_module('sample-boundary-20261226')
    new=work/'render-final'
    site,=new.glob('pages-*')
    record=read(work/'checked-site.json')
    assert record['manifest']==digest(site/'manifest.json')
    example=read(HERE/'sample-boundary-20261226.json')
    assert record['before']==example['stage']['manifest']
    item=example['search']['extra'][0]
    js=HERE/'sample-boundary-20261226.js'
    assert digest(js)==example['reader']['program']
    http=sample.prior.http
    assert digest(Path(http.cli_run.__file__))==example['reader']['runner']
    payload=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',out=new.as_posix(),
                 query=item['query'],target=item['top'][0],package=sample.PACKAGE)
    driver=new/'candidate.js'
    driver.write_text(js.read_text('utf8').replace('__CONFIG__',json.dumps(payload)),'utf8')
    with http.serve(new,site/'pages'):
        observations=http.cli_run.exercise(str(cli),driver)
    assert not observations['errors'],observations['errors'][:3]
    assert len(observations['visits'])==2
    for now,old in zip(observations['visits'],example['reader']['visits'],strict=True):
        for key in ('width','dark','download','presets'):
            assert now[key]==old[key]
        assert digest(site/'pages'/sample.PACKAGE)==now['download']
        for view,original in zip(now['layouts'],old['layouts'],strict=True):
            for key in ('size','before','after','page','max','checkedHeight','captureHeight'):
                assert view[key]==original[key],(key,view[key],original[key])
            assert len(view['visible'])==5 and all(s['shown'] for s in view['visible'])
            shot=view['shot']
            assert digest(baseline/shot)==original['sha256']
            view['sha256']=digest(new/shot)
            view['same_png']=view['sha256']==original['sha256']
    observations.update(program=digest(js),manifest=record['manifest'],query=item['query'])
    write(work/'checked-browser.json',observations)
    print('Screenshots',[(r['width'],[s['same_png'] for s in r['layouts']]) for r in observations['visits']])


if __name__=='__main__':
    if not __debug__ or len(sys.argv)<3:
        raise SystemExit('Expected select|reader|render_inputs|rendered|browse WORK [PREVIOUS] [CLI]')
    functions={f.__name__:f for f in (select,reader,render_inputs,rendered,browse)}
    functions[sys.argv[1]](*(Path(n).resolve(strict=True) for n in sys.argv[2:]))
