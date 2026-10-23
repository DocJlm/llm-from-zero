from pathlib import Path
import json,hashlib,subprocess,copy
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/148-rule-drafts'
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def put(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']
failures={'isolation-v1','random-ready-resume-v1','candidates-v1'}
for p in sorted(D.glob('*.status.json')):
 name=p.name.removesuffix('.status.json');assert read(p)['exit_code']==(1 if name in failures else 0),name
for p in [D/'portability-check.json',D/'preservation-check.json',D/'candidate-check.json',L/'boundaries-v1/results.json',L/'generation-check-v1/results.json',L/'probability-v1/results.json',L/'isolation-v2/results.json',L/'scoring-controls-v1/results.json']:assert read(p)['passed']
for row in read(D/'lab-file-index.json'):assert rec(R/row['path'])['sha256']==row['sha256']
for row in read(D/'candidate-check.json')['files']:assert rec(R/row['path'])['sha256']==row['sha256']
summary=read(D/'run-summary.json');counter=summary['captured_model_counters'];package=read(D/'package-manifest.json');portable=read(D/'portability-check.json');preserved=read(D/'preservation-check.json');assert package['member_count']==114 and package['archive_bytes']==409925
fixed=['model-candidate.md','paper-candidate.md','experiment-design.md','adoption-next.md','run-summary.json','lab-file-index.json','package-manifest.json','portability-check.json'];put(D/'final-draft-source-lock.json',[rec(D/n) for n in fixed])
put(R/'research/manifests/rule-drafts-recovery-v1.json',{'date':'2026-10-24','parent_commit':parent,'original_lab':rec(D/'lab-file-index.json'),'current_runtime':rec(L/'runtime-source-v5.json'),'sources':rec(L/'source-contracts.json'),'current_data':rec(L/'data-v2/MANIFEST.json'),'package':rec(D/'package-manifest.json'),'local_tensors_excluded':rec(D/'local-tensor-index.json'),'source_lock':[rec(D/n) for n in fixed],'upstream_materials_downloaded':0,'new_full_paper_or_Datawhale_credit':0,'scope':'Original complete CPU workflow and full experimental designs; limited diagnostic training, not full learning/GPU or formal page'})
report=f'''# Lab148完整CPU流程：待核草稿也要一起恢复

2026-10-24，父{parent}，Goal active。上一批原创数据/四主层单MTP核心已完成，本批直接接训练、完整检查点、主/单/双候选生成、待核候选恢复、真实读隔离、独立评分与便携包。主线内容仍327篇+7导航；Hy3三正式页是下一批，整书、家族与公开验收尚未完成。

## 实际训练与完整身份

当前data-v2与11个绑定运行模块，runtime-source-v5列全部脚本。核心模型/cache/codec/oracle等39旧文件同字节，README/SOURCES/设计/来源合同四说明已更新且旧件保存。原创395632参数，不导入上游模型代码或权重。Python3.13.7、Torch2.9.1+cpu、NumPy2.3.5，2线程单进程。

连续6步与2+4，batch2题×3模式=6样本，第3/6步各验证前2题6样本。模型、Adam两组及逐参数实际步数、所有RNG、数据游标、恒定计划和验证历史组成完整payload；摘要都为b42238f2ac802420271105c7caf24faef1769c8f47c34274589752ec8708a8f3，两段日志拼接同连续日志。验证主CE从5.202039082845052到5.004604657491048，MTP从5.484195709228516到5.352985382080078；每次111个主目标/111个辅助目标。它们不是学习成功证据。

26个训练坏状态拒绝：源/数据/版本/计划/游标/世界数、缺Adam状态/步账、负方差/非有限/错形状、参数顺序/学习率、RNG和验证历史。重算摘要不绕过语义检查；摘要仍只是完整性检查，不是安全认证。

## 完整生成和三种暂停

目标先抽锚词元，同一个MTP递推候选；目标批量核验首次拒绝/接受EOS/全部接受bonus/预算。目标缓存回退后追加更正，MTP用已提交词元和真实主表示刷新，递推草稿分支丢弃。只屏蔽PAD，不以语法或标准答案补正生成。此透明参考有额外开销，不称生产加速实现。

同一6步检查点对同一个测试世界六类题、每题三模式，三条greedy路径统一256上限。各18请求、3825输出词元，ID序列/完成状态/停止原因逐条相同，完整KV重放通过。单候选提出1907/接受6，双候选提出3763/接受6。三组格式、答案和联合正确全部0/18，证书0/12；错误、缺失和未完成请求均保留分母。短模型没有学会协议，不能对泛化或MTP质量作推断。

随机温度0.9、1题三模式、8词元上限，连续共24词元。第一份候选待核时、提交4词元的ready阶段、提交8词元且1请求完成+1请求待核时分别恢复；最终完整payload都是74623849b0220d88615e584b90564cd50c417e1973a54e5af05fde0058778a8c，samples逐字节相同。保存每请求RNG、提案前RNG、候选概率、候选KV/隐藏状态及已提交缓存；验证重放后继续原始保存张量。逆序调度三请求，逐请求完整状态仍相同。

27个生成坏状态拒绝包含重新计算摘要后修改主KV、MTP KV、提案KV/概率/隐藏状态，以及RNG/请求/计数/阶段错配。32个精确分数条件树与86项实际接受/残差函数核对覆盖单/双候选、不同分布、零概率、p=q、EOS与1–4预算；精确数学枚举与实际神经恢复分开记录。

## 评分与读隔离

评分独立重新解析原始ID，再由oracle重算公开DSL，与冻结answers逐题对照，不相信样本的缓存解析结果，也不重新生成。4组合成控制核全正确、错答案、错证书、非法/缺失/未完成输出，3种重复ID/未知ID/改元数据拒绝。合成正确答案明确不计入模型成果。

真实子进程先探测训练禁读3文件、生成禁读4文件，确认7次主动拒绝，再执行实际1步训练及完整3请求生成；执行期禁读访问0。Python审计hook只证明这些路径，不是操作系统隔离。isolation-v1两个子进程实际完成，但检查器重复独占写results.json导致失败；保存旧脚本，v2改各子结果文件并重跑成功，运行模块无修改。

另一次ready恢复被提前启动，暂停生产者尚未退出，实际报checkpoint不存在。等待生产者exit0后用新目录resume-v2成功；不把工具观察超时误当任务退出。候选设计从Lab复制后3条相对链接失效，首次检查失败原件保留，重定位后13链接与7严格KaTeX公式通过。两候选各8节6题，完整设计8节。

## 便携与执行计数

当前完整包114成员409925字节，排除旧数据/核心结果和isolation-v1、全部二进制检查点、依赖/上游快照。仓库外新目录15命令：14成功、1预期覆盖拒绝；重建数据、协议/评分/估算、2+4训练、随机连续/待核暂停/恢复和评分。19份数据/结果逐字节相同，5份训练/生成payload完全一致；不混同容器SHA。

包括初次失败检查器已经完成的子进程和包外运行，捕获主调用11822、MTP调用9893、组合调用28，尝试/完成数一致。组合包含主/MTP，不能相加当成独立前向。20次backward和20次优化更新分散于多次重复诊断，最长单轨迹6步。另有一次先前工具直接执行的3请求缓存重放exit0，只留终端结果；3主+3MTP是按实际路径推导，未冒称捕获计数，单独列manual-and-failed-runs.json。

参考组件计时保留，三组长生成并行运行，不能据耗时比宣称独占硬件加速；加载/恢复验证/序列化等边界见代码和timings。完整三seed1000步、lambda消融、证书上下文控制与1–8GPU仍为完整设计，没有租卡、运行GPU或制作训练曲线。

## 保持范围与直接下一

2272旧缓存、65历史Mamba源、Lab145/146/147的72/99/105文件、136正式源、十四旧候选锁及14旧本地张量SHA不变。当前Lab共{len(read(D/'lab-file-index.json'))}个可提交文件，新{preserved['new_local_tensors']}个本地张量受gitignore排除，包外5张量另列；新网络缓存0。未新增论文/Datawhale阅读信用、依赖、GPU、上游权重、生成API、代理或费用；无browser/preview。

直接按adoption-next.md接Hy3模型、带读、Lab148三正式页、交互/下载与本地页面验收。HY2缺口、Hy4、混元多模态、其他家族、Datawhale逐篇通读、整书验收与最终公开范围全部保持。旧B音频与1503–1514审阅不扩用；持续私有备份，不公开半成品，不标complete。
'''
p=R/'research/reading/rule-drafts-recovery-v1.md';assert not p.exists();p.write_text(report,encoding='utf8',newline='\n')
put(R/'research/rule-drafts-recovery-acceptance-v1.json',{'date':'2026-10-24','parent_commit':parent,'passed_bounded_CPU_workflow_acceptance':True,'goal':'active','formal_content':327,'navigation':7,'formal_integration':False,'Lab148_CPU_workflow_complete':True,'full_learning_executed':False,'parameters':395632,'training_updates_longest_trajectory':6,'training_payload_recovery_exact':True,'generation_pending_and_ready_payload_recovery_exact':True,'greedy_requests_each':18,'greedy_tokens_each':3825,'greedy_output_exact':True,'greedy_correct_each':0,'greedy_parseable_each':0,'training_rejections':26,'generation_rejections':27,'exact_probability_cases':32,'primitive_checks':86,'actual_read_isolation':True,'whole_batch_counts':rec(D/'run-summary.json'),'strict_formulas':7,'old_cache_unchanged':2272,'new_cache_files':0,'new_lab_files':len(read(D/'lab-file-index.json')),'new_paper_credit':0,'new_Datawhale_credit':0,'dependency_installs':0,'upstream_weights_downloaded':0,'GPU_executed':False,'generation_API_calls':0,'new_agents':0,'fees':0,'browser_preview_started':False,'whole_book_complete':False,'family_complete':False,'public_release':False,'archive':rec(D/'lab148-rule-drafts-v1.zip'),'portable':rec(D/'portability-check.json'),'evidence':[rec(L/x) for x in ['boundaries-v1/results.json','generation-check-v1/results.json','probability-v1/results.json','isolation-v2/results.json','scoring-controls-v1/results.json']],'next':'Hy3 model/paper/Lab148 formal pages with interactive components and local acceptance'})
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes(),name
note=f'''
> **最新续作定位（Lab148完整CPU流程已成）**：2026-10-24，Goal active，父{parent[:8]}。训练/完整检查点、目标与单/双候选生成、待核恢复、评分/真实读隔离已接，采用data-v2/runtime-source-v5。详reading/rule-drafts-recovery-v1.md及rule-drafts-recovery-acceptance-v1.json；完整学习/多GPU仍设计，Hy3三正式页未接，正式327+7。
>
> **真实验收**：6与2+4完整训练payload/日志精确；随机0词元待核、4词元ready、8词元1完成+1待核恢复到24词元同完整状态/输出。三条greedy各18请求/3825词元同输出，正确0/解析0；26训练/27生成坏状态拒绝、32精确概率/86函数检查。114成员409925B完整包外15命令（14成功1覆盖拒绝）、19同字节/5payload精确。
>
> **直接下一与保持**：按rule-drafts-recovery-v1/adoption-next.md接Hy3模型/带读/Lab148三正式页及交互、下载和本地验收，再其余既定范围。全批20分散更新，最长6；21,715捕获主+MTP调用，另3+3手工重放仅推导计数。旧39核心不变/4说明有前件；2272缓存/65历史/72Lab145/99Lab146/105Lab147/136正式源/十四旧候选锁/14旧张量保持。无GPU/API/权重/依赖/新代理/费用/阅读信用/browser/preview；旧B/旧审阅不扩，持续私有push，未公开/complete。
>

'''
for name,addition in [('HANDOFF.md',note),('research/first-edition-remaining-20261021.md','\n> 2026-10-24续更：Lab148完整CPU流程与包外已成，6与2+4/待核恢复精确，三路径18请求均0正确。下一Hy3模型/带读/Lab148三正式页、交互下载/本地验收；完整学习/多GPU仍设计，正式327+7，其他家族/阅读/整书验收公开保持。见rule-drafts-recovery-v1/adoption-next.md，Goal active。\n\n')]:
 p=R/name;b=p.read_bytes();i=b.index(b'\n')+1;a=addition.encode();p.write_bytes(b[:i]+a+b[i:]);assert p.read_bytes().replace(a,b'',1)==b
p=R/'research/implementation-log.md';b=p.read_bytes();p.write_bytes(b+('\n\n## 2026-10-24 Lab148完整CPU流程\n'+note).rstrip().encode()+b'\n');assert p.read_bytes().startswith(b)
inbox=R/'research/model-source-inbox.json';s=inbox.read_bytes().decode();decoder=json.JSONDecoder();start=s.rfind('{',0,s.index('"family": "混元 Hunyuan"'));old,n=decoder.raw_decode(s[start:]);end=start+n;part=s[start:end];a=part.rfind('{',0,part.index('"name": "Hy3与Hy4"'));entry,z=decoder.raw_decode(part[a:]);b=a+z;entry=copy.deepcopy(entry)
entry.update(state='Hy3_original_Lab148_CPU_workflow_done_formal_integration_next_Hy4_partial',next='按rule-drafts-recovery-v1/adoption-next.md接Hy3模型/带读/Lab148三正式页与本地验收；Hy4完整材料另续。',reading='reading/rule-drafts-recovery-v1.md',acceptance='rule-drafts-recovery-acceptance-v1.json',candidates=['rule-drafts-recovery-v1/model-candidate.md','rule-drafts-recovery-v1/paper-candidate.md'],design='rule-drafts-recovery-v1/experiment-design.md',formal_integration=False,Lab148_implemented=True,Lab148_core_implemented=True,Lab148_complete=True,Lab148_completion_scope='CPU workflow and complete experiment design; formal page pending, full learning and GPU not executed',lab_path='labs/148-rule-drafts',lab_data='data-v2',model_parameters=395632,model_forward_calls=None,model_forward_count_scope='Captured main/draft/combined separately; 3+3 manual replay calls derived separately, combined includes children',model_call_counters=counter,autograd_calls_this_batch=0,backward_calls_this_batch=20,optimizer_updates=20,optimizer_update_scope='Sum of separate diagnostics, longest trajectory6',full_learning_executed=False,native_upstream_model_or_service_run=False,GPU_executed=False)
nl='\r\n' if '\r\n' in part else '\n'
def fmt(v,indent):
 lines=json.dumps(v,ensure_ascii=False,indent=2).splitlines();return lines[0]+''.join(nl+' '*indent+x for x in lines[1:])
part=part[:a]+fmt(entry,6)+part[b:]
for key,value in [('state','Large_Dense_A13B_TurboS_T1_formal_Hy3_Lab148_CPU_workflow_done_family_incomplete'),('next','Hy3模型/带读/Lab148三正式页；HY2原文、Hy4及相关多模态、其他家族、Datawhale与整书验收公开保持。'),('last_checked','2026-10-24'),('reading_records',old['reading_records']+['reading/rule-drafts-recovery-v1.md'])]:
 k=part.rindex('"'+key+'":');vstart=part.index(':',k)+1
 while part[vstart].isspace():vstart+=1
 _,vend=decoder.raw_decode(part[vstart:]);part=part[:vstart]+fmt(value,4)+part[vstart+vend:]
updated=s[:start]+part+s[end:];new=json.loads(updated);prev=json.loads(s);family=next(x for x in new['families'] if x['family']=='混元 Hunyuan');assert family['entries'][:3]==old['entries'][:3] and family['entries'][4:]==old['entries'][4:];assert [x for x in new['families'] if x['family']!='混元 Hunyuan']==[x for x in prev['families'] if x['family']!='混元 Hunyuan'];assert updated[:start]==s[:start] and updated[start+len(part):]==s[end:];inbox.write_bytes(updated.encode())
put(D/'maintenance-preservation.json',{'passed':True,'first_LF_insertions_only':True,'log_append_only':True,'other_families_and_entries_unchanged':True,'outside_Hunyuan_raw_bytes_unchanged':True,'files':[{'before':rec(D/'before'/p),'after':rec(R/p)} for p in maintenance]})
print({'passed':True,'lab_files':len(read(D/'lab-file-index.json')),'captured_model_counters':counter,'optimizer_updates_total':20,'longest_trajectory':6,'formal':327,'goal':'active','next':'Hy3 formal model/paper/Lab148 pages'})
