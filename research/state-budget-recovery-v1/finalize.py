from pathlib import Path
import json,hashlib,subprocess,copy
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/147-state-budget'
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def put(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
def write(p,s):
 with p.open('x',encoding='utf8',newline='\n') as f:f.write(s)
start=read(D/'start.json');parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==start['parent_commit']
proofs={n:read(D/(n+'.json')) for n in ['docs-check','run-audit','preservation-check','portability-check','candidate-link-repair']};assert all(x['passed'] for x in proofs.values())
recovery=read(L/'recovery-check-v2/results.json');assert recovery['passed'] and len(recovery['training_rejections'])==29 and len(recovery['generation_rejections'])==25
for p in D.glob('*.status.json'):assert read(p)['exit_code']==(1 if p.name=='docs-check-v1.status.json' else 0),p.name
for row in read(D/'lab-file-index.json'):assert rec(R/row['path'])['sha256']==row['sha256'],row['path']
for row in proofs['docs-check']['files']:assert rec(R/row['path'])['sha256']==row['sha256']
train_names=['train-full-v1','train-paused-v1','train-resumed-v1','train-full-v2','train-paused-v2','train-resumed-v2','recovery-check-v2/isolated-training'];gen_names=['generate-full-v1','generate-full-v2','generate-paused-v2','generate-resumed-v2','generate-split-v2','generate-portable-reference-v2','recovery-check-v2/isolated-generation']
trains=[read(L/n/'summary.json') for n in train_names]+[proofs['portability-check']['neural_runs']['training']];gens=[read(L/n/'summary.json') for n in gen_names]+[proofs['portability-check']['neural_runs']['generation']]
summary={'model_root_forward_attempts':sum(x['forward_calls'] for x in trains)+sum(x['forward_calls_this_invocation'] for x in gens),'model_root_forward_completed':sum(x['forward_calls'] for x in trains)+sum(x['forward_calls_this_invocation'] for x in gens),'training_forward_calls':sum(x['forward_calls'] for x in trains),'generation_forward_calls':sum(x['forward_calls_this_invocation'] for x in gens),'backward_calls':sum(x['backward_calls'] for x in trains),'optimizer_updates_across_independent_runs':sum(x['optimizer_updates_this_invocation'] for x in trains),'longest_continuous_plan_updates':6,'autograd_grad_calls':0,'generation_processed_positions':sum(x['processed_positions_this_invocation'] for x in gens),'training_runs':train_names+['portable-train'],'generation_runs':gen_names+['portable-generated'],'corruption_parent_model_forwards':0,'GPU_runs':0,'external_generation_API_calls':0,'scope':'All actual local, retained-v1, isolation and outside-package numerical runs; not a single 27-step training trajectory'}
assert summary['model_root_forward_completed']==5301 and summary['training_forward_calls']==36 and summary['generation_forward_calls']==5265 and summary['backward_calls']==summary['optimizer_updates_across_independent_runs']==27
put(D/'execution-summary.json',summary)
tensors=[rec(p) for p in sorted(L.rglob('*.pt'))];assert len(tensors)==14;put(D/'local-tensor-index.json',{'local_only':True,'excluded_from_git_and_zip':True,'rebuild_recipe':'README.md and training-design.md; deterministic payload checks in portability-check.json','files':tensors})
pkg=read(D/'package-manifest.json');assert pkg['member_count']==106 and pkg['lab_files']==105
mp=R/'research/manifests/state-budget-recovery-v1.json';put(mp,{'date':'2026-10-24','parent_commit':parent,'current_runtime_source':rec(D/'runtime-source-v2.json'),'historical_runtime_source':rec(D/'runtime-source-v1.json'),'data':'labs/147-state-budget/data-v2','codec':'bytes147-v2','lab_file_index':rec(D/'lab-file-index.json'),'local_tensor_index':rec(D/'local-tensor-index.json'),'package':rec(D/'lab147-state-budget-v2.zip'),'package_manifest':rec(D/'package-manifest.json'),'new_upstream_sources':0,'new_full_reading_credit':0,'dependency_installations':0,'existing_dependencies_now_declared':['torch2.9.1+cpu','numpy2.3.5'],'source_snapshot_directory':'state-budget-recovery-v1/before/runtime-v1','GPU_executed':False})
score=read(L/'score-v2/results.json');split=read(L/'score-split-v2/results.json');assert score['correct']==score['parseable']==split['correct']==split['parseable']==0
rp=R/'research/reading/state-budget-recovery-v1.md'
write(rp,f'''# Lab147训练、生成恢复与完整便携流程

2026-10-24，父{parent}，上一goal turn为progress，Goal active。当前labs/147-state-budget采用data-v2/bytes147-v2、runtime-source-v2、train/generate/score/recovery各v2。正式323内容+7导航未改；本批实现CPU全流程与必要小检查，完整三seed学习、RL和多GPU按完整设计保留，不能把局部实验等同整书完成。

## 实现范围与批量口径

增加checkpoint、training/train、sampling、generation/generate、scoring/evaluate、resources/estimate、scoring/recovery检查。训练按完整short/trace/auto三元组取样；batch_questions=2为2题6样本，默认32题为96模式样本，DDP设计相应2/4/8卡为16/8/4题和48/24/12样本。损失仍先每样本目标均值、再样本平均；时间尺度、norm等参数使用单独无weight-decay组。

训练checkpoint含模型、两个AdamW参数组及状态、配置/源/运行时/数据/词表身份、完整总计划、步数/问题与样本游标、Python/NumPy/Torch/CUDA RNG和累计验证历史。恢复必须匹配相同预算与设置。当前常数LR3e-4、AdamW(.9,.95)、eps1e-8、weight_decay主组.01、clip1，源码/环境身份固定；CPU只执行FP32，CUDA/bf16入口未在GPU执行。

生成只禁PAD/BOS/USER/ASSISTANT输出角色，没有强制协议、强制正确答案或按答案选模式。auto第一个模式标记是真实输出；split预算只有强制short或第一个结构SHORT可降到32，其他160。保存请求顺序、已完成样本、当前前缀/未消费的最后词元、卷积/SSM/KV、解析器和独立CPU采样RNG。完整模型cache仍batch1/eval/无autocast。显式stop-after边界验收，不承诺任意断电前最后词元自动保存。

## 真实短训练与恢复

最终v2全6与先2再4的完整payload SHA均b1c72da06b8262683770a4552156c9398ede8a97e1af96b5e22f512bf30c7cc4；模型SHA3b1690abfe10441b7fd07422090630a7655e512f66c5477c419ce84dee14bfb6。模型/优化器/全部RNG/计划/游标/验证历史精确，六步metrics同字节。Torch容器SHA不同，不把容器差异误作状态不同。

每步2题6模式样本，累计12题呈现/36样本；只在第3/6步检查前2验证题的6模式样本，验证目标CE5.4024863/5.2417164。不是全验证集学习曲线，也未比较三seed或模型控制的学习能力；最长连续6更新。

v1连续与恢复本已一致，随后补查发现校验允许清空Adam状态、负exp_avg_sq、删除验证历史。checkpoint-boundary-before.json保存三个实际接受观察，旧13运行模块完整保留。v2要求非专家等始终使用参数在step>0拥有状态、方差非负、验证记录不漏已发生检查点；可能从未激活的专家允许未建状态。重跑后v1/v2训练日志和模型同字节/同身份，变化是恢复校验，不伪造训练修复收益。

## 真实生成与独立评分

最终相同160上限、6题×3模式共18请求，1818实际输出词元（short638/trace637/auto543），4407处理位置；0正确、0可解析，12 expected_think_open、6 missing_structural_choice。三模式长度终止3/3/2，其余EOS终止。问题来自同一世界；世界bootstrap虽输出1000次重采样区间，单世界不能建立泛化置信度。

163词元暂停时完成首请求160词元，第二请求生成3词元。暂停+续跑完整生成payload SHA均d172782b798b4b68b26fe7ac1b60eedae2f17d68230ae3ea99208d7715640fbd，samples.json同字节；工作轨迹的request/token-index/prefill/处理位置也精确。时间读数分别保留，不比较它们是否相等。

split预算short32/trace160另实际生成1377词元（184/621/572），仍0/18正确和0/18解析，auto六次均未产生合法选择。当前每轮共享一条采样随机流，预算变化影响后续请求随机消耗，因此不是请求级相同随机数的纯预算因果对照；正式实验若要这种对照，设计要求预先按请求ID独立种子并重新登记源码。旧v1的12词元上限/216输出也保留，它不足以容纳长证书，不能作为trace能力比较。

scoring是标准库独立回放，先校输出身份/长度/模式/实际缓存几何与解析，再用不导入生成器的oracle复算并核冻结答案；坏格式不丢弃。short证书不适用，auto证书分母为实际选trace者，另报非法选择、缺失拒答与已知题误拒答。18个全正确受控夹具不是模型成绩；另测错答案、正确答案假证书、坏auto三种负例及9种元数据/来源拒绝。

## 损坏拒绝与真实读取隔离

29种训练、25种生成变异包括重算payload校验值后的源/运行时/数据/设置/游标、Adam布局/形状/负方差/步数、RNG、缺历史、cache owner/doc/SSM/卷积、解析器与已完成记录变异。全部拒绝。它证明这些显式检查，不把可重算的SHA当不可伪造认证。

实际审计子进程先主动open受保护文件确认拒绝1次，再运行真实train（1更新+验证）和generate（3请求12词元），执行期受保护读取0。训练封锁answers/worlds/public-problems，生成封锁answers/worlds/train/validation；独立evaluate才读取答案。审计依据是执行路径的open事件，不是只检查import字符串，也不是通用恶意代码沙箱。

## 资源、计时和边界

标准库资源核与五模型参数数量/12词元cache19968字节一致，分别列参数/梯度/Adam、SSM、卷积、KV、注意力分数与状态历史形状；峰值内存、优化器标量步数、临时副本等未当精确实测。三状态层缓存16896字节、attention每历史词元256字节的固定配置账不推广成闭源模型几何。

timings.json是真实模型调用和CPU采样分量，计数与处理位置逐项核对；没有包括分词、加载、全部传输/解析/文件写入，不能称端到端TTFT或生产解码吞吐。部分诊断并发运行，耗时不能用作受控速度比较。完整设计另规定token-ready端点、预热、设备同步和重复；本批无GPU、NCCL、模型API或云费用。

## 便携与执行计数

完整CPU流程包lab147-state-budget-v2.zip有{pkg['member_count']}成员（105本地Lab文件+内嵌PACKAGE-MANIFEST），{pkg['archive_bytes']}字节，SHA {pkg['archive_sha256']}。不含.pt、依赖、虚拟环境、上游模型/权重或凭据；14个本地短检查点有单独SHA清单，包内用同源/数据/计划重建。

包外11命令（10成功+1预期覆盖拒绝），13文件同字节；2步训练完整payload精确。包外真实生成与本地2步模型参考内容相同，仅实际训练容器SHA字段可不同且各自核真实文件；之后独立评分完成。所有样本/参数/RNG实际执行，没有用复制结果代替运行。临时目录留存，未递归清理。

全批包含保留v1、v2、隔离、便携：5301根前向尝试/完成（训练36+生成5265），27次backward和27次分散优化更新，最长连续6；0额外autograd.grad、0GPU/API。构造/校验模型不计为前向，29+25坏checkpoint均在数值前向前拒绝。详细执行清单见execution-summary.json。

## 保留与直接下一

105非张量Lab文件有SHA；旧核心42文件不变，仅README、training-design、SOURCES和requirements更新，四原件保存。NumPy2.3.5早已安装，本次补齐依赖声明，没有安装软件。旧1944缓存/65历史Mamba源、72Lab145/99Lab146/90正式源及九候选锁保持。README/三候选各8节6题，完整设计8节，6严格式/本地链接通过；候选遗留experiment-design.md相对路径在本批被严格检查发现并改指真实Lab设计，旧稿/失败日志保留。

正式323+7不变。下一将models/hunyuan-turbos、models/hunyuan-t1、papers/hunyuan-turbos与labs/state-budget四候选接正式入口、交互、下载和本地验收；这些目标路径尚未创建，不能预计页数。HY2.0原始技术全文、其余混元/多模态/家族/Datawhale和整书公开范围保持。0新增上游阅读信用/下载/代理；旧B试听与旧审阅范围不扩。无browser/preview，持续私有备份，未公开/complete。
''')
ap=R/'research/state-budget-recovery-acceptance-v1.json';put(ap,{'passed':True,'date':'2026-10-24','parent_commit':parent,'goal':'active','scope':'Lab147 implemented CPU workflow and bounded acceptance; complete extension design','reading':rec(rp),'manifest':rec(mp),'lab_file_index':rec(D/'lab-file-index.json'),'package':rec(D/'lab147-state-budget-v2.zip'),'portability':rec(D/'portability-check.json'),'recovery':rec(L/'recovery-check-v2/results.json'),'execution_summary':rec(D/'execution-summary.json'),'formal_content':323,'navigation':7,'formal_integration':False,'CPU_workflow_implemented':True,'full_three_seed_training_executed':False,'RL_implemented':False,'multiGPU_implemented':False,'complete_extension_design':True,'equal_budget_actual_correct':0,'equal_budget_actual_requests':18,'new_primary_readings':0,'new_dependencies_installed':0,'new_agents':0,'GPU_executed':False})
note='''
> **最新续作定位（Lab147完整CPU流程本批完成）**：2026-10-24，Goal active，父73e0658c。训练/生成/检查点/独立评分/资源CLI与真实答案读隔离已接；采用runtime-source-v2、data-v2。详reading/state-budget-recovery-v1.md和state-budget-recovery-acceptance-v1.json；完整三seed/RL/多GPU仍设计，正式页未接。
>
> **验证与真实结果**：6与2+4完整训练payload/日志精确；163词元暂停（1完成+3inflight）恢复到1818词元同输出字节。29训练/25生成坏payload拒绝、实际读隔离通过。相同160预算18请求0正确0解析；split32/160输出1377也0/18，非纯预算因果对照。旧校验漏Adam状态/负方差/验证历史已修重跑，原源/记录留存。106成员1169808B包外11命令（10成功1覆盖拒绝）/13同字节、2步payload精确。
>
> **直接下一与保留**：TurboS模型、T1模型、TurboS带读、Lab147四正式页+交互/下载/本地验收，再其余既定混元/家族/多模态/Datawhale/整书范围；HY2原文仍缺。全批5301根前向/27反向/27分散更新，最长6。旧核心42不变/4说明更新，旧1944缓存/65历史源/72Lab145/99Lab146/90正式源/九候选锁保持，正式323+7。0GPU/API/上游权重/依赖安装/新代理/费用/阅读信用，无预览；旧B和旧审阅不扩，持续私有备份，未公开/complete。
>

'''
maintenance=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for name,add in [('HANDOFF.md',note),('research/first-edition-remaining-20261021.md','\n> 2026-10-24续更：Lab147训练/生成恢复/独立评分/读隔离及完整CPU包外验收完成，采用runtime-source-v2；见reading/state-budget-recovery-v1.md。下一TurboS/T1/带读/Lab147四正式页、交互和下载验收；完整学习/RL/多GPU仍设计，其他整书范围保持。正式323+7，Goal active，未公开。\n\n')]:
 p=R/name;b=p.read_bytes();i=b.index(b'\n')+1;data=add.encode();p.write_bytes(b[:i]+data+b[i:]);assert p.read_bytes().replace(data,b'',1)==b
p=R/'research/implementation-log.md';b=p.read_bytes();p.write_bytes(b+(('\n\n## 2026-10-24 Lab147训练生成恢复与完整便携\n'+note).rstrip()+'\n').encode());assert p.read_bytes().startswith(b)
inbox=R/'research/model-source-inbox.json';s=inbox.read_bytes().decode();decoder=json.JSONDecoder();a=s.rfind('{',0,s.index('"family": "混元 Hunyuan"'));old,size=decoder.raw_decode(s[a:]);b=a+size;part=s[a:b];e=part.rfind('{',0,part.index('"name": "TurboS与后续推理线"'));entry,size=decoder.raw_decode(part[e:]);end=e+size;entry=copy.deepcopy(entry)
entry.update(state='TurboS_T1_Lab147_CPU_workflow_done_formal_integration_next',next='将TurboS/T1模型、TurboS带读和Lab147四正式页/交互/下载本地验收；HY2原文及其他既定范围继续。',reading='reading/state-budget-recovery-v1.md',acceptance='state-budget-recovery-acceptance-v1.json',candidates=['state-budget-recovery-v1/'+n for n in ['model-candidate.md','paper-candidate.md','t1-candidate.md']],design='../labs/147-state-budget/training-design.md',Lab147_implemented=True,Lab147_core_implemented=True,training_generation_recovery_implemented=True,RL_GPU_extension_status='complete_design_not_implemented_or_executed',formal_integration=False,model_forward_calls=5301,model_forward_scope='all local v1/v2, isolation and portable root forwards;27 dispersed updates,max6 continuous',execution_summary='state-budget-recovery-v1/execution-summary.json')
nl='\r\n' if '\r\n' in part else '\n'
def fmt(v,indent):
 lines=json.dumps(v,ensure_ascii=False,indent=2).splitlines();return lines[0]+''.join(nl+' '*indent+x for x in lines[1:])
part=part[:e]+fmt(entry,6)+part[end:]
for key,value in [('state','Large_Dense_A13B_formal_done_TurboS_T1_Lab147_done_formal_next_family_incomplete'),('next','TurboS/T1与Lab147正式集成；HY2原文、其余混元/家族/多模态/Datawhale/整书公开保持。'),('last_checked','2026-10-24'),('reading_records',old['reading_records']+['reading/state-budget-recovery-v1.md'])]:
 k=part.rindex('"'+key+'":');v=part.index(':',k)+1
 while part[v].isspace():v+=1
 _,size=decoder.raw_decode(part[v:]);part=part[:v]+fmt(value,4)+part[v+size:]
updated=s[:a]+part+s[b:];new=json.loads(updated);previous=json.loads(s);family=next(x for x in new['families'] if x['family']=='混元 Hunyuan');assert family['entries'][:2]==old['entries'][:2] and family['entries'][3:]==old['entries'][3:];assert [x for x in new['families'] if x['family']!='混元 Hunyuan']==[x for x in previous['families'] if x['family']!='混元 Hunyuan'];assert updated[:a]==s[:a] and updated[a+len(part):]==s[b:];inbox.write_bytes(updated.encode())
put(D/'maintenance-preservation.json',{'passed':True,'HANDOFF_and_remaining_insertions_only':True,'implementation_log_append_only':True,'other_Hunyuan_entries_and_families_preserved':True,'outside_Hunyuan_raw_bytes_preserved':True,'files':[{'before':rec(D/'before'/x),'after':rec(R/x)} for x in maintenance]})
lock=[D/n for n in ['model-candidate.md','paper-candidate.md','t1-candidate.md','docs-check.json','run-audit.json','runtime-source-v2.json','package-manifest.json','portability-check.json','lab-file-index.json','execution-summary.json','preservation-check.json','checkpoint-boundary-before.json','candidate-link-repair.json']]+[rp,mp,ap]
put(D/'final-draft-source-lock.json',[rec(p) for p in lock]);print({'passed':True,'goal':'active','source_lock':len(lock),'local_tensor_files':len(tensors),'current_lab_files':105,'formal_content':323,'next':'four formal pages and local acceptance'})
