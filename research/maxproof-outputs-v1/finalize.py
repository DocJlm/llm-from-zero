from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='59e49cd57d6dc732e4699676a2fb2dfd1f09bf36'
assert not (R/'research/maxproof-outputs-acceptance-v1.json').exists()
for label in ['claims-v1','claims-v2','witnesses-v1','witnesses-v2','draft-v1','reading-v1']:assert read(D/(label+'.status.json'))['exit_code']==0
a=read(D/'output-claims-check-v2.json');w=read(D/'witness-check-v2.json');c=read(D/'draft-check.json');r=read(D/'reading-reconciliation.json');assert all(x['passed'] for x in [a,w,c])
g=a['groups'];assert len(g)==10 and len(g['IMO-P1']['constructions'])==84 and set(g['IMO-P1']['n3_incidence_class_cover_counts'])=={'0','1','3'}
assert len(g['IMO-P2']['rational_configurations'])==16 and len(g['USAMO-P3']['rational_configurations'])==14
assert g['IMO-P3']['ordered_pairs']==4096 and g['IMO-P4']['starts']==2048 and g['IMO-P6']['small_boards']==32
assert g['USAMO-P2']['rows']==5460 and g['USAMO-P2']['counterexample_count']==len(g['USAMO-P2']['algorithm_counterexamples'])==130
assert [x['solitary_count'] for x in g['USAMO-P4']['exhaustive_counts']]==[1,3,7,15] and g['USAMO-P6']['ordered_pairs_checked']==16384
assert w['raw_value_bad_greedy_trace']['final']==64 and w['raw_value_good_greedy_trace']['final']==32 and w['grid_witness']['rows']==['AxBB','ACCx','xCCD','EExD']
oldclaims=read(D/'output-claims-check.json');assert oldclaims['groups']['USAMO-P2']['algorithm_counterexamples']==g['USAMO-P2']['algorithm_counterexamples'][:20]
assert len(g['IMO-P1']['n3_incidence_classes'])>0 and read(D/'witness-check.json')==w
assert r['all71_text_pages_read'] and r['new_text_pages']==list(range(34,72)) and len(r['new_viewed_pages'])==22 and r['unique_original_pages_viewed']==37 and not r['full_independent_contest_regrade']
assert c['candidate_sections']==c['full_design_sections']==8 and c['answers']==6 and c['strict_display_formulas']==3 and c['full_report_text_read'] and not c['formal_integration']
for row in read(D/'reading-records.json'):assert sha(R/row['path'])==row['sha256']
old=[]
for batch in read(R/'research/minimax-speech-formal-v1/asset-check.json')['old_cache']+[{'batch':'maxproof-primary-v1','files_unchanged':156}]:
 rows=read(R/'research'/batch['batch']/'cache-file-index.json');assert len(rows)==batch['files_unchanged']
 for row in rows:assert sha(R/row['path'])==row['sha256']
 old.append({'batch':batch['batch'],'files_unchanged':len(rows)})
