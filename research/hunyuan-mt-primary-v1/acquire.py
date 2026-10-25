from pathlib import Path
import concurrent.futures,datetime,hashlib,json,os,subprocess,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/hunyuan-mt-primary-v1'
env=os.environ.copy();env['HTTPS_PROXY']='http://127.0.0.1:7897'
opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897'}))
def sha(raw):return hashlib.sha256(raw).hexdigest()
def save(name,raw,url,kind,extra=None):
    p=C/name;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(raw)
    return {'path':p.relative_to(R).as_posix(),'bytes':len(raw),'sha256':sha(raw),'url':url,'kind':kind,**(extra or {})}
def gh(endpoint):
    p=subprocess.run(['gh','api',endpoint],env=env,capture_output=True,check=True)
    return json.loads(p.stdout)
def url(url):
    with opener.open(url,timeout=45) as response:return response.read()
def repository(name):
    full='Tencent-Hunyuan/'+name;meta=gh('repos/'+full);commit=gh('repos/'+full+'/commits/'+meta['default_branch']);tree=gh('repos/'+full+'/git/trees/'+commit['commit']['tree']['sha']+'?recursive=1')
    assert not tree.get('truncated');short={'full_name':meta['full_name'],'id':meta['id'],'default_branch':meta['default_branch'],'html_url':meta['html_url'],
        'commit':commit['sha'],'tree':commit['commit']['tree']['sha'],'date':commit['commit']['committer']['date']}
    records=[save('metadata/'+name+'-identity.json',(json.dumps(short,ensure_ascii=False,indent=2)+'\n').encode(),'https://api.github.com/repos/'+full,'metadata'),
             save('metadata/'+name+'-tree.json',(json.dumps(tree,ensure_ascii=False,indent=2)+'\n').encode(),'https://api.github.com/repos/'+full+'/git/trees/'+short['tree']+'?recursive=1','metadata')]
    by={x['path']:x for x in tree['tree'] if x['type']=='blob'}
    # Initial reading scope: top-level introductions/licenses and the new benchmark's own README.
    selected=[p for p in ['README.md','README_CN.md','License.txt','LICENSE','LICENSE.txt','IFMTBench/README.md'] if p in by]
    for path in selected:
        address=f'https://raw.githubusercontent.com/{full}/{short["commit"]}/{path}';raw=url(address)
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==by[path]['sha']
        records.append(save('repos/'+name+'/'+path,raw,address,'repository_file',{'repository':full,'commit':short['commit'],'git_blob':by[path]['sha']}))
    print(json.dumps({'repository':full,'commit':short['commit'],'files_cached':len(selected)},ensure_ascii=False),flush=True)
    return {'identity':short,'selected_files':selected,'tree_blob_count':len(by)},records
repos=[];files=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    for result,records in pool.map(repository,['Hunyuan-MT','Hy-MT','Hy-MT2']):repos.append(result);files+=records
papers=[('2509.05209v2','Hunyuan-MT'),('2512.24092v1','HY-MT1.5'),('2605.22064v2','Hy-MT2')]
def paper(item):
    version,title=item;address='https://arxiv.org/pdf/'+version;raw=url(address);assert raw.startswith(b'%PDF-')
    records=[save('papers/'+version+'.pdf',raw,address,'paper_pdf',{'version':version,'title':title,'reading_status':'not_read_at_acquisition'})]
    address='https://arxiv.org/abs/'+version;raw=url(address);records.append(save('papers/'+version+'.html',raw,address,'paper_metadata',{'version':version}))
    print(json.dumps({'paper':version,'cached':True}),flush=True);return records
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    for records in pool.map(paper,papers):files+=records
result={'date':datetime.datetime.now(datetime.timezone.utc).isoformat(),'repositories':repos,'files':files,'scope':'Sources and metadata only; acquisition grants no reading credit; no weights or dependency installs'}
(D/'acquisition.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'passed':True,'repositories':len(repos),'files':len(files),'papers':3,'model_weights':0}))
