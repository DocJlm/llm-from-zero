from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[1];D=R/'research/glm-next-formal-v1'
def read(p):return json.loads(p.read_bytes())
def save(p,v):
 assert not p.exists(),p
 p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def sha(b):return hashlib.sha256(b).hexdigest()
browser=read(D/'browser-summary.json');visual=read(D/'visual-review.json')
assert browser['passed'] and browser['interaction_states']==30 and browser['numeric_checks']==532 and browser['condition_checks']==108
assert visual['viewed_count']==40 and visual['accepted_count']==39 and visual['accepted_final_images']==browser['screenshots']
for row in visual['actually_viewed_final_v2_images']:assert sha((R/row['path']).read_bytes())==row['sha256']
for row in read(D/'original-lab-lock.json'):assert sha((R/row['path']).read_bytes())==row['sha256']
static=read(D/'static-v1.json');assert static['passed'] and static['content']==288
for row in static['pages']:assert sha((R/row['path']).read_bytes())==row['sha256']
assert len(read(R/'docs/.vitepress/theme/data/catalog.json'))==295
tests=read(D/'tests-v1-result.json');assert tests['exit_code']==0 and '# pass 287' in (D/'tests-v1.log').read_text(encoding='utf-8')
builds=[read(D/f'build-v{i}-result.json') for i in (1,2)];assert all(x['exit_code']==0 for x in builds)
package=read(D/'package-v1.json');check=read(D/'package-check-v1.json')
assert check['all_original_members_unchanged'] and check['result_byte_identical'] and all(x['returncode']==x['expected'] for x in check['commands'])
assert sha((R/package['archive']).read_bytes())==package['sha256']==browser['download_sha256']
math=read(D/'indexcache-math-v1.json');assert math['backward_calls']==48 and math['finite_difference_components']==144
assert sha((D/'check-indexcache-math.py').read_bytes())==math['script_sha256']
manifest=read(R/'research/manifests/indexcache-primary-v1.json');assert len(manifest['sources'])==3 and all(s['status']==200 for s in manifest['sources'])
cache=read(D/'indexcache-cache-inventory.json');assert len(cache)==73
for x in cache:assert sha((R/x['path']).read_bytes())==x['sha256']
assert len((R/'research/reading/indexcache-v1-pages.jsonl').read_text(encoding='utf-8').splitlines())==18
primary=read(D/'indexcache-reading-summary.json');assert primary['pages_read']==18 and len(primary['original_page_pngs_viewed'])==13
assert subprocess.check_output(['git','check-ignore','.references/indexcache-primary-v1/paper.pdf'],cwd=R).strip()
assert "Browser 'glmnextformal' closed" in (D/'browser-close-final.log').read_text(encoding='utf-8')
port=subprocess.run(['powershell','-NoProfile','-Command','$n = @(Get-NetTCPConnection -LocalPort 4198 -State Listen -ErrorAction SilentlyContinue).Count; Write-Output $n; exit 0'],capture_output=True,text=True)
assert port.returncode==0 and port.stdout.strip()=='0',port.stdout
cleanup={'browser_closed':True,'browser_session':'glmnextformal','port_4198_not_listening':True,'preview_session':54676,'preview_ctrl_c_terminal_exit_code':1,'pending_build_cpu_browser_commands':False}
save(D/'cleanup.json',cleanup)
source_paths=[x['path'] for x in static['pages']]+['docs/.vitepress/theme/components/IndexReuseLab.vue','docs/.vitepress/theme/components/RejectionSamplingLab.vue','docs/.vitepress/theme/utils/index-reuse.mjs','docs/.vitepress/theme/utils/rejection-sampling.mjs','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','tests/index-reuse.test.mjs','tests/rejection-sampling.test.mjs']
save(D/'final-ui-source-lock.json',[{'path':p,'sha256':sha((R/p).read_bytes())} for p in source_paths])
acceptance={'scope':'GLM5.1/5.2, Bebop three formal pages, IndexCache primary reading, two components/three modes and Lab132 package bounded acceptance',
 'parent_commit':'9e4ddc3dbd9bf4501e751715b83df4bc374efce1','static':static,'tests':{'passed':287,'new_tests':10,'command':tests,'timing':'full tests before scoped table/per-field UI fixes; final browser checks after both fixes'},
 'builds':builds,'browser_summary':'glm-next-formal-v1/browser-summary.json','visual_review':'glm-next-formal-v1/visual-review.json',
 'final_screenshots_viewed':40,'accepted_final_screenshots':39,'excluded_wrong_position_screenshots':1,'interaction_states':30,'numeric_checks':532,'condition_checks':108,
 'primary_reading':primary,'acquisition_manifest':'manifests/indexcache-primary-v1.json','read_state_note':'acquisition manifest preserves not_read at acquisition; final read state is in reading/indexcache-primary-v1.md and per-page ledger',
 'cached_upstream_files':73,'cached_upstream_files_staged':False,'package':package,'package_check':check,'scientific_originals_unchanged':5,
 'new_original_CPU_autograd_backward_calls':243,'new_original_CPU_vector_updates':193,'new_finite_difference_components':720,
 'indexcache_math':{'KL_cases':24,'backwards':48,'finite_differences':144,'DP_comparisons':18,'illustrative_patterns':128,'script_sha256':math['script_sha256'],'result_sha256':sha((D/'indexcache-math-v1.json').read_bytes())},
 'model_forward':0,'model_training':0,'tokenizer_calls':0,'random_rollouts':0,'upstream_code_execution':0,'GPU_calls':0,'fees':0,'new_dependencies':0,'new_agents':0,
 'training_design_status':'512 keys,3432 parameters,4 losses x3 seeds,1024 updates per run,28704768 node presentations: design only; trainer not implemented',
 'known_limitations':['model title query target ranks second','existing mobile progress badge can overlap a small part of a bottom line','existing build chunk size warning retained','no full-edition acceptance or public-site verification'],
 'public_release':False,'full_edition_acceptance':False,'goal_status':'active','cleanup':cleanup}