assert sum(x['files_unchanged'] for x in old)==1300
for row in read(R/'research/maxproof-primary-v1/final-draft-source-lock.json'):assert sha(R/row['path'])==row['sha256']
for row in read(R/'research/minimax-speech-formal-v1/final-source-lock.json'):assert sha(R/row['path'])==row['sha256']
for row in read(R/'research/reference-voice-lab-v1/lab-file-index.json'):assert sha(R/row['path'])==row['sha256']
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','docs','labs','research/maxproof-primary-v1'],cwd=R).strip()
catalog=read(R/'docs/.vitepress/theme/data/catalog.json');assert sum(x['kind']!='navigation' for x in catalog)==314 and sum(x['kind']=='navigation' for x in catalog)==7
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
accept={'date':'2026-10-23','parent_commit':parent,'previous_goal_turn':'progress','goal':'active','scope':'MaxProof complete text reading and bounded appendix checks; Lab144/formal implementation remain','new_text_pages':38,'new_original_pages_viewed':22,'cumulative_text_pages':71,'cumulative_original_pages_viewed':37,'complete_model_outputs_read':12,'full_independent_contest_regrade':False,'bounded_problem_groups':10,'final_checks':'maxproof-outputs-v1/output-claims-check-v2.json','final_witnesses':'maxproof-outputs-v1/witness-check-v2.json','arithmetic_scope':{'sunny_constructions':84,'sunny_complete_incidence_n':3,'rational_geometry_configurations':[16,14],'bonza_pairs':4096,'divisor_sequence_starts':2048,'small_grid_permutations':32,'floor_function_n_range':[2,16],'greedy_input_rows':5460,'greedy_inputs_with_a_losing_tie_branch':130,'carry_transition_cases':20,'sumset_vs_automaton_range':[0,9999],'totient_pairs':16384,'inverse_descent_steps':12},'revision_preserved':'v1 missed non-sunny single-point incidence classes; v2 adds them and retains all130 greedy counterexamples; n3 feasible k stays0/1/3','candidate':c,'design_environment':'Python3.13.7 and existing Lab143 pins numpy2.3.5/torch2.9.1; proposed stage/DDP/resume CLI notimplemented','old_cache':old,'old_primary_candidate_files_unchanged':5,'previous_formal_source_files_unchanged':78,'Lab143_files_unchanged':57,'formal_content':314,'navigation':7,'new_neural_model_runs':0,'generation_API_calls':0,'GPU_runs':0,'new_dependencies':0,'cloud_fees':0,'new_agents':0,'new_upstream_downloads':0,'new_Datawhale_credit':0,'new_audio_listening':False,'old_B_audio_confirmation_preserved':True,'old_policy_blocked_temp_directories_untouched':True,'all_started_commands_terminal':True,'new_browser_or_preview':False,'public_release':False,'full_edition_acceptance':False,'next':['Implement Lab144 finiteproofkernel,data generation,searchandcheckpoint contracts','Bounded necessary neuralchecks andcomplete CPU/GPU designimplementation','MaxProof/Lab144 formal pages,widgets,downloads,localacceptance','Remaining model families,multimodal,Datawhale,fullbook acceptanceandpublicrelease']}
reading='''# MaxProof附录D：累计文本通读与有限核验

2026-10-23，父59e49cd57d6dc732e4699676a2fb2dfd1f09bf36。上一Goal轮为progress，本轮goal继续active。

新读第34–71页38页文字，接前批1–33页，累计71页文本通读；新看22页原图，累计37页。12份完整模型输出均读，但不等于独立给12题重新打分。原始PDF与156缓存保持，实际页范围和逐页观察见maxproof-outputs-v1/reading-records.json；每题候选编号/轮次/作者分数在output-index.json。

10题做限定范围的精确计算：84格点构造、n3完整关联类别，16+14有理几何配置，4096整除对、2048约数序列起点、32小棋盘空格排列、n2…16取整全断点区间、5460合并输入、20进位转移及0…9999和集对照、16384欧拉函数条件对、12逆下降。IMO P5与USAMO P5仅有阅读记录，不计独立运行。没有把有限验证推广成无界证明。

两份失败候选有具体见证：合并[1,4,1,8,1]存在合法贪心平局路径到64，违反<60，而另一合法路径到32；真实中间状态给出错误不等式推理的8>7、7≤8但8不大于8。4×4棋盘有五块矩形且每行列一空格，任意行列重排不能保矩形。均由原始整数/逐格独立回放确认。最终记录全部130个存在失败平局分支的输入，不说所有平局分支都会输。

首次n3枚举只含两点线与generic sunny单点，漏了非sunny单点类别，虽结果集合正确但覆盖声明过强。v2补齐全部水平/垂直/斜率−1相关类别，重跑10组及原始见证，结果仍0/1/3。v1脚本、结果和日志保留，最终用output-claims-check-v2.json/witness-check-v2.json。逆下降v2另核实际Fibonacci整数序列。

来源中部分问题是局部书写，不能混为整体错误：p35三共线句过强、p60求交符号、p63展开/系数、p70中间漏1；p40/41括号则是文本提取损坏，原页表达正确。p50旧Unicode标记已通过原图确认为x_n²，原缓存不涂改。候选轮次与附录A仍有冲突，不能重建真实运行。

新版八节六题带读新增逐步反例；八节Lab144设计补Python/现有依赖版本、数据模板、训练/DDP/恢复CLI计划和变换保结构合同。3展示公式严格KaTeX、2本地链接通过。目录/模型/搜索代码尚未实现，CLI明确待实现；正式仍314+7，未更改网站，无新增网站构建或浏览器验收。

原1300上游缓存、前批5稿件/算术锁、78正式源、57Lab143均SHA保持，四维护文件历史字节保护。0新权重/模型执行/生成API/GPU/依赖/费用/代理/上游下载/Datawhale信用，无新浏览器或预览，所有命令终态。旧Lab114B试听确认保留、不转移；旧策略拒绝目录不触碰。

下一直接实现Lab144有限证明内核、原创数据与搜索恢复合同，再必要小模型检查及正式MaxProof带读/实验/交互/便携包验收；其余家族、多模态、Datawhale和整书验收公开范围不变。持续私有备份，未公开、不标goal完成。
'''
writes={R/'research/maxproof-outputs-acceptance-v1.json':pack(accept),R/'research/reading/maxproof-outputs-v1.md':reading.encode(),R/'research/manifests/maxproof-outputs-v1.json':pack({'date':'2026-10-23','parent_commit':parent,'paper':'https://arxiv.org/abs/2606.13473v1','paper_sha256':read(D/'start.json')['source_pdf_sha256'],'source_cache_index':'../maxproof-primary-v1/cache-file-index.json','reading_records':'../maxproof-outputs-v1/reading-records.json','reading_reconciliation':'../maxproof-outputs-v1/reading-reconciliation.json','output_index':'../maxproof-outputs-v1/output-index.json','acceptance':'../maxproof-outputs-acceptance-v1.json','full_report_text_read':True,'full_independent_contest_regrade':False,'new_upstream_downloads':0,'new_Datawhale_credit':0})}
note='''

> **最新续作定位（MaxProof附录D已读，Lab144下一）**：2026-10-23，Goal active，父59e49cd5。新读34–71页38文本/22原页，累计71文本/37原页及12份完整输出；不等于比赛重评。详reading/maxproof-outputs-v1.md与maxproof-outputs-acceptance-v1.json。
>
> **本批证据**：10题有限精确核验，含16+14有理几何、4096整除对、2048约数起点、32小棋盘、5460合并输入/130失败平局分支、0…9999和集/进位对照、16384phi条件对。独立回放15总和贪心64失败/32成功、4×4五矩形。v1遗漏非sunny单点类别，v2补齐后n3仍0/1/3，旧证据保留。最终用outputs-v1内claims/witness-v2；源码/公式损坏与真实反例分别记。
>
> **下一步**：直接实现Lab144有限证明内核/数据/搜索/恢复合同，必要模型小检查与完整CPU至8GPU设计落实，再MaxProof/Lab144正式交互下载验收；其余家族/多模态/Datawhale/整书公开继续。新版候选与设计在research/maxproof-outputs-v1，各8节/候选6题，3公式/2链接通过；计划CLI未实现。正式314+7不变，原1300缓存/5前批锁/78正式源/57Lab143保持；0新模型/GPU/API生成/依赖/费用/代理/上游下载/Datawhale信用。旧B确认不转移，旧受阻目录不触碰，未公开/complete。
>
'''
p=R/'HANDOFF.md';raw=p.read_bytes();i=raw.index(b'\n')+1;writes[p]=raw[:i]+note.replace('\n','\r\n').encode()+raw[i:];tail=hashlib.sha256(writes[p][-12558:]).hexdigest();assert tail=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
p=R/'research/implementation-log.md';addition=('\n\n## 2026-10-23 MaxProof附录全文阅读与有限见证\n\n'+note.replace('> **','**').replace('\n>\n','\n\n')).rstrip()+'\n';writes[p]=p.read_bytes()+addition.replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';raw=p.read_bytes();i=raw.index(b'\n')+1;more='\r\n> 2026-10-23续更：MaxProof补34–71页，累计71文本/37原页；12解答读完但未比赛重评，10题有限精确核验与两个独立失败见证。v2补单点直线类别，原证据保留。新版候选/完整设计在maxproof-outputs-v1，下一直接Lab144内核/数据/搜索/恢复/必要模型与正式集成。正式314+7不变，其他家族/多模态/Datawhale/整书验收公开继续。\r\n';writes[p]=raw[:i]+more.encode()+raw[i:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';start=s.rfind('{',0,s.index('"family": "MiniMax"'));obj,n=json.JSONDecoder().raw_decode(s[start:]);end=start+n;entry=next(x for x in obj['entries'] if x['name']=='MaxProof');entry.update({'state':'report71text37images_read_boundedoutputs_checked_Lab144_implementation_next','reading':'reading/maxproof-outputs-v1.md','acceptance':'maxproof-outputs-acceptance-v1.json','full_report_read':True,'reading_scope':'71textpages/37originalpages;12completeoutputsread;10boundedproblemchecks;notcontest_regrade','full_contest_proofs_verified':False,'formal_integration':False,'candidate':'maxproof-outputs-v1/paper-candidate.md','design':'maxproof-outputs-v1/experiment-design.md','next':'ImplementLab144 finiteproofkernel,data,search/recovery andnecessarysmallmodelchecks;thenformalpages'});obj['state']='MiniMax_formal_through_Speech_MaxProof_read_Lab144_formal_remaining';obj['next']='Lab144有限证明内核/数据/搜索恢复及必要小模型，再MaxProof正式带读/实验；其余家族/多模态/Datawhale和整书验收公开继续。';obj['reading_records'].append('reading/maxproof-outputs-v1.md');obj['last_checked']='2026-10-23';ls=json.dumps(obj,ensure_ascii=False,indent=2).splitlines();replacement=ls[0]+''.join(nl+'    '+x for x in ls[1:]);new=s[:start]+replacement+s[end:];assert new[:start]==s[:start] and new[start+len(replacement):]==s[end:];json.loads(new);writes[p]=new.encode()
writes[D/'maintenance-preservation.json']=pack({'HANDOFF_first_LF_insertion':True,'HANDOFF_historical_tail_bytes':12558,'HANDOFF_historical_tail_sha256':tail,'implementation_log_prefix_unchanged':True,'non_MiniMax_bytes_unchanged':True,'old_cache_files_verified':1300,'previous_formal_source_files_verified':78,'Lab143_files_verified':57,'previous_primary_locked_files_verified':5})
writes[D/'final-source-lock.json']=pack([rec(D/x) for x in ['paper-candidate.md','experiment-design.md','appendix-findings.md','check-output-claims.py','output-claims-check-v2.json','check-witnesses.py','witness-check-v2.json','reading-records.json','reading-reconciliation.json','output-index.json']])
for p,raw in writes.items():assert not p.exists() or p.relative_to(R).as_posix() in maintenance;p.write_bytes(raw)
print(json.dumps({'passed':True,'new_text_pages':38,'cumulative_text_pages':71,'bounded_problem_groups':10,'full_contest_regrade':False,'formal_content':314,'goal':'active'}))
