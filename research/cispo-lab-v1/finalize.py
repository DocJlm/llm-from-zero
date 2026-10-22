from pathlib import Path
import ast,hashlib,json,subprocess,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/137-cispo-weights'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='33886d991d9639bfa68ea758e5fd53c5c05cb70f'
pkg=read(D/'package-check.json');content=read(D/'content-check.json');corrupt=read(D/'corruption-check.json');runtime=read(D/'runtime-source.json');budget=read(L/'design-budget-v1/resource-estimates.json')
assert pkg['passed'] and content['passed'] and corrupt['passed'] and runtime['status']==200
assert pkg['outside_temp_removed'] and corrupt['outside_removed'] and not Path(pkg['outside_path']).exists() and not Path(corrupt['outside_path']).exists()
assert sha(R/pkg['zip_path'])==pkg['zip_sha256'] and pkg['members']==25 and len(pkg['CLI_rejections'])==9
with zipfile.ZipFile(R/pkg['zip_path']) as z:
 for x in read(L/'MANIFEST.json')['files']:assert sha(L/x['path'])==x['sha256']==hashlib.sha256(z.read('lab137/'+x['path'])).hexdigest()
 assert z.read('lab137/MANIFEST.json')==(L/'MANIFEST.json').read_bytes()
for x in content['rows']:assert sha(R/x['path'])==x['sha256']
for p in list(D.glob('*.py'))+list(L.glob('*.py')):ast.parse(p.read_text(encoding='utf8'))
old_caches=[]
for name in ['minimax01-primary-v1','minimax-m1-primary-v1']:
 entries=read(R/'research'/name/'cache-file-index.json')
 for x in entries:assert sha(R/x['path'])==x['sha256']
 old_caches.append({'batch':name,'unchanged_files':len(entries)})
assert sha(R/runtime['path'])==runtime['sha256']
assert sha(L/'run.py')==read(L/'cpu-reference-v1/provenance.json')['script_sha256']
assert sha(L/'cpu-reference-v1/results.json')==read(R/'research/minimax-m1-primary-v1/arithmetic-v1/provenance.json')['result_sha256']==read(D/'external-math/provenance.json')['result_sha256']
assert sha(L/'training-design.json')==budget['config_sha256'] and sha(L/'resource-budget.py')==budget['script_sha256']
models=[read(L/'model-check-v1/results.json'),read(L/'model-check-v2/results.json'),read(D/'external-model/results.json')]
for result in models:assert result['passed'] and result['restore']['parameters_optimizer_rng_exact'] and result['real_model_generated_responses']==0
totals={k:sum(x['counts'][k] for x in models) for k in ['model_forwards','backward_calls','optimizer_steps']};assert totals=={'model_forwards':59,'backward_calls':590,'optimizer_steps':9}
assert sha(D/'check-model-before-padding-probe.py')==read(L/'model-check-v1/provenance.json')['sources']['check-model.py']
for name,digest in read(L/'model-check-v2/provenance.json')['sources'].items():assert sha(L/name)==digest
assert sha(D/'check-data-before-complete-split-check.py')==read(L/'data-check-v1/results.json')['script_sha256'] and sha(L/'check-data.py')==read(L/'data-check-v2/results.json')['script_sha256']
assert not subprocess.check_output(['git','diff','--name-only','--','docs','tests'],cwd=R).strip()
lablock=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(L.rglob('*')) if p.is_file()];assert len(lablock)==30
accept={'date':'2026-10-23','parent_commit':parent,'goal_status':'active','previous_goal_turn':'progress','scope':'Lab137 portable arithmetic/data/reward contracts, original398976parameter CPU model/loss/fixed-batch restore diagnostics and complete CPU-to8GPU training design; formal integration pending','lab':'labs/137-cispo-weights',
 'arithmetic_successful_runs':2,'arithmetic_scalar_cases':90,'finite_difference_checks_per_run':270,'arithmetic_results_sha256':sha(L/'cpu-reference-v1/results.json'),'resource_budget_runs':2,
 'data_exports':2,'unique_worlds':5050,'synthetic_SFT_examples':2020,'order_variants_verified':10100,'successful_data_checks':3,'reward_controls_per_check':9,'data_contract_rejections_per_check':13,'extra_semantic_corruption_rejections':3,
 'actual_model_check_runs':3,'model_v1_counts':models[0]['counts'],'final_model_counts_per_run':models[1]['counts'],'total_actual_model_diagnostic_counts':totals,'max_unique_continuation_steps':2,'not_nine_full_training_runs':True,
 'final_parameter_count':398976,'final_model_result_sha256':sha(L/'model-check-v2/results.json'),'final_scalar_autograd_checks':180,'four_method_gradient_reference':models[1]['model_gradients'],'padding':models[1]['padding'],'group_accumulation_max_error':models[1]['group_accumulation_max_gradient_error'],'causal_prefix_error':models[1]['causal_prefix_max_error'],'final_loss_contract_rejections':11,
 'model_generated_responses':0,'full_SFT_RL_training_runs':0,'GPU_calls':0,'actual_distributed_runs':0,'cloud_fees':0,'new_dependencies':0,'new_agents':0,'training_design_complete':True,
 'implementation':{'deterministic_data':True,'reward_and_capture_contracts':True,'tiny_model_and_four_losses':True,'fixed_synthetic_batch_state_restore':True,'online_sampler_full_SFT_RL_loop':False,'sampler_checkpoint_and_DDP_entry':False},
 'package':pkg,'content_checks':content,'original_upstream_caches':old_caches,'lab_files':len(lablock),'new_Datawhale_credit':0,'new_primary_paper_read_credit':0,'only_new_external_reading':'PyTorch2.9.1 CPU install section','runtime_source':runtime,
 'formal_content_unchanged':297,'navigation_unchanged':7,'site_build':False,'browser_acceptance':False,'all_started_command_handles_observed_terminal':True,'live_browser_preview_agents_created':False,'public_release':False,'full_edition_acceptance':False,
 'next':['M1 model/CISPO paper/Lab137 formal pages, interactions/download/navigation/browser acceptance','Remaining MiniMax versions/multimodal/other families/Datawhale/complete first-edition publication']}
