"""Trace all course dependencies and match each actual link to its catalog destination."""
from collections import Counter
from functools import cache
from hashlib import sha256
from html.parser import HTMLParser
from importlib import import_module
import json
from pathlib import Path
import sys
from urllib.parse import urljoin,urlsplit
from part17_reader_zip import read,digest,write

SELF=Path(__file__).resolve()
site=import_module('reader-update-20261229-site')
PREFIX='/llm-from-zero'


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.href=None
        self.links=[]

    def handle_starttag(self,tag,attrs):
        if tag=='a':
            assert self.href is None
            self.href=dict(attrs)['href']
            self.buffer=[]

    def handle_data(self,data):
        if self.href is not None:
            self.buffer.append(data)

    def handle_endtag(self,tag):
        if tag=='a':
            self.links.append((self.href,''.join(self.buffer).strip()))
            self.href=None


def extract(html,kind,tag):
    marker='class="'+kind+'"'
    if marker not in html:
        return []
    assert html.count(marker)==1
    body=html.split(marker,1)[1].split('</'+tag+'>',1)[0]
    parser=Links()
    parser.feed('<'+tag+' '+marker+body+'</'+tag+'>')
    parser.close()
    assert parser.href is None
    return parser.links


def run(work):
    repo,mark,stage=site.locate(work)
    output=stage/'pages'
    catalog=read(repo/site.earlier.CATALOG)
    indexed={row['id']:row for row in catalog}
    assert len(catalog)==len(indexed)==560
    root,=[row['id'] for row in catalog if row['kind']=='course' and not row.get('prerequisites')]
    assert indexed[root]['order']==101
    visiting=set()
    @cache
    def prior(key):
        assert key not in visiting,key
        visiting.add(key)
        found={key}
        for entry in indexed[key].get('prerequisites',[]):
            found.update(prior(entry['id']))
        visiting.remove(key)
        return frozenset(found)
    titles=Counter()
    distribution={}
    edges=Counter()
    checked=sha256()
    goalDigest=sha256()
    mapped=0
    checked_goals=0
    groups={}
    for row in catalog:
        key=row['id']
        kind=row['kind']
        doc=output/'zh-cn'/(row['slug']+'.html')
        assert doc.is_file()
        if kind=='navigation':
            continue
        title=row['title']
        html=doc.read_text('utf8')
        parents=extract(html,'prerequisite-line','div')
        more=extract(html,'related-reading','nav')
        entries=row.get('prerequisites',[])
        assert len(parents)==len(entries)
        for entry,(href,shown) in zip(entries,parents,strict=True):
            goal=indexed[entry['id']]
            resolved=urlsplit(urljoin('https://example.invalid'+PREFIX+row['link'],href))
            assert resolved.netloc=='example.invalid' and resolved.path==PREFIX+goal['link'],(key,entry,href)
            assert shown==entry['title'].strip() and shown
            titles['identical' if shown==goal['title'] else 'alternate']+=1
        expected=[(PREFIX+indexed[k]['link'],indexed[k]['title']) for k in row['related']]
        edges['related']+=len(expected)
        if 'codeLink' in row:
            expected.append((row['codeLink'],'打开配套实验源码'))
            edges['code']+=1
        assert more==expected,(key,str(more)[:180],str(expected)[:180])
        edges['prerequisite']+=len(entries)
        checked.update(json.dumps([key,parents,more],ensure_ascii=False).encode())
        if kind!='resource':
            assert root in prior(key),key
            mapped+=1
        if kind!='course':
            continue
        order=row['order']
        assert all(indexed[other]['order']<order for other in prior(key)-{key} if indexed[other]['kind']=='course')
        part=order//100
        bucket=groups.setdefault(part,dict(lessons=0,goals=0,requires=0,indirectMaximum=0))
        bucket['lessons']+=1
        bucket['requires']+=len(parents)
        bucket['indirectMaximum']=max(bucket['indirectMaximum'],len(prior(key))-1)
        goals=row['goals']
        assert goals and len(set(goals))==len(goals) and all(t.strip() for t in goals)
        stem=('zh-cn/'+row['slug']).replace('/','_')+'.md.'
        lean,=(output/'assets').glob(stem+'*.lean.js')
        full=lean.with_name(lean.name.replace('.lean.js','.js'))
        for script in [full,lean]:
            text=script.read_text('utf8')
            assert text.count('"goals":[')==1 and '"id":"'+key+'"' in text
            actual=json.JSONDecoder().raw_decode(text,text.index('"goals":[')+8)[0]
            assert actual==goals,key
        checked_goals+=len(goals)
        bucket['goals']+=len(goals)
        distribution[str(order)]=len(prior(key))-1
        goalDigest.update(json.dumps([key,goals],ensure_ascii=False).encode())
    assert mapped==552 and set(groups)==set(range(1,18)) and len(distribution)==180
    assert checked_goals==906 and edges==dict(related=2515,code=314,prerequisite=870)
    proof=dict(**mark,root=root,reachingRoot=mapped,counts=edges,labels=titles,links=checked.hexdigest(),
               metadataGoals=checked_goals,goalHash=goalDigest.hexdigest(),payloads=2*len(distribution),groups=groups,
               priorCounts=distribution,program=digest(SELF))
    write(work/'routes.json',proof)
    print(edges,titles,checked_goals,len(distribution),len(groups),flush=True)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    run(site.driver.directory(sys.argv[1]))
