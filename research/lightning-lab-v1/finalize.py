from pathlib import Path
import ast,hashlib,json,subprocess,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/136-lightning-state'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='74e7c0c13669f8c47c881b70afdd40fb5834a443'
math_result=read(L/'cpu-run-v1/results.json');prov=read(L/'cpu-run-v1/provenance.json');adapter=read(D/'adapter-check.json');requests=read(D/'request-export-check.json');pkg=read(D/'package-check.json');v2=read(D/'package-v2-check.json');content=read(D/'content-checks.json');budget=read(L/'design-budget-v1/resource-estimates.json')
assert sha(L/'run.py')==prov['script_sha256'] and sha(L/'cpu-run-v1/results.json')==prov['results_sha256']==pkg['results_sha256']
assert len(math_result['contract_rejections'])==14 and math_result['checks']['datasets']==243
assert sha(L/'score-responses.py')==adapter['adapter_sha256'] and adapter['upstream_score_calls']==180 and len(adapter['adapter_rejection_cases'])==10
assert sha(L/'make-requests.py')==requests['request_exporter_sha256'] and len(requests['runs'])==2
assert sha(L/'resource-budget.py')==budget['script_sha256'] and sha(L/'training-config.json')==budget['config_sha256']
assert budget['parameters_each_architecture']==107840 and budget['input_token_positions_all_runs']==44323200
assert pkg['members']==v2['members']==12 and v2['all_code_results_and_reader_commands_identical_to_executed_v1']
assert sha(R/v2['zip_path'])==v2['zip_sha256'] and sha(R/pkg['zip_path'])==pkg['zip_sha256']
assert pkg['outside_temp_removed'] and not Path(pkg['outside_path']).exists()
with zipfile.ZipFile(R/v2['zip_path']) as z:
 manifest=read(L/'MANIFEST.json')
 for x in manifest['files']:assert sha(L/x['path'])==x['sha256']==hashlib.sha256(z.read('lab136/'+x['path'])).hexdigest()
 assert z.read('lab136/MANIFEST.json')==(L/'MANIFEST.json').read_bytes()
for p in list(D.glob('*.py'))+list(L.glob('*.py')):ast.parse(p.read_text(encoding='utf8'))
assert content['passed'] and content['strict_formulas']==2 and content['local_file_links']==23
for x in content['rows']:assert sha(R/x['path'])==x['sha256']
assert not subprocess.check_output(['git','diff','--name-only','--','docs','tests'],cwd=R).strip()
oldcache=read(R/'research/minimax01-primary-v1/cache-file-index.json')
for x in oldcache:assert sha(R/x['path'])==x['sha256']
acq=read(D/'dataset-acquisition.json');records=[]
for x in acq['sources']:
 assert x['status']==200 and sha(R/x['path'])==x['sha256'] and x['records']==30
 records.append({'source_path':x['path'],'sha256':x['sha256'],'url':x['url'],'status':'partial_dialogue_read_plus_all_rows_structural_checks','full_dialogue_jsonl_rows_read':[1],'parsed_rows':30,'other_rows_full_text_read':False,
  'teaching_observation':'同一企鹅主题有两份不同历史回答，最终问第一份；干扰对话不是课程事实或本项目执行命令。仅首行对话全文读，其余只结构/标签位置核。','new_Datawhale_credit':False})
for filename,note in [('README.md','此前已读93行，本轮复看数据三字段/标记长度/三组件说法与实际发布不同，沿旧记录不加信用。'),('score.py','此前已读85行，本轮复看；20已知标签3—6组件、字面大小写/道歉覆盖，process_log空字符串。原创适配替代响应入口，不改上游；180次已知标签控制对照。')]:
 p=R/'.references/minimax01-primary-v1/github/evaluation/MR-NIAH'/filename;records.append({'source_path':p.relative_to(R).as_posix(),'sha256':sha(p),'status':'reread_previous_full_text','read_lines':[1,len(p.read_text(encoding='utf8').splitlines())],'teaching_observation':note,'new_independent_full_read_credit':False,'new_Datawhale_credit':False})
