from pathlib import Path
import hashlib,json,subprocess,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']=='ea562e35cbdcd88cf0ae3b27636be9369b5b0b6f';assert not (R/'research/minimax-speech-formal-acceptance-v1.json').exists()
c=read(D/'content-check-v1.json');a=read(D/'asset-check.json');b=read(D/'browser-final-v2.json');h=read(D/'http-check-v2.json');v=read(D/'visual-review.json');ref=read(D/'arithmetic-reference.json')
assert all(x['passed'] for x in [c,a,b,h,v])
assert c['content']==314 and c['navigation']==7 and c['strict_display_formulas']==6 and c['full_design_nested_sections']==8
assert all(x['sections']==8 and x['answers']==6 and sha(R/x['path'])==x['sha256'] for x in c['new_pages'])
assert a['assets']==64 and a['checksums']==63 and a['Lab143_files_unchanged']==57 and sum(x['files_unchanged'] for x in a['old_cache'])==1144
assert len(ref['prefix'])==24 and len(ref['affine'])==324
assert b['prefix_states']==24 and b['affine_states']==324 and b['responsive_scenes']==18 and b['extra_visual_scenes']==6
assert b['header']['maximum_overflow']<=1 and b['header']['cells'][0]['label']=='行↓'
assert b['search_ranks']==[1,1,1] and b['bookmark_before']==b['bookmark_restored']==4000 and b['font']=='22px'
assert b['crosslinks_clicked']==6 and b['copied_command_blocks']==5 and not b['errors'] and not b['console'] and not b['unexpected_failed_requests']
assert len(b['audio']['rows'])==2 and not b['audio']['actual_listening'] and not b['audio']['failures']
assert all(x['state']['duration']==1.44 and x['state']['readyState']==4 and x['state']['error'] is None and x['muted_playback_checked'] for x in b['audio']['rows'])
assert h['new_page_link_checks']==655 and h['unique_HTTP_paths']==385
for label in ['integrate-v2','content-v1','tests-v1','build-v1','build-v2','assets-v1','http-v1','http-v2']:assert read(D/(label+'.status.json'))['exit_code']==0
assert read(D/'integrate-v1.status.json')['exit_code']==1 and '# tests 326' in (D/'tests-v1.log').read_text(encoding='utf8') and '# fail 0' in (D/'tests-v1.log').read_text(encoding='utf8')
for suffix in ['', '-v2']:
 for group in ['core','tools','reading']:assert all(x['exit_code']==0 for x in read(D/('browser-group-'+group+suffix+'.json')))
for prefix in ['preview','preview-v2']:
 assert read(D/(prefix+'-shutdown.json'))['stopped'] and read(D/(prefix+'-status.json'))['exit_code']==4294967295
for label in ['browser-close','browser-close-v2']:assert "Browser 'minimaxspeech' closed" in (D/(label+'.log')).read_text(encoding='utf8')
fix=read(D/'layout-fix.json');assert fix['before_maximum_overflow_px']>9
old=(D/'ReferencePrefixLab-v1.vue.txt').read_bytes();new=(R/'docs/.vitepress/theme/components/ReferencePrefixLab.vue').read_bytes();assert new==old.replace('>查询↓</th>'.encode(),'>行↓</th>'.encode(),1)
download=R/b['download']['saved_path'];original=R/'research/reference-voice-lab-v1/lab143-reference-voice-v1.zip';assert download.read_bytes()==original.read_bytes() and download.stat().st_size==337626 and sha(download)==a['package_sha256']
with zipfile.ZipFile(download) as z:
 assert len(z.namelist())==57
 for name in z.namelist():assert z.read(name)==(R/'labs'/name).read_bytes()
