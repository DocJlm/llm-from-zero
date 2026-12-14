"""Check source dispositions and walk the actual in-page links in two local production builds."""
from collections import Counter,defaultdict,deque
from hashlib import sha256
from html import unescape
from importlib import import_module
import json
from pathlib import Path
import re
import sys
from urllib.parse import urljoin,urlsplit

from part17_reader_zip import HERE,ROOT,read,digest,write

R = HERE.parent
A = R/'reading-audit-20261108'
M = R/'manifests'
SITE = import_module('production-links-20261209')
HEAD = '0f2391e63844047e88514a11c2797411c8e661af'
NOTES = ('knowledge_points','writing_observations','technical_caveats','observation','teaching_observation')


def key(r):
    return tuple(r.get(k) for k in ('repository','commit','path'))


def evidence():
    refs = {}
    totals = {}
    for row in read(M/'datawhale-gitlinks-20261211.json')['sources']:
        f = M/(row['repo'].replace('/','--')+'.json')
        assert digest(f)==row['manifest_sha256']
        m = read(f)
        assert m['tree_complete'] and m['commit']==row['revision']
        assert len(m['files'])==row['manifest_blobs']==row['git_blobs']
        totals[m['repository']]=len(m['files'])
        for item in m['files']:
            k = (m['repository'],m['commit'],item['path'])
            assert k not in refs
            refs[k]=item
    assert len(totals)==29 and len(refs)==15434
    entries = defaultdict(list)
    paths = set()
    for file in sorted((R/'reading').glob('*.jsonl')):
        for n,line in enumerate(file.read_text('utf-8-sig').split('\n'),1):
            if 'datawhalechina/' not in line:
                continue
            obj = json.loads(line)
            if not isinstance(obj,dict):
                continue
            k = key(obj)
            if not all(isinstance(s,str) for s in k) or k not in refs:
                continue
            scoped = bool(obj.get('read_scope') or obj.get('scope'))
            notes = any(obj.get(field) for field in NOTES)
            entries[k].append((file.name,n,obj.get('status'),scoped and notes))
    checks = {}
    for group,suffixes in [('text',['.md','.mdx','.rst']),('notebooks',['.ipynb']),('pdfs',['.pdf']),
                           ('exercise-companions',[])]:
        old = read(A/('text-queue.json' if group=='text' else group+'.json'))
        select = {k for k in refs if Path(k[2]).suffix.lower() in suffixes}
        mapped = {key(r):r for r in old.get('rows',[])}
        if not suffixes:
            select=set(mapped)
        if mapped:
            assert len(mapped)==len(old['rows'])==len(select) and set(mapped)==select
        counts = Counter()
        records = []
        for k in sorted(select):
            rec = entries[k]
            assert rec,k
            if mapped:
                archive = mapped[k]
                field = {'notebooks':'blob_sha','pdfs':'git_blob','exercise-companions':'blob'}[group]
                assert archive[field]==refs[k]['blob_sha'] and archive['bytes']==refs[k]['bytes']
                seen = {(f,n,s) for f,n,s,_ in rec}
                historical = archive.get('records') or archive.get('exact_records')
                assert historical and all((Path(r.get('file') or r.get('ledger')).name,r['line'],r['status'])
                                          in seen for r in historical),k
            states = {s for f,n,s,_ in rec}
            if any(s=='full_text_read' and has_notes for f,n,s,has_notes in rec):
                status='scoped_full'
            elif 'duplicate' in states:
                status='mapped'
            elif states.intersection({'non_tutorial','non_tutorial_source_inspected'}):
                status='non_tutorial'
            elif 'partial' in states:
                status='partial'
            else:
                status='other'
            counts[status]+=1
            records.append([k,refs[k]['blob_sha'],status,rec])
        checks[group]=dict(classes=counts,paths=len(select),key_records_sha256=sha256(
            json.dumps(records,ensure_ascii=False,separators=(',',':')).encode()).hexdigest())
        print(group,counts,flush=True)
        paths.update(select)
    return dict(versions=totals,reference_paths=len(refs),groups=checks,union=len(paths),
                reading_credit_added=0)


def walk(starts,links,channels):
    path = {src:[src] for src in starts}
    q = deque(starts)
    while q:
        node = q.popleft()
        targets = {y for tag in channels for y in links[node][tag]}
        for dest in sorted(targets-set(path)):
            path[dest]=path[node]+[dest]
            q.append(dest)
    return path


