from pathlib import Path
import json,hashlib,subprocess,copy
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def put(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']
for name in ['tests-v1','build-v1','content-v2','catalog-v1','preservation-v1','http-v1','archive-v1']:
 assert read(D/(name+'.status.json'))['exit_code']==0,name
checks={name:read(D/(name+'.json')) for name in ['content-check-v1','preservation-check','http-check-v1','pw-controls-v2','pw-dense-visual-v1','pw-a13b-visual-v1','pw-paper-visual-v1','pw-lab-visual-v1','pw-links-v1','pw-copy-v1','pw-reading-v1','pw-search-v1','pw-download-v1','pw-keyboard-real-v1','pw-final-v1','archive-check','preview-shutdown']}
for name,x in checks.items():assert x['passed'],name
assert "Browser 'hunyuandenseformal' closed" in (D/'pw-close.log').read_text(encoding='utf8')
assert 'exit_code' in read(D/'preview-status.json')
assert '# tests 343' in (D/'tests-v1.log').read_text(encoding='utf8') and '# fail 0' in (D/'tests-v1.log').read_text(encoding='utf8')
audit=checks['pw-final-v1']['audit'];assert not audit['errors'] and not audit['console'],audit
assert all(x['failure']['errorText']=='net::ERR_ABORTED' and x['url'].endswith('/mode-boundaries-v2.zip') for x in audit['failedRequests']),audit
content=checks['content-check-v1'];assert content['content']==323 and content['strict_display_formulas']==8
controls=checks['pw-controls-v2'];assert controls['protocol_states']==348 and controls['geometry_states']==72
visual=[checks['pw-'+name+'-visual-v1'] for name in ['dense','a13b','paper','lab']];assert sum(len(x['layouts']) for x in visual)==32 and sum(len(x['answers']) for x in visual)==24
reading=checks['pw-reading-v1'];assert len(reading['rows'])==4 and sum(len(x['layouts']) for x in reading['rows'])==8
assert len(checks['pw-links-v1']['checks'])==12 and len(checks['pw-copy-v1']['copies'])==5
search=checks['pw-search-v1'];assert len(search['queries'])==5 and all(x['rank']>0 for x in search['queries'])
sourcefiles=[R/x['path'] for x in content['new_pages']]+[R/x['path'] for x in read(D/'backlink-insertions.json')]+[R/x for x in ['docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/components/HeadGeometryLab.vue','docs/.vitepress/theme/components/ModeBoundaryLab.vue','docs/.vitepress/theme/utils/mode-boundaries.mjs','tests/mode-boundaries.test.mjs']]+[R/x['path'] for x in read(D/'published-assets.json')]
assert len(sourcefiles)==90 and len(set(sourcefiles))==90
for row in content['new_pages']+read(D/'published-assets.json'):assert rec(R/row['path'])['sha256']==row['sha256']
put(D/'final-source-lock.json',[rec(p) for p in sourcefiles]);put(D/'cache-file-index.json',[])
put(R/'research/manifests/hunyuan-dense-a13b-formal-v1.json',{'date':'2026-10-24','parent_commit':parent,'fixed_prior_manifests':[rec(R/'research/manifests'/n) for n in ['hunyuan-dense-a13b-intake-v1.json','hunyuan-dense-a13b-code-v1.json','mode-boundaries-lab-v1.json']],'formal_files':[rec(p) for p in sourcefiles],'preservation':rec(D/'preservation-check.json'),'new_upstream_sources':[],'new_reading_credit':0,'license':'Original teaching text/widgets and unchanged original Lab146 v2 package; no upstream weights/code/figures redistributed'})
archive=checks['archive-check'];ranks=[q['rank'] for q in search['queries']];http=checks['http-check-v1']
report=f'''# Dense、A13B与Lab146四正式页集成

2026-10-24，父{parent}，Goal active。两模型专题、A13B带读、Lab146正式实验页及两个原创交互本地验收。正式323内容+7导航（180课程、38模型、47带读、57实验、1资源），不是整书完成或公开。

## 内容范围

四页各8节6答案，共8展示公式严格KaTeX通过。Dense分开0124首发与当前身份、七月四尺寸、显式头维、位置规则、模板控制、词表与发布表；A13B分开64选8、总/激活参数、三段预训练、四段后训练、模式、表格分母与未知吞吐条件。带读保留两个报告日期/版本、10差异块的原阅读口径、11/14与原12/14冲突、缺值分母及未知聚合权重。没有新增原文通读或Datawhale阅读信用。

Lab146页面含完整8子节CPU至8GPU设计，单设备CLI已实现，DDP/专家并行/GRPO为完整扩展设计。采用v2初值去重数据及原有短检查，保留12请求0正确0解析；本次没有重新运行模型、训练、GPU或生成API。真正实验数据与当前交互受控夹具分开，完整1000步/三seed未执行。

## 交互及独立参照

HeadGeometryLab把隐藏宽度、Q投影宽、Q/KV头维与逐层缓存分开。六形状×三长度×两批量×两精度共72状态，Python逐层/头求和、JS与真实DOM相符。公开五形状与14份固定配置中的相应行另作身份核对。0.5B/1.8B/4B/7B在统一256K/BF16/单序列条件为24/16/36/32GiB，纯公式外推不声称加载器支持。

ModeBoundaryLab明确输入引用、程序可信预填、新输出三个边界。两模式/两预填/七种受控输出，348个逐词元前缀与既有Python codec及真实DOM对照；另10个Unicode/BOM/末尾换行/坏UTF8/非法ID等边界由单元测试核对。TextDecoder保留BOM，整数匹配要求真正文本末尾，避免与Python语义差异。用户题面999始终普通字节；闭合错误答案和缺EOS分别保留在分母中。不是神经生成或安全评测成绩。

## 实际网站检查

343测试、一构建通过；32明暗/320、390、768、1365布局与8大字号视口无页面横向溢出。24折叠答案和8公式正常，键盘范围控制与重置通过。五搜索查询均命中，实际名次{ranks}；进入指定位置边界章节。12互链实际点击、5代码块实际复制及剪贴板核对；四篇收藏、阅读库、刷新位置恢复和键盘回顶通过。

74资源逐一HTTP同字节；{http['new_page_link_checks']}链接、{http['unique_HTTP_paths']}唯一路径和锚点通过。真实下载336664字节、68成员ZIP与原包及站点资产同字节。保留{archive['PNG_retained']}张PNG，实际查看{archive['PNG_actually_viewed']}张，范围详visual-review.json，不把全部截图生成当人工看过。浏览器页面错误/console错误警告为0，下载导航中止单独归类；原始事件不删除。

## 失败、恢复及保留

集成脚本第一次误假定ZIP有顶层目录，实际成员在根，只创建空资源目录后即失败。改按manifest精确成员名读取，并将说明改为解压到新建目录；原包未变。第二次在主线互链插入处遇到未编号练习标题；四页/资源、组件注册和四个旧页插入已完成，恢复脚本仅补两篇主线，移除新增段可精确还原六旧页。公式检查最初误用七份候选稿10式总数，四正式页实际各2式共8；只改检查统计，没有改正文去凑数。原脚本/日志保留。

批量合成DOM事件检查后，首次Home出现原生值0而响应式标签仍4的一次未同步，超时日志和快照保留。后续原生End/Home/ArrowRight更新正常；重新执行全部状态比较后刷新页面再检查键盘，通过。独立三种夹具的原生键盘选择、Home/End和逐次重置也通过。原因未完全隔离，不据此声称修改了产品；产品源码未变，细节见browser-harness-recovery.json。

1698旧缓存、Lab145的72文件、Lab146的99文件和六份候选锁全部核SHA保持；上批84正式源中76不变，8个预定文件留原字节快照。新90正式源锁覆盖四页、六互链页、注册/目录/两组件/计算/测试及74资源。无新依赖/权重/代理/费用。浏览器关闭，预览核PID与命令后停止、端口4207释放且终态已读；旧受阻目录不碰。

## 接续

继续已批准的混元后续语言路线与多模态分支，然后其他家族、Datawhale实际阅读、整书审校与公开验收。Large、Dense、A13B这些局部正式页完成不等于混元全家族完成。持续私有commit/push，完整首版验收前不公开仓库或Pages，Goal保持active。
'''
rp=R/'research/reading/hunyuan-dense-a13b-formal-v1.md';assert not rp.exists();rp.write_text(report,encoding='utf8',newline='\n')
accept={'date':'2026-10-24','parent_commit':parent,'goal':'active','passed_bounded_acceptance':True,'formal_content':323,'navigation':7,'counts':content['counts'],'new_pages':content['new_pages'],'new_widgets':2,'display_formulas':8,'full_design_sections':8,'tests':343,'builds':1,'DOM_protocol_states':348,'DOM_geometry_states':72,'extra_parser_boundaries':10,'viewport_layouts':32,'large_font_layouts':8,'answers_toggled':24,'search_ranks':ranks,'clicked_links':12,'copied_blocks':5,'reading_restorations':[{'id':x['id'],'before':x['before']['scrollY'],'after':x['restored']} for x in reading['rows']],'assets':74,'HTTP_links':http['new_page_link_checks'],'HTTP_paths':http['unique_HTTP_paths'],'package_members':68,'package_bytes':336664,'PNG_retained':archive['PNG_retained'],'PNG_actually_viewed':archive['PNG_actually_viewed'],'old_cache_files_unchanged':1698,'Lab145_files_unchanged':72,'Lab146_files_unchanged':99,'new_neural_forward_training_GPU_calls':0,'new_dependencies':0,'new_agents':0,'new_upstream_downloads':0,'new_reading_credit':0,'fees':0,'browser_closed':True,'preview_stopped_and_terminal':True,'whole_book_complete':False,'family_complete':False,'public_release':False,'evidence':{n:rec(D/(n+'.json')) for n in checks}}
put(R/'research/hunyuan-dense-a13b-formal-acceptance-v1.json',accept)
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
note=f'''
> **最新续作定位（Dense/A13B/Lab146四正式页本批完成）**：2026-10-24，Goal active，父7fd3a6b4。models/hunyuan-dense、models/hunyuan-a13b、papers/hunyuan-a13b、labs/mode-boundaries，两交互/74资源本地验收；正式323内容+7导航（180课程/38模型/47带读/57实验/1资源）。详reading/hunyuan-dense-a13b-formal-v1.md及hunyuan-dense-a13b-formal-acceptance-v1.json。
>
> **验证**：343测试/一构建、348解析+72形状DOM状态、10额外协议边界、32明暗布局/8大字号、24答案/8公式、五搜索{ranks}/12互链/5复制/四篇收藏与刷新恢复；{http['new_page_link_checks']}链接/{http['unique_HTTP_paths']}路径，68成员336664B下载同原包。{archive['PNG_retained']}PNG实看{archive['PNG_actually_viewed']}；旧ZIP根目录、未编号标题和候选公式计数断言失败及修正留存。
>
> **接续与边界**：继续混元其余既定语言/多模态、其他家族/Datawhale/整书验收公开，混元家族未完成。1698旧缓存/72Lab145/99Lab146/六候选锁保持，新90正式源锁。0新模型/训练/GPU/API/上游下载/依赖/代理/费用/新增通读；原v2短训练0/12不改。旧B/旧审阅不扩，浏览器关闭、预览核PID停止并终态，持续私有备份，未公开/Pages/complete。
>

'''
for name,addition in [('HANDOFF.md',note),('research/first-edition-remaining-20261021.md','\n> 2026-10-24续更：Dense/A13B/带读/Lab146四正式页与两交互/74资源本地验收；正式323+7、343测试/一构建。下一混元其余语言/多模态及原家族/Datawhale/整书范围不缩，详reading/hunyuan-dense-a13b-formal-v1.md；Goal active、持续私有备份、未公开。\n\n')]:
 p=R/name;b=p.read_bytes();i=b.index(b'\n')+1;a=addition.encode();p.write_bytes(b[:i]+a+b[i:]);assert p.read_bytes().replace(a,b'',1)==b
p=R/'research/implementation-log.md';b=p.read_bytes();p.write_bytes(b+('\n\n## 2026-10-24 Dense/A13B四页正式集成\n'+note).encode());assert p.read_bytes().startswith(b)
inbox=R/'research/model-source-inbox.json';s=inbox.read_bytes().decode();decoder=json.JSONDecoder();start=s.rfind('{',0,s.index('"family": "混元 Hunyuan"'));old,n=decoder.raw_decode(s[start:]);end=start+n;part=s[start:end];a=part.rfind('{',0,part.index('"name": "A13B与小型Dense"'));entry,z=decoder.raw_decode(part[a:]);b=a+z;entry=copy.deepcopy(entry);entry.update(state='Dense_A13B_four_formal_pages_Lab146_v2_local_acceptance_done_family_incomplete',next='继续混元其余既定语言路线和多模态分支。',reading='reading/hunyuan-dense-a13b-formal-v1.md',acceptance='hunyuan-dense-a13b-formal-acceptance-v1.json',formal_integration=True,formal_pages=['../docs/zh-cn/'+p+'.md' for p in ['models/hunyuan-dense','models/hunyuan-a13b','papers/hunyuan-a13b','labs/mode-boundaries']],full_training_GPU_executed=False)
nl='\r\n' if '\r\n' in part else '\n'
def fmt(v,indent):
 lines=json.dumps(v,ensure_ascii=False,indent=2).splitlines();return lines[0]+''.join(nl+' '*indent+x for x in lines[1:])
part=part[:a]+fmt(entry,6)+part[b:]
for key,value in [('state','Large_Dense_A13B_formal_done_remaining_family_language_multimodal'),('next','继续混元其余既定语言/多模态、其他家族、Datawhale实际阅读与整书验收公开。'),('last_checked','2026-10-24'),('reading_records',old['reading_records']+['reading/hunyuan-dense-a13b-formal-v1.md'])]:
 k=part.rindex('"'+key+'":');vstart=part.index(':',k)+1
 while part[vstart].isspace():vstart+=1
 _,vend=decoder.raw_decode(part[vstart:]);part=part[:vstart]+fmt(value,4)+part[vstart+vend:]
updated=s[:start]+part+s[end:];new=json.loads(updated);previous=json.loads(s);nf=next(x for x in new['families'] if x['family']=='混元 Hunyuan');assert nf['entries'][0]==old['entries'][0] and nf['entries'][2:]==old['entries'][2:];assert [x for x in new['families'] if x['family']!='混元 Hunyuan']==[x for x in previous['families'] if x['family']!='混元 Hunyuan'];assert updated[:start]==s[:start] and updated[start+len(part):]==s[end:];inbox.write_bytes(updated.encode())
put(D/'maintenance-preservation.json',{'passed':True,'first_LF_insertions_only':True,'log_append_only':True,'other_families_and_Large_entry_unchanged':True,'inbox_outside_Hunyuan_raw_bytes_unchanged':True,'files':[{'before':rec(D/'before'/p),'after':rec(R/p)} for p in maintenance]})
print({'passed':True,'formal_content':323,'navigation':7,'source_lock':90,'goal':'active'})
