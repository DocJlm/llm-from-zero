from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes().decode('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']
c=read(D/'content-check-v1.json');a=read(D/'asset-check.json');b=read(D/'pw-final.json');h=read(D/'http-check-v1.json');v=read(D/'visual-review.json');ref=read(D/'arithmetic-reference.json');i=read(D/'browser-interactions-v1.json');layouts=read(D/'browser-layout-v1.json');download=read(D/'download-check.json')
for value in [c,a,b,h,v,i,download]:assert value['passed']
assert c['content']==316 and c['navigation']==7 and c['strict_display_formulas']==6 and c['full_design_nested_sections']==8
assert all(x['sections']==8 and x['answers']==6 and sha(R/x['path'])==x['sha256'] for x in c['new_pages'])
assert a['assets']==128 and a['checksums']==127 and a['Lab144_files_unchanged']==136 and a['prior_cache_files_unchanged']==1300
assert len(ref['probability'])==i['probability_states']==432 and len(ref['selection'])==i['selection_states']==243
assert len(layouts)==16 and all(x['passed'] for x in layouts) and i['hidden_truth_initially'] and i['resets'] and i['label_count']==11
assert not b['errors'] and not b['console'] and not b['unexpected_failed_requests'] and len(b['harness_errors'])==1
for label in ['arithmetic-v1','integrate-v1','catalog-v1','content-v1','tests-v1','build-v1','assets-v1','http-v1','archive-v1']:assert read(D/(label+'.status.json'))['exit_code']==0
assert '# tests 331' in (D/'tests-v1.log').read_text(encoding='utf8') and '# fail 0' in (D/'tests-v1.log').read_text(encoding='utf8')
for label in ['pw-paper-visual','pw-lab-visual-v2','pw-reading','pw-code','pw-download','pw-lab-font','pw-search-v2','pw-links','pw-bottom-detail']:assert read(D/(label+'.json'))['passed']
assert len(read(D/'pw-links.json')['results'])==7 and len(read(D/'pw-code.json')['checks'])==5
search=read(D/'pw-search-v2.json');reading=read(D/'pw-reading.json');assert [x['rank'] for x in search['queries']]==[1,1,1] and reading['before']['scrollY']==reading['restored']==4000
assert h['new_page_link_checks']==662 and h['unique_HTTP_paths']==451 and h['additional_backlink_pages']==5
assert read(D/'preview-shutdown.json')['stopped'] and read(D/'preview-status.json')['exit_code']==4294967295
for label in ['pw-close','pw-close-detail']:assert "Browser 'maxproofformal' closed" in (D/(label+'.log')).read_text(encoding='utf8')
for row in v['files']+read(D/'published-assets.json'):assert sha(R/row['path'])==row['sha256']
assert download['sha256']==a['package_sha256'] and download['bytes']==1615358 and download['members']==121 and sha(R/download['local_archive'])==download['sha256']
backlinks=read(D/'backlink-insertions.json');assert len(backlinks)==5
for x in backlinks:
 before=(D/'before'/x['path']).read_bytes();after=(R/x['path']).read_bytes();addition=x['addition'].encode();assert after.count(addition)==1 and after.replace(addition,b'',1)==before
before=(D/'before/docs/.vitepress/theme/index.js').read_bytes();after=(R/'docs/.vitepress/theme/index.js').read_bytes();nl=b'\r\n' if b'\r\n' in before else b'\n'
for line in ["import JudgeAgreementLab from './components/JudgeAgreementLab.vue'","import ProofSelectionLab from './components/ProofSelectionLab.vue'","    app.component('JudgeAgreementLab', JudgeAgreementLab)","    app.component('ProofSelectionLab', ProofSelectionLab)"]:
 addition=nl+line.encode();assert after.count(addition)==1;after=after.replace(addition,b'',1)
