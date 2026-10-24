from pathlib import Path
import json,hashlib,subprocess,copy
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/149-index-reuse'
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def put(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']
for p in sorted(D.glob('*.status.json')):
 assert read(p)['exit_code']==(1 if p.name in ['greedy-recovery-v1.status.json','preservation-v1.status.json'] else 0),p.name
paths={'training':L/'training-check-v1/results.json','generation':L/'generation-check-v1/results.json','greedy_recovery':D/'greedy-recovery-v2.json','scoring_controls':L/'scoring-controls-v1/results.json','scores':L/'score-greedy-v1/scores.json','isolation':L/'isolation-v1/results.json','package':D/'package-complete-v1.json','portable':D/'portable-complete-v1.json','candidates':D/'candidate-check-v1.json','preservation':D/'preservation-check.json','execution':D/'execution-accounting.json'}
checks={k:read(p) for k,p in paths.items()};assert all(v['passed'] for v in checks.values())
assert checks['training']['rejection_count']==29 and checks['training']['tensor_nodes_compared']==545
assert checks['generation']['rejection_count']==31 and checks['scoring_controls']['check_count']==11
assert checks['candidates']['strict_display_formulas']==18
for row in checks['candidates']['files']:assert rec(R/row['path'])['sha256']==row['sha256']
pack=checks['package'];assert rec(R/pack['archive']['path'])==pack['archive'] and pack['member_count']==119
for row in pack['members']:assert rec(R/row['path'])['sha256']==row['sha256']
labfiles=[rec(p) for p in sorted(L.rglob('*')) if p.is_file() and '.pt' not in p.name];assert len(labfiles)==119
put(D/'lab-file-index.json',labfiles);put(D/'cache-file-index.json',[])
fixed=[D/n for n in ['model-candidate.md','paper-candidate.md','experiment-design.md','adoption-next.md']]+[L/n for n in ['README.md','training-design.md','SOURCES.md','LICENSE.md']]
put(D/'final-draft-source-lock.json',[rec(p) for p in fixed])
account=checks['execution'];assert account['optimizer_updates']==18 and account['aggregate_model_counters']['forward_attempts']==4100
scores=checks['scores']['overall'];assert (scores['requests'],scores['format_valid'],scores['answer_correct'],scores['evidence_exact'])==(12,0,0,0)
summary={'passed':True,'scope':'Implemented complete CPU workflow and complete learning/GPU design; only finite CPU diagnostics executed','train_steps':6,'train_pause':2,'train_tensor_nodes_equal':545,'train_payload_sha256':checks['training']['payload_sha256'],'generation_random_pauses':[0,1,7,9],'random_tokens':96,'random_cap':8,'greedy_tokens':1536,'greedy_cap':128,'greedy_resume_pause':7,'scores':scores,'synthetic_scoring_controls':11,'train_invalid_rejections':29,'generation_invalid_rejections':31,'aggregate_model_counters':account['aggregate_model_counters'],'optimizer_updates':18,'longest_training_trajectory_steps':6,'tokens_sampled_all_runs':account['tokens_sampled'],'portable_members':119,'portable_workflow_commands':9,'portable_expected_refusal':1,'portable_read_isolation_actual':True,'package':pack['archive'],'original_greedy_parent_failure_retained':True,'new_upstream_reading_credit':0,'formal_content':330,'navigation':7,'formal_integration':False,'GPU_API_weights_dependencies_agents_fees':0,'full_learning_executed':False}
put(D/'run-summary.json',summary)
put(R/'research/manifests/index-reuse-recovery-v1.json',{'date':'2026-10-24','parent_commit':parent,'lab_files_index':rec(D/'lab-file-index.json'),'core_source_contracts_retained':rec(L/'source-contracts.json'),'runtime_source':rec(L/'runtime-source-v1.json'),'source_snapshots':['training-source-v1','runtime-source-v1'],'data':'data-v1','design_version':5,'complete_CPU_workflow':True,'full_learning_executed':False,'package':pack['archive'],'portable_verification':rec(D/'portable-complete-v1.json'),'portable_evidence_index':rec(D/'portable-evidence-index.json'),'execution_accounting':rec(D/'execution-accounting.json'),'local_tensors_index':rec(D/'local-tensor-index.json'),'upstream_cache_added':0,'new_upstream_reading_credit':0,'new_model_weights_or_dependencies':False,'current_candidate_locks':[rec(p) for p in fixed]})
report=f'''# Lab149：完整CPU流程与断点恢复

2026-10-24，父{parent}，Goal active。上一批原创核心已私有push，属于progress。本批在同一Lab149接完整CPU流程；正式330内容+7导航不变，Hy4三正式页尚未接。完整1000步×三seed与多GPU仍为实验设计。

## 训练、状态与实际结果

数据与六层FSS/FSS四流311365参数核心不改。训练只读取train/validation/manifest，题目按direct/evidence成对；每样本目标交叉熵再取批均值，索引KL系数0.1，分母为有效F组×查询。使用AdamW矩阵衰减/其他零衰减两组、warmup+cosine、梯度裁剪和CPU确定性设置。

连续6步、暂停2步后恢复4步均实际运行。完整payload含模型、优化器矩、步数、Python/Torch RNG、计划/游标、验证历史、源/数据/运行环境身份；545张量节点及其余字段逐项精确一致，metrics与两段日志拼接同字节。最终逻辑payload SHA256={checks['training']['payload_sha256']}。序列化容器字节不同不当成逻辑状态不同。29个重哈希坏状态反例全部拒绝，覆盖来源、优化器缺项/负方差、非有限数、计划/游标与RNG等；checker不做神经前向。

六批训练CE为5.591001、5.503787、5.441983、5.357828、5.328439、5.291052；这是不同批次的短诊断，不能当固定样本的学习曲线。对一个测试世界、六任务/两模式，128词元预算全部生成1536词元，合法协议0/12、答案正确0/12、证据完全正确0/6。NA真值2、预测0，precision分母0保留null，recall0。失败没有从分母删掉；没有学习成功或加速成绩。

## 生成恢复、选址与独立评分

每请求使用seed与ID派生的独立随机流，PAD不采样，其余字节/结构ID无语法约束。prefill后可在0提交词元暂停；每个已提交词元都写入不可变cache，包括EOS，cache保留提示和所有输出及预测下一词元的last_logits。选址trace记在采样前，prefix+n对应即将预测第n个输出，不混用采样后的选址。

随机temperature0.9、cap8在0/1/7与跨请求9提交词元暂停后恢复，均与连续12请求/96词元的完整payload及输出精确一致；9时已有1完成请求及当前1词元。反转请求顺序不改变各请求完整结果。31个重哈希生成坏状态反例拒绝，覆盖缓存owner/词元/位置/末logits、trace/当前查询/FS复用、请求进度、RNG与源身份。cap8低于部分合法目标长度，只用于状态检查。

greedy128在第7词元恢复，也与连续1536词元及完整状态精确一致。原greedy-recovery-v1父进程在两个子CLI均成功后，因-S禁用site依赖而import torch失败；原源、log、exit1保留。greedy-check-v2用正常环境读取已有状态完成核对，没有重跑生成或抹去原失败。

独立评分器只连接public/answers与冻结输出，用独立oracle重算真值，分别记录语法、答案、证据顺序与完整度、NA指标。11个明确合成控制验证漏/乱证据、坏UTF8、缺EOS、重复ID、未完成请求等，控制的满分不是模型成绩。选址覆盖使用record_byte_spans+3；每预测步跨层选址并集，逐请求平均再跨请求平均。10个有非空证据请求的平均逐步词元覆盖为{scores['mean_request_step_token_recall']:.12f}。一条记录命中至少一个字节不代表读完整条或语义利用；单世界不报虚构bootstrap区间。

真实子进程读审计先主动读取answers触发拒绝，再实际训练1更新/生成1词元。训练只观察到manifest/train/validation，生成只观察到manifest/public，主动探测后无受限读取。此为被执行路径的Python open审计，不是通用安全沙箱。

## 完整包与实际计数

ZIP119成员/{pack['archive']['bytes']}B，SHA256={pack['archive']['sha256']}。在D:/llm-lab149-full-portable-v1重新解包，六数据文件重新生成同字节，导入源码均在包内，119原成员未变。verify-workflow执行9子命令（8成功、1预期覆盖拒绝），其中读隔离再实际执行两个子CLI；2与1+1训练、随机1词元恢复、评分和实际读隔离通过。使用已有解释器依赖，不是打包运行时。

包外新增5更新，51份非张量证据复制回research并逐字节核对。包外8张量只保存在本地并记录SHA；工作区19新张量同样忽略，不进ZIP或Git。原34成员核心包保留。

本批27个新execution记录合计4100根前向尝试/4100完成、18backward/18分散优化更新、3938采样词元、134prefill；最长轨迹6。8200索引调用、168教师调用是根调用内部，不另加为模型调用。没有重计旧核心历史执行或包外父级汇总；评分/状态checker本身无神经前向。没有GPU/API/上游权重/新依赖/新代理/费用。

## 维护与下一步

当前119非张量Lab文件（27份Python）、18展示公式/24本地链接通过。核心34文件中31不变；README/SOURCES/training-design三说明变更有before哈希。2552旧缓存、65历史源、四旧Lab72/99/105/137文件、18旧候选锁（核心三说明通过before核对）、140正式源与32旧本地张量保持。没有新增上游阅读、论文或Datawhale通读信用。

旧成果检查v1已核完旧哈希后，因checker多假定.gitignore新增行前有空白行而失败；实际只追加一行，原文件字节保持。v2只修正该期望，再次全部核对通过；原checker与exit1日志保留，未改.gitignore来迎合检查。

当前两候选与设计v5已同步。直接下一按adoption-next接Hy4三正式页、两个交互、下载、搜索/公式/移动/进度书签本地验收，再其他混元/家族/多模态/Datawhale/整书验收公开。旧B试听及1503–1514独立审阅不扩用。持续私有commit/push，Goal active；家族与整书未完成，未公开。
'''
p=R/'research/reading/index-reuse-recovery-v1.md';assert not p.exists();p.write_text(report,encoding='utf8',newline='\n')
accept={'date':'2026-10-24','parent_commit':parent,'passed_bounded_CPU_workflow_acceptance':True,'goal':'active','formal_content':330,'navigation':7,'Lab149_core':True,'Lab149_complete':True,'completion_scope':'Implemented CPU workflow and complete design; full learning/GPU and formal integration not executed','formal_integration':False,'design_version':5,'current_data':'data-v1','runtime_source':'runtime-source-v1','parameters_default':311365,'training_invalid_rejections':29,'generation_invalid_rejections':31,'scoring_controls':11,'strict_formulas':18,'portable_members':119,'portable_workflow_commands':9,'portable_expected_refusals':1,'root_forward_attempts':4100,'root_forward_completed':4100,'backward_calls':18,'optimizer_updates':18,'longest_training_trajectory_steps':6,'actual_greedy_scores':scores,'GPU_calls':0,'new_upstream_reading_credit':0,'new_Datawhale_credit':0,'new_agents':0,'dependency_installs':0,'fees':0,'old_cache_unchanged':2552,'public_release':False,'family_complete':False,'whole_book_complete':False,'evidence':{k:rec(p) for k,p in paths.items()},'next':'index-reuse-recovery-v1/adoption-next.md'}
put(R/'research/index-reuse-recovery-acceptance-v1.json',accept)
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes(),name
note='''
> **最新续作定位（Lab149完整CPU流程本批完成）**：2026-10-24，Goal active，父7ad4ceec。训练/完整状态、普通生成/恢复、独立评分/实际读隔离已接，采用data-v1/runtime-source-v1、设计v5。详reading/index-reuse-recovery-v1.md与index-reuse-recovery-acceptance-v1.json；完整学习/GPU仍设计，Hy4正式页未接，正式330+7。
>
> **实际检查**：6与2+4完整545张量/其余payload及日志精确；随机0/1/7/跨请求9及贪心7恢复同状态/输出。29训练/31生成坏状态拒绝，11合成评分控制。真实greedy128、12请求1536词元，正确0/协议0。119成员1886770B完整包外9流程命令（8成功1覆盖拒绝），六数据同字节/实际隔离；原父脚本-S末核失败保留，v2仅核已有状态通过。
>
> **直接下一与保持**：按index-reuse-recovery-v1/adoption-next.md接Hy4三正式页/两交互/下载/本地验收，再既定其他家族与Datawhale。全批4100根前向/18分散更新，最长6；旧31核心不变/3说明有before，2552缓存/65历史/四旧Lab72,99,105,137/18旧候选锁/140正式源/32旧张量保持。新Lab119非张量/19本地张量，包外8张量。0GPU/API/权重/依赖/代理/费用/阅读信用，无browser/preview；旧B/审阅不扩，私有备份，未complete。
>

'''
insertions=[]
for name,addition in [('HANDOFF.md',note),('research/first-edition-remaining-20261021.md','\n> 2026-10-24续更：Lab149完整CPU流程与包外验收已成，6与2+4完整状态、生成恢复和评分/实际隔离通过；短训练12请求正确0/合法协议0，完整学习/GPU仍设计。正式330+7不变。下一index-reuse-recovery-v1/adoption-next.md接Hy4三正式页/两交互/本地验收，再其余既定范围。Goal active，私有备份。\n\n')]:
 p=R/name;b=p.read_bytes();i=b.index(b'\n')+1;a=addition.encode();p.write_bytes(b[:i]+a+b[i:]);assert p.read_bytes().replace(a,b'',1)==b;insertions.append({'path':name,'addition':addition})
p=R/'research/implementation-log.md';b=p.read_bytes();p.write_bytes(b+('\n\n## 2026-10-24 Lab149完整CPU流程\n'+note).rstrip().encode()+b'\n');assert p.read_bytes().startswith(b)
inbox=R/'research/model-source-inbox.json';s=inbox.read_bytes().decode();decoder=json.JSONDecoder();start=s.rfind('{',0,s.index('"family": "混元 Hunyuan"'));old,n=decoder.raw_decode(s[start:]);end=start+n;part=s[start:end];a=part.rfind('{',0,part.index('"name": "Hy3与Hy4"'));entry,z=decoder.raw_decode(part[a:]);b=a+z;previous_entry=copy.deepcopy(entry)
entry['state']='Hy3_formal_Lab148_done_Hy4_Lab149_CPU_complete_formal_next';entry['next']='按index-reuse-recovery-v1/adoption-next.md接Hy4三正式页、两交互、下载与本地验收，再其余既定范围。'
v=entry['Hy4'];v.update(reading='reading/index-reuse-recovery-v1.md',acceptance='index-reuse-recovery-acceptance-v1.json',candidates=['index-reuse-recovery-v1/model-candidate.md','index-reuse-recovery-v1/paper-candidate.md'],design='index-reuse-recovery-v1/experiment-design.md',design_version=5,Lab149_implemented=True,Lab149_complete=True,Lab149_completion_scope='Complete CPU workflow and complete design; full learning/GPU/formal integration not executed',runtime_source='runtime-source-v1',optimizer_updates=18,optimizer_update_scope='Separate local and portable runs, longest trajectory6',lab_root_forward_attempts=4100,lab_root_forward_completed=4100,lab_autograd_calls=0,lab_finite_difference_objectives=0,lab_backward_calls=18,lab_execution_accounting='index-reuse-recovery-v1/execution-accounting.json',lab_training_rejections=29,lab_generation_rejections=31,lab_scoring_controls=11,lab_greedy_requests=12,lab_greedy_correct=0,lab_greedy_format_valid=0,lab_portable_members=119,full_learning_executed=False)
nl='\r\n' if '\r\n' in part else '\n'
def fmt(value,indent):
 lines=json.dumps(value,ensure_ascii=False,indent=2).splitlines();return lines[0]+''.join(nl+' '*indent+x for x in lines[1:])
part=part[:a]+fmt(entry,6)+part[b:]
for key,value in [('state','Large_Dense_A13B_TurboS_T1_Hy3_formal_Hy4_Lab149_CPU_complete_family_incomplete'),('next','Hy4三正式页/两交互/本地验收；其他混元多模态/家族/Datawhale/整书验收公开继续。'),('last_checked','2026-10-24'),('reading_records',old['reading_records']+['reading/index-reuse-recovery-v1.md'])]:
 k=part.rindex('"'+key+'":');vstart=part.index(':',k)+1
 while part[vstart].isspace():vstart+=1
 _,vend=decoder.raw_decode(part[vstart:]);part=part[:vstart]+fmt(value,4)+part[vstart+vend:]
updated=s[:start]+part+s[end:];new=json.loads(updated);prev=json.loads(s);family=next(x for x in new['families'] if x['family']=='混元 Hunyuan')
assert [x for x in family['entries'] if x['name']!='Hy3与Hy4']==[x for x in old['entries'] if x['name']!='Hy3与Hy4']
assert [x for x in new['families'] if x['family']!='混元 Hunyuan']==[x for x in prev['families'] if x['family']!='混元 Hunyuan']
assert {k:v for k,v in entry.items() if k not in ['state','next','Hy4']}=={k:v for k,v in previous_entry.items() if k not in ['state','next','Hy4']}
assert updated[:start]==s[:start] and updated[start+len(part):]==s[end:];inbox.write_bytes(updated.encode())
put(D/'maintenance-preservation.json',{'passed':True,'first_LF_insertions_only':insertions,'log_append_only':True,'other_families_and_entries_unchanged':True,'Hy3_existing_formal_fields_preserved':True,'outside_Hunyuan_raw_bytes_unchanged':True,'gitignore_append_only':True,'files':[{'before':rec(D/'before'/p),'after':rec(R/p)} for p in maintenance+['.gitignore']]})
print({'passed':True,'lab_files':119,'candidate_locks':8,'root_attempts':4100,'optimizer_updates':18,'package_bytes':pack['archive']['bytes'],'goal':'active'})
