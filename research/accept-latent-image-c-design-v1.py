"""Receive C design and limited source reading/probes; retain every failure."""
from pathlib import Path
from datetime import datetime,timezone
import ast
import hashlib
import json
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1];PARENT='79ccda5442c21109b5fe1115e83ad99d90634bed'
LAB='labs/109-latent-image-generation/'
NOTE='research/reading/multimodal-latent-image-c-open-v1.md'
LEDGER='research/reading/multimodal-latent-image-c-open-v1-ledger.json'
OUT='research/latent-image-c-design-acceptance-v1.json'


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
manifests=[f'research/manifests/multimodal-latent-image-c-{x}-v1.json' for x in ['open','inputs','deps']]
ms=[read(p) for p in manifests]
assert [len(m['files']) for m in ms]==[1,2,8]
assert ms[0]['complete'] and not ms[1]['complete'] and ms[2]['complete']
for m in ms:
    for r in m['files']:verify(r)
assert ms[0]['model_weight_body_bytes_read']==0 and not ms[2]['package_installed']
for version in [1,2]:
    f=read(f'research/latent-image-c-design-freeze-v{version}.json')
    for r in f['files']:verify(r)
failed_path=LAB+'results/c-design-first-v1/report.json';failed=read(failed_path)
assert not failed['passed'] and failed['check_count']==8 and sum(c['passed'] for c in failed['checks'])==7
report_path=LAB+'results/c-design-v2/report.json';report=read(report_path)
assert report['passed'] and report['check_count']==15 and all(c['passed'] for c in report['checks'])
assert report['ClassEmbedder_constructed'] and not report['full_LDM_constructed'] and not report['checkpoint_loaded']
assert report['optimizer_updates']==0 and not report['model_sampling'] and not report['runtime_satisfied']
assert len(report['artifacts'])==11
for r in report['artifacts']:verify(r)
for r in report['loaded_definitions']:verify(r['source'])
plan=read(LAB+'c-plan-v1.json')
assert len(plan['jobs'])==35 and all(j['status']=='not_started' and j['actual_results'] is None for j in plan['jobs'])
assert not read(LAB+'c-bindings-v1.json')['runtime_satisfied']

mutable={'HANDOFF.md','research/implementation-log.md','research/curriculum-multimodal.md',
         'research/reading/multimodal-latent-image-intake-v1.md',LAB+'README.md','THIRD_PARTY_NOTICES.md'}
prior_path='research/latent-image-b-design-acceptance-v1.json';prior=read(prior_path)
preserved={r['path']:r for r in prior['files']+prior['prior_bound_files_preserved']+[ident(prior_path)] if r['path'] not in mutable}
assert len(preserved)==573
for r in preserved.values():verify(r)
for path,count in [(LAB+'b-plan-v1.json',163),('labs/108-image-diffusion/b-plan-v1.json',60),
                   ('labs/108-image-diffusion/c-plan-v1.json',28),('labs/108-image-diffusion/d-plan-v1.json',102)]:
    jobs=read(path)['jobs'];assert len(jobs)==count and all(j['status']=='not_started' and j['actual_results'] is None for j in jobs)
assert read('labs/108-image-diffusion/d-bindings-v1.json')['runtime_satisfied'] is False
license_pairs=[('.references/multimodal-latent-image/implementation-v1/ldm/LICENSE','LDM-MIT.txt'),
    ('.references/multimodal-latent-image/implementation-v1/taming/License.txt','Taming-MIT.txt'),
    ('.references/multimodal-latent-image/c-deps-v1/albumentations/LICENSE','Albumentations-0.4.3-MIT.txt')]
for p,name in license_pairs:assert (ROOT/p).read_bytes()==(ROOT/LAB/'licenses'/name).read_bytes()
for p in [LAB+'README.md',LAB+'C_SPEC_V1.md',LAB+'C_SOURCES_V1.md']:
    for link in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)',(ROOT/p).read_text(encoding='utf-8')):
        if not link.startswith('https://'):assert (ROOT/p).parent.joinpath(link).exists(),link
