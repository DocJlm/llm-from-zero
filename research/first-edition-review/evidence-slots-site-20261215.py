"""Bind the production search, browser, catalog and local HTTP transfer to one private revision."""
from importlib import import_module
import json
from pathlib import Path
import re
import sys

from part17_reader_zip import ROOT, HERE, digest, read, write
http = import_module('physical-http-20261214')
main_body = import_module('reader-site-review-20261214').main_body
BEFORE = '28718de98f1017e516f38df528ca530f75942ada'
REV = 'cdc3e1c65dd3ebbee96808da6fe6f78e2c41a975'
URL = 'zh-cn/course/15-applications/retrieval-answer-evaluation'
ZIP = 'labs/application-retrieval/application-retrieval.zip'
LESSON = '92440ede735a6c450228cb924a5ee488a6ae6415'


def stage(path):
    root, = path.glob('pages-*')
    build = read(path/'build.json')
    assert build['code']==0 and not build['uploaded']
    assert build['manifest']==digest(root/'manifest.json')
    assert build['samples']==digest(path/'samples.jsonl') and build['log']==digest(path/'build.log')
    return root, build


def exercise(out, cli):
    current, build = stage(out)
    fixed = build['source']==REV
    assert fixed or build['source']==BEFORE
    search = read(out/'rehearsal-search.json')
    assert search['current']['manifest']==build['manifest']
    questions = search['extra']
    for item in questions:
        if not fixed and item['query']=='只换第三名':
            assert item['hits']==0 and not item['top']
        else:
            assert item['hits']==1 and item['top'][0].startswith('/llm-from-zero/'+URL+'#'),item
    order = [0,2,3,4,1] if fixed else [0,2,1,4]
    targets = [questions[i] for i in order]
    spec = read(current/'manifest.json')
    item, = [r for r in spec['release'] if r['path']==ZIP]
    assert item['sha256']==digest(current/'release'/item['name'])==read(HERE/'evidence-slots-20261215.json')['archive']
    base = f'http://127.0.0.1:{http.PORT}/llm-from-zero/'
    settings = dict(base=base,work=out.as_posix(),targets=targets,zipHref=item['url'],lesson=LESSON)
    js = Path(__file__).with_suffix('.js')
    script = out/'check-slots.js'
    script.write_text(js.read_text('utf8').replace('__CONFIG__',json.dumps(settings)),encoding='utf8')
    with http.serve(out,current/'pages'):
        result = http.cli_run.exercise(str(cli),script)
    assert not result['errors'],result['errors']
    assert [(r['width'],r['dark']) for r in result['runs']]==[(320,True),(1440,False)]
    for row in result['runs']:
        # Run secondary lookups first, then land on the exercise for the keyboard checks.
        assert [q for q,_ in row['positions']]==[t['query'] for t in targets[3:]+targets[:3]]
        assert [(s['size'],s['choice']) for s in row['states']]==[(n,c) for n in (17,22) for c in 'DBD']
        assert len(row['shots'])==(3 if fixed else 2)
        row['shots']={f:digest(out/f) for f in row['shots']}
    data=dict(script=digest(js),runner=digest(Path(http.cli_run.__file__)),commit=build['source'],
              zip=item,targets=targets,result=result)
    write(out/'slots-site.json',data)
    print([(r['width'],r['positions']) for r in result['runs']])

def chunks(folder):
    files = list((folder/'pages/assets').rglob('*.js'))
    large = {}
    for f in files:
        count = f.stat().st_size
        if count <= 500000:
            continue
        key = re.sub(r'\.[\w-]{8}(?=\.(?:lean\.)?js$)', '', f.relative_to(folder/'pages/assets').as_posix())
        assert key not in large
        large[key] = dict(bytes=count,sha256=digest(f))
    label = URL.replace('/','_')+'.md.'
    lesson = [p for p in files if p.name.startswith(label)]
    assert len(lesson)==2
    return dict(total=len(files),large=large,lesson={('lean' if '.lean.' in p.name else 'full'):p.stat().st_size
                                                    for p in lesson})


def compare(prev,current):
    dirs = [folder/'pages' for folder in (prev,current)]
    pages = [{p.relative_to(d).as_posix() for p in (d/'zh-cn').rglob('*.html')} for d in dirs]
    assert len(pages[0])==556 and pages[0]==pages[1]
    diff = [p for p in sorted(pages[0]) if main_body(dirs[0]/p)!=main_body(dirs[1]/p)]
    print('Changed',len(diff),diff[:4],flush=True)
    assert diff == [URL+'.html']
    body = main_body(dirs[1]/diff[0]).decode('utf8')
    assert all(x in body for x in ('先截取还是先去重','找回 2/3','id="filter-order"','Figure.delaxes','id="page-hit"'))
    assert body.count('找回 1/2')==2
    parts = [chunks(f) for f in (prev,current)]
    left,right = (part['large'] for part in parts)
    assert left.keys() == right.keys()
    updates = {k:dict(before=left[k]['bytes'],after=v['bytes']) for k,v in right.items() if left[k]!=v}
    print('Large files',len(right),'modified',updates,flush=True)
    return dict(main_changed=diff,same_main=555,over_500k=len(right),large_changes=updates,
                builds=[dict(total=r['total'],lesson=r['lesson']) for r in parts])