source=R/'research/minimax01-primary-v1/check-formulas.py'
sm={'date':'2026-10-23','upstream_revision':acq['revision'],'acquisition':acq,'reading_records':records,'original_project_arithmetic_source':{'path':source.relative_to(R).as_posix(),'sha256':sha(source),'adaptation':'Added3initial-state rejections; core243datasets retained'},'public_lab':'labs/136-lightning-state','full_dataset_dialogue_read':False,'all_length_buckets_verified':False,'full_model_or_training_reproduction':False,'new_Datawhale_credit':0}
cache_root=R/'.references/lightning-lab-v1';assert subprocess.check_output(['git','check-ignore',str(cache_root/'english-2048.jsonl')],cwd=R).strip()
cache=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(cache_root.rglob('*')) if p.is_file()]
accept={'date':'2026-10-23','parent_commit':parent,'goal_status':'active','previous_goal_turn':'progress','scope':'Lab136 standard-library arithmetic, strict optional MR-NIAH adapter, complete CPU-to-multiGPU training design/resource formulas and portable package; training extension not implemented/executed; formal UI pending',
 'lab':'labs/136-lightning-state','math_unique_checks':math_result['checks'],'math_successful_runs':3,'math_function_rejections_per_run':14,'math_results_sha256':prov['results_sha256'],
 'budget_successful_runs':2,'math_and_budget_CLI_rejections':4,'real_source_records_checked':60,'full_dialogue_samples_read':2,'all_other_dialogues_full_read':False,
 'upstream_scorer_calls':180,'upstream_execution':'Only two AST-extracted scoring functions;180score_response plus nested modify_gt. Original CLI/model not run.',
 'adapter_function_contract_rejections':10,'adapter_successful_CLI_runs':3,'request_export_successful_CLI_runs':3,'new_model_responses':0,'all_control_responses_synthetic':True,
 'training_design_complete_for_stated_toy_comparison':True,'training_generator_implemented':False,'trainer_checkpoint_distributed_entry_implemented':False,'training_updates':0,'backwards':0,'GPU_calls':0,'cloud_fees':0,'new_dependencies':0,'new_agents':0,
 'design_parameters_each':107840,'design_runs':9,'design_training_token_positions':44323200,'design_validation_token_positions':368769024,'design_test_token_positions':28366848,'design_all_input_positions':441459072,
 'final_package':v2,'initial_package_execution':pkg,'content_checks':content,'formal_content_unchanged':294,'navigation_unchanged':7,'site_build':False,'browser_acceptance':False,'public_release':False,'full_edition_acceptance':False,
 'old_upstream_cache_files_unchanged':251,'all_started_process_handles_observed_terminal':True,'live_browser_preview_or_agents_created':False,
 'next':['MiniMax01 formal model/paper/Lab136 pages, interaction/downloads/navigation/browser acceptance','M1/CISPO through later MiniMax and multimodal','remaining model families/Datawhale/entire goal scope'],
 'MR_NIAH_limits':'two2048buckets only;no corpus-wide text review,no tokenizer-length measurement or model benchmark;strict relation/scoring adapter checked against synthetic controls'}
