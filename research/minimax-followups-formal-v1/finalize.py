from pathlib import Path
import hashlib,json,socket,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='61777bb3501fada2f14420f28418ce2007d3e773'
content=read(D/'content-check-v2.json');assets=read(D/'published-assets.json');asset=read(D/'asset-check.json');browser=read(D/'browser-final.json');visual=read(D/'visual-review.json');http=read(D/'http-check-v2.json');download=read(D/'download-check.json');reading=read(D/'browser-reading-v2.json');search=read(D/'browser-search.json')
assert content['passed'] and content['content']==305 and content['navigation']==7 and content['strict_display_formulas']==4 and content['full_design_nested_sections']==8
assert '# tests 308' in (D/'tests-v1.log').read_text(encoding='utf8') and '# fail 0' in (D/'tests-v1.log').read_text(encoding='utf8') and read(D/'tests-v1.status.json')['exit_code']==0
for name in ['build-v1','build-v2','http-v1','http-v2','content-v2']:assert read(D/(name+'.status.json'))['exit_code']==0
assert browser['passed'] and browser['article_kinds']==['model','lab'] and browser['interactions_states']==12 and browser['interactions_values']==36 and browser['responsive_scenes']==13
assert browser['search_ranks']==[1,1,5,1] and reading['computed']=='22px' and reading['before']['scrollY']==reading['restored']==4000
assert not browser['errors'] and not browser['console'] and not browser['unexpected_failed_requests']
for name in ['browser-model-article-v2','browser-lab-article-v2']:
 r=read(D/(name+'.json'));assert r['passed'] and r['answers_open']==6 and len(r['sections'])==8
for name in ['browser-model-tables','browser-lab-tables','browser-code-v2','browser-links']:assert read(D/(name+'.json'))['passed']
assert asset['passed'] and asset['assets']==59 and asset['checksums']==58 and http['passed'] and http['new_page_link_checks']==645 and http['unique_HTTP_paths']==371
assert download['passed'] and download['bytes']==556430 and download['members']==56 and download['new_model_forwards']==0
assert visual['generated']==63 and visual['actually_viewed']==28 and visual['final_v2_viewed']==20 and sum(x['actually_viewed'] for x in visual['files'])==28
for row in assets+content['new_pages']+visual['files']:assert sha(R/row['path'])==row['sha256']
for row in read(D/'lab139-before.json'):assert sha(R/row['path'])==row['sha256']
assert len(read(D/'lab139-before.json'))==57
assert "Browser 'minimaxfollowups' closed" in (D/'browser-close.log').read_text(encoding='utf8') and read(D/'preview-shutdown.json')['intentional_shutdown']
with socket.socket() as s:s.settimeout(1);assert s.connect_ex(('127.0.0.1',4201))!=0
cache=[]
for batch in ['minimax01-primary-v1','minimax-m1-primary-v1','minimax-m2-primary-v1','minimax-m2-code-v1','minimax-m2-followups-v1']:
 rows=read(R/'research'/batch/'cache-file-index.json')
 for row in rows:assert sha(R/row['path'])==row['sha256']
 cache.append({'batch':batch,'unchanged_files':len(rows)})
