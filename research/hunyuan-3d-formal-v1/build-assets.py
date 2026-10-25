"""Render existing analytic assets and package existing evidence. No neural calls."""
from pathlib import Path
import sys,json,hashlib,zipfile,shutil
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/154-star-surface';A=R/'docs/public/labs/154-star-surface'
sys.path.insert(0,str(L))
from star3d_assets.gltf import load
from star3d_assets.spatial import TriangleIndex
from star3d_assets.assess import mesh_view
from star3d.render import EVAL_CAMERAS,EVAL_LIGHTS,to_srgb
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_text('utf8'))
def save(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x',encoding='utf8') as f:json.dump(obj,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def public(p):return '/labs/154-star-surface/'+p.relative_to(A).as_posix()
assert not A.exists();A.mkdir(parents=True);mapping=[]
def copy(src,name,role):
    dst=A/name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
    mapping.append({'source':src.relative_to(R).as_posix(),'asset':name,'sha256':sha(dst.read_bytes()),'role':role})
index={'version':'star-surface-public-v1','source_kind':'analytic_exported_assets_not_model_predictions',
    'cameras':[{'id':i,'azimuth':az,'elevation':el,'label':f'方位{az}° / 仰角{el}°'} for i,(az,el) in enumerate(EVAL_CAMERAS)],
    'lights':[{'id':i,'direction':list(map(float,v)),'label':f'新灯{i+1}'} for i,v in enumerate(EVAL_LIGHTS)],'variants':[]}
labels={'oracle':'解析正对照','copy_back':'背面复制正面星','thin_slab':'只有薄片','gray':'全灰常量材质','baked_lighting':'把旧灯明暗画进底色'}
notes={'oracle':'形状、标签、材质和换灯响应都应通过；这是程序规则构造的正对照。','copy_back':'几何仍正确，背面却多出一颗星。转到方位180°，再看星标签。',
       'thin_slab':'原方向可能像厚牌，转到侧面会暴露厚度缺失；体积IoU也会拒绝它。','gray':'两盏输入灯下都输出一样的灰色，可以一致，却不是正确材质。',
       'baked_lighting':'旧明暗已写进底色。换新灯后，渲染器无法把它识别为旧光照并移走。'}
render_audit=[]
for variant,label in labels.items():
    folder=L/'results/asset-controls-v1'/variant
    asset=load(folder/'L0/asset.gltf');bvh=TriangleIndex(asset['vertices'],asset['faces']);frames=[]
    for i,(az,el) in enumerate(EVAL_CAMERAS):
        frame=mesh_view(asset,bvh,az,el);mask=frame['mask'];values=frame['values'];paths={};hashes={}
        images={f'light-{li}':np.clip(to_srgb(hdr/(1+hdr)),0,1) for li,hdr in enumerate(frame['hdr'])}
        images['albedo']=np.clip(to_srgb(values[...,:3]),0,1)
        for name,channel in [('metal',3),('rough',4)]:images[name]=np.repeat(values[...,channel,None],3,axis=-1)
        star=(values[...,5]>=.5)&mask;images['star']=np.zeros((64,64,3));images['star'][star]=[1,.75,.15]
        for name,img in images.items():
            pixels=np.round(img*255).astype('uint8');pixels[~mask]=[18,24,31]
            dest=A/f'interactive/images/{variant}/view-{i:02}-{name}.png';dest.parent.mkdir(parents=True,exist_ok=True);Image.fromarray(pixels).save(dest)
            paths[name]=public(dest);hashes[name]=sha(pixels.tobytes())
        frames.append(paths);render_audit.append({'variant':variant,'camera':i,'loaded_asset':str((folder/'L0/asset.gltf').relative_to(R)),'pixel_sha256':hashes})
    result=read(folder/'score.json');assert result['format_loaded'] and result['trained_model_quality_claim'] is False
    index['variants'].append({'id':variant,'label':label,'explanation':notes[variant],'score':result,'frames':frames})
    copy(folder/'score.json','results/'+variant+'-score.json','existing score of reloaded L0/L1 analytic assets')
    print('rendered '+variant,flush=True)
save(A/'interactive/index.json',index)
for p in sorted(L.iterdir()):
    if p.is_file() and p.suffix in ['.md','.py','.json']:
        copy(p,p.name+('.txt' if p.suffix in ['.md','.py'] else ''),'reader source or original protocol')
for run in ['run-v2-shared-v2','run-v2-no-consistency-v1','run-v2-single-view-v1','run-v2-view-v1']:
    copy(L/'results'/run/'result.json','results/'+run+'.json','existing seed17 diagnostic training outcome')
    copy(L/'results'/run/'validation-000003/summary.json','results/'+run+'-val.json','existing four-object validation summary')
copy(L/'results/run-files-v1/queue-suffix-summary.json','results/view-test-summary.json','actual seed17 C test summary, zero successes')
copy(L/'results/run-files-v1/actual-seed-summary.json','results/missing-seeds.json','actual report explicitly missing seeds29/43')
copy(R/'LICENSE.md','BOOK-LICENSE.txt','book license')
# All local source/data/evidence except training tensors and their sidecars.
# Two original tiny inference bundles are retained so input-only file checks are usable.
allow_models=['results/run-v2-shared-v1/best-model.pt','results/run-v2-view-v1/best-model.pt']
members=[];omitted=[];archive=A/'star-surface-workflow-v1.zip'
with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for p in sorted(L.rglob('*')):
        if not p.is_file() or '__pycache__' in p.parts:continue
        rel=p.relative_to(L).as_posix();raw=p.read_bytes()
        if '.pt' in p.name and not any(rel==a or rel in [a+'.sha256',a+'.metadata.json'] for a in allow_models):
            omitted.append({'path':rel,'bytes':len(raw),'sha256':sha(raw),'reason':'training/checkpoint tensor or sidecar; rerun short training to rebuild'});continue
        z.writestr('154-star-surface/'+rel,raw);members.append({'path':rel,'bytes':len(raw),'sha256':sha(raw)})
    for name in ['runtime-initial.zip','runtime-current.zip','runtime-initial-manifest.json','runtime-current-manifest.json']:
        p=R/'research/hunyuan-3d-lab-run-v1'/name;raw=p.read_bytes();rel='source-history/'+name
        z.writestr('154-star-surface/'+rel,raw);members.append({'path':rel,'bytes':len(raw),'sha256':sha(raw)})
    package_readme='''# 练习包内容与重跑

源码、20对象诊断数据、解析控制资产与实际短训练/队列结果均来自Lab154。训练checkpoint张量及其sidecars没有随包分发；两份原创微型推理best-model.pt及校验/metadata随包保留，供run_cli predict和check_run_files使用，不是上游预训练权重。

按RUN_GUIDE在新目录训练6步及3→6恢复，然后用check_run_recovery.py比较自己的两个运行目录。不要覆盖包内已有results目录。check_run_files.py --output NEW_DIRECTORY可用随包的两份best-model运行文件与队列检查；它也会保留故障复制件。

source-history保存初版与当前源码快照。初版检查点的训练签名与当前不同，预测签名相同；不能放宽源码验证。包内旧诊断结果不等于完整学习成功，当前共享场无表面、C共同像素率0/4。完整CPU5000步/GPU20000步及三seed全部为待执行计划。

缺少Python/NumPy/Pillow/PyTorch时按自己的环境准备依赖；本包不包含环境、云服务或上游资料。PACKAGE_MANIFEST.json逐项列出成员及未打包训练张量的hash。
'''.encode('utf8')
    z.writestr('154-star-surface/PACKAGE_README.md',package_readme);members.append({'path':'PACKAGE_README.md','bytes':len(package_readme),'sha256':sha(package_readme)})
    license_raw=(R/'LICENSE.md').read_bytes();z.writestr('154-star-surface/BOOK-LICENSE.txt',license_raw);members.append({'path':'BOOK-LICENSE.txt','bytes':len(license_raw),'sha256':sha(license_raw)})
    pm={'version':1,'source_root':'labs/154-star-surface','members':members,'omitted':omitted,'neural_runs_during_packaging':0}
    z.writestr('154-star-surface/PACKAGE_MANIFEST.json',json.dumps(pm,ensure_ascii=False,indent=2)+'\n')
assert archive.stat().st_size<100_000_000,'Package needs a reviewed split before GitHub'
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for row in members:assert sha(z.read('154-star-surface/'+row['path']))==row['sha256']
save(D/'package-manifest.json',{'archive_sha256':sha(archive.read_bytes()),'archive_bytes':archive.stat().st_size,'member_count':len(members)+1,'members':members,'omitted':omitted})
save(D/'render-audit.json',{'neural_calls':0,'loaded_existing_assets':5,'camera_light_combinations':200,'field_images':200,'rows':render_audit})
save(A/'asset-map.json',mapping)
manifest=[{'path':p.relative_to(A).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())} for p in sorted(A.rglob('*')) if p.is_file()]
(A/'SHA256SUMS.txt').write_text(''.join(f"{x['sha256']}  {x['path']}\n" for x in manifest),'utf8')
save(D/'assets.json',{'asset_files':len(manifest)+1,'assets':manifest,'package_bytes':archive.stat().st_size,'package_members':len(members)+1,'new_neural_calls':0,'Lab_source_or_results_changed':False})
print(json.dumps({'passed':True,'images':400,'assets':len(manifest)+1,'package_members':len(members)+1,'package_bytes':archive.stat().st_size,'new_neural_calls':0}))
