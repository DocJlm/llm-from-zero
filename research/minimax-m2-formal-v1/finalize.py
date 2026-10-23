from pathlib import Path
import hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='6bed9942887f74d76d64c57a5f4130c624aea837'
content=read(D/'content-check-v2.json');assets=read(D/'published-assets.json');asset_check=read(D/'asset-check.json');visual=read(D/'visual-review.json');browser=read(D/'browser-final.json');download=read(D/'download-check.json');http=read(D/'http-check-v2.json');interactions=read(D/'browser-interactions.json');search=read(D/'browser-search.json');reading=read(D/'browser-reading.json')
assert content['passed'] and content['content']==303 and content['navigation']==7 and content['strict_display_formulas']==4 and content['full_design_nested_sections']==8
assert read(D/'tests-v1.status.json')['exit_code']==0 and '# tests 304' in (D/'tests-v1.log').read_text(encoding='utf8') and '# fail 0' in (D/'tests-v1.log').read_text(encoding='utf8')
assert read(D/'build-v1.status.json')['exit_code']==1 and read(D/'build-v2.status.json')['exit_code']==0 and '332.87s' in (D/'build-v2.log').read_text(encoding='utf8')
assert browser['passed'] and browser['article_kinds']==['lab','model','paper'] and not browser['errors'] and not browser['console'] and not browser['unexpected_failed_requests']
for key in ['interaction_passed','mobile_passed','code_passed','reading_passed','search_passed','download_passed']:assert browser[key]
assert len(interactions['states'])==19 and sum(len(x['actual']) for x in interactions['states'])==105 and [x['rank'] for x in search['queries']]==[1,1,1,1]
assert reading['before']['scrollY']==reading['restored']==4000 and reading['computed']=='22px'
for label in ['browser-lab-article','browser-model-article','browser-paper-article']:
 p=read(D/(label+'.json'));assert p['passed'] and p['answers_open']==6 and len(p['sections'])==8
for label in ['browser-table-views','browser-stable-details','browser-visual-final']:assert read(D/(label+'.json'))['passed']
assert asset_check['passed'] and asset_check['assets']==29 and asset_check['checksums']==28
assert http['passed'] and http['new_page_link_checks']==943 and http['unique_HTTP_paths']==339
assert visual['generated']==54 and visual['actually_viewed']==40 and sum(x['actually_viewed'] for x in visual['files'])==40
for x in visual['files']+assets+content['new_pages']:assert sha(R/x['path'])==x['sha256']
assert download['passed'] and len(download['five_reader_commands'])==5 and all(x['exit_code']==0 for x in download['five_reader_commands']) and download['outside_temp_removed'] and not Path(download['outside_path']).exists()
assert download['new_model_counts']=={'root_forward_attempts':1074,'root_forward_completed':1074,'backward_calls':122,'optimizer_steps':72}
assert download['sha256']=='323af1633394f328fdda93a98c219affe89683e7cc54cc50ff653e9bd5d1e6ec' and download['members']==27 and download['bytes']==85373
assert "Browser 'minimaxm2formal' closed" in (D/'browser-close.log').read_text(encoding='utf8') and read(D/'preview-shutdown.json')['intentional_shutdown']
for x in read(D/'lab138-before.json'):assert sha(R/x['path'])==x['sha256']
caches=[]
for batch in ['minimax01-primary-v1','minimax-m1-primary-v1','minimax-m2-primary-v1','minimax-m2-code-v1']:
 rows=read(R/'research'/batch/'cache-file-index.json')
 for x in rows:assert sha(R/x['path'])==x['sha256']
 caches.append({'batch':batch,'files_unchanged':len(rows)})
