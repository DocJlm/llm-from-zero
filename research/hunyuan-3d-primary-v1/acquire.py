from pathlib import Path
import os,subprocess,json,concurrent.futures,hashlib
from fetch_primary import batch,save,C,D,R
env=os.environ.copy();env['HTTPS_PROXY']='http://127.0.0.1:7897'
repos=['Hunyuan3D-1','Hunyuan3D-2','Hunyuan3D-2.1','HY-World-2.0']
def pin(repo):
    raw=subprocess.check_output(['gh','api','repos/Tencent-Hunyuan/'+repo+'/commits/main'],env=env);head=json.loads(raw);sha=head['sha']
    tree=subprocess.check_output(['gh','api','repos/Tencent-Hunyuan/'+repo+'/git/trees/'+sha+'?recursive=1'],env=env);obj=json.loads(tree);assert not obj.get('truncated')
    folder=C/repo;folder.mkdir();(folder/'head.json').write_bytes(raw);(folder/'tree.json').write_bytes(tree)
    files=[e for e in obj['tree'] if e['type']=='blob' and '/' not in e['path'] and (e['path'].lower().startswith(('readme','license','notice')) or e['path']=='DOCUMENTATION.md')]
    return {'repo':repo,'commit':sha,'files':files,'tree_entries':len(obj['tree'])}
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:pins=list(pool.map(pin,repos))
save('repository-pins.json',pins)
targets=[]
for p in pins:
    for f in p['files']:targets.append((p['repo']+'/'+f['path'],'https://raw.githubusercontent.com/Tencent-Hunyuan/'+p['repo']+'/'+p['commit']+'/'+f['path']))
for name,ident in [('3d1-v5','2411.02293v5'),('3d2-v5','2501.12202v5'),('3d21-v1','2506.15442v1'),('3d25-v1','2506.16504v1')]:
    targets.extend([('papers/'+name+'.pdf','https://arxiv.org/pdf/'+ident),('papers/'+name+'-abstract.html','https://arxiv.org/abs/'+ident)])
targets.append(('papers/world2-v1-abstract.html','https://arxiv.org/abs/2604.14268v1'))
rows=batch(targets);save('acquisition-v1.json',rows)
assert all('error' not in r for r in rows)
for p in pins:
    for f in p['files']:
        data=(C/p['repo']/f['path']).read_bytes();assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==f['sha']
print('All adopted root documents match pinned Git blobs.')
