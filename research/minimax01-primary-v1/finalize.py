from pathlib import Path
from collections import Counter
import ast,hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax01-primary-v1'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='a50985cb52ffea5b18c8d2b0c99fb4b707c4a208'
pages=[json.loads(x) for x in (R/'research/reading/minimax01-v1-pages.jsonl').read_bytes().splitlines()]
assert [x['printed_page'] for x in pages]==list(range(1,69))
assert sum(x['page_png_actually_viewed'] for x in pages)==48
for row in pages:
 n=row['printed_page'];assert sha(C/f'page-{n:02d}.txt')==row['text_sha256']
 if row['page_png_actually_viewed']:assert sha(C/f'view-{n:02d}.png')==row['png_sha256']
read_progress=read(D/'reading-progress.json');assert read_progress['paper_bibliography_entries']==114
render=read(D/'render-v1.json');assert len(render)==68 and all(x['exit_code']==0 for x in render)
extraction=read(D/'extraction.json');assert extraction['pages']==68 and len(extraction['unresolved_surrogates'])==16
result=read(D/'cpu-formulas-v1/results.json');prov=read(D/'cpu-formulas-v1/provenance.json')
assert sha(D/'check-formulas.py')==prov['script_sha256'] and sha(D/'cpu-formulas-v1/results.json')==prov['results_sha256']
assert result['checks']=={'datasets':243,'block_comparisons':972,'query_outputs':2106,'prefix_resume_splits':1863,'future_perturbations':216,'tree_summaries':972}
assert len(result['contract_rejections'])==11
portable=read(D/'portability.json');assert portable['result_bytes_identical'] and portable['results_sha256']==prov['results_sha256']
assert not Path(portable['outside_path']).exists()
scorer=read(D/'scorer-check.json');assert scorer['score_response_calls']==25 and scorer['process_log_drops_present_response']
assert sha(R/scorer['source'])==scorer['source_sha256']
study=read(D/'static-study.json');assert study['passed'] and sha(R/study['path'])==study['sha256']
for p in D.glob('*.py'):ast.parse(p.read_text(encoding='utf-8'))
assert not subprocess.check_output(['git','diff','--name-only','--','docs','labs','tests'],cwd=R).strip()
manifest=R/'research/manifests/minimax01-primary-v1.json';m=read(manifest);assert len(m['sources'])==42
for row in m['sources']:
 assert row['status']==200 and sha(R/row['path'])==row['sha256']
 if row['path'].endswith('/paper.pdf'):row['current_read_state']='68_page_text_read_with_bounded_48_page_visual_review'
 elif row['path'].endswith('/paper.html'):row['current_read_state']='selected_page36_paragraphs_and_bibliography_inventory_read_not_full_HTML'
 elif row['path'].endswith('/abstract.html'):row['current_read_state']='metadata_abstract_and_license_pointer_inspected'
cache=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(C.rglob('*')) if p.is_file()]
assert subprocess.check_output(['git','check-ignore',(C/'paper.pdf').relative_to(R).as_posix()],cwd=R).strip()
file_reads=[json.loads(x) for x in (R/'research/reading/minimax01-primary-files-v1.jsonl').read_bytes().splitlines()]
assert len(file_reads)==14 and sum(x['status']=='duplicate_text_mapped' for x in file_reads)==4
reconcile=read(D/'existing-reading-reconciliation.json');assert reconcile['matched_records']==47 and reconcile['new_full_read_credit']==0
text=(C/'layout-normalized.txt').read_text(encoding='utf-8')
figures=sorted({int(n) for n in re.findall(r'Figure\s+(\d+)\s*\|',text)})
tables=sorted({int(n) for n in re.findall(r'Table\s+(\d+)\s*\|',text)})
assert figures==list(range(1,18)) and tables==list(range(1,15))
accept={'date':'2026-10-23','parent_commit':parent,'goal_status':'active','scope':'MiniMax01 full report text, bounded visuals and release-file reading, original exact arithmetic and bounded upstream scorer checks; remaining model code and complete lab/formal integration pending',
 'paper_version':'2501.08313v1','paper_pdf_bytes':(C/'paper.pdf').stat().st_size,'paper_pdf_sha256':sha(C/'paper.pdf'),
 'paper_text_pages':68,'page_PNGs_actually_viewed':48,'extra_PDF_detail_viewed':1,'figures':17,'tables':14,'numbered_equations':16,'main_bibliography_entries':114,
 'all_micro_visual_labels_claimed_read':False,'visual_scope':read_progress['visual_limits'],'source_acquisitions':42,
 'fixed_revisions':m['fixed_revisions'],'file_read_scopes':10,'license_duplicate_mappings':4,'existing_reading_reconciliation':reconcile['counts'],
 'new_Datawhale_full_read_credit':0,'math_successful_runs':2,'math_unique_checks':result['checks'],'function_contract_rejections_per_run':11,'CLI_contract_rejections':2,
 'math_results_sha256':prov['results_sha256'],'scorer_check':scorer,'upstream_execution':True,
 'upstream_execution_scope':'Only three AST-extracted scorer functions; 25 score calls/1 process_log call plus label mapping; not full modules, model or CLI.',
 'new_model_calls':0,'new_tokenizer_processor_calls':0,'new_training_updates':0,'new_backward_calls':0,'GPU_calls':0,'fees':0,'new_dependencies':0,'new_agents':0,
 'candidate':study,'formal_content_unchanged':294,'navigation_unchanged':7,'public_release':False,'full_edition_acceptance':False,
 'pending':['Text model source357-1701 and chosen dependencies/cache paths','VL processing/model adopted paths and original visual checks',
 'MR-NIAH source data/response adaptation and evaluation limits','Model family candidate and complete Lab136 training/resource design/package','Formal pages/interactions/browser acceptance','M1/CISPO and later MiniMax versions, multimodal, all other goal scope'],
 'no_live_commands_browser_or_preview':True}
