from pathlib import Path
import ast,hashlib,json,subprocess,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']=='bf2512b165fd60688d0ffe6f13ac04cf7a75e7ba'
assert not (R/'research/minimax-music3-formal-acceptance-v1.json').exists()
c=read(D/'content-check-v1.json');a=read(D/'asset-check.json');b=read(D/'browser-final-v2.json');h=read(D/'http-check-v1.json');ref=read(D/'arithmetic-reference.json')
assert all(x['passed'] for x in [c,a,b,h])
assert c['content']==312 and c['navigation']==7 and c['strict_display_formulas']==3 and c['full_design_nested_sections']==8
assert all(x['sections']==8 and x['answers']==6 and sha(R/x['path'])==x['sha256'] for x in c['new_pages'])
assert a['assets']==59 and a['checksums']==58 and a['Lab142_files_unchanged']==52
assert sum(x['files_unchanged'] for x in a['old_cache'])==1056
assert len(ref['visibility'])==64 and len(ref['windows'])==502 and ref['window_control_combinations']==6024
assert b['visibility_states']==64 and b['window_state_count']==56 and b['invalid_inputs']==4 and b['responsive_scenes']==18 and b['extra_visual_scenes']==4
assert b['search_ranks']==[1,1,1] and b['bookmark_before']==b['bookmark_restored']==4000 and b['font']=='22px'
assert b['crosslinks_clicked']==6 and b['copied_command_blocks']==5 and not b['errors'] and not b['console'] and not b['unexpected_failed_requests']
assert b['audio']['duration']==10.666625 and not b['audio']['actual_listening'] and b['expected_media_cancellations']==4
assert b['audio_diagnostic']['state']['readyState']==4 and len(b['audio_diagnostic']['failures'])==2
assert h['new_page_link_checks']==656 and h['unique_HTTP_paths']==378
for label in ['integrate-v1','content-v1','tests-v1','build-v1','assets-v1','http-v1']:assert read(D/(label+'.status.json'))['exit_code']==0
assert '# tests 321' in (D/'tests-v1.log').read_text(encoding='utf8') and '# fail 0' in (D/'tests-v1.log').read_text(encoding='utf8')
for group in ['core','tools']:assert all(x['exit_code']==0 for x in read(D/('browser-group-'+group+'.json')))
assert [x['exit_code'] for x in read(D/'browser-group-reading.json')]==[0,0,1]
assert 'material-v1--motif.wav' in (D/'browser-final.log').read_text(encoding='utf8')
assert read(D/'preview-shutdown.json')['stopped'] and read(D/'preview-status.json')['exit_code']==4294967295
assert "Browser 'minimaxmusic3' closed" in (D/'browser-close.log').read_text(encoding='utf8')

download=R/b['download']['saved_path'];original=R/'research/music-hierarchy-lab-v1/lab142-music-hierarchy-v1.zip'
assert download.read_bytes()==original.read_bytes() and download.stat().st_size==623193 and sha(download)==a['package_sha256']
with zipfile.ZipFile(download) as z:
    assert len(z.namelist())==52
    for name in z.namelist():assert z.read(name)==(R/'labs/142-music-hierarchy'/'/'.join(name.split('/')[1:])).read_bytes()
download_check={'passed':True,**rec(download),'members':52,'same_as_original_package':True,'external_package_commands_inherited':9,'external_identical_outputs_inherited':17,'new_external_runs':0}

