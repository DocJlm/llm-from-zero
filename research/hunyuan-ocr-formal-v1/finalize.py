from pathlib import Path
import json,hashlib,subprocess,copy
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def put(p,v):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']
for name in ['reference-v1','interaction-unit-v1','full-tests-v1','build-v1','build-v2','build-v3','catalog-v1','catalog-v2','content-v2','content-v3','integrate-v1','preservation-v1']:
    assert read(D/(name+'.status.json'))['exit_code']==0,name
assert read(D/'content-v1.status.json')['exit_code']==1
assert '# tests 369' in (D/'full-tests-v1.log').read_text(encoding='utf8') and '# fail 0' in (D/'full-tests-v1.log').read_text(encoding='utf8')
names=['content-check-v3','preservation-check','http-check-v1','pw-interactions','pw-layout','pw-reading','pw-widgets','pw-search','pw-links-copy-download','pw-mobile-navigation','pw-edge-visual','pw-edge-visual-v3','pw-mask-layout','pw-final-before-mask-fix','pw-final','archive-check','browser-archive-check','visual-review','preview-shutdown','browser-output-completion']
checks={n:read(D/(n+'.json')) for n in names}
for n,v in checks.items():assert v['passed'],n
assert "Browser 'hunyuanocrformal' closed" in (D/'pw-close.log').read_text(encoding='utf8')
assert 'exit_code' in read(D/'preview-status-v3.json')
audit=checks['pw-final']['audit'];assert not audit['errors'] and not audit['console']
assert all(x['failure']['errorText']=='net::ERR_ABORTED' and x['url'].endswith('/faithful-cells-complete-cpu-v1.zip') for x in audit['failedRequests']),audit
c=checks['content-check-v3'];assert c['content']==337 and c['strict_display_formulas']==8
interaction=checks['pw-interactions'];assert (interaction['card_cases'],interaction['draft_cases'],interaction['draft_stage_states'])==(288,36,96)
layout=checks['pw-layout'];assert (layout['layoutCount'],layout['formulaCount'],layout['quizCount'])==(32,8,24)
assert checks['pw-mask-layout']['expandedLayouts']==16 and checks['pw-mask-layout']['cellsChecked']==800
before_mask=(D/'before-mask-fix/docs/.vitepress/theme/components/OcrDraftRoundLab.vue').read_text(encoding='utf8')
assert (R/'docs/.vitepress/theme/components/OcrDraftRoundLab.vue').read_text(encoding='utf8')==before_mask.replace('</style>','.ocr-masks table{table-layout:fixed}.ocr-masks :is(th,td){min-width:0}\n</style>')
reading=checks['pw-reading'];assert (reading['restored'],reading['largeFontLayouts'])==(4,8)
links=checks['pw-links-copy-download'];assert len(links['checks'])==4 and len(links['copies'])==4
search=checks['pw-search'];assert len(search['queries'])==6 and all(x['rank']>0 for x in search['queries'])
sources=[R/x['path'] for x in c['new_pages']]+[R/x['path'] for x in read(D/'backlink-insertions.json')]+[R/x for x in ['docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/components/OcrFaithfulCellsLab.vue','docs/.vitepress/theme/components/OcrDraftRoundLab.vue','docs/.vitepress/theme/utils/ocr-faithfulness.mjs','docs/.vitepress/theme/utils/faithful-glyphs.mjs','tests/ocr-faithfulness.test.mjs']]+[R/x['path'] for x in read(D/'published-assets.json')]
assert len(sources)==102 and len(set(sources))==102
for row in c['new_pages']+read(D/'published-assets.json'):assert rec(R/row['path'])['sha256']==row['sha256'],row['path']
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes(),name
put(D/'final-source-lock.json',[rec(p) for p in sources]);put(D/'cache-file-index.json',[])
put(R/'research/manifests/hunyuan-ocr-formal-v1.json',{'date':'2026-10-24','parent_commit':parent,'fixed_prior_manifests':[rec(R/'research/manifests'/n) for n in ['hunyuan-vision-ocr-primary-v1.json','hunyuan-ocr-code-v1.json','hunyuan-ocr-integration-v1.json','faithful-cells-core-v1.json','faithful-cells-recovery-v1.json']],'formal_files':[rec(p) for p in sources],'preservation':rec(D/'preservation-check.json'),'new_upstream_model_sources':[],'new_reading_credit':0,'license':'Original prose/widgets and unchanged original Lab150 package; no upstream weights or snapshots redistributed'})
http=checks['http-check-v1'];ranks=[q['rank'] for q in search['queries']];view=checks['visual-review'];archive=checks['browser-archive-check']
report=f'''# 混元OCR四正式页、交互与Lab150下载验收

2026-10-24，父{parent}，Goal active。四页为混元文字视觉专题、HunyuanOCR1.0/1.5两篇带读、Lab150卡片实验；正式337内容+7导航（180课程、43模型、52带读、61实验、1资源）。每页8节6题，Lab另有8个完整实验设计子节，共8条展示公式。此处是本组页面的局部验收，混元全家族、Datawhale和整书公开尚未完成。

## 采用的内容和实际范围

使用既有固定版本的一手报告、采用源码和原始记录；没有重新计算上游、报告或Datawhale阅读信用。模型专题从改一个字、交换单元格、重复和遮挡出发，解释“内容出现”“位置正确”“结构合格”三个不同要求；分开HunyuanVision有限公开身份、OCR两版和本书原创小实验。1.0带读区分多任务结构与奖励，1.5带读讲忠实转写、数据工程和并行草稿。保留论文与代码IS分母差异、归一化丢小数点、原生与旧RoPE空间轴差异、未知结构和实测口径，不把发布榜单复述成本书实验。

Lab150保持data-v1/runtime-source-v2。512世界、3856张原创卡片、7712任务；目标200768、草稿82432参数。目标与草稿的6步连续和2+4完整payload精确，分别347/201保存张量；训练坏状态26/27、生成24。24请求3072词元普通/草稿逐字一致，但协议、整卡与单元格正确全0。随机0/1/7/跨请求13恢复及独立评分、实际读隔离、包外复现均来自此前真实CPU证据。本批0神经调用/求导/更新。完整1000/500步×三种子与一至八GPU为已交付设计，尚未执行，不把流程相同写成学会OCR或实测加速。

## 原创交互

卡片交互覆盖8种变动×6格×6种回答，共288组。独立Python编辑距离、位置评分和字形像素方程生成对照；实际浏览器逐组改变原生select，核答案、三个分数、六格对错及每个黑色SVG像素位置的SHA。空图没有可见文字时分母不适用，空输出不冒充空格或遮挡符；位置和重复信息不能用“出现过”替代。交互只演示READ正文，完整实验另核EOS和CELLS，正文已写明。

草稿交互6种候选×6暂停值，共36组、96个实际阶段状态。核准备、目标验证、提交裁剪；首个拒绝或确认EOS之后显示“后续不再采用”。全部匹配的额外目标选择先成为pending，未确认EOS不能结束；暂停0禁用验证/提交，块内暂停只保留前缀。独立参考与DOM一致，两个mask实际表格分别全互见与因果下三角；数值是透明规则演示，不是神经推理。重置、键盘选择/阶段/按钮和label/ID基本可访问性通过，不称全站WCAG审计。

## 页面与浏览器验收

全站369项测试通过，三次生产构建终态exit0。继承的大块资源警告保留。content-v1曾在目录进程未终态时抢读旧目录，等待原目录进程结束后v2通过，读者修订后v3通过；原失败日志保留。两次工具编排语法错误发生在工具派发前，无产品写入。初次Chrome截图文件路径与工具允许根不一致，改用工具返回原始PNG后保存，未改像素；后续工具被移除后用现有Playwright CLI命名会话接续。最后一次构建由实际发现的CSS缺陷修复触发，没有因耗时久而重复启动。

读者检查把手机逐格行/候选标签字号增大，改清遮挡措辞和二维位置标题，并纠正拒绝后候选的采用说明；旧四文件保留在before-reader-review。build-v2上32种明暗×320/390/768/请求1365（浏览器实际1366）默认布局、8种22px大字布局、24题展开及8公式渲染/局部横向滚动检查通过。四篇收藏进入“我的阅读”，非零进度/章节及滚动位置刷新保持，键盘回顶和设置焦点恢复通过。六个搜索排名{ranks}，实际进入完整设计锚点。随后实际查看展开mask的手机截图，发现通用单元格min-width100px使右侧列超出视口；原布局检查的折叠状态没有覆盖这个问题，不能据此宣布所有展开内容通过。

修复仅在草稿组件加table-layout:fixed和单元格min-width:0，原源码和失败截图保留，数值与正文未改。build-v3后，两篇含草稿页面的16种展开明暗/宽度组合、800个表格单元格边界及全部mask值通过；确认全部列处于视口/组件内，并实看修订截图。另复查320px下拒绝后后缀、暂停1词元与确认EOS三个动态画面。最终构建还完成4次四页互链、4代码块复制、手机顶栏→实验目录→Lab150、点击当前侧栏链接关闭抽屉和真实ZIP下载。各证据记录对应构建，不把早期失败图冒称最终通过图。辅助脚本一次PowerShell/Python嵌套引号语法失败发生在文件执行前，改用apply_patch，见browser-harness-notes.json。

82个资源HTTP字节和SHA一致，{http['new_page_link_checks']}条页面链接、{http['unique_HTTP_paths']}个唯一路径及所有片段检查通过，另核9个回链页面。浏览器实际下载4214926字节、4009成员ZIP，与已验收包/站点副本相同，ZIP CRC全部正确。本轮浏览器系列保存{archive['PNG_retained_browser_series']}张PNG，另有4张此前初步图；实际查看数和逐图观察见visual-review.json（本轮查看{view['viewed_browser_series']}张，其中build-v3为{view['viewed_build_v3']}张；此前初步查看4张）。生成、查看和版本分开记录，before-mask-fix复制图不重复计数。页面error和console警告/错误0；下载产生的导航中止单列。

## 保持和接续

2760旧缓存、65历史源、24候选锁、六Lab的72/99/105/137/119/4009文件和78本地张量保持。旧145正式源中138不变，7个预定主题/目录/回链修改有原字节；9回链可逆。新102文件锁覆盖正文、交互/参考工具/测试、主题/目录、回链和82资源。不提交依赖、上游快照、检查点或凭据。

本批Playwright命名会话已关闭，最终预览核PID/命令后停止、端口释放并读取实际进程终态。首次停止核查把包装进程exit1误当Windows被终止子进程的记录值；实际后者为4294967295，v2分别核对两个值和端口，失败记录保留，没有重启服务。之前被移除的Chrome工具创建的隔离页最后已到about:blank；无法通过现有工具确认关闭，单独记为未知，不谎称所有浏览器窗口均已关闭。旧预览v1已核止。无新GPU/API/权重/依赖/费用/代理/上游阅读信用；旧B试听和1503–1514独立审阅不扩用。下一按adoption-next进入关键图像生成路线，然后其余多模态/家族/Datawhale/整书验收公开。持续私有备份，Goal active。
'''
rp=R/'research/reading/hunyuan-ocr-formal-v1.md';assert not rp.exists();rp.write_text(report,encoding='utf8',newline='\n')
accept={'date':'2026-10-24','parent_commit':parent,'goal':'active','passed_bounded_acceptance':True,'formal_content':337,'navigation':7,'counts':c['counts'],'new_pages':c['new_pages'],'new_widgets':2,'display_formulas':8,'full_design_sections':8,'tests':369,'builds':3,'DOM_card_cases':288,'DOM_draft_cases':36,'DOM_draft_stages':96,'viewport_layouts':32,'large_font_layouts':8,'answers_toggled':24,'search_ranks':ranks,'clicked_links':4,'copied_blocks':4,'reading_restorations':[{'id':x['id'],'before':x['before']['scrollY'],'after':x['after']['scrollY'],'progress':x['after']['bookmark']['progress']} for x in reading['rows']],'assets':82,'HTTP_links':http['new_page_link_checks'],'HTTP_paths':http['unique_HTTP_paths'],'package_members':4009,'package_bytes':4214926,'PNG_retained_browser_series':archive['PNG_retained_browser_series'],'PNG_viewed_browser_series':view['viewed_browser_series'],'PNG_viewed_build_v3':view['viewed_build_v3'],'PNG_preliminary_retained_and_viewed':4,'old_cache_files_unchanged':2760,'Lab150_files_unchanged':4009,'local_tensors_unchanged':78,'formal_source_lock_files':102,'new_neural_forward_training_GPU_calls':0,'new_dependencies':0,'new_agents':0,'new_upstream_model_downloads':0,'new_reading_credit':0,'fees':0,'Playwright_owned_session_closed':True,'earlier_Chrome_isolated_page_last_state':'about:blank; closure unconfirmed after tool removal','preview_stopped_and_terminal':True,'whole_book_complete':False,'family_complete':False,'public_release':False,'evidence':{n:rec(D/(n+'.json')) for n in names}}
accept.update(expanded_mask_layouts=16,mask_cells_checked=800,dynamic_mobile_edge_states=3,browser_test_builds={'build-v2':'288/36/96 numeric DOM, default layouts, reading, search, early visual inspection; expanded mask layout failed visual review','build-v3':'CSS-only fix; expanded mask bounds/values, dynamic edge visual, interlinks/copy/download/mobile navigation'})
put(R/'research/hunyuan-ocr-formal-acceptance-v1.json',accept)
note=f'''
> **最新续作定位（混元OCR/Lab150四正式页完成）**：2026-10-24，Goal active，父{parent[:8]}。models/hunyuan-ocr、papers/hunyuan-ocr10/15、labs/faithful-cells，两交互/82资源本地验收；正式337内容+7导航（180课程/43模型/52带读/61实验/1资源）。详reading/hunyuan-ocr-formal-v1.md与hunyuan-ocr-formal-acceptance-v1.json。
>
> **验证与边界**：369测试/三构建；288卡片、36草稿/96阶段DOM；32明暗/8大字布局、24题/8公式，六搜索{ranks}、四篇收藏进度刷新、4复制/4互链/移动导航；{http['new_page_link_checks']}链接/{http['unique_HTTP_paths']}路径，4009成员4214926B实际下载同原包。旧24请求正确全0保留，本批0神经运行，完整学习/GPU仍设计。
>
> **直接下一与保持**：按hunyuan-ocr-formal-v1/adoption-next.md进入混元关键图像生成，再其余多模态/家族/Datawhale/整书验收公开。2760缓存/65历史/六Lab/24锁/78张量保持，新102正式源锁。0GPU/API/权重/依赖/新代理/费用/阅读信用；旧B与审阅不扩。Playwright会话关闭、预览停止且终态，旧Chrome隔离空白页关闭状态未知。私有备份，未公开/complete。
>

'''
for name,addition in [('HANDOFF.md',note),('research/first-edition-remaining-20261021.md','\n> 2026-10-24续更：混元OCR四正式页、两交互/82资源本地验收；正式337+7，369测试/三构建。下一按hunyuan-ocr-formal-v1/adoption-next.md进入关键图像生成，再其余多模态/家族/Datawhale/整书验收公开。Goal active，私有备份。\n\n')]:
    p=R/name;b=p.read_bytes();i=b.index(b'\n')+1;addition=addition.encode();p.write_bytes(b[:i]+addition+b[i:]);assert p.read_bytes().replace(addition,b'',1)==b
