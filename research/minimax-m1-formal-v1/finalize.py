from pathlib import Path
import ast,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='cef1d80ace51aa3a826b9a9bcd6aa002affd46f7'
for name in ['tests-v1','build-v1','download-check']:assert read(D/(name+'.status.json'))['exit_code']==0
assert '# tests 300' in (D/'tests-v1.log').read_text(encoding='utf8') and '# fail 0' in (D/'tests-v1.log').read_text(encoding='utf8')
required=['content-check','http-check','download-check','browser-interactions','browser-mobile','browser-code','article-lab','article-model','article-paper','browser-search','browser-reading','browser-links','browser-visual-final','browser-final','process-cleanup']
reports={n:read(D/(n+'.json')) for n in required};assert all(x['passed'] for x in reports.values())
content=reports['content-check'];http=reports['http-check'];download=reports['download-check'];browser=reports['browser-final'];reading=reports['browser-reading'];ui=reports['browser-interactions']
assert not browser['errors'] and not browser['console'] and not browser['unexpected_failed_requests']
assert all(x['rank']==1 for x in reports['browser-search']['queries']) and len(reports['browser-search']['queries'])==4
assert download['outside_temp_removed'] and not Path(download['outside_path']).exists() and len(download['five_reader_commands'])==5
assert sha(R/download['download_path'])==download['sha256']
for row in content['new_pages']+read(D/'published-assets.json'):assert sha(R/row['path'])==row['sha256']
original=read(R/'research/cispo-lab-v1/lab-file-lock.json');assert len(original)==30
for row in original:assert sha(R/row['path'])==row['sha256']
caches=[]
for batch in ['minimax01-primary-v1','minimax-m1-primary-v1']:
 rows=read(R/'research'/batch/'cache-file-index.json')
 for row in rows:assert sha(R/row['path'])==row['sha256']
 caches.append({'batch':batch,'files_unchanged':len(rows)})
