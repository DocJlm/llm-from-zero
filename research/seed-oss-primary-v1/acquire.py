from pathlib import Path
import concurrent.futures,datetime,hashlib,importlib.util,json,os,subprocess,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/seed-oss-primary-v1'
def fetch(url):
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897'}))
    with opener.open(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-source-audit'}),timeout=45) as response:return response.read()
def save(rel,raw,url,kind,extra=None):
    p=C/rel;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(raw)
    return {'path':p.relative_to(R).as_posix(),'url':url,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'kind':kind,
            'reading_status_at_acquisition':'not_read',**(extra or {})}
env=dict(os.environ);env['HTTPS_PROXY']='http://127.0.0.1:7897'
old=json.loads((R/'.references/seed-intake-v1/metadata/seed-oss-identity.json').read_text(encoding='utf8'))
tree=json.loads((R/'.references/seed-intake-v1/metadata/seed-oss-tree.json').read_text(encoding='utf8'))
blobs={x['path']:x for x in tree['tree'] if x['type']=='blob'}
current=json.loads(subprocess.check_output(['gh','api','repos/ByteDance-Seed/seed-oss/commits/master'],env=env))
rows=[save('metadata/github-current.json',(json.dumps({'current_commit':current['sha'],'locked_commit':old['commit'],'current_committed_at':current['commit']['committer']['date']},indent=2)+'\n').encode(),
        'https://api.github.com/repos/ByteDance-Seed/seed-oss/commits/master','repository_identity')]
def repo_file(rel):
    url='https://raw.githubusercontent.com/ByteDance-Seed/seed-oss/'+old['commit']+'/'+rel;raw=fetch(url)
    assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==blobs[rel]['sha']
    return save('repo/'+rel,raw,url,'repository_file',{'git_commit':old['commit'],'git_blob':blobs[rel]['sha']})
needed=[x for x in blobs if x not in ('README.md','LICENSE')]
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    for result in pool.map(repo_file,needed):rows.append(result)
identities=[]
for model in ['Seed-OSS-36B-Base','Seed-OSS-36B-Base-woSyn','Seed-OSS-36B-Instruct']:
    repo='ByteDance-Seed/'+model;meta_url='https://huggingface.co/api/models/'+repo+'?blobs=true';raw=fetch(meta_url);meta=json.loads(raw)
    commit=meta['sha'];siblings={x['rfilename']:x for x in meta['siblings']}
    rows.append(save('metadata/'+model+'.json',raw,meta_url,'HF_identity_and_file_list',{'revision':commit}))
    allow=['README.md','MODEL_CARD.md','LICENSE','LICENSE.txt','config.json','generation_config.json','tokenizer_config.json','special_tokens_map.json','chat_template.jinja','model.safetensors.index.json']
    if model=='Seed-OSS-36B-Instruct':allow+=['tokenizer.json']
    chosen=[name for name in allow if name in siblings]
    def hf_file(name):
        assert name in allow and not name.endswith(('.safetensors','.bin','.pt'))
        url='https://huggingface.co/'+repo+'/resolve/'+commit+'/'+name;data=fetch(url)
        item=siblings[name];lfs=item.get('lfs') or {};expected=lfs.get('sha256')
        if expected:assert hashlib.sha256(data).hexdigest()==expected,(model,name)
        if item.get('blobId') and not lfs:assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==item['blobId'],(model,name)
        return save('hf/'+model+'/'+name,data,url,'HF_selected_file',{'repository':repo,'revision':commit,'git_blob':item.get('blobId'),'lfs_sha256':expected})
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for result in pool.map(hf_file,chosen):rows.append(result)
    identities.append({'repository':repo,'revision':commit,'selected':chosen,'siblings':[{'name':n,'size':v.get('size'),'blob':v.get('blobId'),'lfs':v.get('lfs')} for n,v in siblings.items() if n in allow or n=='tokenizer.json']})
    print(model,commit,len(chosen),flush=True)
package=Path(importlib.util.find_spec('transformers').origin).parent
for name in ['configuration_seed_oss.py','modeling_seed_oss.py','modular_seed_oss.py']:
    source=package/'models/seed_oss'/name
    if source.exists():
        raw=source.read_bytes();rows.append(save('transformers-4.57.3/'+name,raw,'https://github.com/huggingface/transformers/blob/v4.57.3/src/transformers/models/seed_oss/'+name,
                         'installed_version_source',{'installed_path':str(source),'runtime_version':'4.57.3'}))
result={'checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'github':{'locked':old,'current_commit':current['sha']},
        'HF_repositories':identities,'files':rows,'upstream_weight_files_downloaded':0,'dependency_installs':0,'reading_credit_from_acquisition':0}
(D/'acquisition.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print({'files':len(rows),'bytes':sum(x['bytes'] for x in rows),'HF_repositories':len(identities),'weights_downloaded':0},flush=True)