manifest={'date':'2026-10-23','adopted_previous_reading':'reading/minimax-m1-primary-v1.md','new_external_source':runtime,'new_Datawhale_credit':0,'new_paper_full_read_credit':0,'original_arithmetic_source':{'path':'research/minimax-m1-primary-v1/check-cispo.py','sha256':sha(R/'research/minimax-m1-primary-v1/check-cispo.py')},'lab_file_lock':lablock,'package':{'path':pkg['zip_path'],'sha256':pkg['zip_sha256'],'members':25},'upstream_payloads_in_package':False}
writes={D/'lab-file-lock.json':pack(lablock),R/'research/cispo-lab-acceptance-v1.json':pack(accept),R/'research/manifests/cispo-lab-v1.json':pack(manifest)}
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
note='''

> **最新续作定位（Lab137便携练习）**：2026-10-23，Goal active，父33886d99。新增labs/137-cispo-weights：算术、5050世界/2020教师数据、奖励/停止合同、398976参数普通注意力核心和四损失/恢复诊断、完整CPU至8GPU训练设计/25成员ZIP。README及更新两候选各8节6答案/4公式23本地链接，正式仍297+7。详research/reading/cispo-lab-v1.md及cispo-lab-acceptance-v1.json。
>
> **实际运行**：算术/预算/导出各2次；数据检查3次，各2020教师/9奖励/13拒绝，额外3个改自报SHA的损坏包仍拒绝。模型v1 19前向196反向3更新、v2及解包各20/197/3，合59/590/9诊断调用；各分支最多连续2步，不是9run。最终180标量梯度/四目标19参数张量、填充/因果/题组累加、固定batch模型/Adam/RNG恢复通过。0在线策略回答/完整SFT-RL/GPU/DDP/费用/新依赖/代理。
>
> **最终包与边界**：research/cispo-lab-v1/lab137-cispo-weights.zip，324887B/25成员，SHAaecc935ef6117349689d81be71b0c82a1d920cf4f4c2240bb0e2a3503ac1f69d。真实外部中文空格目录解包，README五命令退出0、输出同参考；9CLI拒绝无写。包无上游/依赖/预训练权重/随机检查点。生成器/模型/损失已实现，在线采样/完整训练循环/采样恢复/DDP入口仍设计，不冒称12计划run已执行。
>
> **直接下一步**：用research/cispo-lab-v1新版model-candidate.md、paper-candidate.md与Lab137，接M1模型/CISPO带读/实验正式页、两类交互、下载导航与浏览器验收。后续所有MiniMax版本、多模态、其他家族/Datawhale/整书公开范围保留；B音频沿确认。
>
> **收尾**：旧251+113上游缓存未改，唯一新外部资料是PyTorch2.9.1CPU安装段；全部命令终态，无浏览器/预览/代理待poll，两个外部temp已清。首LF/历史12558B尾/日志前缀/非MiniMax对象保护，持续私有commit/push，不提前公开/启Pages/标complete。
>
'''
p=R/'HANDOFF.md';old=p.read_bytes();i=old.index(b'\n')+1;writes[p]=old[:i]+note.replace('\n','\r\n').encode()+old[i:];assert hashlib.sha256(writes[p][-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
note='''

## 2026-10-23 Lab137便携数据、损失与小模型检查

父33886d99。新增137-cispo-weights的标准库算术/数据/奖励、398976参数PyTorch模型与四目标、固定batch恢复检查及完整训练设计。5050世界先分、2020教师、10100顺序变体，9奖励/13拒绝；3额外语义损坏包改SHA仍拒绝。完整SFT/RL采样训练循环、采样进度恢复及DDP入口未实现，不把教师数据当模型回答。

模型v1/v2/解包三次累计59前向590反向9诊断优化器调用，分支最多连续2步；最终每次20/197/3，180标量梯度与四目标参数梯度、填充/因果/题组累加、模型/Adam/RNG下一步精确一致。算术/预算/导出各2次、数据检查3次。0在线回答/完整训练run/GPU/实际DDP/费用/新依赖/代理。

最终ZIP324887B/25成员/SHAaecc935ef6117349689d81be71b0c82a1d920cf4f4c2240bb0e2a3503ac1f69d。外部中文空格目录执行README五命令成功同参考，9CLI拒绝不写；不含上游/依赖/预训练模型/随机检查点，原临时目录清理。README与两更新候选各8节6答案、4公式23本地链接通过，正式仍297+7。下一M1/CISPO/Lab137正式交互下载导航浏览器验收，然后全部剩余家族/多模态/Datawhale/整书范围。旧251+113缓存未变，全部命令终态无预览待poll；B音频沿确认，历史保护、私有持续备份，Goal active。详reading/cispo-lab-v1.md与cispo-lab-acceptance-v1.json。
'''
p=R/'research/implementation-log.md';writes[p]=p.read_bytes()+note.replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';old=p.read_bytes();i=old.index(b'\n')+1;note='\r\n> 2026-10-23续更：Lab137数据/奖励/398976参数模型损失/固定batch恢复、完整训练设计与25成员便携包完成本批；真实解包五命令同参考，模型三诊断合59前向590反向9更新调用，不是完整RL。正式仍297+7，下一M1/CISPO/Lab137正式交互下载与网页验收，全部后续家族/多模态/Datawhale/整书范围保留。详reading/cispo-lab-v1.md。\r\n';writes[p]=old[:i]+note.encode()+old[i:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';a=s.rfind('{',0,s.index('"family": "MiniMax"'));o,n=json.JSONDecoder().raw_decode(s[a:]);b=a+n;e=o['entries'][1];assert e['name']=='MiniMax-M1 and CISPO'
e['state']='M1_primary_Lab137_data_model_loss_diagnostics_complete_design_package_done_formal_pending';e['Lab137']={'path':'labs/137-cispo-weights','reading':'reading/cispo-lab-v1.md','acceptance':'cispo-lab-acceptance-v1.json','package':pkg['zip_path'],'sha256':pkg['zip_sha256'],'implementation':'Data/reward/tiny-model/loss/fixed-batch-restore done; online sampler/full SFT-RL/training-resume/DDP remain design','actual_model_counts':totals};e['current_model_candidate']='research/cispo-lab-v1/model-candidate.md';e['current_paper_candidate']='research/cispo-lab-v1/paper-candidate.md';e['pending']='Formal M1/CISPO/Lab137 pages, interactions/navigation/download/browser acceptance; all later family/multimodal scopes.'
o['state']='MiniMax01_formal_done_M1_Lab137_done_formal_and_remaining_family_pending';o['next']='M1模型/CISPO带读/Lab137正式交互下载导航与浏览器验收，再MiniMax后续、多模态、其他家族/Datawhale/整书公开范围。';o['reading_records'].append('reading/cispo-lab-v1.md');o['last_checked']='2026-10-23'
lines=json.dumps(o,ensure_ascii=False,indent=2).splitlines();rep=lines[0]+''.join(nl+'    '+line for line in lines[1:]);new=s[:a]+rep+s[b:];assert new[:a]==s[:a] and new[a+len(rep):]==s[b:];json.loads(new);writes[p]=new.encode()
writes[D/'maintenance-preservation.json']=pack({'HANDOFF_first_lf_insertion':True,'HANDOFF_tail_bytes':12558,'HANDOFF_tail_sha256':hashlib.sha256(writes[R/'HANDOFF.md'][-12558:]).hexdigest(),'implementation_log_prefix_preserved':writes[R/'research/implementation-log.md'].startswith((D/'before/research/implementation-log.md').read_bytes()),'non_MiniMax_prefix_suffix_preserved':True,'old_upstream_cache_files_unchanged':364,'formal_docs_tests_unchanged':True})
for p,data in writes.items():p.write_bytes(data)
print(json.dumps({'lab_files':30,'package_members':25,'actual_model_counts':totals,'formal':297,'goal':'active'}))
