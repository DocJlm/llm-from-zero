"""Accept the reader entry and authored section/answers; preserve model runtime state."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]
PARENT='522d90b9147b9093572560d6b4b67c7b249f4e14'
LAB='labs/109-latent-image-generation/'
CANDIDATE='research/reading/multimodal-latent-image-course-candidate.md'
OUT='research/latent-image-section8-acceptance-v1.json'
NOTE='research/reading/multimodal-latent-image-section8-v1.md'
def read(p):return json.loads((ROOT/p).read_bytes())
def identity(p):
    b=(ROOT/p).read_bytes()
    return dict(path=p,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def verify(r):assert identity(r['path'])=={k:r[k] for k in ('path','bytes','sha256')},r['path']
def write_new(p, obj):
    assert not (ROOT/p).exists(),p
    (ROOT/p).write_bytes((json.dumps(obj,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))

assert not (ROOT/OUT).exists()
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==PARENT
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=ROOT)
assert not subprocess.check_output(['git','diff','--name-only','--','docs'],cwd=ROOT)
mutable={'HANDOFF.md','research/implementation-log.md','research/curriculum-multimodal.md',
         'research/reading/multimodal-latent-image-intake-v1.md',LAB+'README.md',CANDIDATE}
prior_path='research/latent-image-d-design-acceptance-v1.json';prior=read(prior_path)
preserved={r['path']:r for r in prior['files']+prior['prior_bound_files_preserved']+[identity(prior_path)]
           if r['path'] not in mutable}
for r in preserved.values():verify(r)
static1=read('research/latent-image-section8-static-v1.json')
static2=read('research/latent-image-section8-static-v2.json')
verify(static2['candidate'])
assert static2['sections1_7_body_preserved'] and static2['worked_exercises']==6 and static2['math']==768
assert static2['display_math']==154 and static2['subsections']==141 and not static2['warnings']
before='小于0.01 nats/image只是本实验的终点门槛'
after='不超过0.01 nats/image只是本实验的终点门槛'
current=(ROOT/CANDIDATE).read_bytes();assert current.count(after.encode('utf-8'))==1
reconstructed=current.replace(after.encode('utf-8'),before.encode('utf-8'),1)
assert len(reconstructed)==static1['candidate']['bytes']
assert hashlib.sha256(reconstructed).hexdigest()==static1['candidate']['sha256']
finite_path='research/latent-image-answers-check-v1.json';finite=read(finite_path)
assert finite['passed'] and finite['check_count']==9 and all(c['passed'] for c in finite['checks'])
assert finite['sources'][2]==static1['candidate']
for r in finite['sources'][:2]:verify(r)
assert finite['complete_models_run']==finite['optimizer_steps']==finite['GPU_calls']==0
assert not finite['old_numerical_scripts_rerun']
for p,count in [(LAB+'b-plan-v1.json',163),(LAB+'c-plan-v1.json',35),(LAB+'d-plan-v1.json',250),
                ('labs/108-image-diffusion/b-plan-v1.json',60),('labs/108-image-diffusion/c-plan-v1.json',28),
                ('labs/108-image-diffusion/d-plan-v1.json',102)]:
    jobs=read(p)['jobs'];assert len(jobs)==count and all(j['status']=='not_started' and j['actual_results'] is None for j in jobs)
assert not read(LAB+'d-bindings-v1.json')['runtime_satisfied']
assert read(LAB+'d-bindings-v1.json')['definition_resolved']
assert not read('labs/108-image-diffusion/d-bindings-v1.json')['runtime_satisfied']
for p in [LAB+'README.md',LAB+'A_GUIDE_V1.md']:
    for link in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)',(ROOT/p).read_text(encoding='utf-8')):
        if not link.startswith('https://'):assert (ROOT/p).parent.joinpath(link).exists(),link
marker='下方保留历史迁移记录。'.encode('utf-8');suffix=(ROOT/'HANDOFF.md').read_bytes().split(marker,1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'

p=ROOT/'research/reading/multimodal-latent-image-intake-v1.md';s=p.read_bytes().decode('utf-8')
latest='最新状态（2026-10-18，父522d90b9）：Lab109 A指南/只读入口、第8节18小节及六份完整题面/推导答案已写成。候选八节141主小节+6题，189374B/SHA863006c84ae8b64e4eaa9dcc2bb17d14f1af3b81c3912f4aa24a17fb64265a46；723591严格768公式/154显示式/11表/38来源，df989f首轮9项新答案/入口有限核对通过。前七节正文、B/C/D完整方案与未运行状态保持。见`../latent-image-section8-acceptance-v1.json`。下一步六类解析交互，再全章复读、正式接入和网页验收；Goal active。'
s,n=re.subn(r'^最新状态[^\n]+',latest,s,count=1,flags=re.M);assert n==1
s=s.replace('当前第1—7节已形成候选，其余待写，不计正式全书覆盖数。','当前第1—8节与六份答案已形成候选，交互/全章验收仍待，不计正式全书覆盖数。',1)
s=s.replace('当前只是题目范围，尚无正式题面/解答，不计完成。','现已按此范围形成六份完整题面/解答；作者已复读与有限核对，尚未正式接入。',1)
head=s.split('## 下一步的明确顺序',1)[0]
s=head+'''## 下一步的明确顺序

1. A读者入口、八节正文与六份答案完成，旧B/C/D输入、合同、结果和未运行状态保持，不重开已闭合设计或重复研究。
2. 按上述六类交互实现可手算输入与实时数字输出，沿用当前VitePress/Vue组件规范；无模型/权重/网络调用，无虚构训练曲线，验证键盘与窄屏。
3. 作者全章复读，处理组件与文字衔接和相关页元数据，严格公式/链接/构建与本地整页验收后正式接入1613。新交互检查不代替完整模型实验。
4. 每批持续私有commit/push。随后推进1614及剩余多模态、17编、模型家族与原文/Datawhale阅读；全书完整验收后再公开仓库和Pages，Goal保持active。
'''
p.write_bytes(s.encode('utf-8'))
summary='''## 2026-10-18：1613第八节与六题、Lab109 A读者入口

父522d90b9147b9093572560d6b4b67c7b249f4e14，feb3c8核洁净/HEAD=origin/main；上一D轮为progress。新增A_GUIDE与标准库只读CLI，旧九报告121项只读核身份，不重复运行。候选完成八节141主小节+六题推导答案，前七节正文保持，code现指向Lab109。

f17db6初次严格静态768公式/154显示式/11表/38来源，无警告；df989f首轮9项新检查通过（六题有理数/有限差分/注意力、三CLI模式/四非法参数及旧报告保持），没有Torch/模型/优化器/GPU。98131e/22dee8作者完整复读新第8节与A指南，87c129/02fbce复读六答案，29cfbe/556cfe审代码与报告。自审将“小于0.01”修为“不超过0.01”，723591最终v2静态通过，原v1与数值报告不改；接收逆替换核初始身份。

最终候选189374B/SHA863006c84ae8b64e4eaa9dcc2bb17d14f1af3b81c3912f4aa24a17fb64265a46，接收latent-image-section8-acceptance-v1.json。f789c6核PRIVATE；正式仍237内容+7导航，本批无build/browser/新上游阅读/Datawhale信用/独立代理。B163/C35/D250全未启动、runtime仍false。下一步六类解析交互，再全章复读/正式接入/网站验收；全书范围与Goal active保持。
'''
p=ROOT/'research/implementation-log.md';p.write_bytes(p.read_bytes()+('\n\n'+summary).encode('utf-8'))
p=ROOT/'research/curriculum-multimodal.md';b=p.read_bytes();anchor='> 2026-10-18 Lab109 D：'.encode('utf-8');assert b.count(anchor)==1
prefix='> 2026-10-18 1613第八节/六答案：八节141主小节+6完整答案，A指南/只读入口已成；9项新有限检查与768公式/154显示式静态通过。前七节正文/原B/C/D与失败证据保持。见latent-image-section8-acceptance-v1.json。下一步六类解析交互、全章复读与正式站点验收，正式计数未增加。\n>\n'.encode('utf-8')
p.write_bytes(b.replace(anchor,prefix+anchor,1))
top='''# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-18，1613八节与六答案已写成）**：Goal active。父522d90b9147b9093572560d6b4b67c7b249f4e14，feb3c8核洁净/HEAD=origin/main，上一D轮为progress。接收research/latent-image-section8-acceptance-v1.json。整书未完成/未公开。
>
> **下一步直接做交互**：按intake六类解析交互——形状/字节、编码碰撞、潜尺度SNR、交叉注意力、CFG混合、两阶段成本。遵循当前VitePress/Vue组件结构，核键盘/窄屏与数字；不要重新研究已定B/C/D、重跑旧模型检查或扩大源码审计。然后作者全章复读、严格公式/链接、正式页与related接入、全站构建和本地整页验收。完整模型流程按用户要求交付实验设计，不默认训练/下载权重/租GPU。
>
> 候选research/reading/multimodal-latent-image-course-candidate.md完成8节141主小节+6答案，189374B/SHA863006c84ae8b64e4eaa9dcc2bb17d14f1af3b81c3912f4aa24a17fb64265a46。f17db6首静态，723591最终v2：768公式/154显示式/11表/38来源；前七节正文保持。唯一审后修正8.9“小于0.01”→“不超过0.01”，旧v1与数值报告不改，接收器可逆重建初始SHA。未正式接入1613，正式仍237内容+7导航，本批无build/browser。
>
> Lab109新增A_GUIDE_V1.md和a_read_evidence.py，只读九份旧报告/核SHA，121项旧检查未重跑。df989f首次9项新有限检查通过：6答案有理数/中心差分/注意力，以及CLI三模式、四非法参数、旧报告保持。98131e/22dee8复读新第8节/A指南，87c129/02fbce复读六答案，29cfbe/556cfe读脚本和报告；仅作者自审，无独立审阅或全章复读信用。
>
> B/C/D完整规格冻结，B163/C35/D250作业均not_started/actual_results=null；完整执行器未实现。D53配置、21个B别名仅执行一次；222000完整登记更新含已有B99000、新增123000，诊断12584。C资源门槛definition_resolved=true、runtime_satisfied=false，旧c-bindings.pending历史不改。A121/材料11/B18/C修正15/D23均为旧有限检查，C初始浮点容差失败与获取422保留。
>
> 原创384图216/72/96划分固定，评分Δ/4。缓存CPU FP32/batch1、KL存μ/ℓ后重抽，训练global24随机槽分片。C推理保留规范批和设备RNG身份：50k/13000批；C50k数组预算52019200000B、D预留58294861824B，实际空间与峰值未知。D双优化器G后重算fake/D合批forward，只整循环提交；不可推广为AMP原子双更新。
>
> 新建B/C指标环境按ENVIRONMENT_ADDENDUM用Python3.12系列/NumPy1.26.4，实际patch/wheel门槛未过；旧3.13.7有限报告保持。C历史3.8.5/Torch1.7环境未验证，原APIset_deterministic；cin256-v2 f4/64²3/VQ8192×3/context512/classes1001，权重只HEAD1827378153B、正文0/SHA未知，未取得真实图集/特征器权重。
>
> 历史阅读范围见各ledger：GenEval21页、LDM47、VAE/CFG各14、VQ47、LPIPS14、ADM45；TTUR仅5—7页；implementation34/34文字、execution13全文3679行/2部分589行。D只新读Torch1.7两函数78行。本批无新上游、论文或Datawhale全文信用。Lab108 B60/C28/D102未启动/runtimefalse，旧Gloo失败与1612网页证据保持。1503—1514独立审阅11发现已关闭，不重派、不扩16xx授权。
>
> f789c6核PRIVATE，每批持续commit/push。17方向、模型家族、原文带读、真实Datawhale逐篇阅读与全首版公开目标保持；完整验收前不公开仓库/Pages。历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2不变。

'''
(ROOT/'HANDOFF.md').write_bytes(top.encode('utf-8')+marker+suffix)
new={LAB+'A_GUIDE_V1.md',LAB+'a_read_evidence.py','research/check-latent-image-section8-v1.mjs',
     'research/latent-image-section8-static-v1.json','research/latent-image-section8-static-v2.json',
     'research/check-latent-image-answers-v1.py',finite_path,NOTE,'research/accept-latent-image-section8-v1.py'}
files=sorted(mutable|new)
write_new(OUT,dict(created_at=datetime.now(timezone.utc).isoformat(),parent=PARENT,goal_status='active',
    previous_goal_turn_classification='progress',scope='A reader entry, authored section8 and six answers; no formal chapter acceptance',
    candidate=identity(CANDIDATE),static=identity('research/latent-image-section8-static-v2.json'),finite=identity(finite_path),
    finite_first_tool='df989f',static_tools=['f17db6','723591'],private_repo_tool='f789c6',
    author_review_tools=['98131e','22dee8','87c129','02fbce','29cfbe','556cfe'],
    narrow_edit=dict(before=before,after=after,prior_candidate=static1['candidate'],reverse_reconstruction_verified=True,
                    exercise_content_unchanged=True,numerical_reexecution=False),
    completed_sections=8,main_subsections=141,worked_exercises=6,finite_check_count=9,
    sections1_7_preserved=True,prior_checks_rerun=False,whole_chapter_reread=False,independent_review=False,
    new_build_or_browser=False,new_source_reading=False,new_datawhale_credit=False,runtime_satisfied=False,public_release=False,
    pending=['six interactive demonstrations','full chapter reread and formal1613 with site/browser acceptance','remaining book and final public launch'],
    handoff_history=dict(bytes=len(suffix),sha256=hashlib.sha256(suffix).hexdigest()),
    prior_bound_files_preserved=list(preserved.values()),files=[identity(p) for p in files],
    staged_validation=dict(expected_files_with_receipt=len(files)+1,require_index_exact_bytes=True)))
print(json.dumps(dict(receipt=identity(OUT),prior_preserved=len(preserved),files_with_receipt=len(files)+1)))
