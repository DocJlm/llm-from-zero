"""Receive complete B experimental design, keeping all model jobs unstarted."""
from pathlib import Path
from datetime import datetime, timezone
import json
import hashlib
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]
PARENT='07100164eb659e6ff8b5c41f0c6bc40dc6f5ff8e'
LAB='labs/109-latent-image-generation/'
RESULT=LAB+'results/b-design-first-v1/'
NOTE='research/reading/multimodal-latent-image-b-design-v1.md'
OUT='research/latent-image-b-design-acceptance-v1.json'


def read(p):return json.loads((ROOT/p).read_bytes())


def ident(p):
    b=(ROOT/p).read_bytes();return dict(path=p,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def verify(r):assert ident(r['path'])=={k:r[k] for k in ('path','bytes','sha256')},r['path']


assert not (ROOT/OUT).exists()
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==PARENT
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=ROOT)
assert not subprocess.check_output(['git','diff','--name-only','--','docs'],cwd=ROOT)
freeze_path='research/latent-image-b-design-freeze-v1.json';freeze=read(freeze_path)
for r in freeze['files']:verify(r)
report_path=RESULT+'report.json';report=read(report_path);verify(report['source_freeze'])
assert report['passed'] and report['check_count']==18 and all(c['passed'] for c in report['checks'])
assert not report['model_constructed'] and report['optimizer_steps']==0 and not report['model_sampling']
assert len(report['artifacts'])==10
for r in report['artifacts']:verify(r)
plan=read(LAB+'b-plan-v1.json')
assert len(plan['jobs'])==163 and all(j['status']=='not_started' and j['actual_results'] is None for j in plan['jobs'])
assert not plan['training_runner_implemented']
mutable={'HANDOFF.md','research/implementation-log.md','research/curriculum-multimodal.md',
         'research/reading/multimodal-latent-image-intake-v1.md',LAB+'README.md'}
prior_path='research/latent-image-materials-acceptance-v1.json';prior=read(prior_path)
preserved={r['path']:r for r in prior['files']+prior['prior_bound_files_preserved']+[ident(prior_path)] if r['path'] not in mutable}
assert len(preserved)==551
for r in preserved.values():verify(r)
for letter,count in [('b',60),('c',28),('d',102)]:
    jobs=read(f'labs/108-image-diffusion/{letter}-plan-v1.json')['jobs']
    assert len(jobs)==count and all(j['status']=='not_started' and j['actual_results'] is None for j in jobs)
assert read('labs/108-image-diffusion/d-bindings-v1.json')['runtime_satisfied'] is False
for p in [LAB+'README.md',LAB+'B_SPEC_V1.md']:
    for link in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)',(ROOT/p).read_text(encoding='utf-8')):
        assert (ROOT/p).parent.joinpath(link).exists(),link
