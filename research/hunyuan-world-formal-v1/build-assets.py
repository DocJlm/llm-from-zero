from pathlib import Path
import sys,hashlib,json,shutil,zipfile
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/155-doorway-world';A=R/'docs/public/labs/155-doorway-world'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def read(p):return json.loads(p.read_text('utf8'))
def save(p,x):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def public(p):return '/labs/155-doorway-world/'+p.relative_to(A).as_posix()
assert not A.exists();A.mkdir(parents=True);mapping=[]
def copy(src,name,role):
    p=A/name;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,p)
    mapping.append({'source':src.relative_to(R).as_posix(),'asset':name,'sha256':sha(p.read_bytes()),'role':role})
truth=read(L/'data-diagnostic-v1/truth/index.json');pair=sorted([r for r in truth['worlds'] if r['split']=='test'],key=lambda x:x['branch'])
assert len(pair)==2 and pair[0]['group']==pair[1]['group']
views=[{'id':n,'label':'入口C0' if n=='C0' else '侧面C1' if n=='C1' else '保留视角'+n,
        'position':[truth['c2w'][i][axis][3] for axis in range(3)]} for i,n in enumerate(truth['camera_ids']) if not n.startswith('T')]
index={'version':'doorway-public-v1','source_kind':'one_diagnostic_pair_with_separate_analytic_controls_and_model_predictions',
       'size':[96,64],'layout_pairs':1,'views':views,'panel':pair[0]['parameters'][:3],'truths':[],'variants':[]}
audit=[]
for row in pair:
    frames={}
    with np.load(L/'data-diagnostic-v1'/row['target'],allow_pickle=False) as z:
        for view in views:
            i=truth['camera_ids'].index(view['id']);pixels=z['rgb'][i]
            p=A/f'interactive/images/truth{row["branch"]}/{view["id"]}.png';p.parent.mkdir(parents=True,exist_ok=True);Image.fromarray(pixels).save(p)
            frames[view['id']]=public(p);audit.append({'branch':row['branch'],'camera':view['id'],'truth_file':row['target'],'pixel_sha256':sha(pixels.tobytes())})
    index['truths'].append({'branch':row['branch'],'world':row['world'],'label':'空墙' if row['branch']==0 else '有书架','frames':frames})
assert (A/'interactive/images/truth0/C0.png').read_bytes()==(A/'interactive/images/truth1/C0.png').read_bytes()
assert (A/'interactive/images/truth0/C1.png').read_bytes()!=(A/'interactive/images/truth1/C1.png').read_bytes()
labels=[('positive0','正确空墙',0,'analytic_control','规则构造的正确空墙，作为评分正对照。'),
        ('positive1','正确书架',1,'analytic_control','规则构造的正确书架，作为评分正对照。'),
        ('wrong_absent','把书架漏掉',1,'analytic_control','入口仍像正确房间，侧面缺了书架；回访也会稳定地漏掉它。'),
        ('wrong_present','凭空补出书架',0,'analytic_control','原图没有暴露后方；生成了稳定书架，不代表真实房间就有书架。'),
        ('triple_scale','整体放大三倍',1,'analytic_control','保存同一套错误尺度可以稳定回访，但米制几何和固定相机评分会失败。'),
        ('black_opaque','黑色但仍遮挡',1,'analytic_control','颜色清零没有删除表面；几何可以正确，图像却不能通过。'),
        ('empty_asset','空资产',1,'analytic_control','缺命中没有从分母消失，RGB和深度按固定惩罚计分。'),
        ('M_dual0','短训练M：空墙输入',0,'diagnostic_model','真实12步诊断后由验证选中的step0输出；不是成功模型演示。'),
        ('M_dual1','短训练M：书架输入',1,'diagnostic_model','同一选点接收含书架的侧视输入；联合质量仍未通过。')]
controls=L/'results/asset-controls-v1'
for name,label,branch,kind,note in labels:
    score=read(controls/'scores'/(f'{name}-truth{branch}.json' if kind=='diagnostic_model' else name+'.json'))
    assert score['status']=='scored' and score['world']==pair[branch]['world']
    frames={}
    for view in views:
        source=controls/'renders'/name/(view['id']+'.png');dest=f'interactive/images/{name}/{view["id"]}.png'
        copy(source,dest,'existing independent triangle readback; no rendering during packaging');frames[view['id']]='/labs/155-doorway-world/'+dest
    index['variants'].append({'id':name,'label':label,'truth_branch':branch,'source_kind':kind,'explanation':note,'frames':frames,'score':score})
    copy(controls/'scores'/(f'{name}-truth{branch}.json' if kind=='diagnostic_model' else name+'.json'),'results/'+name+'-score.json','existing independent asset score')
save(A/'interactive/index.json',index)
for name in ['README.md','RUN_GUIDE.md','ASSET_GUIDE.md','AMENDMENTS_01.md','AMENDMENTS_02.md','AMENDMENTS_03.md','planned-runs.json']:
    copy(L/name,name+('.txt' if name.endswith('.md') else ''),'reader guide or explicit planned budget')