download_check={'passed':True,**rec(download),'members':57,'same_as_original_package':True,'external_package_commands_inherited':8,'external_identical_outputs_inherited':14,'new_external_model_runs':0}
assert v['captured']==80 and v['v1_actually_viewed']==16 and v['v1_known_invalid']==3 and v['v2_actually_viewed']>=20 and v['v2_invalid']==0
for row in v['files']+read(D/'published-assets.json'):assert sha(R/row['path'])==row['sha256']
backlinks=read(D/'backlink-insertions.json');assert len(backlinks)==6
for x in backlinks:
 before=(D/'before'/x['path']).read_bytes();after=(R/x['path']).read_bytes();addition=x['addition'].encode();assert after.count(addition)==1 and after.replace(addition,b'',1)==before and sha(R/x['path'])==x['after_sha256']
before=(D/'before/docs/.vitepress/theme/index.js').read_bytes();after=(R/'docs/.vitepress/theme/index.js').read_bytes();nl=b'\r\n' if b'\r\n' in before else b'\n'
for line in ["import ReferencePrefixLab from './components/ReferencePrefixLab.vue'","import AffineDensityLab from './components/AffineDensityLab.vue'","    app.component('ReferencePrefixLab', ReferencePrefixLab)","    app.component('AffineDensityLab', AffineDensityLab)"]:
 addition=nl+line.encode();assert after.count(addition)==1;after=after.replace(addition,b'',1)
