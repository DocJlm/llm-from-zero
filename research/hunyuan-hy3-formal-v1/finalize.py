from pathlib import Path
import json,hashlib,subprocess,copy
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def put(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']
for name in ['reference-v1','interaction-unit-v1','tests-v1','full-tests-v1','build-v1','build-v2','content-v1','catalog-v1','integrate-v1','preservation-v1','http-v1','http-v2','archive-v1']:assert read(D/(name+'.status.json'))['exit_code']==0,name
names=['content-check-v1','preservation-check','http-check-v2','pw-interactions-v2','pw-model-visual-v2','pw-paper-visual-v2','pw-lab-visual-v2','pw-links-v1','pw-copy-v1','pw-reading-v2','pw-search-v2','pw-download-v1','pw-final-v1','pw-table-detail-v2','pw-progress-v3','archive-check','preview-shutdown']
checks={n:read(D/(n+'.json')) for n in names}
for n,x in checks.items():assert x['passed'],n
assert "Browser 'hunyuanhy3formal' closed" in (D/'pw-close.log').read_text(encoding='utf8');assert 'exit_code' in read(D/'preview-status-v2.json');assert '# tests 355' in (D/'full-tests-v1.log').read_text(encoding='utf8') and '# fail 0' in (D/'full-tests-v1.log').read_text(encoding='utf8')
audit=checks['pw-final-v1']['audit'];assert not audit['errors'] and not audit['console'],audit;assert all(x['failure']['errorText']=='net::ERR_ABORTED' and x['url'].endswith('/rule-drafts-v1.zip') for x in audit['failedRequests']),audit
c=checks['content-check-v1'];assert c['content']==330 and c['strict_display_formulas']==8;interaction=checks['pw-interactions-v2'];assert interaction['ruleCases']==324 and interaction['draftCases']==48 and interaction['stageCases']==144 and interaction['keyboard_stage_advance']
visual=[checks['pw-'+n+'-visual-v2'] for n in ['model','paper','lab']];assert sum(len(x['layouts']) for x in visual)==24 and sum(len(x['answers']) for x in visual)==18;reading=checks['pw-reading-v2'];assert len(reading['rows'])==3 and sum(len(x['layouts']) for x in reading['rows'])==6;assert len(checks['pw-links-v1']['checks'])==6 and len(checks['pw-copy-v1']['copies'])==5;search=checks['pw-search-v2'];assert len(search['queries'])==4 and all(x['rank']>0 for x in search['queries'])
sources=[R/x['path'] for x in c['new_pages']]+[R/x['path'] for x in read(D/'backlink-insertions.json')]+[R/x for x in ['docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/components/RuleRevisionLab.vue','docs/.vitepress/theme/components/DraftVerificationLab.vue','docs/.vitepress/theme/utils/rule-drafts.mjs','tests/rule-drafts.test.mjs']]+[R/x['path'] for x in read(D/'published-assets.json')];assert len(sources)==140 and len(set(sources))==140
for row in c['new_pages']+read(D/'published-assets.json'):assert rec(R/row['path'])['sha256']==row['sha256'],row['path']
put(D/'final-source-lock.json',[rec(p) for p in sources]);put(D/'cache-file-index.json',[])
put(R/'research/manifests/hunyuan-hy3-formal-v1.json',{'date':'2026-10-24','parent_commit':parent,'fixed_prior_manifests':[rec(R/'research/manifests'/n) for n in ['hunyuan-hy3-primary-v1.json','hunyuan-hy3-code-v1.json','hunyuan-hy3-integration-v1.json','rule-drafts-core-v1.json','rule-drafts-recovery-v1.json']],'formal_files':[rec(p) for p in sources],'preservation':rec(D/'preservation-check.json'),'new_upstream_model_sources':[],'framework_documentation':rec(D/'documentation-scope.json'),'new_reading_credit':0,'license':'Original prose/widgets plus unchanged original Lab148 package; no upstream weights/code/figures redistributed'})
a=checks['archive-check'];http=checks['http-check-v2'];ranks=[q['rank'] for q in search['queries']]
report=f'''# Hy3模型、发布带读与Lab148三正式页

2026-10-24，父{parent}，Goal active。上一轮完整Lab148 CPU流程与私有推送属于实质进展；本轮完成三正式页、两原创教学交互及完整下载的本地验收。正式330内容+7导航（180课程、41模型、49带读、59实验、1资源）；混元全家族、整书与公开站点仍未完成。

## 正文与既有证据

三页各8节6题，实验页另含CPU至八GPU完整8子节设计，8处展示公式严格KaTeX通过。模型专题保留主Q投影8192与隐藏4096、首层Dense与后续专家宽度、192选8加共享、sigmoid路由偏置用途、两版特殊标签/词表行数、模板默认与工具外层关联、单MTP层递推复用及HF/vLLM采用边界。

带读按发布文章/模型卡/配置/源码区分材料，保留20/30/40项表的不同条件、Terminal-Bench/SkillsBench版本、星号双值、百分点与相对变化、中文标准差/英文variance冲突、128×16轨迹及mini batch单位、seq-mean-token-mean与IcePop双界置零。读者正文没有研究候选占位，不以链接替代核心解释。

Lab148采用已锁定data-v2/runtime-source-v5和114成员完整包，137个原实验文件全保持。原创395632参数，512世界/3072题/9216模式目标；已有6与2+4完整训练状态相同，随机待核与ready恢复相同。三条greedy各18请求/3825词元，格式和答案0/18、证书0/12，失败不被交互的正确控制例子替代。训练CLI教师强制验证与另行生成评分在正文拆开。完整三seed1000步、消融、多GPU仍为设计；本轮0神经前向或训练更新。

## 两个可操作的计算过程

RuleRevisionLab固定六条SET/REVOKE记录，覆盖历史位置、输入、F/G、D0/D1/并排、三证书模式的324组合。JS按前向栈维护规则，独立Python oracle按撤销集合向后找；答案、证书、结构词元和每事件状态均逐项核对。e3撤销恢复e1，e1也撤销后变NA，其他命名空间不受影响；已知0与未知NA分开。

DraftVerificationLab固定可达概率例子，覆盖首次/第二次拒绝、全部接受、EOS、深度1/2、含锚的2/3/4预算、u=0.1/0.8，共48配置和144阶段。独立Fraction参考与JS、浏览器渲染一致；目标算过的后缀不等于已提交词元，首次拒绝保留已接受前缀，全部接受有余量才发bonus，EOS立刻终止。明确目标锚X、残差/额外抽样区间和教师缓存刷新开销，不运行或模拟测量神经质量。

原生change/click驱动全部DOM检查，不读Vue内部状态；另外实际Playwright select与Enter双阶段通过。11个组件ID唯一、label关联正常。Vue useId只查询相关官方接口片段，记录SSR与setup边界，未记模型/论文/Datawhale阅读信用。

## 网站验收

全站355项测试及修复前后两次生产构建通过，三个页面共24个明暗布局（320/390/768/1365）及6个22px大字号布局无页面横向溢出。18题展开与8公式显示通过；四搜索排名{ranks}并实际进入待核恢复章节；6次三页互链、5个代码块复制与剪贴板一致。三篇收藏在阅读库出现，刷新位置恢复、键盘回顶通过。另待初始80ms恢复完成后，4500像素处的50%/60%/32%进度与章节保存、刷新恢复也核对；早期补查助手抢在初始恢复前滚动而超时，现场读到已恢复的旧1105位置，修正助手等待条件后v3通过，未改生产阅读组件。

124个本地资源逐一HTTP与源文件SHA核对；{http['new_page_link_checks']}条页面链接、{http['unique_HTTP_paths']}个唯一路径及锚点通过。浏览器实际下载409925字节/114成员ZIP，与原包和站点副本同字节、逐成员SHA一致。保存{a['PNG_retained']}张截图，其中实际查看{a['PNG_actually_viewed']}张；具体实看列表与观察在visual-review.json，未将截图生成数写成全部实看。页面错误及console警告错误均0；下载引起的导航中止按实际记录单列。

首次截图实看发现概率表继承全站100px最小列宽，伸出自身卡片，旧检查仅约束整个组件因而漏检。旧组件、29张截图与通过记录保留；局部设置列宽下限0和固定表布局，增加各表格/单元格相对卡片边界检查，v2重建和页面复核通过。目标临时核验缓存与已提交缓存标签同时明确。计算模块未变；截图中的v1属于修复前证据，v2属于最终页面。

构建耗时按原始日志保存；大资源包提示若有仍保留，未以本批页面验收代替整书最终性能审查。没有新依赖或打包策略变更。

## 保持与接续

2272参考缓存、65历史Mamba源、Lab145/146/147/148的72/99/105/137文件、十五候选锁及32本地张量SHA不变。上一批136正式源中129保持，7个预定登记/目录/回链文件有before原件；七处回链移除可逐字节还原。新140文件锁覆盖三页、回链、主题登记、目录、组件/计算/测试及124资源。上游快照、依赖、凭据和张量未纳入提交。

浏览器已关闭，预览核PID/命令后停止、4209释放且实际终态已读。未新增模型/生成API/GPU/费用/代理或研究阅读信用；旧B听核与1503–1514审阅不扩用。继续HY2完整原文缺口、Hy4及相关混元多模态，再其他家族/Datawhale逐篇阅读、整书审校与完整公开验收。持续私有备份，Goal保持active，未公开或标complete。
'''
rp=R/'research/reading/hunyuan-hy3-formal-v1.md';assert not rp.exists();rp.write_text(report,encoding='utf8',newline='\n')
accept={'date':'2026-10-24','parent_commit':parent,'goal':'active','passed_bounded_acceptance':True,'formal_content':330,'navigation':7,'counts':c['counts'],'new_pages':c['new_pages'],'new_widgets':2,'display_formulas':8,'full_design_sections':8,'tests':355,'builds':2,'DOM_rule_cases':324,'DOM_draft_configurations':48,'DOM_draft_stages':144,'viewport_layouts':24,'large_font_layouts':6,'answers_toggled':18,'search_ranks':ranks,'clicked_links':6,'copied_blocks':5,'reading_restorations':[{'id':x['id'],'before':x['before']['scrollY'],'after':x['restored']} for x in reading['rows']],'assets':124,'HTTP_links':http['new_page_link_checks'],'HTTP_paths':http['unique_HTTP_paths'],'package_members':114,'package_bytes':409925,'PNG_retained':a['PNG_retained'],'PNG_actually_viewed':a['PNG_actually_viewed'],'old_cache_files_unchanged':2272,'Lab148_files_unchanged':137,'new_neural_forward_training_GPU_calls':0,'new_dependencies':0,'new_agents':0,'new_upstream_model_downloads':0,'new_reading_credit':0,'fees':0,'browser_closed':True,'preview_stopped_and_terminal':True,'whole_book_complete':False,'family_complete':False,'public_release':False,'evidence':{n:rec(D/(n+'.json')) for n in checks}};put(R/'research/hunyuan-hy3-formal-acceptance-v1.json',accept)
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
note=f'''
> **最新续作定位（Hy3/Lab148三正式页本批完成）**：2026-10-24，Goal active，父{parent[:8]}。models/hunyuan-hy3、papers/hunyuan-hy3、labs/rule-drafts，两交互/124资源本地验收；正式330内容+7导航（180课程/41模型/49带读/59实验/1资源）。详reading/hunyuan-hy3-formal-v1.md与hunyuan-hy3-formal-acceptance-v1.json。
>
> **验证**：355测试/两构建，324规则与48候选/144阶段DOM，24明暗布局/6大字号、18题/8公式，四搜索{ranks}/6互链/5复制/三篇收藏与刷新恢复；{http['new_page_link_checks']}链接/{http['unique_HTTP_paths']}路径，114成员409925B下载同原包。{a['PNG_retained']}PNG实看{a['PNG_actually_viewed']}；旧6步训练18请求0正确/0解析如实保留，本批0神经运行。
>
> **直接下一与保持**：HY2完整原文缺口、Hy4及相关混元多模态，继而其余家族/Datawhale/整书验收公开，家族未完成。2272缓存/65历史/72Lab145/99Lab146/105Lab147/137Lab148/十五候选锁/32本地张量保持，新140正式源锁。无GPU/API/上游权重/依赖/新代理/费用/阅读信用，旧B/旧审阅不扩。浏览器关闭、预览核PID停止且终态；持续私有备份，未公开/Pages/complete。
>

'''
for name,addition in [('HANDOFF.md',note),('research/first-edition-remaining-20261021.md','\n> 2026-10-24续更：Hy3模型/带读/Lab148三正式页、两交互/124资源本地验收；正式330+7，355测试/两构建。下一HY2完整原文缺口、Hy4/相关多模态，再其他家族/Datawhale/整书验收公开；详reading/hunyuan-hy3-formal-v1.md，Goal active。\n\n')]:
 p=R/name;b=p.read_bytes();i=b.index(b'\n')+1;addition=addition.encode();p.write_bytes(b[:i]+addition+b[i:]);assert p.read_bytes().replace(addition,b'',1)==b
p=R/'research/implementation-log.md';b=p.read_bytes();p.write_bytes(b+('\n\n## 2026-10-24 Hy3三正式页集成\n'+note).rstrip().encode()+b'\n');assert p.read_bytes().startswith(b)
inbox=R/'research/model-source-inbox.json';s=inbox.read_bytes().decode();decoder=json.JSONDecoder();start=s.rfind('{',0,s.index('"family": "混元 Hunyuan"'));old,n=decoder.raw_decode(s[start:]);end=start+n;part=s[start:end];a=part.rfind('{',0,part.index('"name": "Hy3与Hy4"'));entry,z=decoder.raw_decode(part[a:]);b=a+z;entry=copy.deepcopy(entry)
entry.update(state='Hy3_three_formal_pages_Lab148_CPU_local_acceptance_done_Hy4_partial',next='继续HY2完整原文缺口、Hy4及已批准混元多模态。',reading='reading/hunyuan-hy3-formal-v1.md',acceptance='hunyuan-hy3-formal-acceptance-v1.json',formal_integration=True,formal_pages=['../docs/zh-cn/'+p+'.md' for p in ['models/hunyuan-hy3','papers/hunyuan-hy3','labs/rule-drafts']],Lab148_completion_scope='CPU workflow and complete design plus formal page locally verified; full learning and GPU unexecuted',full_training_GPU_executed=False,last_neural_evidence='rule-drafts-recovery-v1/run-summary.json',new_neural_calls_this_batch=0,backward_calls_this_batch=0,optimizer_update_scope='Previous Lab148 diagnostics summed across separate runs; longest trajectory6; current formal integration0')
nl='\r\n' if '\r\n' in part else '\n'
def fmt(v,indent):
 lines=json.dumps(v,ensure_ascii=False,indent=2).splitlines();return lines[0]+''.join(nl+' '*indent+x for x in lines[1:])
part=part[:a]+fmt(entry,6)+part[b:]
for key,value in [('state','Large_Dense_A13B_TurboS_T1_Hy3_formal_done_remaining_language_multimodal'),('next','继续HY2完整原文缺口、Hy4及相关多模态、其他家族、Datawhale实际阅读与整书验收公开。'),('last_checked','2026-10-24'),('reading_records',old['reading_records']+['reading/hunyuan-hy3-formal-v1.md'])]:
 k=part.rindex('"'+key+'":');vstart=part.index(':',k)+1
 while part[vstart].isspace():vstart+=1
 _,vend=decoder.raw_decode(part[vstart:]);part=part[:vstart]+fmt(value,4)+part[vstart+vend:]
updated=s[:start]+part+s[end:];new=json.loads(updated);previous=json.loads(s);nf=next(x for x in new['families'] if x['family']=='混元 Hunyuan');assert nf['entries'][:3]==old['entries'][:3] and nf['entries'][4:]==old['entries'][4:];assert [x for x in new['families'] if x['family']!='混元 Hunyuan']==[x for x in previous['families'] if x['family']!='混元 Hunyuan'];assert updated[:start]==s[:start] and updated[start+len(part):]==s[end:];inbox.write_bytes(updated.encode())
put(D/'maintenance-preservation.json',{'passed':True,'first_LF_insertions_only':True,'log_append_only':True,'other_families_and_entries_unchanged':True,'inbox_outside_Hunyuan_raw_bytes_unchanged':True,'files':[{'before':rec(D/'before'/p),'after':rec(R/p)} for p in maintenance]});print({'passed':True,'formal_content':330,'navigation':7,'source_lock':140,'goal':'active'})
