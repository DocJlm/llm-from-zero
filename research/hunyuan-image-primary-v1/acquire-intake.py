from pathlib import Path
import urllib.request,urllib.error,urllib.parse,hashlib,json,concurrent.futures,gzip,datetime
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-image-primary-v1'
def save(name,obj):
    with (D/name).open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def fetch(pair):
    name,url=pair;p=C/name;assert not p.exists(),p
    try:
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897','http':'http://127.0.0.1:7897'}))
        with opener.open(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading/1.0','Accept-Encoding':'identity'}),timeout=90) as res:
            data=res.read(96*1024*1024+1);status=res.status;final=res.url;mime=res.headers.get('Content-Type')
        assert len(data)<=96*1024*1024
        if name.endswith('.pdf'):assert data.startswith(b'%PDF'),(name,mime)
        p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
        final_parts=urllib.parse.urlsplit(final)
        safe_final=urllib.parse.urlunsplit((final_parts.scheme,final_parts.netloc,final_parts.path,'',''))
        return {'path':p.relative_to(R).as_posix(),'url':url,'final_url':safe_final,'redirect_query_omitted':bool(final_parts.query),'status':status,'content_type':mime,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'reading':'downloaded_not_read'}
    except Exception as e:return {'path':p.relative_to(R).as_posix(),'url':url,'error':str(e),'reading':'fetch_failed'}
def batch(targets):
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(fetch,targets))
    for row in rows:print(json.dumps({k:row[k] for k in ['path','status','bytes','error'] if k in row},ensure_ascii=False),flush=True)
    return rows
def read(p):
    b=p.read_bytes();return json.loads(gzip.decompress(b) if b.startswith(b'\x1f\x8b') else b)
if __name__=='__main__':
    repos={'dit':'Tencent-Hunyuan/HunyuanDiT','image21':'Tencent-Hunyuan/HunyuanImage-2.1','image30':'Tencent-Hunyuan/HunyuanImage-3.0'}
    rows=batch([(key+'/head.json','https://api.github.com/repos/'+repo+'/commits/main') for key,repo in repos.items()])
    save('acquisition-heads.json',rows);assert all('error' not in r for r in rows)
    identities={key:{'repo':repo,'sha':read(C/key/'head.json')['sha']} for key,repo in repos.items()}
    targets=[]
    for key,obj in identities.items():
        base='https://raw.githubusercontent.com/'+obj['repo']+'/'+obj['sha']+'/'
        targets.extend([(key+'/tree.json','https://api.github.com/repos/'+obj['repo']+'/git/trees/'+obj['sha']+'?recursive=1'),(key+'/README.md',base+'README.md'),(key+'/LICENSE'+('.txt' if key=='dit' else ''),base+'LICENSE'+('.txt' if key=='dit' else ''))])
    targets.extend([('papers/dit-abs-v1.html','https://arxiv.org/abs/2405.08748v1'),('papers/dit-v1.pdf','https://arxiv.org/pdf/2405.08748v1'),('papers/image30-abs-v3.html','https://arxiv.org/abs/2509.23951v3'),('papers/image30-v3.pdf','https://arxiv.org/pdf/2509.23951v3')])
    rows+=batch(targets)
    save('acquisition-intake.json',{'retrieved_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'identities':identities,'sources':rows,'weights_downloaded':False,'upstream_executed':False,'all_downloads_initially_unread':True})
    print(identities)
