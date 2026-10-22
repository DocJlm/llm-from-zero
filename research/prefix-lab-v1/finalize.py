from pathlib import Path
import ast,hashlib,json,re,subprocess,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/138-prefix-requests'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
def git(*args):return subprocess.check_output(['git',*args],cwd=R)
parent=git('rev-parse','HEAD').decode().strip();assert parent=='2e3a693be0fb4bc21a65052432bd59fe4c85a74b'
assert not (D/'content-check.json').exists()
outside=read(D/'outside-check.json');cli=read(D/'cli-check.json');package=read(D/'package.json');model=read(L/'model-check-v3/results.json');data=read(L/'data-check-v1/results.json');arithmetic=read(L/'arithmetic-v1/results.json')
assert outside['passed'] and outside['outside_removed'] and outside['source_members_unchanged'] and not Path(outside['outside_path']).exists()
assert len(outside['commands'])==5 and all(x['exit_code']==0 for x in outside['commands'])
assert cli['passed'] and len(cli['cases'])==8 and cli['source_output_bytes_unchanged']
assert model['passed'] and len(model['gradient_equivalence'])==18 and len(model['edge_cases'])==21 and len(model['diagnostic_updates'])==9
assert model['counts']=={'root_forward_attempts':1074,'root_forward_completed':1074,'backward_calls':122,'optimizer_steps':72}
assert model['checkpoint_cleanup']['removed'] and model['temporary_checkpoints_removed'] and model['wrong_controls']['both_rejected']
assert data['passed'] and data['requests']==512 and len(data['contract_rejections'])==23 and len(data['corrupt_packages_rejected'])==3
prior=read(R/'research/minimax-m2-primary-v1/arithmetic-v1/results.json')
assert {k:v for k,v in arithmetic.items() if k!='resumable_queue'}==prior
assert len(arithmetic['resumable_queue']['cases'])==45 and len(arithmetic['resumable_queue']['changed_update_broadcast_examples'])==4
for batch,script,passed in [('model-check-v1',D/'check-model-before-cleanup-fix.py',False),('model-check-v2',D/'check-model-v2-before-report-detach.py',True),('model-check-v3',L/'check-model.py',True)]:
 result=read(L/batch/'results.json');provenance=read(L/batch/'provenance.json')
 assert result['passed']==passed and provenance['results_sha256']==sha(L/batch/'results.json')
 assert provenance['sources']['check-model.py']==sha(script)
 for n,v in provenance['sources'].items():
  if n!='check-model.py':assert sha(L/n)==v
assert read(L/'model-check-v1/results.json')['error']['type']=='PermissionError'
assert (L/'check-model.py').read_bytes()==(D/'check-model-v2-before-report-detach.py').read_bytes().replace(b'flat_error=max(float((x-y).abs().max())',b'flat_error=max(float((x.detach()-y).abs().max())',1)
for label in ['model-check-v2','model-check-v3','outside-check-v1','cli-check-v1']:assert read(D/(label+'.status.json'))['exit_code']==0
for row in read(D/'lab137-before.json'):assert sha(R/row['path'])==row['sha256']
assert len(read(D/'lab137-before.json'))==30
caches=[]
for batch in ['minimax01-primary-v1','minimax-m1-primary-v1','minimax-m2-primary-v1','minimax-m2-code-v1']:
 rows=read(R/'research'/batch/'cache-file-index.json')
 for row in rows:assert sha(R/row['path'])==row['sha256']
 caches.append({'batch':batch,'files_unchanged':len(rows)})
assert sum(x['files_unchanged'] for x in caches)==575
archived=read(D/'v1-checkpoint-archive.json');archive_dir=Path(archived['destination']);assert archive_dir.is_relative_to(R/'.references')
for row in archived['files']:assert sha(archive_dir/row['name'])==row['sha256']
assert not Path(archived['source']).exists()
assert sha(R/package['zip_path'])==package['sha256'] and package['members']==27
with zipfile.ZipFile(R/package['zip_path']) as z:
 assert z.testzip() is None and len(z.namelist())==27
 for row in package['files']:assert hashlib.sha256(z.read(row['path'])).hexdigest()==row['sha256']==sha(L/row['path'])
