"""Revisit the two immutable revisions behind each changed directory. No weights or media."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from urllib.parse import quote
import json
import subprocess
import time
import requests
from part17_reader_zip import ROOT, HERE, read, write, digest

SELF = Path(__file__).resolve()
CHECK = import_module('model-artifacts-20261227')
INPUT = HERE/'model-artifacts-20261227.json'
PIN = '719033151e8ddd0f035b3b94b7dca1eda3e5cdbb'
CATALOG = 'docs/.vitepress/theme/data/catalog.json'


def listing(service, repo, path, point):
    revision = point['revision']
    assert CHECK.OID.fullmatch(revision)
    if service == 'github':
        location = 'repos/'+repo+'/contents'+('/'+quote(path,safe='/') if path else '')
        entries = CHECK.github(location+'?ref='+revision)
        assert isinstance(entries,list) and 0 < len(entries) < 1000
        assert all(e['path'].rpartition('/')[0]==path and CHECK.OID.fullmatch(e['sha']) for e in entries)
        items = sorted([r['path'],r['sha'],r['type']] for r in entries)
        files = {e['path']:dict(id=e['sha'],kind=e['type'],size=e['size']) for e in entries}
    else:
        assert service=='models' and not path
        response = requests.get('https://huggingface.co/api/models/'+repo+'/revision/'+revision,
                                params={'blobs':'true'},timeout=(10,35),
                                headers={'User-Agent':'llm-from-zero public citation checks/1.0'})
        response.raise_for_status()
        data = response.json()
        assert data['sha']==revision and data['id']==point['id']
        entries = data['siblings']
        items = sorted([e['rfilename'],e.get('blobId'),e.get('size')] for e in entries)
        files = {e['rfilename']:dict(id=e['blobId'],kind='file',size=e['size'],
                                        **({'lfs':e['lfs']['sha256']} if 'lfs' in e else {})) for e in entries}
    assert all(CHECK.OID.fullmatch(v['id']) and isinstance(v['size'],int) for v in files.values())
    assert len(files)==len(items)==point['listed']
    assert sha256(json.dumps(items).encode()).hexdigest()==point['listingSHA256']
    return files


def compare(service,repo,path,point):
    for retry in range(3):
        try:
            result = listing(service,repo,path,point)
            time.sleep(.65)
            return result
        except (requests.RequestException,subprocess.TimeoutExpired,ValueError) as exc:
            if retry==2:raise
            print(repo,point['revision'][:8],type(exc).__name__,flush=True)
            time.sleep(3*(retry+1))


def against(source, pages):
    service,repo,kind,ref,path = CHECK.parse(source['url'])
    assert kind == 'tree' and path==source['path'] and ref==source['ref']
    refs = {}
    for key,index in source['uses']:
        page = pages[key]
        assert page['sources'][index]['url'].split('#')[0] == source['url']
        article = 'docs/zh-cn/'+page['slug']+'.md'
        refs[key]=dict(position=index,article=article,sha256=sha256(subprocess.check_output(
                       ['git','show',PIN+':'+article],cwd=ROOT)).hexdigest())
    a,b = [compare(service,repo,path,source[key]) for key in ('fixed','current')]
    changes = {}
    counts = Counter()
    for k in sorted(a.keys()|b.keys()):
        if k not in a:status='added'
        elif k not in b:status='removed'
        elif a[k]==b[k]:status='same'
        else:status='changed'
        counts[status]+=1
        if status!='same':
            changes[k]=dict(status=status,old=a.get(k),later=b.get(k))
    assert changes and counts['same']+counts['changed']+counts['removed']==len(a)
    assert counts['same']+counts['changed']+counts['added']==len(b)
    return dict(url=source['url'],repo=repo,service=service,path=path,uses=refs,
                old=source['fixed']['revision'],later=source['current']['revision'],
                oldListing=source['fixed']['listingSHA256'],laterListing=source['current']['listingSHA256'],
                counts=counts,differences=changes)


def main():
    rows = [r for r in read(INPUT)['records'] if r['kind']=='tree' and r['comparison']=='changedEntry']
    assert len(rows)==27
    data = subprocess.check_output(['git','show',PIN+':'+CATALOG],cwd=ROOT)
    pages = {r['id']:r for r in json.loads(data) if r['kind']=='model'}
    assert len(pages)==103
    counts = Counter()
    result = []
    for i,source in enumerate(rows):
        item = against(source,pages)
        counts.update(item['counts'])
        print(i,item['repo'],dict(item['counts']),', '.join(list(item['differences'])[:6]),flush=True)
        result.append(item)
    assert len({name for r in result for name in r['uses']}) == 20
    record = dict(pin=PIN,prior=digest(INPUT),driver=digest(SELF),catalog=sha256(data).hexdigest(),
                  pages=20,uses=sum(len(r['uses']) for r in result),counts=counts,
                  scope='GitHub immediate children and Hugging Face full file listings at two revisions',
                  records=result)
    print(dict(counts),flush=True)
    out=SELF.with_suffix('.json')
    if not out.exists():write(out,record)
    assert read(out)==record


if __name__=='__main__':
    if not __debug__: raise RuntimeError('Enable assertions')
    main()
