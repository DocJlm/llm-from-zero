"""Receive actual guidance reading, finite checks and candidate section five."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]
PARENT='b60dfb30905906c286798588f8ade5e10c61550f'
OUT='research/latent-image-section5-acceptance-v1.json'
LEDGER='research/reading/multimodal-latent-image-guidance-v1-ledger.json'
BASE='.references/multimodal-latent-image/'


def read(p): return json.loads((ROOT/p).read_bytes())


def ident(p):
    b=(ROOT/p).read_bytes()
    return dict(path=p,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def verify(r):
    assert ident(r['path'])=={k:r[k] for k in ('path','bytes','sha256')},r['path']


def dump(p,obj):
    assert not (ROOT/p).exists(),p
    (ROOT/p).write_bytes((json.dumps(obj,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))


assert not (ROOT/OUT).exists() and not (ROOT/LEDGER).exists()
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==PARENT
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=ROOT)
assert not subprocess.check_output(['git','diff','--name-only','--','docs','labs'],cwd=ROOT)
assert not list((ROOT/'labs').glob('109-*'))
manifest_path='research/manifests/multimodal-latent-image-guidance-v1.json'
m=read(manifest_path)
assert m['complete'] and not m['failures'] and len(m['files'])==15
assert m['page_counts']=={'adm-neurips2021':15,'adm-neurips2021-supp':30}
for row in m['files']+m['derived']: verify(row)
index={r['path']:r for r in m['files']}
note_path='research/reading/multimodal-latent-image-guidance-v1.md'
note=(ROOT/note_path).read_text(encoding='utf-8')
old_ledger_path='research/reading/multimodal-latent-image-condition-code-v1-ledger.json'
old=read(old_ledger_path)
previous=old['previous_read_records_retained']+old['new_files_read']
assert len(previous)==33
readme_path=BASE+'implementation-v1/ldm/README.md'
readme_source=next(r for r in old['acquired_not_read'] if r['path']==readme_path)
verify(readme_source)
assert len((ROOT/readme_path).read_text(encoding='utf-8').splitlines())==362
records=[dict(source=readme_source,range=[1,362],kind='readme',status='full_text_actually_read',
              observation='Separates April class CFG and older classifier-guided zoo results; RDM is another path. Configuration names in examples can differ from the fixed tree. External images/GIF and linked tutorials not all inspected.',
              tools=['bd7e4a','903928'],external_media_all_viewed=False)]
codeblock=note.split('## 代码与Notebook的实际阅读',1)[1].split('阅读工具：',1)[0]
rows=re.findall(r'^\| ([^ |]+) \| 1—(\d+) \| (.+) \|$',codeblock,re.M)
assert len(rows)==10 and sum(int(n) for _,n,_ in rows)==2572
for rel,n,obs in rows:
    p=BASE+'guidance-v1/'+rel
    verify(index[p])
    assert len((ROOT/p).read_text(encoding='utf-8').splitlines())==int(n)
    records.append(dict(source=index[p],range=[1,int(n)],kind='source' if p.endswith('.py') else 'readme_or_license',
                        status='full_text_actually_read',observation=obs,whole_module_execution_claim=False))
nb_path=BASE+'guidance-v1/ldm/scripts/latent_imagenet_diffusion.ipynb'
nb=read(nb_path)
assert len(nb['cells'])==13
cell_obs=[
    'Class-conditional synthesis title; not a text-to-image model.',
    'Installation introduction, not an executed instruction.',
    'Unpinned repository clones and editable install; saved outputs include dependency conflicts. No current install.',
    'Author describes about 1.7GB checkpoint, not a current download.',
    'Saved April 2022 wget output; checkpoint not downloaded in this task.',
    'GPU inspection introduction.',
    'Saved K80/driver output is historical author environment, not this computer.',
    'Load-model introduction.',
    'Hardcoded cin256-v2 config/checkpoint, strict=False and cuda; no current execution.',
    'Constructs DDIM; saved parameter/latent-shape outputs not current measurements.',
    'Heuristic scale/steps/diversity discussion; higher scale is not a theorem of better quality.',
    'Null class ID1000; four classes each six samples; 20 steps, eta0, scale3, shape3x64x64. All text outputs and one PNG actually viewed.',
    'Empty final code cell inspected.'
]
image_path=BASE+'guidance-v1/ldm/scripts/latent_imagenet_cell11.png'
assert ident(image_path)['sha256']=='eb978df8cfdd6fa8f18159551dcba94cac28d383d63023a0324b5b8b79304bf7'
records.append(dict(source=index[nb_path],kind='notebook',status='all_cells_text_code_saved_outputs_and_embedded_image_read',
                    cells=[dict(index=i,cell_type=c['cell_type'],observation=cell_obs[i]) for i,c in enumerate(nb['cells'])],
                    saved_image=ident(image_path),tools=['61a712','e37b03'],executed=False))
remaining=[r for r in old['acquired_not_read'] if r['path']!=readme_path]
assert len(remaining)==3 and len(records)==12
pdf_records=[]
tool_groups=[[(1,3,'df5bb6'),(4,6,'5299f8'),(7,9,'2dc1ef'),(10,12,'783000'),(13,15,'37c088')],
             [(1,3,'22a9c6'),(4,6,'76d2cb'),(7,9,'38f4ea'),(10,12,'3a3189'),(13,16,'ad6b38'),(17,20,'53e160'),(21,25,'8b2985'),(26,30,'d010f5')]]
for j,(stem,heading,endheading,total) in enumerate([
    ('adm-neurips2021','## 正式15页逐页观察','## 补充30页逐页观察',15),
    ('adm-neurips2021-supp','## 补充30页逐页观察','## 已有LDM README本次补读',30)]):
    block=note.split(heading,1)[1].split(endheading,1)[0]
    observations=re.findall(r'^\| (\d+)(?:（\d+）)? \| (.+) \|$',block,re.M)
    assert [int(n) for n,_ in observations]==list(range(1,total+1))
    pages=[]
    for n,obs in observations:
        n=int(n)
        paths=[BASE+f'guidance-v1/{stem}/page-{n:02d}.{ext}' for ext in ('txt','png')]
        pages.append(dict(page=n,printed_page=n+(15 if j else 0),status='text_and_page_image_actually_read',
                          observation=obs,files=[ident(p) for p in paths],tool=next(t for a,b,t in tool_groups[j] if a<=n<=b)))
    pdf_records.append(dict(source=index[BASE+f'guidance-v1/{stem}.pdf'],pages=pages,full_pdf_text_and_images_read=True))

finite_path='research/latent-image-guidance-check-v1.json'
finite=read(finite_path);verify(finite['source'])
assert finite['passed'] and finite['check_count']==7 and all(c['passed'] for c in finite['checks'])
assert not finite['full_models_run'] and finite['optimizer_steps']==0
for row in finite['loaded_definitions']:verify(row['source'])
static_path='research/latent-image-section5-static-v2.json'
static=read(static_path);verify(static['candidate'])
assert (static['math'],static['display_math'],static['completed_sections'],static['subsections'],static['sources'])==(540,119,5,89,24)
assert not static['warnings'] and static['sections1_4_body_preserved']
candidate=static['candidate']['path']
mutable={'HANDOFF.md','research/curriculum-multimodal.md','research/implementation-log.md','research/reading/multimodal-latent-image-intake-v1.md',candidate}
prior_path='research/latent-image-section4-acceptance-v1.json'
prior=read(prior_path)
preserved={r['path']:r for r in prior['files']+prior['prior_bound_files_preserved']+[ident(prior_path)] if r['path'] not in mutable}
assert len(preserved)==491
for row in preserved.values():verify(row)
for letter,count in [('b',60),('c',28),('d',102)]:
    jobs=read(f'labs/108-image-diffusion/{letter}-plan-v1.json')['jobs']
    assert len(jobs)==count and all(j['status']=='not_started' and j['actual_results'] is None for j in jobs)
assert read('labs/108-image-diffusion/d-bindings-v1.json')['runtime_satisfied'] is False
marker='下方保留历史迁移记录。'.encode('utf-8')
suffix=(ROOT/'HANDOFF.md').read_bytes().split(marker,1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'

dump(LEDGER,dict(created_at=datetime.now(timezone.utc).isoformat(),reader='root',human_observations=ident(note_path),
    acquisition=ident(manifest_path),supersedes_unread_ranges_in=ident(old_ledger_path),
    papers=pdf_records,new_files_read=records,previous_read_records_retained=previous,acquired_not_read=remaining,
    counts=dict(new_pdf_pages=45,new_source_files=8,new_source_lines=2375,new_readme_license_lines=559,
                new_notebooks=1,new_notebook_cells=13,new_notebook_images=1,new_datawhale_credit=0,
                original_selected_read=31,original_selected_total=34,condition_dependency_read=3,condition_dependency_total=3,
                guidance_selected_read=11,guidance_selected_total=11,total_selected_files_read=45,total_selected_files_unread=3),
    source_read_tools=['329d94','2cd80e','2cefcc','3833d7','96f05c','cbe124','61a712','e37b03'],
    whole_repositories_read=False,original_training_environment_reproduced=False,full_models_run=False,
    further_pending=['LDM main/setup and adopted image preprocessing','taming/models/vqgan actual adopted path','CFG training empty-condition provenance']))

intake_path='research/reading/multimodal-latent-image-intake-v1.md'
f=ROOT/intake_path;s=f.read_bytes().decode('utf-8')
current='最新状态（2026-10-18，父b60dfb30）：新增ADM正式15+补充30页完整图文阅读、8源码2375行及559行README/许可、13单元Notebook与一图；7项CPU有限引导检查通过。第5节21小节完成，候选前五节89小节，540公式/119显示式严格静态，前四节正文保持。接收`../latent-image-section5-acceptance-v1.json`。原批次31/34、新条件依赖3/3及引导11/11文件已读；第6—8节、六答案、Lab109完整设计、交互与正式1613仍待完成，Goal active。'
s,n=re.subn(r'^最新状态[^\n]+',current,s,count=1,flags=re.M);assert n==1
s=s.replace('`multimodal-latent-image-condition-code-v1.md`及各自ledger为准。','`multimodal-latent-image-condition-code-v1.md`、`multimodal-latent-image-guidance-v1.md`及各自ledger为准。',1)
s=s.replace('当前第1—4节已形成候选','当前第1—5节已形成候选',1)
s=s.replace('1. 核第5节采用的classifier/观测引导一手资料与源码，沿用已完整阅读的CFG/LDM原文；继续实际训练入口与数据预处理、空条件训练来源。AE/UNet/x_transformer/EMA/调度已读，按最新ledger去重。','1. 继续核实际LDM main/setup、数据预处理、taming/models/vqgan采用路径及空条件训练来源；引导原文/采样入口已读，按guidance ledger去重。不要把已读Notebook的历史输出当本轮执行。',1)
s=s.replace('2. 完成第5节CFG与观测引导，再第6—8节实现/评价/完整实验设计。前4节候选已完成，仍须固定具体资源/随机恢复合同，保留原代码缺口，不把小组件检查当完整原环境运行。','2. 推进第6—8节实现/评价/完整实验设计。前5节候选已完成，仍须固定具体资源/随机恢复合同，保留原classifier连续噪声接口等缺口，不把小方法检查当完整原环境运行。',1)
f.write_bytes(s.encode('utf-8'))

summary='''## 2026-10-18：分类器引导45页、执行路径与1613第五节

父b60dfb30905906c286798588f8ade5e10c61550f；9147a3核HEAD和待续采集，Goal active，上轮第四节为progress。22a9c6复核1503—1514四原/六补充审阅已完成、11发现关闭，不重复派审；未将旧授权扩到16编。

ADM NeurIPS2021正式15页/补充30页全部文字和每张页图已实际读，含推导、79引文/checklist及所有随机/按类样本网格。guided-diffusion固定22e0df8，LDM仍a506df5；8源码2375行和559行README/许可完整阅读，类别Notebook13单元全部文字/代码/保存文本及唯一嵌入图读完。Notebook安装冲突/K80/下载/37秒均为作者2022历史输出，没有当前运行。旧阅读和Datawhale不重计。来源与逐页观察见reading/multimodal-latent-image-guidance-v1.md及ledger。

核出DDPM均值与DDIM分数修正有限步系数不同、标签归一化梯度不能省Z(x)、时间映射需同样作用分类器；原LDM分类器连续噪声接口与本提交ddpm不匹配，静态记录未声称运行。空文本/类别1000采样入口不代替训练来源。

dc1e5e首次7项CPU有限检查通过：0.5对0.2归一化梯度、原cond_fn求和/局部梯度、两种均值位移、clip后越界、两类时间选择/容量拒绝、原respacing映射一致、观测完整2.28与停止epsilon导数3.0。标量比较触发PyTorch requires_grad转float警告，保留原件；无完整模型、优化器、预训练权重/图集/GPU/云费。

第五节21小节完成，67e3cb/1c5e82全文自审正文和笔记；补观测条件独立/正尺度边界后89d57a最终严格静态540公式/119显示式/5表/24来源，前四节正文保持。候选前五节89小节111149B/SHAb69078f7c30d2de051b92c5eae18055ad9bb12b9317a817d7902bddb401c4f99；v1静态538也保留。作者自审不是独立审阅。

接收latent-image-section5-acceptance-v1.json，491旧绑定保持。docs/labs与237内容+7导航未改，不新建构建/浏览器；Lab108 B60/C28/D102未启动、C门槛false。432465核PRIVATE。下一步main/setup/数据与空条件训练来源，再第6—8节、六题、Lab109设计、交互及正式1613。17方向/家族/带读/Datawhale与完整首版公开全部保留，Goal active，持续私有commit/push。
'''
f=ROOT/'research/implementation-log.md';f.write_bytes(f.read_bytes()+('\n\n'+summary.strip()+'\n').encode('utf-8'))
f=ROOT/'research/curriculum-multimodal.md';b=f.read_bytes();anchor='> 2026-10-18 1613第四节：'.encode('utf-8');assert b.count(anchor)==1
prefix='> 2026-10-18 1613第五节：新增ADM45页完整图文、8源码2375行/README许可559行、13单元Notebook及一图；7项CPU有限引导核对通过。前五节89小节、540公式/119显示式严格静态，前四节保持。见latent-image-section5-acceptance-v1.json。继续实际训练/数据/空条件来源和第6—8节、六答案、Lab109/交互/正式验收，完整后续范围保留。\n>\n'.encode('utf-8')
f.write_bytes(b.replace(anchor,prefix+anchor,1))
top='''# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-18，1613第五节）**：Goal active。父b60dfb30905906c286798588f8ade5e10c61550f；9147a3核HEAD和续作采集，上轮第四节为progress。最新接收research/latent-image-section5-acceptance-v1.json。候选前五节89小节；正式仍237内容+7导航，整书未完成/未公开。
>
> **下一步**读research/reading/multimodal-latent-image-guidance-v1.md及ledger、course-candidate和intake，继续核LDM main741/setup13、数据预处理、taming/models/vqgan404的采用路径和空条件训练来源，再第6—8节实现/评价/完整实验设计。固定LDM仍a506df5756472e2ebaf9078affdde2c4f1502cd4；README362已读文字，外链图/GIF未全部查看，不再当未读全文。模型/条件/EMA/调度/引导采用源码已读，按ledger去重，不重下论文或权重。
>
> 本批ADM正式15+补充30共45页全部文本/页图、79引文/checklist已读。缓存guidance-v1，采集49c13f→e6f6f6终态，15源文件；guided-diffusion固定22e0df8183507e13a7813f8d38d51b072ca1e67c。8源码2375行，新增README/许可197行及旧LDM README362行；类别Notebook13单元全部文字/代码/保存输出和唯一图已看，历史2022/K80/37秒不当本轮执行。原批31/34、条件依赖3/3、引导11/11已读；Datawhale新增0。旧LDM47/VAE14/CFG14/VQ47/LPIPS14页等不重复计。
>
> dc1e5e首次7项CPU通过，research/check-latent-image-guidance-v1.py及latent-image-guidance-check-v1.json冻结：标签归一化梯度.5/.2、原cond_fn局部求导与batch求和、均值引导.035714对改分数后验均值.111803、clip后1.16499、两类respacing/容量拒绝、去噪器分类器原时间一致、观测完整梯度2.28与停止epsilon3.0。标量断言有requires_grad转float警告，原件保留；未训练/加载完整模型、无优化器步或权重图集。旧24/27/28/10/10/7与Lab108不重跑。
>
> 第五节21小节，67e3cb/1c5e82全文作者复读；补正观测正尺度与条件独立后89d57a最终静态540公式/119显示式/5表/24来源零warning，前四节正文保持。候选111149B/SHAb69078f7c30d2de051b92c5eae18055ad9bb12b9317a817d7902bddb401c4f99。v1静态538保留。第6—8节、六答案、Lab109目录/完整设计、交互与正式1613仍待，不能把自审称独立审阅。
>
> 本批区分DDPM均值/分数路径、归一化变量、CFG两种尺度及空条件、真实条件训练与采样入口、obs全链和近似。LDM classifier.py访问连续噪声属性并多传q_sample参数，与同提交ddpm静态不匹配，未运行；txt2img前置.cuda、inpaint未显式eval等记录待完整路径处理。原文本配置0.18215/BERT1280/32层、Churches样本std/L1、EMA/调度时钟与unused词表头等前轮结论保持。
>
> 正式1612仍168249B/SHA74ae489a67ee6437e33107b82f35de8794a3ff2fa35fcd7eb9c8a8057fb63e70，旧最终构建307.57秒/整页验收有效，原失败保留。本轮docs/labs未改、无新build/browser；所有执行已结束。Lab108 B60/C28/D102未启动、C runtime_satisfied=false；旧随机CPU前向不当训练/权重验证。Lab106/107 Gloo失败、Lab107 D114未执行保持。
>
> 1503—1514四原六补充独立审阅已完成、11项关闭，本轮22a9c6复核后没有重派；旧用户授权不扩到16xx。DiT/flow、图像视频、统一多模态/综合项目从1614起顺延；17编/家族/原文带读/相关Datawhale真实逐篇阅读和全首版公开都保留。432465核PRIVATE，持续私有commit/push，完整验收后才公开/Pages。历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2保持。

'''
(ROOT/'HANDOFF.md').write_bytes(top.encode('utf-8')+marker+suffix)
files=sorted(mutable|{manifest_path,note_path,LEDGER,finite_path,static_path,
    'research/latent-image-section5-static-v1.json','research/acquire-latent-image-guidance-v1.py',
    'research/check-latent-image-guidance-v1.py','research/check-latent-image-section5-v1.mjs','research/accept-latent-image-section5-v1.py'})
receipt=dict(created_at=datetime.now(timezone.utc).isoformat(),parent=PARENT,goal_status='active',previous_goal_turn_classification='progress',
    scope='Guidance primary sources, adopted code and section5; full chapter remains incomplete',
    acquisition=ident(manifest_path),reading=ident(LEDGER),finite=ident(finite_path),static=ident(static_path),candidate=ident(candidate),
    first_check_tool='dc1e5e',final_static_tool='89d57a',author_review=dict(full_section5_and_research_note=['67e3cb','1c5e82'],amendment_read=['89d57a','796308']),
    counts=dict(new_pdf_pages=45,new_source_files=8,new_source_lines=2375,new_readme_license_lines=559,new_notebooks=1,new_notebook_cells=13,new_notebook_images=1,
                new_checks=7,sections=5,subsections=89,math=540,display_math=119,sources=24),
    sections1_4_body_preserved=True,full_chapter_accepted=False,formal1613=False,lab109_created=False,new_datawhale_credit=False,
    whole_repositories_read=False,full_image_model_run=False,optimizer_steps=0,new_build_or_browser=False,new_agents=False,public_release=False,
    private_repo_tool='432465',pending=['LDM main/setup/data and empty-condition training provenance','sections6-8 and six answers','Lab109 complete design',
                                     'interactions and formal acceptance','remaining book and public launch'],
    handoff_history=dict(bytes=len(suffix),sha256=hashlib.sha256(suffix).hexdigest()),prior_bound_files_preserved=list(preserved.values()),
    files=[ident(p) for p in files],staged_validation=dict(expected_files_with_receipt=len(files)+1,require_index_exact_bytes=True))
dump(OUT,receipt)
print(json.dumps(dict(receipt=ident(OUT),preserved=len(preserved),files_with_receipt=len(files)+1,read_files=len(previous)+len(records))))
