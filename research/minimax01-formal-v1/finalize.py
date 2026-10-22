from pathlib import Path
import ast,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='80e5540a5efa16fdc23d154303b7e84500650436'
assert read(D/'tests-v2.status.json')['exit_code']==0
assert '# tests 296' in (D/'tests-v2.log').read_text(encoding='utf8') and '# fail 0' in (D/'tests-v2.log').read_text(encoding='utf8')
for name in ['build-v1','build-v2','build-v3']:assert read(D/(name+'.status.json'))['exit_code']==0
content=read(D/'content-check-v3.json');http=read(D/'http-check.json');download=read(D/'download-check.json');browser=read(D/'browser-final.json');visual=read(D/'visual-review.json');cleanup=read(D/'process-cleanup-v3.json')
browser3=read(D/'browser-final-v3.json');assert browser3['passed'] and read(D/'http-final-v3.json')['passed'] and read(D/'browser-code-v3.json')['passed'] and read(D/'browser-search-v3.json')['passed']
for obj in [content,http,download,browser,visual,cleanup]:assert obj['passed']
for name in ['browser-image','browser-scalar','article-model','article-paper','article-lab','browser-reading','browser-search','browser-v2','browser-search-v2']:assert read(D/(name+'.json'))['passed']
assert not browser['errors'] and not browser['console'] and not browser['unexpected_failed_requests']
assert download['outside_temp_removed'] and not Path(download['outside_path']).exists()
for row in content['new_pages']:assert sha(R/row['path'])==row['sha256']
for row in read(D/'published-assets.json'):assert sha(R/row['path'])==row['sha256']
for row in visual['files']:assert sha(R/row['path'])==row['sha256'] and row['actually_viewed']
assert not subprocess.check_output(['git','diff','--name-only','--','labs/136-lightning-state'],cwd=R).strip()
oldcache=read(R/'research/minimax01-primary-v1/cache-file-index.json')
for row in oldcache:assert sha(R/row['path'])==row['sha256']
for p in D.glob('*.py'):ast.parse(p.read_text(encoding='utf8'))
L=R/'labs/136-lightning-state';original=[]
for p in sorted(L.rglob('*')):
 if p.is_file():original.append({'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)})
assert len(original)==12
sourcefiles=[x['path'] for x in content['new_pages']]+['docs/.vitepress/theme/components/LightningStateLab.vue','docs/.vitepress/theme/components/MiniMaxImageBudget.vue','docs/.vitepress/theme/utils/minimax01.mjs','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','tests/fixtures/minimax01-ui.json','tests/minimax01-interactions.test.mjs']
sourcefiles+=['docs/zh-cn/'+p for p in ['models/index.md','papers/index.md','labs/index.md','course/09-modern-architectures/linear-attention-and-state.md','course/09-modern-architectures/hybrid-attention.md']]
lock=[{'path':p,'bytes':(R/p).stat().st_size,'sha256':sha(R/p)} for p in sourcefiles]
accept={'date':'2026-10-23','parent_commit':parent,'goal_status':'active','previous_goal_turn':'progress','scope':'MiniMax01 model/paper/Lab136 formal local-site integration, two original interactions and13download assets; bounded acceptance, not full edition or full family',
 'content':297,'navigation':7,'counts':content['counts'],'new_formal_pages':3,'new_interactions':2,'public_assets':13,'public_deployment':False,
 'test_passed':296,'new_test_cases':3,'independent_scalar_configurations':60,'independent_scalar_positions':240,'independent_image_sizes':40,
 'successful_builds':['v1','v2','v3'],'build_warning':'Existing chunk size >500k remains a whole-site optimization item.',
 'v1_browser_scalar_settings':8,'v1_browser_scalar_reset':True,'v1_browser_scalar_values':53,'v1_browser_image_valid_states':8,'v1_browser_image_invalid_states':3,'v1_browser_image_values':56,
 'article_sections':24,'article_answers_opened':18,'display_formulas':2,'search_queries_each_build':4,'all_search_targets_rank_1':True,'font_max_px':22,'bookmark_scrollY_before':3661,'bookmark_scrollY_restored':3661,
 'v2_scope':'Corrected link label, nonconstant scalar title, equal-height320pxcards on paper/lab; default image1752, actual crosslinks, four search queries and section anchor. Other unchanged interactions and reading tools inherit v1.',
 'HTTP':{'assets':13,'sha256_checked':13,'new_page_links':http['new_page_link_checks'],'unique_paths':http['unique_HTTP_paths'],'checksum_entries':12},
 'browser_audit':browser,'v3_browser_audit':browser3,'v3_scope':'Four formerly bare pre commands changed to bash code frames; exact command strings preserved, four real copies, local keyboard scrolling at1365/390/320, four searches and finalLab plus13assets HTTP/SHA. Others inherit v1/v2.','v3_command_checks':read(D/'browser-code-v3.json'),'visual_review':'minimax01-formal-v1/visual-review.json','actually_viewed_PNG':len(visual['files']),
 'download':download,'original_lab_files_unchanged':12,'original_upstream_cache_files_unchanged':len(oldcache),
 'new_math_runs':1,'new_budget_runs':1,'new_MR_NIAH_adapter_runs':0,'new_model_responses':0,'training_updates':0,'backwards':0,'GPU_calls':0,'cloud_fees':0,'new_dependencies':0,'new_agents':0,
 'training_design_complete_for_stated_comparison':True,'training_generator_trainer_checkpoint_distributed_entry_implemented':False,
 'new_primary_full_read_credit':0,'new_Datawhale_read_credit':0,'new_latest_source_survey':False,
 'process_cleanup':cleanup,'full_edition_acceptance':False,'next':['Pin and read MiniMax-M1/CISPO primary report, adopted source and experiments','Remaining MiniMax versions/multimodal and other families','Datawhale text/notebooks/code/exercises/media and entire first-edition acceptance/publication']}
assert all(x['rank']==1 for name in ['browser-search','browser-search-v2','browser-search-v3'] for x in read(D/(name+'.json'))['queries'])
manifest={'date':'2026-10-23','kind':'formal integration; no new upstream reading credit','adopted_existing_manifests':['minimax01-primary-v1.json','minimax01-code-v1.json','minimax01-vision-v1.json','lightning-lab-v1.json'],'formal_source_lock':lock,'original_lab_files':original,'download_assets':read(D/'published-assets.json'),'public_release':False}
writes={R/'research/minimax01-formal-acceptance-v1.json':pack(accept),R/'research/manifests/minimax01-formal-v1.json':pack(manifest),D/'final-source-lock.json':pack(lock),D/'original-labs-lock.json':pack(original)}
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
note='''

> **最新续作定位（MiniMax01正式集成）**：2026-10-23，Goal active，父80e5540a。模型/原报告带读/Lab136三正式页、两交互、13下载与本地浏览器验收完成本批；现297内容+7导航（180课程/28模型/41带读/47实验/1资源）。每页8节6答案；训练设计全文进入实验正文。详research/reading/minimax01-formal-v1.md及minimax01-formal-acceptance-v1.json。
>
> **验收范围**：296测试，60标量配置/240位置与40图像尺寸独立参考；v1/v2/v3构建成功。v1交互109数值、18展开答案/2公式、字号/收藏/书签3661恢复/键盘与320/390/1365宽度；v2修候选标签/互动标题/卡片，v3再修四条长命令裸pre裁切，真实复制/三宽局部键盘滚动通过，三轮四查询皆首位。各轮未变项继承；原GPU/完整权重未跑，旧失败保留。
>
> **下载实跑**：最终62187B/12成员v2包，SHA426ba5de5839152ea20387c5b31a883dd4a140fa960a2c3af2248df06983abb1，从真实页面下载、外部中文空格CWD解包，新1次算术/1次预算与原文件逐字节相同。原12实验文件与251缓存未改。0新模型响应/训练/反向/GPU/费用/依赖/代理；训练生成器/训练器/checkpoint/分布式入口仍未实现，设计不作实测。
>
> **直接下一步**：MiniMax‑M1/CISPO固定原报告与采用源码/实验，从目前摘要入口接全文；再M2至当前现代与多模态、其他家族、Datawhale正文Notebook代码练习媒体、整书最终验收与公开。此批无新上游全文/最新调查信用；B音频沿用户确认。
>
> **收尾**：命名浏览器和4199预览已关闭，全部命令终态，外部temp已清；维护首LF/历史12558B尾/日志前缀/非MiniMax对象。持续私有commit/push，整书完整前不公开/启Pages/标complete。
>
'''
p=R/'HANDOFF.md';old=p.read_bytes();i=old.index(b'\n')+1;writes[p]=old[:i]+note.replace('\n','\r\n').encode()+old[i:]
assert hashlib.sha256(writes[p][-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
log='''

## 2026-10-23 MiniMax01模型、带读与Lab136正式集成

父80e5540a。三正式页各8节6答案、两交互、13下载，训练设计正文完整可读；模型/论文/实验导航、两课程回链、297内容+7导航。继承固定报告/源码/实际失败，不新增上游通读或最新调查信用。

296测试通过，60标量设置/240位置、40尺寸独立参考；首次-0与0不等失败后统一零表示，不改参考。v1/v2/v3构建成功；v1浏览器53+56数值、18答案/2公式、22px字号/收藏/3661位置恢复/键盘、320/390/1365宽度，v2修三处文案布局。v3发现裸pre长命令被裁，换四条标准代码框，真实复制及三宽局部键盘滚动通过。三次四搜索全部首位，节锚点和互链实际跳转；未变项继承，原始控制台/网络保留分类。截图逐文件实际查看范围见visual-review。

13资产HTTP/SHA、12校验表项；最终v2包从网页真实下载、仓库外中文空格目录解包，新增算术/预算各1次，与原输出逐字节一致。12原实验文件和251上游缓存未变。训练扩展是完整设计，生成器/训练器/checkpoint/分布式入口未实现；0训练/反向/GPU/新模型响应/费用/新依赖/代理。

浏览器/4199预览关闭、所有句柄终态，外部temp已清。下一MiniMax‑M1/CISPO固定报告、采用源码与实验，再其余版本/多模态/家族/Datawhale与全书范围。B音频沿确认，历史保护和持续私有备份；Goal active，不公开首版半成品。详reading/minimax01-formal-v1.md与minimax01-formal-acceptance-v1.json。
'''
p=R/'research/implementation-log.md';writes[p]=p.read_bytes()+log.replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';old=p.read_bytes();i=old.index(b'\n')+1
add='\r\n> 2026-10-23续更：MiniMax01模型/带读/Lab136三正式页、两交互/13下载完成本批有界验收，现297内容+7导航。296测试、v1/v2/v3构建、真实浏览器与最终v2下载解包新算术/预算各1次；v3补长命令代码框/复制/三宽滚动，训练仍为设计。下一MiniMax‑M1/CISPO固定报告及采用源码实验，再其余家族/多模态/Datawhale与整书公开范围。详reading/minimax01-formal-v1.md；以下旧计数/下一步为历史。\r\n'.encode();writes[p]=old[:i]+add+old[i:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';a=s.rfind('{',0,s.index('"family": "MiniMax"'));o,n=json.JSONDecoder().raw_decode(s[a:]);b=a+n;e=o['entries'][0];assert e['name']=='MiniMax-01 Text and VL'
e['state']='MiniMax01_formal_pages_interactions_downloads_bounded_local_acceptance_done_family_incomplete'
e['formal']={'reading':'reading/minimax01-formal-v1.md','acceptance':'minimax01-formal-acceptance-v1.json','pages':['docs/zh-cn/models/minimax01.md','docs/zh-cn/papers/minimax01.md','docs/zh-cn/labs/lightning-state.md'],'new_interactions':2,'download_assets':13,'public_release':False}
e['pending']='Remaining MiniMax-M1/CISPO and later family/multimodal scopes; whole-edition acceptance. Full production weights/GPU not executed, no default costs.'
e['Lab136']['state']='CPU_arithmetic_strict_adapter_complete_training_design_package_and_formal_local_acceptance_done_training_not_implemented'
e['Lab136']['final_v2_download_executed']='One new arithmetic and one budget run in external Chinese-space CWD; exact reference bytes; no new adapter/model/training runs.'
o['state']='MiniMax01_formal_local_acceptance_done_remaining_family_pending';o['next']='MiniMax‑M1/CISPO固定原报告与采用源码/原创实验，再后续版本、多模态、其他家族/Datawhale/整书范围。'
o['reading_records'].append('reading/minimax01-formal-v1.md');o['last_checked']='2026-10-23'
lines=json.dumps(o,ensure_ascii=False,indent=2).splitlines();rep=lines[0]+''.join(nl+'    '+line for line in lines[1:]);new=s[:a]+rep+s[b:];assert new[:a]==s[:a] and new[a+len(rep):]==s[b:];json.loads(new);writes[p]=new.encode()
writes[D/'maintenance-preservation.json']=pack({'HANDOFF_first_lf_insertion':True,'HANDOFF_tail_bytes':12558,'HANDOFF_tail_sha256':hashlib.sha256(writes[R/'HANDOFF.md'][-12558:]).hexdigest(),'implementation_log_prefix_preserved':writes[R/'research/implementation-log.md'].startswith((D/'before/research/implementation-log.md').read_bytes()),'non_MiniMax_prefix_suffix_preserved':True,'original_lab_files_unchanged':12,'original_upstream_cache_files_unchanged':251})
for p,data in writes.items():p.write_bytes(data)
print(json.dumps({'content':297,'navigation':7,'tests':296,'visuals':len(visual['files']),'goal':'active'}))
