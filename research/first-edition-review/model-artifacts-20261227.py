"""Resolve cited repositories, pinned revisions and paths without downloading weights."""
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import time
from urllib.parse import urldefrag,urlsplit,unquote,quote
import requests

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
PIN='ad67eb2fbf4556eb50a940974fdcfd0a66fa8e3a'
CATALOG='docs/.vitepress/theme/data/catalog.json'
OID=re.compile('[a-f0-9]{40}')


def digest(data):
    return sha256(data).hexdigest()


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def parse(url):
    parts=urlsplit(url)
    if parts.hostname not in {'huggingface.co','github.com'}:
        return None
    assert parts.scheme=='https' and not parts.query and not parts.username
    fields=unquote(parts.path).strip('/').split('/')
    assert not set(fields).intersection({'..','.'})
    service='github' if parts.hostname=='github.com' else 'models'
    if service=='models' and fields[0]=='datasets':
        service='datasets'
        fields=fields[1:]
    if len(fields)<4 or fields[2] not in ('blob','tree'):
        return None
    org,name,kind,ref,*path=fields
    assert all(re.fullmatch('[A-Za-z0-9_.-]+',i) for i in (org,name,ref))
    assert kind=='tree' or path
    if not OID.fullmatch(ref):
        assert service=='github' and ref in ('v4.24.0','v4.57.3')
    return service,org+'/'+name,kind,ref,'/'.join(path)


def github(endpoint,as_sha=False):
    accept='application/vnd.github.sha' if as_sha else 'application/vnd.github+json'
    args=['gh','api','-H','Accept: '+accept,endpoint]
    result=subprocess.run(args,capture_output=True,timeout=65)
    if result.returncode:
        match=re.search(rb'HTTP (\d{3})',result.stderr)
        raise ValueError('HTTP '+match[1].decode() if match else 'gh transport')
    if as_sha:
        value=result.stdout.decode().strip()
        if not OID.fullmatch(value):
            raise ValueError('unresolved revision')
        return value
    return json.loads(result.stdout)


def gh_entry(source,repo,ref,kind,path):
    prefix='repos/'+repo
    rev=github(prefix+'/commits/'+ref,True)
    assert not OID.fullmatch(ref) or rev==ref
    location=prefix+'/contents'+('/'+quote(path,safe='/') if path else '')
    result=github(location+'?ref='+rev)
    if kind=='tree':
        assert isinstance(result,list) and result
        assert all(r['path'].rpartition('/')[0]==path and OID.fullmatch(r['sha']) for r in result)
        items=sorted([r['path'],r['sha'],r['type']] for r in result)
        return dict(revision=rev,listed=len(items),listingSHA256=digest(json.dumps(items).encode()))
    assert kind=='blob' and result['type']=='file' and result['path']==path
    assert OID.fullmatch(result['sha']) and isinstance(result['size'],int)
    return dict(revision=rev,blob=result['sha'],size=result['size'])


def hf_entry(source,repo,ref,kind,path):
    url='https://huggingface.co/api/'+source+'/'+repo
    if ref!='HEAD':
        url+='/revision/'+ref
    r=requests.get(url,params={'blobs':'true'},timeout=(10,35),
                   headers={'User-Agent':'llm-from-zero public citation checks/1.0'})
    if r.status_code!=200:
        raise ValueError('HTTP '+str(r.status_code))
    response=r.json()
    rev=response['sha']
    assert OID.fullmatch(rev) and (ref=='HEAD' or rev==ref)
    listing=response['siblings']
    files={v['rfilename']:v for v in listing}
    assert len(files)==len(listing)>0
    result=dict(revision=rev,id=response['id'])
    if kind=='tree':
        assert not path
        items=sorted([k,v.get('blobId'),v.get('size')] for k,v in files.items())
        return dict(result,listed=len(items),listingSHA256=digest(json.dumps(items).encode()))
    if path not in files:
        raise ValueError('path missing')
    item=files[path]
    assert OID.fullmatch(item['blobId']) and isinstance(item['size'],int)
    return dict(result,blob=item['blobId'],size=item['size'])


def call(key):
    service,repo,ref,kind,path=key
    fetch=gh_entry if service=='github' else hf_entry
    errors=[]
    for attempt in range(2):
        try:
            value=fetch(service,repo,ref,kind,path)
            return dict(at=stamp(),**value,errors=errors)
        except (requests.RequestException,subprocess.TimeoutExpired,KeyError,ValueError) as e:
            message=str(e) if type(e)==ValueError else type(e).__name__
            errors.append(message)
            if message in ('HTTP 404','HTTP 401','path missing','HTTP 403','HTTP 429'):
                break
            time.sleep(3)
    return dict(at=stamp(),errors=errors)


def audit(batch):
    previous={}
    rows=[]
    for i,(url,parts,refs) in enumerate(batch,1):
        service,repo,kind,pin,path=parts
        def get(revision):
            key=(service,repo,revision,kind,path)
            if key not in previous:
                previous[key]=call(key)
                time.sleep(0.65 if service=='github' else 0.95)
            return previous[key]
        frozen=get(pin)
        head=get('HEAD') if 'revision' in frozen else {}
        state='unresolved'
        if 'revision' in frozen and 'revision' in head:
            field='blob' if kind=='blob' else 'listingSHA256'
            if frozen['revision']==head['revision']:
                assert frozen[field]==head[field]
                state='sameRevision'
            else:
                state='sameEntry' if frozen[field]==head[field] else 'changedEntry'
        elif 'revision' in frozen:
            state='headUnavailable'
        rows.append(dict(url=url,uses=refs,kind=kind,ref=pin,path=path,source=service,
                         fixed=frozen,current=head,comparison=state))
        if i%10==0 or state in ('unresolved','headUnavailable'):
            print(service,i,len(batch),state,frozen['errors'],head.get('errors'),flush=True)
    return rows


def main():
    raw=subprocess.check_output(['git','show',PIN+':'+CATALOG],cwd=ROOT)
    citations=defaultdict(list)
    for p in json.loads(raw):
        if p['kind']!='model':
            continue
        for n,v in enumerate(p['sources']):
            url=urldefrag(v['url']).url
            if parse(url):
                citations[url].append([p['id'],n])
    groups=[[],[]]
    for url,refs in sorted(citations.items()):
        parsed=parse(url)
        groups[int(parsed[0]=='github')].append((url,parsed,refs))
    assert list(map(len,groups))==[114,95]
    assert sum(len(v) for v in citations.values())==216
    assert sum(len(v) for u,v in citations.items() if OID.fullmatch(parse(u)[3]))==212
    started=stamp()
    with ThreadPoolExecutor(max_workers=2) as pool:
        rows=[r for chunk in pool.map(audit,groups) for r in chunk]
    status=Counter(r['comparison'] for r in rows)
    print(len(rows),status,flush=True)
    record=dict(input=PIN,catalog=digest(raw),driver=digest(SELF.read_bytes()),start=started,finish=stamp(),
                urls=len(rows),positions=sum(len(r['uses']) for r in rows),summary=status,records=rows)
    with SELF.with_suffix('.json').open('x',encoding='utf8') as stream:
        json.dump(record,stream,ensure_ascii=False,indent=2)
        stream.write('\n')


if __name__=='__main__':
    if not __debug__: raise RuntimeError('Enable assertions')
    main()
