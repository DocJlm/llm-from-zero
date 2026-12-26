"""Check the cross-chapter examples against a staged build, its real search and download links."""
from importlib import import_module
from pathlib import Path
import json
import re
import sys

from part17_reader_zip import HERE, ROOT, digest, read, write

study = import_module('group-records-20261226')
prior = import_module('evidence-slots-site-20261215')
http = prior.http
FIRST = '7a8241c3ea145fe5f6f6f8f1115b5d9faf17f4ef'
REV = 'f8541a4aefd6211a806b55b6ff68cf79f9980845'
PAGES = [study.BEGIN,study.ADVANCED]
IDS = ['group-attempts','allocation-keys']
EXPECTED = ['先取五条再筛','H08_group_first_then_cutoff','两组直方图','只换第三名','Figure.delaxes']


def route(i):
    return '/llm-from-zero/'+PAGES[i][5:-3]+'#'+IDS[i]


def browser(out,cli):
    stage, build = prior.stage(out)
    searches=read(out/'rehearsal-search.json')
    assert build['source']==REV and searches['current']['manifest']==build['manifest']
    inputs=read(HERE/'group-records-20261226.json')
    assert inputs['script']==digest(Path(study.__file__))
    assert all(digest(ROOT/n)==h for n,h in inputs['files'].items())
    examples=[]
    for i,(name,anchor) in enumerate(zip(PAGES,IDS)):
        code=study.blocks(name,anchor)
        assert len(code)==2
        query=searches['extra'][i]
        assert query['top'][0]==route(i),query
        question=['怎样用一个名字查到两次记录','换个顺序，为什么有时能算完'][i]
        checks=[['r001 8','r002 10','只剩第一条'],['240','C-next','恢复起点']][i]
        examples.append(dict(code=code,question=question,checks=checks,id=anchor))
    spec=read(stage/'manifest.json')
    name=study.DOWNLOADS[0]
    move=next((r for r in spec['release'] if r['path']==name),None)
    f=stage/'release'/move['name'] if move else stage/'pages'/name
    assert digest(f)==inputs['downloads'][name]['sha256']
    config=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',targets=searches['extra'][:2],
                work=out.as_posix(),examples=examples,zip=move['url'] if move else name)
    original=Path(__file__).with_suffix('.js')
    runner=out/'reader-groups.js'
    runner.write_text(original.read_text(encoding='utf8').replace('__CONFIG__',json.dumps(config)),encoding='utf8')
    with http.serve(out,stage/'pages'):
        report=http.cli_run.exercise(str(cli),runner)
    assert not report['errors'],report['errors']
    assert [(r['width'],r['dark']) for r in report['visits']]==[(320,True),(1440,False)]
    for row in report['visits']:
        assert len(row['positions'])==len(row['shots'])==4
        assert [(q['id'],q['size']) for q in row['layouts']]==[(a,s) for s in (17,22) for a in IDS]
        row['shots']={n:digest(out/n) for n in row['shots']}
        print(row['width'],row['positions'])
    write(out/'groups-ui.json',dict(revision=REV, script=digest(original),runner=digest(Path(http.cli_run.__file__)),
                                  package=digest(f),code=digest(HERE/'group-records-20261226.json'),report=report))


