from pathlib import Path
import ast,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m1-primary-v1'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='d2b17eb4d1650060a076a2899d13fd19183abce3'
mf=R/'research/manifests/minimax-m1-primary-v1.json';m=read(mf)
for row in m['sources']:assert row['status']==200 and sha(R/row['path'])==row['sha256']
pages=[json.loads(x) for x in (R/'research/reading/minimax-m1-pages-v1.jsonl').read_text(encoding='utf8').splitlines()];files=[json.loads(x) for x in (R/'research/reading/minimax-m1-files-v1.jsonl').read_text(encoding='utf8').splitlines()]
assert len(pages)==22 and len(files)==34
for row in pages:
 assert sha(R/row['text_path'])==row['text_sha256']
 if row['visual_actually_viewed']:assert sha(R/row['visual_path'])==row['visual_sha256']
for row in files:assert sha(R/row['path'])==row['sha256']
content=read(D/'content-check.json');assert content['passed'] and content['strict_display_formulas']==4
for row in content['rows']:assert sha(R/row['path'])==row['sha256']
math=read(D/'arithmetic-v1/results.json');prov=read(D/'arithmetic-v1/provenance.json');budget=read(D/'design-budget.json');release=read(D/'release-check.json');reconciliation=read(D/'source-reconciliation.json')
assert math['passed'] and math['finite_difference_comparisons']==270 and sha(D/'check-cispo.py')==prov['script_sha256'] and sha(D/'arithmetic-v1/results.json')==prov['result_sha256']
assert budget['passed'] and budget['parameters']==398976 and sha(D/'training-design.json')==budget['config_sha256'] and sha(D/'check-design.py')==budget['script_sha256']
assert all(x['normalized_equal'] for x in reconciliation['source_diff_rows'][:2])
for row in reconciliation['source_diff_rows'][:2]:assert sha(R/row['old'])==row['old_sha256'] and sha(R/row['new'])==row['new_sha256']
oldcache=read(R/'research/minimax01-primary-v1/cache-file-index.json')
for row in oldcache:assert sha(R/row['path'])==row['sha256']
assert not subprocess.check_output(['git','diff','--name-only','--','docs','labs','tests'],cwd=R).strip()
for p in D.glob('*.py'):ast.parse(p.read_text(encoding='utf8'))
cache=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(C.rglob('*')) if p.is_file()]
assert subprocess.check_output(['git','check-ignore',str(C/'paper.pdf')],cwd=R).strip()
accept={'date':'2026-10-23','parent_commit':parent,'goal_status':'active','previous_goal_turn':'progress','scope':'Pinned MiniMax-M1 report and adopted release materials; original scalar/length/precision diagnostics, complete CPU-to-multiGPU experiment design and two teaching candidates; full lab packaging/formal integration pending',
 'paper':{'version':'2506.13585v1','bytes':(C/'paper.pdf').stat().st_size,'sha256':sha(C/'paper.pdf'),'text_pages_read':22,'visual_pages':[1,3,5,6,7,8,13,15],'figures':4,'tables':2,'numbered_equations':7,'bibliography_entries':85,'github_PDF_separate_full_read':False},
 'sources_acquired':len(m['sources']),'file_reading_records':34,'additional_GitHub_benchmark_image_viewed':True,'fixed_revisions':m['fixed_revisions'],'remote_model_1701_lines_rename_equivalent_to_prior_fully_read_Text01':True,'no_new_1701_line_full_read_claim':True,
 'english_guides_full_text_and_code':3,'translation_guides_acquired_unread':6,'original_python_doc_blocks_AST':5,'AST_parsed':4,'AST_syntax_failure_preserved':1,'upstream_code_executed':False,'vllm_PR':'19592','vllm_merge_commit':'a24cb91600bdfcafd4c18b6647e9184a2b47fcb4','vllm_framework_executed':False,
 'scalar_cases':90,'finite_difference_comparisons':270,'max_absolute_derivative_error':math['max_absolute_derivative_error'],'length_combinations':16,'prefix_paths':4,'strict_boundary_cases':6,'repetition_sequences':4,'correlation_counterexample':True,'arithmetic_runs':1,'arithmetic_results_sha256':prov['result_sha256'],'distributed_fraction_partitions':5,'actual_distributed_runs':0,
 'training_design_complete_for_stated_toy_comparison':True,'design_parameters':398976,'planned_RL_runs':12,'planned_SFT_runs':3,'training_generator_model_trainer_checkpoint_distributed_entry_implemented':False,
 'new_model_forward_calls':0,'autograd_backwards':0,'training_updates':0,'GPU_calls':0,'cloud_fees':0,'new_dependencies':0,'new_agents':0,'new_Datawhale_credit':0,
 'candidate_pages':2,'each_candidate_sections':8,'each_candidate_answers':6,'content_checks':content,'formal_content_unchanged':297,'navigation_unchanged':7,'site_build':False,'browser_acceptance':False,
 'original251upstream_cache_files_unchanged':True,'ignored_cache_files':len(cache),'all_started_command_handles_observed_terminal':True,'live_browser_preview_or_agents_created':False,
 'public_release':False,'full_edition_acceptance':False,'next':['Lab137 arithmetic/design/portable package and appropriate bounded implementation checks','M1 model/CISPO paper/lab formal widgets/navigation/download/browser acceptance','Remaining MiniMax versions/multimodal/other families/Datawhale/full-edition scope']}
