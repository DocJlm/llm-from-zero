"""Receive latent diffusion source reading and the third candidate section."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]
PARENT='6784b175db77fbf30ee00af7b991853cadc90865'
OUT='research/latent-image-section3-acceptance-v1.json'
LEDGER='research/reading/multimodal-latent-image-diffusion-code-v1-ledger.json'
BASE='.references/multimodal-latent-image/implementation-v1/ldm/'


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
manifest_path='research/manifests/multimodal-latent-image-implementation-v1.json';m=read(manifest_path)
assert m['complete'];index={r['path']:r for r in m['files']}
note_path='research/reading/multimodal-latent-image-diffusion-code-v1.md';note=(ROOT/note_path).read_text(encoding='utf-8')
code_block=note.split('## 实际读完的文件',1)[1].split('## DDPM/LDM分段核对',1)[0]
config_block=note.split('## 采用配置的实际区别',1)[1].split('## 本轮采用的推导问题',1)[0]
code=re.findall(r'^\| ([^ |]+) \| 1—(\d+) \| (.+) \|$',code_block,re.M)
configs=re.findall(r'^\| ([^ |]+) \| 1—(\d+) \| (.+) \|$',config_block,re.M)
assert len(code)==6 and sum(int(n) for _,n,_ in code)==2581
assert len(configs)==3 and sum(int(n) for _,n,_ in configs)==230
old_ledger_path='research/reading/multimodal-latent-image-implementation-v1-ledger.json';old_ledger=read(old_ledger_path)
old_unread={r['path'] for r in old_ledger['acquired_not_read']}
records=[]
for kind,rows in [('source',code),('configuration',configs)]:
    for rel,n,observation in rows:
        p=BASE+rel;assert p in old_unread;verify(index[p])
        assert len((ROOT/p).read_text(encoding='utf-8').splitlines())==int(n)
        records.append(dict(source=index[p],range=[1,int(n)],kind=kind,status='full_text_actually_read',observation=observation,whole_module_execution_claim=False))
new_paths={r['source']['path'] for r in records};remaining=[r for r in old_ledger['acquired_not_read'] if r['path'] not in new_paths]
assert len(remaining)==6
dump(LEDGER,dict(created_at=datetime.now(timezone.utc).isoformat(),reader='root',human_observations=ident(note_path),acquisition=ident(manifest_path),
    supersedes_unread_ranges_in=ident(old_ledger_path),new_files_read=records,previous_read_records_retained=old_ledger['files_read'],acquired_not_read=remaining,
    counts=dict(new_source_files=6,new_source_lines=2581,new_configuration_files=3,new_configuration_lines=230,new_pdf_pages=0,new_datawhale_credit=0,cumulative_selected_files_read=28,cumulative_selected_files_unread=6),
    source_read_tools=['4cd305','b06169','7f92f2','177c8e','92667a','d35907','b877ec','f6734a','87936a'],
    whole_repository_read=False,original_training_environment_reproduced=False,full_models_run=False,
    further_dependencies_pending=['ldm/modules/ema.py','ldm/lr_scheduler.py','ldm/modules/x_transformer.py','adopted image preprocessing and training driver dependencies']))
finite_path='research/latent-image-training-check-v1.json';finite=read(finite_path);verify(finite['source'])
assert finite['passed'] and finite['check_count']==10 and all(c['passed'] for c in finite['checks'])
assert not finite['complete_models_instantiated'] and finite['optimizer_steps']==0
for row in finite['loaded_source_definitions']:verify(row['source'])
static_path='research/latent-image-section3-static-v2.json';static=read(static_path);verify(static['candidate'])
assert static['math']==352 and static['display_math']==72 and static['subsections']==51 and static['completed_sections']==3 and static['sources']==14
assert not static['warnings'] and static['sections1_2_body_preserved'] and static['formal_page_absent']
candidate=static['candidate']['path']
mutable={'HANDOFF.md','research/curriculum-multimodal.md','research/implementation-log.md','research/reading/multimodal-latent-image-intake-v1.md',candidate}
prior_path='research/latent-image-implementation-acceptance-v1.json';prior=read(prior_path)
preserved={r['path']:r for r in prior['files']+prior['prior_bound_files_preserved']+[ident(prior_path)] if r['path'] not in mutable}
assert len(preserved)==472
for row in preserved.values():verify(row)
for letter,count in [('b',60),('c',28),('d',102)]:
    jobs=read(f'labs/108-image-diffusion/{letter}-plan-v1.json')['jobs']
    assert len(jobs)==count and all(j['status']=='not_started' and j['actual_results'] is None for j in jobs)
assert read('labs/108-image-diffusion/d-bindings-v1.json')['runtime_satisfied'] is False

intake_path='research/reading/multimodal-latent-image-intake-v1.md';f=ROOT/intake_path;s=f.read_bytes().decode('utf-8')
current='最新状态（2026-10-18，父6784b175）：新增LDM训练/采样/辅助/条件入口6源码2581行、3配置230行全文阅读，10项CPU有限检查通过。候选第3节16小节写完，前三节51小节，352公式/72显示式严格静态通过，前两节正文保持。接收`../latent-image-section3-acceptance-v1.json`。固定获取批次累计28/34文件已读，余6文件及新发现实际依赖继续核；第4—8节、六答案、Lab109完整设计、交互与正式1613仍待完成，Goal active。'
s,n=re.subn(r'^最新状态[^\n]+',current,s,count=1,flags=re.M);assert n==1
s=s.replace('`multimodal-latent-image-implementation-v1.md`及各自ledger为准。','`multimodal-latent-image-implementation-v1.md`、`multimodal-latent-image-diffusion-code-v1.md`及各自ledger为准。',1)
s=s.replace('当前第1—2节已形成候选','当前第1—3节已形成候选',1)
s=s.replace('1. 读固定implementation-v1缓存中的ddpm/ddim、Encoder/Decoder、attention、condition编码和采用配置，逐文件记范围；LPIPS全文、表示损失、自编码器接口和许可已核，不重新计阅读。','1. 继续读固定缓存Encoder/Decoder model、openaimodel、实际训练入口及新发现EMA/调度/x_transformer/数据预处理等采用依赖；ddpm/ddim、attention、condition入口与三配置已全文读过，按最新ledger去重。',1)
s=s.replace('2. 完成第3节潜扩散训练/采样，再条件/cross-attention/CFG；核抽样/缩放/冻结/空条件/缓存合同。已读代码含历史兼容和未生效配置，复现设计固定实际路径并保留缺口，不默认整个原环境已验证。','2. 推进第4节条件与cross-attention、第5节CFG及观测引导；第3节训练/采样候选已完成。核训练空条件来源、条件编码与注意力、具体资源/随机恢复合同，保留原代码缺口，不把小方法检查当完整原环境运行。',1)
f.write_bytes(s.encode('utf-8'))

summary='''## 2026-10-18：潜扩散源码2581行与1613第三节

父6784b175db77fbf30ee00af7b991853cadc90865，f6c992洁净且HEAD=origin/main，上轮表示实现为progress。本轮直接读已固定LDM a506df5缓存：ddpm1445、ddim203、两util470、条件入口202、attention261，共6源码2581行；三配置91/68/71共230行。28/34获取文件现已读，6文件及新发现实际依赖待核。没有新PDF/下载或Datawhale通读；旧ledger未读仅保留历史，新增ledger逐项覆盖。

核清第一阶段冻结与mode锁定、KL目标sample/条件mode、scale与逆scale、训练随机单时间步、L1/L2差异、DDIM实际步数/端点与CUDA限制。具体原LDM文本配置确有0.18215，Churches按样本标准差缩放，不能误说常数只属于后来SD或全模型共用。条件训练入口本身未见通用CFG丢条件；后续继续查实际来源。

569ee0首次10项有限检查全过：原调度与越界拒绝、样本std、目标sample/条件mode、缓存方差、q_sample/噪声误差、逆缩放与输入梯度、原冻结方法、L1/L2条件风险、DDIM固定预测单步及eta0消耗随机流。只小函数/方法、分布对象与手工模块，无完整LDM/AE/UNet、优化器步/训练/权重/图集/GPU。旧24/27/28/10项与Lab108不重跑。

第三节16小节完成，前三节51小节。00cf28初静态352公式/72显示式/4表/14来源零warning；4c6684全文复读第三节，ae8c3a复读研究笔记，随后把DDIM较早时间改为r避免与潜尺度s重名。00d620最终静态同计数，前两节正文保持，候选69381B/SHAd33399e91b93b0e0f75fc02e09c800a960ac681e45e279ce281594e46379f024。不是完整章节或网页验收。

接收latent-image-section3-acceptance-v1.json，472项旧绑定文件保持。正式1613/Lab109/交互仍无，docs/labs未改、237内容+7导航保持；Lab108 B60/C28/D102未启动且C门槛false。无新代理/构建/浏览器/云费/公开。下一步网络/实际依赖与第4—5节，再余章/六答案/完整实验设计/交互；其他多模态、17编、家族、精读、Datawhale和完整首版公开范围保持，Goal active，继续私有commit/push。
'''
f=ROOT/'research/implementation-log.md';f.write_bytes(f.read_bytes()+('\n\n'+summary.strip()+'\n').encode('utf-8'))
f=ROOT/'research/curriculum-multimodal.md';b=f.read_bytes();anchor='> 2026-10-18 1613表示实现核查：'.encode('utf-8');assert b.count(anchor)==1
prefix='> 2026-10-18 1613第三节：新增6源码2581行/3配置230行已读、10项CPU小方法/解析检查通过；前三节51小节、352公式/72显示式严格静态，前两节保持。见latent-image-section3-acceptance-v1.json。接续底层网络/实际依赖和条件/CFG第4—5节，再余章/六答案/Lab109/交互与正式验收，完整后续范围保留。\n>\n'.encode('utf-8')
f.write_bytes(b.replace(anchor,prefix+anchor,1))
f=ROOT/'HANDOFF.md';marker='下方保留历史迁移记录。'.encode('utf-8');suffix=f.read_bytes().split(marker,1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
top='''# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-18，1613第三节）**：Goal active。父6784b175db77fbf30ee00af7b991853cadc90865，f6c992洁净且HEAD=origin/main，上轮表示源码为progress。最新接收research/latent-image-section3-acceptance-v1.json；前三节51小节，正式仍237内容+7导航，整书未完成/未公开。
>
> **下一步**读research/reading/multimodal-latent-image-diffusion-code-v1.md及ledger、course-candidate和intake。固定LDM a506df5756472e2ebaf9078affdde2c4f1502cd4缓存.references/multimodal-latent-image/implementation-v1/ldm/，原获取清单implementation-v1.json。继续实际读Encoder/Decoder model.py835行、openaimodel.py961、main.py741，以及采用路径所需EMA/调度/x_transformer/数据预处理；其他原批次未读README362、setup13、taming/models/vqgan.py404。不要因读了入口就把依赖标成已读，不需重取已固定论文/源码。
>
> 本轮新增ddpm1445、ddim203、diffusionmodules/util267、ldm/util203、encoders/modules202、attention261共6源码2581行及三配置230行实际全文读完；原批次累计28/34文件已读，余6文件见新ledger，新增依赖另外列待核。上轮13源码2289行/6配置许可331行与LPIPS14页不重计。更早LDM47/VAE14/CFG14/VQ47图文阅读保持，Datawhale本轮无新增。
>
> 569ee0首次10项CPU有限检查通过，research/check-latent-image-training-v1.py与latent-image-training-check-v1.json已冻结。核原beta调度、DDIM实际步数/越界拒绝、样本std、目标后验sample/条件mode、缓存方差5/4/1、噪声MSE.065/干净潜MSE.0365625、逆scale梯度、第一阶段锁eval、L1/L2风险与DDIM单步eta0随机状态。只手工数组/数学分布/小模块、源码方法；完整LDM/AE/UNet、CUDA schedule、全采样链与训练未运行，无权重/图集/优化器步。旧24/27/28/10项与Lab108不重跑。
>
> 新第三节16小节，前三节51小节候选69381B/SHAd33399e91b93b0e0f75fc02e09c800a960ac681e45e279ce281594e46379f024。4c6684全文复读第三节、ae8c3a复读研究笔记；将DDIM较早时间改为r避免潜尺度s重名，00d620最终静态352公式/72显示式/4表/14来源零warning，前两节正文保持。接着第4节条件/cross-attention、第5节CFG/观测引导；第6—8节、六答案、Lab109完整设计/目录、交互、正式1613仍待完成。
>
> 原LDM txt2img-1p4B-eval.yaml明确有scale_factor0.18215与BERTEmbedder1280/32层，不能说常数只属于后来SD；Churches是scale_by_std=True且loss_type=l1。flatten.std用默认样本分母，不减均值。第一阶段eval锁定与参数冻结/无梯度编码已核；通用CFG丢条件尚未在已读训练入口找到，不能由采样支持推断训练支持。DDIM register_buffer强制CUDA、步数+1/终点等边界已记录。其他可选代码疑点不扩为全仓审计。
>
> 正式1612与Lab108保持旧验收：1612仍168249B/SHA74ae489a67ee6437e33107b82f35de8794a3ff2fa35fcd7eb9c8a8057fb63e70，最终构建307.57秒及整页验收有效，原失败保留。浏览器/预览已停止，本轮docs/labs未改，无新build/browser。Lab108 B60/C28/D102全未启动、C runtime_satisfied=false；旧C随机CPU前向不是训练/权重验证。Lab106/107 Gloo失败与Lab107 D114未执行等保持。
>
> DiT/flow、图像视频生成、统一多模态及综合项目从1614起按依赖顺延；17编/家族/原文带读/相关Datawhale真实逐篇阅读与完整首版公开全部保留。无新代理、GPU/云费/公开；1503—1514旧代理授权不扩到16xx。持续私有commit/push，完整首版验收后才公开仓库/Pages。历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2保持。

'''
f.write_bytes(top.encode('utf-8')+marker+suffix)
files=sorted(mutable|{note_path,LEDGER,finite_path,static_path,'research/check-latent-image-training-v1.py',
    'research/check-latent-image-section3-v1.mjs','research/latent-image-section3-static-v1.json','research/accept-latent-image-section3-v1.py'})
receipt=dict(created_at=datetime.now(timezone.utc).isoformat(),parent=PARENT,goal_status='active',previous_goal_turn_classification='progress',
    scope='Actual diffusion/conditioning entry code reading and candidate section3; chapter remains incomplete',reading=ident(LEDGER),finite=ident(finite_path),static=ident(static_path),candidate=ident(candidate),
    first_check_tool='569ee0',final_static_tool='00d620',author_review=dict(full_section3='4c6684',research_note='ae8c3a',correction='Earlier DDIM time index r avoids collision with latent scale s'),
    counts=dict(new_source_files=6,new_source_lines=2581,new_configurations=3,new_configuration_lines=230,new_pdf_pages=0,new_checks=10,sections=3,subsections=51,math=352,display_math=72,sources=14),
    sections1_2_body_preserved=True,full_chapter_accepted=False,formal1613=False,lab109_created=False,new_datawhale_credit=False,whole_repositories_read=False,
    full_image_model_run=False,optimizer_steps=0,new_build_or_browser=False,new_agents=False,public_release=False,
    pending=['Selected network and actual training/data dependencies','sections4-8 and six answers','Lab109 complete design','interactions and formal acceptance','remaining book and public launch'],
    handoff_history=dict(bytes=len(suffix),sha256=hashlib.sha256(suffix).hexdigest()),prior_bound_files_preserved=list(preserved.values()),
    files=[ident(p) for p in files],staged_validation=dict(expected_files_with_receipt=len(files)+1,require_index_exact_bytes=True))
dump(OUT,receipt)
print(json.dumps(dict(receipt=ident(OUT),preserved=len(preserved),files_with_receipt=len(files)+1)))
