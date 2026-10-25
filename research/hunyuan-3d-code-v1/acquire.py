from fetch_primary import batch,save,C,D,R,read
import hashlib
selected={
'Hunyuan3D-1':[
'infer/image_to_views.py','infer/views_to_mesh.py','mvd/hunyuan3d_mvd_lite_pipeline.py','mvd/hunyuan3d_mvd_std_pipeline.py','mvd/utils.py','svrm/configs/svrm.yaml','svrm/ldm/models/svrm.py','svrm/ldm/modules/translator/img_to_triplane.py','svrm/ldm/modules/x_transformer.py','svrm/ldm/modules/encoders/dinov2_mod.py','svrm/utils/camera_utils.py','svrm/predictor.py','svrm/ldm/modules/rendering_neus/synthesizer.py'],
'Hunyuan3D-2':[
'hy3dgen/shapegen/models/autoencoders/model.py','hy3dgen/shapegen/models/autoencoders/attention_blocks.py','hy3dgen/shapegen/models/autoencoders/attention_processors.py','hy3dgen/shapegen/models/autoencoders/volume_decoders.py','hy3dgen/shapegen/models/autoencoders/surface_extractors.py','hy3dgen/shapegen/models/denoisers/hunyuan3ddit.py','hy3dgen/shapegen/models/conditioner.py','hy3dgen/shapegen/pipelines.py','hy3dgen/shapegen/schedulers.py','hy3dgen/shapegen/surface_loaders.py','hy3dgen/shapegen/preprocessors.py'],
'Hunyuan3D-2.1':[
'hy3dshape/tools/watertight/watertight_and_sample.py','hy3dshape/tools/render/render.py','hy3dshape/hy3dshape/data/utils.py','hy3dshape/hy3dshape/data/dit_asl.py','hy3dshape/hy3dshape/models/autoencoders/model.py','hy3dshape/hy3dshape/models/autoencoders/attention_blocks.py','hy3dshape/hy3dshape/models/denoisers/hunyuandit.py','hy3dshape/hy3dshape/models/denoisers/moe_layers.py','hy3dshape/hy3dshape/models/diffusion/flow_matching_sit.py','hy3dshape/hy3dshape/models/diffusion/transport/path.py','hy3dshape/hy3dshape/models/diffusion/transport/transport.py','hy3dshape/configs/hunyuandit-finetuning-flowmatching-dinol518-bf16-lr1e5-4096.yaml','hy3dshape/configs/hunyuandit-mini-overfitting-flowmatching-dinol518-bf16-lr1e4-4096.yaml','hy3dshape/hy3dshape/pipelines.py','hy3dshape/hy3dshape/surface_loaders.py','hy3dshape/hy3dshape/models/conditioner.py','hy3dshape/hy3dshape/models/autoencoders/surface_extractors.py']}
pins={p['repo']:p['commit'] for p in read(R/'research/hunyuan-3d-primary-v1/repository-pins.json')};targets=[];identities=[]
for repo,files in selected.items():
    tree={e['path']:e for e in read(R/'.references/hunyuan-3d-primary-v1'/repo/'tree.json')['tree']}
    for name in files:
        t=tree[name];assert t['type']=='blob' and t['size']<100000
        targets.append((repo+'/'+name,f'https://raw.githubusercontent.com/Tencent-Hunyuan/{repo}/{pins[repo]}/{name}'))
        identities.append({'path':str((C/repo/name).relative_to(R)).replace('\\','/'),'repo':repo,'commit':pins[repo],'source_path':name,'git_blob':t['sha'],'bytes':t['size']})
targets.extend([('hf/2-api.json','https://huggingface.co/api/models/tencent/Hunyuan3D-2'),('hf/21-api.json','https://huggingface.co/api/models/tencent/Hunyuan3D-2.1')])
rows=batch(targets);save('acquisition-v1.json',rows);save('selected-identities.json',identities)
assert all('error' not in r for r in rows)
for item in identities:
    p=R/item['path'];b=p.read_bytes();assert len(b)==item['bytes'] and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==item['git_blob'],p
print('Fixed source blobs verified:',len(identities))