assert sum(x['unchanged_files'] for x in cache)==739
paths=['docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/components/DenominatorLab.vue','docs/.vitepress/theme/components/SelectionBiasLab.vue','docs/.vitepress/theme/utils/workflow-selection.mjs','tests/workflow-selection.test.mjs']+[x['path'] for x in content['new_pages']]+['docs/zh-cn/'+x for x in ['models/index.md','labs/index.md','models/minimax-m2.md','papers/minimax-m2-forge.md','labs/prefix-requests.md']]+[x['path'] for x in assets]
lock=[{'path':p,'bytes':(R/p).stat().st_size,'sha256':sha(R/p)} for p in paths]
accept={'date':'2026-10-23','parent_commit':parent,'goal':'active','previous_goal_turn':'progress','scope':'Twoformal followup/Lab139 pages,two arithmeticwidgets,downloads andlocalVitePress acceptance;notfullbook/publicrelease',
 'formal_content':305,'navigation':7,'counts':content['counts'],'new_pages':content['new_pages'],'sections_each':8,'answers_each':6,'strict_display_formulas':4,'training_design_nested_sections':8,
 'tests':{'passed':308,'new_tests':4,'exact_K_references':100,'probability_bins':2100,'time_pairs':20,'independent_small_worlds':64},
 'builds':[{'label':n,'exit':0,'wrapper_elapsed_seconds':read(D/(n+'.status.json'))['seconds']} for n in ['build-v1','build-v2']],
 'corrections':['Removedproductionhandoffwording from readerdesign aftercontentcheck1failed','Localmobilemetricspanwidth/leftalignment,roundingnote;arithmeticunchanged','Bookmarkchecker clearedsearchhash inaccordancewithexistingexplicitanchorpriority;websitebehaviorunchanged'],
 'browser':{'states':12,'numeric_values':36,'responsive_scenes':13,'widths':[320,390,1365],'answers_opened':12,'formulas':4,'table_horizontal_wheel':True,'formula_and_code_keyboard_scroll':True,'two_code_blocks_actual_clipboard':True,'crosslinks_clicked':4,'search_ranks':[1,1,5,1],'search_anchor':search['landing'],'font_max_px':22,'bookmark_before':4000,'bookmark_restored':4000,'favorite_and_keyboard_top':True,'page_errors':0,'console_errors_warnings':0,'only_expected_successful_download_abort':True},
 'visuals':{k:visual[k] for k in ['generated','actually_viewed','not_credited_as_viewed','final_v2_viewed','prior_v1_viewed']},
 'HTTP':{'assets':59,'checksums':58,'page_links':645,'unique_paths':371},'download':{k:download[k] for k in ['bytes','sha256','members','all_members_equal_final_original','same_package_previously_verified_in_outside_Chinese_space_path','previous_seven_commands_all_exit0']},
 'new_model_forwards':0,'new_backwards':0,'new_optimizer_steps':0,'new_model_generation':0,'GPU_DDP_runs':0,'cloud_fees':0,'new_dependencies':0,'new_agents':0,'new_external_reading_credit':0,'new_Datawhale_credit':0,'old_Lab139_files_unchanged':57,'old_cache':cache,
 'all_started_commands_terminal':True,'browser_closed':True,'preview4201_closed':True,'preview_nonzero_was_intentional_shutdown':True,'public_release':False,'full_edition_acceptance':False,
 'next':['M3/M3.1 independentrelease/adoptedcode/eval/media withpriorreadingreconciliation','RemainingMiniMax/multimodal/otherfamilies/Datawhale andfullfirsteditionacceptance','Publicrepository/Pages onlyafterfullacceptance']}
