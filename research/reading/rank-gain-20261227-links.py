"""Bounded unauthenticated reference checks. Nothing streamed is written to disk."""
from hashlib import sha256
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
import json
import re
from time import sleep
from urllib.parse import urlsplit
from urllib.request import Request,urlopen
from urllib.error import HTTPError,URLError

SELF=Path(__file__).resolve()
PAGES=[
    "https://www.cambridge.org/highereducation/books/introduction-to-information-retrieval/669D108D20F556C5C30957D63B5AB65C/boolean-retrieval/EC56744EC20E2D93329799945F365BBF",
    "https://www.cambridge.org/highereducation/books/introduction-to-information-retrieval/669D108D20F556C5C30957D63B5AB65C/the-term-vocabulary-and-postings-lists/ED26D3C6F7EBDC3E0FB53B160874AB72",
    "https://www.cambridge.org/highereducation/books/introduction-to-information-retrieval/669D108D20F556C5C30957D63B5AB65C/scoring-term-weighting-and-the-vector-space-model/A070D07ACCDBF9934E8B5A4CE38E6258",
    "https://www.cambridge.org/highereducation/books/introduction-to-information-retrieval/669D108D20F556C5C30957D63B5AB65C/evaluation-in-information-retrieval/1DE7AC4EC9996792D8590212D735AF15"
]
HTML=[
    "https://nlp.stanford.edu/IR-book/html/htmledition/a-first-take-at-building-an-inverted-index-1.html",
    "https://nlp.stanford.edu/IR-book/html/htmledition/evaluation-of-ranked-retrieval-results-1.html",
    "https://nlp.stanford.edu/IR-book/html/htmledition/term-frequency-and-weighting-1.html",
    "https://nlp.stanford.edu/IR-book/html/htmledition/tf-idf-weighting-1.html",
    "https://nlp.stanford.edu/IR-book/html/htmledition/tokenization-1.html"
]
DOI=['10.1145/1498765.1498785','10.1145/1571941.1572114','10.1145/365153.365168']


def probe(u):
    row=dict(url=u)
    try:
        req=Request(u,headers={'User-Agent':'llm-from-zero-textbook-reference-check/1.0'})
        with urlopen(req,timeout=18) as r:
            row['status']=r.status
            row['to']=r.geturl().split('?')[0]
            raw=r.read(192*1024)
            row.update(read=len(raw),prefix=sha256(raw).hexdigest())
            title=re.search(rb'(?is)<title[^>]*>(.+?)</title>',raw)
            if title:row['title']=' '.join(unescape(title[1].decode('utf8','replace')).split())[:180]
            if 'api.crossref.org/' in u:
                msg=json.loads(raw)['message']
                assert msg['DOI']==u.split('works/')[1]
                row['title']=msg['title'][0]
                row['publisher']=msg['publisher']
    except HTTPError as e:
        row.update(status=e.code,to=e.geturl().split('?')[0])
    except (URLError,TimeoutError) as e:
        row.update(error=type(getattr(e,'reason',e)).__name__)
    print(row['url'].split('/')[-1],row.get('status'),row.get('title',row.get('error')),flush=True)
    return row


def main():
    targets=['https://doi.org/10.1017/CBO9780511809071',*PAGES,*HTML]
    targets.extend('https://doi.org/'+d for d in DOI)
    targets.extend('https://api.crossref.org/works/'+d for d in DOI)
    results=[]
    for url in targets:
        results.append(probe(url))
        sleep(1)
    return dict(program=sha256(SELF.read_bytes()).hexdigest(),limit=192*1024,rows=results)


if __name__=='__main__':
    with SELF.with_suffix('.json').open('x',encoding='utf8',newline='\n') as f:
        json.dump(main(),f,indent=2,ensure_ascii=False)
        f.write('\n')
