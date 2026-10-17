"""Bind actual execution-source reading, three finite checks and section six."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]
PARENT='624517aed492adf04440f3de50b8be0de7ca1796'
BASE='.references/multimodal-latent-image/'
LEDGER='research/reading/multimodal-latent-image-execution-v1-ledger.json'
OUT='research/latent-image-section6-acceptance-v1.json'


def read(p):return json.loads((ROOT/p).read_bytes())


def ident(p):
    b=(ROOT/p).read_bytes()
    return dict(path=p,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def verify(r):assert ident(r['path'])=={k:r[k] for k in ('path','bytes','sha256')},r['path']


def dump(p,obj):
    assert not (ROOT/p).exists(),p
    (ROOT/p).write_bytes((json.dumps(obj,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))


assert not (ROOT/OUT).exists() and not (ROOT/LEDGER).exists()
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==PARENT
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=ROOT)
assert not subprocess.check_output(['git','diff','--name-only','--','docs','labs'],cwd=ROOT)
assert not list((ROOT/'labs').glob('109-*'))
manifests=[f'research/manifests/multimodal-latent-image-{p}-v1.json' for p in ['data','execution-deps']]
ms=[read(p) for p in manifests]
for m,count in zip(ms,[4,8]):
    assert m['complete'] and not m['failures'] and len(m['files'])==count
    for row in m['files']:verify(row)
    if 'tree' in m:verify(m['tree'])
    for repo in m.get('repositories',[]):verify(repo['tree'])
index={r['path']:r for m in [read('research/manifests/multimodal-latent-image-implementation-v1.json')]+ms for r in m['files']}
note_path='research/reading/multimodal-latent-image-execution-v1.md'
note=(ROOT/note_path).read_text(encoding='utf-8')
first=note.split('## 当前实际阅读',1)[1].split('## 主入口带来的复现要求',1)[0]
rows=re.findall(r'^\| ([^ |]+) \| 全(\d+)行 \| (.+) \|$',first,re.M)
assert len(rows)==7
records=[]
for rel,n,obs in rows:
    p=BASE+rel;verify(index[p]);n=int(n)
    assert len((ROOT/p).read_text(encoding='utf-8').splitlines())==n
    records.append(dict(source=index[p],ranges=[[1,n]],status='full_text_actually_read',observation=obs,whole_module_execution_claim=False))
depsblock=note.split('## 固定依赖的实际读取范围',1)[1].split('工具：',1)[0]
rows=re.findall(r'^\| ([^ |]+) \| ([^|]+) \| (.+) \|$',depsblock,re.M)
rows=[r for r in rows if r[0].startswith(('taming/','lightning/'))]
assert len(rows)==8
for rel,scope,obs in rows:
    p=BASE+'execution-deps-v1/'+rel;verify(index[p])
    ranges=[[int(a),int(b)] for a,b in re.findall(r'(\d+)—(\d+)',scope)]
    n=len((ROOT/p).read_text(encoding='utf-8').splitlines())
    full='全文' in scope
    if full:assert ranges==[[1,n]]
    else:assert all(1<=a<=b<=n for a,b in ranges)
    read_lines={i for a,b in ranges for i in range(a,b+1)}
    records.append(dict(source=index[p],ranges=ranges,status='full_text_actually_read' if full else 'partial_text_actually_read',
                        total_lines=n,unread_line_count=n-len(read_lines),observation=obs,whole_module_execution_claim=False))
full=[r for r in records if r['status']=='full_text_actually_read']
partial=[r for r in records if r['status']=='partial_text_actually_read']
line_count=lambda rows:sum(b-a+1 for r in rows for a,b in r['ranges'])
assert (len(full),line_count(full),len(partial),line_count(partial))==(13,3679,2,589)
old_path='research/reading/multimodal-latent-image-guidance-v1-ledger.json';old=read(old_path)
previous=old['previous_read_records_retained']+old['new_files_read'];assert len(previous)==45
assert {r['path'] for r in old['acquired_not_read']}=={r['source']['path'] for r in records if '/implementation-v1/' in r['source']['path']}
assert len({r['source']['path'] for r in previous+records})==60
finite_path='research/latent-image-execution-check-v1.json';finite=read(finite_path);verify(finite['source'])
assert finite['passed'] and finite['check_count']==3 and all(c['passed'] for c in finite['checks'])
assert finite['optimizer_steps']==0 and not finite['full_models_run'] and not finite['lightning_trainer_run'] and finite['worker_processes_started']==0
for r in finite['loaded_definitions']:verify(r['source'])
static_path='research/latent-image-section6-static-v1.json';static=read(static_path);verify(static['candidate'])
assert (static['math'],static['display_math'],static['completed_sections'],static['subsections'],static['sources'])==(550,123,6,105,32)
assert not static['warnings'] and static['sections1_5_body_preserved']
candidate=static['candidate']['path']
mutable={'HANDOFF.md','research/curriculum-multimodal.md','research/implementation-log.md','research/reading/multimodal-latent-image-intake-v1.md',candidate}
prior_path='research/latent-image-section5-acceptance-v1.json';prior=read(prior_path)
preserved={r['path']:r for r in prior['files']+prior['prior_bound_files_preserved']+[ident(prior_path)] if r['path'] not in mutable}
assert len(preserved)==502
for r in preserved.values():verify(r)
for letter,count in [('b',60),('c',28),('d',102)]:
    jobs=read(f'labs/108-image-diffusion/{letter}-plan-v1.json')['jobs']
    assert len(jobs)==count and all(j['status']=='not_started' and j['actual_results'] is None for j in jobs)
assert read('labs/108-image-diffusion/d-bindings-v1.json')['runtime_satisfied'] is False
marker='下方保留历史迁移记录。'.encode('utf-8')
suffix=(ROOT/'HANDOFF.md').read_bytes().split(marker,1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'

dump(LEDGER,dict(created_at=datetime.now(timezone.utc).isoformat(),reader='root',human_observations=ident(note_path),
    acquisitions=[ident(p) for p in manifests],supersedes_unread_ranges_in=ident(old_path),previous_read_records_retained=previous,
    prior_paper_records_retained_in=ident(old_path),new_files_read=records,acquired_not_read=[],
    partially_unread=[dict(source=r['source'],read_ranges=r['ranges'],unread_line_count=r['unread_line_count']) for r in partial],
    counts=dict(new_full_files=13,new_full_lines=3679,new_partial_files=2,new_partial_lines=589,total_new_lines=4268,
                original_selected_read=34,original_selected_total=34,total_selected_files_full=58,total_selected_files_partial=2,
                new_pdf_pages=0,new_datawhale_credit=0),
    source_read_tools=['e01d9f','ac7fc8','8d2b7d','60f1d6','d0638d','3e6e93','7d4692','832653','e71894','7943cf'],
    repeated_scope_not_new_credit=['environment.yaml27 lines','LitEma76 lines','DDPM batch-end3 lines'],
    whole_repositories_read=False,original_training_environment_reproduced=False,full_models_run=False,
    further_pending=['specific Lab109 execution model and weight identities','adopted preprocessing runtime and dependency contract',
                     'empty-condition training provenance remains unavailable in adopted public entry files']))

f=ROOT/'research/reading/multimodal-latent-image-intake-v1.md';s=f.read_bytes().decode('utf-8')
current='最新状态（2026-10-18，父624517ae）：实际读训练/数据/框架13文件3679行全文及2文件589行部分，固定Lightning1.4.2提交核累积/EMA/恢复。3项CPU机制通过，第6节16小节完成；候选前六节105小节，550公式/123显示式严格静态，前五节保持。接收`../latent-image-section6-acceptance-v1.json`。最初implementation34/34文件文字已读；新增依赖部分范围如实保留。第7—8节、六答案、Lab109具体输入/完整设计、交互与正式1613仍待，Goal active。'
s,n=re.subn(r'^最新状态[^\n]+',current,s,count=1,flags=re.M);assert n==1
s=s.replace('`multimodal-latent-image-guidance-v1.md`及各自ledger为准。','`multimodal-latent-image-guidance-v1.md`、`multimodal-latent-image-execution-v1.md`及各自ledger为准。',1)
s=s.replace('当前第1—5节已形成候选','当前第1—6节已形成候选',1)
s=s.replace('1. 继续核实际LDM main/setup、数据预处理、taming/models/vqgan采用路径及空条件训练来源；引导原文/采样入口已读，按guidance ledger去重。不要把已读Notebook的历史输出当本轮执行。','1. 第7节评价继续沿用已核重建/生成、条件遵循和覆盖来源；只补实际需要的证据，不把未采用深度/边缘或DDP启动段自动扩成全面审计。main/setup、ImagePaths与采用更新时钟已读，按execution ledger去重；空条件训练来源仍保留未知。',1)
s=s.replace('2. 推进第6—8节实现/评价/完整实验设计。前5节候选已完成，仍须固定具体资源/随机恢复合同，保留原classifier连续噪声接口等缺口，不把小方法检查当完整原环境运行。','2. 前6节候选已完成。冻结Lab109原创具体输入与完整A/B/C/D训练/采样/评价/资源/随机恢复合同，再写第8节；保留原数据分片、EMA精度及classifier接口等缺口，不把有限检查当完整原环境运行。',1)
f.write_bytes(s.encode('utf-8'))
summary='''## 2026-10-18：实际训练/数据/更新时钟与1613第六节

父624517aed492adf04440f3de50b8be0de7ca1796，e01d9f洁净且HEAD=origin/main；上轮第五节progress。main741/setup13/taming VQ404及LDM数据三文件509行、cin f8配置98行已实际全文读；dd2cfd取得4文件。4c5464取得采用taming/Lightning依赖8文件；总13全文3679行、2部分589行，4268实际行。Lightning1.4.2解析到b845c449，历史环境未安装。原implementation34/34文字阅读闭合，外链媒体不扩信用。

核配置覆盖与学习率默认缩放、LSUN先裁后缩/ImageNet先缩后裁、子集标签、两优化器、累积/EMA/scheduler时钟与检查点字段。DDP采用段默认find_unused_parameters=True；native AMP returnFalse不表示失败。taming imagenet286—558、DDP167—268/407—453未读，按范围保留，不扩大为所有依赖运行验证。

b8e2b5首次3项CPU机制通过：手工参数0→1→1、原batch-end/EMA影子0/.75/.9230769，对比只在变化时调用.8181818；仅模型改double时原EMA注册影子仍0；原worker分片10/3遗漏9。没有优化器、完整模型、Trainer、真实worker/DDP或GPU。旧检查不重跑。

第六节16小节完成，13186f/2ce6c9全文自审正文/笔记，85e48c读最终状态补记。13186f严格静态550公式/123显示式/9表/32来源零warning，前五节正文保持；候选前六节105小节132137B/SHA1a3dbedbf304792c18357a1950a4b4e4d0f2cecd4bfc2f5631979f2880efdfd1。接收latent-image-section6-acceptance-v1.json，502旧绑定保持。

85e48c核PRIVATE；docs/labs和237内容+7导航未改，无新构建/浏览器/权重/图集/云费/独立代理/Datawhale信用。Lab108 B60/C28/D102未启动、C门槛false。下一步第7节评价和Lab109具体输入/完整A/B/C/D设计，再第8节、六答案、交互/正式1613；模型权重与运行兼容/空条件训练来源仍需真实门槛。17方向/家族/精读/Datawhale及完整首版公开全部保留，Goal active，持续私有commit/push。
'''
f=ROOT/'research/implementation-log.md';f.write_bytes(f.read_bytes()+('\n\n'+summary.strip()+'\n').encode('utf-8'))
f=ROOT/'research/curriculum-multimodal.md';b=f.read_bytes();anchor='> 2026-10-18 1613第五节：'.encode('utf-8');assert b.count(anchor)==1
prefix='> 2026-10-18 1613第六节：实际训练/数据/框架13全文3679行及2部分589行、3项CPU小机制核对通过；前六节105小节、550公式/123显示式严格静态，前五节保持。见latent-image-section6-acceptance-v1.json。下一步第7节评价与Lab109具体输入/完整设计，再第8节、六答案/交互/正式验收；完整后续范围保留。\n>\n'.encode('utf-8')
f.write_bytes(b.replace(anchor,prefix+anchor,1))
top='''# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-18，1613第六节）**：Goal active。父624517aed492adf04440f3de50b8be0de7ca1796，e01d9f洁净且HEAD=origin/main，上轮第五节progress。接收research/latent-image-section6-acceptance-v1.json。前六节105小节；正式237内容+7导航，整书未完成/未公开。
>
> **下一步**读research/reading/multimodal-latent-image-execution-v1.md及ledger、course-candidate和intake。推进第7节评价，冻结Lab109原创具体输入及完整A/B/C/D设计，再第8节、六答案、交互与正式验收。main741/setup13/taming VQ404已读；最初implementation34/34文字读取闭合，不再把它们当未读。权重/依赖/预处理运行合同和空条件训练来源仍有真实缺口，不能把采样入口当训练证明。
>
> 新data-v1含LDM base23/lsun92/imagenet394与cin-ldm-vq-f8配置98，dd2cfd取得4文件。execution-deps-v1由4c5464取得8文件；taming base70/utils169、Lightning epoch446/batch683/native_amp97/checkpoint449全文；taming imagenet只1—285/558，DDP只1—166和269—406/453。共13全文3679行、2部分589行=4268实际阅读行。后续未采用范围不自动扩成全面审计。Lightning1.4.2固定b845c449a89f72c78570462aa1a0d05d2f91a6b4，未安装旧框架；LDM/taming仍a506df5/3ba01b2。Datawhale本轮新增0，旧论文与README媒体范围保持。
>
> 核配置合并/实际学习率、先裁后缩与先缩后裁、子集类别编号、两优化器、累积/EMA/scheduler时钟和checkpoint字段。默认DDP find_unused_parameters=True补上未用词表头处理依据，但不当真实DDP执行。原main默认CUDA callback和SIGUSR等跨平台边界、ImageNet构造自动准备/标签/参数覆盖、cin f8 ckpt_path指YAML都保留。native AMP returnFalse不是成功标志；默认完整checkpoint也不保证逐rank RNG/数据游标及位级恢复。
>
> b8e2b5首次3项CPU机制通过，research/check-latent-image-execution-v1.py及latent-image-execution-check-v1.json冻结。原EMA与batch-end在手工参数0→1→1上得到0/.75/.9230769，仅参数变化调用则.8181818；只模型改double时注册EMA仍0；原worker_init_fn在单进程mock元数据中10/3丢编号9。无优化器、Trainer、完整图像模型、真实worker或DDP。旧24/27/28/10/10/7/7与Lab108不重跑。
>
> 第六节16小节完成，13186f/2ce6c9全文作者自审，85e48c最终笔记补记回读。13186f静态550公式/123显示式/9表/32来源零warning、前五节正文保持。候选132137B/SHA1a3dbedbf304792c18357a1950a4b4e4d0f2cecd4bfc2f5631979f2880efdfd1。第7—8节/六答案/Lab109目录与完整设计/交互/正式1613仍待。自审不称独立审阅。
>
> 上轮ADM正式15+补充30页全部文本/页图已读，guidance ledger保留；CFG/VAE14各、LDM47、VQ47、LPIPS14等不重复计。原LDM classifier连续噪声接口与ddpm不匹配的静态缺口、文本0.18215/BERT1280/32、Churches样本std/L1、日志随机流与预处理采用范围继续保留。
>
> 正式1612仍168249B/SHA74ae489a67ee6437e33107b82f35de8794a3ff2fa35fcd7eb9c8a8057fb63e70，旧最终构建307.57秒/整页验收有效，原失败保留。本轮docs/labs未改、无新build/browser，所有exec终态。Lab108 B60/C28/D102未启动、C runtime_satisfied=false；旧随机CPU前向不当训练/权重验证。Lab106/107 Gloo失败和Lab107 D114未执行保持。
>
> 1503—1514独立审阅早已完成、11发现关闭，不重派；旧授权不扩到16xx。本轮无新代理。DiT/flow、图像视频、统一多模态/综合项目从1614起顺延；17编/家族/原文带读/相关Datawhale真实阅读及全首版公开全部保留。85e48c核PRIVATE，持续私有commit/push，完整验收后才公开/Pages。历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2保持。

'''
(ROOT/'HANDOFF.md').write_bytes(top.encode('utf-8')+marker+suffix)
files=sorted(mutable|set(manifests)|{note_path,LEDGER,finite_path,static_path,
    'research/acquire-latent-image-data-v1.py','research/acquire-latent-image-execution-deps-v1.py',
    'research/check-latent-image-execution-v1.py','research/check-latent-image-section6-v1.mjs','research/accept-latent-image-section6-v1.py'})
receipt=dict(created_at=datetime.now(timezone.utc).isoformat(),parent=PARENT,goal_status='active',previous_goal_turn_classification='progress',
    scope='Adopted training/data/framework sources and candidate section6; chapter remains incomplete',
    acquisitions=[ident(p) for p in manifests],reading=ident(LEDGER),finite=ident(finite_path),static=ident(static_path),candidate=ident(candidate),
    first_check_tool='b8e2b5',final_static_tool='13186f',author_review=dict(full_section6_and_research_note=['13186f','2ce6c9'],final_note_update='85e48c'),
    counts=dict(new_full_files=13,new_full_lines=3679,new_partial_files=2,new_partial_lines=589,new_checks=3,sections=6,subsections=105,math=550,display_math=123,sources=32),
    sections1_5_body_preserved=True,full_chapter_accepted=False,formal1613=False,lab109_created=False,new_datawhale_credit=False,new_pdf_reading=False,
    whole_repositories_read=False,full_image_model_run=False,optimizer_steps=0,lightning_trainer_run=False,worker_processes_started=0,
    new_build_or_browser=False,new_agents=False,public_release=False,private_repo_tool='85e48c',
    pending=['section7 evaluation','Lab109 original inputs and complete A/B/C/D design','specific runtime/weight and empty-condition provenance',
             'section8 and six answers','interactions and formal acceptance','remaining book and public launch'],
    handoff_history=dict(bytes=len(suffix),sha256=hashlib.sha256(suffix).hexdigest()),prior_bound_files_preserved=list(preserved.values()),
    files=[ident(p) for p in files],staged_validation=dict(expected_files_with_receipt=len(files)+1,require_index_exact_bytes=True))
dump(OUT,receipt)
print(json.dumps(dict(receipt=ident(OUT),preserved=len(preserved),files_with_receipt=len(files)+1,new_full=len(full),new_partial=len(partial))))
