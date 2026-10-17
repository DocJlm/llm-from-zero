"""Receive selected network dependencies and the fourth candidate section."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]
PARENT='fd3d5a8507ebaee3dcedde9124cf51d939e34999'
OUT='research/latent-image-section4-acceptance-v1.json'
LEDGER='research/reading/multimodal-latent-image-condition-code-v1-ledger.json'
BASE='.references/multimodal-latent-image/'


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
assert not subprocess.check_output(['git','diff','--name-only','--','docs','labs'],cwd=ROOT)
assert not list((ROOT/'labs').glob('109-*'))
manifest_path='research/manifests/multimodal-latent-image-condition-deps-v1.json';m=read(manifest_path)
assert m['complete'] and not m['failures'] and len(m['files'])==3
for row in m['files']:verify(row)
old_manifest_path='research/manifests/multimodal-latent-image-implementation-v1.json'
index={r['path']:r for r in read(old_manifest_path)['files']+m['files']}
note_path='research/reading/multimodal-latent-image-condition-code-v1.md';note=(ROOT/note_path).read_text(encoding='utf-8')
block=note.split('## 新增实际阅读范围',1)[1].split('## 架构细节如何进入正文',1)[0]
rows=re.findall(r'^\| ([^ |]+) \| 1—(\d+) \| (.+) \|$',block,re.M)
assert len(rows)==5 and sum(int(n) for _,n,_ in rows)==2611
old_ledger_path='research/reading/multimodal-latent-image-diffusion-code-v1-ledger.json';old_ledger=read(old_ledger_path)
old_unread={r['path'] for r in old_ledger['acquired_not_read']}
previous=old_ledger['previous_read_records_retained']+old_ledger['new_files_read']
assert len(previous)==28
records=[]
for rel,n,observation in rows:
    p=BASE+rel;verify(index[p]);assert p in old_unread or p.startswith(BASE+'condition-deps-v1/')
    assert len((ROOT/p).read_text(encoding='utf-8').splitlines())==int(n)
    records.append(dict(source=index[p],range=[1,int(n)],kind='source',status='full_text_actually_read',observation=observation,whole_module_execution_claim=False))
new_paths={r['source']['path'] for r in records};remaining=[r for r in old_ledger['acquired_not_read'] if r['path'] not in new_paths]
assert len(remaining)==4 and len({r['source']['path'] for r in previous+records})==33
dump(LEDGER,dict(created_at=datetime.now(timezone.utc).isoformat(),reader='root',human_observations=ident(note_path),new_acquisition=ident(manifest_path),previous_acquisition=ident(old_manifest_path),
    supersedes_unread_ranges_in=ident(old_ledger_path),new_files_read=records,previous_read_records_retained=previous,acquired_not_read=remaining,
    counts=dict(new_source_files=5,new_source_lines=2611,new_pdf_pages=0,new_datawhale_credit=0,original_selected_read=30,original_selected_total=34,new_dependency_read=3,new_dependency_total=3,total_selected_files_read=33,total_selected_files_unread=4),
    source_read_tools=['689460','33fdac','5572df','45c10e','71e789','462685','7f99a1','bf0550'],
    whole_repository_read=False,original_training_environment_reproduced=False,full_models_run=False,
    further_pending=['actual training driver and image preprocessing','classifier/observation guidance adopted primary/source evidence','CFG empty-condition training provenance']))
finite_path='research/latent-image-conditioning-check-v1.json';finite=read(finite_path);verify(finite['source']);verify(finite['environment']['dependency'])
assert finite['passed'] and finite['check_count']==7 and all(c['passed'] for c in finite['checks'])
assert not finite['complete_models_instantiated'] and finite['optimizer_steps']==0
for row in finite['loaded_source_definitions']:verify(row['source'])
static_path='research/latent-image-section4-static-v1.json';static=read(static_path);verify(static['candidate'])
assert static['math']==409 and static['display_math']==91 and static['subsections']==68 and static['completed_sections']==4 and static['sources']==17
assert not static['warnings'] and static['sections1_3_body_preserved'] and static['formal_page_absent']
candidate=static['candidate']['path']
mutable={'HANDOFF.md','research/curriculum-multimodal.md','research/implementation-log.md','research/reading/multimodal-latent-image-intake-v1.md',candidate}
prior_path='research/latent-image-section3-acceptance-v1.json';prior=read(prior_path)
preserved={r['path']:r for r in prior['files']+prior['prior_bound_files_preserved']+[ident(prior_path)] if r['path'] not in mutable}
assert len(preserved)==481
for row in preserved.values():verify(row)
for letter,count in [('b',60),('c',28),('d',102)]:
    jobs=read(f'labs/108-image-diffusion/{letter}-plan-v1.json')['jobs']
    assert len(jobs)==count and all(j['status']=='not_started' and j['actual_results'] is None for j in jobs)
assert read('labs/108-image-diffusion/d-bindings-v1.json')['runtime_satisfied'] is False

intake_path='research/reading/multimodal-latent-image-intake-v1.md';f=ROOT/intake_path;s=f.read_bytes().decode('utf-8')
current='最新状态（2026-10-18，父fd3d5a85）：新增AE/UNet/文本Transformer/EMA/调度5源码2611行全文阅读，7项CPU小组件核对通过。第4节17小节完成，候选前四节68小节，409公式/91显示式严格静态，前三节正文保持。接收`../latent-image-section4-acceptance-v1.json`。原批次30/34文件及新增3/3依赖已读；第5—8节、六答案、Lab109完整设计、交互与正式1613仍待完成，Goal active。'
s,n=re.subn(r'^最新状态[^\n]+',current,s,count=1,flags=re.M);assert n==1
s=s.replace('`multimodal-latent-image-diffusion-code-v1.md`及各自ledger为准。','`multimodal-latent-image-diffusion-code-v1.md`、`multimodal-latent-image-condition-code-v1.md`及各自ledger为准。',1)
s=s.replace('当前第1—3节已形成候选','当前第1—4节已形成候选',1)
s=s.replace('1. 继续读固定缓存Encoder/Decoder model、openaimodel、实际训练入口及新发现EMA/调度/x_transformer/数据预处理等采用依赖；ddpm/ddim、attention、condition入口与三配置已全文读过，按最新ledger去重。','1. 核第5节采用的classifier/观测引导一手资料与源码，沿用已完整阅读的CFG/LDM原文；继续实际训练入口与数据预处理、空条件训练来源。AE/UNet/x_transformer/EMA/调度已读，按最新ledger去重。',1)
s=s.replace('2. 推进第4节条件与cross-attention、第5节CFG及观测引导；第3节训练/采样候选已完成。核训练空条件来源、条件编码与注意力、具体资源/随机恢复合同，保留原代码缺口，不把小方法检查当完整原环境运行。','2. 完成第5节CFG与观测引导，再第6—8节实现/评价/完整实验设计。前4节候选已完成，仍须固定具体资源/随机恢复合同，保留原代码缺口，不把小组件检查当完整原环境运行。',1)
f.write_bytes(s.encode('utf-8'))

summary='''## 2026-10-18：条件网络依赖2611行与1613第四节

父fd3d5a8507ebaee3dcedde9124cf51d939e34999，e011c8洁净且HEAD=origin/main，上轮第三节为progress。本轮完整读AE model835、UNet openaimodel961及补取的x_transformer641/EMA76/lr_scheduler98，共5文件2611行。补取同一LDM a506df5提交，33fdac核Git blob/SHA256，无新论文/权重/图集。原批次30/34及新依赖3/3已读；原attention/encoder不重计。

核多分辨率条件传递、图像AE与UNet长跳连区别、文本双向位置编码、M=1类别分支、全遮罩边界及零初始化；half转换占位、checkpoint开关、unused词表头、EMA/调度时钟等留实现台账，不扩全仓审计。

dbb8d3首次7项CPU小组件全部通过：原CrossAttention手工矩阵输出(0,.8)/(-.2,1.2)、配对排列不变性、词序先改再加位置差异、遮罩重归一化及全False非零、ClassEmbedder单位置与梯度、32通道两位置SpatialTransformer零投影及原checkpoint反向、Wrapper形状分派。只小组件/记录器，无完整UNet/文本模型、优化器步、训练或预训练权重。旧检查不重跑。

第四节17小节写完，ed04af全文复读第四节，1a6185全文复读研究笔记及结果尾部。6e8420严格静态409公式/91显示式/4表/17来源零warning，前三节正文保持；候选前4节68小节，86046B/SHA911daa035a943e084dd30fcef359210e4c169a9e25161e1301d50c445d8c82c1。不是完整章节/站点验收。

接收latent-image-section4-acceptance-v1.json，481项旧绑定文件保持。docs/labs未改、237内容+7导航保持；Lab108 B60/C28/D102未启动、C门槛false。无新Datawhale全文信用/代理/构建/浏览器/云费/公开。下一步第5节classifier/CFG/观测引导采用一手证据与训练入口/数据/空条件来源，继而余章/六答案/Lab109完整设计/交互。其他多模态/17编/家族/精读/Datawhale及完整首版公开全部保留，Goal active，继续私有commit/push。
'''
f=ROOT/'research/implementation-log.md';f.write_bytes(f.read_bytes()+('\n\n'+summary.strip()+'\n').encode('utf-8'))
f=ROOT/'research/curriculum-multimodal.md';b=f.read_bytes();anchor='> 2026-10-18 1613第三节：'.encode('utf-8');assert b.count(anchor)==1
prefix='> 2026-10-18 1613第四节：新增5源码2611行完整阅读、7项CPU小组件核对通过；前四节68小节、409公式/91显示式严格静态，前三节保持。见latent-image-section4-acceptance-v1.json。继续第5节classifier/CFG/观测引导与实际训练/数据来源，再余章/六答案/Lab109/交互及正式验收，完整后续范围保留。\n>\n'.encode('utf-8')
f.write_bytes(b.replace(anchor,prefix+anchor,1))
f=ROOT/'HANDOFF.md';marker='下方保留历史迁移记录。'.encode('utf-8');suffix=f.read_bytes().split(marker,1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
top='''# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-18，1613第四节）**：Goal active。父fd3d5a8507ebaee3dcedde9124cf51d939e34999，e011c8洁净且HEAD=origin/main，上轮第三节为progress。最新接收research/latent-image-section4-acceptance-v1.json；前四节68小节，正式仍237内容+7导航，整书未完成/未公开。
>
> **下一步**读research/reading/multimodal-latent-image-condition-code-v1.md及ledger、course-candidate和intake。推进第5节classifier/CFG/观测引导：先核实际采用一手资料及代码，CFG14/LDM47页旧全文不要重复计；再查实际训练入口/数据预处理及空条件训练来源。固定LDM a506df5756472e2ebaf9078affdde2c4f1502cd4缓存implementation-v1/ldm/，还未读README362、setup13、main741及taming/models/vqgan404。模型/条件/EMA/调度已读，不要重新下载或冒称所有运行依赖都验证。
>
> 本轮AE model.py835、openaimodel.py961完整已读；新增condition-deps-v1缓存中x_transformer641/EMA76/lr_scheduler98亦完整已读，共2611行。33fdac取得3文件并核Git blob/SHA256，清单research/manifests/multimodal-latent-image-condition-deps-v1.json。原获取批次累计30/34已读、新依赖3/3已读。上轮6源码2581/3配置230、再前13源码2289/6说明许可331和LPIPS14页保持；原attention261/encoders202只沿用，不重计。旧LDM47/VAE14/CFG14/VQ47图文已读，Datawhale本轮无新增。
>
> dbb8d3首次7项通过，research/check-latent-image-conditioning-v1.py及latent-image-conditioning-check-v1.json冻结：手工Q/K/V经原CrossAttention输出(0,.8)/(-.2,1.2)；配对排列/先词序再位置差异；部分遮罩重归一化、全False输出(0,1)；单类别M1值分支仍有梯度；一个32通道两位置SpatialTransformer组件零投影恒等及原checkpoint反向；Wrapper三分支形状。无完整UNet/文本模型/预训练权重/优化器步/训练。沿用已固定einops0.3.0隔离wheel，无新安装；旧24/27/28/10/10项与Lab108不重跑。
>
> 第四节17小节完成，候选前四节68小节86046B/SHA911daa035a943e084dd30fcef359210e4c169a9e25161e1301d50c445d8c82c1。ed04af全文复读第四节、1a6185全文复读笔记；6e8420最终严格静态409公式/91显示式/4表/17来源零warning，前三节正文保持。第5—8节、六答案、Lab109目录/完整设计、交互及正式1613仍待完成。
>
> 已核网络条件传递与文本位置编码；M1权重恒1不等于整网忽略图像，空字符串/padding/全遮罩不是无条件训练的同义词，attention图不当语义标注。原openaimodel半精度转换函数是pass、AttentionBlock checkpoint硬True；文本wrapper创建未用to_logits头；EMA跨dtype/累积时钟及实际DDP unused处理仍须结合入口核。原LDM文本配置0.18215/BERT1280/32层、Churches样本std/L1等前轮结论保持，不默认CLIP/统一尺度。
>
> 正式1612与Lab108保持旧验收：1612仍168249B/SHA74ae489a67ee6437e33107b82f35de8794a3ff2fa35fcd7eb9c8a8057fb63e70，最终构建307.57秒及整页验收有效，原失败保留。浏览器/预览已停止，本轮docs/labs未改，无新build/browser。Lab108 B60/C28/D102全未启动、C runtime_satisfied=false；旧C随机CPU前向不是训练/权重验证。Lab106/107 Gloo失败与Lab107 D114未执行等保持。
>
> DiT/flow、图像视频生成、统一多模态与综合项目从1614起按依赖顺延；17编/家族/原文带读/相关Datawhale真实逐篇阅读及完整首版公开全部保留。无新代理、GPU/云费/公开；1503—1514旧代理授权不扩到16xx。持续私有commit/push，完整首版验收后才公开仓库/Pages。历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2保持。

'''
f.write_bytes(top.encode('utf-8')+marker+suffix)
files=sorted(mutable|{manifest_path,note_path,LEDGER,finite_path,static_path,'research/acquire-latent-image-condition-deps-v1.py',
    'research/check-latent-image-conditioning-v1.py','research/check-latent-image-section4-v1.mjs','research/accept-latent-image-section4-v1.py'})
receipt=dict(created_at=datetime.now(timezone.utc).isoformat(),parent=PARENT,goal_status='active',previous_goal_turn_classification='progress',
    scope='Selected network dependencies and candidate section4; chapter remains incomplete',acquisition=ident(manifest_path),reading=ident(LEDGER),finite=ident(finite_path),static=ident(static_path),candidate=ident(candidate),
    first_check_tool='dbb8d3',final_static_tool='6e8420',author_review=dict(full_section4='ed04af',full_research_note='1a6185'),
    counts=dict(new_source_files=5,new_source_lines=2611,new_pdf_pages=0,new_checks=7,sections=4,subsections=68,math=409,display_math=91,sources=17),
    sections1_3_body_preserved=True,full_chapter_accepted=False,formal1613=False,lab109_created=False,new_datawhale_credit=False,whole_repositories_read=False,
    tiny_spatial_transformer_component_run=True,full_image_model_run=False,optimizer_steps=0,new_build_or_browser=False,new_agents=False,public_release=False,
    pending=['adopted guidance primary/source evidence','actual training/data and empty-condition provenance','sections5-8 and six answers','Lab109 complete design','interactions and formal acceptance','remaining book and public launch'],
    handoff_history=dict(bytes=len(suffix),sha256=hashlib.sha256(suffix).hexdigest()),prior_bound_files_preserved=list(preserved.values()),
    files=[ident(p) for p in files],staged_validation=dict(expected_files_with_receipt=len(files)+1,require_index_exact_bytes=True))
dump(OUT,receipt)
print(json.dumps(dict(receipt=ident(OUT),preserved=len(preserved),files_with_receipt=len(files)+1)))
