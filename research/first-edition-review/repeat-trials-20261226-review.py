"""Cross-check the active inputs and immutable results of this local rehearsal."""
from collections import Counter
from html import unescape
from importlib import import_module
from pathlib import Path
import json
import os
import re
import shutil
import sys
from urllib.parse import urljoin,urlsplit,unquote

from part17_reader_zip import HERE,ROOT,read,digest,write

SELF=Path(__file__).resolve()
pilot=import_module(SELF.stem.removesuffix('-review'))
base=pilot.base
scope=pilot.scope
REV=pilot.REV
OLD='540effeb8d11d0081656177505ad0daeecfc24d4'
BASE='/llm-from-zero/'
ADDED={pilot.PAPER,pilot.LAB}
EDITED={pilot.COURSE,pilot.GPT,pilot.CLAUDE}


def walk_site(folder):
    items={r['id']:r for r in read(scope.SITE.CATALOG) if r['kind']!='navigation'}
    courses=sorted([k for k,row in items.items() if row['kind']=='course'],key=lambda k:items[k]['order'])
    by_kind=dict(Counter(row['kind'] for row in items.values()))
    assert by_kind==dict(course=180,lab=116,model=103,paper=151,resource=1),by_kind
    assert len({items[c]['part'] for c in courses})==17 and len(items)==551
    links=scope.links_for(folder,items)
    assert all(b in links[a]['pager'] and a in links[b]['pager'] for a,b in zip(courses,courses[1:]))
    channels=['main','prior','related']
    both=scope.walk(courses,links,channels)
    with_pager=scope.walk([courses[0]],links,channels+['pager'])
    assert set(both)==set(with_pager)==set(items)
    assert max(map(len,both.values()))==2
    assert {'lab-repeat-trials','paper-claude56-score-units'}<=set(links['course-comparing-uncertain-scores']['main'])
    return dict(courses=len(courses),parts=17,from_first=len(with_pager),adjacent=len(courses)-1,
                direct_noncourse=len(both)-len(courses),counts=by_kind,
                sha256=scope.sha256(json.dumps(links,sort_keys=True).encode()).hexdigest())


def check_links(pages,names):
    anchors={}
    refs=[]
    errors=[]
    counters=Counter()
    for name in sorted(names):
        text=(pages/(name+'.html')).read_text('utf8')
        page=BASE+name.removesuffix('index') if name.endswith('/index') else BASE+name
        anchors[page]={unescape(i) for i in re.findall(r'\bid="([^"]+)"',text)}
        assert 'katex-error' not in text,name
        for href in re.findall(r'<a\b[^>]*?\bhref="([^"]+)"',text):
            url=urlsplit(urljoin(page,unescape(href)))
            if url.netloc or url.scheme or not url.path.startswith(BASE+'zh-cn/'):
                continue
            target=unquote(url.path).removesuffix('.html')
            refs.append((page,target,unquote(url.fragment)))
    for source,target,frag in refs:
        if target not in anchors or (frag and frag not in anchors[target]):
            errors.append((source,target,frag))
        counters['links']+=1
        if frag:
            counters['with_fragment']+=1
    assert not errors,(len(errors),errors[:5])
    return dict(counters)


