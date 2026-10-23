from pathlib import Path
import ast,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
def record(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
assert parent==read(D/'start.json')['parent_commit']=='ffd20b6065f4676bf7584c61e0a09500ad787ce6'
assert not (R/'research/minimax-h3-formal-acceptance-v1.json').exists()
content=read(D/'content-check-v1.json');assets=read(D/'asset-check.json');browser=read(D/'browser-final-v2.json');visual=read(D/'visual-review.json');http=read(D/'http-check-v1.json');download=read(D/'download-check.json')
assert all(x['passed'] for x in [content,assets,browser,visual,http,download])
assert content['content']==310 and content['navigation']==7 and content['strict_display_formulas']==3
assert all(x['sections']==8 and x['answers']==6 and sha(R/x['path'])==x['sha256'] for x in content['new_pages'])
assert assets['assets']==171 and assets['checksums']==170 and assets['Lab141_files_unchanged']==166
assert browser['layout_states']==48 and browser['budget_states']==3 and browser['keyboard_schedule_states']==6 and browser['invalid_inputs']==2
assert browser['search_ranks']==[1,1,1] and browser['bookmark_before']==browser['bookmark_restored']==4000
assert browser['crosslinks_clicked']==6 and browser['copied_command_blocks']==4 and not browser['errors'] and not browser['console'] and not browser['unexpected_failed_requests']
assert visual['captured']==34 and visual['actually_viewed']==24 and visual['valid_viewed']==23
for row in visual['files']+read(D/'published-assets.json'):assert sha(R/row['path'])==row['sha256']
assert http['new_page_link_checks']==649 and http['unique_HTTP_paths']==488
for label in ['integrate-v1','content-v1','tests-v1','build-v1','assets-v1','http-v1']:
    assert read(D/(label+'.status.json'))['exit_code']==0
assert '# tests 317' in (D/'tests-v1.log').read_text(encoding='utf8') and '# fail 0' in (D/'tests-v1.log').read_text(encoding='utf8')
assert read(D/'preview-shutdown.json')['stopped'] and read(D/'preview-status.json')['exit_code']==4294967295
assert "Browser 'minimaxh3' closed" in (D/'browser-close.log').read_text(encoding='utf8')
assert read(D/'browser-group-core.json')[0]['exit_code']==1
for name in ['core','tools','reading']:assert all(x['exit_code']==0 for x in read(D/('browser-group-'+name+'-v2.json')))
assert 'SyntaxError' in (D/'browser-start.log').read_text(encoding='utf8')

# Confirm exact original bytes remain around each permitted backlink insertion.
tree=ast.parse((D/'integrate.py').read_text(encoding='utf8'))
notes=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='notes' for t in n.targets))
backlink_checks=[]
for rel,note in notes.items():
    p=R/'docs/zh-cn'/rel;before=(D/'before'/p.relative_to(R)).read_bytes();after=p.read_bytes();nl=b'\r\n' if b'\r\n' in before else b'\n';addition=nl+note.encode()+nl
    assert after.count(addition)==1 and after.replace(addition,b'',1)==before
    backlink_checks.append({'path':p.relative_to(R).as_posix(),'original_bytes_preserved':True})
before=(D/'before/docs/.vitepress/theme/index.js').read_bytes();after=(R/'docs/.vitepress/theme/index.js').read_bytes();nl=b'\r\n' if b'\r\n' in before else b'\n'
for line in ["import AvReferenceLab from './components/AvReferenceLab.vue'","import AvClockLab from './components/AvClockLab.vue'","    app.component('AvReferenceLab', AvReferenceLab)","    app.component('AvClockLab', AvClockLab)"]:
    addition=nl+line.encode();assert after.count(addition)==1;after=after.replace(addition,b'',1)
