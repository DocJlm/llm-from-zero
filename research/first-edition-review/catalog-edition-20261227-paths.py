"""Check the actual prior-reading links in the rendered book, with transitive closure."""
from collections import Counter
from graphlib import TopologicalSorter
from hashlib import sha256
from html import unescape
from importlib import import_module
from pathlib import Path
import json
import re
import sys
from urllib.parse import urljoin, urlsplit
from part17_reader_zip import read,write,digest

SELF=Path(__file__).resolve()
BASE='https://docjlm.github.io/llm-from-zero/zh-cn/'
FIRST='course-model-parameters-training'
AUDIT='lab-practice-audit'
NEXT='course-python-notebooks-scripts'
BEFORE='course-python-command-config'


def plan(catalog):
    pages={p['id']:p for p in catalog}
    assert len(pages)==len(catalog)==len({p['slug'] for p in catalog})==560
    graph={k:tuple(x['id'] for x in p.get('prerequisites',[])) for k,p in pages.items()}
    assert all(len(set(v))==len(v) and k not in v and set(v)<=pages.keys() for k,v in graph.items())
    ordering=list(TopologicalSorter(graph).static_order())
    assert len(ordering)==len(pages)
    prior={}
    for k in ordering:
        prior[k]=set(graph[k])
        for child in graph[k]:
            prior[k].update(prior[child])
    lessons={k:r for k,r in pages.items() if r['kind']=='course'}
    contents={k:r for k,r in pages.items() if r['kind'] in {'course','model','paper','lab'}}
    assert len(contents)==552 and len(lessons)==180
    assert {k for k in contents if not prior[k]}=={FIRST}
    assert {k for k in pages if FIRST in prior[k]}==contents.keys()-{FIRST}
    assert all(lessons[q]['order']<r['order'] for k,r in lessons.items() for q in prior[k] if q in lessons)
    bridge=[(k,p) for k in lessons for p in graph[k] if p not in lessons]
    assert bridge==[(NEXT,AUDIT)] and graph[AUDIT]==(BEFORE,)
    assert (lessons[BEFORE]['order'],lessons[NEXT]['order'])==(209,210)
    groups=Counter(f"{pages[k]['kind']}/{pages[p]['kind']}" for k,r in graph.items() for p in r)
    assert groups['course/course']==368 and sum(groups.values())==870
    counts=Counter(r['order']//100 for r in lessons.values())
    assert set(counts)==set(range(1,18))
    assert sorted(r['order'] for r in lessons.values())==[
        part*100+offset for part,n in sorted(counts.items()) for offset in range(1,n+1)]
    return pages,dict(kinds=groups,lessonsByPart=[counts[n] for n in sorted(counts)],
        root=FIRST,following=len(contents)-1,throughLab=[BEFORE,AUDIT,NEXT],
        directMaximum=max(map(len,graph.values())),transitiveMaximum=max(len(v) for v in prior.values()))


def check(work):
    d=import_module('catalog-edition-20261227-reader')
    site,rec,_=d.locate(work)
    reader,_=d.build.locate(work)
    catalog=reader/'docs/.vitepress/theme/data/catalog.json'
    pages,report=plan(read(catalog))
    edges=[]
    short=[]
    for k,p in pages.items():
        rows=p.get('prerequisites',[])
        raw=(site/'pages/zh-cn'/(p['slug']+'.html')).read_text('utf8')
        lines=re.findall(r'<div\b[^>]*class="prerequisite-line"[^>]*>(.*?)</div>',raw,re.S)
        assert len(lines)==int(bool(rows)),(k,len(lines),len(rows))
        if not rows:
            continue
        links=re.findall(r'<a\b[^>]*?\bhref="([^"]+)"[^>]*>(.*?)</a>',lines[0],re.S)
        for (url,label),ref in zip(links,rows,strict=True):
            dest=pages[ref['id']]
            actual=urlsplit(urljoin(BASE+p['slug'],unescape(url)))
            assert not actual.query and not actual.fragment
            assert actual.geturl().removesuffix('.html')==BASE+dest['slug'],(k,ref['id'],url)
            shown=' '.join(unescape(re.sub(r'<[^>]+>','',label)).split())
            assert shown and shown==' '.join(ref['title'].split()),(k,label)
            edges.append((k,ref['id'],shown,url))
            if shown!=dest['title']:
                short.append((k,ref['id']))
    assert len(edges)==870
    report.update(manifest=rec['manifest'],source=rec['source'],program=digest(SELF),catalog=digest(catalog),
                  links=len(edges),alternativeLabels=len(short),
                  signature=sha256(json.dumps(edges,ensure_ascii=False).encode()).hexdigest())
    print(report['kinds'],len(edges),len(short),flush=True)
    write(work/'prior-links.json',report)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    check(Path(sys.argv[1]).resolve(strict=True))
