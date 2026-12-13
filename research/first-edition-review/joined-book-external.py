"""Check the external anchor placements added since the last full source survey."""
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlsplit

import fitz
import requests

from part17_reader_zip import HERE,ROOT,digest,read,write

audit = import_module('reader-fragment-review')
scan = audit.scan
prior = HERE/'reader-links-evidence.json'
current = read(HERE/'graph-paths-checked.json')
manifest = read(ROOT/'research/manifests/attention-versions-20261213.json')
files = {v['url']:v for v in manifest['files'].values()}
git_url = 'https://github.com/datawhalechina/all-in-rag/blob/583a61b09869bc3afc4552289171f6ec188f2c76/code/C9/rag_modules/graph_rag_retrieval.py'
acl = 'https://aclanthology.org/P02-1040.pdf'
html = {'https://www.sqlite.org/lang_select.html':b'SELECT',
        'https://github.com/datawhalechina/easy-vibe':b'datawhalechina/easy-vibe',
        git_url:b'graph_rag_retrieval.py',manifest['proceedings']:b'Attention is All you Need'}


def get(url, proxy):
    assert url in {*files,*html,acl} and scan.public(url)
    info = dict(time=datetime.now(timezone.utc).isoformat(timespec='seconds'),url=url)
    try:
        with requests.Session() as session:
            session.trust_env=False
            if proxy:
                session.proxies.update(https=proxy)
            session.headers.update({'User-Agent':'llm-from-zero textbook citation checker/1.0'})
            with session.get(url, timeout=(10,35), stream=True, allow_redirects=False) as response:
                info.update(status=response.status_code,content_type=response.headers.get('Content-Type','').split(';')[0])
                if response.status_code!=200:
                    return info
                raw=bytearray()
                for chunk in response.iter_content(65536):
                    raw.extend(chunk)
                    if len(raw) > 6<<20:
                        raise ValueError('unexpected response length')
                data=bytes(raw)
                info.update(bytes=len(data),sha256=sha256(data).hexdigest())
    except requests.RequestException as error:
        info.update(error=type(error).__name__)
        return info
    if url in html:
        info.update(marker=html[url].decode(),found=html[url].lower() in data.lower())
    else:
        info.update(pdf=data.startswith(b'%PDF'))
        if info['pdf']:
            with fitz.open(stream=data,filetype='pdf') as pdf:
                info.update(pages=len(pdf),markers=[' '.join(p.get_text().split()) for p in pdf])
            if url in files:
                info['same_pdf']=info['sha256']==files[url]['sha256']
    return info


def run(work,proxy):
    previous=Counter((*audit.update(x['url'],f),p) for x in read(prior)['records'] for p,f in x['uses'])
    changes=[]
    for mode in ('normal','pages'):
        assert digest(work/(mode+'-preview.json'))==read(HERE/'graph-paths-index.json')['localPreview'][mode]
        links=scan.links(work,mode,read(scan.CAT))
        now=Counter((url,f,p) for url,uses in links.items() if not scan.own(url) for p,f in uses)
        assert now.total()==current[mode]['external_placements']
        assert not previous-now
        changes.append(now-previous)
    added=changes[0]
    assert added==changes[1] and added.total()==28
    addresses=sorted(set(url for url,f,p in added))
    assert set(addresses)=={*files,*html,acl}
    details=[]
    for url in addresses:
        entry=get(url,proxy)
        entries=sorted([dict(anchor=f,page=p,count=count) for (u,f,p),count in added.items() if u==url],
                       key=lambda r:(r['page'],r['anchor']))
        entry.update(uses=entries)
        fragments=sorted(set(r['anchor'] for r in entries if r['anchor']))
        if url==git_url:
            rel='code/C9/rag_modules/graph_rag_retrieval.py'
            graph=read(ROOT/'research/manifests/datawhalechina--all-in-rag.json')
            source=ROOT/'.references'/graph['repository']/rel
            fixed=next(r for r in graph['files'] if r['path']==rel)
            assert graph['commit'] in url and digest(source)==fixed['sha256']
            lines=source.read_text('utf8').splitlines()
            entry['fixed_sha256']=digest(source)
            entry['lines']=len(lines)
            for token in fragments:
                match=re.fullmatch(r'L(\d+)-L(\d+)',token)
                start,stop=map(int,match.groups())
                assert 1<=start<=stop<=len(lines)
                assert all(any(t in l for l in lines[start-1:stop]) for t in ('ORDER BY relevance DESC','LIMIT 20'))
        elif url in files or url==acl:
            numbers=sorted({int(f.removeprefix('page=')) for f in fragments})
            text=entry.pop('markers',[])
            if url in files:
                ref=ROOT/files[url]['cache_path']
                assert digest(ref)==files[url]['sha256']
                with fitz.open(ref) as pdf:
                    assert all(1<=n<=len(pdf) and pdf[n-1].get_text().strip() for n in numbers)
            if text:
                assert all(1<=n<=len(text) and text[n-1] for n in numbers)
                if url==acl:
                    assert len(text)==8 and 'unigram precision' in text[1] and 'brevity penalty' in text[4]
            entry['page_targets']=numbers
        else:
            assert not fragments
        details.append(entry)
        print(urlsplit(url).netloc,entry.get('status'),entry.get('bytes'),entry.get('error'),entry.get('found',entry.get('same_pdf')),flush=True)
        time.sleep(3.5 if urlsplit(url).netloc=='arxiv.org' else 1.4)
    report=dict(commit=current['commit'],driver=digest(Path(__file__)),baseline=digest(prior),
                prior_placements=previous.total(),added_placements=added.total(),
                scope='External link delta only. Numeric fragments checked against files, not viewer scroll positions.',
                observations=details)
    write(HERE/'graph-paths-external.json',report)


if __name__=='__main__':
    assert __debug__
    run(Path(sys.argv[1]),sys.argv[2] if len(sys.argv)>2 else None)
