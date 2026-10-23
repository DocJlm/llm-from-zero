from pathlib import Path
import hashlib,json,socket,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
assert parent==read(D/'start.json')['parent_commit']=='075e6db958832d884dd3b68b6e404f2db94cc382'
c=read(D/'content-check-v1.json');a=read(D/'asset-check.json');b=read(D/'browser-acceptance.json');v=read(D/'visual-review.json');http=read(D/'http-check-v1.json');download=read(D/'download-check.json')
assert c['passed'] and c['content']==308 and c['navigation']==7 and c['strict_display_formulas']==4 and c['full_design_nested_sections']==8
assert '# tests 313' in (D/'tests-v1.log').read_text(encoding='utf8') and '# fail 0' in (D/'tests-v1.log').read_text(encoding='utf8')
for name in ['tests-v1','build-v1','http-v1']:assert read(D/(name+'.status.json'))['exit_code']==0
assert b['passed'] and b['article_kinds']==['lab','model','paper'] and b['interactions_states']==17 and b['interactions_values']==51
assert b['responsive_scenes']==17 and b['viewport_capture_scenes']==17 and b['search_ranks']==[1,1,1,1] and b['font']=='22px'
assert abs(b['bookmark_before']-b['bookmark_restored'])<1 and not b['errors'] and not b['console'] and not b['unexpected_failed_requests']
for name in ['browser-article-lab-v1','browser-article-model-v1','browser-article-paper-v1']:
    x=read(D/(name+'.json'));assert x['passed'] and x['answers_open']==6 and len(x['sections'])==8
for name in ['browser-tables-v1','browser-paper-formulas-v1','browser-code-v1','browser-links-v1','browser-backlinks-v1']:assert read(D/(name+'.json'))['passed']
assert a['passed'] and a['assets']==37 and a['checksums']==36 and http['passed'] and http['new_page_link_checks']==962 and http['unique_HTTP_paths']==352
assert download['passed'] and download['bytes']==645414 and download['members']==31 and download['new_model_forwards']==0
assert v['generated']==98 and v['actually_viewed']==33 and v['usable_viewed']==24
assets=read(D/'published-assets.json')
for x in assets+c['new_pages']+v['files']:assert sha(R/x['path'])==x['sha256']
oldlab=read(D/'lab140-before.json');assert len(oldlab)==36
for x in oldlab:assert sha(R/x['path'])==x['sha256']
for batch in a['old_cache']:
    rows=read(R/'research'/batch['batch']/'cache-file-index.json')
    assert len(rows)==batch['files_unchanged']
    for x in rows:assert sha(R/x['path'])==x['sha256']
assert sum(x['files_unchanged'] for x in a['old_cache'])==946
assert "Browser 'minimaxm3' closed" in (D/'browser-close-v2.log').read_text(encoding='utf8')
assert read(D/'preview-shutdown.json')['intentional_shutdown'] and read(D/'preview-status.json')['exit_code']==4294967295
with socket.socket() as s:s.settimeout(1);assert s.connect_ex(('127.0.0.1',4202))!=0
paths=['docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/components/SparseBlocksLab.vue','docs/.vitepress/theme/components/ProbabilityMergeLab.vue','docs/.vitepress/theme/utils/sparse-blocks.mjs','tests/sparse-blocks.test.mjs']+[x['path'] for x in c['new_pages']]+['docs/zh-cn/'+x for x in ['models/index.md','papers/index.md','labs/index.md','models/minimax-m2-followups.md','course/06-transformer/causal-attention.md','course/12-training-systems/flash-attention.md','labs/workflow-selection.md']]+[x['path'] for x in assets]
lock=[{'path':p,'bytes':(R/p).stat().st_size,'sha256':sha(R/p)} for p in paths]
refs=read(D/'arithmetic-reference.json');reference_counts={k:len(x) for k,x in refs.items() if isinstance(x,list)}
accept={'date':'2026-10-23','parent_commit':parent,'goal':'active','previous_goal_turn':'progress','scope':'M3/M3.1 model page,MSA paper guide,Lab140 page,two arithmetic widgets and local site acceptance; not full-edition acceptance',
 'formal_content':308,'navigation':7,'counts':c['counts'],'new_pages':c['new_pages'],'sections_each':8,'answers_each':6,'display_formulas':4,'training_design_nested_sections':8,
 'tests':{'passed':313,'new_tests':5,'independent_arithmetic_references':reference_counts},'builds':[{'label':'build-v1','exit':0,'wrapper_elapsed_seconds':read(D/'build-v1.status.json')['seconds']}],
 'browser':b,'visuals':{k:x for k,x in v.items() if k!='files'},'HTTP':{'assets':37,'checksums':36,'new_page_links':962,'unique_paths':352,'additional_backlink_pages':7},'download':download,
 'new_model_forwards':0,'new_backwards':0,'new_optimizer_steps':0,'new_model_generation':0,'GPU_DDP_runs':0,'cloud_fees':0,'new_dependencies':0,'new_agents':0,'new_external_reading_credit':0,'new_Datawhale_credit':0,
 'old_Lab140_files_unchanged':36,'old_cache':a['old_cache'],'all_started_commands_terminal':True,'browser_closed':True,'preview4202_closed':True,'preview_nonzero_was_intentional_shutdown':True,
 'public_release':False,'full_edition_acceptance':False,'user_B_audio_confirmation_preserved':True,'policy_blocked_old_temp_directory_retained':True,
 'next':['Remaining MiniMax multimodal and research entries: reconcile prior reading, select only book-relevant concepts and inspect primary sources/media.','Continue other model families and actual Datawhale reading, then whole-book acceptance.','Public repository and Pages only after full first-edition acceptance; optional large training/GPU execution does not become an added release gate.']}