writes={D/'cache-file-index.json':pack(cache),R/'research/manifests/lightning-lab-v1.json':pack(sm),R/'research/lightning-lab-acceptance-v1.json':pack(accept),R/'research/reading/lightning-lab-files-v1.jsonl':(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in records)).encode()}
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
note='''

> **最新续作定位（Lab136与MR‑NIAH适配）**：2026-10-23，Goal active，父74e7c0c1。新增labs/136-lightning-state：标准库算术、严格响应ID关联/请求导出、完整训练/资源设计、便携包；README及更新模型/论文候选各8节6答案，23本地引用2公式。正式仍294+7，下一正式集成。详research/reading/lightning-lab-v1.md及lightning-lab-acceptance-v1.json。
>
> **实际算术/适配**：243输入/972分块/2106查询/1863恢复/216未来扰动/972树合成，每run14拒绝；仓库/外部中文CWD/解包3次同SHA21c6a91d。预算2次，4CLI拒绝。中英2048文件各30条结构核、各首条全文读；其余58不冒称全文。180上游计分控制对照、10适配拒绝、适配CLI与请求导出各3次；0真实模型输出，标签复制控制不作模型成绩。
>
> **最终包**：research/lightning-lab-v1/lab136-lightning-state-v2.zip，62187B/12成员，SHA426ba5de5839152ea20387c5b31a883dd4a140fa960a2c3af2248df06983abb1。v1真实解包运行；v2仅训练设计补验证/测试预算与MANIFEST两成员变化，逐成员校验，代码/命令/结果同v1，继承明确范围，不冒称又跑v2。
>
> **训练设计状态**：135词表/5120世界先分再18变体，三种107840参数网络×3种子；9run训练44323200位置，另验证368769024/测试28366848。生成器/训练器/checkpoint/分布式入口未实现，0训练/反向/GPU/费用/新依赖/新代理。CPU至多GPU设计完整，不把预算作日志。
>
> **直接下一步**：用research/lightning-lab-v1的新版model-candidate.md、paper-candidate.md和Lab136，接MiniMax01模型/带读/实验正式导航、交互、下载与浏览器验收；旧Text/VL实际失败与CPU视觉替代边界继续保留。再M1/CISPO至后续、多模态、其他家族、Datawhale/整书公开范围。B音频沿确认。
>
> **收尾**：原251缓存未改，新数据/控制请求均ignored，不进包；所有命令终态，无浏览器/预览待poll，外部temp已清理。首LF/历史12558B尾/日志前缀/非MiniMax保护；持续私有commit/push，首版完整前不公开/启Pages/标complete。
>
'''
p=R/'HANDOFF.md';old=p.read_bytes();i=old.index(b'\n')+1;add=note.replace('\n','\r\n').encode();writes[p]=old[:i]+add+old[i:]
assert hashlib.sha256(writes[p][-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
p=R/'research/implementation-log.md';old=p.read_bytes()
note='''

## 2026-10-23 Lab136完整CPU包、训练设计与MR‑NIAH响应适配

父74e7c0c1。新增136-lightning-state标准库脚本和8节6答案README；243输入/972分块/2106输出/1863恢复/216扰动/972树合成、14拒绝，3成功运行同SHA21c6a91d。预算2次、4CLI拒绝。中英2048各30记录结构与目标历史核，各首记录全文读；其余不冒称通读。180上游评分调用与原创适配一致，10拒绝，评分CLI/请求导出各3成功；全部回答为合成控制，无模型成绩。

训练设计定义5120世界先分集合再变体，三种107840参数网络、9run，训练44323200/验证368769024/测试28366848输入位置。数据生成器与训练器/checkpoint/分布式入口未实现，0训练/反向/GPU/费用/新依赖/代理。最终12成员v2包62187B/SHA426ba5de；v1已真实解包运行，v2仅设计预算澄清和manifest改变，SHA验证代码/结果/命令一致继承运行证据，范围分开。

新版模型与论文候选各8节6答案、23本地引用2公式通过；旧版本保留，正式仍294+7。下一MiniMax01模型/论文/Lab136正式导航/交互/下载/浏览器验收，再M1/CISPO至全部现代与多模态、其他家族、Datawhale和全书范围。B音频沿确认。251上游缓存未改，新数据/响应/请求ignored，临时目录已清，无待poll预览；历史保护、持续私有备份，Goal active。详reading/lightning-lab-v1.md与lightning-lab-acceptance-v1.json。
'''
writes[p]=old+note.replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';old=p.read_bytes();i=old.index(b'\n')+1
add='\r\n> 2026-10-23续更：Lab136算术/ID响应适配/请求导出、完整CPU至多GPU训练与资源设计及12成员便携v2包完成本批；实际3算术run、180合成计分对照，不包含模型训练。新版模型/论文候选已衔接，正式仍294+7。下一MiniMax01正式导航/交互/下载/浏览器验收，再全家族、多模态、Datawhale与整书范围。详reading/lightning-lab-v1.md。\r\n'.encode();writes[p]=old[:i]+add+old[i:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';a=s.rfind('{',0,s.index('"family": "MiniMax"'));o,n=json.JSONDecoder().raw_decode(s[a:]);b=a+n;e=o['entries'][0]
assert e['name']=='MiniMax-01 Text and VL'
e['Lab136']={'path':'labs/136-lightning-state','reading':'reading/lightning-lab-v1.md','acceptance':'lightning-lab-acceptance-v1.json','package':v2['zip_path'],'package_sha256':v2['zip_sha256'],'state':'CPU_arithmetic_strict_adapter_complete_training_design_package_done_training_not_implemented_formal_pending'}
e['current_model_candidate']='research/lightning-lab-v1/model-candidate.md';e['current_paper_candidate']='research/lightning-lab-v1/paper-candidate.md'
e['state']='report_text_VL_bounded_checks_Lab136_and_training_design_done_formal_pending'
e['pending']='MiniMax01 formal pages/interactions/navigation/download/browser acceptance; complete remaining MiniMax family scope. Production weight/GPU checks remain optional unexecuted, no default costs.'
e['execution']='Prior text/VL bounded checks retained. Lab136 three exact-arithmetic runs,2budget runs,180upstream scoring controls,10adapter rejections;adapter/request CLI3each. No new model output/training/backward/GPU.'
o['state']='MiniMax01_research_Lab136_design_package_done_formal_and_rest_of_family_pending';o['next']='MiniMax01模型/论文/Lab136正式集成与浏览器验收，采用最终v2包；再M1/CISPO至后续、多模态、全部家族/Datawhale/整书范围。'
o['reading_records']+=['reading/lightning-lab-v1.md','reading/lightning-lab-files-v1.jsonl'];o['last_checked']='2026-10-23'
lines=json.dumps(o,ensure_ascii=False,indent=2).splitlines();rep=lines[0]+''.join(nl+'    '+line for line in lines[1:]);new=s[:a]+rep+s[b:];assert new[:a]==s[:a] and new[a+len(rep):]==s[b:];json.loads(new);writes[p]=new.encode()
writes[D/'maintenance-preservation.json']=pack({'HANDOFF_first_lf_insertion':True,'HANDOFF_tail_bytes':12558,'HANDOFF_tail_sha256':hashlib.sha256(writes[R/'HANDOFF.md'][-12558:]).hexdigest(),'implementation_log_prefix_preserved':writes[R/'research/implementation-log.md'].startswith((D/'before/research/implementation-log.md').read_bytes()),'non_MiniMax_prefix_suffix_preserved':True,'original251upstream_files_unchanged':True,'formal_docs_tests_unchanged':True})
for p,data in writes.items():p.write_bytes(data)
print(json.dumps({'lab':136,'math_runs':3,'controls':180,'final_zip_bytes':v2['zip_bytes'],'new_cache_files':len(cache),'goal':'active'}))