copy(L/'results/asset-package-v2/doorway-assets-v1.zip','doorway-assets-v1.zip','unchanged 80-member inference/asset package; no truth')
copy(R/'LICENSE.md','BOOK-LICENSE.txt','project license')
for model in ['M','S','V']:copy(L/f'results/train-{model}-v1/result.json',f'results/train-{model}.json','actual original diagnostic training result')
copy(L/'results/run-workflow-v1/checks.json','results/workflow-checks.json','actual five-configuration diagnostic workflow')
copy(L/'results/run-protocol-v2/distributed-contracts.json','distributed-contracts.json','execution design and CPU scalar checks; not a DDP runtime')
for p in sorted((L/'results/run-workflow-v1').glob('*-seeds.json')):copy(p,'results/'+p.name,'missing-seed report; no invented across-seed mean')
# The evaluation kit deliberately includes truth. It is distinct from the unchanged input-only asset package.
runtime_dirs={'doorway_world','doorway_assets','doorway_run','data-diagnostic-v1'}
runtime_files={'cli.py','asset_cli.py','asset_bundle_cli.py','run_cli.py','check_recovery.py','README.md','RUN_GUIDE.md','ASSET_GUIDE.md',
               'AMENDMENTS_01.md','AMENDMENTS_02.md','AMENDMENTS_03.md','planned-runs.json'}
allow_weights={f'results/train-{m}-v1/best-model.pt' for m in ['M','S','V']}
members=[];omitted=[];archive=A/'doorway-evaluation-v1.zip'
with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for p in sorted(L.rglob('*')):
        if not p.is_file() or '__pycache__' in p.parts:continue
        rel=p.relative_to(L).as_posix();raw=p.read_bytes();parts=Path(rel).parts
        included=parts[0] in runtime_dirs or rel in runtime_files or any(rel.startswith(f'results/train-{m}-v1/') for m in ['M','S','V'])
        if 'local-checkpoints' in parts:included=False
        if p.suffix=='.pt' or p.name.endswith('.pt.sha256'):included=rel in allow_weights or rel.removesuffix('.sha256') in allow_weights
        record={'path':rel,'bytes':len(raw),'sha256':sha(raw)}
        if included:z.writestr('155-doorway-world/'+rel,raw);members.append(record)
        else:omitted.append({**record,'reason':'Full CPU dataset can be generated; other production checks/history/results remain project evidence, outside this bounded reader kit.'})
    readme='''# 门后世界评估练习包

这个包包含当前运行源码、4布局对的诊断观测与truth、M/S/V三个原创小模型的验证选点、训练历史与运行指南。它不是只读观测的推理沙箱；不含依赖环境或完整训练checkpoint。与另一个80成员doorway-assets-v1.zip用途不同，后者仍不含truth或评分器。

从本目录运行RUN_GUIDE中的evaluate命令，输出到新的my-evaluation目录。命令会使用随包的诊断数据和results/train-M-v1等已选权重；两分支共享入口预测。Python、NumPy、Pillow、PyTorch需要已有可用环境。完整CPU数据可用python cli.py generate --profile cpu-v1 --out data-cpu-v1生成，然后才做完整预算训练与评价；不要把诊断选点混用于CPU数据。

若练习12步连续/5+7恢复，先用cli.py train把三个运行输出放在新目录，再用check_recovery.py比较连续与恢复结果。旧result中的checkpoint路径是历史记录，对应完整状态未随包分发；不能直接拿它继续训练。

本包只保证上述运行入口与check_recovery的材料；其他生产检查及历史资产包未纳入。PACKAGE_MANIFEST逐项记录成员与省略文件摘要。完整CPU/GPU训练质量没有测出；DDP/BF16只有执行设计，未实现训练运行时。原诊断M双图联合结果0/2，不作模型能力演示。
'''.encode('utf8')
    for name,raw in [('PACKAGE_README.md',readme),('BOOK-LICENSE.txt',(R/'LICENSE.md').read_bytes())]:
        z.writestr('155-doorway-world/'+name,raw);members.append({'path':name,'bytes':len(raw),'sha256':sha(raw)})
    pm={'version':1,'purpose':'evaluation with explicit truth; distinct from input-only inference package','members':members,'omitted':omitted,'own_inference_weights':sorted(allow_weights)}
    z.writestr('155-doorway-world/PACKAGE_MANIFEST.json',json.dumps(pm,ensure_ascii=False,indent=2)+'\n')
assert archive.stat().st_size<80_000_000
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for row in members:assert sha(z.read('155-doorway-world/'+row['path']))==row['sha256']
save(D/'package-manifest.json',{'archive_sha256':sha(archive.read_bytes()),'archive_bytes':archive.stat().st_size,'member_count':len(members)+1,'members':members,'omitted':omitted})
save(D/'render-audit.json',{'new_neural_calls':0,'new_renders':0,'images_from_truth_arrays':28,'copied_existing_mesh_images':126,'truth_array_pixel_locks':audit})
save(A/'asset-map.json',mapping)
files=[{'path':p.relative_to(A).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())} for p in sorted(A.rglob('*')) if p.is_file()]
(A/'SHA256SUMS.txt').write_text(''.join(f"{r['sha256']}  {r['path']}\n" for r in files),'utf8')
save(D/'assets.json',{'asset_files':len(files)+1,'assets':files,'package_bytes':archive.stat().st_size,'package_members':len(members)+1,'new_neural_calls':0,'new_renders':0,'Lab_source_or_results_changed':False})
print(json.dumps({'passed':True,'images':154,'assets':len(files)+1,'evaluation_package_members':len(members)+1,'package_bytes':archive.stat().st_size,'new_renders':0}))
