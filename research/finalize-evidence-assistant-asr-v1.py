"""Bind actual native frontend/lineage checks without claiming ASR inference."""
from pathlib import Path
import hashlib,json,re,subprocess
ROOT=Path(__file__).resolve().parents[1];PARENT='7a35e309ed496e4a585e5ffd94724f4c3916e3b8'
OUT=ROOT/'research/evidence-assistant-asr-acceptance-v1.json';assert not OUT.exists()
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==PARENT
def raw(p):return (ROOT/p).read_bytes()
def old(p):return subprocess.check_output(['git','show',PARENT+':'+p],cwd=ROOT)
def identity(p):
 b=raw(p);return {'path':p,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
candidate='research/reading/multimodal-evidence-assistant-course-candidate.md'
def without_status(b):return re.sub(rb'^> .*?\r?\n',b'',b,flags=re.M)
assert without_status(raw(candidate))==without_status(old(candidate))
checkpoint='''> **最新续作定位（Lab114原生ASR派生接入）**：2026-10-19，Goal active，父7a35e309。ASR适配与同库派生证据链已实现，不再列待首次实现。当前统一入口workspace_cli_v3.py/model_cli_v3.py/asr_cli_v1.py；Qwen仍qwen_adapter_v2，原生Whisper用whisper_adapter_v1。持久层workspace_v3→workspace_model_v2→workspace_asr_v1，packet_v4兼容旧v1，含ASR包用v2。
>
> **真实检查**：764c36首轮37项全过，11199终止exit0。真实PCM整数对照、原生log-Mel/NPZ、转写原答→登记派生→包→引用原窗口→unreviewed笔记、篡改/旧schema/坏结果/换版/撤权、五个实际CLI。1秒view=16000样本，原窗[8000,24000)，前端80×3100；Qwen-v3读作者派生318token。全部转写文字为asr_control；完整ASR/VLM未执行，缺tiny.pt真实归档失败并幂等查询，没有权重下载。
>
> **采用边界**：固定原生源码31243bad24cc746f07d4c8bfdd2d974872cb1803，ad73fc核18源/资产身份与11首次源副本。已有.venv-asr从固定源码目录导入，不安装whisper包；实际依赖见preflight报告。只本地tiny.pt路径加载/word_timestamps=False，不将alias head/词时间混用；预测段时间保留但不升级为字符对齐。
>
> **正文与设计**：七节正文仅更新制作状态，去掉该行后整文件与父完全相同；现67087B/SHAb8fec5bc4860e0b239b05baf917436ed170c090abb74cd8104d942323e6c6ec4。仍74小节/81公式30显示/10来源4图，静态v5是前次历史身份，本批未重跑未变公式。D完整设计保持，B图声仍未制作/核听，正式站仍244+7。
>
> **直接继续**：优先B原创图页/实际语音来源与核对、受限新素材导入、新Vue本地界面、统一依赖与独立安装；第8节六题/交互、全章审校正式1618/站点。不要重做已通过A/packet/持久/Qwen/ASR矩阵，不把可选GPU执行设计变成默认成本。详见assistant-asr-v1、assistant-intake-v5及research/evidence-assistant-asr-acceptance-v1.json。
>
> **运行与总范围**：11199及五子进程均终止，无待poll；上轮本轮progress。无新代理/依赖安装/模型推理/GPU/TTS/核听/build/browser/论文或Datawhale信用。前文多模态收束、第17编、模型家族、原文、Datawhale和整书验收/完整首版公开保持；继续私有同步。历史后缀12558B固定、课程前缀、日志追加。
>

'''
for p in ['HANDOFF.md','research/curriculum-multimodal.md']:
 before=raw(p);assert before==old(p);head,tail=before.split(b'\n',1)
 (ROOT/p).write_bytes(head+b'\n\n'+checkpoint.encode('utf-8')+tail);assert raw(p).endswith(tail)
suffix=raw('HANDOFF.md').split('下方保留历史迁移记录。'.encode(),1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
log='''
## 2026-10-19 — Lab114原生Whisper派生证据接入

父7a35e309，1c9f93核工作区/最新交接，上轮本轮progress。289979新路径护栏，先ASR_DERIVATION_CONTRACT后实现，faf58c固定18源/资产锁与新packet/workspace版本。原生tiny本地路径加载防alias下载，显式16kHz单声道PCM16/语言/精度、word_timestamps=False；原生frontend先行且不加载权重。原答、运行、派生、窗口与当前状态同库核，含ASR包v2，旧包v1继续可用。新CLI workspace-v3/model-v3/asr-v1，旧Qwen适配与旧全部矩阵保持。

02ae90启动11199，3f778e确认仍活，不重启；764c36终止exit0首轮37全过。7543f2完整读报告：独立PCM整数对照、真实native80×3100特征/NPZ、原窗[8000,24000)、作者控制转写→新包→引用→unreviewed笔记、改字/来源/窗口/runID拒绝、旧schema拒绝、坏UTF8/JSON/空/错语/坏段、换版/撤权/迟到归档。五实际CLI含新Qwen-v3读取派生，318token零图像。完整ASR/VLM均0，缺权重真失败归档，重试只观察。素材是纯音，不伪称人声、转写准确率或核听。

a822c8与7543f2限定阅读原生load_model/transcribe/log_mel采用范围，Context7 main仅定位，采用固定commit源；没有整库/论文/Datawhale新增信用。9f541b已有asr依赖/Pillow12.3/jsonschema4.26，whisper未安装，固定源导入身份实际核，不安装。25097f完整读ASRWorkspace/CLI，正文仅改状态行；ad73fc核11源副本、18上游身份、去状态行后全文不变，当前67087B/b8fec5bc。公式不重跑，前静态v5保持历史身份。

README补ASR流程/退出码/来源与时间边界；.gitignore加114/local-data。下一步B原创图声/核对、受限新素材导入、新Vue/独立安装、第8节题解交互、全章审校正式1618/站点；D设计已完成不重写。全书后续保持，Goal active。11199和所有子进程结束，无活句柄，无新代理/依赖/权重/推理/GPU/TTS/核听/build/browser；正式244+7。历史后缀12558B固定、课程前缀、日志追加，持续私有commit/push。清单research/evidence-assistant-asr-acceptance-v1.json。
'''
p='research/implementation-log.md';before=raw(p);assert before==old(p);(ROOT/p).write_bytes(before+log.encode('utf-8'))
lab='labs/114-multimodal-evidence/';report=json.loads(raw(lab+'results/asr-first-v1/report.json'));assert report['passed'] and len(report['checks'])==37
changed=set(subprocess.check_output(['git','diff','--name-only','-z'],cwd=ROOT).decode().split('\0'))
changed.update(subprocess.check_output(['git','ls-files','--others','--exclude-standard','-z'],cwd=ROOT).decode().split('\0'));changed.discard('')
root_files={'.gitignore','HANDOFF.md','research/curriculum-multimodal.md','research/implementation-log.md',candidate,
 'research/finalize-evidence-assistant-asr-v1.py','research/manifests/multimodal-evidence-assistant-asr-primary-v1.json',
 'research/reading/multimodal-evidence-assistant-asr-v1.md','research/reading/multimodal-evidence-assistant-intake-v5.md'}
assert all(p in root_files or p.startswith(lab) for p in changed)
paths=sorted(changed|{'labs/96-assistant-delivery/src/llm_study_assistant/store.py','research/manifests/multimodal-asr-whisper-code-v1.json','labs/105-speech-recognition/model-plan-v1.json'})
receipt={'date':'2026-10-19','parent_commit':PARENT,'accepted_batch':True,'scope':'native Whisper source adapter/frontend and persistent derived evidence; no full ASR model inference',
 'goal_status':'active','previous_turn':'progress','this_turn':'progress','first_checks':37,'first_evidence':'764c36','report_read':'7543f2','identity_evidence':'ad73fc','asr_source_read':'a822c8/7543f2',
 'current_entrypoints':[lab+'workspace_cli_v3.py',lab+'model_cli_v3.py',lab+'asr_cli_v1.py'],'current_asr_adapter':lab+'whisper_adapter_v1.py',
 'native_frontend_executed':True,'PCM_samples':16000,'log_mel_shape':[80,3100],'actual_Qwen_derived_text_tokens':318,'ASR_transcribe_runs':0,'VLM_generate_runs':0,
 'weights_downloaded':False,'new_dependencies_installed':False,'installed_release_validated':False,'GPU_used':False,'TTS_runs':0,'auditory_review':False,'new_agents':0,
 'candidate':identity(candidate),'candidate_only_production_status_changed':True,'candidate_content_unchanged_except_status':True,'math_rerendered':False,'prior_static_report':'research/evidence-candidate-static-v5.json',
 'candidate_sections':7,'candidate_subsections':74,'math':81,'display_math':30,'sources':10,'images':4,'B_materials':'planned_not_produced_or_audited',
 'whole_assistant_complete':False,'whole_book_complete':False,'formal1618':False,'production_build':False,'browser_run':False,'site_content_pages':244,'site_navigation_pages':7,
 'public_release':False,'active_processes_remaining':False,'new_paper_reading_credit':False,'new_Datawhale_reading_credit':False,
 'handoff_suffix':{'bytes':len(suffix),'sha256':hashlib.sha256(suffix).hexdigest()},'curriculum_prefix_only':True,'implementation_log_append_only':True,
 'next':'B原创素材与核对、受限新素材导入、新Vue界面与独立安装；第8节六题交互/全章审校正式1618。全书后续范围保持。','files':[identity(p) for p in paths]}
OUT.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'bindings':len(paths),'candidate':receipt['candidate'],'goal_status':'active'},ensure_ascii=False))