p=R/'research/implementation-log.md';b=p.read_bytes();p.write_bytes(b+('\n\n## 2026-10-24 混元OCR四正式页集成\n'+note).rstrip().encode()+b'\n');assert p.read_bytes().startswith(b)
inbox=R/'research/model-source-inbox.json';s=inbox.read_bytes().decode();decoder=json.JSONDecoder();start=s.rfind('{',0,s.index('"family": "混元 Hunyuan"'));old,n=decoder.raw_decode(s[start:]);end=start+n;part=s[start:end];a=part.rfind('{',0,part.index('"name": "视觉理解与OCR"'));entry,z=decoder.raw_decode(part[a:]);b=a+z
entry.update(state='four_formal_pages_two_widgets_Lab150_complete_CPU_workflow_locally_accepted',next='按hunyuan-ocr-formal-v1/adoption-next.md进入关键图像生成，再其余多模态与既定范围。',reading='reading/hunyuan-ocr-formal-v1.md',acceptance='hunyuan-ocr-formal-acceptance-v1.json',formal_integration=True,formal_pages=['../docs/zh-cn/'+p+'.md' for p in ['models/hunyuan-ocr','papers/hunyuan-ocr10','papers/hunyuan-ocr15','labs/faithful-cells']],Lab150_state='CPU_workflow_complete_with_short_diagnostics_and_formal_page; full_learning_GPU_design_only',Lab150_full_training_generation_scope='Implementation paths available; no full learning or GPU execution',new_neural_calls_this_batch=0,new_optimizer_updates_this_batch=0,new_call_accounting_scope='Existing numeric call/update fields are historical faithful-cells-recovery-v1 diagnostics; current formal integration adds zero',recovery_reading='reading/faithful-cells-recovery-v1.md',last_neural_evidence='faithful-cells-recovery-v1/execution-accounting-v1.json')
nl='\r\n' if '\r\n' in part else '\n'
def fmt(value,indent):
    lines=json.dumps(value,ensure_ascii=False,indent=2).splitlines();return lines[0]+''.join(nl+' '*indent+x for x in lines[1:])