for p in D.glob('*.py'):ast.parse(p.read_text(encoding='utf8'))
shots=sorted((R/'output/playwright/minimax-m1-formal/v1').glob('*.png'));assert len(shots)==44
visual={'passed':True,'method':'Each of these44PNGs actually opened with view_image, not inferred from generated files. Initial screenshots retained; final normal-viewport captures wait for transitions and show code scroll endpoints.','notes':['Desktop workbench headings and full panels visible in final tall-viewport captures.','390px initial transition ghost and keyboard-scroll offset retained as capture history; final views settled.','320px dark controls/metrics wrap without horizontal document overflow; code stays in horizontally scrollable frames.','Fixed reading progress remains at viewport lower right; scrolling moves underlying content.','All3articles,4formulas across middle/anchor views,answer examples,4searches,22px text and reading library inspected.'],'files':[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p),'actually_viewed':True} for p in shots]}
paths=[x['path'] for x in content['new_pages']]+['docs/.vitepress/theme/components/CispoWeightLab.vue','docs/.vitepress/theme/components/ResponseLengthLab.vue','docs/.vitepress/theme/utils/cispo.mjs','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','tests/fixtures/minimax-m1-ui.json','tests/minimax-m1-interactions.test.mjs']
paths+=['docs/zh-cn/'+p for p in ['models/index.md','models/minimax01.md','papers/index.md','labs/index.md','course/11-reinforcement/ppo-clipping.md','course/11-reinforcement/group-relative-objectives.md']]
lock=[{'path':p,'bytes':(R/p).stat().st_size,'sha256':sha(R/p)} for p in paths]
accept={'date':'2026-10-23','parent_commit':parent,'goal_status':'active','previous_goal_turn':'progress','scope':'MiniMax-M1/CISPO/Lab137 formal local-site integration, two original interactions and25download assets; bounded batch acceptance, not whole book or complete family','content':300,'navigation':7,'counts':content['counts'],'new_formal_pages':3,'new_interactions':2,'public_assets':25,'public_deployment':False,'test_passed':300,'new_test_cases':4,'independent_scalar_cases':90,'explicit_boundary_cases':6,'independent_length_configs':128,'successful_builds':1,'build_seconds':407.75,'build_warning':'Existing chunk size >500k remains a whole-site optimization item.','browser_interaction_states':len(ui['states']),'browser_numeric_or_boundary_checks':sum(len(x['expected']) for x in ui['states']),'article_sections':24,'answers_opened':18,'display_formulas':4,'search_queries':4,'all_search_targets_rank_1':True,'font_max_px':22,'bookmark_scrollY_before':reading['before']['scrollY'],'bookmark_scrollY_restored':reading['restored'],'HTTP':{'assets':25,'sha256_checked':25,'checksum_entries':24,'page_link_checks':http['new_page_link_checks'],'unique_paths':http['unique_HTTP_paths']},'browser_audit':browser,'visual_review':'minimax-m1-formal-v1/visual-review.json','actually_viewed_PNG':44,'download':download,'original_lab_files_unchanged':30,'original_upstream_caches':caches,'additional_actual_runs':{'arithmetic':1,'budget':1,'data_export':1,'data_check':1,'model_check':1,'model_forwards':20,'backward_calls':197,'diagnostic_optimizer_calls':3},'max_unique_continuation_steps':2,'new_model_generated_responses':0,'full_SFT_RL_runs':0,'GPU_calls':0,'cloud_fees':0,'new_dependencies':0,'new_agents':0,'implementation':'Data/reward/tiny-model/four-loss/fixed-batch restore implemented. Online sampler/full SFT-RL loop/sampler checkpoint/DDP entry remain complete design, not executed training.','new_primary_full_read_credit':0,'new_Datawhale_credit':0,'new_latest_source_survey':False,'process_cleanup':reports['process-cleanup'],'full_edition_acceptance':False,'next':['MiniMax-M2 fixed primary report/release/adopted code and original experiments','Remaining MiniMax versions/multimodal and other families','Datawhale full text/notebooks/code/exercises/media and whole first-edition acceptance/publication']}
manifest={'date':'2026-10-23','kind':'formal integration; no new upstream reading credit','adopted_existing_manifests':['minimax-m1-primary-v1.json','cispo-lab-v1.json'],'formal_source_lock':lock,'original_lab_files':original,'download_assets':read(D/'published-assets.json'),'public_release':False}
writes={D/'visual-review.json':pack(visual),D/'final-source-lock.json':pack(lock),D/'original-labs-lock.json':pack(original),R/'research/minimax-m1-formal-acceptance-v1.json':pack(accept),R/'research/manifests/minimax-m1-formal-v1.json':pack(manifest)}
record='''# MiniMax‑M1、CISPO与Lab137正式集成

2026-10-23；父cef1d80a。Goal active，本批为正式本地页面与交互/下载的有界验收，未公开首版。

## 采用范围与教学处理

沿用[minimax-m1-primary-v1](minimax-m1-primary-v1.md)的固定原报告、指定发布源码与历史精度修复范围，以及[cispo-lab-v1](cispo-lab-v1.md)的原创实验。本批不增加论文、源码、Datawhale通读或最新调查信用；此前未读翻译、未运行完整权重等边界保留。

新增模型专题models/minimax-m1、论文带读papers/minimax-m1-cispo、实验labs/cispo-weights；各8节6答案，论文4展示公式。模型先讲长回答为何未必改善学习；带读从2%变5%解释更新权重，再用遗漏sg的反向符号帮助读者区分目标数值和求导路径。实验正文嵌入完整设计的8个小节，给出可下载代码、数据、检查证据与25成员完整包。导航、MiniMax01和两篇RL主线互相链接，累计300内容+7导航（180课程/29模型/42带读/48实验/1资源）。

## 两个交互的合同

概率工作台区分动作1参数与实际选择的动作，正/负/零优势、严格PPO屏蔽及CISPO权重单独显示。整数百分比交叉相乘判断0.8/1.2边界；遗漏sg在上界不报告唯一导数，A=0时整项仍为0。1.2只是教学参数，不冒充M1真实配置。长度工作台先在题组内归一化，再对题组平均，同时展示混合所有题目词元的错误分母。负系数质量不宣称网络净梯度为负。

测试参考来自Lab137独立Fraction/有限差分90场景，另6边界与128种一/二题组长度；新增4项测试，整套300通过。一次构建成功407.75秒；保留已有>500kB分块告警，不宣称完成全站性能优化。

## 实际浏览器与下载

16状态覆盖预设、动作0、零优势、两侧裁剪边界、遗漏sg、键盘、复位、两题组/等长/32词非对称。三篇24节/18答案逐一展开、4公式、4搜索均首位、章节锚点与三次互链实际跳转通过。字号22px/恢复默认、收藏与阅读库、3528px书签刷新后精确恢复、键盘回顶通过。1365/390/320明暗布局、代码复制与窄屏局部键盘滚动通过。44张PNG实际逐文件查看；首轮元素截图的固定导航遮挡/退场动画与滚动偏移保留，最终补正常视口稳定截图，见visual-review.json与verification-history.md。

25资产HTTP/SHA、24校验清单项、935链接/锚点及332唯一路径通过。浏览器无pageerror/console告警，唯一ERR_ABORTED是ZIP下载接管；已成功保存并核SHA，非资源损坏。

最终ZIP324900B、25成员，SHA2fde87c3dceaf9d4346aa4b3fa214268da8ae198bf37d6bd618e920273247ff7。从真实页面下载后，在仓库外中文空格目录执行README五个诊断命令，全部退出0；算术、预算、数据和模型结果逐字节同参考。复用既有PyTorch2.9.1CPU，未安装依赖。新增算术/预算/数据导出/数据检查/模型检查各一次，模型20前向197反向3诊断优化器调用；分支最多连续2步，不是3个训练run。检查点SHAa686b3d9bcb169334d5ab20415bdb6e33ea3dfced39935293051156a4e1b3f32。外部temp已清。

## 边界与交接

原30实验文件、MiniMax01的251及M1的113缓存均SHA未变。本批0模型在线回答/完整SFT-RL/GPU/DDP/云费用/新依赖/代理。数据、模型、损失与固定batch恢复已实现；在线采样器、完整训练循环、采样进度恢复及DDP入口仍是完整设计。不得把12组计划训练或程序教师答案写成模型成绩。

浏览器minimaxm1formal和4200预览关闭，进程/监听已核不存在。首次tests/build工具输出截断未保留session id，通过wrapper终态文件及进程退出确认，未重启；其他命令句柄均观察终态。B音频沿用户完整试听确认。

下一步固定MiniMax‑M2一手资料、采用源码与原创实验，然后后续MiniMax、多模态、其他家族/Datawhale和整书完整验收、公开。持续私有提交；本批不是家族或Goal完成。详../minimax-m1-formal-acceptance-v1.json。
'''
writes[R/'research/reading/minimax-m1-formal-v1.md']=record.encode()
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
note='''

> **最新续作定位（MiniMax‑M1正式集成）**：2026-10-23，Goal active，父cef1d80a。M1模型/CISPO带读/Lab137三正式页、两交互、25下载完成本批本地有界验收；现300内容+7导航（180课程/29模型/42带读/48实验/1资源）。各8节6答案，4公式，实验正文含完整8节训练设计。详research/reading/minimax-m1-formal-v1.md与minimax-m1-formal-acceptance-v1.json。
>
> **验收**：300测试；90标量/6边界/128长度独立参考。一次构建407.75秒成功，既有大分块告警保留。浏览器16状态、18答案/4公式、4搜索首位/节锚点、互链、22px字号/收藏/3528书签恢复/键盘，320/390/1365与代码复制/局部滚动通过；44PNG实际查看。25资产SHA/24清单项/935链接、332唯一路径通过。初图动画/滚动偏移保留，最终补稳定正常视口图。
>
> **最终下载实跑**：324900B/25成员v2包，SHA2fde87c3dceaf9d4346aa4b3fa214268da8ae198bf37d6bd618e920273247ff7。网页下载后外部中文空格CWD五命令退出0，结果同参考；新增算术/预算/导出/数据/模型检查各1，20前向197反向3诊断优化器调用（最多连续2步，非3训练run）。原30实验文件与251+113缓存未改。0在线回答/完整SFT-RL/GPU/DDP/费用/依赖/代理；在线采样/训练循环/采样恢复/DDP入口仍设计。
>
> **直接下一步**：MiniMax‑M2固定原始报告/发布物与实际采用源码、原创实验；再所有后续MiniMax/多模态、其他家族/Datawhale/整书完整验收公开。此批0新上游全文/最新调查信用，B音频沿用户确认。
>
> **收尾**：浏览器与4200预览已关，全部命令有终态证据，temp已清。tests/build初次session id遭输出截断，用wrapper退出状态与进程退出确认、未重启。首LF/历史12558B尾/日志前缀/非MiniMax对象保护。持续私有commit/push，完整首版前不公开/启Pages/标complete。
>
'''
p=R/'HANDOFF.md';old=p.read_bytes();i=old.index(b'\n')+1;writes[p]=old[:i]+note.replace('\n','\r\n').encode()+old[i:];assert hashlib.sha256(writes[p][-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
log='''

## 2026-10-23 MiniMax‑M1、CISPO与Lab137正式本地集成

父cef1d80a。三页各8节6答案/4公式，实验完整设计8节、两原创交互/25下载、导航与主线回链；累计300内容+7导航。沿此前一手范围，无新全文或最新调查信用。

300测试通过，90标量/6边界/128长度独立参考；一次407.75秒构建通过，既有大分块告警保留。实际浏览器16状态、18答案/4公式、4搜索首位与节定位、三互链、22px字号/收藏/3528位置恢复/键盘和三宽明暗；两代码框真实复制/窄屏键盘滚动通过。44PNG逐文件查看，初图截到动画/原生滚动偏移，最终补正常视口稳定图，未修改页面或重复构建。

25资产HTTP/SHA、24清单项、935链接/332唯一路径。最终v2ZIP324900B/25成员/SHA2fde87c3dceaf9d4346aa4b3fa214268da8ae198bf37d6bd618e920273247ff7真实网页下载，外部中文空格CWD运行五命令同参考；新增算术/预算/导出/数据检查/模型检查各1，20前向197反向3诊断更新，最多连续2步，不是完整训练。0在线回答/完整SFT-RL/GPU/DDP/费用/新依赖/代理；训练循环/采样恢复/DDP入口仍设计。

原30实验文件与251+113缓存未变；浏览器/4200预览关闭、temp清理、命令终态证据齐。首次tests/build输出截断失session id，依wrapper终态与进程退出确认且未重启。历史保护/非MiniMax对象保持，B音频沿确认。下一MiniMax‑M2固定一手与采用源码实验，再后续家族/多模态/Datawhale/全书公开。Goal active，持续私有备份。详reading/minimax-m1-formal-v1.md及minimax-m1-formal-acceptance-v1.json。
'''
p=R/'research/implementation-log.md';writes[p]=p.read_bytes()+log.replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';old=p.read_bytes();i=old.index(b'\n')+1;note='\r\n> 2026-10-23续更：MiniMax‑M1/CISPO/Lab137三正式页、两交互/25下载完成本批本地验收；300内容+7导航。300测试/一次构建、浏览器与44实看PNG、最终v2真实下载外部五命令同参考，新增20前向197反向3诊断调用不作完整训练。下一MiniMax‑M2固定一手/采用源码与原创实验，全部后续家族、多模态、Datawhale和整书公开保留。详reading/minimax-m1-formal-v1.md；以下旧定位为历史。\r\n';writes[p]=old[:i]+note.encode()+old[i:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';a=s.rfind('{',0,s.index('"family": "MiniMax"'));o,n=json.JSONDecoder().raw_decode(s[a:]);b=a+n;e=o['entries'][1];assert e['name']=='MiniMax-M1 and CISPO'
e['state']='M1_CISPO_Lab137_formal_pages_interactions_downloads_bounded_local_acceptance_done_family_incomplete'
e['formal']={'reading':'reading/minimax-m1-formal-v1.md','acceptance':'minimax-m1-formal-acceptance-v1.json','pages':[x['path'] for x in content['new_pages']],'interactions':2,'download_assets':25,'final_v2_web_download_external_five_commands_passed':True,'additional_model_diagnostic_counts':download['new_model_counts'],'public_release':False}
e['pending']='Remaining MiniMax-M2 and later versions/multimodal, other families/Datawhale and whole-edition acceptance. Full SFT-RL/GPU not executed; online training/distributed entry remain design.'
e['Lab137']['formal_state']='Formal local pages/interactions/download accepted; final v2 actually executed from browser download; original lab unchanged.'
o['state']='MiniMax01_and_M1_formal_local_acceptance_done_remaining_family_pending';o['next']='MiniMax‑M2固定原始报告/发布物与采用源码、原创实验，然后所有后续MiniMax/多模态/其他家族/Datawhale/整书公开范围。';o['reading_records'].append('reading/minimax-m1-formal-v1.md');o['last_checked']='2026-10-23'
lines=json.dumps(o,ensure_ascii=False,indent=2).splitlines();rep=lines[0]+''.join(nl+'    '+line for line in lines[1:]);new=s[:a]+rep+s[b:];assert new[:a]==s[:a] and new[a+len(rep):]==s[b:];json.loads(new);writes[p]=new.encode()
writes[D/'maintenance-preservation.json']=pack({'HANDOFF_first_lf_insertion':True,'HANDOFF_tail_bytes':12558,'HANDOFF_tail_sha256':hashlib.sha256(writes[R/'HANDOFF.md'][-12558:]).hexdigest(),'implementation_log_prefix_preserved':writes[R/'research/implementation-log.md'].startswith((D/'before/research/implementation-log.md').read_bytes()),'non_MiniMax_prefix_suffix_preserved':True,'original_lab_files_unchanged':30,'original_upstream_cache_files_unchanged':364})
for p,data in writes.items():p.write_bytes(data)
print(json.dumps({'content':300,'navigation':7,'tests':300,'states':len(ui['states']),'browser_values':accept['browser_numeric_or_boundary_checks'],'visuals':44,'goal':'active'}))
