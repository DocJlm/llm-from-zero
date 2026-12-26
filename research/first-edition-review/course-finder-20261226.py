"""Recheck all reader paths with and without the pager and exercise the live course finder."""
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import shutil
import subprocess
import sys

from part17_reader_zip import ROOT,HERE,read,digest,write

SELF=Path(__file__).resolve()
qa=import_module('tool-queues-20261226')
scope=qa.prior.scope
http=qa.page_check.http
previous=read(Path(qa.__file__).with_suffix('.json'))
source='14ed6e1e630308448df54bc25b1ffc5d9e37bf4a'
items={p['id']:p for p in read(scope.SITE.CATALOG) if p['kind']!='navigation'}
courses=sorted([p for p in items.values() if p['kind']=='course'],key=lambda p:p['order'])
first=courses[0]['id']
old_hash=previous['compared']['navigation']['sha256']


def fingerprint(obj):
    return sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()


def old_graph(primary,revised,trials,queues):
    # Base preview, the changed HTML retained from each later preview, and the current sidebar order.
    root,stamp=qa.page_check.stage(primary)
    assert stamp['manifest']==qa.latest['changes']['baseline']
    changes=read(queues/'compared.json')['new_or_updated']
    last=qa.latest['steps']
    views={name:trials/(name.split('/')[-1]+'.html') for name in last}
    views['zh-cn/papers/gpt-2']=revised/'gpt-2.html'
    views.update({k:queues/(k.split('/')[-1]+'.html') for k in changes})
    class Existing:
        def __truediv__(self,path):
            if path=='zh-cn':
                return self
            return views.get('zh-cn/'+path[:-5],root/'pages/zh-cn'/path)
    links=scope.links_for(Existing(),items)
    js="""import {buildSidebar} from './docs/.vitepress/content.mjs'
    console.log(JSON.stringify(buildSidebar().flatMap(p=>[p.link,...p.items.flatMap(g=>g.items.map(x=>x.link))])))"""
    order=json.loads(subprocess.check_output(['node','--input-type=module','-e',js],cwd=ROOT))
    by_link={v['link']:k for k,v in items.items()}
    replaced=[]
    for i,url in enumerate(order):
        if url in by_link:
            k=by_link[url]
            pair=sorted(by_link[order[j]] for j in (i-1,i+1) if 0<=j<len(order) and order[j] in by_link)
            if links[k]['pager']!=pair:
                replaced.append(k)
                links[k]['pager']=pair
    assert len(replaced)==5 and not any(items[k]['kind']=='course' for k in replaced)
    assert fingerprint(links)==old_hash
    return links,replaced


def locate(work):
    folder=Path((work/'root.txt').read_text('utf8')).resolve(strict=True)
    assert folder.parent.parent==work and folder.parent.name.startswith('payload-')
    record=read(work/'build.json')
    assert record==read(folder.parent/'build.json') and record['source']==source and not record['uploaded']
    assert digest(folder/'manifest.json')==record['manifest']==digest(work/'manifest.json')
    assert record['driver']==digest(SELF.with_name(SELF.stem+'-build.py'))
    return folder,record


def graph(work,primary,revised,trials,queues):
    folder,record=locate(work)
    root=folder/'pages'
    links,changed=old_graph(primary,revised,trials,queues)
    channels=['main','related','prior']
    from_first=scope.walk([first],links,channels)
    assert sorted(items[k]['order'] for k in set(items)-set(from_first))==[210,1009,1214]
    actual=scope.links_for(root,items)
    by_order={c['order']:c['id'] for c in courses}
    for a,b in [(209,210),(1008,1009),(1213,1214)]:
        targets=links[by_order[a]]['main']
        assert by_order[b] not in targets
        targets.append(by_order[b])
        targets.sort()
    assert links==actual
    reachable=scope.walk([first],actual,channels)
    assert set(reachable)==set(items)
    nav=qa.walk_site(root)
    assert nav['sha256']==fingerprint(actual)
    names={p.relative_to(root).with_suffix('').as_posix() for p in (root/'zh-cn').rglob('*.html')}
    assert len(names)==560
    local=qa.prior.check_links(root,names)
    manifest=read(folder/'manifest.json')
    assert manifest['release']==read(queues/'manifest.json')['release']
    sums=root/'labs/archive-checksums.txt'
    assert digest(sums)==digest(ROOT/'docs/public/labs/archive-checksums.txt')
    files={r['path']:folder/'release'/r['name'] for r in manifest['release']}
    found=set()
    for line in sums.read_text('utf8').splitlines():
        d,name=line.split('  ',1)
        assert name not in found and digest(files.get(name,root/name))==d
        found.add(name)
    assert len(found)==200 and files.keys()<=found
    result=dict(before=old_hash,updated_pagers=changed,baseline=len(from_first),without_pager=len(reachable),
                navigation=nav,links=local,manifest=record['manifest'],archives=len(found))
    write(work/'graph.json',result)
    print(result)