# Only the following screenshots were actually opened and inspected by the author.
viewed={
 'hierarchy-1365-top':'Desktop eight-code rows, controls and source counts readable',
 'window-1365-top':'Window controls, carry and crop bands use distinct labels and common scale',
 'hierarchy-320-middle':'Four-column wrap, metrics and explanation readable',
 'window-320-middle':'Carry/crop ranges and output duration readable at320',
 'hierarchy-dark-320-middle':'Dark code cells, metrics and explanatory contrast readable',
 'window-dark-320-middle':'Dark window bands and numeric labels readable',
 'hierarchy-320-top':'Mobile control labels wrap within component; first code rows visible',
 'window-320-top':'Mobile inputs and boundary preset buttons fit without page overflow',
 'hierarchy-320-leak':'Leaked target marked by double border and explicit error label',
 'window-320-uncropped':'Uncropped full range and duplicate-overlap explanation visible',
 'model-formula-390':'Weighted hidden-state formula rendered with local horizontal scroll',
 'lab-formula-390':'RVQ identity and locally scrollable code rendered',
 'model-top':'Model title, original lyric example and source link readable',
 'lab-top':'Lab title, download and three experiment layers readable',
 'model-answers-390':'Expanded answers show crop and capability distinctions',
 'lab-answers-390':'Expanded answers retain media-check versus listening distinction',
 'full-design-390':'Complete-route commands locally scroll; limited smoke result explanation readable',
 'full-design-gpu-390':'DDP and request-parallel design retained inbody and readable',
 'material-player-390':'Waveform loaded and native audio player visible within mobile width',
 'model-version-table-320':'Two-column version table wraps inwidth; no clipped cell text',
 'model-font22-390':'Maximum22px body font readable without horizontal page overflow',
 'reading-library':'Favorite and prior reading entries visible',
 'search-v2-section':'Exact overlap-crops section shown as first search match',
}
images=sorted((R/'output/playwright/minimax-music3-formal').glob('*.png'));assert len(images)==34 and len(viewed)==23 and set(viewed)<={p.stem for p in images}
visual={'passed':True,'captured':len(images),'actually_viewed':len(viewed),'valid_viewed':len(viewed),'retained_unviewed':len(images)-len(viewed),'invalid_viewed':0,'files':[{**rec(p),'actually_viewed':p.stem in viewed,'finding':viewed.get(p.stem,'Captured and retained; not visually inspected')} for p in images]}

tree=ast.parse((D/'integrate.py').read_text(encoding='utf8'));notes=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='notes' for t in n.targets));backlinks=[]
for rel,note in notes.items():
    p=R/'docs/zh-cn'/rel;before=(D/'before'/p.relative_to(R)).read_bytes();after=p.read_bytes();nl=b'\r\n' if b'\r\n' in before else b'\n';addition=nl+note.encode()+nl
    assert after.count(addition)==1 and after.replace(addition,b'',1)==before;backlinks.append({'path':p.relative_to(R).as_posix(),'original_bytes_preserved':True})
before=(D/'before/docs/.vitepress/theme/index.js').read_bytes();after=(R/'docs/.vitepress/theme/index.js').read_bytes();nl=b'\r\n' if b'\r\n' in before else b'\n'
for line in ["import MusicHierarchyLab from './components/MusicHierarchyLab.vue'","import MusicWindowLab from './components/MusicWindowLab.vue'","    app.component('MusicHierarchyLab', MusicHierarchyLab)","    app.component('MusicWindowLab', MusicWindowLab)"]:
    addition=nl+line.encode();assert after.count(addition)==1;after=after.replace(addition,b'',1)