marker='下方保留历史迁移记录。'.encode('utf-8');suffix=(ROOT/'HANDOFF.md').read_bytes().split(marker,1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'

base='.references/multimodal-latent-image/c-deps-v1/albumentations/'
note=(ROOT/NOTE).read_text(encoding='utf-8')
rows=re.findall(r'^\| (transforms.py|functional.py) (\d+)—(\d+) \| (.+) \|$',note,re.M)
assert len(rows)==11
records=[]
for name,a,b,observation in rows:
    p=base+'albumentations/augmentations/'+name
    records.append(dict(source=ident(p),ranges=[[int(a),int(b)]],observation=observation,status='selected_range_actually_read'))
assert sum(b-a+1 for r in records for a,b in r['ranges'])==158
assert len((ROOT/base/'LICENSE').read_text(encoding='utf-8').splitlines())==21
dump(LEDGER,dict(created_at=datetime.now(timezone.utc).isoformat(),reader='root',observations=ident(NOTE),
    acquisitions=[ident(p) for p in manifests],failed_acquisition=dict(tool='eac40a',state='terminal exit1 after two maps',reason='GitHub422 missing0.4.3 ref'),
    package_sdist=dict(source=ident('.references/multimodal-latent-image/c-deps-v1/albumentations-0.4.3.tar.gz'),members=101,
        extracted_selected_files=3,installed=False,all_members_read=False),
    full_new_text=[dict(source=ident(base+'LICENSE'),ranges=[[1,21]],observation='MIT source licence and named2017 copyright; not a model/data licence')],
    partial_new_code=records,counts=dict(full_new_text_files=1,full_new_text_lines=21,partial_new_code_files=2,partial_new_code_lines=158,
        new_paper_pages=0,new_datawhale_credit=0),source_read_tools=['cfac9b','742d08','981aaf','3901cd'],
    label_maps=[dict(source=ident('.references/multimodal-latent-image/c-inputs-v1/ldm/data/'+name),machine_parsed_records=1000,
        actual_human_read_ids=[25,187,448,992],human_unread_records=996,observation='Preserve original class IDs and synsets;1000 is null, not an image class')
        for name in ['index_synset.yaml','imagenet_clsidx_to_label.txt']],
    official_docs=[dict(source=ident('.references/multimodal-latent-image/c-deps-v1/docs/imagenet-download.html'),scope='visible main download/access-terms text',
        url='https://www.image-net.org/download.php',observation='Validation50000 and access terms; no acceptance or image retrieval',tool='3901cd'),
        dict(source=ident('.references/multimodal-latent-image/c-deps-v1/docs/torch-load-2.9.html'),scope='load signature,CPU mapping,weights_only parameter and notes',
        url='https://docs.pytorch.org/docs/2.9/generated/torch.load.html',observation='Loading dictionary or metadata is not model compatibility; do not silently use unsafe fallback'),
        dict(source=ident('.references/multimodal-latent-image/c-deps-v1/docs/torch-serialization-2.9.html'),scope='weights_only default/allowlist/static-analysis limitations section',
        url='https://docs.pytorch.org/docs/2.9/notes/serialization.html',observation='Default changed in2.6; static global listing can miss dynamically built types')],
    repeated_existing_reading_not_new_credit=['LDM README/config/environment/Notebook and selected core paths','taming ImagePaths/LICENSE','Clean-FID selected path'],
    finite_first_failure=ident(failed_path),finite_corrected_result=ident(report_path),full_legacy_environment=False,
    full_LDM_run=False,ImageNet_images_read_or_downloaded=False,whole_source_archives_read=False))

f=ROOT/'research/reading/multimodal-latent-image-intake-v1.md';s=f.read_bytes().decode('utf-8')
current='最新状态（2026-10-18，父79ccda54）：Lab109 C原始cin256-v2主复现规格及35未启动作业完成；仅HEAD核1.827GB入口、权重正文0字节，runtime_satisfied=false。原噪声表容差失败保持，8b0699修正版15项有限CPU接口/设计核对通过。B163/原材料/前七节不改。见`../latent-image-c-design-acceptance-v1.json`。下一步D闭合资源/多GPU/恢复与C外部门槛，再A读者入口、第8节/六答案/交互/正式验收；Goal active。'
s,n=re.subn(r'^最新状态[^\n]+',current,s,count=1,flags=re.M);assert n==1
s=s.replace('B现已固定，C/D仍待。','B与C主规格现已固定，D及C跨D资源门槛仍待。',1)
s=s.replace('B四路线163作业已固定，接续C/D完整设计；','B163与C35作业已固定，接续D完整设计及C跨D门槛；',1)
s=s.replace('保持B完整合同，完成C/D训练/采样/评价/资源/随机恢复合同，再写第8节；','保持B/C主合同，完成D训练/采样/评价/资源/随机恢复合同与跨表绑定，再写第8节；',1)
f.write_bytes(s.encode('utf-8'))
summary='''## 2026-10-18：Lab109 C原始类别LDM复现规格

父79ccda5442c21109b5fe1115e83ad99d90634bed，0f8350核洁净/HEAD=origin/main，上轮B为progress。C采用a506df5的cin256-v2、64²3/VQ8192×3/context512/classes1001；d0f217仅HEAD作者权重HTTP200/1827378153B，未读正文、SHA未知。35作业全部not_started，完整权重/图集/特征器/历史lock未取得或通过，runtime_satisfied=false；D-C资源门槛待D定义。

eac40a取得两1000条类别表后Git0.4.3引用422，原失败保留；f38df6改用已核PyPI0.4.3 sdist3172871B/101成员，只展开3文件未安装。新增Alb许可21行全文、两源文件158行选读；两标签表只人工核ID25/187/448/992，其余机器解析。默认短边OpenCV线性/最近偶数/中心裁剪证据明确，原LDM/taming/Clean-FID阅读不重复计。官方文档采用范围在ledger。

e0b432/ed8f08全文自审C规格，1544ec修C02隐含真实数据依赖并冻结21源。163dcb首轮噪声表绝对1e-17容差失败，e38c14终态；c995ac确认最大差1.0408340855860843e-17。6c4bae另冻结v2，8b0699修正尺度容差并拒错误beta表后15项通过，12产物；原协议/失败不改。只运行手工ClassEmbedder512512参数与旧预处理小数组/调度，没有完整LDM/权重/采样/训练/FID/GPU。a7b010审阅15项结果，长数组机器核。

接收latent-image-c-design-acceptance-v1.json，573旧绑定保持；软件MIT原文三份和来源说明加入，THIRD_PARTY_NOTICES补记，不将软件许可套权重/数据。8a9f5a核PRIVATE，docs未改，无build/browser/论文/Datawhale新信用/独立代理。B163/A121/384图及前七节候选保持，Lab108与旧失败保持。下一步D完整资源/分布式/恢复与C跨表门槛，再第8节/六答案/交互/正式1613；全书goal active。
'''
f=ROOT/'research/implementation-log.md';f.write_bytes(f.read_bytes()+('\n\n'+summary).encode('utf-8'))
f=ROOT/'research/curriculum-multimodal.md';b=f.read_bytes();anchor='> 2026-10-18 Lab109 B：'.encode('utf-8');assert b.count(anchor)==1
prefix='> 2026-10-18 Lab109 C：原始cin256-v2主复现规格/35未启动作业，修正前失败保留、15项有限CPU检查通过；完整运行门槛仍false。见latent-image-c-design-acceptance-v1.json。下一步D及C跨D资源门槛，再第8节/六答案/交互/正式验收。\n>\n'.encode('utf-8')
f.write_bytes(b.replace(anchor,prefix+anchor,1))
top='''# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-18，Lab109 C主规格）**：Goal active。父79ccda5442c21109b5fe1115e83ad99d90634bed，0f8350洁净且HEAD=origin/main，上轮B有实际进展。本批接收research/latent-image-c-design-acceptance-v1.json。整书未完成/未公开。
>
> **下一步直接做D**：读Lab109 B_SPEC/C_SPEC、b/c-design/plan/bindings和research/reading/multimodal-latent-image-c-open-v1.md。B163与C35模型作业均未启动，主设计已固定。D闭合CPU/单GPU/DDP训练、全局分母/累积/AMP/EMA时钟、冻结AE缓存、恢复与资源；C独立样本多GPU分片/解码/指标/磁盘，并定义D-C-inference-resource-preflight。用新绑定说明补齐设计，不伪造运行通过。然后A读者入口、第8节、六答案、交互/正式1613。
>
> C固定LDM a506df5756472e2ebaf9078affdde2c4f1502cd4的cin256-v2：f4、64²3连续潜、VQ8192×3、context512、1001类含null1000；scale1/use_ema=false，公开权重是否EMA导出和空条件训练概率仍未知。与cin.zip的f8/分类器路径分开。d0f217 HEAD200/1827378153B/ETag6ceb93e9-5db6bed07cb6f，只读头，权重正文0字节、实际SHA未知。环境/数据/特征器/完整模型仍未验证，runtime_satisfied=false。
>
> eac40a两类别表取得后Git0.4.3引用422，原manifest complete=false及失败记录保持；f38df6使用PyPI sdist3172871B/SHA358318cc2f8b5ef5a2cb9834d751172cc4c64fa1ef9c8ed9bb9a0ac7afa25b87，101成员只展开3文件未安装。Alb许可21行全文、两代码158行选读，类别各1000机器解析/各4条人工读。短边OpenCV线性、最近偶数取整和中心crop已核，非LSUN/PILbicubic。旧LDM/taming/评价阅读不重计。
>
> 1544ec冻结v1；163dcb第8项噪声表容差失败，e38c14确认exit1，c995ac差1.0408340855860843e-17；原script/freeze/report保持。6c4bae冻结v2，8b0699按尺度float64容差且拒错误schedule后15项通过，12产物在results/c-design-v2。只手工ClassEmbedder512512参数(5,1,512)前向/非法索引、具体DDIM表及小数组预处理；未构造完整LDM、未读checkpoint、无optimizer/模型采样/真实FID/GPU。当前Torch2.9.1+cpu/OpenCV4.12，不称原旧环境复现。
>
> C35作业含Notebook24、18诊断、6个50000、重建/恢复/CPU/终点/人工条件审查。生成301376、重建50400、NFE112725280、API19533360、人工6312×2皆计划；50000原始图39.32GB，必须在D纳入存储预算。原采样最后a_prev=abar[0]、eta0耗随机流保持；CPU移植与a_prev=1修改独立。e0b432/ed8f08全文自审，a7b010读15结果；无独立代理。
>
> 原B四路线163作业/18设计检查、A121旧检查、384图216/72/96及11材料检查保持，未重跑。前七节123小节仍151804B/SHA4aef497e88df67e3807592083ddd3daec27e34e62613f0698f6a0d30d5b4133f；c574bf静态593公式/130显示式/10表/38来源。第8节/六答案/交互/正式接入仍待；正式237内容+7导航，旧1612构建/网页及失败证据保持。
>
> 全部历史阅读按ledger保留：GenEval21页/7文件888行、LDM47、VAE/CFG各14、VQ47、LPIPS14、ADM45；TTUR只5—7页，implementation34/34文字已读，execution13全文3679行/2部分589行。不要再全面审计已读/未采用代码。Lab108 B60/C28/D102未启动、C门槛false，旧Gloo失败不改。
>
> 本批三份MIT原字节许可与C_SOURCES、THIRD_PARTY_NOTICES已补；不把软件许可套到独立权重/数据。8a9f5a核PRIVATE，持续私有commit/push。无新论文/Datawhale信用、build/browser/代理；1503—1514审阅已完成11发现关闭，旧授权不扩16xx。17方向/家族/带读/真实Datawhale/最终公开范围全部保持。历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2不变。

'''
(ROOT/'HANDOFF.md').write_bytes(top.encode('utf-8')+marker+suffix)
new={LAB+p for p in ['C_SPEC_V1.md','C_SOURCES_V1.md','c-design-v1.json','c-plan-v1.json','c-bindings-v1.json',
                    'c_author_design.py','c_verify_design.py','c_verify_design_v2.py']}
for folder in ['results/c-design-first-v1','results/c-design-v2','licenses']:
    new|={p.relative_to(ROOT).as_posix() for p in (ROOT/LAB/folder).iterdir() if p.is_file()}
new|={f'research/{kind}-latent-image-c-{name}-v{v}.{ext}' for kind,name,v,ext in [
    ('acquire','open',1,'py'),('acquire','inputs',1,'py'),('acquire','deps',1,'py'),
    ('freeze','design',1,'py'),('freeze','design',2,'py')]}
new|={'research/latent-image-c-design-freeze-v1.json','research/latent-image-c-design-freeze-v2.json'}
files=sorted(mutable|new|set(manifests)|{NOTE,LEDGER,'research/accept-latent-image-c-design-v1.py'})
dump(OUT,dict(created_at=datetime.now(timezone.utc).isoformat(),parent=PARENT,goal_status='active',previous_goal_turn_classification='progress',
    scope='C primary reproduction specification,35 unstarted jobs,selected reading and15 corrected finite checks; D binding still pending',
    reading=ident(LEDGER),spec=ident(LAB+'C_SPEC_V1.md'),plan=ident(LAB+'c-plan-v1.json'),bindings=ident(LAB+'c-bindings-v1.json'),
    failed_report=ident(failed_path),passed_report=ident(report_path),first_failed_terminal_tool='e38c14',passed_tool='8b0699',
    author_review_tools=['e0b432','ed8f08','a7b010'],private_repo_tool='8a9f5a',
    counts=dict(jobs=35,passed_finite_checks=15,new_partial_code_lines=158,new_license_lines=21,full_model_runs=0,
        failed_run_files=1,passed_run_files=12,weight_body_bytes=0),C_primary_design=True,D_external_gate_definition_pending=True,
    full_runtime_satisfied=False,new_datawhale_credit=False,new_paper_reading=False,new_build_or_browser=False,new_agents=False,public_release=False,
    pending=['D full resource/distributed/recovery design and C gate binding','A reader entry and section8/six answers',
             'interactions/formal1613','remaining book and final public launch'],
    handoff_history=dict(bytes=len(suffix),sha256=hashlib.sha256(suffix).hexdigest()),
    prior_bound_files_preserved=list(preserved.values()),files=[ident(p) for p in files],
    staged_validation=dict(expected_files_with_receipt=len(files)+1,require_index_exact_bytes=True)))
print(json.dumps(dict(receipt=ident(OUT),preserved=len(preserved),files_with_receipt=len(files)+1)))
