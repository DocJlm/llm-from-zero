"""Join the earlier URL sweep and its retry evidence to five new sources on rendered pages."""
from collections import defaultdict
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urldefrag
import json
import sys
import requests

prior=import_module('model-source-links')
SELF=Path(__file__).resolve()
HERE=SELF.parent
OLD=HERE/'model-source-links-20261227.json'
FOLLOW=HERE/'model-endpoints-20261227.json'


def read(p):
    return json.loads(p.read_bytes())


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def check(work):
    first=read(OLD)
    replay=read(FOLLOW)
    assert replay['sweep']==digest(OLD)
    for row in replay['retries']:
        item=first['records'][row['position']]
        assert item['url']==row['retry']['url']
        first['records'][row['position']]=row['retry']
    assert all(r.get('status') in (200,206) for r in first['records'])
    keys=defaultdict(list)
    for article in read(prior.CATALOG):
        if article['kind']=='model':
            for source in article['sources']:
                url=urldefrag(source['url']).url
                keys[url].append(article['id'])
    entries={r['url']:r for r in first['records']}
    assert entries.keys()<keys.keys()
    new=sorted(keys.keys()-entries.keys())
    assert len(new)==5 and len(keys)==452
    extra=[]
    with TemporaryDirectory(dir=prior.ROOT/'.references',prefix='source-five-') as tiny, requests.Session() as client:
        client.headers['User-Agent']='llm-from-zero source link verification/1.0'
        for key in new:
            row=prior.probe(client,key,Path(tiny),limit=393216,tag='-title')
            print(key,row['outcome'],row.get('status'),row.get('title'),flush=True)
            assert row['outcome']=='html_title' and row['final'].rstrip('/')==key.rstrip('/')
            extra.append(dict(row,citedBy=keys[key]))
    assert not Path(tiny).exists()
    previous=dict(first,catalog_sha256=digest(prior.CATALOG),records=first['records']+extra,urls=len(keys))
    site,=work.glob('pages-*')
    info=read(work/'build.json')
    assert not info['uploaded'] and info['manifest']==digest(site/'manifest.json')
    rendered=prior.verify_rendered(site/'pages',report=previous)
    assert rendered['placements']==sum(map(len,keys.values()))==467
    return dict(input=info['source'],manifest=info['manifest'],driver=digest(SELF),previous=digest(FOLLOW),
                 catalog=digest(prior.CATALOG),rendered=rendered,new=extra,temporaryRemoved=True)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    report=check(Path(sys.argv[1]).resolve(strict=True))
    with SELF.with_suffix('.json').open('x',encoding='utf8') as f:
        json.dump(report,f,ensure_ascii=False,indent=2)
        f.write('\n')