assert after==before
for row in read(R/'research/reference-voice-lab-v1/lab-file-index.json'):assert sha(R/row['path'])==row['sha256']
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','labs','research/reference-voice-lab-v1','research/minimax-speech-primary-v1'],cwd=R).strip()
source_paths=[x['path'] for x in c['new_pages']]+[x['path'] for x in read(D/'published-assets.json')]+['docs/.vitepress/theme/components/ReferencePrefixLab.vue','docs/.vitepress/theme/components/AffineDensityLab.vue','docs/.vitepress/theme/utils/reference-voice.mjs','tests/reference-voice.test.mjs','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json']+[x['path'] for x in backlinks]
accept={'date':'2026-10-23','parent_commit':parent,'goal':'active','previous_goal_turn':'progress','scope':'Speech andLab143 formal pages,two original widgets,downloads andfinalv2 local site acceptance','formal_content':314,'navigation':7,'content_counts':c['counts'],'new_pages':c['new_pages'],'full_design_nested_sections':8,'strict_display_formulas':6,'widgets':['ReferencePrefixLab','AffineDensityLab'],'arithmetic_reference':{'prefix_states':24,'affine_control_states':324,'independent_integrals':162},'tests':326,'builds_passed':2,'build_warning':'Existing large-chunk warning retained;no build error','final_browser':b,'v1_browser_functional_only_passed':True,'visual':{k:v[k] for k in ['captured','actually_viewed','v1_actually_viewed','v1_known_invalid','v2_actually_viewed','v2_invalid','retained_unviewed']},'assets':64,'checksum_entries':63,'HTTP_links':655,'unique_HTTP_paths':385,'actual_browser_download':download_check,'failures_preserved':[{'evidence':'minimax-speech-formal-v1/integrate-v1.log','reason':'Historical mixed LF/CRLF in speech-generation page caused exact newline insertion assertion','repair':'Resumed only remaining backlinks,matching actual heading newline;all6old texts byte-preserved'},{'evidence':'minimax-speech-formal-v1/browser-header-check.json','reason':'320px查询↓table header overflowed9.3875px despite no whole-page overflow','repair':'Visible label shortened to行↓;originalcomponent/screenshots retained;v2build andcomplete browser checks repeated;header overflow<=1px'}],'old_cache':a['old_cache'],'Lab143_files_unchanged':57,'backlink_original_bytes_preserved':True,'new_neural_model_runs':0,'new_generation':0,'GPU_DDP_runs':0,'generation_API_calls':0,'weights_downloaded':0,'cloud_fees':0,'new_dependencies':0,'new_agents':0,'new_upstream_full_read_credit':0,'new_Datawhale_credit':0,'new_audio_listening':False,'old_B_audio_confirmation_preserved':True,'all_started_commands_terminal':True,'dedicated_browser_closed':True,'both_owned_previews_stopped':True,'preview_nonzero_reason':'Owned PID identity checked then deliberately stopped;first forv2rebuild,second afteracceptance','old_policy_blocked_temp_directories_untouched':True,'public_release':False,'full_edition_acceptance':False,'next':['MaxProof selected primary reading andoriginal explanatory experiments','Other model families,multimodal directions,Datawhale andfullbook acceptance/publicrelease','Complete fulltraining/GPU designs remain optional execution']}
writes={R/'research/minimax-speech-formal-acceptance-v1.json':pack(accept),D/'download-check.json':pack(download_check),D/'final-source-lock.json':pack([rec(R/p) for p in source_paths]),R/'research/manifests/minimax-speech-formal-v1.json':pack({'date':'2026-10-23','parent_commit':parent,'formal_pages':c['new_pages'],'source_lock':'../minimax-speech-formal-v1/final-source-lock.json','assets':'../minimax-speech-formal-v1/published-assets.json','reading':'../reading/minimax-speech-formal-v1.md','source_reading_inherited':['../reading/minimax-speech-primary-v1.md','../reading/reference-voice-lab-v1.md'],'package_download':download_check,'new_upstream_sources':0})}
# Maintenance and narrative are appended below only after every final-state check passes.
reading=f'''# Speech与Lab143正式集成：最终v2本地验收

2026-10-23，父ea562e35cbdcd88cf0ae3b27636be9369b5b0b6f，上一Goal轮为progress。本批完成models/minimax-speech和labs/reference-voice两正式页，本批最终v2本地验收通过。正式314内容+7导航：180课程/35模型/44带读/54实验/1资源。Goal active，整书未完整验收、未公开。

## 内容与互链

Speech从同声音换一句话开始，区分参考音频与配对示例、02-HD报告与后续服务、可逆密度与Flow Matching、指标取舍和固定测试集分母。Lab143保持原创1024目标+64独立参考、三种AR条件、两种潜在表示、Flow/PVC、真实短结果与完整八节CPU至8GPU设计，直接置于正文。两页各8节6答案、共6展示公式严格KaTeX通过。模型/实验导航、Music3与三篇主线新增六处互链，其余原文字节保持。

继承Speech一手与Lab143研究证据，不把集成网站计为上游通读、Datawhale或模型运行。旧Lab114材料B用户确认沿用，但不转移到Lab143程序信号。完整训练和GPU保留完整设计，不新增强制全量实跑。

## 两个原创交互

ReferencePrefixLab将音色、文字/节奏压成两个前缀格，四个声音预测位置的初始输入右移。可选择待预测帧、1至3传播层和错误前缀读取规则：一层尚未转递，第二层可以经前缀读到当前及之后的答案。最后一个截取位置没有当前答案输入，但错误前缀规则仍被标为违规。可达路径不是注意力权重或MiniMax私有结构。

AffineDensityLab改变原均值、标准差、正负缩放与平移，可故意漏雅可比。图与全分布质量/KL分别解释；漏项可能破坏归一化，绝对缩放1时恰好无影响，正确密度的单样本对数差仍可为负。独立Python图遍历24状态、162组积分与324控制组合核对。新增5组后全站326测试通过；两次生产构建通过，既有大chunk警告保留。

## 最终真实浏览器与下载

专用minimaxspeech浏览器、4205本地预览。v2重跑完整流程：24前缀/324密度状态逐项核UI，键盘range及reset通过；两页12答案、6公式、完整8内节、6互链和5个bash块真实剪贴板一致。1365/390/320及320深色18布局场景，加6个设计/表格/反例视口。代码和三条模型长公式在窄屏可键盘横向滚动；参考对照表390适宽，320可横向滚动。短公式本身适宽。

MiniMax Speech、Lab143、两种flow三个查询的目标匹配均第1；章节落到#density-change。22px字号、收藏、4000→4000px阅读恢复、键盘回顶与我的阅读通过。无页面错误或警告，无意外请求失败；ZIP导航的ERR_ABORTED是下载接管，另核实际文件成功。

两段audio均controls/preload=none及正确base路径，实际读取1.44秒、静音播放、暂停、seek0.4秒与归零通过；206 Range完整请求记录，无媒体请求取消或解码错误。浏览器静音播放不是实际试听，actual_listening仍false。

最终64资产/63SHA、655内部链接与锚点/385唯一路径实际HTTP通过。浏览器实际下载337626B/57成员ZIP，SHA256 0c3214ebac7dff40c09128bc51b34df6cbae9050aa7f09432e77fbdcd5e39c39与前批原包逐字节相同，所有成员核源文件。前批包外8命令/14同字节证据继续适用，本批不重复模型诊断或训练。

## 两项问题、图像范围与收尾

首次互链脚本遇speech-generation历史混合LF/CRLF，原断言失败日志/脚本保留。仅续作尚未插入的链接，按实际标题前换行匹配，六文件去掉新增段落后等于原字节。

v1功能和页面整体溢出检查通过，但实际看320截图发现矩阵查询↓表头相邻挤压；DOM Range测得文字40.35px、格宽30.96px，越界9.3875px。改为行↓，其余组件字节相同，保留原源码和40张v1截图。第二次构建后重跑全部浏览器流程，并增加实际表头文字边界检查，最终最大越界{b['header']['maximum_overflow']}px。不能把v1功能passed当作最终视觉验收。

共80PNG，实际看{v['actually_viewed']}张：v1看16，其中3张暴露表头问题，均保留；最终v2实际看{v['v2_actually_viewed']}张，未发现未修复问题，其余只归档。逐图观察/状态/SHA见visual-review.json。

原Lab14357文件和1144来源缓存SHA保持。专用浏览器两轮均关闭，两个4205预览均核PID/命令后停止，4294967295是主动关闭；全部命令终态。维护首LF、HANDOFF12558字节历史尾、日志原前缀及非MiniMax对象字节保护，旧策略拒绝临时目录不动。

本批0新神经模型执行、声音生成、GPU、生成API、权重、费用、依赖、代理、上游通读/Datawhale信用。下一MaxProof原文与原创讲解/实验，再其他家族、多模态、Datawhale和整书验收公开。持续私有commit/push，不把314篇目录数量或本批局部验收当作完整首版完成。
'''
writes[R/'research/reading/minimax-speech-formal-v1.md']=reading.encode()
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
note=f'''

> **最新续作定位（Speech/Lab143正式集成）**：2026-10-23，Goal active，父ea562e35。models/minimax-speech、labs/reference-voice两正式页/两个原创交互完成最终v2本地验收；正式314内容+7导航（180课程/35模型/44带读/54实验/1资源）。各8节6答案、6公式，完整八节CPU至8GPU设计在正文。详reading/minimax-speech-formal-v1.md与minimax-speech-formal-acceptance-v1.json。
>
> **实际验收**：326测试/两次构建；24前缀状态、162独立积分/324密度组合。v2完整浏览器24+324状态、18布局+6补充视口、12答案/6公式、6互链/5复制；22px字号/收藏/4000→4000恢复，三搜索第1匹配。两段程序WAV各1.44s的静音播放/暂停/seek通过，无媒体错误，实际未听。64资产/63SHA、655链接/385路径，实际337626B/57成员ZIP同原包。
>
> **修复与证据**：历史混合换行导致互链断言，续作剩余两处并保原字节；v1矩阵查询↓表头在320越界9.3875px，缩为行↓后v2文字边界通过，重新全浏览器验收。80截图实看{v['actually_viewed']}，v1看16含3问题图保留，最终v2看{v['v2_actually_viewed']}；其余不计实看。0新模型/生成/GPU/API/费用/依赖/代理/上游通读/Datawhale信用，旧B确认不转移。
>
> **下一步与约束**：MaxProof实读与原创讲解/实验，再其他家族/多模态/Datawhale、整书验收公开。原57Lab143/1144缓存SHA保持；两轮浏览器已关、预览核PID停且命令终态，维护历史字节保护，旧策略拒绝目录不触碰。持续私有备份，完整训练/GPU仍完整设计不新增强制实跑；未公开/Pages/complete。
>
'''
p=R/'HANDOFF.md';raw=p.read_bytes();i=raw.index(b'\n')+1;writes[p]=raw[:i]+note.replace('\n','\r\n').encode()+raw[i:];tail=hashlib.sha256(writes[p][-12558:]).hexdigest();assert tail=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
p=R/'research/implementation-log.md';addition=('\n\n## 2026-10-23 Speech/Lab143正式集成与最终v2验收\n\n'+note.replace('> **','**').replace('\n>\n','\n\n')).rstrip()+'\n';writes[p]=p.read_bytes()+addition.replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';raw=p.read_bytes();i=raw.index(b'\n')+1;note='\r\n> 2026-10-23续更：Speech/Lab143两正式页、两交互、64下载资产完成最终v2本地验收，正式314+7；326测试/两构建、完整浏览器/搜索/书签/下载通过。修复混合换行插入与320矩阵表头越界，保留失败/旧图。下一MaxProof实读及其他家族/多模态/Datawhale和整书验收公开；程序信号未听，完整训练/GPU不新增强制实跑。详reading/minimax-speech-formal-v1.md。\r\n';writes[p]=raw[:i]+note.encode()+raw[i:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';start=s.rfind('{',0,s.index('"family": "MiniMax"'));obj,n=json.JSONDecoder().raw_decode(s[start:]);end=start+n;entry=next(x for x in obj['entries'] if x['name']=='MiniMax-Speech2.8');entry.update({'state':'Speech_Lab143_formal_pages_interactions_downloads_finalv2_local_acceptance_done_family_incomplete','reading':'reading/minimax-speech-formal-v1.md','acceptance':'minimax-speech-formal-acceptance-v1.json','formal_integration':True,'formal_pages':['../docs/zh-cn/models/minimax-speech.md','../docs/zh-cn/labs/reference-voice.md'],'audio_listened':False,'next':'MaxProof primary reading;fullfamily andbook acceptance remaining','formal_scope':'Two8section6answer pages,two widgets,64assets,326tests,two builds,finalv2 browser;no real speechgeneration orlistening'});obj['state']='MiniMax_text_M3_MSA_H3_Music3_Speech_Lab143_formal_done_MaxProof_remaining';obj['next']='MaxProof一手实际阅读与原创讲解/实验，随后其他家族/多模态/Datawhale和整书验收公开。';obj['last_checked']='2026-10-23';obj['reading_records'].append('reading/minimax-speech-formal-v1.md');ls=json.dumps(obj,ensure_ascii=False,indent=2).splitlines();replacement=ls[0]+''.join(nl+'    '+x for x in ls[1:]);new=s[:start]+replacement+s[end:];assert new[:start]==s[:start] and new[start+len(replacement):]==s[end:];json.loads(new);writes[p]=new.encode()
writes[D/'maintenance-preservation.json']=pack({'HANDOFF_first_LF_insertion':True,'HANDOFF_historical_tail_bytes':12558,'HANDOFF_historical_tail_sha256':tail,'implementation_log_prefix_unchanged':True,'non_MiniMax_bytes_unchanged':True,'old_cache_files_verified':1144,'Lab143_files_verified':57,'six_backlink_original_bytes_preserved':True})
for p,raw in writes.items():assert not p.exists() or p.relative_to(R).as_posix() in maintenance;p.write_bytes(raw)
print(json.dumps({'passed':True,'formal_content':314,'navigation':7,'tests':326,'assets':64,'builds':2,'v2_browser_acceptance':True,'goal':'active'}))
