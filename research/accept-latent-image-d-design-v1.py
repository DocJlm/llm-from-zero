"""Receive D design and finite evidence without promoting runtime gates."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,subprocess

ROOT=Path(__file__).resolve().parents[1];PARENT='c0ed439e9c0fd201f5c505c0061c09092c627039'
LAB='labs/109-latent-image-generation/';RESULT=LAB+'results/d-design-first-v1/'
NOTE='research/reading/multimodal-latent-image-d-resources-v1.md'
LEDGER='research/reading/multimodal-latent-image-d-resources-v1-ledger.json'
OUT='research/latent-image-d-design-acceptance-v1.json'


def read(p):return json.loads((ROOT/p).read_bytes())


def ident(p):
    b=(ROOT/p).read_bytes();return dict(path=p,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def verify(r):assert ident(r['path'])=={k:r[k] for k in ('path','bytes','sha256')},r['path']


def dump(p,obj):
    assert not (ROOT/p).exists(),p
    (ROOT/p).write_bytes((json.dumps(obj,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))


assert not (ROOT/OUT).exists() and not (ROOT/LEDGER).exists()
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==PARENT
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=ROOT)
assert not subprocess.check_output(['git','diff','--name-only','--','docs'],cwd=ROOT)
manifest='research/manifests/multimodal-latent-image-d-resources-v1.json';m=read(manifest)
assert m['complete'] and not m['failures'] and len(m['files'])==5 and not m['installed']
for r in m['files']:verify(r)
freeze_path='research/latent-image-d-design-freeze-v1.json';freeze=read(freeze_path)
for r in freeze['files']:verify(r)
report_path=RESULT+'report.json';report=read(report_path);verify(report['source_freeze'])
assert report['passed'] and report['check_count']==23 and all(c['passed'] for c in report['checks'])
assert report['model_runs']==report['optimizer_steps']==report['process_groups_started']==report['CUDA_calls']==0
assert not report['runtime_satisfied'] and not report['prior_labs_rerun'] and len(report['artifacts'])==12
for r in report['artifacts']:verify(r)
bindings=read(LAB+'d-bindings-v1.json');plan=read(LAB+'d-plan-v1.json')
assert bindings['definition_resolved'] and not bindings['runtime_satisfied'] and len(bindings['aliases'])==21
assert len(plan['jobs'])==250 and all(j['status']=='not_started' and j['actual_results'] is None for j in plan['jobs'])
assert read(LAB+'c-bindings-v1.json')['external_gates'][0]['definition_pending'] is True
assert bindings['external_gates'][0]['definition_resolved'] and not bindings['external_gates'][0]['runtime_satisfied']
mutable={'HANDOFF.md','research/implementation-log.md','research/curriculum-multimodal.md',
         'research/reading/multimodal-latent-image-intake-v1.md',LAB+'README.md'}
prior_path='research/latent-image-c-design-acceptance-v1.json';prior=read(prior_path)
preserved={r['path']:r for r in prior['files']+prior['prior_bound_files_preserved']+[ident(prior_path)] if r['path'] not in mutable}
assert len(preserved)==612
for r in preserved.values():verify(r)
for path,count in [(LAB+'b-plan-v1.json',163),(LAB+'c-plan-v1.json',35),('labs/108-image-diffusion/b-plan-v1.json',60),
                   ('labs/108-image-diffusion/c-plan-v1.json',28),('labs/108-image-diffusion/d-plan-v1.json',102)]:
    js=read(path)['jobs'];assert len(js)==count and all(j['status']=='not_started' and j['actual_results'] is None for j in js)
assert not read('labs/108-image-diffusion/d-bindings-v1.json')['runtime_satisfied']
for p in [LAB+'README.md',LAB+'D_SPEC_V1.md',LAB+'ENVIRONMENT_ADDENDUM_V1.md']:
    for link in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)',(ROOT/p).read_text(encoding='utf-8')):
        if not link.startswith('https://'):assert (ROOT/p).parent.joinpath(link).exists(),link
marker='下方保留历史迁移记录。'.encode('utf-8');suffix=(ROOT/'HANDOFF.md').read_bytes().split(marker,1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'

base='.references/multimodal-latent-image/d-resources-v1/'
dump(LEDGER,dict(created_at=datetime.now(timezone.utc).isoformat(),reader='root',observations=ident(NOTE),acquisition=ident(manifest),
    new_partial_code=[dict(source=ident(base+'torch-init-1.7.0.py'),ranges=[[328,400],[402,406]],lines_read=78,
        tool='714942',observations=['Legacy set_deterministic calls the C global flag; modern API name cannot simply be copied into1.7',
        'Docstring lists deterministic alternatives/errors and CUBLAS workspace precondition','Query returns current flag; neither function was executed'])],
    adopted_docs=[dict(source=ident(base+'numpy-1.26.4.html'),scope='release introduction and supported Python3.9-3.12',
        tools=['f79d3c','714942'],observation='Observed3.13.7/1.26.4 report is not a supported fresh-install recipe'),
        dict(source=ident(base+'python-3.12.10.html'),scope='release identity and series/patch context only',
             observation='No claim this old patch is current latest; actual patch must be locked at runtime'),
        dict(source=ident(base+'amp-2.9.html'),scope='gradient accumulation and multiple-model/loss/optimizer sections',
             observation='Separate optimizer steps may skip independently; one final scaler.update is not an atomic two-optimizer transaction'),
        dict(source=ident(base+'ddp-2.9.html'),scope='entry refreshed; adopted contract reused from prior fixed source reading',
             observation='DDP does not split data; no_sync covers forward; raw vs unused-row parameters differ')],
    previous_reading_reused=ident('research/reading/multimodal-image-diffusion-d-resources-v1-ledger.json'),
    previous_environment_record=ident('research/manifests/multimodal-image-diffusion-c-environment-v1.json'),
    repeated_source_tools=['f47585','2859ed','2df2fe','3116bb'],new_full_source_files=0,new_partial_code_lines=78,
    new_paper_pages=0,new_datawhale_credit=0,whole_HTML_or_library_read=False,old_Torch_imported=False,
    finite_report=ident(report_path),finite_first_tool='9ef160',models_or_GPU_run=False))

f=ROOT/'research/reading/multimodal-latent-image-intake-v1.md';s=f.read_bytes().decode('utf-8')
current='最新状态（2026-10-18，父c0ed439e）：Lab109 D已固定53训练配置/250未启动作业、21个B完整训练别名，并闭合C资源门槛定义（实际runtime仍false）。9ef160首次23项纯标准库设计/算术核对通过；B163/C35/旧有限结果/前七节不改。见`../latent-image-d-design-acceptance-v1.json`。新建B及C指标环境按补充用Python3.12系列，旧观测报告保持。下一步整理A读者入口，直接写第8节和六答案，再交互/正式验收；Goal active。'
s,n=re.subn(r'^最新状态[^\n]+',current,s,count=1,flags=re.M);assert n==1
s=s.replace('B与C主规格现已固定，D及C跨D资源门槛仍待。','B/C/D主规格现已固定，C跨D门槛定义已闭合但实际未通过。',1)
s=s.replace('B163与C35作业已固定，接续D完整设计及C跨D门槛；','B163/C35/D250均已固定，C跨D门槛定义已补齐；',1)
s=s.replace('保持B/C主合同，完成D训练/采样/评价/资源/随机恢复合同与跨表绑定，再写第8节；','保持B/C/D完整合同与跨表绑定，整理A读者入口并直接写第8节；',1)
f.write_bytes(s.encode('utf-8'))
summary='''## 2026-10-18：Lab109 D分工与资源恢复设计

父c0ed439e9c0fd201f5c505c0061c09092c627039，f47585洁净/HEAD=origin/main，上轮C为progress。固定53训练配置、250作业；21完整训练登记是B别名，只算一次。222000登记更新中99000已有B、新增123000；诊断12584，均未执行。C门槛definition_resolved=true、runtime_satisfied=false，旧c-bindings历史pending不改。

146d5c取得5官方文档/源，714942实际选读Torch1.7两函数78行；此前Torch2.9/Lightning/环境记录复用不重复计。补正B与C指标新建环境为NumPy1.26.4支持的Python3.12系列，实际patch/wheel仍需运行门槛，旧3.13.7观测报告保持；C历史环境不变。

6f1069/a90ad4全文作者自审D规格/环境补充，冻前明确world1未包装本体、双优化器D real/fake合批一次forward，以及C独立进程不建训练梯度组。d1b323冻结13源，9ef160首次23项纯标准库检查通过、13产物；0366f5全文读报告。452节点跨表图无环，C50k/13000批分片/尾批保持，缓存variance49/3对错误27/4、双优化器新fake2119/8000对旧11/40和半轮恢复拒绝为手算证据，没有Torch/模型/进程组/GPU。

接收latent-image-d-design-acceptance-v1.json，612旧绑定保持。caa761核PRIVATE，候选/正式docs未改、无build/browser/独立代理/论文/Datawhale新增。Lab109 A证据与B/C/D设计齐备，完整执行器未实现、B163/C35/D250全未启动；下一步A读者入口、第8节/六答案/交互/正式1613。旧Lab108与失败保持，全书范围不变，goal active。
'''
f=ROOT/'research/implementation-log.md';f.write_bytes(f.read_bytes()+('\n\n'+summary).encode('utf-8'))
f=ROOT/'research/curriculum-multimodal.md';b=f.read_bytes();anchor='> 2026-10-18 Lab109 C：'.encode('utf-8');assert b.count(anchor)==1
prefix='> 2026-10-18 Lab109 D：53配置/250未启动作业、21个B别名、C资源门槛定义闭合而运行false；23项纯标准库核对首次通过。见latent-image-d-design-acceptance-v1.json。A证据与B/C/D设计已齐备，直接推进A读者入口、第8节/六答案/交互/正式验收。\n>\n'.encode('utf-8')
f.write_bytes(b.replace(anchor,prefix+anchor,1))
top='''# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-18，Lab109 D已完成设计）**：Goal active。父c0ed439e9c0fd201f5c505c0061c09092c627039，f47585洁净/HEAD=origin/main，上轮C为progress。接收research/latent-image-d-design-acceptance-v1.json。整书未完成/未公开。
>
> **下一步直接回正文**：Lab109 A证据索引/B/C/D分层设计齐备，整理A读者入口，然后写1613第8节与六题完整推导答案，再交互/全章复读/严格公式链接/构建/本地网页验收和正式接入。不要再重做已定实验方案、重跑旧检查或扩成无关源码审计。完整模型执行仍按用户要求作为设计交付，默认不训练/下载权重/租GPU。
>
> D_SPEC、d-profiles/plan/bindings固定53训练配置和250作业；35FP32+18混合、B五/C四环境，global24。21完整学习登记是B别名共享一次实际运行；222000登记更新含已有B99000，新增123000，诊断12584。C的D-C-inference-resource-preflight定义闭合，runtime_satisfied/all_reports_passed保持false；旧c-bindings.pending是历史，原文件不改。
>
> 训练按全局发生槽分片；推理按完整规范批分片，C50000保留13000批/每类尾批2，原eta0消耗设备RNG按batch身份固定。缓存CPU FP32/batch1，KL存μ/ℓ并重抽；设备比较diff使用B规范缓存。双优化器诊断G=VQ-first、D101281参数，前4循环无D、24循环G24/D20，G更新后重算fake，D real/fake合批一次forward；仅整轮提交，FP32不推广混合精度原子性。
>
> d1b323冻结13源/SHAbe40b8b1a8e665e86948de90e4ee7b8284e833bdfacccea2cafd3d9687694d7b；9ef160首轮23项纯标准库核对通过，13产物在results/d-design-first-v1。452节点跨表图无环、21别名去重；variance49/3对错误27/4、新fake的φ2119/8000对旧11/40、半循环检查点拒绝都是手算/声明证据。没有Torch导入、模型、optimizer、进程组或CUDA。6f1069/a90ad4全文自审，0366f5读报告/最终双优化器段，无独立审阅。
>
> ENVIRONMENT_ADDENDUM修正新建B与C指标器为Python3.12系列/NumPy1.26.4，实际patch/wheel需D01；旧3.13.7观测报告保持，C历史3.8.5/Torch1.7不变。146d5c取得5文档/源，714942只新读Torch1.7 set_deterministic328—400/is_deterministic402—406共78行；旧Torch2.9/Lightning/环境证据不重复信用。
>
> C35作业和15修正后有限检查保持，原容差失败及获取422保留；cin256-v2 f4/64²3/VQ8192×3/context512/classes1001，权重只HEAD1827378153B、正文0字节/SHA未知，完整环境/权重/图集/特征器均未验证。C单个50k输出原数组预算52019200000B，D预留58294861824B，实际空间/峰值不编造。B163/18检查、A121旧检查、384图216/72/96及11材料检查均保持，未重跑。
>
> 前七节123小节仍151804B/SHA4aef497e88df67e3807592083ddd3daec27e34e62613f0698f6a0d30d5b4133f；c574bf静态593公式/130显示式/10表/38来源。第8节/六答案/交互/正式接入未完成；正式237内容+7导航，1612旧构建/网页/失败证据保持。本批docs未改，无build/browser。
>
> 历史阅读按ledger：GenEval21页与7文件888行、LDM47、VAE/CFG各14、VQ47、LPIPS14、ADM45；TTUR只5—7页；implementation34/34文字、execution13全文3679行/2部分589行。Lab108 B60/C28/D102未启动且门槛false，旧Gloo失败保持。1503—1514独立审阅已完成11发现关闭，授权不扩16xx。
>
> caa761核PRIVATE，持续私有commit/push；本批无新论文/Datawhale信用/代理或云费。17方向、模型家族、原文带读、真实Datawhale逐篇阅读及全首版公开全部保持。历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2不变。

'''
(ROOT/'HANDOFF.md').write_bytes(top.encode('utf-8')+marker+suffix)
new={LAB+p for p in ['D_SPEC_V1.md','ENVIRONMENT_ADDENDUM_V1.md','d-profiles-v1.json','d-plan-v1.json','d-bindings-v1.json',
                    'd-discriminator-layout-v1.json','d_author_design.py','d_verify_design.py']}
new|={p.relative_to(ROOT).as_posix() for p in (ROOT/RESULT).iterdir() if p.is_file()}
files=sorted(mutable|new|{manifest,'research/acquire-latent-image-d-v1.py','research/freeze-latent-image-d-design-v1.py',freeze_path,
    NOTE,LEDGER,'research/accept-latent-image-d-design-v1.py'})
dump(OUT,dict(created_at=datetime.now(timezone.utc).isoformat(),parent=PARENT,goal_status='active',previous_goal_turn_classification='progress',
    scope='Complete D experimental design and C gate definition; no actual distributed/model execution',
    reading=ident(LEDGER),spec=ident(LAB+'D_SPEC_V1.md'),plan=ident(LAB+'d-plan-v1.json'),bindings=ident(LAB+'d-bindings-v1.json'),
    report=ident(report_path),first_check_tool='9ef160',author_review_tools=['6f1069','a90ad4','0366f5'],private_repo_tool='caa761',
    counts=dict(training_profiles=53,jobs=250,aliases=21,finite_checks=23,artifact_files=13,new_source_lines=78,model_runs=0),
    definition_resolved=True,runtime_satisfied=False,prior_checks_rerun=False,new_build_or_browser=False,new_agents=False,
    new_paper_reading=False,new_datawhale_credit=False,public_release=False,candidate_unchanged=True,
    pending=['A reader entry','section8 and six full answers','interactions/full chapter/formal1613','remaining book and final public launch'],
    handoff_history=dict(bytes=len(suffix),sha256=hashlib.sha256(suffix).hexdigest()),
    prior_bound_files_preserved=list(preserved.values()),files=[ident(p) for p in files],
    staged_validation=dict(expected_files_with_receipt=len(files)+1,require_index_exact_bytes=True)))
print(json.dumps(dict(receipt=ident(OUT),preserved=len(preserved),files_with_receipt=len(files)+1)))
