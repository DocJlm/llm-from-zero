from pathlib import Path
import json,hashlib,subprocess,copy
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def put(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']
for name in ['tests-v1','build-v1','content-v1','catalog-v1','preservation-v1','http-v1','archive-v1']:
 assert read(D/(name+'.status.json'))['exit_code']==0,name
names=['content-check-v1','preservation-check','http-check-v1','pw-state-v1','pw-budget-0-v1','pw-budget-1-v1','pw-budget-2-v1','pw-budget-3-v1','pw-turbos-visual-v1','pw-t1-visual-v1','pw-paper-visual-v1','pw-lab-visual-v1','pw-links-v1','pw-copy-v1','pw-reading-v1','pw-search-v1','pw-download-v1','pw-keyboard-v1','pw-final-v1','archive-check','preview-shutdown']
checks={n:read(D/(n+'.json')) for n in names}
for n,x in checks.items():assert x['passed'],n
assert "Browser 'hunyuanturbosformal' closed" in (D/'pw-close.log').read_text(encoding='utf8')
assert 'exit_code' in read(D/'preview-status.json')
assert '# tests 349' in (D/'tests-v1.log').read_text(encoding='utf8') and '# fail 0' in (D/'tests-v1.log').read_text(encoding='utf8')
audit=checks['pw-final-v1']['audit'];assert not audit['errors'] and not audit['console'],audit
assert all(x['failure']['errorText']=='net::ERR_ABORTED' and x['url'].endswith('/state-budget-v2.zip') for x in audit['failedRequests']),audit
c=checks['content-check-v1'];assert c['content']==327 and c['strict_display_formulas']==6
assert checks['pw-state-v1']['state_cases']==81
assert sum(checks[f'pw-budget-{i}-v1']['prefix_states'] for i in range(4))==2919
assert sum(checks[f'pw-budget-{i}-v1']['configurations'] for i in range(4))==160
visual=[checks['pw-'+n+'-visual-v1'] for n in ['turbos','t1','paper','lab']]
assert sum(len(x['layouts']) for x in visual)==32 and sum(len(x['answers']) for x in visual)==24
reading=checks['pw-reading-v1'];assert len(reading['rows'])==4 and sum(len(x['layouts']) for x in reading['rows'])==8
assert len(checks['pw-links-v1']['checks'])==12 and len(checks['pw-copy-v1']['copies'])==5
search=checks['pw-search-v1'];assert len(search['queries'])==5 and all(x['rank']>0 for x in search['queries'])
sources=[R/x['path'] for x in c['new_pages']]+[R/x['path'] for x in read(D/'backlink-insertions.json')]+[R/x for x in ['docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/components/StateCarryLab.vue','docs/.vitepress/theme/components/AdaptiveBudgetLab.vue','docs/.vitepress/theme/utils/state-budget.mjs','tests/state-budget.test.mjs']]+[R/x['path'] for x in read(D/'published-assets.json')]
assert len(sources)==136 and len(set(sources))==136
for row in c['new_pages']+read(D/'published-assets.json'):assert rec(R/row['path'])['sha256']==row['sha256'],row['path']
put(D/'final-source-lock.json',[rec(p) for p in sources]);put(D/'cache-file-index.json',[])
put(R/'research/manifests/hunyuan-turbos-formal-v1.json',{'date':'2026-10-24','parent_commit':parent,'fixed_prior_manifests':[rec(R/'research/manifests'/n) for n in ['hunyuan-turbos-primary-v1.json','hunyuan-turbos-code-v1.json','state-budget-core-v1.json','state-budget-recovery-v1.json']],'formal_files':[rec(p) for p in sources],'preservation':rec(D/'preservation-check.json'),'new_upstream_model_sources':[],'framework_documentation':rec(D/'documentation-scope.json'),'new_reading_credit':0,'license':'Original teaching prose/widgets plus unchanged Lab147 v2 original package; no upstream weights/code/figures redistributed'})
a=checks['archive-check'];http=checks['http-check-v1'];ranks=[q['rank'] for q in search['queries']]
report=f'''# TurboS、T1与Lab147四正式页集成

2026-10-24，父{parent}，Goal active。两模型专题、TurboS带读、Lab147实验页及两个原创交互本地验收。正式327内容+7导航（180课程、40模型、48带读、58实验、1资源）。混元全家族、整书和公开站点仍未完成。

## 正文与真实实验范围

四页各8节6答案，Lab147另含CPU至8GPU完整8子节设计；6展示公式严格KaTeX通过。TurboS把7A/57M/64F计数矛盾、未知层序、共享与专用专家、矩阵与卷积状态、精度与生成预算分开。T1区分Preview/正式底座、96.7%后训练分母、奖励与自我评分、逐行评测、历史服务上限与旧平台公告范围。带读保留版本映射、图4仿射合并、教师答案泄漏、相对优势与绝对质量、原AVG77.9和等权78.69的不同定义。

Lab147采用runtime-source-v2/data-v2既有原始记录，105非张量文件保持。1024世界、6144题、18432模式样本，混合模型740996参数；当前完整单进程CPU流程已经实现，三seed学习、RL和多GPU仍为明确扩展设计。此前6与2+4训练完整payload精确，163词元暂停恢复至1818词元同字节。等160预算18请求0正确0可解析，split32/160输出1377亦0/18；共享随机流不支持纯预算因果归因。本轮没有重新训练、推理或增加模型运行数量。

从研究候选迁入时移除了过时的“实验待实现”说明，将追加事实归入相关章节，并把下载后工作目录、恢复新输出目录和short证书不适用讲清。实际神经失败记录没有被交互中的正确示例替代。

## 两项交互

StateCarryLab使用原创两格状态h/q，3初态×3保存位置×3边界×3恢复方法，共81状态。独立Fraction逐步参考、JS计算与浏览器DOM相符；完整恢复、只恢复摘要、只退位置计数分别展示，padding末尾摘要碰巧相同时继续读0可以揭露q不一致，独立样本重置会遮住此前错误。

AdaptiveBudgetLab使用Lab147独立Python codec/oracle，覆盖强制short/trace和自主模式、正确/错误答案、错误证书、模式错位、缺EOS、等/差异预算和4上限。160有效配置、2919逐词元前缀在单元和DOM中核模式、状态、错误、答案、证书、有效上限与实际词元；自主选择计生成成本，强制标记在输入内。分母始终一个请求，语法闭合不自动等于答案或证书正确。两项均为受控原创演示，不运行模型。

沿用现有VitePress+Vue设计。官方Vue useId文档仅查询相关接口片段并记录范围，不登记模型/论文/整仓通读。没有新增上游模型研究信用或Datawhale阅读信用。

## 本地网站验证

349测试与一次生产构建通过。构建保留大于500kB的资源包提示，上一批同样存在；本轮未改打包策略，完整首版仍需整体性能验收。四篇共32明暗布局（320/390/768/1365）和8个22px大字号视口无页面横向溢出；24答案实际展开，6公式正常。原生选择、Home/End、重置及隐蔽状态差异检查通过。五搜索排名{ranks}，实际进入训练恢复章节；12互链点击、5代码块复制与剪贴板一致。四篇收藏、阅读库、刷新位置恢复和键盘回顶均通过。

119发布资源逐一HTTP与源文件同字节；{http['new_page_link_checks']}链接、{http['unique_HTTP_paths']}唯一路径与锚点通过。真实浏览器下载1169808字节、106成员ZIP与此前便携包及发布副本同字节，逐成员SHA复核。保存{a['PNG_retained']}张PNG，实际查看{a['PNG_actually_viewed']}张，具体范围见visual-review.json；不把生成截图数量当作全部实看。页面错误/console警告错误为0，下载导致的导航中止单列保留。

## 检查过程与保留

搜索验收助手生成时多一个右方括号，node --check在浏览器执行前发现；修正前源另存，修正生成器与助手后14个脚本语法通过。该失误没有修改生产页面。其余执行结果与异常若有，保留对应原始日志及独立说明，不把失败输出覆盖成通过。

1944旧参考缓存、65历史Mamba源、Lab145/146/147的72/99/105文件、14本地张量和十份候选锁核SHA不变。上批90正式源的预定注册/导航/回链修改留before原字节；七处回链移除后能精确还原旧文件。新136正式源锁覆盖四页、七回链页、注册/目录、两组件/计算/测试及119资产。实验.pt继续本地忽略，不纳入Git或ZIP；无凭据、依赖或上游快照进入提交。

浏览器已关闭，预览核PID及命令后停止、4208端口释放且终态已读。没有新增依赖、模型权重、生成API、GPU、子代理或费用；旧素材B听核和旧1503–1514审阅不扩用，受阻旧目录不碰。

## 接续

继续已批准的混元后续语言路线（HY2原文缺口、Hy3/Hy4）和相关多模态分支，再接其余家族、Datawhale实际阅读、整书审校与最终公开验收。不因本批四页完成缩小总范围。持续私有commit/push，完整首版验收前不公开仓库或Pages，Goal保持active。
'''
rp=R/'research/reading/hunyuan-turbos-formal-v1.md';assert not rp.exists();rp.write_text(report,encoding='utf8',newline='\n')
accept={'date':'2026-10-24','parent_commit':parent,'goal':'active','passed_bounded_acceptance':True,'formal_content':327,'navigation':7,'counts':c['counts'],'new_pages':c['new_pages'],'new_widgets':2,'display_formulas':6,'full_design_sections':8,'tests':349,'builds':1,'DOM_state_cases':81,'DOM_budget_configurations':160,'DOM_budget_prefix_states':2919,'viewport_layouts':32,'large_font_layouts':8,'answers_toggled':24,'search_ranks':ranks,'clicked_links':12,'copied_blocks':5,'reading_restorations':[{'id':x['id'],'before':x['before']['scrollY'],'after':x['restored']} for x in reading['rows']],'assets':119,'HTTP_links':http['new_page_link_checks'],'HTTP_paths':http['unique_HTTP_paths'],'package_members':106,'package_bytes':1169808,'PNG_retained':a['PNG_retained'],'PNG_actually_viewed':a['PNG_actually_viewed'],'old_cache_files_unchanged':1944,'Lab145_files_unchanged':72,'Lab146_files_unchanged':99,'Lab147_files_unchanged':105,'new_neural_forward_training_GPU_calls':0,'new_dependencies':0,'new_agents':0,'new_upstream_model_downloads':0,'new_reading_credit':0,'fees':0,'browser_closed':True,'preview_stopped_and_terminal':True,'whole_book_complete':False,'family_complete':False,'public_release':False,'evidence':{n:rec(D/(n+'.json')) for n in checks}}
put(R/'research/hunyuan-turbos-formal-acceptance-v1.json',accept)
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
note=f'''
> **最新续作定位（TurboS/T1/Lab147四正式页本批完成）**：2026-10-24，Goal active，父e5b3333d。models/hunyuan-turbos、models/hunyuan-t1、papers/hunyuan-turbos、labs/state-budget，两交互/119资源本地验收；正式327内容+7导航（180课程/40模型/48带读/58实验/1资源）。详reading/hunyuan-turbos-formal-v1.md及hunyuan-turbos-formal-acceptance-v1.json。
>
> **验证**：349测试/一构建、81状态恢复+160配置/2919协议前缀DOM、32明暗布局/8大字号、24答案/6公式、五搜索{ranks}/12互链/5复制/四篇收藏与刷新恢复；{http['new_page_link_checks']}链接/{http['unique_HTTP_paths']}路径，106成员1169808B下载同原包。{a['PNG_retained']}PNG实看{a['PNG_actually_viewed']}；原6步训练18请求0正确0解析如实保留，无本批神经运行。
>
> **直接下一与保留**：混元后续语言（HY2原文缺口、Hy3/Hy4）、相关多模态及其余家族/Datawhale/整书范围继续；家族未完成。1944缓存/65历史源/72Lab145/99Lab146/105Lab147/十候选锁和14本地张量不变，新136正式源锁。0GPU/API/上游模型下载/依赖/新代理/费用/阅读信用，旧B/旧审阅不扩。浏览器关闭、预览核PID停止且终态；持续私有备份，未公开/Pages/complete。
>

'''
for name,addition in [('HANDOFF.md',note),('research/first-edition-remaining-20261021.md','\n> 2026-10-24续更：TurboS/T1/带读/Lab147四正式页与两交互/119资源本地验收，正式327+7，349测试/一构建。下一混元后续语言与多模态及原家族/Datawhale/整书范围不缩，HY2原文仍缺；详reading/hunyuan-turbos-formal-v1.md。Goal active、持续私有备份、未公开。\n\n')]:
 p=R/name;b=p.read_bytes();i=b.index(b'\n')+1;addition=addition.encode();p.write_bytes(b[:i]+addition+b[i:]);assert p.read_bytes().replace(addition,b'',1)==b
p=R/'research/implementation-log.md';b=p.read_bytes();p.write_bytes(b+('\n\n## 2026-10-24 TurboS/T1四正式页集成\n'+note).encode());assert p.read_bytes().startswith(b)
inbox=R/'research/model-source-inbox.json';s=inbox.read_bytes().decode();decoder=json.JSONDecoder();start=s.rfind('{',0,s.index('"family": "混元 Hunyuan"'));old,n=decoder.raw_decode(s[start:]);end=start+n;part=s[start:end];a=part.rfind('{',0,part.index('"name": "TurboS与后续推理线"'));entry,z=decoder.raw_decode(part[a:]);b=a+z;entry=copy.deepcopy(entry)
entry.update(state='TurboS_T1_four_formal_pages_Lab147_v2_local_acceptance_done_family_incomplete',next='继续HY2原文缺口、Hy3/Hy4及已批准混元相关多模态分支。',reading='reading/hunyuan-turbos-formal-v1.md',acceptance='hunyuan-turbos-formal-acceptance-v1.json',formal_integration=True,formal_pages=['../docs/zh-cn/'+p+'.md' for p in ['models/hunyuan-turbos','models/hunyuan-t1','papers/hunyuan-turbos','labs/state-budget']],full_training_GPU_executed=False)
nl='\r\n' if '\r\n' in part else '\n'
def fmt(v,indent):
 lines=json.dumps(v,ensure_ascii=False,indent=2).splitlines();return lines[0]+''.join(nl+' '*indent+x for x in lines[1:])
part=part[:a]+fmt(entry,6)+part[b:]
for key,value in [('state','Large_Dense_A13B_TurboS_T1_formal_done_remaining_language_multimodal'),('next','继续HY2原文缺口、Hy3/Hy4及相关多模态、其他家族、Datawhale实际阅读与整书验收公开。'),('last_checked','2026-10-24'),('reading_records',old['reading_records']+['reading/hunyuan-turbos-formal-v1.md'])]:
 k=part.rindex('"'+key+'":');vstart=part.index(':',k)+1
 while part[vstart].isspace():vstart+=1
 _,vend=decoder.raw_decode(part[vstart:]);part=part[:vstart]+fmt(value,4)+part[vstart+vend:]
updated=s[:start]+part+s[end:];new=json.loads(updated);previous=json.loads(s);nf=next(x for x in new['families'] if x['family']=='混元 Hunyuan')
assert nf['entries'][:2]==old['entries'][:2] and nf['entries'][3:]==old['entries'][3:]
assert [x for x in new['families'] if x['family']!='混元 Hunyuan']==[x for x in previous['families'] if x['family']!='混元 Hunyuan']
assert updated[:start]==s[:start] and updated[start+len(part):]==s[end:];inbox.write_bytes(updated.encode())
put(D/'maintenance-preservation.json',{'passed':True,'first_LF_insertions_only':True,'log_append_only':True,'other_families_and_entries_unchanged':True,'inbox_outside_Hunyuan_raw_bytes_unchanged':True,'files':[{'before':rec(D/'before'/p),'after':rec(R/p)} for p in maintenance]})
print({'passed':True,'formal_content':327,'navigation':7,'source_lock':136,'goal':'active'})
