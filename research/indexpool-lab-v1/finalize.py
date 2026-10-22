from pathlib import Path
from importlib.metadata import version
import hashlib,json,subprocess,xml.etree.ElementTree as ET,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/133-index-pool'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,j):
 assert not p.exists(),p
 p.write_bytes((json.dumps(j,ensure_ascii=False,indent=2)+'\n').encode())
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
assert parent=='284fd270b0d1b219f51c513c2061033b079afdf8'
selection=read(L/'cpu-run-v1/results.json');prov=read(L/'cpu-run-v1/provenance.json')
training=read(L/'training-run-v1/summary.json');artifacts=read(D/'training-artifact-checks.json')
portability=read(D/'portability.json');package=read(D/'package-checks.json');static=read(D/'content-checks.json')
assert sha(L/'run.py')==prov['script_sha256'] and sha(L/'cpu-run-v1/results.json')==prov['results_sha256']==portability['result_sha256']
assert sha(L/'train.py')==training['script_sha256']
assert artifacts['passed'] and artifacts['training_log_rows']==3072
assert training['backward_calls_including_gradient_and_resume_checks']==3076
assert training['optimizer_steps_including_resume_checks']==3075
assert training['training_query_presentations']==49152 and training['extra_resume_query_presentations']==48
assert all(r['selected_step']==256 and r['resume_step513_exact_parameters_optimizer_and_RNG'] for r in training['runs'])
assert selection['checks']['scenarios']==432 and len(selection['contract_rejections'])==10
assert static['passed'] and static['strict_katex_formulas']==1
for row in static['rows']:assert sha(R/row['path'])==row['sha256']
assert sha(R/package['package'])==package['sha256'] and package['source_files']==27 and package['zip_members_including_manifest']==28
assert package['selection_successful_runs_in_batch_now']==3 and package['selection_result_byte_identical']
with zipfile.ZipFile(R/package['package']) as z:
 m=json.loads(z.read('lab133/MANIFEST.json'))
 for row in m['files']:
  assert sha(R/row['source_path'])==row['source_sha256']
  assert hashlib.sha256(z.read(row['member'])).hexdigest()==row['member_sha256']
figures=read(D/'figure-provenance.json')
assert sha(R/figures['source'])==figures['source_sha256']
for row in figures['outputs']:assert sha(R/row['path'])==row['sha256']
png=(L/'figures/gate-results.png').read_bytes()
assert png[:8]==b'\x89PNG\r\n\x1a\n' and (int.from_bytes(png[16:20]),int.from_bytes(png[20:24]))==(2073,748)
tree=ET.parse(L/'figures/gate-results.svg')
assert not any(e.tag.split('}')[-1] in ['script','foreignObject'] for e in tree.iter())
save(D/'visual-check.json',{'PNG_actually_viewed':True,'PNG_dimensions':[2073,748],
 'title_axes_legends_bars_values_notes_readable':True,'SVG_from_same_plot_object':True,
 'SVG_has_no_script_or_foreignObject':True,'extra_SVG_pixel_review_credit':False})
deps=read(D/'plot-dependencies.json');assert len(deps['install'])==12
baseline={k:version(k) for k in ['torch','numpy','Pillow']}
assert baseline=={'torch':'2.9.1+cpu','numpy':'2.3.5','Pillow':'12.3.0'}
assert not subprocess.check_output(['git','diff','--name-only','--','docs'],cwd=R).strip()
assert subprocess.check_output(['git','check-ignore','.references/indexpool-lab-v1/plot-deps/matplotlib/__init__.py'],cwd=R).strip()
freeze=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(L.rglob('*')) if p.is_file()]
assert len(freeze)==27;save(D/'lab-freeze.json',freeze)
acceptance={'parent_commit':parent,'date':'2026-10-23','scope':'original Lab133 selection and synthetic gate training; formal website pending',
 'lab_files':27,'lab_bytes':sum(r['bytes'] for r in freeze),'selection_runs':3,
 'unique_selection_scenarios':432,'unique_valid_queries':2808,'unique_padding_queries':1008,
 'streaming_comparisons_three_runs':11448,'future_perturbations_three_runs':8424,'padding_shift_comparisons_three_runs':8424,
 'function_rejections_per_selection_run':10,'selection_CLI_rejections':2,'training_CLI_rejections':2,
 'gate_training_runs':3,'gate_parameters':1152,'synthetic_sequences':512,'identity_split':[384,64,64],
 'main_training_updates':3072,'main_training_query_presentations':49152,'resume_updates':3,'resume_query_presentations':48,
 'total_backward_calls':3076,'total_optimizer_steps':3075,'finite_difference_components':8,
 'validation_selected_steps':[256,256,256],'consistent_improvement_over_uniform_observed':False,
 'single_step_resume_exact_for_all_three_seeds':True,'whole_remaining_run_resume_retested':False,
 'base_training_environment_versions_unchanged':baseline,'isolated_plot_dependency_distributions':12,
 'PNG_viewed':True,'SVG_generated':True,'figure_real_validation_points':12,'figure_test_bars':10,
 'package':package,'static_content':static,'language_model_calls':0,'upstream_code_execution':False,
 'GPU_calls':0,'fees':0,'new_agents':0,'new_paper_full_read_credit':0,'new_Datawhale_full_read_credit':0,
 'formal_content_unchanged':288,'navigation':7,'public_release':False,'full_edition_acceptance':False,
 'no_live_browser_preview_or_CPU_commands':True,'goal_status':'active'}