def audit(source, out, before, fixed):
    current, build = stage(out)
    prior, first = stage(before)
    assert build['source']==(REV if fixed else BEFORE)
    assert build['driver']==digest(HERE/'physical-stage-20261214.py')
    assert build['monitor']==digest(HERE/'joined-build-windows.py')
    search = read(out/'rehearsal-search.json')
    assert search['script']==digest(HERE/'compare-rehearsal-search.mjs')
    assert search['current']['manifest']==build['manifest'] and search['current']['commit']==build['source']
    assert search['before']['manifest']==first['manifest'] and search['before']['commit']==first['source']
    original = read(before/'rehearsal-search.json')
    assert search['queries']==758 and search['targets']==92 and len(search['carried'])==18
    assert not search['unrouted'] and not search['changedTargets'] and search['empty']==original['empty']
    for change in search['deltas']:
        for path in change['drop']+change['add']:
            assert path.startswith('/llm-from-zero/'+URL+'#'), path
        if change['first16Changed']:
            assert change['current'][0]==change['prior'][0],change['query']
    assert [v['query'] for v in search['extra']]==[
        '先取五条再筛','H08_group_first_then_cutoff','两组直方图','只换第三名','Figure.delaxes']
    if fixed:
        assert search['extra'][3]['top']==['/llm-from-zero/'+URL+'#third-result']
    else:
        assert search['extra'][3]['hits']==0
    titles=read(out/'catalog-title-check.json')
    assert titles['script']==digest(HERE/'catalog-title-check-20261215.mjs')
    assert titles['catalog']==digest(ROOT/'docs/.vitepress/theme/data/catalog.json')
    assert titles['entry']==search['current']['index'] and titles['commit']==build['source']
    assert titles['manifest']==build['manifest'] and not titles['exceptions']
    assert sum(r['first'] for r in titles['totals'].values())==titles['pages']==556
    comparison=compare(prior,current)
    assert ('id="third-result"' in main_body(current/'pages'/(URL+'.html')).decode('utf8')) == fixed

    browser=read(out/'slots-site.json')
    assert browser['commit']==build['source']
    assert browser['script']==digest(Path(__file__).with_suffix('.js'))
    assert browser['runner']==digest(Path(http.cli_run.__file__))
    assert len(browser['targets'])==(5 if fixed else 4)
    assert browser['targets']==[search['extra'][i] for i in ([0,2,3,4,1] if fixed else [0,2,1,4])]
    assert not browser['result']['errors']
    for visit in browser['result']['runs']:
        assert all(digest(out/k)==h for k,h in visit['shots'].items())
        assert all(s['layout']['excess']<=1 and s['layout']['spill']<=1 for s in visit['states'])

    transfer=read(out/'transport.json')
    pack=read(out/'package/receipt.json')
    spec=read(current/'manifest.json')
    assert pack==transfer['prepared'] and build['source']==pack['commit'] and pack['rehearsal']
    assert build['manifest']==pack['manifest_sha256'] and build['git_objects']==pack['git_objects']
    assert not any(r['uploaded'] for r in (spec,pack,transfer))
    assert digest(out/'package'/pack['package'])==pack['gzip_sha256']
    assert transfer['read_back']==pack['tree_deployed'] and transfer['read_back']['files']==pack['site']['files']
    assert transfer['tests']==19 and transfer['local_http_responses']==30
    assert transfer['transferred']==pack['gzip_bytes']+spec['releaseBytes']
    assert (pack['site']['local'],pack['site']['remote'])==(169,29)
    assert browser['zip'] in spec['release']
    assert len(spec['historicalOnly'])==20
    moved={r['path']:r for r in spec['release']}
    assert len(moved)==29
    seen=set()
    for line in (current/'pages/labs/archive-checksums.txt').read_text('utf8').splitlines():
        h,path=line.split('  ')
        assert path not in seen
        seen.add(path)
        file=current/'pages'/path
        if path in moved:
            assert not file.exists() and h==moved[path]['sha256']
            file=current/'release'/moved[path]['name']
        assert digest(file)==h
    assert len(seen)==198 and moved.keys() <= seen
    log = source.read_text(encoding='utf8')
    tests = {k:int(v) for k,v in re.findall(r'^# (tests|pass|fail|cancelled|skipped|todo) (\d+)$',log,re.M)}
    n = 720 if fixed else 719
    assert tests=={'tests':n,'pass':n,'fail':0,'cancelled':0,'skipped':0,'todo':0}
    return dict(build=build, main=comparison, lookup=titles, search=search, browser=browser,
                tests=tests, archives_checked=len(seen), transport=transfer)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    op=sys.argv[1]
    args=[Path(s).resolve(strict=True) for s in sys.argv[2:]]
    if op=='browser':
        exercise(*args)
    elif op=='compare':
        old,mid,out,initial_log,final_log=args
        first=audit(initial_log,mid,old,False)
        second=audit(final_log,out,old,True)
        assert first['lookup']['results']==second['lookup']['results']
        result=dict(program=digest(Path(__file__)),before=first,after=second)
        write(Path(__file__).with_suffix('.json'),result)
        print(first['search']['extra'][3],second['search']['extra'][3])
    else:
        raise ValueError(op)
