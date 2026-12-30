"""Follow the 23 additions to the model source lists. Read text and JSON only, no model weights."""
from pathlib import Path
from hashlib import sha256
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import requests,re,sys,json
from part11_proof import git,ROOT,HERE,digest,read
name='docs/.vitepress/theme/data/catalog.json'
base='ad67eb2fbf4556eb50a940974fdcfd0a66fa8e3a'
pin='c987d2f06615b6e452a622bc940e21affb74218a'
def modelurls(rows):return {(t['slug'],u['url']):u for t in rows if t['kind']=='model' for u in t['sources']}
before=modelurls(json.loads(git(base,name)));after=modelurls(json.loads(git(pin,name)))
diff=sorted(after.keys()-before.keys())

def retrieve(url):
    if url.startswith('https://github.com/'):
        addr=url.replace('github.com','raw.githubusercontent.com').replace('/blob/','/')
    elif url.startswith('https://huggingface.co/'):
        addr=url.replace('/blob/','/raw/')
    else:addr=url
    with requests.Session() as s:
        s.trust_env=False
        import os
        if os.getenv('HTTPS_PROXY'):s.proxies={'https':os.environ['HTTPS_PROXY']}
        with s.get(addr,timeout=(12,28),stream=True) as r:
            raw=bytearray()
            for part in r.iter_content(chunk_size=65536):
                raw.extend(part)
                if len(raw)>3250000:raise ValueError('oversize')
            return r.status_code,bytes(raw)

SELF=Path(__file__).resolve()
groups={
  'first-edition-review/post-training-revisions-20261227.json':[1],
  'first-edition-review/kernel-move-20261227.json':[4],
  'manifests/family-december-20261228.json':[5,6,8,9,10,12,13,14],
  'first-edition-review/model-texts-20261227.json':[11,16,18,19,22],
  'first-edition-review/mixtral-selected-20261227.json':[15],
  'manifests/mistral-large4-20261229.json':[17],
  'manifests/mistral-five-20261229.json':[20,21]}
sources={i:'research/'+k for k,rows in groups.items() for i in rows}
frozen={k:git(pin,k) for k in sorted(set(sources.values()))}
web={0:'training interventions',2:'new constitution',3:'updating claude',7:'glm-5.4'}

def check(rows):
    assert len(before)==462 and len(after)==485 and before.keys()<=after.keys()
    assert len(rows)==len(diff)==23 and len(sources)==19 and set(web)==set(range(23))-sources.keys()
    for i,((slug,url),r) in enumerate(zip(diff,rows,strict=True)):
        assert (r['slug'],r['url'])==(slug,url) and r['status']==200 and r['bytes']>0
        assert r['title']==after[slug,url]['title']
        assert re.fullmatch('[0-9a-f]{64}',r['sha256'])
        if i in sources:
            assert r['evidence']==sources[i] and r['sha256'].encode() in frozen[sources[i]]
            assert '/blob/'+r['revision']+'/' in url and re.fullmatch('[0-9a-f]{40}',r['revision'])
        else:
            assert r['response']=='html' and 'revision' not in r
    assert [rows[i]['parts'] for i in [12,13]]==[4,5]
    assert all(rows[i]['weights']>0 for i in (12,13))
    assert rows[20]['dimension']==5632 and rows[21]['dimension']==3072
    print(len(set(k[0] for k in diff)),len(rows),'new positions',len(sources),'byte matches')

def probe(i):
    slug,url=diff[i]
    code,raw=retrieve(url)
    assert code==200,(i,code)
    record=dict(url=url,slug=slug,title=after[slug,url]['title'],bytes=len(raw),status=code,sha256=sha256(raw).hexdigest())
    if i in sources:
        assert b'<html' not in raw[:100].lower()
        record.update(revision=url.split('/blob/')[1].split('/')[0],evidence=sources[i])
        if url.endswith('.json'):
            obj=json.loads(raw)
            assert isinstance(obj,dict)
            if i in (12,13):
                parts=set(obj['weight_map'].values())
                assert all(k.endswith('.safetensors') for k in parts)
                record.update(parts=len(parts),weights=len(obj['weight_map']))
            if i in (20,21):record.update(dimension=obj['dim'])
        assert record['sha256'].encode() in frozen[record['evidence']],(i,record['sha256'])
    else:
        assert '<html' in raw[:900].decode('utf8','replace').lower() and web[i] in raw.decode('utf8').lower(),i
        record.update(response='html')
    return record

if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    receipt=SELF.with_suffix('.json')
    if '--collect' in sys.argv:
        assert not receipt.exists()
        with ThreadPoolExecutor(max_workers=3) as pool:
            rows=list(pool.map(probe,range(len(diff))))
        check(rows)
        with receipt.open('x',encoding='utf8',newline='\n') as f:
            json.dump(dict(start=base,author=pin,driver=digest(SELF),rows=rows,
                           captured=datetime.now(timezone.utc).isoformat(timespec='seconds')),f,indent=2,ensure_ascii=False)
            f.write('\n')
    result=read(receipt)
    assert result['start']==base and result['author']==pin and result['driver']==digest(SELF)
    check(result['rows'])
