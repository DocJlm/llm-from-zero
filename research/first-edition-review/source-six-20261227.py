"""Add new cited positions to the existing author coverage, also check the new inline links."""
from collections import defaultdict
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urldefrag
import json
import re
import requests
import subprocess
import time
from part17_reader_zip import HERE,ROOT,read,write,digest

prior=import_module('revised-links-20261227')
sweep=prior.prior
SELF=Path(__file__).resolve()
BEFORE='0f64f96b9104e2e8f541080a98f417ed9e153d45'
PREVIOUS=prior.SELF.with_suffix('.json')
PIN='233618d55ba2418399755f67bde73d3ec8853f01'


def html_urls(name):
    def urls(version):
        raw=subprocess.check_output(['git','show',version+':'+name],cwd=ROOT).decode()
        return set(re.findall(r'\]\((https://[^)\s]+)\)',raw))
    return sorted(urls(PIN)-urls(BEFORE))


def check():
    original=read(prior.OLD)
    retries=read(prior.FOLLOW)
    added=read(PREVIOUS)
    assert retries['sweep']==digest(prior.OLD) and added['previous']==digest(prior.FOLLOW)
    previous=subprocess.check_output(['git','show',BEFORE+':docs/.vitepress/theme/data/catalog.json'],cwd=ROOT)
    assert prior.sha256(previous).hexdigest()==added['catalog']
    old={p['id']:p for p in json.loads(previous)}
    keys=defaultdict(list)
    inline={}
    for p in read(sweep.CATALOG):
        if p['kind']!='model':continue
        before=old[p['id']]['sources']
        assert p['sources'][:len(before)]==before
        for s in p['sources']:
            keys[urldefrag(s['url']).url].append(p['id'])
        if len(before)!=len(p['sources']):
            inline[p['slug']]=html_urls('docs/zh-cn/'+p['slug']+'.md')
    assert len(inline)==4 and sum(len(v) for v in keys.values())==473
    previous={r['url'] for r in original['records']+added['new']}
    assert previous<keys.keys()
    new=keys.keys()-previous
    assert len(new)==6
    urls=sorted(new|{urldefrag(link).url for row in inline.values() for link in row})
    results=[]
    with TemporaryDirectory(dir=ROOT/'.references',prefix='added-six-') as tiny,requests.Session() as client:
        client.headers['User-Agent']='llm-from-zero source link verification/1.0'
        for url in urls:
            for attempt in range(3):
                r=sweep.probe(client,url,Path(tiny),limit=393216,tag='-title-'+str(attempt))
                if r['outcome']=='html_title':break
                time.sleep(3)
            print(r['outcome'],r.get('status'),r.get('title'),flush=True)
            assert r['outcome']=='html_title' and r['final'].rstrip('/')==url.rstrip('/'),url
            results.append(dict(r,citedBy=keys.get(url,[])))
    assert not Path(tiny).exists()
    return dict(source=PIN,driver=digest(SELF),previous=digest(PREVIOUS),catalog=digest(sweep.CATALOG),
                inline=inline,added=sorted(new),checked=results,temporaryRemoved=True)


def verify(root):
    first=read(prior.OLD)
    follow=read(prior.FOLLOW)
    earlier=read(PREVIOUS)
    latest=read(SELF.with_suffix('.json'))
    assert latest['driver']==digest(SELF) and latest['previous']==digest(PREVIOUS)
    assert follow['sweep']==digest(prior.OLD) and earlier['previous']==digest(prior.FOLLOW)
    assert latest['catalog']==digest(sweep.CATALOG)
    for row in follow['retries']:
        assert first['records'][row['position']]['url']==row['retry']['url']
        first['records'][row['position']]=row['retry']
    first['records'].extend(earlier['new'])
    first['records'].extend(r for r in latest['checked'] if r['url'] in latest['added'])
    first.update(urls=len(first['records']),catalog_sha256=latest['catalog'])
    assert first['urls']==458
    output=sweep.verify_rendered(root,report=first)
    assert output['placements']==473
    for slug,links in latest['inline'].items():
        html=(root/'zh-cn'/(slug+'.html')).read_text('utf8')
        assert all(('href="'+u+'"') in html for u in links)
    return output


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    path=SELF.with_suffix('.json')
    assert not path.exists()
    write(path,check())
