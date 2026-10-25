from fetch_primary import batch,save,read,C,R
import hashlib
selected={'Hunyuan3D-1':['infer/utils.py','svrm/ldm/modules/attention.py','svrm/ldm/modules/encoders/dinov2/models/vision_transformer.py'],'Hunyuan3D-2.1':['requirements.txt','hy3dshape/hy3dshape/models/diffusion/transport/__init__.py','hy3dshape/hy3dshape/models/diffusion/transport/integrators.py']}
pins={p['repo']:p['commit'] for p in read(R/'research/hunyuan-3d-primary-v1/repository-pins.json')};targets=[];ids=[]
for repo,names in selected.items():
    tree={x['path']:x for x in read(R/'.references/hunyuan-3d-primary-v1'/repo/'tree.json')['tree']}
    for name in names:
        t=tree[name];targets.append((repo+'/'+name,f'https://raw.githubusercontent.com/Tencent-Hunyuan/{repo}/{pins[repo]}/{name}'));ids.append({'path':str((C/repo/name).relative_to(R)).replace('\\','/'),'repo':repo,'commit':pins[repo],'source_path':name,'git_blob':t['sha'],'bytes':t['size']})
rows=batch(targets);save('acquisition-extra-v1.json',rows);save('extra-identities.json',ids);assert all('error' not in r for r in rows)
for x in ids:
    b=(R/x['path']).read_bytes();assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==x['git_blob']
