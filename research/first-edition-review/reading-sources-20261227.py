"""Verify the latest paper bibliography without caching articles or attributing new reading credit."""
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from importlib import import_module
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import time
from urllib.parse import urldefrag,urlsplit
import requests
from part17_reader_zip import ROOT,HERE,read,write,digest

SELF=Path(__file__).resolve()
PIN='f9b707b290253c8527f622232f9c0a6c60fc8e2b'
earlier=import_module('source-six-20261227')
links=earlier.sweep
REVIEWS=[earlier.prior.OLD,earlier.prior.FOLLOW,earlier.PREVIOUS,earlier.SELF.with_suffix('.json')]
OK={'html_title','html_prefix_without_title','pdf_prefix'}


def shared():
    a,b,c,d=map(read,REVIEWS)
    assert b['sweep']==digest(REVIEWS[0]) and c['previous']==digest(REVIEWS[1]) and d['previous']==digest(REVIEWS[2])
    assert d['catalog']==digest(links.CATALOG)
    for r in b['retries']:
        assert a['records'][r['position']]['url']==r['retry']['url']
        a['records'][r['position']]=r['retry']
    combined=a['records']+c['new']+[r for r in d['checked'] if r['url'] in d['added']]
    assert all(r.get('status') in (200,206) and r['outcome'] in OK for r in combined)
    assert len(combined)==len({r['url'] for r in combined})==458
    return {r['url']:r for r in combined}


def records():
    pages={}
    by_url=defaultdict(list)
    for page in read(links.CATALOG):
        if page['kind']!='paper':continue
        slug=page['slug']
        assert slug not in pages
        pages[slug]=page
        for i,url in enumerate([page['originalUrl']]+[s['url'] for s in page['sources']]):
            assert url.startswith('https://') and not urlsplit(url).username
            key=urldefrag(url).url
            assert not re.search(r'\.(mp3|mp4|mid|midi|wav|flac|mov|zip|safetensors|bin|pth)$',urlsplit(key).path,re.I)
            by_url[key].append((slug,i))
    assert len(pages)==152 and len(by_url)==454
    assert sum(map(len,by_url.values()))==614
    return pages,by_url


def probe(group,folder):
    host,items=group
    results=[]
    with requests.Session() as client:
        client.headers['User-Agent']='llm-from-zero paper source link check/1.0'
        for url in items:
            r=links.probe(client,url,folder)
            if r['outcome']=='html_prefix_without_title':
                time.sleep(3.2 if host=='arxiv.org' else .6)
                r['title_check']=links.probe(client,url,folder,limit=393216,tag='-title')
            results.append(r)
            if r['outcome'] not in OK:
                print('check',host,r['outcome'],url[:107],flush=True)
            time.sleep(3.2 if host=='arxiv.org' else .8)
    print(host,len(results),flush=True)
    return results


def main():
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()==PIN
    dest=SELF.with_suffix('.json')
    assert not dest.exists()
    pages,citations=records()
    known=shared()
    common=sorted(known.keys()&citations.keys())
    unique=sorted(citations.keys()-known.keys())
    assert len(common)==260 and len(unique)==194
    groups=defaultdict(list)
    for key in unique:groups[urlsplit(key).hostname].append(key)
    new={}
    with TemporaryDirectory(dir=ROOT/'.references',prefix='papers-check-') as tmp:
        with ThreadPoolExecutor(max_workers=4) as pool:
            jobs=sorted(groups.items(),key=lambda r:-len(r[1]))
            for batch in pool.map(lambda g:probe(g,Path(tmp)),jobs):
                for row in batch:new[row['url']]=row
    assert not Path(tmp).exists() and sorted(new)==unique
    originals={urldefrag(p['originalUrl']).url for p in pages.values()}
    sources={urldefrag(r['url']).url for p in pages.values() for r in p['sources']}
    assert originals|sources==citations.keys() and len(originals)==150 and len(sources)==423
    all_rows={**known,**new}
    outcomes=Counter(all_rows[k]['outcome'] for k in citations)
    result=dict(input=PIN,driver=digest(SELF),probe=digest(Path(links.__file__)),catalog=digest(links.CATALOG),
                inherited={f.name:digest(f) for f in REVIEWS},matched=len(common),added=len(new),
                papers=len(pages),originalURLs=len(originals),sourceURLs=len(sources),distinct=len(citations),
                counts=outcomes,records=[new[key] for key in unique],temporaryRemoved=True)
    write(dest,result)
    print(dict(outcomes),flush=True)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    main()
