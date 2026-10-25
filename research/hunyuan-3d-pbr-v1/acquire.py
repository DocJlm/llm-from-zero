from fetch_primary import batch,save,read,C,R
import hashlib
repo='Hunyuan3D-2.1';pin='82920d643c0dc2f7bfd7255f45f62d386edfe60c'
names=['textureGenPipeline.py','utils/multiview_utils.py','utils/pipeline_utils.py','cfgs/hunyuan-paint-pbr.yaml',
       'hunyuanpaintpbr/pipeline.py','hunyuanpaintpbr/unet/model.py','hunyuanpaintpbr/unet/modules.py','hunyuanpaintpbr/unet/attn_processor.py',
       'convert_utils.py','DifferentiableRenderer/MeshRender.py','DifferentiableRenderer/mesh_utils.py','DifferentiableRenderer/camera_utils.py',
       'train.py','src/data/dataloader/objaverse_loader_forTexturePBR.py','src/data/dataloader/loader_util.py','src/data/objaverse_hunyuan.py','src/utils/train_util.py','demo.py','hunyuanpaintpbr/__init__.py']
tree={x['path']:x for x in read(R/'.references/hunyuan-3d-primary-v1'/repo/'tree.json')['tree']}
ids=[];targets=[]
for name in names:
    name='hy3dpaint/'+name;t=tree[name]
    targets.append((repo+'/'+name,f'https://raw.githubusercontent.com/Tencent-Hunyuan/{repo}/{pin}/{name}'))
    ids.append({'path':(C/repo/name).relative_to(R).as_posix(),'repo':repo,'commit':pin,'source_path':name,'git_blob':t['sha'],'bytes':t['size']})
rows=batch(targets);save('acquisition-v1.json',rows);save('source-identities.json',ids);assert all('error' not in x for x in rows)
for x in ids:
    b=(R/x['path']).read_bytes();assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==x['git_blob']
