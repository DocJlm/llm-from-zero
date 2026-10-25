from pathlib import Path
import concurrent.futures,datetime,hashlib,json,os,shutil,subprocess,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/hunyuan-world-history-v1';C.mkdir(exist_ok=False)
def save(p,x):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
save(D/'start.json',{'parent_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),'previous_goal_turn':'progress',
 'date':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'World1, originalWorldMirror andWorldPlay primary history; later revisions separately scoped'})
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    dest=D/'before'/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/rel,dest)
shutil.copyfile(R/'research/hunyuan-world-primary-v1/run-command.py',D/'run-command.py')
papers=[('world1-v2','2507.21809v2'),('mirror-v1','2510.10726v1'),('mirror-v2','2510.10726v2'),('play-v1','2512.14614v1'),('play-v2','2512.14614v2')]
targets=[]
for name,arxiv in papers:
    targets += [(f'papers/{name}.pdf',f'https://arxiv.org/pdf/{arxiv}',None),(f'papers/{name}-abstract.html',f'https://arxiv.org/abs/{arxiv}',None)]
env=os.environ.copy();env['HTTPS_PROXY']='http://127.0.0.1:7897';pins=[]
for repo in ['HunyuanWorld-1.0','HunyuanWorld-Mirror','HY-WorldPlay']:
    headraw=subprocess.check_output(['gh','api',f'repos/Tencent-Hunyuan/{repo}/commits/main'],env=env,cwd=R);head=json.loads(headraw)
    treeraw=subprocess.check_output(['gh','api',f'repos/Tencent-Hunyuan/{repo}/git/trees/{head["sha"]}?recursive=1'],env=env,cwd=R);tree=json.loads(treeraw);assert not tree.get('truncated')
    folder=C/repo;folder.mkdir();(folder/'head.json').write_bytes(headraw);(folder/'tree.json').write_bytes(treeraw)
    blob=next(x['sha'] for x in tree['tree'] if x['path']=='README.md')
    pins.append({'repo':repo,'commit':head['sha'],'date':head['commit']['committer']['date'],'tree_entries':len(tree['tree'])})
    targets.append((repo+'/README.md',f'https://raw.githubusercontent.com/Tencent-Hunyuan/{repo}/{head["sha"]}/README.md',blob))
save(D/'repository-pins.json',pins)
def fetch(item):
    rel,url,blob=item;p=C/rel
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897'}))
    with opener.open(url,timeout=90) as response:raw=response.read(96*1024*1024+1);status=response.status
    assert len(raw)<=96*1024*1024
    if p.suffix=='.pdf':assert raw.startswith(b'%PDF')
    if blob:assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==blob
    p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
    row={'path':p.relative_to(R).as_posix(),'url':url,'status':status,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':blob,'reading':'downloaded_not_read'}
    print(json.dumps({'file':rel,'bytes':len(raw)}),flush=True);return row
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(fetch,targets))
save(D/'acquisition-v1.json',rows)
save(D/'paper-identities.json',{'checked_on':'2026-10-25','versions':papers,'history':[
 {'id':'2507.21809','v1':'2025-07-29','v2':'2025-08-13','latest_verified':'v2'},
 {'id':'2510.10726','v1':'2025-10-12','v2':'2026-08-02','latest_verified':'v2'},
 {'id':'2512.14614','v1':'2025-12-16','v2':'2026-06-09','latest_verified':'v2'}],
 'rule':'later revisions and current README cannot be automatically attributed to original release or April2026World2 experiments'})
print(json.dumps({'downloaded':len(rows),'reading_credit':0,'weights_downloaded':0}))
