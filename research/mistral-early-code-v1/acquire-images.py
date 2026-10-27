from pathlib import Path
import hashlib,json
import requests
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;S=R/'.references/mistral-early-code-v1'
tree=json.loads(json.loads((S/'discovery/mixtral-initial-support-tree.json').read_bytes())['structuredContent']['content'])
session=requests.Session();session.trust_env=False
session.proxies={'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}
commit='eb3d6c271eedd52a30e9d2125c959b97a36d9f72'
rows=[]
for item in tree['tree']:
    if item['type']!='blob' or not item['path'].startswith('assets/'):continue
    url='https://raw.githubusercontent.com/mistralai/mistral-inference/'+commit+'/'+item['path']
    r=session.get(url,timeout=60);r.raise_for_status();b=r.content
    assert len(b)==item['size'] and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==item['sha']
    path=S/'images'/Path(item['path']).name;path.parent.mkdir(exist_ok=True)
    with path.open('xb') as f:f.write(b)
    rows.append({'url':url,'commit':commit,'repository_path':item['path'],'blob_sha':item['sha'],
        'path':path.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'state_at_acquisition':'unviewed'})
with (D/'acquired-images.json').open('x',encoding='utf8',newline='\n') as f:json.dump(rows,f,indent=2);f.write('\n')
print(json.dumps({'images':len(rows),'git_blob_hashes_matched':True}))