writes={D/'cache-file-index.json':pack(cache),R/'research/minimax01-primary-acceptance-v1.json':pack(accept),manifest:pack(m)}
for p in [D/'cache-file-index.json',R/'research/minimax01-primary-acceptance-v1.json']:assert not p.exists()
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
note='''

> **最新续作定位（MiniMax01全文与算术核查）**：2026-10-23，Goal active，父a50985cb。2501.08313v1的68页文本、48页PNG与1细节已读，17图14表16编号式/114主书目；图17外圈微字和嵌套案例科学图保留具体范围。8节6答案带读候选已写，正式仍294内容+7导航。详research/reading/minimax01-primary-v1.md及minimax01-primary-acceptance-v1.json。
>
> **固定来源/旧账**：GitHub57cf223b、HF Text a7351bf2/VL308b7993，共42获取项。10实际文件范围+4许可重复映射，Text模型只读1—356行，剩余代码不冒称已读。47旧记录对账（39直接MiniMax/4相关/3上下文/1数学同名），0新Datawhale通读信用；既有7图不重新记看图。
>
> **实际检查**：原创Fraction243输入/972分块/2106查询/1863前缀恢复/216未来扰动/972树合成，每run11函数拒绝；内外中文空格两次同SHA ba304c5f，另2CLI拒绝。手算2/3/9，错更新10.5，未重置跨样本3→4，同状态softmax1/0。0模型/分词/图像处理/训练/反向/GPU/费用/依赖/新代理。
>
> **上游执行边界**：确有3个已读MR-NIAH函数AST执行，25计分/1响应提取及标签映射，不得写成零上游执行。标签20种/3—6片段；大小写/否定/道歉规则及process_log空response占位均核。不是论文分数复现，也不据此否定原成绩。未执行上游模块顶层或CLI。
>
> **直接下一步**：补固定Text模型357—1701及缓存/解码采用范围、VL处理器与视觉链路、MR-NIAH数据/响应适配，再MiniMax01模型专题与完整Lab136训练/资源设计、包、交互和正式验收。M1/CISPO、M2中间版本、M3/M3.1与多模态继续；GLM媒体/其他家族/Datawhale/整书范围不缩。B音频沿确认。
>
> **收尾**：当前命令全部终态，无浏览器/预览/待poll；上游缓存ignored，维护首LF/历史12558B尾/日志前缀/非MiniMax对象保护，持续私有commit/push。首版完整验收前不公开、不部署、不标complete。
>
'''
p=R/'HANDOFF.md';old=p.read_bytes();n=old.index(b'\n')+1;add=note.replace('\n','\r\n').encode();new=old[:n]+add+old[n:]
assert new[n+len(add):]==old[n:] and hashlib.sha256(new[-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2';writes[p]=new
p=R/'research/implementation-log.md';old=p.read_bytes()
note='''

## 2026-10-23 MiniMax01完整文本与有界源码/算术研究

父a50985cb。固定2501.08313v1 PDF5552980B/SHAe5fe73cf，68文本页、48页PNG和图17一处细节，主17图14表16编号式114书目；微字与案例内嵌科学图保留范围，不代读外链/被译论文。722合法代理码元对合并、16落单显式标记并核像素；截断与第36页布局问题补读。带读候选8节6答案2严格KaTeX，未接正式页，仍294+7。

固定GitHub57cf223b、Text a7351bf2、VL308b7993，42获取项不当全文；10实际文件范围与4相同许可文本映射，Text模型1—356读/其余待。47旧Datawhale记录身份与范围对账，0新通读信用。原文保留消融例外、MTOB终分/增量、视觉训练量不一致和评测预算差异；RoPE阶段解释已核。

原创Fraction两成功运行（含外部中文空格）同SHAba304c5f；243唯一输入、每run972分块/2106查询/1863恢复/216未来扰动/972树合成，11函数拒绝/另2CLI拒绝。0模型/训练/反向/GPU/费用/依赖/新代理。上游有界执行为三个MR-NIAH评分函数，25计分/1响应提取加标签映射；20标签拆3—6片段，process_log空响应与大小写/否定/道歉边界实证，不运行CLI或模型、不冒充论文复现。

完整Lab136设计/训练扩展/包及正式交互尚待，下一补缓存/视觉固定源码和评分数据路径，再模型候选与正式集成；M1/CISPO至现代、多模态、其他家族、Datawhale与全书验收继续。B音频确认沿用。当前命令终态、无浏览器预览；维护历史保护，持续私有备份。详reading/minimax01-primary-v1.md和minimax01-primary-acceptance-v1.json。Goal active。
'''
writes[p]=old+note.replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';old=p.read_bytes();n=old.index(b'\n')+1
add='\r\n> 2026-10-23续更：MiniMax01 v1的68文本页/48页PNG/1细节、10固定文件范围/4许可重复映射、原创243组分块算术和MR-NIAH有界计分核查完成研究批；带读候选未正式集成，仍294内容+7导航。下一Text剩余缓存/解码与VL处理链、真实响应适配、模型专题和完整Lab136/正式验收，再全家族及其余整书范围。旧47记录对账不重复记新通读；详reading/minimax01-primary-v1.md。\r\n'.encode()
writes[p]=old[:n]+add+old[n:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n'
start=s.rfind('{',0,s.index('"family": "MiniMax"'));obj,length=json.JSONDecoder().raw_decode(s[start:]);end=start+length
assert obj['family']=='MiniMax' and obj['entries']==[]
obj['entries']=[{'name':'MiniMax-01 Text and VL','url':'https://arxiv.org/abs/2501.08313v1','state':'68_page_text_bounded_visuals_10_release_scopes_original_arithmetic_and_scorer_checks_done_remaining_code_lab_formal_pending',
 'source_manifest':'manifests/minimax01-primary-v1.json','reading_record':'reading/minimax01-primary-v1.md','acceptance':'minimax01-primary-acceptance-v1.json',
 'paper_candidate':'research/minimax01-primary-v1/paper-candidate.md','github_revision':m['fixed_revisions']['github'],'hf_text_revision':m['fixed_revisions']['text'],'hf_vl_revision':m['fixed_revisions']['vl'],
 'execution':'2 original Fraction runs;243 unique inputs;3 AST scorer functions with25 scoring calls/1 process_log;no model/GPU/training',
 'pending':'Text model357-1701 and cache/VL adopted paths;MR-NIAH response adapter/data;full Lab136 and model/formal integration'}]
obj['entries']+=read(D/'family-roadmap.json')['entries'][1:]
obj['state']='MiniMax01_report_and_bounded_primary_scope_done_remaining_family_code_labs_and_formal_incomplete'
obj['reading_records']=['reading/minimax01-primary-v1.md','reading/minimax01-v1-pages.jsonl','reading/minimax01-primary-files-v1.jsonl']
obj['existing_reading_mapping']='minimax01-primary-v1/existing-reading-reconciliation.json'
obj['next']='先补MiniMax01固定Text后续缓存/解码和VL处理链、MR-NIAH数据/真实响应接入，完成模型专题、完整Lab136及正式集成；后续M1/CISPO、M2各关键版本、M3/M3.1、多模态与全家族继续，不以短入口清单缩小范围。'
obj['last_checked']='2026-10-23'
lines=json.dumps(obj,ensure_ascii=False,indent=2).splitlines();rep=nl.join([lines[0]]+['    '+line for line in lines[1:]])
writes[p]=(s[:start]+rep+s[end:]).encode();assert writes[p].startswith(s[:start].encode()) and writes[p].endswith(s[end:].encode())
writes[D/'maintenance-preservation.json']=pack({'handoff_first_LF_only_insertion':True,'handoff_tail_sha256':hashlib.sha256(writes[R/'HANDOFF.md'][-12558:]).hexdigest(),'implementation_old_prefix_preserved':True,'remaining_first_LF_only_insertion':True,'inbox_outside_MiniMax_bytes_preserved':True,'site_labs_tests_unchanged':True})
for p,b in writes.items():p.write_bytes(b)
print(json.dumps({'paper_text_pages':68,'PNG_pages':48,'file_scopes':10,'math_datasets':243,'candidate_ready':True,'formal_unchanged':294,'cached_files':len(cache),'goal':'active'}))
