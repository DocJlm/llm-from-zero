"""Bind new authored media and import checks, keeping actual audio review pending."""
from pathlib import Path
import hashlib,json,re,subprocess
ROOT=Path(__file__).resolve().parents[1];PARENT='21f605debf09632cccffa4fb0a028ecda6c86132'
OUT=ROOT/'research/evidence-assistant-material-acceptance-v1.json';assert not OUT.exists()
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==PARENT
def raw(p):return (ROOT/p).read_bytes()
def old(p):return subprocess.check_output(['git','show',PARENT+':'+p],cwd=ROOT)
def identity(p):
 b=raw(p);return {'path':p,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
candidate='research/reading/multimodal-evidence-assistant-course-candidate.md'
def strip_status(b):return re.sub('^> 制作状态：[^\n]*\n','',b.decode('utf-8'),count=1,flags=re.M)
assert strip_status(raw(candidate))==strip_status(old(candidate))
checkpoint='''> **最新续作定位（B原创素材与受限新资料导入）**：2026-10-19，Goal active，父21f605de。四张1200×1600原创讲义及两段本地Huihui TTS已生成，主讲18.915秒/更正13.74秒，16kHz mono PCM16。四图与仅6的90×109裁剪已视觉核对；不可再把B全部写成只有计划。完整来源/脚本/字体摘要/问题参考见material-b-v1。
>
> **待用户听核，其他工作继续**：音频输入工具明确不支持，已显示两WAV并发出逐句对照speech-scripts的异步问题，尚无答复。material-review-v1为pending_user_reply；不要重复问，也不能把脚本/波形/自动识别当听核。收到答复需绑定现有WAV SHA与实际核对范围。B05/06声音参考仍待；公开前还需记录系统TTS产物再分发条件，字体/引擎文件不发布。
>
> **已完成导入**：import_bundle_v1提供操作者字节API/本地CLI，先核SHA/来源/ID/解码/容量再新建目录；精确像素裁剪/样本切片，无隐含缩放/重采样。模型/浏览器不得借CLI路径读取任意磁盘。B包6源8view，catalog SHA0ed362a05cffc429233db2ab72a0c29463fbb8b043d252cfb1c644ab5dc38920。80058c首轮31项全过，24236终止；新中文图实际Qwen预处理538token，作者候选→unreviewed笔记，非模型答案。
>
> **正文与证据**：e75fe7核五首次源副本、图页生成器身份与仅状态行变化；当前67129B/SHAac18db027e517d5daecf03615acbc56f82cab73bdc853293d58eecbdb217e579。七节74小节81公式30显示10来源4图不变，不重渲染旧公式；正式站244+7。详情assistant-material-v1、assistant-intake-v6、research/evidence-assistant-material-acceptance-v1.json。
>
> **直接继续**：基于旧Lab96/easy-vibe实现新Vue本地界面，上传字节/仅ID回看媒体；统一依赖和脱离源码安装；第8节六题/交互、全章审校正式1618/网站。B初稿与导入已做，D设计与旧A/packet/持久/Qwen/ASR矩阵不要重做。当前业务入口仍workspace_cli_v3/model_cli_v3/asr_cli_v1，独立包未验收。
>
> **状态与全范围**：24236及子进程终止，无待poll；用户听核问题仍pending，上轮本轮progress，非整体阻塞。本轮有两次实际TTS产物，无ASR/VLM推理/权重/GPU/新代理/依赖/build/browser/论文或Datawhale信用。第17编、家族、原文、Datawhale、整书验收与完整公开范围保持；继续私有同步。历史后缀12558B固定，课程前缀，日志追加。
>

'''
for p in ['HANDOFF.md','research/curriculum-multimodal.md']:
 before=raw(p);assert before==old(p);head,tail=before.split(b'\n',1)
 (ROOT/p).write_bytes(head+b'\n\n'+checkpoint.encode('utf-8')+tail);assert raw(p).endswith(tail)
suffix=raw('HANDOFF.md').split('下方保留历史迁移记录。'.encode(),1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
log='''
## 2026-10-19 — B原创图声素材与新资料受限导入

父21f605de，82bdbf核工作区/前计划，上轮本轮progress。7da9f7核本地Huihui声音，66a50c新路径护栏，先MATERIAL_B_CONTRACT后生成/导入。45ae54四张1200×1600图页，图像工具逐张视觉核对12/9/6、十二题分类、Q08更正及图内指令对照；1549a0核90×109裁剪只含6。62cf41实际本地SAPI TTS生成主讲/更正，494530核18.915/13.74秒、PCM16mono16kHz及真实SHA，无麦克风/网络。音频工具返回不支持输入，已显示两WAV并异步请用户对照脚本听核，尚无回复；不可标已听或把脚本当参考转写。

通用import_bundle_v1先校验字节/身份/来源/唯一ID/边界容量，再新建目录，精确PNG裁剪/WAV样本切片；独立字节API用于未来上传，CLI路径只属于本地操作者。494530初导6源8view/cat0ed362a0；首次矩阵前加写出路径guard与build运行身份，旧目录保留，新catalog一致。344daf启动24236，80058c终止exit0首轮31全过，af02a6读全报告：独立像素/样本对照、原件不改、拒绝路径/重复ID/边界/坏摘要/旧目录/透明图/超限；真实新中文图Qwen预处理538token→作者候选→未审核笔记。无ASR/VLM答案。

问题参考/输入分开，B01—04/B07可按视觉参考，B05/06声音参考待核，B08迁移作业未冒称完成。3da4e6缓存两SAPI文档、turn897只采用格式枚举/Open/Speak路径，3202b8无参GetStorageFileName探索失败不计有效API；不计整篇/整库阅读。ef09c9核项目CC BY-NC-SA与第三方说明，字体/引擎文件不提交，公开前核语音产物再分发条件。

e75fe7核五源码副本、图页生成器身份，正文仅状态行更新67129B/ac18db02，其余与父完全相同；不重渲染81旧公式，正式244+7。下一步Vue本地界面/字节上传/ID媒体、依赖统一与独立安装、第8节题解交互/审校正式1618/站点；已有素材初稿/导入/D设计/旧矩阵不重做。24236与子进程终止，无待poll，音频用户问题pending但其他工作继续。两次TTS真实发生，其他无推理/权重/GPU/代理/依赖/build/browser/论文/Datawhale信用，Goal active全书范围不缩。历史后缀12558B固定、课程前缀、日志追加，持续私有同步。清单research/evidence-assistant-material-acceptance-v1.json。
'''
p='research/implementation-log.md';before=raw(p);assert before==old(p);(ROOT/p).write_bytes(before+log.encode('utf-8'))
lab='labs/114-multimodal-evidence/';report=json.loads(raw(lab+'results/import-first-v1/report.json'));assert report['passed'] and len(report['checks'])==31
changed=set(subprocess.check_output(['git','diff','--name-only','-z'],cwd=ROOT).decode().split('\0'));changed.update(subprocess.check_output(['git','ls-files','--others','--exclude-standard','-z'],cwd=ROOT).decode().split('\0'));changed.discard('')
root_files={'HANDOFF.md','research/curriculum-multimodal.md','research/implementation-log.md',candidate,'research/finalize-evidence-assistant-material-v1.py',
 'research/manifests/multimodal-evidence-assistant-material-primary-v1.json','research/reading/multimodal-evidence-assistant-material-v1.md','research/reading/multimodal-evidence-assistant-intake-v6.md'}
assert all(p in root_files or p.startswith(lab) for p in changed)
paths=sorted(changed|{'LICENSE.md','THIRD_PARTY_NOTICES.md'})
receipt={'date':'2026-10-19','parent_commit':PARENT,'accepted_batch':True,'scope':'original B pages/TTS artifacts and bounded new media import; listening and full app pending',
 'goal_status':'active','previous_turn':'progress','this_turn':'progress','checks':31,'check_evidence':'80058c','report_read':'af02a6','identity_evidence':'e75fe7',
 'current_importer':lab+'import_bundle_v1.py','material_root':lab+'material-b-v1','images_generated':4,'images_visually_reviewed':4,'number_crop_visually_reviewed':True,
 'TTS_files_generated':2,'TTS_source':'local Microsoft Huihui Desktop via SAPI','microphone_used':False,'network_TTS_used':False,'durations_seconds':[18.915,13.74],
 'auditory_review':'pending_user_reply','audio_input_supported':False,'speech_checked_transcript':None,'word_time_alignment':None,'public_TTS_redistribution_review':'pending_final_release_audit',
 'import_assets':6,'import_views':8,'catalog_sha256':'0ed362a05cffc429233db2ab72a0c29463fbb8b043d252cfb1c644ab5dc38920','actual_Qwen_input_tokens':538,
 'VLM_generate_runs':0,'ASR_runs':0,'weights_downloaded':False,'GPU_used':False,'new_agents':0,'new_dependencies_installed':False,'installed_release_validated':False,
 'candidate':identity(candidate),'candidate_status_only_changed':True,'math_rerendered':False,'candidate_sections':7,'candidate_subsections':74,'math':81,'display_math':30,'sources':10,'candidate_images':4,
 'whole_assistant_complete':False,'whole_book_complete':False,'formal1618':False,'production_build':False,'browser_run':False,'site_content_pages':244,'site_navigation_pages':7,
 'public_release':False,'active_processes_remaining':False,'new_paper_reading_credit':False,'new_Datawhale_reading_credit':False,
 'handoff_suffix':{'bytes':len(suffix),'sha256':hashlib.sha256(suffix).hexdigest()},'curriculum_prefix_only':True,'implementation_log_append_only':True,
 'next':'Vue本地界面/上传字节/仅ID媒体回看、统一依赖/独立安装、第8节题解交互与审校正式1618；保留用户音频听核问题。全书后续保持。','files':[identity(p) for p in paths]}
OUT.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps({'bindings':len(paths),'candidate':receipt['candidate'],'audio_review':'pending_user_reply'},ensure_ascii=False))
