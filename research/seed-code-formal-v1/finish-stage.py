"""Publish local acceptance into maintenance only after all actual checks pass."""
from pathlib import Path
import copy,hashlib,json,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name
def read(name):return json.loads((D/name).read_bytes())
def save(p,obj):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
for stem in ['tests-v2','build-v2','content-v1','preservation-v1']:assert read(stem+'.status.json')['exit_code']==0,stem
for name in ['content-check.json','preservation-check.json','served-check.json','browser-interactions-v2.json','browser-layout-v1.json','browser-search-v1.json','browser-reader-v2.json','browser-final-v1.json','browser-formulas-v1.json','browser-tables-v1.json','browser-runtime-final-v1.json','visual-review.json']:assert read(name)['passed'],name
assert '# pass 432' in (D/'tests-v2.log').read_text('utf8')
assert read('browser-layout-v1.json')['layout_combinations']==24 and read('browser-layout-v1.json')['answers_opened']==18
assert len(read('browser-search-v1.json')['queries'])==6
assert read('browser-reader-v2.json')['code_copies']==2 and read('browser-reader-v2.json')['downloads']==1
assert read('closure.json')['preview_closed'] and read('closure.json')['browser_closed']
assert read('browser-visual-stable-v1.json')['passed']
content=read('content-check.json');visual=read('visual-review.json');assert visual['viewed_files']
for row in content['pages']:assert hashlib.sha256((R/row['file']).read_bytes()).hexdigest()==row['sha256']
summary={'status':'local_three_page_acceptance_passed','parent_commit':'4f047011c9532d66d990d859b34b6c782a3b51ac','formal_content':380,'navigation':7,'counts':content['counts'],'new_pages':content['pages'],'node_tests_passed':432,'strict_formulas':content['strict_formulas'],'local_links':content['local_links'],'layout_combinations':24,'article_font_px':22,'answers_opened':18,'search_queries':6,'bookmarks_and_progress':3,'crosslinks':3,'code_copies':2,'browser_downloads':1,'interactions':read('browser-interactions-v2.json'),'public_package':read('package.json'),'visual':visual,'preservation':read('preservation-check.json'),'production_build_seconds':read('build-v2.status.json')['seconds'],'large_chunk_warning_remaining_whole_book_gate':True,'display_formulas_checked':read('browser-formulas-v1.json')['display_formulas'],'tables_checked':read('browser-tables-v1.json')['tables'],'new_full_research_paper_credit':0,'new_Datawhale_credit':0,'model_calls':0,'training_runs':0,'dependency_installs':0,'GPU_runs':0,'new_agents':0,'new_listening':0,'paid_cloud_usage':0,'public_release':False,'whole_goal_complete':False,'next':'Read fixed Stable-DiffCoder v2 and Cola DLM v1 reports and adopted code; identity-only cues saved'}
summary['repair_record']=read('repair-record.json')
save(D/'acceptance.json',summary);save(R/'research/seed-code-formal-acceptance-v1.json',summary)
reading='''# Seed代码三正式页与交互

2026-10-26，父4f047011。采用上批三完整候选和独立伴随包，新增正式模型专题、Coder原文带读、Diffusion原文带读。正式380正文+7导航：180课程/54模型/75原文/70实验/1资源。没有新增论文全文或Datawhale阅读信用。

## 实际完成

三篇各8节6答案：[模型专题](../../docs/zh-cn/models/seed-code.md)、[Coder带读](../../docs/zh-cn/papers/seed-coder.md)、[Diffusion带读](../../docs/zh-cn/papers/seed-diffusion.md)。三个异步Vue交互分别展示筛选/覆盖、字符FIM、编辑抵消与假设成本。704条界面记录来自reference-v2逐项复核；13成员ZIP原字节复制为下载，没有新训练或重新生成成绩。

## 实际核验

432 Node测试、6严格公式、16本地正文链接通过；三旧页正文保持，只增加4条related。生产构建通过，已有大chunk警告继续留全书性能门。

真实浏览器检查三页×四宽度×明暗共24种22px正文布局，18道答案、6搜索、3收藏/进度恢复/互链、2复制/1下载。评分交互核对四策略×四分区16种来源结果、3门槛边界；FIM核词内/Unicode/空片段/交叉切口，编辑核两类三步，成本核预设/块大小/边界；三页重载默认值通过。公式与表格超宽时单独滚动，不让文档横向溢出。

HTTP资源、浏览器下载与原包SHA一致。截图生成与实际查看分开记录，详本批visual-review.json；运行时和关闭结果单独保存。第一版浏览器操作发现FIM切口交叉时短暂反向区间并报RangeError，虽最终显示恢复仍不验收；改成区间对象一次性更新，补11132种切口移动检查，再以build-v2和新错误记录重跑。原源码和错误日志保留。当前页面局部验收不等于全书公开验收。

## 保留与限制

Lab34伴随包26文件、旧Lab159/158/157共643文件、207上游与派生来源摘要保持，三候选未改写。Coder的教师标签/32与36层差异、CRUX定义、Diffusion代理目标未知及跨硬件速度限制继续保留；毫秒一直是教学假设。完整小模型/多seed/多GPU仍是设计，不强制补全量训练。

本轮0新增全文/Datawhale/模型/训练/权重/安装/API/GPU/代理/听核/云费。专用seedcode浏览器与4221预览已关闭。私有备份，Goal active，尚未公开/complete；从[续作说明](../seed-code-formal-v1/adoption-next.md)进入代码余支，再其余Seed/全部家族17方向/Datawhale逐篇与最终公开验收。
'''
with (R/'research/reading/seed-code-formal-v1.md').open('x',encoding='utf8',newline='\n') as f:f.write(reading)
paras=[
'**最新续作定位（Seed代码三正式页）**：2026-10-26，Goal active，父4f047011。models/seed-code、papers/seed-coder与seed-diffusion及三原创交互/独立包下载完成局部验收。正式380正文+7导航（180课程/54模型/75原文/70实验/1资源），不增加阅读信用。详reading/seed-code-formal-v1.md与seed-code-formal-acceptance-v1.json。',
'**实际检查**：432测试、6严格公式/16正文链接、24种22px明暗布局、18答案、6搜索、3收藏/进度/互链、2复制/1下载通过。四策略16分区结果、门槛/FIM/编辑/成本边界与三重载已核；13成员ZIP字节复用，浏览器/HTTP下载一致。旧伴随26文件、三Lab643文件、207源记录保持。',
'**直接下一与边界**：按seed-code-formal-v1/adoption-next.md接已锁Stable-DiffCoder/Cola-DLM原文与采用增量，再其余Seed/全家族17方向/Datawhale逐篇及最终公开验收。不强制完整训练，未知扩散实现/来源差异保持；大chunk留全书性能门。浏览器seedcode与4221预览已关，0新全文/Datawhale/模型/安装/GPU/代理/听核/云费；私有备份，未公开/complete。'
]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old;at=old.index(b'\n')+1;(R/rel).write_bytes(old[:at]+('\n'+'\n\n'.join('> '+p for p in paras)+'\n\n').encode('utf8')+old[at:])
rel='research/implementation-log.md';old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old;(R/rel).write_bytes(old+('\n\n## 2026-10-26：Seed代码三正式页与交互\n\n'+'\n'.join('- '+p for p in paras)+'\n').encode('utf8'))
rel='research/model-source-inbox.json';raw=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==raw;s=raw.decode('utf8');obj=json.loads(s);seed=next(x for x in obj['families'] if x['family']=='Seed');prior=copy.deepcopy(seed)
seed['state']='Thinking_OSS_modern_and_code_formal_groups_local_checked_other_branches_pending';seed['next']='按seed-code-formal-v1/adoption-next.md读已锁代码余支Stable-DiffCoder/Cola-DLM原文与采用路径，再其余Seed/全家族17方向/Datawhale逐篇和最终公开验收。'
entry=next(x for x in seed['entries'] if x['name']=='Seed-Coder与代码扩散');entry['state']='Coder_and_Diffusion_three_formal_pages_companion_interactions_local_checked_remaining_code_cues_unread';entry['next']='Coder/Diffusion正式组已局部核验；Stable-DiffCoder v2/Cola DLM v1及仓库身份已登记next-source-cues；全文/采用代码仍未读，不计通读。'
seed['reading_records'].append('reading/seed-code-formal-v1.md');seed['seed_code_formal_checkpoint']={'acceptance':'seed-code-formal-acceptance-v1.json','pages':[x['file'] for x in content['pages']],'formal_content':380,'navigation':7,'node_tests':432,'browser_layouts':24,'authored_companion':'labs/34-data-pipeline/seed-code-companion-v1','new_full_paper_credit':0,'new_Datawhale_credit':0,'model_calls':0,'family_complete':False,'public_release':False}
at=s.rfind('{',0,s.index('"family": "Seed"'));decoded,length=json.JSONDecoder().raw_decode(s[at:]);assert decoded==prior;nl='\r\n' if '\r\n' in s[at:at+length] else '\n';prefix=s[s.rfind('\n',0,at)+1:at];lines=json.dumps(seed,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:]);(R/rel).write_bytes((s[:at]+replacement+s[at+length:]).encode('utf8'))
save(D/'maintenance-update.json',{'non_Seed_unchanged':True,'formal_content':380,'navigation':7});print('Local 3-page acceptance sealed; full goal remains active.')
