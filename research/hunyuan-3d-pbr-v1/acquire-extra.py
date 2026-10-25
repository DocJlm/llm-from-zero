from fetch_primary import batch,save,read,C,R
import hashlib
pin='0b94677654c57bb9a6b6845cd7b704ccf551d327'
targets=[('hf/'+name,f'https://huggingface.co/tencent/Hunyuan3D-2.1/resolve/{pin}/hunyuan3d-paintpbr-v2-1/{name}') for name in ['model_index.json','unet/config.json','scheduler/scheduler_config.json','vae/config.json']]
repo='Hunyuan3D-2.1';gitpin='82920d643c0dc2f7bfd7255f45f62d386edfe60c';name='hy3dpaint/utils/image_super_utils.py'
targets.append((repo+'/'+name,f'https://raw.githubusercontent.com/Tencent-Hunyuan/{repo}/{gitpin}/{name}'))
targets.append(('external/gltf-2.0.html','https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html'))
rows=batch(targets);save('acquisition-extra-v1.json',rows);assert all('error' not in x for x in rows)
t=next(x for x in read(R/'.references/hunyuan-3d-primary-v1'/repo/'tree.json')['tree'] if x['path']==name)
b=(C/repo/name).read_bytes();assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==t['sha']
save('extra-identities.json',[{'path':(C/repo/name).relative_to(R).as_posix(),'repo':repo,'commit':gitpin,'source_path':name,'git_blob':t['sha'],'bytes':t['size']}])