assert after==before
for row in read(R/'research/av-layout-lab-v1/lab-file-index.json'):assert sha(R/row['path'])==row['sha256']
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','labs'],cwd=R).strip()
source_paths=[x['path'] for x in content['new_pages']]+[x['path'] for x in read(D/'published-assets.json')]+['docs/.vitepress/theme/components/AvReferenceLab.vue','docs/.vitepress/theme/components/AvClockLab.vue','docs/.vitepress/theme/utils/av-layout.mjs','tests/av-layout.test.mjs','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json']+['docs/zh-cn/'+p for p in notes]
locks=[record(R/p) for p in source_paths]
accept={'date':'2026-10-23','parent_commit':parent,'goal':'active','previous_goal_turn':'progress','scope':'H3 and Lab141 formal pages,two original widgets,downloads and bounded local website acceptance','formal_content':310,'navigation':7,'content_counts':content['counts'],'new_pages':content['new_pages'],'full_design_nested_sections':8,'strict_display_formulas':3,'widgets':['AvReferenceLab','AvClockLab'],'arithmetic_reference':{'layouts':48,'frame_canvas_cases':1200,'schedule_positions':35},'tests':317,'builds_passed':1,'build_warning':'Existing large-chunk warning retained; no build error','browser':browser,'visual':{k:visual[k] for k in ['captured','actually_viewed','valid_viewed','retained_unviewed','invalid_viewed']},'assets':171,'checksum_entries':170,'HTTP_links':649,'unique_HTTP_paths':488,'actual_browser_download':download,'failures_preserved':[{'evidence':'minimax-h3-formal-v1/browser-start.log','reason':'Windows multiline command argument failed before audit script execution','repair':'Use documented playwright-cli run-code --filename; original runner retained'},{'evidence':'output/playwright/minimax-h3-formal/original-material-390.png','reason':'Post-reload80ms bookmark restoration changed capture position','repair':'Visible image bounding boxes checked before/after replacement screenshot; original excluded'}],'old_cache':assets['old_cache'],'Lab141_files_unchanged':166,'backlink_original_bytes_preserved':backlink_checks,'new_model_forwards':0,'new_backwards':0,'new_optimizer_updates':0,'new_generation':0,'GPU_DDP_runs':0,'generation_API_calls':0,'weights_downloaded':0,'cloud_fees':0,'new_dependencies':0,'new_agents':0,'new_upstream_full_read_credit':0,'new_Datawhale_credit':0,'new_audio_listening':False,'user_B_audio_confirmation_preserved':True,'all_started_commands_terminal':True,'dedicated_browser_closed':True,'owned_preview_stopped':True,'preview_nonzero_exit_reason':'Owned PID identity checked then deliberately stopped after acceptance','old_policy_blocked_temp_directories_unchanged':True,'public_release':False,'full_edition_acceptance':False,'next':['Music3 fixed model card/config/source/audio evidence;then Speech and MaxProof','Other model families,multimodal directions,Datawhale and full-book acceptance/public release','Fulltraining/GPU remain optional execution of complete experiment designs']}
writes={R/'research/minimax-h3-formal-acceptance-v1.json':pack(accept),D/'final-source-lock.json':pack(locks),D/'backlink-byte-check.json':pack(backlink_checks),R/'research/manifests/minimax-h3-formal-v1.json':pack({'date':'2026-10-23','parent_commit':parent,'formal_pages':content['new_pages'],'source_lock':'../minimax-h3-formal-v1/final-source-lock.json','assets':'../minimax-h3-formal-v1/published-assets.json','actual_reading':'../reading/minimax-h3-formal-v1.md','source_reading_inherited':['../reading/minimax-h3-primary-v1.md','../reading/av-layout-lab-v1.md'],'package_download':download,'new_upstream_sources':0})}
reading='''# H3与Lab141正式集成：验收范围

2026-10-23，父ffd20b6065f4676bf7584c61e0a09500ad787ce6，上一Goal轮为progress。本批新增models/minimax-h3和labs/av-layout两正式页；正式310内容+7导航，180课程/33模型/44带读/52实验/1资源。Goal保持active。

## 内容与互链

H3从同一张小车图片的首帧/外观参考两种角色开始，区分Hailuo02 NCR历史、托管Context-IR/2K与开放Base、Qwen语义/视觉VAE/双声道编码、17n+5帧对齐、位置时钟和双模态调度。Lab141保留原创192世界/768配对请求、数据与梯度/恢复证据，并把完整8节CPU至8GPU设计放入正文。两页各8节6答案，3展示公式严格KaTeX渲染。三个主线课、M3专题和两个导航新增互链，原文件其余字节保持。

原阅读证据继承minimax-h3-primary-v1与av-layout-lab-v1，不把本批接入网站或重复查看项目代码计成新增上游通读/Datawhale信用。新WAV仍未实际听辨，旧B音频用户确认不转移到H3/Lab141。完整3000步三seed、真实H3生成和GPU为实验设计的可选执行，不额外变成发布门槛。

## 两个原创交互

AvReferenceLab显示每段序列行号、起点、参考/目标、左右声道，实际切换素材顺序、视频声轨及目标形状。相同素材换序保持总长，却改变编号与参考位置；总位置原点23不等于23秒。AvClockLab分别展示请求帧、对齐帧/潜在帧、实际播放秒数、端口接受/拒绝、明确100条件行假设的状态字节，以及视频shift12/音频shift3的网格。终点不调用主干；双调度器不把19调用翻倍。

JavaScript计算与独立Python packed rows及有理数sigma核对：48布局、1200帧/画布组合、35调度位置；另有非法类型/范围拒绝。当前317测试全部通过，一次生产构建通过，原有大chunk警告保留。没有新增模型运行、GPU、API、权重、费用或依赖。

## 实际浏览器与下载

本轮专用minimaxh3浏览器和4203预览。真实UI48布局逐行/编号核对，3帧数边界、2非法输入、6键盘调度端点通过；两页12答案打开、3公式、实验8内节、六条互链点击通过。1365/390/320及320深色共14布局场景，补8个中段/素材/设计视口。窄屏代码和公式键盘横向滚动、表格横向滚轮通过；4个bash块的真实剪贴板内容一致。

搜索MiniMax H3、Lab141、十秒视频为什么均第1个匹配目标；第三项点击准确到#frame-alignment，顶部123.625px。字号22px、收藏、阅读位置4000→4000px恢复、键盘回顶与“我的阅读”可用。无浏览器错误或警告；ZIP下载触发的net::ERR_ABORTED是下载接管导航，另核下载成功。

171本地下载资产/170SHA、649链接/488唯一路径实际HTTP通过。浏览器真正下载583872B/165成员ZIP，SHA256 ba2fa5498043515f191bc05c4db43e02ee0e2f2d36f94d2824676fe8d3b93273等于前批原包。前批包外7命令/140同字节证据继续适用，不重复跑模型或虚增训练次数。

34PNG截图中实际看24张，23张可作视觉证据；10张只归档。original-material-390.png在重载后的80ms阅读恢复期间截到了前文，不能证明素材显示；保留原图，v2实际检查图像加载与截图前后边界，实看了正确接触表。截图清单、SHA与逐图状态见visual-review.json。

## 工具失败与收尾

首次browser-start多行文本经Windows命令参数传输触发SyntaxError，未进入审计脚本。使用CLI帮助明确支持的run-code --filename后通过；原日志、原runner和失败group记录保留。第二项是上述截图位置竞争；两者都是验收工具问题，本站搜索/书签实现未修改，未隐去失败。

原Lab141共166文件和1024来源缓存SHA保持；无新增上游快照、权重或依赖进入提交。专用浏览器已关闭，4203预览核PID/命令后主动停止，非零终态是计划内关闭，所有工具进程已终态。旧策略拒绝删除的临时目录未触碰。HANDOFF首LF/12558字节历史尾、implementation-log前缀、MiniMax对象外字节保护。

下一继续Music3固定模型卡/配置/采用源码和音频证据，随后Speech/MaxProof、其他家族/多模态/Datawhale与整书验收公开。本批仅完成这两页的本地集成验收，持续私有备份；没有公开仓库、启用Pages或标记完整首版完成。
'''
writes[R/'research/reading/minimax-h3-formal-v1.md']=reading.encode()
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for p in maintenance:assert (R/p).read_bytes()==(D/'before'/p).read_bytes()
note='''

> **最新续作定位（H3/Lab141正式集成）**：2026-10-23，Goal active，父ffd20b60。models/minimax-h3、labs/av-layout两正式页及两个原创序列/双时钟交互完成本批本地验收；正式310内容+7导航（180课程/33模型/44带读/52实验/1资源）。两页各8节6答案、3公式，实验完整8节CPU至8GPU设计在正文。详reading/minimax-h3-formal-v1.md与minimax-h3-formal-acceptance-v1.json。
>
> **实际检查**：317测试/一次构建通过；48布局/1200帧画布/35调度独立参考。浏览器48布局逐行、3帧边界/2非法输入/6键盘端点、14响应式+8补充视口、12答案/3公式、6互链与4命令复制通过。22px字号、收藏与4000→4000px恢复；三个搜索均第1匹配，章节定位#frame-alignment。171资产/170SHA、649链接/488路径，真实下载583872B/165成员原ZIP一致。
>
> **证据范围与失败**：34图实看24，23有效，10仅归档；1素材截图被重载80ms书签恢复打断，保留并补v2正确实看。首次Windows多行参数导致审计SyntaxError，改CLI --filename通过，原runner/log保留；站点搜索/书签实现未改。0新模型前反向/更新/生成/GPU/API/费用/依赖/代理/上游通读/Datawhale信用，新WAV未听，B旧确认沿用。
>
> **下一步与收尾**：继续Music3固定模型卡/配置/采用源码及音频证据，随后Speech/MaxProof、其他家族/多模态/Datawhale和整书验收公开。原166Lab141/1024缓存SHA保持；专用浏览器已关，4203核PID后停，非零为主动关闭，所有命令终态。维护首LF/历史尾/日志前缀/非MiniMax字节保护；旧策略拒绝目录不触碰，持续私有commit/push，完整训练/GPU不新增强制实跑，未公开/Pages/complete。
>
'''
p=R/'HANDOFF.md';raw=p.read_bytes();i=raw.index(b'\n')+1;writes[p]=raw[:i]+note.replace('\n','\r\n').encode()+raw[i:]
tail=hashlib.sha256(writes[p][-12558:]).hexdigest();assert tail=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
log='''

## 2026-10-23 H3/Lab141正式集成与本地验收

父ffd20b60；两正式页/两个原创交互/171下载资产，正式310+7（180课程/33模型/44带读/52实验/1资源）；各8节6答案、3公式、实验完整8节设计。317测试与一次构建、48布局/1200帧画布/35调度参考通过。浏览器48布局、边界/非法/键盘、14响应式+8视口、12答案/3公式、6互链/4复制，22px字号和4000→4000px恢复、三搜索第1匹配通过。649链接/488路径/170SHA，真实583872B/165成员下载与原包一致。

34截图实际看24/有效23/10仅归档；原素材截图遇80ms书签恢复，排除并补v2。初次多行CLI参数SyntaxError保留，改--filename修复；网站搜索/书签未改。原166Lab141/1024缓存SHA保持，0新增模型运行/生成/GPU/API/费用/依赖/代理/上游通读/Datawhale信用，新WAV未听，B旧音频确认沿用。专用浏览器已关、4203核PID停且命令终态；维护字节保护和私有commit/push，旧策略拒绝目录原位不动。

下一Music3原文/配置/采用源码/音频证据，再Speech/MaxProof、其他家族/多模态/Datawhale和整书验收公开；完整训练/GPU仍完整设计不新增强制实跑，Goal active。详reading/minimax-h3-formal-v1.md。
'''
p=R/'research/implementation-log.md';writes[p]=p.read_bytes()+log.replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';raw=p.read_bytes();i=raw.index(b'\n')+1
note='\r\n> 2026-10-23续更：H3/Lab141两正式页、两个交互、171下载和本批本地验收完成，正式310+7；317测试/构建、浏览器/搜索/书签/移动与下载通过，工具参数失败和1张无效截图保留。下一Music3原文/配置/源码/音频，再Speech/MaxProof、其他家族/多模态/Datawhale和整书验收公开；完整训练/GPU不新增强制实跑。详reading/minimax-h3-formal-v1.md。\r\n';writes[p]=raw[:i]+note.encode()+raw[i:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';a=s.rfind('{',0,s.index('"family": "MiniMax"'));obj,n=json.JSONDecoder().raw_decode(s[a:]);end=a+n
entry=next(x for x in obj['entries'] if x['name']=='MiniMax-H3 and Hailuo02/2.3 history')
entry.update({'state':'H3_Lab141_formal_pages_interactions_downloads_local_acceptance_done_family_incomplete','reading':'reading/minimax-h3-formal-v1.md','acceptance':'minimax-h3-formal-acceptance-v1.json','formal_integration':True,'formal_pages':['../docs/zh-cn/models/minimax-h3.md','../docs/zh-cn/labs/av-layout.md'],'next':'Other MiniMax music/speech/proof research and full-family/book acceptance;full training/GPU optional','formal_scope':'Two8section6answer pages,two widgets,171assets,317tests,actual local browser;no H3 generation/audio listening'})
obj['state']='MiniMax_text_M3_MSA_H3_Lab141_formal_done_Music3_Speech_MaxProof_remainingfamily_pending';obj['next']='Music3固定模型卡/配置/采用源码与音频证据，随后Speech/MaxProof、其他家族/多模态/Datawhale和整书验收公开。';obj['reading_records'].append('reading/minimax-h3-formal-v1.md');obj['last_checked']='2026-10-23'
ls=json.dumps(obj,ensure_ascii=False,indent=2).splitlines();replacement=ls[0]+''.join(nl+'    '+x for x in ls[1:]);new=s[:a]+replacement+s[end:];assert new[:a]==s[:a] and new[a+len(replacement):]==s[end:];json.loads(new);writes[p]=new.encode()
writes[D/'maintenance-preservation.json']=pack({'HANDOFF_first_LF_insertion':True,'HANDOFF_historical_tail_bytes':12558,'HANDOFF_historical_tail_sha256':tail,'implementation_log_prefix_unchanged':True,'non_MiniMax_bytes_unchanged':True,'old_cache_files_verified':1024,'Lab141_files_verified':166,'backlink_original_bytes_preserved':True})
for p,raw in writes.items():assert not p.exists() or p.relative_to(R).as_posix() in maintenance;p.write_bytes(raw)
print(json.dumps({'passed':True,'formal_content':310,'navigation':7,'tests':317,'assets':171,'browser_acceptance':True,'goal':'active'}))