assert after==before
old_catalog=read(D/'before/docs/.vitepress/theme/data/catalog.json');new_catalog=read(R/'docs/.vitepress/theme/data/catalog.json');old_ids={x['id'] for x in old_catalog};assert [x for x in new_catalog if x['id'] in old_ids]==old_catalog
assert {x['id'] for x in new_catalog if x['id'] not in old_ids}=={'paper-maxproof','lab-proof-population'}
for batch,filename,count in [('proof-population-online-v1','lab-file-index.json',136),('reference-voice-lab-v1','lab-file-index.json',57),('maxproof-primary-v1','final-draft-source-lock.json',5),('maxproof-outputs-v1','final-source-lock.json',10)]:
 rows=read(R/'research'/batch/filename);assert len(rows)==count
 for row in rows:assert sha(R/row['path'])==row['sha256']
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','labs'],cwd=R).strip()
source_paths=[x['path'] for x in c['new_pages']]+[x['path'] for x in read(D/'published-assets.json')]+['docs/.vitepress/theme/components/JudgeAgreementLab.vue','docs/.vitepress/theme/components/ProofSelectionLab.vue','docs/.vitepress/theme/utils/proof-population.mjs','tests/proof-population.test.mjs','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json']+[x['path'] for x in backlinks]
browser={'probability_states':432,'selection_states':243,'responsive_scenes':16,'font22_views':4,'answers_opened':12,'formulas':6,'native_keyboard':'End6 Home1 Tab shared; code/formula horizontal keyboard scroll','search_ranks':[1,1,1],'search_anchor_top':search['landing']['top'],'bookmark_before':4000,'bookmark_restored':4000,'favorite_and_library':True,'crosslinks_clicked':7,'copied_command_blocks':5,'errors':b['errors'],'console':b['console'],'unexpected_failed_requests':b['unexpected_failed_requests'],'download_interception':b['failed_requests'],'harness_errors':b['harness_errors']}
accept={'date':'2026-10-23','parent_commit':parent,'goal':'active','scope':'MaxProof andLab144 formal pages,two original widgets,download assets andbounded local acceptance','formal_content':316,'navigation':7,'content_counts':c['counts'],'new_pages':c['new_pages'],'full_design_nested_sections':8,'strict_display_formulas':6,'widgets':['JudgeAgreementLab','ProofSelectionLab'],'arithmetic_reference':{'independent_fraction_enumeration':432,'independent_bracket_and_repair_states':243},'tests':331,'builds_passed':1,'build_warning':'Existing chunk-size warning retained; no build errors','browser':browser,'visual':{k:v[k] for k in ['retained_png','actually_viewed','accepted_viewed','unviewed_retained','capture_limits']},'assets':128,'checksum_entries':127,'HTTP_links':662,'unique_HTTP_paths':451,'actual_browser_download':download,'failures_preserved':['Chrome path outside configured tool output root rejected; no alternate server path attempted.','Chrome mobile capture pending then exec terminated; no image credit; cached Playwright CLI used.','Search v1 harness dereferenced heading before SPA mounted; exact script/log retained, null guard fixed, v2 passed.','Lab first visual call inherited that harness error; final v2 passed.','One mobile bottom capture incomplete; v3 located metrics and waited for paint.'],'source_reread_pages':[8,12,19,20],'new_upstream_full_read_credit':0,'new_Datawhale_credit':0,'prior_cache_files_unchanged':1300,'Lab144_files_unchanged':136,'Lab143_files_unchanged':57,'primary_locks_unchanged':[5,10],'backlink_original_bytes_preserved':True,'new_neural_model_runs':0,'GPU_DDP_runs':0,'generation_API_calls':0,'weights_downloaded':0,'cloud_fees':0,'new_dependencies':0,'new_agents':0,'old_B_audio_confirmation_preserved_not_transferred':True,'all_started_commands_terminal':True,'dedicated_browsers_closed':True,'owned_preview_stopped':True,'preview_nonzero_reason':'Owned PID verified and deliberately stopped; child4294967295, terminal wrapper1','old_policy_blocked_temp_directories_untouched':True,'public_release':False,'full_edition_acceptance':False,'next':['Reconcile MiniMax approved family scope against completed text/multimodal/proof coverage and known gaps','Other families,multimodal directions,actual Datawhale reading andfullbook acceptance/publicrelease','Fulltraining/GPU execution remains optional; online/P/R GPU adapters design-only']}
writes={R/'research/maxproof-formal-acceptance-v1.json':pack(accept),D/'final-source-lock.json':pack([rec(R/p) for p in source_paths]),R/'research/manifests/maxproof-formal-v1.json':pack({'date':'2026-10-23','parent_commit':parent,'source_lock':'../maxproof-formal-v1/final-source-lock.json','assets':'../maxproof-formal-v1/published-assets.json','reading':'../reading/maxproof-formal-v1.md','source_reading_inherited':['../reading/maxproof-methods-v1.md','../reading/maxproof-outputs-v1.md','../reading/proof-population-core-v1.md','../reading/proof-population-neural-v1.md','../reading/proof-population-online-v1.md'],'source_reread':'../maxproof-formal-v1/source-recheck.json','package_download':download,'new_upstream_sources':0})}
reading_text=f'''# MaxProof与Lab144正式集成：本地验收

2026-10-23，父{parent}，Goal active。本批两页、两个交互及下载完成局部验收；正式316内容+7导航（180课程/35模型/45带读/55实验/1资源）。整书与MiniMax家族最终核对仍未完成，未公开。

## 正文与教学设计

MaxProof从缺少分支的证明开始，区分生成、裁判、修补和最终选择，具体解释共同盲点、低标准差过滤、奖励尺度、PATCH与REWRITE、档案和候选池oracle差距。保留博客与报告的修补接收/早停集合/奖励尺度差异；作者表格分数不改成独立实测。

Lab144从2×3写成7但末行仍正确的短证书开始，说明精确内核、题目分组、假接收、原问题保持、训练与在线输入差异、逻辑token预算和实际上下文工作量。八节CPU至8GPU完整设计直接置于正式正文，分开已有G/V/F/G-RL训练实现和在线/P/R GPU扩展设计。两页各8节6答案，共6展示公式严格KaTeX通过。五处旧页只插入互链，原字节保持。

## 两个交互及独立算术

JudgeAgreementLab用α共享一次判断与1−α独立判断的混合模型；α不是从模型拟合的相关系数。单次误放p、正确接收q、k次判断、共享比例及全同意/严格多数共432状态，独立Python有理数枚举全部位型核对。小概率及期望数量保留科学计数，显示理论值而非模拟实测。

ProofSelectionLab的四份短证书、末行/步骤/长文评分、篇幅单位和循环两两偏好均明示为人为规则。243组合覆盖候选池、聚合、最终选择、局部乘法修改、换题拒绝和比较括号；独立Python逻辑给出参照。正确修补B后与A同结构，不增加独立证据。精确真值初始隐藏，揭示不改变选择。

## 构建与真实浏览器

全站331测试及一次生产构建通过；既有大chunk警告保留。Chrome逐项核432+243个DOM状态、11唯一标签、重置及初始隐藏真值；两页320/390/768/1365明暗共16布局。原生键盘End到6、Home到1、Tab到共享比例。

Playwright实际展开12答案、核6公式；两页22px在320/390共4视口无整页横向溢出。5个bash代码块实际复制到剪贴板逐字一致；窄屏代码/长公式能键盘横向滚动。收藏与阅读库、4000→4000px恢复、键盘回顶通过。MaxProof、Lab144、共同盲点三个搜索目标均排名1，实际章节落点124px；7次正文互链点击成功。

128资产/127校验值、662链接与锚点/451唯一路径HTTP通过；浏览器实际下载1615358B、121成员ZIP与在线阶段原包同字节，SHA256 {download['sha256']}。ZIP请求的ERR_ABORTED为浏览器下载接管，实际落盘成功，无其他失败请求/页面错误/控制台警告。

## 失败、截图与范围

Chrome指定输出路径被工具根目录限制拒绝，未尝试其他服务器路径；移动截图调用持续等待后终止，无图也无验收信用，改用已缓存Playwright，不装依赖。搜索首轮脚本在SPA标题挂载前调用getBoundingClientRect而报错；精确错误、原脚本、日志保留，加空值等待后v2通过。Lab首轮末尾继承该已定位的脚本错误，重跑v2通过，不能将它当站点错误隐去。

保留{v['retained_png']}PNG，实际看{v['actually_viewed']}，其中{v['accepted_viewed']}作为有效视觉证据，其余归档或诊断。Chrome两张节点图仅诊断，一张被固定导航遮挡；Lab390底部v2未完整拍到结果区，v3定位结果并等几何及绘制后补拍，B/2/否、限制与恢复按钮均可读。搜索v2复用三个截图文件名，保留的是最终v2图，不声称首轮搜索图仍存在。逐图SHA与观察见visual-review.json。

只复看此前已读报告原图8/12/19/20页：std平方根与CISPO停止梯度、0.7/0.3复合奖励、表2的27→35与26→36、P2的oracle6与自选2。继承71文本/37原页及12完整输出和10题有限核验，不增加全文、Datawhale或比赛重评信用。

Lab144136文件、Lab14357文件、原1300缓存与5+10来源锁保持。短神经运行仍是前批两题16候选/66请求，34447逻辑预算token与196058上下文位置分开，0有效证明；不改成能力成功。旧B试听只适用于原材料。0新模型/GPU/生成API/权重/费用/依赖/代理/上游下载。

两次专用浏览器均关闭；4205核PID后主动停止，子进程4294967295及终端1原因明确。维护历史字节保持，旧受阻临时目录不动。下一先核MiniMax既定范围和剩余缺口，再推进其他家族/多模态/Datawhale与整书验收公开；完整训练/GPU不新增强制实跑。
'''
writes[R/'research/reading/maxproof-formal-v1.md']=reading_text.encode()
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
note='''

> **最新续作定位（MaxProof/Lab144正式集成完成本批）**：2026-10-23，Goal active，父3ef6366c。papers/maxproof与labs/proof-population两正式页/两个原创交互/128下载资产完成本地验收；正式316内容+7导航（180课程/35模型/45带读/55实验/1资源）。两页各8节6答案、6严格式、完整八节CPU至8GPU设计。详reading/maxproof-formal-v1.md与maxproof-formal-acceptance-v1.json。
>
> **实际核验**：331测试/一构建；独立432概率+243选择及全部DOM状态，16明暗布局/4大字号视口、12答案/7互链/5实际复制/三搜索首位、收藏与4000→4000恢复。662链接/451路径，实际1615358B/121成员ZIP同原包。截图范围与脚本挂载时序失败/修复保留；移动结果区另定点补拍。
>
> **范围与下一步**：先核MiniMax已批准范围与剩余缺口，再其余家族/多模态/Datawhale/整书验收公开。Lab144136/旧Lab14357/原1300缓存/5+10源锁保持；只复看原图8/12/19/20，不新增阅读信用。0新模型/GPU/生成API/依赖/费用/代理；在线/P/R GPU仍扩展设计，完整训练/GPU可选。旧B不转移、受阻目录不碰，浏览器关闭且预览核PID停，持续私有备份，未公开/Pages/complete。
>
'''
p=R/'HANDOFF.md';raw=p.read_bytes();pos=raw.index(b'\n')+1;addition=note.replace('\n','\r\n').encode();writes[p]=raw[:pos]+addition+raw[pos:];assert writes[p].replace(addition,b'',1)==raw
tail=hashlib.sha256(writes[p][-12558:]).hexdigest();assert tail=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
p=R/'research/implementation-log.md';writes[p]=p.read_bytes()+('\n\n## 2026-10-23 MaxProof/Lab144正式集成\n'+note.replace('> **','**').replace('\n>\n','\n\n')).replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';raw=p.read_bytes();pos=raw.index(b'\n')+1;addition='\r\n> 2026-10-23续更：MaxProof/Lab144两正式页、两交互与128资产本地验收完成；正式316+7，331测试/一构建、675DOM状态、搜索/书签/下载通过。下一核MiniMax既定范围与缺口，再其他家族/多模态/Datawhale和整书验收公开。在线/P/R GPU保持扩展设计，完整训练/GPU可选；详reading/maxproof-formal-v1.md。\r\n'.encode();writes[p]=raw[:pos]+addition+raw[pos:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';start=s.rfind('{',0,s.index('"family": "MiniMax"'));obj,n=json.JSONDecoder().raw_decode(s[start:]);end=start+n
entry=next(x for x in obj['entries'] if x['name']=='MaxProof');entry.update({'state':'MaxProof_Lab144_formal_pages_interactions_downloads_local_acceptance_done_family_incomplete','reading':'reading/maxproof-formal-v1.md','acceptance':'maxproof-formal-acceptance-v1.json','formal_integration':True,'formal_pages':['../docs/zh-cn/papers/maxproof.md','../docs/zh-cn/labs/proof-population.md'],'lab144_complete':True,'lab144_scope':'Bounded CPU implementation/local site acceptance andfulltraining/GPU design;online/P/R GPU adapters design-only;notclaim ofmodelcapability','formal_scope':'Two8section6answer pages,two widgets,128assets,331tests,onebuild,675DOMstates andactual local browser/download','next':'Reconcile approved MiniMax family scope andknown gaps,then otherfamilies/multimodal/Datawhale/fullbook acceptance'})
obj['state']='MiniMax_text_multimodal_MaxProof_formal_done_family_scope_reconciliation_remaining';obj['next']='核对MiniMax已批准范围与现有正式覆盖/真实阅读/已知缺口，再推进其他家族、多模态、Datawhale和整书验收公开。';obj['last_checked']='2026-10-23';obj['reading_records'].append('reading/maxproof-formal-v1.md')
lines=json.dumps(obj,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+''.join(nl+'    '+x for x in lines[1:]);new=s[:start]+replacement+s[end:];assert new[:start]==s[:start] and new[start+len(replacement):]==s[end:];json.loads(new);writes[p]=new.encode()
writes[D/'maintenance-preservation.json']=pack({'HANDOFF_first_LF_insertion':True,'HANDOFF_historical_tail_bytes':12558,'HANDOFF_historical_tail_sha256':tail,'implementation_log_prefix_unchanged':True,'non_MiniMax_bytes_unchanged':True,'old_cache_files_verified':1300,'Lab144_files_verified':136,'Lab143_files_verified':57,'five_backlink_original_bytes_preserved':True,'old_catalog_entries_unchanged':True})
for p,raw in writes.items():assert not p.exists() or p.relative_to(R).as_posix() in maintenance
for p,raw in writes.items():p.write_bytes(raw)
print({'passed':True,'content':316,'tests':331,'assets':128,'source_lock_files':len(source_paths),'goal':'active'})
