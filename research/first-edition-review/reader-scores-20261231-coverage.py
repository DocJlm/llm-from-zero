"""Check the 29 original subject groups, all model links and paper identities on generated HTML."""
from collections import Counter,defaultdict,deque
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from urllib.parse import urlparse
import json,re,sys
from part17_reader_zip import HERE,ROOT,read,write,digest

SELF=Path(__file__).resolve()
old=import_module('approved-models-20261227')
site=import_module('reader-scores-20261231-site')
LOOKUP=SELF.with_name('reader-scores-20261231-pairings.json')


def classify(row,refs):
    key=row['originalUrl']
    urls=[s['url'] for s in row['sources']]
    if key in urls:return 'same',urls.index(key)
    if key.startswith('https://arxiv.org/abs/'):
        for fmt in ('pdf','html'):
            alt=key.replace('arxiv.org/abs/','arxiv.org/'+fmt+'/')
            if alt in urls:return fmt,urls.index(alt)
    note=refs[row['id']]
    assert note['landing']==key and note['target'] in urls and note['evidence']
    return 'manual',urls.index(note['target'])


def run(work):
    repo,mark,stage=site.locate(work)
    book=read(repo/site.earlier.CATALOG)
    articles={a['id']:a for a in book if a['kind']!='navigation'}
    assert len(articles)==553
    for row in articles.values():
        assert all(row[k] for k in ('title','description','sources','part','related','slug','link'))
        assert all(all(source.get(k) for k in ('title','url','version')) for source in row['sources'])
    inventory=read(old.SELF.with_suffix('.json'))
    for path in [old.SELF,old.SELF.with_suffix('.json'),old.NOTE]:
        rel=path.relative_to(ROOT).as_posix()
        assert path.read_bytes()==site.git(repo,'show',mark['source']+':'+rel)
    assert inventory['table']==digest(old.NOTE) and inventory['program']==digest(old.SELF)
    lookup=old.scope.links_for(stage/'pages',articles)
    direct={k:set().union(*(set(d[c]) for c in ['main','prior','related'])) for k,d in lookup.items()}
    reverse=defaultdict(set)
    for a,t in direct.items():
        for b in t:reverse[b].add(a)
    distances={}
    queue=deque((i,0) for i,p in articles.items() if p['kind']=='course')
    while queue:
        key,n=queue.popleft()
        if key in distances:continue
        distances[key]=n
        queue.extend((dst,n+1) for dst in direct[key] if dst not in distances)
    scope=Counter()
    groups=Counter()
    routes=Counter()
    papers={}
    refs=read(LOOKUP)['cases']
    assert len(refs)==7
    tree=site.build.change.run.p.step.files(repo,mark['source'])
    for k,row in articles.items():
        kind=row['kind']
        scope[kind]+=1
        if kind=='model':
            label=next(n for n,tags in reversed(old.GROUPS.items()) if row['family'].startswith(tuple(tags.split('|'))))
            assert inventory['sources'][k][0]==label and row['versions'] and row['sourceChecked']
            groups[label]+=1
            kinds={articles[key]['kind'] for key in direct[k]}
            assert {'lab','paper','course'}<=kinds,(k,kinds)
            routes.update(kinds)
        if kind=='paper':
            assert row['originalTitle'] and row['sourceChecked']
            mode,loc=classify(row,refs)
            papers[k]=(mode,loc)
        if kind=='lab':
            assert row['code'] and row['hardware'] and row['codeLink']
            rel=row['code'].partition('#')[0]
            assert not rel.startswith('/') and '..' not in Path(rel).parts
            assert rel in tree or any(name.startswith(rel.rstrip('/')+'/') for name in tree),rel
    assert groups==inventory['counts'] and len(groups)==29
    for label,(m,p,l) in inventory['representatives'].items():
        assert inventory['sources'][m][0]==label
        assert {p,l}<=direct[m] and {p,l}<=set(articles[m]['related']),label
    assert scope==dict(course=180,model=103,paper=152,lab=117,resource=1)
    assert Counter(v[0] for v in papers.values())==dict(same=121,pdf=20,html=4,manual=7)
    links={k:[sorted(v),sorted(reverse[k])] for k,v in direct.items()}
    edges=sha256(json.dumps(links,sort_keys=True).encode()).hexdigest()
    result=dict(**mark,program=digest(SELF),reference=digest(old.SELF.with_suffix('.json')),
                mappings=digest(LOOKUP),articles=scope,groups=groups,modelLinks=routes,linked=edges,
                depth=dict(Counter(distances.values())),unreachable=sorted(articles.keys()-distances.keys()),
                paperLinks=papers)
    write(work/'reader-coverage.json',result)
    print('article graph',scope,routes,result['depth'],result['unreachable'][:8],flush=True)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    run(Path(sys.argv[1]).resolve(strict=True))