m['actual_reading_ledgers']=['research/reading/minimax-m1-pages-v1.jsonl','research/reading/minimax-m1-files-v1.jsonl'];m['reading_summary']='22textpages/8PDFpagePNGs+1GitHubimage;34file scope/mapping records;6translation guides unread;not all acquired sources full-read';m['new_Datawhale_credit']=0
writes={mf:pack(m),D/'cache-file-index.json':pack(cache),R/'research/minimax-m1-primary-acceptance-v1.json':pack(accept)}
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
note='''

> **最新续作定位（MiniMax‑M1/CISPO原文）**：2026-10-23，Goal active，父d2b17eb4。2506.13585v1的22页文本/8页PNG、4图2表7式/85书目，另1GitHub图已读；34文件范围账（含重复映射/6翻译未读），三英文指南全文含代码。两候选各8节6答案/4显示式、完整CPU至8GPU训练设计已写。正式仍297+7。详research/reading/minimax-m1-primary-v1.md及minimax-m1-primary-acceptance-v1.json。
>
> **固定与边界**：GitHub2abb4f45、HF40k2d1d1c2/80k8d1494b；1701行M1远程模型只改名便同已读Text01，不冒称重读/运行M1权重。无公开CISPO训练器；80K后期联合归一化/阈值未完整公开。17指标13升3降1平，SWE486分母，Claude预算32K/64K差异保留；图2半步数不是半时长。vLLM PR19592三hunk/采用源码已读，未跑后端。5Python示例AST4过1缺逗号失败。
>
> **实际原创核查**：90场景270有限差分、16长度组合、4路径前缀反例/4连续阈值序列、相关性反例；5种DP精确算术分片。1次标准库结果SHA5d81d9f0c811404e09f343e64cc1afb8382c0200b4cc6a7da9b67302d5edb317。设计5050世界先分、20词表/398976参数、12计划RL run；生成器/模型训练器/checkpoint/分布式入口尚未实现。0模型前向/反向/训练/GPU/费用/新依赖/代理。
>
> **直接下一步**：把research/minimax-m1-primary-v1算术、完整设计/配置/预算做成Lab137便携练习，补适当有界实现/核查；再M1模型/CISPO带读/实验交互、导航、下载和浏览器验收。随后M2至当前、多模态、其他家族、Datawhale与整书公开全范围。上游图文仅ignored，B音频沿确认。
>
> **收尾**：原251缓存SHA未变；全部命令终态，无浏览器/预览/代理待poll。维护首LF/历史12558B尾/日志前缀/非MiniMax对象，持续私有commit/push；不公开半成品、不启Pages、不标complete。
>
'''
p=R/'HANDOFF.md';old=p.read_bytes();i=old.index(b'\n')+1;writes[p]=old[:i]+note.replace('\n','\r\n').encode()+old[i:];assert hashlib.sha256(writes[p][-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
note='''

## 2026-10-23 MiniMax‑M1/CISPO原报告、发布物与原创诊断

父d2b17eb4。固定2506.13585v1：22页全文抽取文字、8页PNG/4图2表7式85书目，另1GitHub图实际看。GitHub2abb4f45、HF40k2d1d1c2/80k8d1494b，34文件范围记录；M1模型1701行重命名后同已读Text01，不计再次全文/执行。三英文指南全读，6翻译未读；5Python块AST4过1语法错。vLLM19592三hunk与采用源码静读，非后端运行。0新Datawhale信用。

两候选各8节6答案、4严格显示公式与21本地链接通过；完整398976参数/5050世界先分的CPU至8GPU训练设计，12计划RL run，生成器/模型训练器/恢复/分布式未实现。原创90场景270有限差分误差≤4.733e-10、16长度组合/前缀/连续阈值/相关性反例、5种DP分数分片通过；只1算术run，0模型/自动微分/训练/GPU/费用/新依赖/代理。

正式仍297+7，无docs/labs/tests改动或站点构建验收。下一完整Lab137便携包/适当有界实现，再M1/CISPO正式集成，后续全版本/多模态/其他家族/Datawhale与整书目标保留。原251缓存未改，全部命令终态无预览待poll，B音频沿确认；历史保护、持续私有备份，Goal active。详reading/minimax-m1-primary-v1.md及minimax-m1-primary-acceptance-v1.json。
'''
p=R/'research/implementation-log.md';writes[p]=p.read_bytes()+note.replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';old=p.read_bytes();i=old.index(b'\n')+1;note='\r\n> 2026-10-23续更：M1/CISPO v1的22文本页/8PNG、采用发布物与90场景270有限差分、两候选和完整CPU至8GPU训练设计完成研究批；正式仍297+7。下一Lab137便携练习及适当有界实现，再M1模型/CISPO带读/网页验收，后续所有家族/多模态/Datawhale与整书范围保留。详reading/minimax-m1-primary-v1.md。\r\n';writes[p]=old[:i]+note.encode()+old[i:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';a=s.rfind('{',0,s.index('"family": "MiniMax"'));o,n=json.JSONDecoder().raw_decode(s[a:]);b=a+n;e=o['entries'][1];assert e['name']=='MiniMax-M1 and CISPO'
e.update(url='https://arxiv.org/abs/2506.13585v1',state='report_adopted_release_scopes_arithmetic_and_complete_training_design_done_Lab137_formal_pending',source_manifest='manifests/minimax-m1-primary-v1.json',reading_record='reading/minimax-m1-primary-v1.md',acceptance='minimax-m1-primary-acceptance-v1.json',model_candidate='research/minimax-m1-primary-v1/model-candidate.md',paper_candidate='research/minimax-m1-primary-v1/paper-candidate.md',training_design='research/minimax-m1-primary-v1/experiment-design.md',fixed_revisions=m['fixed_revisions'],execution='90scalar/270finite differences and5DP fraction partitions only;no upstream execution/model/backward/training/GPU',pending='Complete Lab137 portable teaching artifact and bounded checks; formal model/paper/lab pages, interactions/downloads/browser acceptance. All later family/multimodal scopes remain.')
o['state']='MiniMax01_formal_done_M1_primary_design_done_Lab137_formal_and_remaining_family_pending';o['next']='Lab137便携练习/适当有界实现与M1/CISPO正式集成，然后MiniMax后续、多模态、全部家族/Datawhale/整书公开范围。';o['reading_records']+=['reading/minimax-m1-primary-v1.md','reading/minimax-m1-pages-v1.jsonl','reading/minimax-m1-files-v1.jsonl'];o['last_checked']='2026-10-23'
lines=json.dumps(o,ensure_ascii=False,indent=2).splitlines();rep=lines[0]+''.join(nl+'    '+line for line in lines[1:]);new=s[:a]+rep+s[b:];assert new[:a]==s[:a] and new[a+len(rep):]==s[b:];json.loads(new);writes[p]=new.encode()
writes[D/'maintenance-preservation.json']=pack({'HANDOFF_first_lf_insertion':True,'HANDOFF_tail_bytes':12558,'HANDOFF_tail_sha256':hashlib.sha256(writes[R/'HANDOFF.md'][-12558:]).hexdigest(),'implementation_log_prefix_preserved':writes[R/'research/implementation-log.md'].startswith((D/'before/research/implementation-log.md').read_bytes()),'non_MiniMax_prefix_suffix_preserved':True,'original251upstream_files_unchanged':True,'formal_docs_labs_tests_unchanged':True})
for p,data in writes.items():p.write_bytes(data)
print(json.dumps({'paper_pages':22,'source_objects':len(m['sources']),'file_records':34,'cache_files':len(cache),'scalar_cases':90,'formal':297,'goal':'active'}))