writes={D/'final-source-lock.json':pack(lock),R/'research/minimax-m3-formal-acceptance-v1.json':pack(accept),R/'research/manifests/minimax-m3-formal-v1.json':pack({'date':'2026-10-23','parent_commit':parent,'new_external_sources':[],'reading_basis':['reading/minimax-m3-primary-v1.md','reading/sparse-block-lab-v1.md'],'upstream_manifests':['minimax-m3-primary-v1.json','sparse-block-lab-v1.json'],'source_lock':'../minimax-m3-formal-v1/final-source-lock.json','assets':'../minimax-m3-formal-v1/published-assets.json','visuals':'../minimax-m3-formal-v1/visual-review.json','old_cache':a['old_cache']})}
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
note='''

> **最新续作定位（M3/MSA/Lab140正式集成）**：2026-10-23，Goal active，父075e6db9。三正式页models/minimax-m3、papers/minimax-msa、labs/sparse-blocks，两原创选块/概率交互与37下载完成本批本地验收。正式308内容+7导航（180课程/32模型/44带读/51实验/1资源）；各8节6答案、共4公式，Lab140正文完整8节CPU至8GPU设计。详research/reading/minimax-m3-formal-v1.md与minimax-m3-formal-acceptance-v1.json。
>
> **验收**：313测试；432选块穷举参考/36概率/36条件化/20LSE。一次构建成功，浏览器17状态51值、17响应式与17视口场景、18答案/4公式，表格滚轮/公式代码键盘/真实复制、6互链通过。22px字号、收藏与3530→3530.40px恢复；搜索首次检查可能捕到上次异步结果，清空等待零结果后补测四目标均第1，准确跳teacher-distribution。网站搜索实现未改。
>
> **截图与下载**：98图实际看33，9张旧裁切/旧搜索图不作最终证据，24张有效；65图仅留档。长组件裁切偏移和深色重载恢复竞争留原失败，最终用稳定视口截图。37资产/36SHA、962链接/352唯一路径通过；真实下载645414B/31成员ZIP SHA6217f93fb9d09224d810173964360acfa84ba5a052999b21e8a13e98770a1e83，同前批包外六命令已验证原包，不计新增训练。
>
> **范围与下一步**：0新模型前反向/更新/生成/GPU/费用/依赖/代理/上游通读/Datawhale信用。原36Lab140与946缓存SHA保持。下一处理其余MiniMax多模态/相关研究的一手来源与既有阅读对账，再其他家族/Datawhale和整书验收公开；不把所有工具产品扩张为本书范围。200步三seed/多GPU保留完整设计，不新增强制实跑。B音频确认沿用。
>
> **收尾**：全部命令终态，专用浏览器和4202预览已关；预览非零为核PID后的主动关闭。首次集成因旧课标题标记假设失败，补正确锚点后通过，原失败保留。首LF/12558B历史尾/日志前缀/非MiniMax对象保护，持续私有commit/push；旧被策略拒绝删除的临时目录保持原位，不重试/绕过，未公开/Pages/complete。
>
'''
p=R/'HANDOFF.md';old=p.read_bytes();i=old.index(b'\n')+1;writes[p]=old[:i]+note.replace('\n','\r\n').encode()+old[i:]
assert hashlib.sha256(writes[p][-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
log='''

## 2026-10-23 M3/MSA/Lab140正式集成

父075e6db9；三正式页各8节6答案、共4公式，Lab140完整8节训练/CPU至8GPU设计。两原创交互、37下载、7旧页互链，正式308+7。313测试通过（新增5项，432/36/36/20独立算术参考），一次构建成功。首集成脚本旧课锚点断言失败，按实际标题修复；保留原失败记录。

浏览器17状态51值、17响应式场景、17最终视口、18答案、4公式、表格滚轮/公式代码键盘/两代码真实复制/6互链通过。22px字号、收藏、3530→3530.40px恢复；搜索v1可能读到前次结果，v2每次清空并等待零选项后补测，四目标均第1且正确落锚。长组件截图v1/v2裁切偏移，v3深色重载触发恢复竞争；v4稳定视口通过。98图实际看33，其中9张旧图不作最终证据，24有效、65未看留档；未据截图问题改网站实现。

37资产36SHA，962链接/352路径通过。真实下载645414B/31成员ZIP与前批v2原包逐字节同，沿用该SHA的包外6命令验证，不增加模型运行信用。0新模型/训练/生成/GPU/费用/依赖/代理/上游通读/Datawhale信用；原36Lab140/946缓存未变。下一其余MiniMax多模态/相关研究、其他家族/Datawhale及全书验收公开；全训练仍设计不强制实跑，B音频确认沿用，旧策略拒绝临时目录不改。浏览器/4202预览已关，预览非零为主动收尾，Goal active私有备份。
'''
p=R/'research/implementation-log.md';writes[p]=p.read_bytes()+log.replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';old=p.read_bytes();i=old.index(b'\n')+1
note='\r\n> 2026-10-23续更：M3/M3.1、MSA、Lab140三正式页/两交互/37下载完成本批本地验收，正式308+7。313测试及一次构建、移动/深色/搜索/书签/下载通过；首集成锚点和截图/搜索验收脚本问题均留记录。下一其余MiniMax多模态/相关研究的原文与既有阅读对账，再其他家族/Datawhale、整书验收与公开。完整训练保留设计，不新增强制实跑。详reading/minimax-m3-formal-v1.md。\r\n'
writes[p]=old[:i]+note.encode()+old[i:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';a0=s.rfind('{',0,s.index('"family": "MiniMax"'));o,n=json.JSONDecoder().raw_decode(s[a0:]);b0=a0+n
for name in ['MiniMax-M3','MiniMax-M3.1 Flash']:
    e=next(x for x in o['entries'] if x['name']==name);e['state']='fixed_primary_research_MSA_Lab140_formal_local_acceptance_done;remaining_family_multimodal_andfullbook_pending'
    e['Lab140']['formal_integration']=True
    e['formal_integration']={'reading':'reading/minimax-m3-formal-v1.md','acceptance':'minimax-m3-formal-acceptance-v1.json','pages':[x['path'] for x in c['new_pages']],'widgets':2,'download_assets':37,'local_browser_acceptance':True,'public_release':False}
o['state']='MiniMax01_M1_M2_followups_M3_M31_MSA_Lab140_formal_local_done_multimodal_remainingfamily_pending'
o['next']='其余MiniMax多模态/相关研究的一手来源与既有阅读对账，按本书实际采用内容核查；再其他家族/Datawhale和整书验收公开。'
o['reading_records'].append('reading/minimax-m3-formal-v1.md');o['last_checked']='2026-10-23'
ls=json.dumps(o,ensure_ascii=False,indent=2).splitlines();rep=ls[0]+''.join(nl+'    '+x for x in ls[1:]);new=s[:a0]+rep+s[b0:]
assert new[:a0]==s[:a0] and new[a0+len(rep):]==s[b0:];json.loads(new);writes[p]=new.encode()
writes[D/'maintenance-preservation.json']=pack({'HANDOFF_first_lf_insertion':True,'HANDOFF_tail_bytes':12558,'HANDOFF_tail_sha256':hashlib.sha256(writes[R/'HANDOFF.md'][-12558:]).hexdigest(),'implementation_log_prefix_preserved':writes[R/'research/implementation-log.md'].startswith((D/'before/research/implementation-log.md').read_bytes()),'non_MiniMax_prefix_suffix_preserved':True,'old_cache_unchanged':946,'old_Lab140_files_unchanged':36})
reading='''# M3/MSA/Lab140正式集成与本地验收

2026-10-23，父075e6db9，Goal active。本批以已读M3/MSA一手研究和Lab140实作记录为依据，新增三正式页与网站交互，不新增上游通读或Datawhale阅读信用。上游固定版本、论文实际页读/图读范围见[一手研究记录](minimax-m3-primary-v1.md)，接口定点阅读、CPU实际运行和最终v2便携包见[Lab140记录](sparse-block-lab-v1.md)。未下载模型权重。

三正式页位于`docs/zh-cn/models/minimax-m3.md`、`papers/minimax-msa.md`和`labs/sparse-blocks.md`，每页8节6答案，共4个展示公式；Lab140正文另有完整8节CPU至8GPU实验设计。全站正式308篇+7导航：180课程、32模型、44带读、51实验、1资源。七处旧页互链接通主线、家族、带读与实验。

教学改写把长任务成本分成读材料、主注意力与草稿解码，再用可操作的12个分数说明当前块占预算、因果屏蔽顺序和GQA组共享。概率交互用同一组数区分逐头softmax后平均、选中支持先归一化，以及按LSE质量合并。网页数值是原创算术，不是训练曲线或模型测速。M3/M3.1层型、混合量化、模板参数、官方分数冲突仍按固定来源保留边界。

独立Python穷举/Fraction参考覆盖432选块配置、36概率组合、36条件质量和20合并比；新增5测试，总313通过。一次站点构建退出0。浏览器17状态51值、17响应式检查（320/390/1365与深色）、17最终视口截图场景通过；18答案展开、4公式渲染、表格横滚、公式和代码键盘滚动、两代码块实际剪贴板、6次互链点击通过。22px字号不横溢，M3收藏保留，3530px书签恢复到3530.40px。

首次集成假定旧课有编号标题，断言失败，改用实际标题后链接/内容检查通过。长组件元素截图v1/v2有裁切偏移；v3深色重载与阅读恢复竞争产生失败，保留脚本和日志。最终v4改用稳定视口，不修改产品实现。98PNG逐一索引，实际查看33；其中8旧裁切图和1旧搜索图不作最终证据，24张有效；65张只生成留档，不计已看。

搜索v1等待条件可能读到上一条查询的异步结果，截图高亮暴露这一点。v2每次先清空输入并等零结果，再输入新查询；M3标题、MSA标题、Lab140和“索引器向谁学习”均第1，最后实际跳到`teacher-distribution`，标题位于视口124.30px。旧排名仅保留诊断，正式采用v2。两轮均无页面异常/控制台警告。

37静态下载、36SHA以及962页面链接/352唯一路径通过HTTP检查，另核七个回链页。真实浏览器下载645414B、31成员ZIP，SHA `6217f93fb9d09224d810173964360acfa84ba5a052999b21e8a13e98770a1e83`，逐字节同前批最终v2包；其中文空格包外六命令全部退出0的证据按同SHA复用。本批没有重复训练或新增模型前反向/更新/生成。唯一请求失败记录为成功下载触发的`net::ERR_ABORTED`，其确切URL与保存文件核对一致。

原36个Lab140文件及946个历史上游缓存SHA未变；用户已完整试听B音频的确认继续有效。无GPU、云费用、新依赖或新子代理。两次专用浏览器均已关闭，4202预览核PID后主动结束，非零退出码如实记录；此前被策略拒绝删除的临时目录保持忽略与原位。

后续先处理其余MiniMax多模态/相关研究的实际书内相关内容与既有阅读对账，再其他家族、Datawhale逐篇阅读与整书验收。完整训练与多GPU保持充分设计，不额外强制昂贵实跑。仅私有备份，尚未公开仓库或Pages，不能据本批验收标记全书goal完成。

证据入口：[验收汇总](../minimax-m3-formal-acceptance-v1.json)、[源码/资产锁](../minimax-m3-formal-v1/final-source-lock.json)、[浏览器最终记录](../minimax-m3-formal-v1/browser-acceptance.json)、[截图阅读清单](../minimax-m3-formal-v1/visual-review.json)、[实际下载检查](../minimax-m3-formal-v1/download-check.json)。
'''
writes[R/'research/reading/minimax-m3-formal-v1.md']=reading.encode()
for p,data in writes.items():
    assert not p.exists() or p.relative_to(R).as_posix() in maintenance
    p.write_bytes(data)
print(json.dumps({'passed':True,'formal_content':308,'navigation':7,'source_files':len(lock),'screenshots_viewed':33,'assets':37,'goal':'active','references':reference_counts}))
