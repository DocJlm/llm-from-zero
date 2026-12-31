"""Resolve historic download receipts to their fixed source revisions. Never follow the saved redirects."""
from importlib import import_module
from pathlib import Path
from hashlib import sha256
import sys
from part17_reader_zip import read,digest,write
import re,json
from urllib.parse import urlsplit,parse_qs,unquote
from urllib.request import urlopen,Request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from collections import Counter
from io import BytesIO
from zipfile import ZipFile


def collect(raw,source,names,totals):
    found=0
    def check(o):
        nonlocal found
        if isinstance(o,dict):
            for k,v in o.items():
                if isinstance(v,str) and 'Key-Pair-Id=' in v:
                    assert k in ('effective_url','final_url')
                    u=urlsplit(v)
                    assert u.hostname=='us.aws.cdn.hf.co'
                    q=parse_qs(u.query)
                    assert q['user_id']==q['X-Xet-Cas-Uid']==['public']
                    end=datetime.fromtimestamp(int(q['Expires'][0]),timezone.utc)
                    assert end.year==2026 and end.month==10
                    x=urlsplit(o['url'])
                    assert x.netloc=='huggingface.co' and x.scheme=='https' and not x.query and not x.fragment
                    route=x.path.lstrip('/').split('/',4)
                    user,model,verb,commit,filename=route
                    assert verb=='resolve' and re.fullmatch('[0-9a-f]{40}',commit)
                    key=o.get('sha256') or o['identity']['sha256']
                    assert re.fullmatch('[0-9a-f]{64}',key)
                    record=names.setdefault(o['url'],dict(sha256=key,model=user+'/'+model,commit=commit,
                        path=unquote(filename),positions=[]))
                    assert key==record['sha256']
                    record['positions'].append(dict(source=source,field=k,expiry=end.isoformat()))
                    totals[k]+=1
                    found+=1
                else:check(v)
        elif isinstance(o,list):
            for v in o:check(v)
    check(json.loads(raw))
    assert found==raw.count(b'Key-Pair-Id=')
    return found


def metadata(pair):
    name,commit=pair
    link='https://huggingface.co/api/models/'+name+'/revision/'+commit+'?blobs=true'
    req=Request(link,headers={'User-Agent':'textbook-source-check/1'})
    with urlopen(req,timeout=32) as r:
        assert r.status==200 and urlsplit(r.geturl()).netloc=='huggingface.co'
        raw=r.read(2_000_000)
        assert len(raw)<2_000_000
    doc=json.loads(raw)
    assert doc['sha']==commit and doc['id'].lower()==name.lower()
    return {item['rfilename']:item.get('lfs',{}) for item in doc['siblings']}

SELF=Path(__file__).resolve()
OUT=SELF.with_suffix('.json')
projects=import_module('reader-projects-20270101')
git=projects.follow.git
FORMATS=['*.json','*.jsonl','*.txt','*.md','*.yaml','*.yml']


def scan(work):
    _,repo=projects.follow.base.reopen(work)
    tip=projects.TIP
    assert read(work/'revision.json')['candidate']==tip
    def paths(pattern):
        report=git(repo,'grep','--threads=2','-I','-l','-z','-F',pattern,tip,'--',*FORMATS)
        values=report.decode().strip('\0').split('\0')
        assert all(l.startswith(tip+':') for l in values)
        return sorted(l[len(tip)+1:] for l in values)
    names,totals,matched={},Counter(),{}
    for p in paths('Key-Pair-Id='):
        raw=git(repo,'show',tip+':'+p)
        matched[p]=dict(sha256=sha256(raw).hexdigest(),mentions=collect(raw,p,names,totals))
    assert len(matched)==13 and len(names)==30
    assert totals==dict(final_url=49,effective_url=2)
    present=paths(projects.LOCK_SHA)
    assert len(present)==61
    zips={}
    for path,row in read(projects.OUT)['redirect']['packages'].items():
        if not path.startswith('docs/public/'+projects.B):continue
        raw=git(repo,'show',tip+':'+path)
        assert sha256(raw).hexdigest()==row['sha256']
        with ZipFile(BytesIO(raw)) as z:
            hits=[h.filename for h in z.infolist() if projects.LOCK_SHA.encode() in z.read(h)]
            assert len(hits)==75
            zips[path]=dict(mentions=len(hits),kinds=Counter(Path(n).suffix for n in hits))
    wanted=sorted({(r['model'],r['commit']) for r in names.values()})
    assert len(wanted)==13
    with ThreadPoolExecutor(3) as pool:
        inventory=dict(zip(wanted,pool.map(metadata,wanted),strict=True))
    references=[]
    for url,record in sorted(names.items()):
        meta=inventory[record['model'],record['commit']][record['path']]
        assert meta['sha256']==record['sha256'] and meta['size']>0
        references.append(dict(url=url,**record,bytes=meta['size']))
    return dict(script=digest(SELF),reader=tip,formats=FORMATS,matched=matched,
                positions=totals,models=len(wanted),references=references,
                lockDependents=present,archives=zips,redirectReplayed=False,downloadedWeights=False)


def check(result):
    assert result['script']==digest(SELF) and result['reader']==projects.TIP
    assert result['formats']==FORMATS and len(result['matched'])==13 and len(result['lockDependents'])==61
    assert len(result['archives'])==2 and all(v['mentions']==75 for v in result['archives'].values())
    assert not result['redirectReplayed'] and not result['downloadedWeights']
    refs=result['references']
    assert len(refs)==len({z['url'] for z in refs})==30 and len({z['sha256'] for z in refs})==29
    assert len({r['model'] for r in refs})==result['models']==13
    counts=Counter()
    for r in refs:
        u=urlsplit(r['url'])
        assert u.netloc=='huggingface.co' and not u.query and not u.fragment
        assert unquote(u.path)=='/'+r['model']+'/resolve/'+r['commit']+'/'+r['path']
        assert re.fullmatch('[0-9a-f]{64}',r['sha256']) and r['bytes']>0
        for location in r['positions']:
            counts[location['source']]+=1
            assert location['expiry'].startswith('2026-10-')
    assert counts=={p:r['mentions'] for p,r in result['matched'].items()} and sum(counts.values())==51
    assert not projects.selected(json.dumps(result).encode())
    print('verified',len(counts),sum(counts.values()),len(refs),result['models'],flush=True)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    if len(sys.argv)>1 and sys.argv[1]!='--list':
        projects.follow.run.h.b.repo.last.shell()
        result=scan(Path(sys.argv[1]).resolve(strict=True))
        check(result)
        if not OUT.exists():write(OUT,result)
        assert read(OUT)==result
    else:
        report=read(OUT)
        check(report)
        if sys.argv[1:]==['--list']:
            for r in report['references']:print(r['sha256'],r['url'])