marker='下方保留历史迁移记录。'.encode('utf-8');suffix=(ROOT/'HANDOFF.md').read_bytes().split(marker,1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'

f=ROOT/'research/reading/multimodal-latent-image-intake-v1.md';s=f.read_bytes().decode('utf-8')
current='最新状态（2026-10-18，父07100164）：1613前七节与384图材料保持；Lab109 B四路线完整设计已冻结，163模型作业全部not_started/actual_results=null。8584e9首次18项设计检查通过，无模型构造或训练。见`../latent-image-b-design-acceptance-v1.json`。下一步C具体开放模型/权重与运行合同、D多GPU/恢复完整矩阵，再A读者入口、第8节/六答案/交互/正式验收；Goal active。'
s,n=re.subn(r'^最新状态[^\n]+',current,s,count=1,flags=re.M);assert n==1
s=s.replace('实际范围见`multimodal-latent-image-materials-v1.md`。下表是历史起步计划，不表示B/C/D完整规格已冻结。',
    '实际输入见`multimodal-latent-image-materials-v1.md`，B完整设计与18项有限检查见`multimodal-latent-image-b-design-v1.md`。下表为历史起步计划；B现已固定，C/D仍待。',1)
s=s.replace('接续完成B训练矩阵及C/D完整设计；','B四路线163作业已固定，接续C/D完整设计；',1)
s=s.replace('完成B/C/D训练/采样/评价/资源/随机恢复合同，再写第8节；','保持B完整合同，完成C/D训练/采样/评价/资源/随机恢复合同，再写第8节；',1)
f.write_bytes(s.encode('utf-8'))
summary='''## 2026-10-18：Lab109 B完整四路线设计

父07100164eb659e6ff8b5c41f0c6bc40dc6f5ff8e，7e490e洁净/HEAD=origin/main，上一goal轮progress。固定PIX、AE、KL、VQ四路线和163作业，全部not_started/actual_results=null；完整训练器未实现。五网络参数算表449095/449355/449351/267523/268100；KL后验缓存/全局尺度、VQ连续潜/量化解码、.1空条件训练、CFG单/双分支及完整DDIM式分别定义。

847403生成设计/逐变量/作业JSON；477e1f临时预读有括号SyntaxError未改文件，81d6ee修正完成预读。30be9c冻结12文件，8584e9首轮18项设计检查通过，保存11文件，无Torch导入/模型构造/训练/采样。像素终点KL=.00194336522709756、潜路线须待实际训练缓存，不把数学门槛当模型运行。主99000更新、额外恢复280、生成307200槽/NFE18481152/API393216/末端解码230400都是预算。

05f6d5/836997全文作者自审B规格，f92960全文读首轮报告与最终补充；没有独立代理。本批接收latent-image-b-design-acceptance-v1.json，551旧绑定保持，原384图/A121/候选前七节不改。c36001核PRIVATE，docs未改，无build/browser/新上游或Datawhale阅读信用。下一步C具体原始LDM模型/权重/许可/运行门槛、D多阶段与多GPU完整设计，再第8节/六答案/交互/正式1613；全书完整范围和goal active保持。
'''
f=ROOT/'research/implementation-log.md';f.write_bytes(f.read_bytes()+('\n\n'+summary).encode('utf-8'))
f=ROOT/'research/curriculum-multimodal.md';b=f.read_bytes();anchor='> 2026-10-18 Lab109输入：'.encode('utf-8');assert b.count(anchor)==1
prefix='> 2026-10-18 Lab109 B：PIX/AE/KL/VQ四路线完整设计、163未启动作业，18项有限设计检查通过，模型运行0。见latent-image-b-design-acceptance-v1.json；输入与候选保持。下一步C/D完整合同，再第8节/六答案/交互/正式验收。\n>\n'.encode('utf-8')
f.write_bytes(b.replace(anchor,prefix+anchor,1))
top='''# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-18，Lab109 B完整设计）**：Goal active。父07100164eb659e6ff8b5c41f0c6bc40dc6f5ff8e，7e490e核洁净/HEAD=origin/main。上一goal轮有实际进展，本轮接收research/latent-image-b-design-acceptance-v1.json。整书未完成/未公开。
>
> **下一步直接做C/D**：读labs/109-latent-image-generation/B_SPEC_V1.md、b-design/b-plan及research/reading/multimodal-latent-image-b-design-v1.md。B四路线已完整固定，不重复改起步方案或重跑材料。C确定具体原始LDM开放模型、提交/配置/权重身份与许可、预处理/采样/运行门槛；D补CPU至多GPU、多阶段/多优化器、累积/AMP/EMA、缓存/恢复/资源矩阵。再A读者入口、第8节、六答案、交互/正式1613。
>
> B固定PIX像素扩散、AE/KL/VQ潜扩散（8×8×4）。三AE参数449095/449355/449351，PIX/LAT去噪267523/268100；是形状算术，未构造模型。KL缓存μ/ℓ后每次重抽，方差含后验项；VQ扩散连续z_e、末端除s32后量化解码；条件3token含null/type，整条件.1丢弃；CFG s1单分支/s3两分支stacked。B用MSE不用GAN/LPIPS，不冒称原LDM复现。
>
> 作业163：G5/AT9/X9/AR9/DT12/DE12/S96/Z4/R7，全部not_started且actual_results=null；训练器未实现。主训练99000更新/2376000呈现，另恢复280更新；重建8064槽、生成307200槽、单分支样本评估18481152、batch调用393216、末端单图解码230400，都是计划。潜终点KL门槛须等真实训练缓存，未通过或执行任何模型门槛。
>
> 30be9c先冻结12文件（freeze SHA9abf880dfe864da3f8ba51d4e813064fb2dacd505d00637dd452cc24db7b557c），8584e9首次18项设计检查通过，11文件在results/b-design-first-v1。像素abar256=1.736657074838338e-6、训练图终点KL=.00194336522709756；仅协议算术。477e1f临时预读括号SyntaxError、81d6ee修正预读保留。05f6d5/836997全文自审规格，f92960全文读报告与最终补充；无独立审阅。
>
> 原Lab109输入和15个材料首轮产物保持：24条件×16变体384图，216/72/96划分；4e8504首次11项材料检查，Δ=.038689277351499976、半径Δ/4；只人工看24条件v00图。A索引原九批121有限检查，未重跑。训练不得读评价模板全集。B_INPUTS写成时未有完整B，其历史文字不改，以新B_SPEC为准。
>
> 1613前七节123小节保持151804B/SHA4aef497e88df67e3807592083ddd3daec27e34e62613f0698f6a0d30d5b4133f；c574bf严格静态593公式/130显示式/10表/38来源。第8节、六答案、交互、正式接入仍待。本批docs未改，无新build/browser。正式237内容+7导航；1612既有307.57秒构建/整页验收及失败记录保持。
>
> GenEval21页图文/7文件888行已读，553提示仅6条人工读；LDM47、VAE/CFG各14、VQ47、LPIPS14、ADM45及各ledger保持，TTUR只5—7页。implementation34/34文字已读，execution新增13全文3679行/2部分589行；不要再全面审计已读或未采用代码。Lab108 B60/C28/D102未启动、C runtime_satisfied=false，旧Gloo失败不改。
>
> 1503—1514独立审阅已完成、11发现关闭，旧授权不扩16xx。本批无代理/新上游通读/Datawhale信用。c36001核PRIVATE，持续私有commit/push，完整首版后才公开/Pages；17方向/家族/带读/真实Datawhale阅读全部保留。历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2保持。

'''
(ROOT/'HANDOFF.md').write_bytes(top.encode('utf-8')+marker+suffix)
new={LAB+p for p in ['B_SPEC_V1.md','b-design-v1.json','b-layout-v1.json','b-plan-v1.json','b_author_design.py','b_verify_design.py']}
new|={p.relative_to(ROOT).as_posix() for p in (ROOT/RESULT).iterdir() if p.is_file()}
files=sorted(mutable|new|{freeze_path,'research/freeze-latent-image-b-design-v1.py',NOTE,'research/accept-latent-image-b-design-v1.py'})
receipt=dict(created_at=datetime.now(timezone.utc).isoformat(),parent=PARENT,goal_status='active',previous_goal_turn_classification='progress',
    scope='Complete Lab109 B experimental design and18 finite design checks; all model jobs unstarted',
    freeze=ident(freeze_path),report=ident(report_path),note=ident(NOTE),spec=ident(LAB+'B_SPEC_V1.md'),plan=ident(LAB+'b-plan-v1.json'),
    first_verifier_tool='8584e9',author_review_tools=['05f6d5','836997','f92960'],private_repo_tool='c36001',
    counts=dict(jobs=163,finite_checks=18,artifact_files=11,main_planned_updates=99000,diagnostic_planned_updates=280,
                generation_planned_slots=307200,model_runs=0),complete_B_design=True,complete_CD_design=False,
    training_runner_implemented=False,candidate_unchanged=True,previous_A_or_material_checks_rerun=False,
    new_build_or_browser=False,new_agents=False,new_datawhale_credit=False,new_primary_reading=False,public_release=False,
    pending=['C fixed LDM models/weights/license/runtime','D full multistage/distributed/recovery/resources',
             'A reader entry and section8/six answers','interactions and formal1613','remaining book and public launch'],
    handoff_history=dict(bytes=len(suffix),sha256=hashlib.sha256(suffix).hexdigest()),
    prior_bound_files_preserved=list(preserved.values()),files=[ident(p) for p in files],
    staged_validation=dict(expected_files_with_receipt=len(files)+1,require_index_exact_bytes=True))
(ROOT/OUT).write_bytes((json.dumps(receipt,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
print(json.dumps(dict(receipt=ident(OUT),preserved=len(preserved),files_with_receipt=len(files)+1)))