def links_for(folder,items):
    links = {}
    by_path = {SITE.BASE+p['link']:k for k,p in items.items()}
    for k,row in items.items():
        text = (folder/'zh-cn'/(row['slug']+'.html')).read_text('utf-8')
        main = re.search(r'<main\b[^>]*>(.*?)</main>',text,re.S)[1]
        assert 'prerequisite-line' not in main and 'related-reading' not in main
        local = {}
        for channel,targets in [('main',re.findall(r'<a\b[^>]*?\bhref="([^"]+)"',main)),
                              ('prior',SITE.targets(text,'prior')),('related',SITE.targets(text,'related')),
                              ('pager',re.findall(r'<a\b[^>]*\bpager-link\b[^>]*?\bhref="([^"]+)"',text))]:
            found = set()
            for href in targets:
                parsed = urlsplit(urljoin(SITE.BASE+row['link'],unescape(href)))
                if not parsed.netloc and not parsed.scheme:
                    dest = by_path.get(parsed.path.removesuffix('.html'))
                    if dest and k!=dest:
                        found.add(dest)
            local[channel]=sorted(found)
        assert set(local['related'])==set(row['related'])
        assert set(local['prior'])=={p['id'] for p in row.get('prerequisites',[])}
        links[k]=local
    return links


def navigation(work):
    joined = read(HERE/'routes-joined.json')
    assert joined['commit']==HEAD and all(digest(HERE/('routes-'+key+'.json'))==v
                                      for key,v in joined['inputs'].items())
    index = read(HERE/'routes-index.json')
    for k in ('normal','pages'):
        assert index['localPreview'][k]==digest(work/(k+'-preview.json'))
    catalog = read(SITE.CATALOG)
    items = {r['id']:r for r in catalog if r['kind']!='navigation'}
    assert len(catalog)==556 and len(items)==549
    courses = sorted((k for k,v in items.items() if v['kind']=='course'),key=lambda x:items[x]['order'])
    assert len(courses)==180
    channels = ['main','prior','related']
    links = links_for(work/'normal',items)
    assert links==links_for(work/'pages',items)
    assert all(b in links[a]['pager'] and a in links[b]['pager'] for a,b in zip(courses,courses[1:]))
    main_only = walk(courses,links,['main'])
    metadata = walk(courses,links,['prior','related'])
    both = walk(courses,links,channels)
    connected = walk([courses[0]],links,channels)
    with_pager = walk([courses[0]],links,channels+['pager'])
    assert set(both)==set(with_pager)==set(items)
    assert max(map(len,both.values()))==2
    paths = {}
    for k,row in items.items():
        if row['kind'] not in ('model','paper'):
            continue
        wanted = 'paper' if row['kind']=='model' else 'model'
        reaches = walk([k],links,channels)
        direct = next(p for v,p in reaches.items() if items[v]['kind']==wanted)
        lab = next(p for v,p in reaches.items() if items[v]['kind']=='lab')
        assert len(direct)==2 and len(lab)<=3
        paths[k]=dict(other=direct[-1],lab=lab[1:])
    result = dict(courses=Counter(items[k]['slug'].split('/')[1] for k in courses),
                  content=len(items),from_courses={'text':len(main_only),'panels':len(metadata),'combined':len(both)},
                  need_panel_from_courses=sorted(set(items)-set(main_only)),
                  from_first_needing_pager={k:with_pager[k] for k in sorted(set(items)-set(connected))},
                  course_pager_pairs=len(courses)-1,paths=paths,
                  checked_graph_sha256=sha256(json.dumps(links,sort_keys=True).encode()).hexdigest())
    print(result['from_courses'],[k for k,v in paths.items() if len(v['lab'])==2])
    return result


if __name__=='__main__':
    assert __debug__
    result = dict(commit=HEAD,script=digest(Path(__file__)),catalog=digest(SITE.CATALOG),
                  prior=digest(HERE/'routes-joined.json'),reader=digest(Path(SITE.__file__)),
                  fixed=evidence(),navigation=navigation(Path(sys.argv[1])),online=False)
    write(HERE/(Path(__file__).stem+'.json'),result)