assert not git('diff','--name-only','--','docs','tests','labs/137-cispo-weights','research/minimax-m2-code-v1','research/minimax-m2-primary-v1').strip()
assert len(list((R/'docs/zh-cn').rglob('*.md')))==307
for p in L.glob('*.py'):ast.parse(p.read_text(encoding='utf8'))
content=[];links=[]
for p in [L/'README.md',L/'training-design.md',D/'model-candidate.md',D/'paper-candidate.md']:
 t=p.read_text(encoding='utf8');sections=len(re.findall(r'^## ',t,re.M));answers=t.count('<details>');assert sections==8 and answers==(0 if p.name=='training-design.md' else 6)
 for href in re.findall(r'\]\(([^)]+)\)',t):
  if re.match(r'https?://',href):continue
  assert (p.parent/href.split('#')[0]).resolve().exists();links.append({'from':p.relative_to(R).as_posix(),'href':href})
 content.append({'path':p.relative_to(R).as_posix(),'sha256':sha(p),'sections':sections,'answers':answers})
files=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(L.rglob('*')) if p.is_file()]
assert len(files)==31 and not any(p['path'].endswith(('.pt','.pyc')) for p in files)
accept={'date':'2026-10-23','parent_commit':parent,'goal_status':'active','previous_goal_turn':'progress','scope':'Portable Lab138 actual-state/ancestor-prefix CPU contract experiment andcompleteCPU-to8GPU design;new candidates,formal integration pending.','lab':'labs/138-prefix-requests','lab_files':31,'copied_Lab137_files_preserved':30,'old_cache_files_verified':575,'new_external_sources_read':0,'new_Datawhale_credit':0,'new_paper_credit':0,'new_agents':0,'new_dependencies':0,'data':{'worlds':128,'requests':512,'split':'originalfirst128SFTworlds','max_tokens':40,'max_response':16,'contract_rejections':23,'corrupt_recomputed_SHA_packages_rejected':3,'successful_build_runs':2,'successful_data_check_runs':2,'initial_quote_syntax_failure_preserved':True},'arithmetic':{'successful_runs':2,'finite_configurations_each':1215,'conditional_lag_each':45,'exact_prefix_loss_gradient_each':16,'queue_JSON_restore_each':45,'update_broadcast_variants_each':4,'virtual_times_not_measured':True},'model':{'parameters':398976,'parameter_tensors':19,'diagnostic_worlds':8,'requests':32,'seeds':[137,138,139],'gradient_dtypes':['float64','float32'],'gradient_paths':3,'state_edge_cases':7,'negative_controls':2,'FP64_gradient_max_abs':max(x['errors']['gradients']['max_abs'] for x in model['gradient_equivalence'] if x['dtype']=='torch.float64'),'FP32_gradient_max_abs':max(x['errors']['gradients']['max_abs'] for x in model['gradient_equivalence'] if x['dtype']=='torch.float32'),'five_step_FP64_parameter_max_abs':max(x['five_step_parameter_error']['max_abs'] for x in model['diagnostic_updates']),'restore':'9branches×5originalsteps+3replayedsteps,model/Adam/RNG/requestSHA/maps/cursor exact','local_v1_status':'failed at checkpoint cleanup;1074forwards/122backwards/72steps observed,not labelledpass','local_v2_status':'pass;cleanup fixed;report-only tensor conversion warning','local_v3_status':'pass;report detach only;final packaged code','outside_final_package_status':'pass;all numeric,counts,restore SHA results matchv3','counts_per_execution':model['counts'],'executions_including_failed_v1':4,'aggregate_completed_forwards':4296,'aggregate_backwards':488,'aggregate_optimizer_calls':288,'longest_continuous_steps':5,'not_288_training_runs':True,'result_sha256':sha(L/'model-check-v3/results.json'),'unshared_positions':621,'unique_nodes':418,'padded_slots':448,'loss_terms_preserved':271,'speedup_claim':None},'resource_estimates_not_measured':True,'full_SFT_RL_runs':0,'real_model_generated_responses':0,'full_MiniMax_weights_or_FP8_MTP_backend':False,'GPU_DDP_runs':0,'cloud_fees':0,'portable_package':{k:package[k] for k in ['zip_path','bytes','sha256','members']},'outside_five_commands_exit0':True,'outside_temp_removed':True,'CLI_rejections':8,'failed_temp_checkpoints_archived_not_deleted':len(archived['files']),'archive_ignored_not_staged':True,'candidate_pages':2,'reader_pages_8sections_6answers':3,'complete_experiment_design_sections':8,'local_links':len(links),'formal_content':300,'navigation':7,'docs_tests_unchanged':True,'website_build':False,'browser_created':False,'all_commands_terminal':True,'public_release':False,'full_edition_acceptance':False,'pending':['M2 model/Forge paper/Lab138 formal pages,two relevant interactions,download/navigation/search/browser acceptance','128world timing,online sampling/full training andDDP execution remain design;no defaultGPUcost','Remaining MiniMax releases/multimodal/otherfamilies/Datawhale/completefirsteditionpublicrelease']}
record='''# Lab138：实际请求、前缀共享与恢复

2026-10-23，父2e3a693b；上一Goal回合有实质进展。本批新增labs/138-prefix-requests，目标保持active；不把便携实验通过当整书或网站完成。

## 已实现与实际运行

沿Lab137原始5050世界SHA划分，取前128个SFT世界，每个四份请求，共512条；包含短回答、长首段、追加工具观察、显式历史改写。最长40词元/回答16，在64/32设计上限内。保存词元、位置、祖先、回答mask、版本、工具ID等；23个非法合同与3份重写SHA的损坏包被拒绝。数据只是合成教师，工具只是记录字段，无真实模型生成或工具执行。

标准库算术每次1215有限调度/45条件lag/16精确前缀loss导数，新增45组JSON队列恢复与4种更新/广播例子。包内与仓库外各执行一次；虚拟时间不作性能。Lab13730文件逐SHA未改。

原创398976参数、19参数张量decoder，显式位置/祖先mask与原请求映射。8世界32请求，三seed137/138/139、FP64与FP32的逐请求/普通批处理/树合并三路径，全部logits、loss、参数梯度对比；7组边界状态，填充、逐世界累加与两个错误对照。前缀、位置、mask、版本和改写边界共同决定复用；不同版本标签只核缓存隔离，诊断仍用同一权重。

FP64梯度最大差1.1102230246251565e-16，FP32最大4.470348358154297e-8。三seed三路径各五步FP64 AdamW后参数最大差1.7832957333041577e-15。第二步checkpoint读回重放后三步，九个分支模型/Adam/RNG/游标/请求SHA/映射一致。每次检查72优化器调用是45原步加27重放，最多连续5步，非72完整训练run。

错误平展分支logits最大差0.7868455252156763、梯度0.013514227274308406；重复四请求去重loss从2.700869957822402降为0.6752174894556005。32请求621输入位置合并418节点（448填充槽），271损失项保持；未测加速，密集树mask可能增加开销。

## 失败、最终代码和便携包

初始数据脚本键名漏引号，语法失败无数据写入，修正后生成成功。模型v1在执行1074前向/122反向/72优化器调用后清理遇WinError32，passedfalse保留；外层wrapper误把label当路径，丢失stdout但子进程结果仍在。没有用“日志没出现”判定未运行或直接重启。

自动审批拒绝对遗留目录递归删除后，采用保留方式：核源/目标均在工作区，移入ignored .references/lab138-diagnostic-checkpoints-v1，保留SHA，不提交随机权重。v2给新建检查点明确关闭文件流、短暂清理重试并在清理前保存诊断；通过。v3只把统计量转float前加detach消除提示，最终通过。两旧脚本/失败记录都在research/prefix-lab-v1。

最终包lab138-prefix-requests-v1.zip，85373字节、27成员，SHA323af1633394f328fdda93a98c219affe89683e7cc54cc50ff653e9bd5d1e6ec。真实仓库外中文空格路径解包，README五命令退出0；所有数值/调用计数/恢复checkpointSHA同v3，数据字节一致，文件未被运行修改，外部目录已清。8项CLI拒绝无写。包无上游缓存/依赖/凭据/权重/旧失败脚本。详../prefix-lab-v1/package.json、outside-check.json、cli-check.json与verification-history.md。

四次模型执行包含v1失败、v2/v3成功及最终包外部成功，合4296完成前向/488反向/288诊断优化器调用，不把重复验证当288训练run。清理重试不重做模型计算。完整训练/在线采样、128世界计时矩阵、GPU/DDP仍设计；0云费用、新依赖、代理、新上游全文或Datawhale信用。

## 稿件和下一步

README及两新版候选各8节6答案，独立8节完整训练设计覆盖数据、目标分母、三合法/两错误路径、三seed、数值门槛、更新恢复、计时和CPU至8GPU安排；资源公式与五种DDP分母算术通过，不作真实分布式执行。

下一步用research/prefix-lab-v1的model-candidate.md、paper-candidate.md与Lab138接正式M2/Forge/实验三页、相关交互、下载导航和浏览器验收。正式仍300内容+7导航，本批docs/tests未改、不重跑网站。575旧缓存未变；所有启动命令终态，无浏览器/预览/代理待poll。B音频沿用户完整试听确认；全部其余MiniMax版本、多模态、家族、Datawhale与整书公开范围保留，持续私有commit/push。
'''
writes={D/'lab-file-index.json':pack(files),D/'content-check.json':pack({'passed':True,'rows':content,'local_links':links,'old_cache_files_verified':575,'lab137_files_verified':30,'formal_content':300,'navigation':7}),R/'research/prefix-lab-acceptance-v1.json':pack(accept),R/'research/reading/prefix-lab-v1.md':record.encode(),R/'research/manifests/prefix-lab-v1.json':pack({'date':'2026-10-23','parent_commit':parent,'new_external_sources':[],'basis':['minimax-m2-primary-v1.json','minimax-m2-code-v1.json'],'lab137_original_files':'../prefix-lab-v1/lab137-before.json','lab138_files':'../prefix-lab-v1/lab-file-index.json','package':'../prefix-lab-v1/package.json','verification':'../prefix-lab-acceptance-v1.json','derived_not_upstream_implementation':True,'old_caches':caches})}
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
note='''

> **最新续作定位（Lab138前缀共享）**：2026-10-23，Goal active，父2e3a693b。新增labs/138-prefix-requests：512教师请求、严格消息/工具ID合同、虚拟队列JSON恢复、398976参数三路径祖先attention/loss/梯度/五步诊断恢复与完整CPU至8GPU设计。README及两新版候选各8节6答案，训练设计8节。正式仍300+7。详research/reading/prefix-lab-v1.md及prefix-lab-acceptance-v1.json。
>
> **实际核查**：三seed两精度全预测/19参数梯度；7状态边界/填充/累加/两错误对照通过。每次1074前向122反向72优化器调用（45原步27重放，最长5步）。v1清理失败、v2/v3与最终包外部成功，合4296/488/288，非288训练run。512请求23合同拒绝/3改SHA损坏包拒绝；标准库1215/45/16及45队列恢复/4更新广播例每次，两次成功。
>
> **最终包**：85373B/27成员，research/prefix-lab-v1/lab138-prefix-requests-v1.zip，SHA323af1633394f328fdda93a98c219affe89683e7cc54cc50ff653e9bd5d1e6ec。仓库外中文空格五命令退出0、数值/数据/恢复SHA一致，8CLI拒绝无写，外部temp清。原30Lab137与575缓存未改。原失败/日志wrapper错误保留；遗留检查点递归删除被策略拦截，已核路径并保留移入ignored实验缓存，SHA记v1-checkpoint-archive.json。
>
> **直接下一步**：以research/prefix-lab-v1两新版候选与Lab138接正式M2/Forge/实验三页、相关交互、下载/导航/搜索/浏览器验收。当前无实际加速、在线采样/完整训练/GPU/DDP/费用/新依赖/代理；计时矩阵等仍设计。所有后续MiniMax/多模态/其他家族/Datawhale/整书公开范围继续。
>
> **收尾**：全部命令终态，无浏览器/预览/代理待poll，B音频沿用户确认；首LF/12558B尾/日志前缀/非MiniMax对象保护，持续私有commit/push，不提前公开/启Pages/标complete。
>
'''
p=R/'HANDOFF.md';old=p.read_bytes();i=old.index(b'\n')+1;writes[p]=old[:i]+note.replace('\n','\r\n').encode()+old[i:]
assert hashlib.sha256(writes[p][-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
log='''

## 2026-10-23 Lab138便携前缀共享与固定教师恢复实验

父2e3a693b。512教师请求/严格ID合同、三路径祖先attention、原样本loss保留、三seed两精度全logits/19参数梯度、7边界/填充/累加、两错误对照、九组五步FP64 AdamW与后三步重放完成；完整8节CPU至8GPU设计，README及新版模型/论文候选各8节6题。原Lab13730文件与575旧缓存SHA不变，正式仍300+7，docs/tests不改未构建网站。

模型每次1074前向122反向72诊断调用，v1清理失败及v2/v3/最终包外部共4296/488/288，最长连续5步不作288run。初数据键名错误、wrapper错误、临时占用均保留；删除临时目录被策略拒绝后核路径保留移入ignored缓存，SHA在archive记录。标准库1215/45/16及45队列恢复/4更新广播、数据23合同/3改SHA损坏包各两次；8CLI拒绝无写。包85373B/27成员SHA323af1633394f328fdda93a98c219affe89683e7cc54cc50ff653e9bd5d1e6ec，真实外部中文空格五命令退出0并与参考一致，temp清。0完整训练/在线回答/GPU/DDP/实测加速/费用/新依赖/代理/新上游全文/Datawhale信用。

下一正式M2/Forge/Lab138页面、交互/下载/导航/浏览器验收，再全部其余家族/多模态/Datawhale/整书公开。所有命令终态，B音频确认沿用，维护历史保护，Goal active持续私有备份。详reading/prefix-lab-v1.md与prefix-lab-acceptance-v1.json。
'''
p=R/'research/implementation-log.md';writes[p]=p.read_bytes()+log.replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';old=p.read_bytes();i=old.index(b'\n')+1;note='\r\n> 2026-10-23续更：Lab138已实现512请求合同、祖先前缀三路径、全梯度/五步诊断恢复、虚拟队列恢复与27成员便携包；外部五命令通过，失败保留。新版候选在prefix-lab-v1，直接下一正式M2/Forge/实验三页和交互/下载/浏览器验收。正式300+7，其余版本/家族/多模态/Datawhale/整书公开范围不变。完整计时、在线训练与DDP仍设计。\r\n';writes[p]=old[:i]+note.encode()+old[i:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';a=s.rfind('{',0,s.index('"family": "MiniMax"'));o,n=json.JSONDecoder().raw_decode(s[a:]);b=a+n;e=next(x for x in o['entries'] if x['name']=='MiniMax-M2')
e['state']='M2_primary_code_media_and_portable_Lab138_done_formal_integration_pending';e['research']['code_reading']='reading/minimax-m2-code-v1.md';e['research']['reading']='reading/prefix-lab-v1.md';e['research']['acceptance']='prefix-lab-acceptance-v1.json';e['research']['candidate_model']='research/prefix-lab-v1/model-candidate.md';e['research']['candidate_paper']='research/prefix-lab-v1/paper-candidate.md';e['research']['experiment_design']='labs/138-prefix-requests/training-design.md';e['research']['portable_lab']='labs/138-prefix-requests';e['research']['portable_zip']='research/prefix-lab-v1/lab138-prefix-requests-v1.zip';e['pending']='Formal M2/Forge/Lab138 integration with interactions,downloads,navigation andbrowser acceptance;all laterfamily scope remains'
o['state']='MiniMax01_M1_formal_done_M2_primary_code_media_Lab138_done_formal_remaining_family_pending';o['next']='用prefix-lab-v1两候选与Lab138完成正式M2/Forge/实验页和交互、下载、导航、搜索、浏览器验收；其余所有版本、多模态、家族、Datawhale和完整首版公开继续。';o['reading_records'].append('reading/prefix-lab-v1.md');o['last_checked']='2026-10-23'
lines=json.dumps(o,ensure_ascii=False,indent=2).splitlines();rep=lines[0]+''.join(nl+'    '+line for line in lines[1:]);new=s[:a]+rep+s[b:];assert new[:a]==s[:a] and new[a+len(rep):]==s[b:];json.loads(new);writes[p]=new.encode()
writes[D/'maintenance-preservation.json']=pack({'HANDOFF_first_lf_insertion':True,'HANDOFF_tail_bytes':12558,'HANDOFF_tail_sha256':hashlib.sha256(writes[R/'HANDOFF.md'][-12558:]).hexdigest(),'implementation_log_prefix_preserved':writes[R/'research/implementation-log.md'].startswith((D/'before/research/implementation-log.md').read_bytes()),'non_MiniMax_prefix_suffix_preserved':True,'old_cache_files_unchanged':575,'old_Lab137_files_unchanged':30,'docs_tests_unchanged':True})
for p,data in writes.items():p.write_bytes(data)
print(json.dumps({'passed':True,'lab_files':len(files),'package_members':27,'local_links':len(links),'formal_content':300,'navigation':7,'old_caches_unchanged':575,'goal':'active'}))
