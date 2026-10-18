"""Bind the actual same-database source checks; do not claim an installed release."""
from pathlib import Path
import hashlib,json,re,subprocess
ROOT=Path(__file__).resolve().parents[1];PARENT='1ebffc0ca99437ac750549162764bfb6b0b32ceb'
OUT=ROOT/'research/evidence-assistant-state-acceptance-v1.json';assert not OUT.exists()
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==PARENT
def raw(p):return (ROOT/p).read_bytes()
def old(p):return subprocess.check_output(['git','show',PARENT+':'+p],cwd=ROOT)
def identity(p):
 b=raw(p);return {'path':p,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
candidate='research/reading/multimodal-evidence-assistant-course-candidate.md'
def body(data):return re.sub(r'^> 制作状态：[^\n]*\n\n','',data.decode('utf-8').split('\n# ',1)[1],count=1,flags=re.M)
prior=body(old(candidate));assert body(raw(candidate)).split('\n## 6 ',1)[0]==prior
for p in ['research/reading/multimodal-evidence-course-candidate.md','research/reading/multimodal-evidence-intake-design-v1.md']:
 assert raw(p)==old(p)
checkpoint='''> **最新续作定位（1618持久同库后端与第6节）**：2026-10-19，Goal active，父1ebffc0c。正文仍用research/reading/multimodal-evidence-assistant-course-candidate.md；旧五节保持，新增第6节14小节，现53876B/SHA79e4eaddaeb4cbb542b95d806090fe74d0377699237cd510007650f6da8ccb26，六节62小节/73公式/26显示/8来源/4图。8497f1作者完整读新节，f98e43严格静态v4通过。旧1607同名研究稿未改。
>
> **真实同库实现**：Lab114复用未改Lab96 Store/jsonio写锁/事务/snapshot，媒体字节、当前状态、候选、人工审核、笔记修订与回执进入同一app.sqlite3的三扩展表，旧任务/actor/全局写审核开关实际生效。packet_v3只抽字节读取接口。当前workspace_cli_v2.py/workspace_v2.py；v1与首次结果保留。持久后端和第6节不要再列待首次制作，但新版UI/独立发行仍待。
>
> **实际检查**：38f007首轮42项含真实提交前退出73回滚、提交后退出74笔记/回执保留且原ID重试仍修订1、旧新写者锁、COMMIT busy回滚、撤权/换版/破坏副本。f18524补14项核旧表记录一致、审核覆盖、坏UTF-8及媒体/owner。v2补当前阶段投影和读ID类型，aff51c限定10项通过；581755十二独立CLI演示走完prepare/作者候选/审核/保存/重开/媒体。均无模型或人工外部代理判读信用。110538核55首轮产物及源码副本/旧文件身份。
>
> **环境与交接**：本批实际Python3.13.7/SQLite3.50.4/Pillow12.0.0/jsonschema4.25.1，旧Lab96发行声明jsonschema4.26.0；3b0724记录差异，未改旧pin或安装新包。SOURCE_ENVIRONMENT_V1与requirements-source-v1界定源码验证，不能当安装版验收。详见reading/multimodal-evidence-assistant-state-v1.md、assistant-intake-v3.md和research/evidence-assistant-state-acceptance-v1.json。
>
> **直接继续**：B原创讲解素材与真实模型适配、完整D资源/多GPU设计及第7—8节；接新版Vue界面、统一依赖/脱离源码安装、六题与交互、全章审校/正式1618/网站验收。不能把源码CLI当完整应用发行，不能仅文字桥接替代直接图像路径。后续多模态收束、第17编、家族、原文、Datawhale、整书验收与完整首版公开全范围保持。
>
> **状态**：上轮本轮progress，110538 PRIVATE，持续私有commit/push、不公开。无模型/ASR/OCR/tokenizer/optimizer/GPU/DDP/新代理/依赖安装/论文或Datawhale通读；只SQLite指定文档段落。68906和8828均终止，无活进程/待poll；站仍244+7，无本批build/browser/正式1618。历史后缀12558B固定、课程前缀、日志追加。
>

'''
for p in ['HANDOFF.md','research/curriculum-multimodal.md']:
 before=raw(p);assert before==old(p);head,tail=before.split(b'\n',1)
 (ROOT/p).write_bytes(head+b'\n\n'+checkpoint.encode('utf-8')+tail)
 assert raw(p).split(checkpoint.encode('utf-8'),1)[1]==tail
suffix=raw('HANDOFF.md').split('下方保留历史迁移记录。'.encode('utf-8'),1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
log='''
## 2026-10-19 — 1618同库持久审核/笔记/回执及第6节

父1ebffc0ca99437ac750549162764bfb6b0b32ceb，0f87f9初始干净/active，上轮本轮progress。先读旧Store217/jsonio124全文与Runtime限定范围，f80f81确认新路径未用，先WORKSPACE_CONTRACT再bridge/SQLiteBundle/Workspace/CLI。旧Store的写锁/BEGIN IMMEDIATE/DELETE/EXTRA/snapshot真实复用，旧任务/actor/全局policy开关生效，扩展三表记录不可变对象/head/BLOB。packet_v3只抽读catalog/view bytes接口，旧A/packet-v1-v2保持。

aa238d运行68906，38f007终止exit0首次42全过：十视图文件/DB一致、idempotent、审查快照/修订、同库旧新锁、busy rollback、撤权历史与损坏拒绝。独立检查器实际在COMMIT前退出73（重开note0/receipt not_found），提交后返回前退出74（note r1/receipt committed，原ID重试仍r1）。故障只在新副本，非断电证明。0c49de实际读保存42项及关键输出。f18524补14项含旧表全部记录摘要、坏UTF-8 Base64、审核边界/媒体撤权/任务owner，并只读补核首次busy的note/head及receipt均0。旧表一致核后再加foreign-owner作者控制，未冒称多用户认证。

e61149保留v1，以v2加当前阶段投影与读取ID类型边界；aff51c限定10项通过、重现旧ProgrammingError、首次DB SHA不变。2780c5/359124/0c49de完整读当前Workspace/CLI。a2c560运行演示8828，581755终止exit0：12独立CLI用真实返回ID走完初始化/任务/enable/adopt/prepare/作者候选和审核/save/重开/媒体，不把作者fixture当模型成绩。无活句柄。

正文第6节14小节，8497f1完整作者读回；72120e确认旧五节正文原字节保持，f98e43静态v4：53876B/79e4eadd，62小节73公式26显示8来源4图4JSON块。SQLite文档只采用Transaction2.1—2.3、Isolation相关段和EXTRA，turn891/Context7/d5a582按实际范围记录；6c4b05缓存三件不计全文，无新增论文/Datawhale信用。实际COMMIT busy现象不被BEGIN成功描述抹去。

8497f1发现实际jsonschema4.25.1与旧pyproject4.26.0不一致，3b0724保存源码环境Python3.13.7/SQLite3.50.4/Pillow12.0.0/jsonschema4.25.1；新增SOURCE_ENVIRONMENT/requirements-source，未改旧pin或安装新包，不称安装验收。110538核55原产物和v1源副本、3缓存SHA、旧站/原Lab96/101/104/1607/A/packet不改，PRIVATE。下一步B素材/真实模型适配/完整D、第7—8节、新Vue界面/独立包统一依赖与安装、题解交互/正式1618；全书后续范围保持。无模型/ASR/OCR/tokenizer/optimizer/GPU/DDP/新代理/build/browser，正式244+7。历史后缀12558B固定、课程前缀、日志追加。清单research/evidence-assistant-state-acceptance-v1.json。
'''
before=raw('research/implementation-log.md');assert before==old('research/implementation-log.md')
(ROOT/'research/implementation-log.md').write_bytes(before+log.encode('utf-8'));assert raw('research/implementation-log.md').startswith(before)
for p in ['research/evidence-candidate-static-v4.json','labs/114-multimodal-evidence/results/workspace-first-v1/report.json','labs/114-multimodal-evidence/results/workspace-edges-v1/report.json','labs/114-multimodal-evidence/results/workspace-read-v2/report.json','labs/114-multimodal-evidence/results/workspace-walkthrough-v1/walkthrough.json']:
 assert json.loads(raw(p))['passed']
lab='labs/114-multimodal-evidence/'
paths=['HANDOFF.md','research/curriculum-multimodal.md','research/implementation-log.md',candidate,
 'research/check-evidence-workspace-read-v2.py','research/check-evidence-candidate-v4.mjs','research/evidence-candidate-static-v4.json',
 'research/manifests/multimodal-evidence-assistant-state-primary-v1.json','research/reading/multimodal-evidence-assistant-state-v1.md','research/reading/multimodal-evidence-assistant-intake-v3.md','research/finalize-evidence-assistant-state-v1.py',
 'labs/96-assistant-delivery/src/llm_study_assistant/store.py','labs/96-assistant-delivery/src/llm_study_assistant/jsonio.py','labs/96-assistant-delivery/pyproject.toml']
paths += [lab+n for n in ['README.md','WORKSPACE_CONTRACT_V1.md','WORKSPACE_READ_CLARIFICATION_V2.md','SOURCE_ENVIRONMENT_V1.md','requirements-source-v1.txt','legacy_bridge_v1.py','packet_v3.py','workspace_v1.py','workspace_v2.py','workspace_cli_v1.py','workspace_cli_v2.py','workspace_fault_actor_v1.py','probe_workspace_v1.py','probe_workspace_edges_v1.py','workspace_walkthrough_v1.py','results/workspace-environment-v1.json']]
for directory in ['workspace-first-v1','workspace-edges-v1','workspace-read-v2','workspace-walkthrough-v1']:
 paths.extend(p.relative_to(ROOT).as_posix() for p in sorted((ROOT/lab/'results'/directory).rglob('*')) if p.is_file() and '__pycache__' not in p.parts)
assert len(paths)==len(set(paths))
receipt={'date':'2026-10-19','parent_commit':PARENT,'accepted_batch':True,'scope':'same-database source backend/CLI and1618 section6; standalone UI release and model adapters pending',
 'goal_status':'active','previous_turn':'progress','this_turn':'progress','candidate':identity(candidate),'candidate_sections':6,'candidate_subsections':62,'math':73,'display_math':26,'sources':8,
 'prior_five_section_body_bytes_preserved':len(prior.encode('utf-8')),'first_checks':42,'first_evidence':'38f007','supplemental_checks':14,'supplemental_evidence':'f18524','read_v2_checks':10,'read_evidence':'aff51c','walkthrough_CLI_processes':12,'walkthrough_evidence':'581755',
 'controlled_process_exit_codes':[73,74],'power_loss_tested':False,'shared_legacy_writer_lock_tested':True,'legacy_table_normal_operation_records_preserved':True,
 'current_entrypoint':lab+'workspace_cli_v2.py','identity_evidence':'110538','static_evidence':'f98e43','runtime_environment':json.loads(raw(lab+'results/workspace-environment-v1.json')),
 'installed_release_validated':False,'legacy_dependency_mismatch_retained':True,'whole_assistant_complete':False,'whole_book_complete':False,'formal1618':False,
 'model_runs':0,'ASR_runs':0,'OCR_runs':0,'tokenizer_runs':0,'optimizer_calls':0,'GPU_used':False,'DDP_processes':0,'new_independent_agent':False,'new_paper_reading_credit':False,'new_Datawhale_reading_credit':False,
 'production_build':False,'browser_run':False,'project_dependencies_installed':False,'active_processes_remaining':False,'site_content_pages':244,'site_navigation_pages':7,'repository_visibility':'PRIVATE','public_release':False,
 'handoff_suffix':{'bytes':len(suffix),'sha256':hashlib.sha256(suffix).hexdigest()},'curriculum_prefix_only':True,'implementation_log_append_only':True,
 'next':'B原创讲解素材与真实模型适配、完整D资源和第7—8节；新版Vue界面、统一依赖及脱离源码安装、六题交互、全章审校和正式1618。完整全书后续范围保持。',
 'files':[identity(p) for p in paths]}
with OUT.open('x',encoding='utf-8',newline='\n') as f:json.dump(receipt,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'bindings':len(paths),'candidate':receipt['candidate'],'prior_body_bytes':receipt['prior_five_section_body_bytes_preserved'],'installed_release_validated':False},ensure_ascii=False))