writes={D/'final-source-lock.json':pack(lock),R/'research/minimax-followups-formal-acceptance-v1.json':pack(accept),R/'research/manifests/minimax-followups-formal-v1.json':pack({'date':'2026-10-23','parent_commit':parent,'new_external_sources':[],'reading_basis':['reading/minimax-m2-followups-v1.md','reading/selection-lab-v1.md'],'source_pins':read(R/'research/minimax-m2-followups-v1/pins-with-github.json'),'source_lock':'../minimax-followups-formal-v1/final-source-lock.json','assets':'../minimax-followups-formal-v1/published-assets.json','visuals':'../minimax-followups-formal-v1/visual-review.json','old_cache':cache})}
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
note='''

> **最新续作定位（M2后续版本/Lab139正式集成）**：2026-10-23，Goal active，父61777bb3。models/minimax-m2-followups与labs/workflow-selection两正式页、分母/选择概率两交互、59下载完成本批本地验收；正式305内容+7导航（180课程/31模型/43带读/50实验/1资源）。各8节6答案、共4公式，实验正文完整8节CPU至8GPU设计。详research/reading/minimax-followups-formal-v1.md与minimax-followups-formal-acceptance-v1.json。
>
> **验收**：308测试；100个K/2100概率格/20时间对/64穷举参考。正文初检因制作措辞失败后修正；两次构建成功，v2修手机标签半宽及舍入说明。最终浏览器12状态36值、13响应式场景、12答案/4公式、表格滚轮/公式代码键盘/复制、互链；搜索1/1/5/1、22px字号/收藏/4000px恢复通过。初次书签带搜索hash超时，按既有锚点优先规则改测试无hash入口，未改网站行为。
>
> **下载与截图**：59资产/58SHA、645链接/371唯一路径；实际浏览器下载556430B/56成员ZIP SHA c20525d1cfa52fe511efde9866bb0e19a59c77f91acb19c8024e79f9d2006be7，同前批包外7命令已验证包，未重复计新增模型运行。63PNG实际看28（v1八/v2二十），35仅留档。0新模型/训练/GPU/费用/依赖/代理/原文通读信用。
>
> **直接下一步**：M3/M3.1独立发布物、采用源码/评测/媒体并对账既有阅读；继续其余MiniMax、多模态、其他家族/Datawhale和整书验收公开。100步三seed/多GPU仍完整设计，不新增必须实跑门槛。B音频确认沿用，不把这一批当整家族最新覆盖或完整首版。
>
> **收尾**：原57Lab139与739缓存SHA保持。所有句柄终态，专用浏览器和4201预览已关；预览非零码为核PID后主动关闭。首LF/12558B历史尾/日志前缀/非MiniMax对象保护，持续私有commit/push，不提前公开/Pages/complete。
>
'''
p=R/'HANDOFF.md';old=p.read_bytes();i=old.index(b'\n')+1;writes[p]=old[:i]+note.replace('\n','\r\n').encode()+old[i:];assert hashlib.sha256(writes[p][-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
log='''

## 2026-10-23 M2后续版本与Lab139正式集成

父61777bb3；两正式页各8节6答案、4公式、实验正文完整8节设计；两个分母/概率交互与59下载，正式305+7。308测试/100K2100格/20时间对/64世界通过；正文制作措辞修正，两次构建成功。手机标签局部宽度修复与舍入说明进入v2。

最终浏览器12状态36值、13响应式场景、12答案/4公式、滚轮/键盘/复制/互链通过；搜索排名1/1/5/1，字号22px/收藏/4000px书签恢复。首次带hash检查超时是明确锚点优先，原失败保留，改无hash测试后通过，未改既有网站行为。63图看28、35不计已看。

59资产58SHA/645链接371路径，真实下载556430B/56成员ZIP同前批已包外复跑包；本批0新模型/训练/GPU/依赖/费用/代理/外部阅读信用。57Lab139和739缓存保持。下一M3/M3.1及其余多模态/家族/Datawhale/整书验收公开；全部句柄终态，浏览器/预览关闭，预览非零为主动收尾，B音频确认沿用，Goal active私有备份。
'''
p=R/'research/implementation-log.md';writes[p]=p.read_bytes()+log.replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';old=p.read_bytes();i=old.index(b'\n')+1;note='\r\n> 2026-10-23续更：M2.1/2.5/2.7对照与Lab139两正式页、两交互、59下载完成本批本地验收，正式305+7；308测试、浏览器/移动端/搜索/书签/下载通过，范围与失败保留。下一M3/M3.1原文/采用源码媒体，再其余MiniMax/多模态/其他家族/Datawhale及整书验收公开。大训练仍设计不新增强制实跑。详reading/minimax-followups-formal-v1.md。\r\n';writes[p]=old[:i]+note.encode()+old[i:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';a=s.rfind('{',0,s.index('"family": "MiniMax"'));o,n=json.JSONDecoder().raw_decode(s[a:]);b=a+n
for name in ['MiniMax-M2.1','MiniMax-M2.5','MiniMax-M2.7']:
 e=next(x for x in o['entries'] if x['name']==name);e['state']='independent_fixed_source_comparison_andLab139_formal_local_acceptance_done;fullfamily_latest_andfullbook_pending';e['followup_research'].update(formal_integration=True,formal_reading='reading/minimax-followups-formal-v1.md',formal_acceptance='minimax-followups-formal-acceptance-v1.json',formal_pages=['docs/zh-cn/models/minimax-m2-followups.md','docs/zh-cn/labs/workflow-selection.md'])
o['state']='MiniMax01_M1_M2_followups_formal_local_done_M3_M31_multimodal_remainingfamily_pending';o['next']='M3/M3.1独立发布物、采用源码/评测/媒体并对账既有阅读；继续其余MiniMax、多模态、其他家族/Datawhale与整书验收公开。';o['reading_records'].append('reading/minimax-followups-formal-v1.md');o['last_checked']='2026-10-23'
ls=json.dumps(o,ensure_ascii=False,indent=2).splitlines();rep=ls[0]+''.join(nl+'    '+x for x in ls[1:]);new=s[:a]+rep+s[b:];assert new[:a]==s[:a] and new[a+len(rep):]==s[b:];json.loads(new);writes[p]=new.encode()
writes[D/'maintenance-preservation.json']=pack({'HANDOFF_first_lf_insertion':True,'HANDOFF_tail_bytes':12558,'HANDOFF_tail_sha256':hashlib.sha256(writes[R/'HANDOFF.md'][-12558:]).hexdigest(),'implementation_log_prefix_preserved':writes[R/'research/implementation-log.md'].startswith((D/'before/research/implementation-log.md').read_bytes()),'non_MiniMax_prefix_suffix_preserved':True,'old_cache_unchanged':739,'old_Lab139_files_unchanged':57})
for p,data in writes.items():
 assert not p.exists() or p.relative_to(R).as_posix() in maintenance
 p.write_bytes(data)
print(json.dumps({'passed':True,'formal_content':305,'navigation':7,'source_files':len(lock),'screenshots_viewed':28,'assets':59,'goal':'active'}))