assert sum(x['files_unchanged'] for x in caches)==575
paths=['docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/components/WindowFifoLab.vue','docs/.vitepress/theme/components/SharedPrefixLab.vue','docs/.vitepress/theme/utils/forge.mjs','tests/forge.test.mjs']+[x['path'] for x in content['new_pages']]+['docs/zh-cn/'+p for p in ['models/index.md','papers/index.md','labs/index.md','models/minimax-m1.md','papers/minimax-m1-cispo.md','labs/cispo-weights.md']]+[x['path'] for x in assets]
lock=[{'path':p,'bytes':(R/p).stat().st_size,'sha256':sha(R/p)} for p in paths]
accept={'date':'2026-10-23','parent_commit':parent,'goal_status':'active','previous_goal_turn':'progress','scope':'Three M2/Forge/Lab138 formal pages,two original accessible widgets,public-directory downloads andlocal VitePress browser acceptance;repository remains private.','formal_content':303,'navigation':7,'counts':content['counts'],'new_pages':content['new_pages'],'sections_each':8,'answers_each':6,'strict_display_formulas':4,'complete_training_design_in_lab_body':True,'nested_design_sections':8,'source_checked_scope':'Previously read fixedM2 report/code/guides/media;no new external-reading/current-family credit thisbatch.','tests':{'passed':304,'failed':0,'new_interaction_tests':4,'independent_finite_schedule_reference_cases':1215,'window_display_combinations':704,'exact_prefix_reference_cases':16,'same_loss_different_gradient_checked':True},'builds':[{'label':'v1','exit':1,'reason':'JSONL static-link extension treated as page;originalfailure retained'},{'label':'v2','exit':0,'seconds':332.87,'existing_large_chunk_warning_retained':True}],'corrections':['web .jsonl.txt names only,raw bytes andZIP names unchanged','percent strong text avoids genericspan splitting;no arithmeticchange'],'browser':{'state_checks':19,'numeric_checks':105,'answers_opened':18,'formulas_rendered':4,'widths':[320,390,1365],'keyboard_controls_and_table_and_code_scroll':True,'real_clipboard_copy':True,'three_way_crosslinks':True,'search_queries':4,'search_ranks':[1,1,1,1],'section_anchor_landing':search['landing'],'font_max_px':22,'bookmark_restored_Y':4000,'favorite_saved':True,'page_errors':0,'console_errors_warnings':0,'only_expected_download_handoff_request_abort':True},'visuals':{'generated_PNGs':54,'actually_viewed':40,'not_credited_as_viewed':14,'initial_fixed_header_and_transition_captures_retained':True,'stable_replacement_views_checked':True},'HTTP':{'assets':29,'checksum_entries':28,'page_link_checks':943,'unique_paths':339},'download':{k:download[k] for k in ['bytes','sha256','members','all_member_SHA_match_original_lab','data_exact_bytes_equal','outside_temp_removed','new_model_counts']},'download_five_commands_exit0':True,'new_arithmetic_budget_export_data_checks_each':1,'new_completed_model_forwards':1074,'new_backwards':122,'new_diagnostic_optimizer_calls':72,'diagnostic_optimizer_scope':'9method/seed branches×(5originalsteps+3replayedsteps);longestcontinuous5steps;not72fulltrainingruns','full_SFT_RL_runs':0,'real_model_generated_responses':0,'full_M2_FP8_MTP_backend':False,'GPU_DDP_runs':0,'cloud_fees':0,'new_dependencies':0,'new_agents':0,'new_external_full_read_credit':0,'new_Datawhale_credit':0,'old_Lab138_files_unchanged':31,'old_cache_files_unchanged':575,'all_started_commands_terminal':True,'browser_closed':True,'preview_port4201_closed':True,'preview_exit1_was_intentional_shutdown':True,'public_release':False,'full_edition_acceptance':False,'next':['Read independent MiniMaxM2.1/M2.5/M2.7 andlater release material withfixedversions,code,media anddistinct evaluationconditions','All remaining MiniMax/multimodal/otherfamilies/Datawhale textNotebookcodeexercise reading andbookwideacceptance','Only aftercompletefirsteditionacceptance:public repository andGitHubPages withonlineverification']}
record='''# MiniMax‑M2 / Forge / Lab138：正式集成

2026-10-23，父6bed9942；上一Goal回合有实质进展，本批保持active。完成三页的本地有界验收，仍不等于整书或公开站点完成。

## 本批内容

docs/zh-cn/models/minimax-m2.md、papers/minimax-m2-forge.md、labs/prefix-requests.md三页各8节6答案，主线/模型/带读/实验与M1前置页互链。论文3显示式、实验1显示式；完整8节CPU至8GPU实验设计保留在实验正文。正式303内容+7导航（180课程/30模型/43带读/49实验/1资源）。原Lab13831文件未改。

WindowFifoLab用8个长短任务、窗口、虚拟时长和取样步，显示最老未消费锚、首四条域比例与消费顺序，不把虚拟时间称实测；SharedPrefixLab区分共享计算/删除重复loss/错误兄弟可见，保留每个样本的系数，θ0可呈现同loss异梯度。浏览器19状态/105值与独立参考一致，键盘/重置也核对。

本批采用前面固定报告、源码、指南、媒体的实际阅读，不新增原文通读或Datawhale信用，不把sourceChecked日期说成整个家族最新版已调查。所有未公开/未验证的MTP后端、完整权重、作者训练配方、评测分母和历史版本边界仍保留。

## 代码、构建与浏览器

304测试通过；新4测试对照1215个Python调度、16个精确Fraction前缀结果，另704显示组合及非法参数/同值异梯度。首构建因VitePress把现有JSONL静态链接当页面而失败，保留build-v1.log。两下载URL改.jsonl.txt而字节/ZIP不变，百分比避开通用span样式拆行；第二次构建332.87秒成功，既有大分块告警保留，没有算法改动。

三页18答案/4公式实际展开渲染，互链实际点通，代码两块真实复制与320/390/1365局部键盘滚动通过。表格键盘和两端、长公式两端核查，无页面横向溢出。4搜索查询均首位，prefix-loss节落点约123.90625px；22px字号/恢复默认、收藏、4000px书签重载恢复与键盘回顶通过。浏览器无pageerror/console警告/异常请求；唯一ERR_ABORTED是成功ZIP下载交接。

保存54张PNG，实际查看40张，14张仅留档不算已看。初始组件整图固定导航覆盖顶部，补正常视口final图；table-390-left捕到侧栏过渡，保留并补动画稳定图。逐文件阅读状态与观察见../minimax-m2-formal-v1/visual-review.json，不把生成图片当已审阅。

## 下载与实际复跑

29资产字节/SHA、28清单项、27ZIP成员核对；943处站内链接/锚点、339唯一路径HTTP200。ZIP85373B，SHA323af1633394f328fdda93a98c219affe89683e7cc54cc50ff653e9bd5d1e6ec。原31Lab138与575旧缓存SHA不变。

从真实网页点下载，外部中文空格目录解包并运行README五命令，全部退出0，数据逐字节相同，算术/预算/数据/模型数值、计数、恢复SHA同v3。新增各1次算术/预算/导出/数据检查，1074模型前向/122反向/72诊断优化器调用；72为九分支五原步加三重放，最长连续5步，非72完整训练run。主机路径/清理重试独立保存，不用于数值比较；外部temp清。

0在线策略回答/完整SFT-RL/GPU/DDP/完整M2权重或FP8/MTP后端/实测加速/费用/新依赖/代理。完整128世界计时和在线训练/DDP仍属设计。详../minimax-m2-formal-acceptance-v1.json和verification-history.md。

## 接续点

继续MiniMax‑M2.1、M2.5、M2.7及之后独立发布物/实际采用源码与媒体，不能用系列报告代替每个版本审阅；再全部其余MiniMax/多模态、其他家族、Datawhale正文Notebook代码练习和整书完整验收公开。此前B音频用户完整试听确认沿用。

所有命令终态；独立浏览器已关，核PID命令后关闭自己的4201预览，执行会话退出1是主动收尾。首LF、12558B历史尾、日志前缀与非MiniMax对象保护。持续私有commit/push，不提前公开仓库/启Pages/标complete。
'''
writes={D/'final-source-lock.json':pack(lock),R/'research/minimax-m2-formal-acceptance-v1.json':pack(accept),R/'research/reading/minimax-m2-formal-v1.md':record.encode(),R/'research/manifests/minimax-m2-formal-v1.json':pack({'date':'2026-10-23','parent_commit':parent,'new_external_sources':[],'source_reading_basis':['reading/minimax-m2-primary-v1.md','reading/minimax-m2-code-v1.md','reading/prefix-lab-v1.md'],'source_versions':{'GitHub':'2e575efec12773cdc5d811341089512452bfb468','HF':'757303d492a50514c312788b5247a4f696a4c6a3','paper':'2605.26494v2'},'final_source_lock':'../minimax-m2-formal-v1/final-source-lock.json','published_assets':'../minimax-m2-formal-v1/published-assets.json','visuals':'../minimax-m2-formal-v1/visual-review.json','old_cache_verification':caches,'upstream_snapshots_not_staged':True})}
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
note='''

> **最新续作定位（M2/Forge正式集成）**：2026-10-23，Goal active，父6bed9942。模型/M2系列带读/Lab138三正式页、两交互、29下载资产及本批本地验收完成；正式303内容+7导航（180课程/30模型/43带读/49实验/1资源）。各8节6答案、4公式，实验正文有完整8节CPU至8GPU设计。详research/reading/minimax-m2-formal-v1.md与minimax-m2-formal-acceptance-v1.json。
>
> **验收**：304测试；1215独立调度/16精确前缀参考/704显示组合。v1因JSONL死链类型失败；网页名改.jsonl.txt保持字节/ZIP并修百分比span，v2构建332.87秒成功。浏览器19状态105数值、18答案/4公式、4搜索首位/节锚点、互链/复制/键盘、22px/收藏/4000px书签、320/390/1365通过。54PNG生成，40实际查看/14不计已看；初始固定导航/侧栏过渡图保留，稳定图补核。943链接/339唯一路径及28校验项通过。
>
> **最终下载复跑**：85373B/27成员ZIP，SHA323af1633394f328fdda93a98c219affe89683e7cc54cc50ff653e9bd5d1e6ec。真实网页下载、外部中文空格五命令退出0，数值/数据/恢复SHA同v3；新增1074前向122反向72诊断优化器调用（最长5步，非72训练run），算术/预算/导出/数据检查各1。原31实验文件与575缓存未改。无完整权重/FP8/MTP后端/在线回答/完整训练/GPU/DDP/实测加速/费用/依赖/代理。
>
> **直接下一步**：MiniMax‑M2.1/2.5/2.7及之后独立发布物、采用源码/媒体和版本评测边界；系列报告不替代独立审阅。其余MiniMax/多模态/其他家族/Datawhale与整书全量验收公开继续。本批无新原文/Datawhale/整个家族最新调查信用，B音频沿用户确认。
>
> **收尾**：所有命令终态，浏览器与4201预览已关，下载temp已清；preview会话退出1为主动关闭。首LF/12558B尾/日志前缀/其他家族保护，持续私有commit/push，不提前公开/启Pages/标complete。
>
'''
p=R/'HANDOFF.md';old=p.read_bytes();i=old.index(b'\n')+1;writes[p]=old[:i]+note.replace('\n','\r\n').encode()+old[i:]
assert hashlib.sha256(writes[p][-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
log='''

## 2026-10-23 MiniMax‑M2 / Forge / Lab138正式集成

父6bed9942。三正式页各8节6答案、两交互、4公式与实验正文完整8节设计，29下载资产，互链/目录接通；正式303+7。304测试（新1215独立调度/16精确前缀/704显示组合等）；v1因现有JSONL链接类型失败，保持字节改网页.txt名并修百分比span；v2构建332.87秒成功，大分块告警保留。

浏览器19状态105值、18答案4式、4搜索首位/节锚点、三互链、真实复制/键盘局部滚动、320/390/1365、22px/收藏/4000书签恢复通过。54PNG中40实际查看，14仅留档；初始固定导航/侧栏过渡图保留，稳定图补核。943链接/339唯一路径、29资产28校验项；27成员85373B包SHA323af1633394f328fdda93a98c219affe89683e7cc54cc50ff653e9bd5d1e6ec实际网页下载后外部五命令通过，结果同v3。新增1074前向122反向72诊断调用（最长5步非72run），算术/预算/导出/数据检查各1；原31Lab138/575缓存未改。0完整训练/在线回答/GPU/DDP/权重/实测加速/费用/依赖/代理/新上游或Datawhale信用。

下一MiniMax后续独立版本/采用源码/媒体，再所有其余家族/多模态/Datawhale/完整首版公开。浏览器/预览关、temp清、全部命令终态，preview退出1为主动关闭；B音频确认沿用，历史保护，Goal active持续私有备份。详reading/minimax-m2-formal-v1.md与minimax-m2-formal-acceptance-v1.json。
'''
p=R/'research/implementation-log.md';writes[p]=p.read_bytes()+log.replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';old=p.read_bytes();i=old.index(b'\n')+1;note='\r\n> 2026-10-23续更：M2/Forge/Lab138三正式页、两交互、29资产与本批浏览器/下载验收完成，正式303+7；完整设计在实验正文。下一M2.1/2.5/2.7及之后独立发布物/源码/媒体，系列报告不替代独立审阅。所有其他家族/多模态/Datawhale/整书最终验收公开不变。详reading/minimax-m2-formal-v1.md。\r\n';writes[p]=old[:i]+note.encode()+old[i:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';a=s.rfind('{',0,s.index('"family": "MiniMax"'));o,n=json.JSONDecoder().raw_decode(s[a:]);b=a+n;e=next(x for x in o['entries'] if x['name']=='MiniMax-M2')
e['state']='M2_Forge_Lab138_formal_local_acceptance_done_full_edition_public_pending';e['research']['portable_lab_reading']='reading/prefix-lab-v1.md';e['research']['reading']='reading/minimax-m2-formal-v1.md';e['research']['acceptance']='minimax-m2-formal-acceptance-v1.json';e['research']['formal_pages']=['docs/zh-cn/models/minimax-m2.md','docs/zh-cn/papers/minimax-m2-forge.md','docs/zh-cn/labs/prefix-requests.md'];e['pending']='Later independent releases(M2.1/M2.5/M2.7 andbeyond),multimodal/remainingfamily/bookwideacceptance andpublicrelease;GPU/completeonline/timing remain design'
o['state']='MiniMax01_M1_M2_formal_local_done_later_versions_multimodal_family_pending';o['next']='继续M2.1/M2.5/M2.7及之后独立发布物、实际采用源码与媒体，不把系列报告当各版本独立完成；其余MiniMax、多模态、其他家族、Datawhale及整书完整验收公开继续。';o['reading_records'].append('reading/minimax-m2-formal-v1.md');o['last_checked']='2026-10-23'
lines=json.dumps(o,ensure_ascii=False,indent=2).splitlines();rep=lines[0]+''.join(nl+'    '+line for line in lines[1:]);new=s[:a]+rep+s[b:];assert new[:a]==s[:a] and new[a+len(rep):]==s[b:];json.loads(new);writes[p]=new.encode()
writes[D/'maintenance-preservation.json']=pack({'HANDOFF_first_lf_insertion':True,'HANDOFF_tail_bytes':12558,'HANDOFF_tail_sha256':hashlib.sha256(writes[R/'HANDOFF.md'][-12558:]).hexdigest(),'implementation_log_prefix_preserved':writes[R/'research/implementation-log.md'].startswith((D/'before/research/implementation-log.md').read_bytes()),'non_MiniMax_prefix_suffix_preserved':True,'old_cache_files_unchanged':575,'original_Lab138_files_unchanged':31})
for p,data in writes.items():assert not p.exists() or p in [R/'HANDOFF.md',R/'research/implementation-log.md',R/'research/first-edition-remaining-20261021.md',R/'research/model-source-inbox.json'];p.write_bytes(data)
print(json.dumps({'passed':True,'formal_content':303,'navigation':7,'locked_source_files':len(lock),'assets':29,'actual_visuals':40,'goal':'active'}))
