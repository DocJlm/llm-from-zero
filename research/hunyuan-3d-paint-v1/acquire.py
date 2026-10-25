from fetch_primary import batch,save,read,C,R
import hashlib
selected={
 'Hunyuan3D-1':['svrm/ldm/modules/rendering_neus/utils/renderer.py'],
 'Hunyuan3D-2':[
  'hy3dgen/texgen/pipelines.py',
  'hy3dgen/texgen/hunyuanpaint/pipeline.py',
  'hy3dgen/texgen/hunyuanpaint/unet/modules.py',
  'hy3dgen/texgen/utils/multiview_utils.py',
  'hy3dgen/texgen/utils/dehighlight_utils.py',
  'hy3dgen/texgen/utils/uv_warp_utils.py',
  'hy3dgen/texgen/utils/imagesuper_utils.py',
  'hy3dgen/texgen/differentiable_renderer/camera_utils.py',
  'hy3dgen/texgen/differentiable_renderer/mesh_processor.py',
  'hy3dgen/texgen/differentiable_renderer/mesh_render.py',
  'hy3dgen/texgen/differentiable_renderer/mesh_utils.py',
  'hy3dgen/texgen/custom_rasterizer/custom_rasterizer/io_glb.py',
 ]}
pins={x['repo']:x['commit'] for x in read(R/'research/hunyuan-3d-primary-v1/repository-pins.json')}
targets=[];ids=[]
for repo,names in selected.items():
    tree={x['path']:x for x in read(R/'.references/hunyuan-3d-primary-v1'/repo/'tree.json')['tree']}
    for name in names:
        t=tree[name];targets.append((repo+'/'+name,f'https://raw.githubusercontent.com/Tencent-Hunyuan/{repo}/{pins[repo]}/{name}'))
        ids.append({'path':(C/repo/name).relative_to(R).as_posix(),'repo':repo,'commit':pins[repo],'source_path':name,'git_blob':t['sha'],'bytes':t['size']})
rows=batch(targets);save('acquisition-v1.json',rows);save('source-identities.json',ids)
assert all('error' not in x for x in rows)
for x in ids:
    b=(R/x['path']).read_bytes();assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==x['git_blob']