def content(old,revised,out):
    first,prev=base.stage(old)
    stage,stamp=base.stage(out)
    assert prev['source']==OLD and stamp['source']==REV
    checked=read(HERE/'gpt2-sample-units-20261226.json')
    assert checked['before']['manifest']==prev['manifest']
    assert checked['build']['manifest']==digest(revised/'manifest.json')
    assert checked['lesson_html']==digest(revised/'gpt-2.html')
    a,b=first/'pages',stage/'pages'
    def entries(folder):
        return {p.relative_to(folder).with_suffix('').as_posix() for p in (folder/'zh-cn').rglob('*.html')}
    before,now=entries(a),entries(b)
    assert len(before)==556 and len(now)==558 and now-before==ADDED
    assert not before-now
    changed=set()
    for slug in sorted(before):
        src=revised/'gpt-2.html' if slug=='zh-cn/papers/gpt-2' else a/(slug+'.html')
        if base.main_body(src)!=base.main_body(b/(slug+'.html')):
            changed.add(slug)
    print('changed',len(changed),sorted(changed)[:15],flush=True)
    navigation={'zh-cn/'+row['slug'] for row in read(scope.SITE.CATALOG) if row['kind']=='navigation'}
    assert changed-navigation==EDITED
    observed=dict(edited=sorted(changed-navigation),navigation=sorted(changed&navigation),
                  extra=sorted(ADDED),baseline=prev['manifest'],gpt2=checked['lesson_html'])
    results=dict(changes=observed,steps={})
    for name,anchors in [(pilot.COURSE,['repeat-unit']),(pilot.LAB,['move-one','run-locally']),
                         (pilot.CLAUDE,['ten-trials']),(pilot.GPT,['astra63-judges']),
                         (pilot.PAPER,['two-tables','ten-runs'])]:
        file=b/(name+'.html')
        text=base.main_body(file).decode()
        assert all(('id="'+item+'"') in text for item in anchors)
        results['steps'][name]=dict(sha256=digest(file),anchors=anchors,formulas=text.count('<annotation '))
    catalog=walk_site(b)
    print('site',catalog,flush=True)
    links=check_links(b,now)
    print('links',links,flush=True)
    oldmap,current=read(first/'manifest.json'),read(stage/'manifest.json')
    assert current['release']==oldmap['release'] and current['historicalOnly']==oldmap['historicalOnly']
    paths={i['path']:i for i in current['release']}
    sums='labs/archive-checksums.txt'
    table=lambda file: {name:h for line in file.read_text('utf8').splitlines() for h,name in [line.split('  ',1)]}
    old_checks=table(a/sums)
    assert len(old_checks)==198
    seen={}
    for row in (b/sums).read_text('utf8').splitlines():
        h,name=row.split('  ',1)
        assert name not in seen
        seen[name]=h
        if name in paths:
            assert not (b/name).exists() and h==paths[name]['sha256']
            filename=stage/'release'/paths[name]['name']
        else:
            filename=b/name
        assert digest(filename)==h,name
    assert len(seen)==199 and len(paths)==29 and paths.keys()<=seen.keys()
    assert seen=={**old_checks,pilot.ZIP:pilot.PACKAGE['sha256']}
    assert '◆ repeat-trials.zip' in (b/'notices/experiment-packages.txt').read_text('utf8')
    results.update(navigation=catalog,links=links,archives=dict(count=len(seen),release=len(paths),
                    checksums=digest(b/sums),notices=digest(b/'notices/experiment-packages.txt'),
                    package_digest=digest(pilot.SELF.with_name(pilot.SELF.stem+'-package.json'))))
    write(out/'review.json',dict(source=REV,program=digest(SELF),manifest=stamp['manifest'],**results))
    print('checked',len(seen),len(paths),flush=True)


def library(out,cli):
    stage,stamp=base.stage(out)
    assert stamp['source']==REV
    js=HERE/'rehearsal-update-20261226.js'
    cases=[]
    http=base.http
    with http.serve(out,stage/'pages'):
        for index,slugs in enumerate([[pilot.LAB,pilot.PAPER],[pilot.PAPER,pilot.LAB]]):
            cfg=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',pages=[BASE+s for s in slugs])
            driver=out/('library-'+str(index)+'.js')
            driver.write_text(js.read_text('utf8').replace('__CONFIG__',json.dumps(cfg)),'utf8')
            data=http.cli_run.exercise(str(cli),driver)
            assert not data['errors'] and len(data['runs'])==2
            for row,url in zip(data['runs'],cfg['pages'],strict=True):
                assert row['path']==url and row['removed'] and row['recentRetained']
                assert row['offset']>0 and abs(row['offset']-row['restored'])<=1
                cases.append(row)
    write(out/'library.json',dict(manifest=stamp['manifest'],program=digest(js),cases=cases))
    print(cases,flush=True)