part=part[:a]+fmt(entry,6)+part[b:]
for key,value in [('state','language_formal_scopes_and_vision_OCR_four_formal_pages_done_remaining_multimodal'),('next','按hunyuan-ocr-formal-v1/adoption-next.md继续关键图像生成、视频声音等多模态，其余家族、Datawhale真实阅读与整书验收公开。'),('last_checked','2026-10-24'),('reading_records',old['reading_records']+['reading/hunyuan-ocr-formal-v1.md'])]:
    k=part.rindex('"'+key+'":');vstart=part.index(':',k)+1
    while part[vstart].isspace():vstart+=1
    _,vend=decoder.raw_decode(part[vstart:]);part=part[:vstart]+fmt(value,4)+part[vstart+vend:]
updated=s[:start]+part+s[end:];new=json.loads(updated);prev=json.loads(s);family=next(x for x in new['families'] if x['family']=='混元 Hunyuan')
assert [x for x in family['entries'] if x['name']!='视觉理解与OCR']==[x for x in old['entries'] if x['name']!='视觉理解与OCR']
assert [x for x in new['families'] if x['family']!='混元 Hunyuan']==[x for x in prev['families'] if x['family']!='混元 Hunyuan']
assert updated[:start]==s[:start] and updated[start+len(part):]==s[end:];inbox.write_bytes(updated.encode())
put(D/'maintenance-preservation.json',{'passed':True,'first_LF_insertions_only':True,'log_append_only':True,'other_families_and_entries_unchanged':True,'outside_Hunyuan_raw_bytes_unchanged':True,'Lab150_stale_direction_only_field_corrected':True,'files':[{'before':rec(D/'before'/p),'after':rec(R/p)} for p in maintenance]})
print({'passed':True,'formal_content':337,'source_lock':len(sources),'tests':369,'assets':82,'goal':'active'})
