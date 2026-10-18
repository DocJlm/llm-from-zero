"""Record the tested processor/source adapter boundary, not a completed book or VLM run."""
from pathlib import Path
import hashlib,json,re,subprocess
ROOT=Path(__file__).resolve().parents[1];PARENT='f31298de4efd593ea5a52afbf97d65cd5d9b0ff4'
OUT=ROOT/'research/evidence-assistant-model-acceptance-v1.json';assert not OUT.exists()
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==PARENT
def raw(p):return (ROOT/p).read_bytes()
def old(p):return subprocess.check_output(['git','show',PARENT+':'+p],cwd=ROOT)
def identity(p):
 b=raw(p);return {'path':p,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
candidate='research/reading/multimodal-evidence-assistant-course-candidate.md'
def body(b):return re.sub(r'^> 制作状态：[^\n]*\n\n','',b.decode('utf-8').split('\n# ',1)[1],count=1,flags=re.M)
assert body(raw(candidate)).split('\n## 7 ',1)[0]==body(old(candidate))
checkpoint='''> **最新续作定位（1618第7节、Qwen运行适配与D设计）**：2026-10-19，Goal active，父f31298de。继续带assistant的candidate；旧六节正文保持，新增第7节12小节。现67072B/SHA0d788cfbf51cd30fa07e58c40df38a6488e8ebfbfe29d16c5fd8bba39887975a，7节74小节/81公式30显示/10来源4图。a78bbb作者完整读回，4dc426严格静态v5通过，正式站仍244+7。
>
> **已实现而不重复做**：Lab114当前model_cli_v2.py/qwen_adapter_v2.py，持久运行层workspace_model_v1.py；图像真实字节直入固定Qwen2-VL-2B/Transformers4.57.3处理器，启动落盘后释放旧写锁、结束归档原答/输入/候选。模型不计算packet SHA、不自动审核保存。v1与首轮产物保留；v2修复生成后前缀/解码失败丢token和异常阶段不明。
>
> **实际证据**：55c0f6首轮32项通过，5ac238解码补10项通过。真实处理器/分词器已执行：低分辨率双同页541token、两段60视觉token、480×1176像素张量。全部生成回答均作者控制；实际CLI缺完整权重归档generation_failed，重试只查回执。没有VLM generate/forward、ASR/OCR/TTS、权重下载或GPU。00d6ef新检查沿用.venv-resolution/Pillow12.3.0/jsonschema4.26.0，与旧全局源码环境分别记录。
>
> **D设计已完成**：MODEL_EXPERIMENT_DESIGN_V1已规定A六题、B八题/原创分母小课计划、三轴消融、CPU/单卡/精度/2与4副本/双卡分层、评分分母、计时/内存/恢复和训练独立条件。B图声仍未制作/核听；多副本/切分/墙钟控制器是可选执行设计，不能当当前CLI功能，不默认跑大模型。
>
> **直接继续**：B原创图页/实际语音来源与核对、原生Whisper派生证据接口、自由新素材输入、新Vue界面和独立安装包；第8节六题/交互、全章审校与正式1618/网站验收。详见reading/multimodal-evidence-assistant-model-v1.md和assistant-intake-v4.md、research/evidence-assistant-model-acceptance-v1.json。不要再把第7节/D完整设计列为待首次制作。
>
> **范围与运行状态**：前文多模态收束、第17编、家族、原文、Datawhale与整书验收/完整首版公开保持。上轮本轮progress；无新代理/依赖安装/论文或Datawhale信用/build/browser，无活句柄：88529/56119/80331均终止。abd667核源副本/旧六节/旧1607不改；历史后缀12558B固定、课程前缀、日志追加。继续私有commit/push，不公开半成品。
>

'''
for p in ['HANDOFF.md','research/curriculum-multimodal.md']:
 before=raw(p);assert before==old(p);head,tail=before.split(b'\n',1)
 (ROOT/p).write_bytes(head+b'\n\n'+checkpoint.encode('utf-8')+tail)
 assert raw(p).endswith(tail)
suffix=raw('HANDOFF.md').split('下方保留历史迁移记录。'.encode(),1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
log='''
## 2026-10-19 — 1618第7节、固定Qwen图像适配与完整D设计

父f31298de，666a4c核干净/最新交接，上轮本轮progress。08d490路径护栏，先MODEL_ADAPTER_CONTRACT后实现，6b432b锁固定Qwen2-VL-2B元数据11件/采用源码7件/权重期待2片。真实PIL图像/文字槽顺序进入模板和处理器，保存prompt/张量/映射；同库model_run先落盘，关闭Store写者后处理，结束原答/候选/回执同事务。原operator来源、旧A/packet/workspace与Lab96均不改。

6a8beb启动88529，等待期间64eb53确认具体PID仍活，不重启；dd7c9b只独立诊断处理器初始化，55c0f6原检查终止32全过。911169读实际报告：541输入token、每图60视觉token、480×1176像素数组、重复块和NPZ真实一致；作者控制覆盖坏JSON/UTF8/截断/缺失/撤权/幂等，真实CLI无权重返回3且归档失败，重试不重生成。没有完整模型调用。

读回发现生成已返回但解码出错会丢ID，3b1b29保留v1并新增v2先存完整返回序列/前缀、已有原解码和执行阶段。2aa6f1补查56119，5ac238终止十项全过；8b7638读v2报告/生成/CLI，首轮DB不变。00d6ef记录已有resolution环境Pillow12.3.0/jsonschema4.26.0等，区别上轮全局源码环境，不安装、不改旧依赖、不称独立发行验收。

正文新增7.1—7.12，a78bbb完整作者读回。4dc426静态v5通过：67072B/0d788cfb、7节74小节81公式30显示10来源4图，旧六节正文保持。D设计完整写出A六题/B八题、图声来源与核听、三轴条件、CPU/单卡/精度/2和4副本/双卡分层、ASR固定身份、分母/计时/内存/恢复/训练独立条件；B仍计划。采用turn893处理器源码指定路径和turn894 Accelerate device_map/hooks段，375be5缓存两文档，下载不等于整页读完；无新增论文/Datawhale信用。

abd667核首次源副本、旧六节/旧1607保持。下一步B素材/Whisper派生、新素材输入/新Vue与独立安装、第8节题解交互/审校正式1618；D设计不重复写，GPU扩展仍可选设计，不默认跑大模型。全书后续范围保持，Goal active。88529/56119/80331均终止，无活进程。无新代理、依赖安装、VLM/ASR/OCR/TTS、权重、GPU/DDP、build/browser；正式244+7。历史后缀12558B固定、课程前缀、日志追加，持续私有同步。验收清单research/evidence-assistant-model-acceptance-v1.json。
'''
p='research/implementation-log.md';before=raw(p);assert before==old(p);(ROOT/p).write_bytes(before+log.encode('utf-8'))
lab='labs/114-multimodal-evidence/'
for p in ['research/evidence-candidate-static-v5.json',lab+'results/model-first-v1/report.json',lab+'results/model-decode-v2/report.json']:assert json.loads(raw(p))['passed']
changed=set(subprocess.check_output(['git','diff','--name-only','-z'],cwd=ROOT).decode().split('\0'))
changed.update(subprocess.check_output(['git','ls-files','--others','--exclude-standard','-z'],cwd=ROOT).decode().split('\0'));changed.discard('')
root_files={'HANDOFF.md','research/curriculum-multimodal.md','research/implementation-log.md',candidate,'research/check-evidence-model-v2.py','research/check-evidence-candidate-v5.mjs','research/evidence-candidate-static-v5.json','research/finalize-evidence-assistant-model-v1.py','research/manifests/multimodal-evidence-assistant-model-primary-v1.json','research/reading/multimodal-evidence-assistant-model-v1.md','research/reading/multimodal-evidence-assistant-intake-v4.md'}
assert all(p in root_files or p.startswith(lab) for p in changed)
paths=sorted(changed|{'labs/96-assistant-delivery/src/llm_study_assistant/store.py','labs/96-assistant-delivery/src/llm_study_assistant/jsonio.py','research/manifests/multimodal-resolution-qwen2-vl-code-v1.json'})
receipt={'date':'2026-10-19','parent_commit':PARENT,'accepted_batch':True,'scope':'Qwen source adapter and actual processor/state checks; chapter1618 section7 and full model experiment design',
 'goal_status':'active','previous_turn':'progress','this_turn':'progress','candidate':identity(candidate),'candidate_sections':7,'candidate_subsections':74,'math':81,'display_math':30,'sources':10,
 'prior_six_section_body_preserved':True,'first_checks':32,'first_evidence':'55c0f6','decode_v2_checks':10,'decode_evidence':'5ac238','static_evidence':'4dc426','author_section_read':'a78bbb',
 'current_entrypoint':lab+'model_cli_v2.py','current_adapter':lab+'qwen_adapter_v2.py','full_experiment_design':lab+'MODEL_EXPERIMENT_DESIGN_V1.md',
 'B_materials_status':'planned_not_produced_or_audited','model_weights_downloaded':False,'model_forward_runs':0,'model_generate_runs':0,'actual_tokenizer_and_image_processor':True,
 'ASR_runs':0,'OCR_runs':0,'TTS_runs':0,'GPU_used':False,'new_agents':0,'environment_installed':False,'installed_release_validated':False,'new_paper_reading_credit':False,'new_Datawhale_reading_credit':False,
 'runtime_environment':json.loads(raw(lab+'results/model-environment-v1.json')),'whole_assistant_complete':False,'whole_book_complete':False,'formal1618':False,
 'browser_run':False,'production_build':False,'site_content_pages':244,'site_navigation_pages':7,'public_release':False,'active_processes_remaining':False,
 'handoff_suffix':{'bytes':len(suffix),'sha256':hashlib.sha256(suffix).hexdigest()},'curriculum_prefix_only':True,'implementation_log_append_only':True,
 'next':'B素材与核对、Whisper派生接口、新素材入口/Vue界面/独立安装；第8节六题交互和全章审校正式1618。全书后续范围保持。','files':[identity(p) for p in paths]}
OUT.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'bindings':len(paths),'candidate':receipt['candidate'],'goal_status':'active'},ensure_ascii=False))
