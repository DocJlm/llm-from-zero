from pathlib import Path
import json,hashlib,subprocess,copy
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def put(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();original_parent=read(D/'start.json')['parent_commit']
if parent!=original_parent:
 assert subprocess.check_output(['git','log','-1','--format=%P'],cwd=R,text=True).strip()==original_parent
 assert subprocess.check_output(['git','log','-1','--format=%s'],cwd=R,text=True).strip()=='Back up Hy4 pages and interactions before final browser acceptance'
for name in ['reference-v1','interaction-unit-v1','full-tests-v1','build-v1','build-v2','content-v2','content-v3','catalog-v1','integrate-v1','preservation-v1','http-v1','archive-v1']:assert read(D/(name+'.status.json'))['exit_code']==0,name
assert read(D/'content-v1.status.json')['exit_code']==1
names=['content-check-v3','preservation-check','http-check-v1','pw-interactions-v1','pw-model-visual-v2','pw-paper-visual-v2','pw-lab-visual-v2','pw-accessibility-v1','pw-links-v1','pw-copy-v1','pw-reading-v1','pw-search-v1','pw-download-v1','pw-final-v1','pw-progress-v1','pw-mobile-navigation-v2','pw-math-v1','archive-check','preview-shutdown']
checks={n:read(D/(n+'.json')) for n in names}
for n,x in checks.items():assert x['passed'],n
assert len(checks['pw-math-v1']['rows'])==13 and sum(row['clipped'] and row['moved'] for row in checks['pw-math-v1']['rows'])==11
assert "Browser 'hunyuanhy4formal' closed" in (D/'pw-close.log').read_text(encoding='utf8');assert 'exit_code' in read(D/'preview-status-v2.json');assert '# tests 360' in (D/'full-tests-v1.log').read_text(encoding='utf8') and '# fail 0' in (D/'full-tests-v1.log').read_text(encoding='utf8')
audit=checks['pw-final-v1']['audit'];assert not audit['errors'] and not audit['console'],audit;assert all(x['failure']['errorText']=='net::ERR_ABORTED' and x['url'].endswith('/index-reuse-v1.zip') for x in audit['failedRequests']),audit
c=checks['content-check-v3'];assert c['content']==333 and c['strict_display_formulas']==13;interaction=checks['pw-interactions-v1'];assert interaction['paths']==96 and interaction['layer_results']==576 and interaction['streams']==54 and interaction['stream_rows']==216 and interaction['reset']
visual=[checks['pw-'+n+'-visual-v2'] for n in ['model','paper','lab']];assert sum(len(x['layouts']) for x in visual)==24 and sum(len(x['answers']) for x in visual)==18;reading=checks['pw-reading-v1'];assert len(reading['rows'])==3 and sum(len(x['layouts']) for x in reading['rows'])==6;assert len(checks['pw-links-v1']['checks'])==6 and len(checks['pw-copy-v1']['copies'])==4;search=checks['pw-search-v1'];assert len(search['queries'])==4 and all(x['rank']>0 for x in search['queries'])
sources=[R/x['path'] for x in c['new_pages']]+[R/x['path'] for x in read(D/'backlink-insertions.json')]+[R/x for x in ['docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/components/Hy4IndexPathLab.vue','docs/.vitepress/theme/components/Hy4FourStreamsLab.vue','docs/.vitepress/theme/utils/hy4-paths.mjs','tests/hy4-paths.test.mjs']]+[R/x['path'] for x in read(D/'published-assets.json')];assert len(sources)==145 and len(set(sources))==145
for row in c['new_pages']+read(D/'published-assets.json'):assert rec(R/row['path'])['sha256']==row['sha256'],row['path']
put(D/'final-source-lock.json',[rec(p) for p in sources]);put(D/'cache-file-index.json',[])
put(R/'research/manifests/hunyuan-hy4-formal-v1.json',{'date':'2026-10-24','parent_commit':parent,'fixed_prior_manifests':[rec(R/'research/manifests'/n) for n in ['hunyuan-hy4-primary-v1.json','hunyuan-hy4-code-v1.json','index-reuse-core-v1.json','index-reuse-recovery-v1.json']],'formal_files':[rec(p) for p in sources],'preservation':rec(D/'preservation-check.json'),'new_upstream_model_sources':[],'new_reading_credit':0,'license':'Original prose/widgets plus unchanged original Lab149 package; no upstream weights/code/figures redistributed'})
a=checks['archive-check'];http=checks['http-check-v1'];ranks=[q['rank'] for q in search['queries']]
report=f'''# Hy4模型、发布带读与Lab149三正式页

2026-10-24，父{parent}，Goal active。此前Lab149完整CPU流程已验收，上一轮已把Hy4三页、两交互与完整下载作为待验收草稿私有备份，属于实质进展。本轮接续同一构建进程完成最终页面验收。正式333内容+7导航（180课程、42模型、50带读、60实验、1资源）；混元全家族、其余既定范围和整书公开尚未完成。

## 正文与来源范围

三篇各8节6题，实验页另含完整CPU至八GPU设计8子节；13展示公式严格KaTeX与页面渲染通过。使用固定Hy4发布说明、配置/模板、图表及HF采用源码的既有真实阅读，不重复给论文或Datawhale通读信用。

专题拆开770B主干/49B激活与额外MTP、MLA压缩维与头尺寸、21F/57S位置列表与每层主KV、sink分母与读后门、四流非归一sigmoid读写与恒等旁路。87.75GiB明确为条件存储估算，不能再乘21/78，也不代表完整峰值或实测加速。保留769907389085主参数的meta形状计数、1979状态名映射范围，不称运行发布权重。

带读区分发布主张、配置、模板和评测附录。重复调用ID能重复/漏回复、BF16/FP8重试末尾差异、120000+832与special标志范围、46行异单位/脚手架/分母、0813与0803身份冲突保留。iHC公式以固定HF实现为依据，不把独立文章获取缺口填成已读。

Lab149仍为原119文件、runtime-source-v1/data-v1、311365参数。历史六步训练12请求/1536词元，协议与答案0/12、证据0/6，NA precision无分母为空；6与2+4、随机0/1/7/9和贪心7恢复通过。完整1000步×三seed与GPU对照为已完成设计，未实际执行。本批0神经前向/训练更新，交互不改写旧模型成绩。

## 两个原创计算交互

Hy4IndexPathLab把六条记录暂作位置0–5，96组布置/问题/k/有效前缀/sink组合，共576层结果；指定索引评分与每层独立主读值。F/S共享当前问题的位置清单，各层仍有不同分数和值。有效前缀、稳定并列、k超过有效长度、sink占分母、主KV仍六层均核对。命中记录不等于语义利用，选址次数不当端到端加速。

Hy4FourStreamsLab保留四路标量，54组原值/pre偏置/post偏置/scale配置，共216流结果；按四路逆RMS混合、sigmoid读门、2sigmoid写门、标量RMS后的线性子层、原值旁路及动态head逐项显示。独立Python把矩阵行展开计算，与JS和实际DOM可见数字一致；读门总和可大于1，零输入保持有限且最终输出0。指定矩阵与全部参考可下载，浏览器数值不是FP32模型执行证明。

原生select与click驱动150组DOM设置，恢复默认通过；9个label关联与组件ID唯一，键盘Enter可重置和展开细节。只核本交互的基本可访问性，不称完成全站WCAG审计。

## 网站验收

全站360项测试通过，生产构建两次通过。首次内容checker在目录生成进程尚未结束时抢读旧目录，返回catalog identity错误；等待同一进程实际exit0后，v2通过。该checker还预先纠正公式总数：候选检查的18包含重复单独实验设计，三正式页应为6+2+5=13。旧失败脚本与日志保留，没有修改正文来迎合错误计数。

读者审阅再去掉实验页的制作计划段和“本批”措辞，说明改为读者的归档和复现操作；模型页不再提废弃的旧softmax方案。before-reader-review保留原文；实验源码、完整包和交互计算不变，最终构建与content-v3核修订正文。

24种明暗/320、390、768、1365布局及6种22px大字号布局通过；18题展开、13公式、四搜索排名{ranks}并实际进入已提交词元恢复章节、6次三页互链和4代码块剪贴板一致。三篇收藏在我的阅读中出现，刷新回到原位置，进度与章节非零且刷新保持，键盘回顶通过。

补核4500像素处的48%/56%/27%进度和章节刷新保持。检查助手在首次执行前允许已有“回顶后0进度”，并等待原组件80ms恢复与180ms保存定时器共300ms，再开始非零位置检查；没有修改阅读组件。移动顶部菜单→实验目录→Lab149和当前侧栏项目实际可达。首次移动助手因“实验手册”同时存在于顶栏/侧栏而strict locator失败，保留v1日志；v2只将定位收窄到实际观察到的VPNavScreen，成功后继续侧栏检查。13公式在320px逐一检查，11条较长公式能在各自区域内实际横向滚动，另外2条直接装入；未以页面不溢出代替公式可读性。

129个本地资源全部HTTP及SHA一致；{http['new_page_link_checks']}条页面链接、{http['unique_HTTP_paths']}个唯一路径和片段核对。实际浏览器下载1886770字节/119成员ZIP，与原包和公开资源目录副本同字节及逐成员SHA一致。保存{a['PNG_retained']}PNG，实际查看{a['PNG_actually_viewed']}张，清单与观察见visual-review.json，不把生成数写成实看数。页面错误/console警告错误均0；ZIP下载产生的导航中止单列。

## 保持与接续

2552参考缓存、65历史源、五旧Lab的72/99/105/137/119文件、十九候选锁及51本地张量保持。核心旧三说明通过此前before快照核原身份。上一批140正式源中133不变，7个预定登记/目录/回链文件有before；七回链删去新增段可恢复原字节。新145正式源锁覆盖三页、交互/计算/测试、主题/目录、回链与129资源。

浏览器已关闭，预览核PID/命令后停止、4210释放且实际终态已读取。无新增上游快照/权重、依赖、API/GPU/费用/代理或研究阅读信用。旧B试听及1503–1514审阅不扩用。下一按adoption-next补HY2有界来源调查，进入已登记混元理解/OCR、图像、视频/声音等关键多模态路线，随后其余家族、Datawhale与整书验收公开；不把所有产品审计扩为前置。持续私有备份，Goal active，未公开或complete。
'''
rp=R/'research/reading/hunyuan-hy4-formal-v1.md';assert not rp.exists();rp.write_text(report,encoding='utf8',newline='\n')
accept={'date':'2026-10-24','parent_commit':parent,'goal':'active','passed_bounded_acceptance':True,'formal_content':333,'navigation':7,'counts':c['counts'],'new_pages':c['new_pages'],'new_widgets':2,'display_formulas':13,'full_design_sections':8,'tests':360,'builds':2,'DOM_index_configurations':96,'DOM_layer_results':576,'DOM_stream_configurations':54,'DOM_stream_rows':216,'viewport_layouts':24,'large_font_layouts':6,'answers_toggled':18,'search_ranks':ranks,'clicked_links':6,'copied_blocks':4,'reading_restorations':[{'id':x['id'],'before':x['before']['scrollY'],'after':x['restored']} for x in reading['rows']],'assets':129,'HTTP_links':http['new_page_link_checks'],'HTTP_paths':http['unique_HTTP_paths'],'package_members':119,'package_bytes':1886770,'PNG_retained':a['PNG_retained'],'PNG_actually_viewed':a['PNG_actually_viewed'],'old_cache_files_unchanged':2552,'Lab149_files_unchanged':119,'new_neural_forward_training_GPU_calls':0,'new_dependencies':0,'new_agents':0,'new_upstream_model_downloads':0,'new_reading_credit':0,'fees':0,'browser_closed':True,'preview_stopped_and_terminal':True,'whole_book_complete':False,'family_complete':False,'public_release':False,'evidence':{n:rec(D/(n+'.json')) for n in checks}};put(R/'research/hunyuan-hy4-formal-acceptance-v1.json',accept)
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:
 expected=(D/'before'/name).read_bytes()
 if name=='HANDOFF.md' and (D/'continuation-state.json').exists():
  pos=expected.index(b'\n')+1;expected=expected[:pos]+read(D/'continuation-state.json')['handoff_addition'].encode()+expected[pos:]
 assert (R/name).read_bytes()==expected,name
note=f'''
> **最新续作定位（Hy4/Lab149三正式页本批完成）**：2026-10-24，Goal active，父{parent[:8]}。models/hunyuan-hy4、papers/hunyuan-hy4、labs/index-reuse，两交互/129资源本地验收；正式333内容+7导航（180课程/42模型/50带读/60实验/1资源）。详reading/hunyuan-hy4-formal-v1.md与hunyuan-hy4-formal-acceptance-v1.json。
>
> **验证**：360测试/两构建，96选址/576层、54四流/216流DOM，24明暗布局/6大字号、18题/13公式，四搜索{ranks}/6互链/4复制/三篇收藏进度与刷新恢复；{http['new_page_link_checks']}链接/{http['unique_HTTP_paths']}路径，119成员1886770B下载同原包。{a['PNG_retained']}PNG实看{a['PNG_actually_viewed']}；旧6步12请求正确0/协议0如实保留，本批0神经运行。
>
> **直接下一与保持**：按hunyuan-hy4-formal-v1/adoption-next.md补HY2有界来源调查，进入混元理解/OCR与其他关键多模态，再其余家族/Datawhale/整书验收公开，家族未完成。2552缓存/65历史/五旧Lab72,99,105,137,119/十九候选锁/51本地张量保持，新145正式源锁。0GPU/API/权重/依赖/新代理/费用/阅读信用，旧B/审阅不扩。浏览器关闭、预览核PID停止且终态；私有备份，未公开/complete。
>

'''
for name,addition in [('HANDOFF.md',note),('research/first-edition-remaining-20261021.md','\n> 2026-10-24续更：Hy4模型/带读/Lab149三正式页、两交互/129资源本地验收；正式333+7，360测试/两构建。下一按hunyuan-hy4-formal-v1/adoption-next.md补HY2来源与混元关键多模态，再其他家族/Datawhale/整书验收公开；Goal active，私有备份。\n\n')]:
 p=R/name;b=p.read_bytes();i=b.index(b'\n')+1;addition=addition.encode();p.write_bytes(b[:i]+addition+b[i:]);assert p.read_bytes().replace(addition,b'',1)==b
p=R/'research/implementation-log.md';b=p.read_bytes();p.write_bytes(b+('\n\n## 2026-10-24 Hy4三正式页集成\n'+note).rstrip().encode()+b'\n');assert p.read_bytes().startswith(b)
inbox=R/'research/model-source-inbox.json';s=inbox.read_bytes().decode();decoder=json.JSONDecoder();start=s.rfind('{',0,s.index('"family": "混元 Hunyuan"'));old,n=decoder.raw_decode(s[start:]);end=start+n;part=s[start:end];a=part.rfind('{',0,part.index('"name": "Hy3与Hy4"'));entry,z=decoder.raw_decode(part[a:]);b=a+z;previous_entry=copy.deepcopy(entry)
entry['state']='Hy3_Hy4_three_formal_pages_Lab148_Lab149_local_acceptance_done';entry['next']='按hunyuan-hy4-formal-v1/adoption-next.md继续HY2有界来源调查与混元关键多模态，再其余既定范围。';v=entry['Hy4'];v.update(reading='reading/hunyuan-hy4-formal-v1.md',acceptance='hunyuan-hy4-formal-acceptance-v1.json',formal_integration=True,formal_pages=['../docs/zh-cn/'+p+'.md' for p in ['models/hunyuan-hy4','papers/hunyuan-hy4','labs/index-reuse']],Lab149_completion_scope='CPU workflow and complete design plus formal page locally verified; full learning/GPU unexecuted',full_training_GPU_executed=False,last_neural_evidence='index-reuse-recovery-v1/run-summary.json',new_neural_calls_this_batch=0,new_optimizer_updates_this_batch=0,optimizer_update_scope='Previous Lab149 diagnostics18 across separate runs, longest6; formal integration0')
nl='\r\n' if '\r\n' in part else '\n'
def fmt(value,indent):
 lines=json.dumps(value,ensure_ascii=False,indent=2).splitlines();return lines[0]+''.join(nl+' '*indent+x for x in lines[1:])
part=part[:a]+fmt(entry,6)+part[b:]
for key,value in [('state','Large_Dense_A13B_TurboS_T1_Hy3_Hy4_formal_done_remaining_language_multimodal'),('next','继续HY2有界原文调查、混元关键多模态、其他家族、Datawhale真实阅读与整书验收公开。'),('last_checked','2026-10-24'),('reading_records',old['reading_records']+['reading/hunyuan-hy4-formal-v1.md'])]:
 k=part.rindex('"'+key+'":');vstart=part.index(':',k)+1
 while part[vstart].isspace():vstart+=1
 _,vend=decoder.raw_decode(part[vstart:]);part=part[:vstart]+fmt(value,4)+part[vstart+vend:]
updated=s[:start]+part+s[end:];new=json.loads(updated);prev=json.loads(s);family=next(x for x in new['families'] if x['family']=='混元 Hunyuan');assert [x for x in family['entries'] if x['name']!='Hy3与Hy4']==[x for x in old['entries'] if x['name']!='Hy3与Hy4'];assert [x for x in new['families'] if x['family']!='混元 Hunyuan']==[x for x in prev['families'] if x['family']!='混元 Hunyuan'];assert {k:v for k,v in entry.items() if k not in ['state','next','Hy4']}=={k:v for k,v in previous_entry.items() if k not in ['state','next','Hy4']};assert updated[:start]==s[:start] and updated[start+len(part):]==s[end:];inbox.write_bytes(updated.encode())
put(D/'maintenance-preservation.json',{'passed':True,'first_LF_insertions_only':True,'log_append_only':True,'other_families_and_entries_unchanged':True,'Hy3_existing_formal_fields_preserved':True,'outside_Hunyuan_raw_bytes_unchanged':True,'files':[{'before':rec(D/'before'/p),'after':rec(R/p)} for p in maintenance]})
print({'passed':True,'formal_content':333,'source_lock':len(sources),'tests':360,'assets':129,'goal':'active'})