save(R/'research/indexpool-lab-acceptance-v1.json',acceptance)
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 assert (R/name).read_bytes()==(D/'before'/name).read_bytes(),name
text='''

> **最新续作定位（原创IndexPool Lab133）**：2026-10-23，Goal active，父284fd270。Lab133选择器与1152参数池化门训练完成：27文件、README8节6答案、训练/设备扩展设计、真实图表及28成员便携包。GLM候选和旧设计状态已更新。正式仍288内容+7导航；详research/reading/indexpool-lab-v1.md及indexpool-lab-acceptance-v1.json。
>
> **选择实验**：432唯一场景，2808有效/1008padding查询；每run3816流式对照、2808未来扰动和2808去padding对照。首跑/外部中文空格/解包3次同SHA6c2cb9f1；每run10函数拒绝，选择与训练CLI各2拒绝。单通道简化评分/原历史重算，不冒充GLM完整索引或生产压缩缓存。
>
> **真实训练与结果**：512序列按384/64/64分，三种子各1024更新，主3072更新/49152查询呈现；8差分组件及各一次512→513恢复另计，合计3076反向/3075更新。三组均由验证选256；测试KL0.595536/0.590838/0.596845对均匀0.591478，召回与概率质量未稳定改善。原始负结果和逐步日志保留；0语言模型/上游代码/GPU/费用/新代理。
>
> **图与包**：12实际验证点/10测试柱，PNG2073×748已查看，SVG同源。ZIP9043268B/28成员，SHAb82b0462，外部解包逐成员SHA及运行通过。12绘图依赖在ignored target，训练旧环境不变；标准库入口无依赖。
>
> **直接下一步**：现在推进GLM53模型、SAO/mHC带读、Lab133/134/135的正式导航、交互、下载与浏览器验收；固定后端视频多束限制继续保留。全家族/多模态/Datawhale正文Notebook练习媒体/整书范围不缩，B音频确认沿用。
>
> **收尾**：全部命令终态，无浏览器/预览或待poll；首LF/历史12558B尾/日志前缀/非GLM对象保护，持续私有commit/push。完整首版前不公开、不启Pages、不标complete。
>
'''
p=R/'HANDOFF.md';old=p.read_bytes();n=old.index(b'\n')+1;add=text.replace('\n','\r\n').encode()
p.write_bytes(old[:n]+add+old[n:]);assert p.read_bytes()[n+len(add):]==old[n:]
assert hashlib.sha256(p.read_bytes()[-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
p=R/'research/implementation-log.md';old=p.read_bytes()
text='''

## 2026-10-23 原创IndexPool Lab133与三种子真实训练

父284fd270。标准库选择器432唯一场景/2808有效查询/1008padding；每run3816续写、2808未来扰动/去padding对照。三成功运行含外部中文空格与ZIP解包，结果同SHA；每run10函数拒绝，选择/训练CLI各2拒绝。闭式均值/加权与查询反转例分开召回和概率质量，不宣称池化总有收益。

1152参数门投影/位置偏置，512序列按384/64/64分，三个1024步CPU训练实际完成，主3072更新/49152查询呈现。八差分组件最大差5.16e-12，三个512→513恢复参数/优化器/RNG一致；附加工作另计，总3076反向/3075更新。三种子选256，未稳定优于均匀池；完整数据、逐步日志、检查点和负结果保存，不为提升重跑。

Lab27文件、README8节6答案/一公式、设备扩展设计、12真实验证点/10测试柱图。PNG实际查看，SVG同源；独立绘图依赖12包，训练旧环境保持。便携ZIP9043268B/28成员，SHAb82b0462，逐成员SHA和外部解包运行通过。0语言模型/上游代码/GPU/费用/新代理。

五文档15本地文件链接/严格KaTeX通过，正式288内容+7导航不变。下一正式集成GLM53模型、SAO/mHC论文、Lab133/134/135与交互/下载/浏览器；全家族、多模态、Datawhale及全书范围继续。B听核沿确认，全部命令终态、无浏览器预览。维护保护通过，持续私有备份。详reading/indexpool-lab-v1.md与indexpool-lab-acceptance-v1.json。Goal active。
'''
p.write_bytes(old+text.replace('\n','\r\n').encode());assert p.read_bytes().startswith(old)
p=R/'research/first-edition-remaining-20261021.md';old=p.read_bytes();n=old.index(b'\n')+1
add='\r\n> 2026-10-23续更：原创Lab133选择器432场景及三种子各1024步真实门训练完成，负结果/图表/便携包如实保留。下一GLM53/SAO/mHC与Lab133/134/135正式导航、交互、下载及浏览器验收；正式仍288内容+7导航，其余全书范围不变。详reading/indexpool-lab-v1.md。\r\n'.encode()
p.write_bytes(old[:n]+add+old[n:]);assert p.read_bytes()[n+len(add):]==old[n:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n'
start=s.rfind('{',0,s.index('"family": "GLM"'));obj,length=json.JSONDecoder().raw_decode(s[start:]);end=start+length
entry=next(x for x in obj['entries'] if x['name']=='GLM-5.3 and GLM-5.3-Flash selected primary research')
entry['state']='primary_SAO_mHC_pipeline_and_original_IndexPool133_done_formal_pending'
entry['pending']='formal integration;unread linked media/full family scope;fixed backend video multi-beam limitation retained'
entry['IndexPool_followup']='reading/indexpool-lab-v1.md'
obj['entries'].append({'name':'Original IndexPool Lab133','state':'selection_and_three_seed_CPU_gate_training_done_no_consistent_uniform_gain_formal_pending',
 'reading_record':'reading/indexpool-lab-v1.md','acceptance':'indexpool-lab-acceptance-v1.json','lab':'labs/133-index-pool',
 'execution':'432 unique selection scenarios/3 successful runs;1152 parameters/3x1024 main CPU updates;3076 total backward calls including checks',
 'package':'research/indexpool-lab-v1/lab133-indexpool-v1.zip','pending':'formal navigation,interaction,download endpoint,browser acceptance;GPU variants design only'})
obj['reading_records']+=['reading/indexpool-lab-v1.md']
obj['next']='正式集成GLM53模型、SAO/mHC带读、Lab133/134/135，补交互、实验包下载和浏览器验收；保留视频多束具体后端限制。全家族/多模态/旧新媒体/Datawhale与全书验收继续。'
lines=json.dumps(obj,ensure_ascii=False,indent=2).splitlines();rep=nl.join([lines[0]]+['    '+x for x in lines[1:]])
p.write_bytes((s[:start]+rep+s[end:]).encode());assert p.read_bytes().startswith(s[:start].encode()) and p.read_bytes().endswith(s[end:].encode())
save(D/'maintenance-preservation.json',{'handoff_historical_tail_sha256':hashlib.sha256((R/'HANDOFF.md').read_bytes()[-12558:]).hexdigest(),
 'handoff_first_LF_only_insertion':True,'implementation_old_prefix_preserved':True,'inbox_outside_GLM_preserved':True,
 'remaining_first_LF_only_insertion':True,'candidate_and_initial_design_old_bytes_preserved':True})
print(json.dumps({'accepted_bounded_lab':True,'lab_files':27,'selection_runs':3,'training_runs':3,
 'total_backwards':3076,'total_optimizer_steps':3075,'formal_content_unchanged':288,'goal':'active'}))