def finish(old,revised,out,record):
    assert record==(Path(os.environ['LOCALAPPDATA'])/'llm-from-zero/previews/repeat-trials-20261226').resolve()
    assert (record/'working-directory.txt').read_text('utf8')==out.as_posix()
    assert out.parent.parent==ROOT/'.references' and out.parent.name.startswith('trials-preview-')
    stage,stamp=base.stage(out)
    assert stamp['source']==REV and stamp['manifest']==digest(record/'manifest.json')
    assert not read(record/'manifest.json')['uploaded']
    for filename in ['build.json','build.log','samples.jsonl']:
        assert digest(out/filename)==digest(record/filename)
    notes=read(out/'review.json')
    assert notes['program']==digest(SELF) and notes['manifest']==stamp['manifest']
    scan=pilot.SELF.with_name(pilot.SELF.stem+'-recordings')
    sound=read(scan.with_suffix('.json'))
    assert sound['program']==digest(scan.with_suffix('.py')) and sound['manifest']==stamp['manifest']
    assert not any(sound['matches'].values()) and sound['known_recordings']==8
    stored=read(out/'library.json')
    assert stored['program']==digest(HERE/'rehearsal-update-20261226.js') and stored['manifest']==stamp['manifest']
    assert {(r['width'],r['path']) for r in stored['cases']}=={(w,BASE+slug) for w in [320,1440] for slug in ADDED}
    layout=read(out/'observations.json')
    assert layout['manifest']==stamp['manifest'] and layout['program']==digest(pilot.SELF.with_suffix('.js'))
    assert not layout['errors'] and layout['runner']==digest(Path(base.http.cli_run.__file__))
    for row in layout['results']:
        assert digest(out/row['file'])==row['sha256']
        assert row['data']['page']<=1 and row['data']['overflow']<=1
        assert not row['data']['collision'] and not row['data']['outside']
        shutil.copyfile(out/row['file'],record/row['file'])
        assert digest(record/row['file'])==row['sha256']
    search=read(out/'rehearsal-search.json')
    assert search['script']==digest(HERE/'compare-rehearsal-search.mjs')
    assert search['current']['manifest']==stamp['manifest'] and search['current']['commit']==REV
    assert search['before']==read(old/'rehearsal-search.json')['current']
    assert search['queries']==758 and search['targets']==92 and not search['unrouted']
    assert len(search['carried'])==39 and search['current']['documents']>search['before']['documents']
    assert search['empty']==read(old/'rehearsal-search.json')['empty']
    assert not search['changedTargets'] and len(search['deltas'])==15
    for entry in search['deltas']:
        assert all(path.split('#')[0] in {BASE+slug for slug in ADDED|EDITED} for path in entry['add'])
        for path in entry['drop']:
            assert path.startswith(BASE+pilot.GPT+'#从-gpt-6-到-gpt-6-2-')
            assert path.replace('到-gpt-6-2-','到-gpt-6-3-') in entry['add']
    assert len(search['extra'])==5 and search['extra'][0]['top'][0]==pilot.ANCHOR
    for entry,slug in zip(search['extra'],[pilot.LAB,pilot.COURSE,pilot.GPT,pilot.PAPER,pilot.CLAUDE],strict=True):
        assert entry['top'][0].split('#')[0]==BASE+slug,entry
    title=read(out/'catalog-title-check.json')
    assert title['script']==digest(HERE/(pilot.SELF.stem+'-titles.mjs')) and title['entry']==search['current']['index']
    assert title['manifest']==stamp['manifest'] and title['catalog']==digest(scope.SITE.CATALOG)
    assert title['commit']==REV and sum(v['first'] for v in title['totals'].values())==558
    logs=(record/'node.log').read_text('utf8').splitlines()
    assert all(key in logs for key in ['# tests 728','# pass 728','# fail 0','# skipped 0','# cancelled 0','# todo 0'])
    pub=(record/'publish.log').read_text('utf8').strip()
    assert 'Ran 19 tests' in pub and pub.endswith('OK')
    for filename in ['catalog-title-check.json','rehearsal-search.json','observations.json','reader.log','review.json','library.json']:
        shutil.copyfile(out/filename,record/filename)
    for slug in sorted(ADDED|EDITED):
        path=stage/'pages'/(slug+'.html')
        shutil.copyfile(path,record/path.name)
        assert digest(record/path.name)==notes['steps'][slug]['sha256']
    assert notes['changes']['gpt2']==digest(revised/'gpt-2.html')
    results=dict(**notes,stage=digest(Path(pilot.build.__file__)),build=stamp,
                 ui=digest(pilot.SELF),layout=layout,library=stored,search=search,title=title,
                 recordings=digest(scan.with_suffix('.json')),node_tests=728,publish_tests=19,
                 node_log=digest(record/'node.log'),publish_log=digest(record/'publish.log'),uploaded=False)
    write(pilot.SELF.with_suffix('.json'),results)
    write(record/'complete.json',dict(manifest=stamp['manifest'],source=REV,
                                      summary=digest(pilot.SELF.with_suffix('.json'))))
    print('verified',REV,flush=True)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    paths=[Path(item).resolve() for item in sys.argv[2:]]
    {'content':content,'finish':finish,'library':library}[sys.argv[1]](*paths)
