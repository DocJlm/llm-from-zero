"""Receive original material artifacts, not a complete Lab109 or model result."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import math
import subprocess
import re
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
PARENT='35037ec4c9f01dc979b3903f765d6e2407886e90'
LAB='labs/109-latent-image-generation/'
RESULT=LAB+'results/materials-first-v1/'
OUT='research/latent-image-materials-acceptance-v1.json'
NOTE='research/reading/multimodal-latent-image-materials-v1.md'


def read(p): return json.loads((ROOT/p).read_bytes())


def ident(p):
    b=(ROOT/p).read_bytes()
    return dict(path=p,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def verify(r): assert ident(r['path'])=={k:r[k] for k in ('path','bytes','sha256')},r['path']


assert not (ROOT/OUT).exists()
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==PARENT
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=ROOT)
assert not subprocess.check_output(['git','diff','--name-only','--','docs'],cwd=ROOT)
frozen='research/latent-image-materials-freeze-v1.json';freeze=read(frozen)
for r in freeze['source_files']: verify(r)
assert freeze['before_first_material_execution'] and freeze['actual_results'] is None
report_path=RESULT+'report.json';report=read(report_path)
verify(report['source_freeze'])
for r in report['artifacts']: verify(r)
assert len(report['artifacts'])==14 and report['passed'] and report['check_count']==11
assert all(c['passed'] for c in report['checks'])
assert not report['model_training'] and not report['model_inference'] and not report['network_access']
assert report['generated_model_images']==0 and report['image_counts']==dict(train=216,dev=72,combination_holdout=96)
assert read(LAB+'b-inputs-v1.json')['actual_results'] is None
evidence=read(LAB+'a-evidence-v1.json')
assert evidence['existing_checks']==121 and evidence['new_checks']==0
for r in evidence['records']: verify(r['source']); assert not r['rerun']
# One independent saved-output check derived from the two masks in the note.
rows=[json.loads(s) for s in (ROOT/RESULT/'evaluation-library.jsonl').read_text(encoding='utf-8').splitlines()]
images=np.load(ROOT/RESULT/'evaluation-library.npy',allow_pickle=False)
index={r['id']:i for i,r in enumerate(rows)}
a=images[index['B/c1s0p0/v00']].astype(np.int64)
b=images[index['B/c1s1p0/v02']].astype(np.int64)
different=np.any(a!=b,axis=-1)
assert int(different.sum())==8 and int(np.sum((a-b)**2))==299008
manual_delta=math.sqrt(299008/(3072*255**2))
assert abs(manual_delta-report['minimum_library_rmse'])<1e-15
train=[r for r in rows if r['split']=='train']
assert all({r['condition'][j] for r in train}=={r['condition'][j] for r in rows} for j in range(3))
assert {tuple(r['condition']) for r in train}.isdisjoint({tuple(r['condition']) for r in rows if r['split']=='combination_holdout'})
mutable={'HANDOFF.md','research/curriculum-multimodal.md','research/implementation-log.md','research/reading/multimodal-latent-image-intake-v1.md'}
prior_path='research/latent-image-section7-acceptance-v1.json';prior=read(prior_path)
preserved={r['path']:r for r in prior['files']+prior['prior_bound_files_preserved']+[ident(prior_path)] if r['path'] not in mutable}
assert len(preserved)==526
for r in preserved.values(): verify(r)
for letter,count in [('b',60),('c',28),('d',102)]:
    jobs=read(f'labs/108-image-diffusion/{letter}-plan-v1.json')['jobs']
    assert len(jobs)==count and all(j['status']=='not_started' and j['actual_results'] is None for j in jobs)
assert read('labs/108-image-diffusion/d-bindings-v1.json')['runtime_satisfied'] is False
marker='下方保留历史迁移记录。'.encode('utf-8');suffix=(ROOT/'HANDOFF.md').read_bytes().split(marker,1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'

f=ROOT/'research/reading/multimodal-latent-image-intake-v1.md';s=f.read_bytes().decode('utf-8')
current='最新状态（2026-10-18，父35037ec4）：1613前七节123小节保持；Lab109目录已创建，原创384图按216train/72dev/96组合留出冻结。9928c0先冻结，4e8504确认11项材料检查通过，24条件代表图已查看；A只索引121项既有检查，未重跑。接收`../latent-image-materials-acceptance-v1.json`。B完整训练矩阵、C固定开放实现、D多GPU/恢复完整设计、第8节、六答案/交互/正式验收仍待；模型运行0，Goal active。'
s,n=re.subn(r'^最新状态[^\n]+',current,s,count=1,flags=re.M);assert n==1
s=s.replace('当前未创建`labs/109-*`目录，编号保留给本单元。以下具体输入和对照先用于选择实验；待正文和采用实现核清后，再创建A/B/C/D完整规格及状态矩阵。', '起步时未创建目录；现在已建立`labs/109-latent-image-generation/`并冻结384图输入及评分合同，实际范围见`multimodal-latent-image-materials-v1.md`。下表是历史起步计划，不表示B/C/D完整规格已冻结。',1)
s=s.replace('立即冻结Lab109原创输入、独立评分与完整A/B/C/D设计；','原创输入/评分已冻结；接续完成B训练矩阵及C/D完整设计；',1)
s=s.replace('冻结Lab109原创具体输入与完整A/B/C/D训练/采样/评价/资源/随机恢复合同，再写第8节；','保持Lab109原创输入与首轮结果，完成B/C/D训练/采样/评价/资源/随机恢复合同，再写第8节；',1)
f.write_bytes(s.encode('utf-8'))
summary='''## 2026-10-18：Lab109原创384图与有限评分合同

父35037ec4c9f01dc979b3903f765d6e2407886e90，第七节已私有推送且d609b5核实际远端一致。创建labs/109-latent-image-generation：A证据索引原九批121检查，新增运行0；B输入为24条件×16变体384原创图，216train/72dev/96完整组合留出。6源文件由9928c0先冻结，未把评价模板送进训练。

103548启动，4e8504确认首次11项材料检查通过，15文件保存。规范图、错颜色、抹线各384对照，以及中点/阈值/坏输入按合同核；没有训练/模型采样/联网。最小Δ=.038689277351499976、半径Δ/4；最近绿方形r4与绿圆盘r5同面积81，仅8像素互换。接收时独立核已保存数组SSE299008及手算Δ，没有重跑评分器全库。view_image实际看24条件v00联系表，0a6b43/f452f4全文复读规格和报告。

接收latent-image-materials-acceptance-v1.json，526旧绑定保持，包括整份1613候选；本批不改docs、无build/browser/代理/Datawhale新增。B训练模型与作业矩阵、C权重/依赖合同、D多阶段/DDP/恢复完整设计仍待，不能称Lab109全成。下一步直接完成这些设计再第8节/六答案/交互/正式1613；原Lab108及全书未完成状态保持，Goal active，持续私有备份。
'''
f=ROOT/'research/implementation-log.md';f.write_bytes(f.read_bytes()+('\n\n'+summary).encode('utf-8'))
f=ROOT/'research/curriculum-multimodal.md';b=f.read_bytes();anchor='> 2026-10-18 1613第七节：'.encode('utf-8');assert b.count(anchor)==1
prefix='> 2026-10-18 Lab109输入：384原创图与216/72/96划分冻结，11项材料检查首次通过；A索引121项既有证据未重跑。见latent-image-materials-acceptance-v1.json。B训练矩阵/C开放实现/D资源恢复完整设计仍待，模型运行0；前七节候选保持。\n>\n'.encode('utf-8')
f.write_bytes(b.replace(anchor,prefix+anchor,1))
top='''# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-18，Lab109原创输入）**：Goal active。父35037ec4c9f01dc979b3903f765d6e2407886e90，d609b5核HEAD=origin/main=实际远端。接收research/latent-image-materials-acceptance-v1.json。本轮连续完成第七节私有备份与Lab109原创输入，均为progress。整书未完成/未公开。
>
> **下一步直接完成设计**：读labs/109-latent-image-generation/B_INPUTS_V1.md、b-inputs-v1.json及research/reading/multimodal-latent-image-materials-v1.md。输入已冻结，不再重写起步方案。完成B明确的网络/损失/预算/随机流与像素/潜扩散完整训练采样作业矩阵，C具体原始LDM模型/配置/权重/许可与运行门槛，D多阶段/多优化器/CPU至多GPU/缓存/恢复/资源合同。然后A读者入口、第8节、六答案、交互与正式1613。
>
> Lab109已建目录；A只索引原九批121项有限检查，不重跑。B原创32×32 RGB：24颜色/形状/位置条件，每条件16抖动/半径/细线变体，共384图；216train/72dev/96完整条件组合留出。9928c0冻结6源，103548启动、4e8504确认首轮11项材料检查全过，15产物在results/materials-first-v1。所有模型运行0，B/C/D完整规格仍待，不能称Lab109已完整验收。
>
> Δ=.038689277351499976，接受半径Δ/4；最近一对是绿方形r4与绿圆盘r5，同面积81而8像素不同，独立手算SSE299008。384原图识别、384错颜色、384抹线与中点/阈值/坏输入已核。view_image只实际看24条件v00联系表，不宣称人工看全部384。保存数组/显示副本分开；训练器禁止读评价模板全集。原始合同actual_results=null，首轮报告独立保存。
>
> 1613前七节123小节保持151804B/SHA4aef497e88df67e3807592083ddd3daec27e34e62613f0698f6a0d30d5b4133f。c574bf严格静态593公式/130显示式/10表/38来源零warning，前六节保持。第七节fa1480/93fc62作者全文自审；本批不改候选/docs，无新build/browser。第8节/六答案/交互/正式接入仍未完成。
>
> GenEval正式21页图文、7文件888行实际读取；553提示仅6条人工读，其他机器解析。8876c2的5项评价检查保持；无检测器/CLIP/生成模型/真实FID/原summary运行。LDM47、VAE/CFG各14、VQ47、LPIPS14、ADM45页及全部逐页/逐文件观察按各ledger保留；TTUR只5—7页。implementation34/34文字已读，execution新增13全文3679行/2部分589行；未采用依赖不扩成审计。
>
> 正式1612仍168249B/SHA74ae489a67ee6437e33107b82f35de8794a3ff2fa35fcd7eb9c8a8057fb63e70，旧307.57秒构建/网页验收及原失败保留；正式237内容+7导航。Lab108 B60/C28/D102未启动、C runtime_satisfied=false；Lab106/107 Gloo失败、Lab107 D114未执行保持。不把随机CPU前向当训练/权重复现。
>
> 1503—1514独立审阅已完成、11发现关闭，旧授权不扩16xx；本批无新代理或Datawhale阅读信用。持续私有commit/push，完整首版后才公开/Pages。17方向、模型家族、原文带读、真实Datawhale阅读与全部后续范围保留。历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2保持。

'''
(ROOT/'HANDOFF.md').write_bytes(top.encode('utf-8')+marker+suffix)
files=sorted(mutable|{p.relative_to(ROOT).as_posix() for p in (ROOT/LAB).rglob('*') if p.is_file()}|
             {frozen,'research/freeze-latent-image-materials-v1.py',NOTE,'research/accept-latent-image-materials-v1.py'})
assert not any('__pycache__' in p or '.references/' in p for p in files)
receipt=dict(created_at=datetime.now(timezone.utc).isoformat(),parent=PARENT,goal_status='active',previous_goal_turn_classification='progress',
    scope='Lab109 original input and scorer material acceptance, not full lab design or training',
    freeze=ident(frozen),report=ident(report_path),note=ident(NOTE),first_execution_tools=['103548','4e8504'],
    full_material_spec_and_report_review=['0a6b43','f452f4'],visual_review=dict(file=ident(RESULT+'contact.png'),viewed='24 conditions variant00 only'),
    counts=dict(authored_images=384,train=216,dev=72,combination_holdout=96,new_material_checks=11,existing_A_checks=121,A_reruns=0,artifact_files=15),
    saved_pair_independent_check=dict(different_pixels=8,squared_integer_error=299008,manual_rmse=manual_delta),
    candidate_unchanged=True,lab109_created=True,complete_BCD_design=False,model_runs=0,new_build_or_browser=False,
    new_agents=False,new_datawhale_credit=False,public_release=False,full_chapter_accepted=False,
    pending=['B exact models/budgets/full jobs','C fixed LDM model weights/runtime/license','D full multistage/distributed/recovery design',
             'A reader entry and section8/six answers','interactions/formal chapter','remaining book and public launch'],
    handoff_history=dict(bytes=len(suffix),sha256=hashlib.sha256(suffix).hexdigest()),
    prior_bound_files_preserved=list(preserved.values()),files=[ident(p) for p in files],
    staged_validation=dict(expected_files_with_receipt=len(files)+1,require_index_exact_bytes=True))
(ROOT/OUT).write_bytes((json.dumps(receipt,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
print(json.dumps(dict(receipt=ident(OUT),preserved=len(preserved),files_with_receipt=len(files)+1,manual_delta=manual_delta)))
