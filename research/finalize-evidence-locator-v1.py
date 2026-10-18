"""Append one checkpoint and bind the accepted finite Lab114 batch, preserving older work."""
from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[1];PARENT='f953826d48d31c4ad36e55bf2ede47a0e3ef3c1a'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==PARENT
def data(p):return (ROOT/p).read_bytes()
def old(p):return subprocess.check_output(['git','show',PARENT+':'+p],cwd=ROOT)
def identity(p):
 b=data(p);return {'path':p,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
for p in ['research/reading/multimodal-evidence-course-candidate.md','research/reading/multimodal-evidence-intake-design-v1.md']:
 assert data(p)==old(p),p
checkpoint='''> **最新续作定位（1618前三节与Lab114定位层）**：2026-10-19，Goal active，父f953826d。1617正式验收已闭合，继续原批准可回看图像/声音证据综合项目，顺延为1618/Lab114。新候选必须使用research/reading/multimodal-evidence-assistant-course-candidate.md，新完整设计为multimodal-evidence-assistant-intake-design-v1.md；不含assistant的同名文件属于旧1607，已逐字节恢复，不能覆盖。
>
> **本批真实成果**：新候选23911B/SHA55fc5390d7c992686197b8e7a5ef558d89a596d94bc50373e7245e2a149849b4，三节28小节/57公式/19显示/4来源/4图，作者完整分段读回，ff6a24静态v2通过。Lab114先合同后实现，7d17d5四资产十视图，3bdd32首次49检查通过；13c019只读CLI另12检查通过。位置有效仍unreviewed，错列/原件/时间/版本边界均保留。仅4张图实际看，合成音非人声且未播放，无OCR/ASR或模型质量。
>
> **命名事故已恢复**：7bf5cd发现同名旧研究稿被覆盖，3a1a0b确认属1607，c7377a恢复旧候选65950B/647c8af3与旧设计10882B/202f8a91，新1618移到assistant路径且内容SHA不变。静态v1旧路径作为历史保留，v2指新路径；冻结合同旧设计指针用CONTRACT_PATH_CLARIFICATION_V1.md纠正。旧正式页/实验/研究稿最终无改动。详见reading/multimodal-evidence-locator-runtime-v1.md、intake-v1.md与research/evidence-locator-acceptance-v1.json。
>
> **直接继续**：第4节模型实际输入、媒体槽/派生OCR-ASR/材料包/预算，接候选机械核查与人工审核、版本/权限/保存回执、本地助手实际接入；完整B/C/D实验、后半章、六题/交互、正式1618与网站验收。Lab96仍是文本接口，不能把图片路径塞quote或仅文字桥接当完整多模态支持。前三节/A不重做，也不等于完整项目。后续多模态收束、第17编、家族、原文、Datawhale、全书验收/最终公开范围保持。
>
> **边界与状态**：上轮本轮均progress，7bf5cd PRIVATE，持续私有commit/push。没有新模型/optimizer/GPU/DDP/权重/项目依赖/独立代理/论文或Datawhale通读；四文档只记指定部分阅读。无活进程或待poll。正式仍244+7，无本批build/browser/正式1618。历史后缀12558B固定、课程前缀、日志追加，完整首版前不公开。
>

'''
for name in ['HANDOFF.md','research/curriculum-multimodal.md']:
 before=data(name);assert before==old(name)
 head,body=before.split(b'\n',1)
 (ROOT/name).write_bytes(head+b'\n\n'+checkpoint.encode('utf-8')+body)
 assert data(name).split(checkpoint.encode('utf-8'),1)[1]==body
suffix=data('HANDOFF.md').split('下方保留历史迁移记录。'.encode('utf-8'),1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
log='''
## 2026-10-19 — 1618前三节与Lab114原件/位置层

父f953826d48d31c4ad36e55bf2ede47a0e3ef3c1a，85fa11初始干净/Goal active，上轮本轮progress。6498f8读原批准末单元，结合正式1617顺延1618/Lab114。先完整intake设计与A合同，再实现四原件/十视图、身份和逆几何/时间解析。旧Lab96文本接口范围0740bc/6e05e4核对，不擅称已接多模态。b8b458缓存四限定文档，e89733/63ae58/5c7983实际选段读取，读取范围和下载状态分开；无新论文/Datawhale通读。

7d17d5构建bundle，catalog703d5271；3bdd32首次49项全过，包括独立逐像素/PCM、Fraction边界、错列保持unreviewed、状态/路径/修改副本。13c019另12项实际CLI/严格JSON/输出保护全过，原坏输入和stdout/stderr保留。43b7e3核四源、55输出绑定及核心与保存副本一致。无模型/optimizer/GPU/DDP/听感；合成音无语音。4图实看，context裁掉表头上缘、number缺行列如实写进正文和README。

新候选第1—3节28小节，3928d5/c503b7/ab020a作者完整分段读回；00de67读回代码/README/措辞。整文件补丁一行缺前导加号失败且未落盘，改分节写入；2c68f3静态v1通过57公式/19显示/4图/4来源。提交前7bf5cd暴露新稿误用了旧1607两文件名，3a1a0b核旧候选65950B/647c8af3、旧设计10882B/202f8a91；c7377a逐字节恢复旧稿，新1618移到multimodal-evidence-assistant-course-candidate.md及assistant-intake-design-v1.md。新正文23911B/55fc5390不变，ff6a24静态v2仅复核新路径；v1原路径报告保留并说明映射。冻结合同旧指针由独立PATH_CLARIFICATION纠正，不改源/预期/结果。805583旧稿diff为空，所有旧正式内容/实验未改。

完整助手、模型可见媒体包/派生文字、审核/保存、B/C/D、后半章、六题交互、正式1618与网站验收仍待。下一步直接第4节与对应材料包合同，不能把CLI定位层或文字桥接替代最终项目。后续多模态收束、第17编、家族、原文、Datawhale、全书验收与完整首版公开全范围保持。7bf5cd仓库PRIVATE；无活进程/新代理/依赖安装。历史12558B固定、课程前缀、日志追加。接收清单research/evidence-locator-acceptance-v1.json。
'''
before=data('research/implementation-log.md');assert before==old('research/implementation-log.md')
(ROOT/'research/implementation-log.md').write_bytes(before+log.encode('utf-8'))
assert data('research/implementation-log.md').startswith(before)
for p in ['research/evidence-candidate-static-v2.json','labs/114-multimodal-evidence/results/locator-first-v1/report.json','labs/114-multimodal-evidence/results/cli-first-v1/report.json']:
 assert json.loads(data(p))['passed']
paths=['HANDOFF.md','research/curriculum-multimodal.md','research/implementation-log.md',
 'research/acquire-multimodal-evidence-sources-v1.py','research/check-evidence-candidate-v1.mjs','research/check-evidence-candidate-v2.mjs',
 'research/check-evidence-cli-v1.py','research/evidence-candidate-static-v1.json','research/evidence-candidate-static-v2.json',
 'research/manifests/multimodal-evidence-primary-v1.json','research/reading/multimodal-evidence-assistant-course-candidate.md',
 'research/reading/multimodal-evidence-assistant-intake-design-v1.md','research/reading/multimodal-evidence-intake-v1.md',
 'research/reading/multimodal-evidence-locator-runtime-v1.md','research/reading/multimodal-evidence-primary-v1.md','research/finalize-evidence-locator-v1.py']
paths.extend(p.relative_to(ROOT).as_posix() for p in sorted((ROOT/'labs/114-multimodal-evidence').rglob('*')) if p.is_file() and '__pycache__' not in p.parts)
assert len(paths)==len(set(paths))
receipt={'date':'2026-10-19','parent_commit':PARENT,'accepted_batch':True,'scope':'1618 candidate sections1-3 and Lab114 A identity/locator layer only',
 'goal_status':'active','previous_turn':'progress','this_turn':'progress','complete_project':False,'whole_book_complete':False,
 'candidate':identity('research/reading/multimodal-evidence-assistant-course-candidate.md'),'candidate_sections':3,'candidate_subsections':28,'math':57,'display_math':19,'sources':4,'figures_viewed':4,
 'source_assets':4,'views':10,'locator_checks':49,'locator_evidence':'3bdd32','cli_checks':12,'cli_evidence':'13c019','identity_evidence':'43b7e3','static_evidence':'ff6a24',
 'preserved_old_files':[identity(p) for p in ['research/reading/multimodal-evidence-course-candidate.md','research/reading/multimodal-evidence-intake-design-v1.md']],
 'relocation':{'first_report':'research/evidence-candidate-static-v1.json','old_report_path':'research/reading/multimodal-evidence-course-candidate.md','current_path':'research/reading/multimodal-evidence-assistant-course-candidate.md','bytes':23911,'sha256':'55fc5390d7c992686197b8e7a5ef558d89a596d94bc50373e7245e2a149849b4','old_path_restored_to_1607':True},
 'model_runs':0,'optimizer_calls':0,'GPU_used':False,'DDP_processes':0,'auditory_review':False,'new_independent_agent':False,'new_paper_reading_credit':False,'new_Datawhale_reading_credit':False,
 'formal1618':False,'production_build':False,'browser_run':False,'site_content_pages':244,'site_navigation_pages':7,'project_dependencies_changed':False,
 'repository_visibility':'PRIVATE','repository_evidence':'7bf5cd','public_release':False,'live_processes_started':False,
 'handoff_suffix':{'bytes':len(suffix),'sha256':hashlib.sha256(suffix).hexdigest()},'implementation_log_append_only':True,'curriculum_prefix_only':True,
 'next':'第4节与模型实际输入/媒体槽/派生文字合同，接机械核查/人工审核/保存回执及本地助手，完整B/C/D、后半章、六题交互、正式1618网站；后续全书范围保持。',
 'files':[identity(p) for p in paths]}
with (ROOT/'research/evidence-locator-acceptance-v1.json').open('x',encoding='utf-8',newline='\n') as f:json.dump(receipt,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'bindings':len(paths),'candidate':receipt['candidate'],'old_1607_restored':True,'whole_project_complete':False},ensure_ascii=False))