def search(work,primary):
    folder,record=locate(work)
    stage=folder.parent
    prev=previous['search']
    for cmd in [[HERE/'tool-queues-20261226-titles.mjs',stage],
                [HERE/'compare-rehearsal-search.mjs',primary,stage,primary/'rehearsal-search.json',
                    *[row['query'] for row in prev['extra']]],
                [HERE/'tool-queues-20261226.mjs',stage]]:
        subprocess.run(['node',*cmd],cwd=ROOT,check=True)
    for path in ('catalog-title-check.json','rebuilt-search.json','rehearsal-search.json'):
        shutil.copyfile(stage/path,work/path)
    titles=read(work/'catalog-title-check.json')
    rebuilt=read(work/'rebuilt-search.json')
    result=read(work/'rehearsal-search.json')
    assert titles['manifest']==rebuilt['manifest']==result['current']['manifest']==record['manifest']
    assert result['current']['index']==titles['entry']==rebuilt['entry']
    assert not titles['exceptions'] and titles['pages']==rebuilt['pages']==560
    for key in ['queries','targets','changedTargets','unrouted','empty','carried','extra']:
        assert result[key]==prev[key],key
    print(len(result['deltas']),titles['totals'],rebuilt['documents'])


def browse(work,cli):
    folder,record=locate(work)
    site=folder/'pages'
    program=SELF.with_suffix('.js')
    measure=SELF.with_name(SELF.stem+'-measure.js')
    base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/zh-cn/'
    sections=list(dict.fromkeys(c['part'] for c in courses))
    def run(path,config):
        target=work/path.name
        target.write_text(path.read_text('utf8').replace('__DATA__',json.dumps(config)),'utf8')
        return http.cli_run.exercise(str(cli),target)
    with http.serve(work,site):
        data=run(measure,dict(url=base+'course/',out=work.as_posix(),phase='after'))
        for row in data['screens']:
            assert row['overflow']<=1 and row['groups']==17 and row['courses']==180,row
            assert row['inputBottom']<=row['height'],row
            row['sha256']=digest(work/row['file'])
        write(work/'after.json',dict(**data,manifest=record['manifest'],program=digest(measure),source=source))
        print([(r['width'],r['size'],r['inputBottom']) for r in data['screens']],flush=True)
        browser=run(program,dict(base=base,out=work.as_posix(),sections=sections,
            courses=[{k:r[k] for k in ['order','slug','part','title']} for r in courses]))
    assert len(browser['walks'])==85 and not browser['errors'],browser['errors'][:4]
    for row in browser['screens']:
        row['sha256']=digest(work/row['file'])
    write(work/'browser.json',dict(source=source,manifest=record['manifest'],program=digest(program),**browser))
    print(browser['others'],flush=True)

def finish(work):
    folder,record=locate(work)
    before,after,browser,graph,rebuilt,titles,checks=[read(work/(name+'.json')) for name in
        ['before','after','browser','graph','rebuilt-search','catalog-title-check','rehearsal-search']]
    assert before['program']==after['program']==digest(SELF.with_name(SELF.stem+'-measure.js'))
    assert browser['program']==digest(SELF.with_suffix('.js'))
    for item in [after,browser,graph,rebuilt,titles,checks['current']]:
        assert item['manifest']==record['manifest']
    assert len(before['screens'])==len(after['screens'])==6
    for a,b in zip(before['screens'],after['screens'],strict=True):
        assert (a['width'],a['size'])==(b['width'],b['size']) and a['inputBottom']>b['inputBottom']
    for row in before['screens']+after['screens']+browser['screens']:
        assert digest(work/row['file'])==row['sha256']
    for name,h in record['logs'].items():
        assert digest(work/(name+'.log'))==h
    for name in ['zh-cn/course/index',*[r['link'][1:] for r in courses if r['order'] in (209,1008,1213)]]:
        path=folder/'pages'/(name+'.html')
        shutil.copyfile(path,work/path.name)
        assert digest(path)==digest(work/path.name)
    assert graph['without_pager']==553 and checks['targets']==92 and not checks['changedTargets']
    assert not titles['exceptions'] and checks['empty']==previous['search']['empty'] and checks['queries']==758
    assert len(checks['empty'])==3 and not checks['unrouted']
    result=dict(program=digest(SELF),build=record,graph=graph,before=before,after=after,browser=browser,
                rebuilt=rebuilt,titles=titles,search=checks,uploaded=False)
    write(work/'proof.json',result)
    (work/'proof.json').replace(work/'verified.json')


def report(work):
    stamp=read(work/'closed.json')
    proof=read(work/'verified.json')
    assert stamp['source']==source and stamp['sha256']==digest(work/'verified.json')
    assert not Path((work/'root.txt').read_text('utf8')).exists()
    assert proof['program']==digest(SELF)
    write(SELF.with_suffix('.json'),proof)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    paths=[Path(s).resolve(strict=True) for s in sys.argv[2:]]
    {'search':search,'graph':graph,'browser':browse,'finish':finish,'report':report}[sys.argv[1]](*paths)
