"""Seal only after production/browser/visual/closure evidence is complete."""
from pathlib import Path
import json,hashlib,shutil,copy,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name;BASE='6c9ed9027310c42d897058c18eb82f77c566af30'
def read(rel):return json.loads((R/rel).read_bytes())
def local(name):return read(f'research/{N}/{name}')
def save(rel,obj):
    with (R/rel).open('x',encoding='utf-8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==BASE
for name in ['companion-tests-v1','companion-run-v1','companion-verify-v1','assets-v1','catalog-v1','node-tests-v1','content-v1','build-v1']:assert local(name+'.status.json')['exit_code']==0
for name in ['browser-interactions-v1','browser-layout-v1','browser-reader-v1','browser-formulas-v1','browser-visual-v2','browser-extremes-v1','browser-runtime-v1']:assert local(name+'.json')['passed']
assert local('served-check.json')['passed'] and local('closure.json')['preview_closed'] and local('closure.json')['browser_closed']
visual=local('visual-review.json');assert visual['passed'] and visual['viewed_images']
for x in local('new-companion-lock.json')['files']:
    b=(R/x['path']).read_bytes();assert hashlib.sha256(b).hexdigest()==x['sha256']
images=[]
for p in sorted((R/'output/playwright'/N).glob('*.png')):
    target=D/'screenshots'/p.name;target.parent.mkdir(exist_ok=True);assert not target.exists();shutil.copyfile(p,target)
    images.append({'path':target.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'actually_viewed':p.name in visual['viewed_images']})
assert all(any(Path(x['path']).name==name for x in images) for name in visual['viewed_images'])
save(f'research/{N}/screenshot-manifest.json',{'images':images,'generated':len(images),'actually_viewed':len(visual['viewed_images'])})
summary={'status':'local_formal_group_checked','parent_commit':BASE,'pages':['docs/zh-cn/papers/stable-diffcoder.md','docs/zh-cn/models/seed-code.md'],'new_paper_pages':1,'model_increment':True,'formal_content':381,'navigation':7,'node_tests':436,'strict_formulas':9,'local_prose_links':11,'layout_combinations':16,'cache_extra_layouts':8,'model_new_section_layouts':4,'answers':12,'mask_ui_conditions':45,'cache_ui_conditions':27,'cache_step_checks':12,'search_queries':3,'favorites_and_progress':2,'copies':1,'downloads':1,'package':local('package-check.json'),'preservation':local('preservation-check.json'),'screenshots_generated':len(images),'screenshots_actually_viewed':len(visual['viewed_images']),'new_full_paper_credit':0,'new_Datawhale_credit':0,'Cola_partial_text_pages':[1,2,3,4],'Cola_original_pages':[],'model_calls':0,'training_runs':0,'new_dependencies':0,'GPU_runs':0,'paid_cloud_usage':0,'new_agents':0,'new_audio_listening':0,'public_release':False,'whole_goal_complete':False,'next':'Continue Cola v1: original p4 formula verification, then text p5 onward. Original-page review for p1-3 also pending. Other Seed/family/17-direction/Datawhale and full release gates remain.'}
save('research/stable-diffcoder-formal-acceptance-v1.json',summary)
text='''# Stable-DiffCoder正式带读与原创伴随实验

2026-10-26，父6c9ed902。新增papers/stable-diffcoder八节六答案，models/seed-code补一节与版本/来源，Seed Diffusion及911主线只增加related。正式381正文+7导航。阅读信用复用上批，不把正式化计成第二次全文。

两原创Vue交互分别读45组精确概率和27组符号调度，完整枚举输入范围与数值；缓存图显示提示、待填、已填、临时缓存和保留缓存。没有神经模型、置信度、EOS或真实KV数值。逐步状态不等于官方完整采样器。内容给出源报告提升和退步、1.3T/8192边界、损失分母与概率条件。

Lab52下独立stable-block-companion-v1仅标准库，7源文件加CHECKSUMS共8成员ZIP；项目外运行与核验通过，4输出字节一致。45组4140个布局质量以另一种二项CDF公式核验，27组275缓存事件核验；14坏参数、8重算SHA的语义篡改及拒绝覆盖通过。27调用数与上批直接执行已读上游方法的固定logits轨迹相同，但仍不代表真实权重推理。旧Lab52与Seed伴随共38文件不变，209上批来源摘要不变。

436 Node测试、9严格公式、11正文内链和整站生产构建通过。浏览器核16种320/390/768/1365明暗22px布局、12答案、两篇收藏/进度、3搜索、2正文往返、1复制/1下载；概率45条件、缓存27条件和12逐步状态、复位与刷新已核。另看缓存8布局与模型新增节4布局，公式/表横向滚动在窄屏内容容器内。具体图像生成与实际查看数量见screenshot-manifest，不把截图生成算作人工看过。

下载ZIP经浏览器、HTTP与源包SHA一致。运行时检查、真实视觉复核与专用预览/浏览器关闭均以本批JSON为证。全书已有大chunk提示仍属最终性能门；当前验收只覆盖本组，不宣称整站所有页面皆通过。

构建期间另读Cola v1第1–4页提取文本，原页/完整公式与后95页未读，新增全文信用0。详cola-initial-v1.md与JSONL和5项复用来源清单。下一步先核第4页原始公式，再读第5页起；不能仍说整篇未看过，也不能说99页已读。

持续私有备份，未公开/Pages/complete。没有新模型训练、权重下载、依赖安装、GPU费用、独立子代理或新试听。其余Seed分支、模型家族、17方向/Datawhale逐篇与完整首版及公开站点验收仍待继续。
'''
with (R/'research/reading'/f'{N}.md').open('x',encoding='utf-8',newline='\n') as f:f.write(text)
paragraphs=[
'**最新续作定位（Stable-DiffCoder正式组）**：2026-10-26，Goal active，父6c9ed902。一原文正式页/模型专题增量、两交互与Lab52独立包完成局部验收。正式381正文+7导航（180课程/54模型/76原文/70实验/1资源），不增加全文信用。详reading/stable-diffcoder-formal-v1.md与stable-diffcoder-formal-acceptance-v1.json。',
'**实际检查**：436测试、9严格公式/11正文链接、16明暗22px布局、12答案、3搜索、2收藏/进度/互链、1复制/1下载通过。45概率条件/4140布局，27缓存轨迹/275事件、12交互逐步状态；8成员包项目外4输出同字节。旧38实验文件及209来源摘要保持。所有新实验为解析/符号流程，0神经模型。',
'**直接下一与边界**：Cola v1已读p1–4提取文本，原页未核，见reading/cola-initial-v1.md；先看p4原式再从p5继续，不重复计算全文信用。再其余Seed/全家族17方向/Datawhale逐篇与最终公开验收。大chunk留最终性能门；stableblock浏览器与4222预览已关；0权重/安装/GPU/代理/新听核/云费。私有备份，未公开/complete。'
]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old;at=old.index(b'\n')+1;(R/rel).write_bytes(old[:at]+('\n'+'\n\n'.join('> '+x for x in paragraphs)+'\n\n').encode('utf-8')+old[at:])
rel='research/implementation-log.md';old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old;(R/rel).write_bytes(old+('\n\n## 2026-10-26：Stable-DiffCoder正式带读与分块概率/缓存\n\n'+'\n'.join('- '+x for x in paragraphs)+'\n').encode('utf-8'))
rel='research/model-source-inbox.json';raw=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==raw;s=raw.decode('utf-8');obj=json.loads(s);seed=next(x for x in obj['families'] if x['family']=='Seed');prior=copy.deepcopy(seed)
seed['state']='prior_groups_and_StableDiffCoder_formal_local_checked_Cola_partial_text4pages_other_branches_pending';seed['next']='Cola已读p1–4提取文本；先核p4原式再读p5起，p1–3原页也待核。其余Seed/全家族17方向/Datawhale与最终公开验收继续。'
entry=next(x for x in seed['entries'] if x['name']=='Seed-Coder与代码扩散');entry['state']='Coder_Diffusion_Stable_formal_local_checked_Cola_text_p1to4_only';entry['next']=seed['next']
seed['reading_records'] += [f'reading/{N}.md','reading/cola-initial-v1.md','reading/cola-initial-v1.jsonl']
seed['stable_diffcoder_formal_checkpoint']={'acceptance':'stable-diffcoder-formal-acceptance-v1.json','formal_content':381,'navigation':7,'new_paper_pages':1,'model_increment':True,'interactives':2,'node_tests':436,'layouts':16,'new_full_paper_credit':0,'model_calls':0,'family_complete':False,'public_release':False}
seed['cola_initial_checkpoint']={'manifest':'manifests/cola-initial-v1.json','text_pages':[1,2,3,4],'original_pages':[],'full_paper_credit':0,'next':'original p4 and text p5'}
pos=s.index('"family": "Seed"');start=s.rfind('{',0,pos);decoded,n=json.JSONDecoder().raw_decode(s[start:]);assert decoded==prior;oldblock=s[start:start+n];nl='\r\n' if '\r\n' in oldblock else '\n';prefix=s[s.rfind('\n',0,start)+1:start];assert not prefix.strip();lines=json.dumps(seed,ensure_ascii=False,indent=2).splitlines();new=lines[0]+nl+nl.join(prefix+x for x in lines[1:]);(R/rel).write_bytes((s[:start]+new+s[start+n:]).encode('utf-8'));assert json.loads((R/rel).read_bytes())==obj
print('Sealed checked local group; Goal remains active; repo stays private.')
