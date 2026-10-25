from pathlib import Path
import json,os,subprocess,hashlib,datetime,urllib.request,urllib.parse,concurrent.futures,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/hunyuan-world-primary-v1';C.mkdir(exist_ok=False)
def save(p,x):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
def sha(b):return hashlib.sha256(b).hexdigest()
save(D/'start.json',{'parent_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),'date':datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'previous_goal_turn':'progress','scope':'HY-World2 report, actual supporting-document reading and adopted-concept analysis; no weights or full models'})
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/rel,p)
env=os.environ.copy();env['HTTPS_PROXY']='http://127.0.0.1:7897'
head_raw=subprocess.check_output(['gh','api','repos/Tencent-Hunyuan/HY-World-2.0/commits/main'],env=env,cwd=R);head=json.loads(head_raw);commit=head['sha']
tree_raw=subprocess.check_output(['gh','api','repos/Tencent-Hunyuan/HY-World-2.0/git/trees/'+commit+'?recursive=1'],env=env,cwd=R);tree=json.loads(tree_raw);assert not tree.get('truncated')
(C/'head.json').write_bytes(head_raw);(C/'tree.json').write_bytes(tree_raw)
files={r['path']:r for r in tree['tree'] if r['type']=='blob'}
save(D/'repository-pin.json',{'repo':'Tencent-Hunyuan/HY-World-2.0','branch':'main','commit':commit,'commit_date':head['commit']['committer']['date'],
    'tree_entries':len(tree['tree']),'prior_commit':'df9988efb87bfc0f4947eb3889411cf957478b06','same_as_prior':commit=='df9988efb87bfc0f4947eb3889411cf957478b06',
    'connector_note':'fetch_file matched old README Git blob; branch search returned names only, so official GitHub API via existing gh used for commit/tree identity'})
targets=[('papers/world2-v1.pdf','https://arxiv.org/pdf/2604.14268v1',None),('papers/world2-v1-abstract.html','https://arxiv.org/abs/2604.14268v1',None)]
for name in ['README.md','DOCUMENTATION.md','hyworld2/panogen/README.md','hyworld2/worldgen/README.md']:
    assert name in files,name
    targets.append(('HY-World-2.0/'+name,'https://raw.githubusercontent.com/Tencent-Hunyuan/HY-World-2.0/'+commit+'/'+name,files[name]['sha']))
def fetch(item):
    rel,url,blob=item;p=C/rel
    try:
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897','http':'http://127.0.0.1:7897'}))
        with opener.open(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading/1.0','Accept-Encoding':'identity'}),timeout=90) as response:
            raw=response.read(96*1024*1024+1);status=response.status;mime=response.headers.get('Content-Type');final=urllib.parse.urlsplit(response.url)
        assert len(raw)<=96*1024*1024
        if p.suffix=='.pdf':assert raw.startswith(b'%PDF')
        if blob:assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==blob
        p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
        row={'path':p.relative_to(R).as_posix(),'url':url,'final_url':urllib.parse.urlunsplit((final.scheme,final.netloc,final.path,'','')),
             'status':status,'content_type':mime,'bytes':len(raw),'sha256':sha(raw),'git_blob':blob,'reading':'downloaded_not_read'}
    except Exception as exc:row={'path':p.relative_to(R).as_posix(),'url':url,'error':str(exc),'reading':'fetch_failed'}
    print(json.dumps({k:row[k] for k in ['path','status','bytes','error'] if k in row},ensure_ascii=False),flush=True);return row
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(fetch,targets))
save(D/'acquisition-v1.json',rows);assert all('error' not in r for r in rows)
print(json.dumps({'downloaded':len(rows),'commit':commit,'reading_credit':0}))