assert after==before
for row in read(R/'research/music-hierarchy-lab-v1/lab-file-index.json'):assert sha(R/row['path'])==row['sha256']
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','labs','research/minimax-music3-primary-v1','research/music-hierarchy-lab-v1'],cwd=R).strip()
for row in read(D/'published-assets.json'):assert sha(R/row['path'])==row['sha256']
source_paths=[x['path'] for x in c['new_pages']]+[x['path'] for x in read(D/'published-assets.json')]+['docs/.vitepress/theme/components/MusicHierarchyLab.vue','docs/.vitepress/theme/components/MusicWindowLab.vue','docs/.vitepress/theme/utils/music-hierarchy.mjs','tests/music-hierarchy.test.mjs','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json']+['docs/zh-cn/'+p for p in notes]
accept={'date':'2026-10-23','parent_commit':parent,'goal':'active','previous_goal_turn':'progress','scope':'Music3 andLab142 formal pages,two original widgets,downloads and bounded local website acceptance','formal_content':312,'navigation':7,'content_counts':c['counts'],'new_pages':c['new_pages'],'full_design_nested_sections':8,'strict_display_formulas':3,'widgets':['MusicHierarchyLab','MusicWindowLab'],'arithmetic_reference':{'visibility_sets':64,'frame_geometries':502,'window_control_combinations':6024},'tests':321,'builds_passed':1,'build_warning':'Existing large-chunk warning retained;no build error','browser':b,'visual':{k:visual[k] for k in ['captured','actually_viewed','valid_viewed','retained_unviewed','invalid_viewed']},'assets':59,'checksum_entries':58,'HTTP_links':656,'unique_HTTP_paths':378,'actual_browser_download':download_check,'failures_preserved':[{'evidence':'minimax-music3-formal-v1/browser-final.log','reason':'Strict final aggregation rejected two audio net::ERR_ABORTED requests','diagnosis':'Instrumented repeat reproduced both during metadata reload;abort/emptied precede loadedmetadata,206range responses,readyState4 and error=null;play/pause/seek succeed','resolution':'v2 accepts only exact WAV URL/ERR_ABORTED/count with diagnostic evidence;original failure and scripts retained;site unchanged'}],'old_cache':a['old_cache'],'Lab142_files_unchanged':52,'backlink_original_bytes_preserved':backlinks,'new_model_forwards':0,'new_backwards':0,'new_optimizer_updates':0,'new_generation':0,'GPU_DDP_runs':0,'generation_API_calls':0,'weights_downloaded':0,'cloud_fees':0,'new_dependencies':0,'new_agents':0,'new_upstream_full_read_credit':0,'new_Datawhale_credit':0,'new_audio_listening':False,'user_B_audio_confirmation_preserved':True,'all_started_commands_terminal':True,'dedicated_browser_closed':True,'owned_preview_stopped':True,'preview_nonzero_exit_reason':'Owned PID identity checked then deliberately stopped after acceptance','old_policy_blocked_temp_directories_unchanged':True,'public_release':False,'full_edition_acceptance':False,'next':['Speech andMaxProof selected primary sources and honest reading records','Other model families,multimodal directions,Datawhale and full-book acceptance/public release','Fulltraining/GPU remain optional execution of complete experiment designs']}
writes={D/'visual-review.json':pack(visual),D/'download-check.json':pack(download_check),D/'backlink-byte-check.json':pack(backlinks),D/'final-source-lock.json':pack([rec(R/p) for p in source_paths]),R/'research/minimax-music3-formal-acceptance-v1.json':pack(accept),R/'research/manifests/minimax-music3-formal-v1.json':pack({'date':'2026-10-23','parent_commit':parent,'formal_pages':c['new_pages'],'source_lock':'../minimax-music3-formal-v1/final-source-lock.json','assets':'../minimax-music3-formal-v1/published-assets.json','actual_reading':'../reading/minimax-music3-formal-v1.md','source_reading_inherited':['../reading/minimax-music3-primary-v1.md','../reading/music-hierarchy-lab-v1.md'],'package_download':download_check,'new_upstream_sources':0})}
reading='''# Music3与Lab142正式集成：验收范围

2026-10-23，父bf2512b165fd60688d0ffe6f13ac04cf7a75e7ba，上一Goal轮为progress。本批完成models/minimax-music3与labs/music-hierarchy两正式页，本批本地验收通过。正式312内容+7导航：180课程/34模型/44带读/53实验/1资源。Goal保持active，整书未验收、未公开。

## 教学内容与阅读边界

Music3从原创歌词与演奏描述的区别开始，解释标签同一行丢词、时间/深度两个轴、连续隐藏态条件、172位置传递与86/258裁切、30步/60调用以及内存分项。版本表保留发布稿Qwen3.5与模型卡Qwen3的公开差异，固定端口并不补写私有训练历史。Lab142沿原创动机、世界划分、训练集RVQ、因果前缀和窗口误差展开；完整八节CPU至8GPU实验设计进入正文，两页各8节6答案，3展示公式。

本批逐节复核项目正文和实验设计，继承minimax-music3-primary-v1与music-hierarchy-lab-v1的一手阅读证据；没有新增上游通读或Datawhale信用。此前发布稿仍部分阅读，官方音乐仍未听；Lab142新WAV未实际听辨。用户对旧Lab114材料B的确认继续保留，不能转移为当前音乐试听通过。完整2000/1000更新三seed和真实Music3/GPU路线仍是完整设计，不新增强制实跑门槛。

## 两个原创交互与数值检查

MusicHierarchyLab把过去整帧、当前深度前缀、待预测编号和未来位置分开；勾选错误输入时明确显示答案泄漏。窄屏八码分两行，每格仍保留c0至c7标签。示例用16/8原创小词表，并注明每帧反馈向量及生产预备帧另计，不把八个ID当八个时间token。

MusicWindowLab可选择200/201、300/301、7500等边界，以及Flow步数、CFG与裁切。每窗传递区间和最终波形保留区间共用潜在坐标尺；取消裁切明确显示重复拼接的错误。7500帧74窗、25874潜在位置、13247488采样和4440默认调用是固定源码几何算术，不是生成歌曲或测速。

独立Python集合与Lab142有理数窗口参考覆盖64可见性集合、502帧数几何与6024控制组合。新增4组测试后全站321测试通过，一次生产构建通过，原有大chunk警告保留。0新增神经前反向/更新/生成/GPU/API/权重/费用/依赖/代理。

## 实际浏览器、下载与视觉

专用minimaxmusic3浏览器/4204本地预览：实际切换64可见性、56窗口组合、4非法输入；键盘控制时间帧并核reset。两页12答案展开、3公式、实验8内节与6条互链点击通过。1365/390/320和320深色共18布局场景；另4设计/版本表视口。5个bash块真实剪贴板与原README一致；代码和模型长公式在390/320可键盘横向滚动，实验短公式与版本表本身适宽，无需滚动。

MiniMax Music3、Lab142、长歌分块以后三个查询首个目标匹配均第1；章节点击落到#overlap-crops，顶部124.1px。22px字号、收藏、4000→4000px阅读恢复、键盘回顶与我的阅读通过。34截图实际看23张，23均有效，11仅归档；逐图观察和SHA见visual-review.json。没有把未打开的截图写成已看。

59资产/58SHA、656本地链接/378唯一路径实际HTTP通过。真实浏览器下载623193B/52成员ZIP，SHA256 e36f5694a002f1c88d6e7c8a7fe9abb6bfcb5940f58c91cf0d2d642760bd9d2f与前批原包一致，逐成员比原52文件。前批包外9命令/17同字节输出继续适用，本批未重复模型执行。

## 音频请求取消诊断与收尾

原生播放器使用正确base路径、controls及preload=none。元数据10.666625秒，静音播放、暂停、跳转2秒并归零均正常；这些是浏览器功能检查，实际试听为false。首次最终汇总严格拒绝两条WAV net::ERR_ABORTED，原日志与失败group保留。

追加带阶段/事件/Range响应的复现：切换preload并调用load时产生abort/emptied，随后loadedmetadata、loadeddata和canplay，206响应范围0-341375及327680-341375；两条取消均在load-metadata阶段。后续readyState4、error=null，播放和seeked正常。完整HTTP已核341376字节原WAV。最终v2仅在这些证据成立时接纳指定WAV、指定错误与确切4次总数（原2+诊断2）；ZIP导航另有1次下载接管取消，真实下载独立验证。无页面错误/警告、无其他请求失败，未改网站代码来掩盖该诊断。

原Lab14252文件与1056来源缓存SHA保持，未新增上游快照进入提交。浏览器关闭，4204预览核PID/命令后主动停止，4294967295是计划内关闭；所有已启动命令终态。HANDOFF首LF插入及12558字节历史尾、implementation-log前缀、非MiniMax对象字节和5互链原文保护；旧策略拒绝的临时目录未触碰。

下一继续Speech与MaxProof已取得/待取得一手材料的实际阅读，再推进其他家族、多模态、Datawhale和整书验收公开。持续私有commit/push，不把本批本地验收或备份当完整首版完成。
'''
writes[R/'research/reading/minimax-music3-formal-v1.md']=reading.encode()
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for p in maintenance:assert (R/p).read_bytes()==(D/'before'/p).read_bytes()
note='''

> **最新续作定位（Music3/Lab142正式集成）**：2026-10-23，Goal active，父bf2512b1。models/minimax-music3与labs/music-hierarchy两正式页、两个原创交互完成本批本地验收；正式312内容+7导航（180课程/34模型/44带读/53实验/1资源）。各8节6答案、3公式，实验完整8节CPU至8GPU设计在正文。详reading/minimax-music3-formal-v1.md与minimax-music3-formal-acceptance-v1.json。
>
> **实际检查**：321测试/一次构建；64可见性/502帧几何/6024控制参考。浏览器64+56状态/4非法输入、18响应式+4设计表格视口、12答案/3公式、6互链/5复制；22px字号/收藏/4000→4000px恢复，三搜索第1匹配。59资产/58SHA、656链接/378路径，实际623193B/52成员ZIP与原包相同；34截图实看23有效、11仅归档。
>
> **边界与诊断**：首次汇总拒绝2条音频ERR_ABORTED，带事件/Range复现定位load-metadata重载；206、readyState4/error=null、静音播放/暂停/跳转正常，完整WAV字节已核。原失败、诊断和v2保留，未改站点掩盖。0新模型执行/生成/GPU/API/费用/依赖/代理/上游通读/Datawhale信用；新音频仍未试听，旧B确认沿用，完整训练/GPU不新增强制实跑。
>
> **下一步**：Speech/MaxProof一手阅读，随后其他家族/多模态/Datawhale与整书验收公开。原52Lab142/1056缓存保持；浏览器关、4204核PID停、命令终态；维护历史字节保护，旧策略拒绝临时目录不触碰，持续私有commit/push，尚未公开/Pages/complete。
>
'''
p=R/'HANDOFF.md';raw=p.read_bytes();i=raw.index(b'\n')+1;writes[p]=raw[:i]+note.replace('\n','\r\n').encode()+raw[i:];tail=hashlib.sha256(writes[p][-12558:]).hexdigest();assert tail=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
p=R/'research/implementation-log.md';log='\n\n## 2026-10-23 Music3/Lab142正式集成与本地验收\n\n'+note.replace('> **','**').replace('\n>\n','\n\n');writes[p]=p.read_bytes()+log.replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';raw=p.read_bytes();i=raw.index(b'\n')+1;note='\r\n> 2026-10-23续更：Music3/Lab142两正式页、两个交互和59下载资产完成本批本地验收，正式312+7；321测试/构建/浏览器/搜索/书签/移动/下载通过。首次音频请求取消汇总失败保留，阶段复现证明元数据重载取消，完整字节/播放/跳转通过；未实际听辨。下一Speech/MaxProof、其他家族/多模态/Datawhale与整书验收公开，完整训练/GPU不新增强制实跑。详reading/minimax-music3-formal-v1.md。\r\n';writes[p]=raw[:i]+note.encode()+raw[i:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';start=s.rfind('{',0,s.index('"family": "MiniMax"'));obj,n=json.JSONDecoder().raw_decode(s[start:]);end=start+n
entry=next(x for x in obj['entries'] if x['name']=='MiniMax-Music3');entry.update({'state':'Music3_Lab142_formal_pages_interactions_downloads_local_acceptance_done_family_incomplete','reading':'reading/minimax-music3-formal-v1.md','acceptance':'minimax-music3-formal-acceptance-v1.json','formal_integration':True,'formal_pages':['../docs/zh-cn/models/minimax-music3.md','../docs/zh-cn/labs/music-hierarchy.md'],'next':'Speech andMaxProof selected primary research;fullfamily andbook acceptance remaining','formal_scope':'Two8section6answer pages,two widgets,59assets,321tests,actual local browser;no Music3 generation or audio listening'})
obj['state']='MiniMax_text_M3_MSA_H3_Music3_Lab142_formal_done_Speech_MaxProof_remaining';obj['next']='Speech/MaxProof一手实际阅读，随后其他家族/多模态/Datawhale和整书验收公开。';obj['reading_records'].append('reading/minimax-music3-formal-v1.md');obj['last_checked']='2026-10-23'
ls=json.dumps(obj,ensure_ascii=False,indent=2).splitlines();replacement=ls[0]+''.join(nl+'    '+x for x in ls[1:]);new=s[:start]+replacement+s[end:];assert new[:start]==s[:start] and new[start+len(replacement):]==s[end:];json.loads(new);writes[p]=new.encode()
writes[D/'maintenance-preservation.json']=pack({'HANDOFF_first_LF_insertion':True,'HANDOFF_historical_tail_bytes':12558,'HANDOFF_historical_tail_sha256':tail,'implementation_log_prefix_unchanged':True,'non_MiniMax_bytes_unchanged':True,'old_cache_files_verified':1056,'Lab142_files_verified':52,'backlink_original_bytes_preserved':True})
for p,raw in writes.items():assert not p.exists() or p.relative_to(R).as_posix() in maintenance;p.write_bytes(raw)
print(json.dumps({'passed':True,'formal_content':312,'navigation':7,'tests':321,'assets':59,'visual_actually_viewed':23,'goal':'active'}))