save(R/'research/glm-next-formal-acceptance-v1.json',acceptance)
note=f'''# GLM5.1/5.2、Bebop与IndexCache正式批

2026-10-22，父9e4ddc3d。新增模型/带读各8节6答案，实验6节，带读4公式。两个同步组件提供索引复用、拒绝后概率校正、条件草稿链三模式，在三页放置五实例。四处主线/前代回链与三个栏目导航已接。当前180课程/26模型/38带读/43实验/1资源=288内容，加7导航共295；这是本批有界验收，整书尚未验收完成。

## 新读与沿用范围

IndexCache2603.12201v1的18页印刷文字实际读完，13页PNG实际查看（1—10、16—18）；4编号图、2未编号图、5表、1编号算法连同公式核读。3来源HTTP200、73缓存文件校验；上游PDF/图片不提交，许可为arXiv非独占分发，不是CC-BY。采集manifest保留当时not_read，最终读态见[indexcache记录](indexcache-primary-v1.md)及逐页JSONL。其余引用书目未因此获得全文阅读信用。

Bebop30页、两官方博客和32文件区段沿[此前研究](glm-next-primary-v1.md)，不重复计新全文；Datawhale旧3篇也只沿用。GLM5.1视频、未映射15图以及后续版本仍待处理。

正式正文用具体任务解释长时间优化预算、索引复用和草稿校正；保留数据口径、版本差异及未知，不把概率例子写成语言模型性能。IndexCache比较不同负载，不把减少索引层比例当系统同比加速；固定目标的平均KL梯度等价，不宣称两个loss数值相同。

## 实验与网页核对

原创IndexCache CPU检查24组双目标共48反向、144有限差分；18个小动态规划与穷举对照，另128八层布局参考。JS静态比对2048标量。它们是局部分布/标量示意，不是模型训练。

Lab132原5文件SHA未变。包21成员、{package['bytes']}B，SHA {package['sha256']}；只在包内README调整链接，保留计算与设计原件。仓库外中文空格路径实际1成功2预期拒绝，新增195反向、193向量更新、576有限差分；结果与原参考同SHA。合计本批243反向、193向量更新、720有限差分，不把上批运行重复计入。本包不宣称是完整离线站点。

全站287测试（新增10）通过；之后只修组件内表格宽度及逐字段无效标记，最终浏览器另核。三页结构、26正文链接、9下载资产、原件与目录检查通过。两构建退出0，用时{builds[0]['elapsed_seconds']:.3f}/{builds[1]['elapsed_seconds']:.3f}秒，既有大chunk提示保留。

最终浏览器30状态（24有效、6拒绝）、532显示数值、108条件通过；包括四种索引布局、六种概率例子与非法输入、条件均值/旧bonus错误独立开关、复位、桌面全列、移动端键盘横滚。12展开答案、4公式、22px字号、5000px书签恢复、收藏库、回车回顶完成。三搜索有对应结果，目标排名1/2/1；论文第6节跨页跳转落y123.5625。

最终40PNG逐张实看，其中旧model-heading误拍到恢复的第8节，排除；重新等导航稳定并核h1边界后另拍model-heading-v2。有效39图覆盖桌面1365、手机390浅色/320深色、公式、答案、下载、阅读与搜索。既有手机浮动进度圈可能压住底部少量正文，不把本批验收当全站无缺陷；整体性能/可用性仍在总验收范围内。

9个HTTP资产和真实下载ZIP均同SHA。最终247本地响应均200/304，无页面异常及控制台错误/警告；唯一ZIP导航ERR_ABORTED在成功下载并核SHA后分类，原始事件保留。其他未解释失败0。

## 过程、收尾与继续范围

初轮表格受全局单元格100px最小宽约束，569px容器内形成601px宽，改为组件内min-width0、保留表min-width520和移动横滚。无效p不再把有效q同时标红。初轮20图与代码保存，实际看12图，不与最终覆盖累加。

搜索首轮脚本要求第一结果必须匹配而超时；真实模型标题排第二。改为查全部结果并记录排名，未改搜索产品代码。初轮错位截图及失败日志保留，详[过程记录](../glm-next-formal-v1/verification-history.md)。

无新模型前向/训练/分词/随机rollout/上游执行/GPU/费用/依赖/代理。512任务键、3432参数、12run与28704768节点呈现仍设计，训练器未实现。B音频完整听核沿用户确认。

浏览器glmnextformal已关、预览停止且4198无监听，构建/CPU/CLI无待poll。首LF交接插入、历史尾12558B、实施日志原前缀受保护；持续私有commit/push。下一继续GLM5.3/Flash及全家族、多模态、Datawhale正文/Notebook/练习/媒体，保留全书覆盖、性能、许可与发布验证；未公开、未启Pages，Goal active。
'''
(R/'research/reading/glm-next-formal-v1.md').write_bytes(note.encode())
history='''

- 最终构建334.842305秒退出0；最终30状态532数值108条件，不与初轮重复累加。247响应均200/304、无页面/控制台错误警告；唯一ZIP导航ERR_ABORTED由真实下载SHA一致后分类，保留原始事件。
- 首轮搜索脚本误要求目标为第一结果。草稿查询已过，GLM标题实际第二所以超时；search-inspect-final.log保留结果。改核任一匹配并记录排名1/2/1，最终第6节落y123.5625；未改产品搜索代码。
- 初版model-heading因恢复阅读位置拍到第8节，保留但排除；后续等导航稳定、回顶并核h1边界，model-heading-v2的y218准确。最终40图全实看39有效；首次工具输出被截断的四图随后重新实际打开，不提前计信用。
- 最终九HTTP资产/真实ZIP SHA一致，22px/5000px书签/收藏/回车回顶完成。浏览器已关，预览Ctrl-C终态1且4198无监听，无待poll。
- 采集manifest短暂补读态后恢复原字节，保持已打包证据一致；最终读态在阅读笔记/逐页台账，不把采集时not_read当最终未读。
- 收尾脚本首次外层JS字符串含未转义反引号，解析失败未执行；重新生成后才运行，无部分维护写入。
'''
p=D/'verification-history.md';p.write_bytes(p.read_bytes()+history.encode())
names=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in names:assert (R/name).read_bytes()==(D/'before'/name).read_bytes(),name
latest=f'''
> **最新续作定位（GLM5.1/5.2、Bebop正式批与IndexCache）**：2026-10-22，Goal active，父9e4ddc3d。三正式页、两组件三模式/五实例、Lab132便携包完成本批有界验收。现180课程/26模型/38带读/43实验/1资源=288内容+7导航。见research/reading/glm-next-formal-v1.md与glm-next-formal-acceptance-v1.json。
>
> **阅读与实证**：IndexCache18页文字/13页PNG、4编号图2额外图5表1算法读完；原Bebop/两博客/32文件与Datawhale旧读态不重复计。新增CPU共243反向/193向量更新/720FD，0语言模型/随机rollout/GPU/费用/依赖/代理；12run/28704768节点仍设计。
>
> **网页与包**：287测试，两build终态0；最终30状态532数值108条件、12答案4公式、字号/5000px书签/收藏/键盘/3搜索及第6节落点通过。40最终图实看、排除错位首图1张，有效39。21成员120839B包/九HTTP资产/真实下载同SHA {package['sha256']}，原Lab132五文件未变，仓库外1成功2拒绝。
>
> **直接下一步**：GLM5.3/Flash、5.1视频/15未映射图、其他全家族/多模态/全体Datawhale正文Notebook练习媒体与全书覆盖/性能/许可/上线验收继续，不缩减范围。B完整听核沿确认。IndexCache采集manifest保留当时not_read，最终读态以阅读台账为准。
>
> **收尾**：glmnextformal已关，预览停止4198无监听，无构建/CPU/浏览器待poll；首LF/历史尾12558B/日志前缀保留。持续私有commit/push，首版完整前不公开、不启Pages、不标complete。
>
'''
p=R/'HANDOFF.md';old=p.read_bytes();n=old.index(b'\n')+1;add=latest.replace('\n','\r\n').encode();p.write_bytes(old[:n]+add+old[n:])
assert p.read_bytes()[n+len(add):]==old[n:] and sha(p.read_bytes()[-12558:])=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
p=R/'research/implementation-log.md';old=p.read_bytes()
log='''

## 2026-10-22 GLM5.1/5.2与Bebop正式页、IndexCache全文与Lab132包

父9e4ddc3d。新读IndexCache18页文字/13页PNG，来源/许可/逐页观察和原计算记录完整。两正式长文各8节6答案、实验6节、4公式、两组件三模式五实例、四回链接好；目录288内容+7导航。旧Bebop/博客/32文件范围沿用，不重复计全文。

原Lab132五文件未变；21成员120839B包在仓库外1成功2拒绝，九HTTP资产/真实下载SHA一致。本批数学与包运行合243反向/193向量更新/720FD；无模型/分词/随机rollout/GPU/费用/依赖/新代理，全部训练仍为设计。

287测试，两构建终态0，最终30状态532数值108条件、12答案4公式/阅读设置/5000px书签/收藏/键盘/三搜索第6节落点；40最终图实看39有效。修组件内表最小宽与逐字段无效标记。模型搜索排第二，首轮脚本误要求第一致超时，改核匹配/记实际排序；首标题截图恢复到第8节，保留排除并另拍准确h1。原始失败记录保留，未伪报首轮全过。

详reading/glm-next-formal-v1.md与glm-next-formal-acceptance-v1.json。浏览器/预览关闭，4198无监听，无待poll。首LF/12558B尾/日志前缀保护，B听核沿确认；下一5.3/Flash及全部其余范围，持续私有备份，Goal active，不公开半成品。
'''
p.write_bytes(old+log.replace('\n','\r\n').encode());assert p.read_bytes().startswith(old)
p=R/'research/first-edition-remaining-20261021.md';old=p.read_bytes();n=old.index(b'\n')+1
add='\r\n> 2026-10-22续更：GLM5.1/5.2与Bebop三正式页、IndexCache18页全文、Lab132包完成本批有界验收；现288内容+7导航、287测试、39有效最终图。下一5.3/Flash及全家族/多模态/Datawhale正文Notebook练习媒体与整书验收，以下早期计数/下一步为历史，以reading/glm-next-formal-v1.md和本条为准。\r\n'.encode()
p.write_bytes(old[:n]+add+old[n:]);assert p.read_bytes()[n+len(add):]==old[n:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';start=s.rfind('{',0,s.index('"family": "GLM"'));obj,length=json.JSONDecoder().raw_decode(s[start:]);end=start+length
entry=next(e for e in obj['entries'] if e['name']=='GLM-5.1/5.2 and Bebop selected primary research')
entry.update(state='primary_scopes_preserved_IndexCache_full_read_three_formal_pages_interactions_lab132_package_bounded_acceptance_done',formal_pages=[x['path'] for x in static['pages']],formal_acceptance='glm-next-formal-acceptance-v1.json',indexcache_reading='reading/indexcache-primary-v1.md',pending='GLM5.1 video and unreviewed linked media;unmapped Datawhale15 images;5.3/Flash;family and full-edition acceptance')
obj['state']='selected_GLM51_GLM52_Bebop_IndexCache_formal_topics_done_later_modern_and_media_incomplete'
obj['next']='GLM5.3/Flash原文与研究，GLM5.1视频/15未映射图、GLMV完整processor/媒体；其他全家族、多模态、Datawhale正文Notebook练习媒体及整书覆盖/性能/许可/公开验证继续。'
obj['reading_records']+=['reading/indexcache-primary-v1.md','reading/indexcache-v1-pages.jsonl','reading/glm-next-formal-v1.md']
lines=json.dumps(obj,ensure_ascii=False,indent=2).splitlines();rep=nl.join([lines[0]]+['    '+x for x in lines[1:]])
p.write_bytes((s[:start]+rep+s[end:]).encode());assert p.read_bytes().startswith(s[:start].encode()) and p.read_bytes().endswith(s[end:].encode())
save(D/'maintenance-preservation.json',{'handoff_historical_tail_sha256':sha((R/'HANDOFF.md').read_bytes()[-12558:]),'handoff_old_bytes_preserved_after_first_LF_insertion':True,'implementation_old_prefix_preserved':True,'inbox_outside_GLM_object_preserved':True,'remaining_old_bytes_preserved_after_first_LF_insertion':True})
print(json.dumps({'accepted_bounded_scope':True,'content':288,'navigation':7,'tests':287,'valid_final_images':39,'goal':'active'}))