def verify(old,mid,out,log):
    stage, build=prior.stage(out)
    original, baseline=prior.stage(old)
    assert baseline['source']==prior.REV and build['source']==REV
    assert build['driver']==digest(HERE/'physical-stage-20261214.py')
    ui=read(out/'groups-ui.json')
    assert ui['revision']==REV and ui['script']==digest(Path(__file__).with_suffix('.js'))
    assert ui['code']==digest(HERE/'group-records-20261226.json')
    for visit in ui['report']['visits']:
        assert all(digest(out/f)==h for f,h in visit['shots'].items())
    roots=[x/'pages' for x in [original,stage]]
    groups=[{p.relative_to(folder).as_posix() for p in (folder/'zh-cn').rglob('*.html')} for folder in roots]
    assert len(groups[0])==556 and groups[0]==groups[1]
    diff=[k for k in sorted(groups[0]) if prior.main_body(roots[0]/k)!=prior.main_body(roots[1]/k)]
    assert diff==[n[5:-3]+'.html' for n in PAGES],diff
    for i,name in enumerate(diff):
        section=prior.main_body(roots[1]/name).decode()
        assert section.count('id="'+IDS[i]+'"')==1 and route(1-i) in section
    middle, first_build=prior.stage(mid)
    assert first_build['source']==FIRST
    before=middle/'pages'
    assert {p.relative_to(before).as_posix() for p in (before/'zh-cn').rglob('*.html')}==groups[1]
    changed=[p for p in sorted(groups[1]) if prior.main_body(before/p)!=prior.main_body(roots[1]/p)]
    assert changed==[diff[1]],changed
    early=read(mid/'groups-ui.json')
    assert early['revision']==FIRST and early['script']==ui['script']
    for visit in early['report']['visits']:
        assert all(digest(mid/f)==h for f,h in visit['shots'].items())
    initial=prior.main_body(before/diff[1]).decode()
    assert 'print(resource_summary(short)' in initial and '第二步，在第三个' not in initial
    assert 'print(resource_summary(short)' not in section and '第二步，在第三个' in section
    search=read(out/'rehearsal-search.json')
    assert search['before']['manifest']==baseline['manifest'] and search['current']['manifest']==build['manifest']
    assert search['script']==digest(HERE/'compare-rehearsal-search.mjs')
    assert search['queries']==758 and search['targets']==92
    assert len(search['carried'])==23 and all(q in [s['query'] for s in search['carried']] for q in EXPECTED)
    assert not search['unrouted'] and not search['changedTargets']
    assert search['empty']==read(old/'rehearsal-search.json')['empty']
    for item in search['deltas']:
        for doc in item['drop']+item['add']:
            assert doc.split('#')[0] in [route(i).split('#')[0] for i in (0,1)]
    titles=read(out/'catalog-title-check.json')
    assert titles['entry']==search['current']['index'] and titles['commit']==REV
    assert titles['script']==digest(HERE/'catalog-title-check-20261215.mjs')
    assert titles['catalog']==digest(ROOT/'docs/.vitepress/theme/data/catalog.json')
    assert sum(group['found'] for group in titles['totals'].values())==556
    manifest=read(stage/'manifest.json')
    moved={r['path']:r for r in manifest['release']}
    assert len(moved)==29 and len(manifest['historicalOnly'])==20
    checked=set()
    for line in (stage/'pages/labs/archive-checksums.txt').read_text(encoding='utf8').splitlines():
        expected,key=line.split('  ')
        assert key not in checked
        checked.add(key)
        f=stage/'pages'/key
        if key in moved:
            assert not f.exists() and moved[key]['sha256']==expected
            f=stage/'release'/moved[key]['name']
        assert digest(f)==expected
    assert len(checked)==198 and moved.keys()<=checked
    transfer=read(out/'transport.json')
    pack=read(out/'package/receipt.json')
    assert pack==transfer['prepared'] and pack['commit']==REV and pack['rehearsal']
    assert build['manifest']==pack['manifest_sha256'] and build['git_objects']==pack['git_objects']
    assert not any(r['uploaded'] for r in (pack,transfer,manifest))
    assert digest(out/'package'/pack['package'])==pack['gzip_sha256']
    assert transfer['read_back']==pack['tree_deployed'] and pack['site']['pages']==556
    assert transfer['tests']==19 and transfer['local_http_responses']==30
    assert transfer['transferred']==pack['gzip_bytes']+manifest['releaseBytes']
    tests={k:int(v) for k,v in re.findall(r'^# (tests|pass|fail|cancelled|skipped|todo) (\d+)$',
                                            log.read_text(encoding='utf8'),re.M)}
    assert tests=={'tests':720,'pass':720,'fail':0,'cancelled':0,'skipped':0,'todo':0}
    first=dict(source=FIRST,manifest=first_build['manifest'],changed_after=changed,
               browser=digest(mid/'groups-ui.json'),shots=[r['shots'] for r in early['report']['visits']])
    result=dict(script=digest(Path(__file__)),build=build,tests=tests,changed=diff,archive_count=len(checked),first=first,
                transfer=transfer,search=search,titles=titles,ui=ui)
    write(Path(__file__).with_suffix('.json'),result)
    print(diff,transfer['read_back'],len(search['deltas']),titles['exceptions'])


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    args=[Path(s).resolve(strict=True) for s in sys.argv[2:]]
    {'browser':browser,'verify':verify}[sys.argv[1]](*args)
