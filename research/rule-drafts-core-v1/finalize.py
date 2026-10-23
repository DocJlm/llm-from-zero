from pathlib import Path
import json,hashlib,subprocess,copy
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/148-rule-drafts'
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def put(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']
for n in ['data-v1','data-check-v1','protocol-v1','model-v1','model-v2','padding-probe-v2','model-v3','targets-v3','estimates-v3','package-v3','data-v2','data-check-v2','protocol-v2','model-v4','candidates-v3','package-v4','preservation-v1']:assert read(D/(n+'.status.json'))['exit_code']==0,n
assert read(D/'candidates-v2.status.json')['exit_code']==1
for p in [L/'data-check-v2/results.json',L/'protocol-v2/results.json',L/'model-v4/results.json',L/'targets-v3/results.json',D/'portability-check-v4.json',D/'preservation-check.json',D/'candidate-check-v2.json']:assert read(p)['passed']
for row in read(D/'lab-file-index.json'):assert rec(R/row['path'])['sha256']==row['sha256']
for row in read(D/'candidate-check-v2.json')['files']:assert rec(R/row['path'])['sha256']==row['sha256']
model_runs=[(f'local-model-v{v}',read(L/f'model-v{v}/results.json')) for v in [1,2,3,4]]
runs=model_runs+[('local-targets-v3',read(L/'targets-v3/results.json')),('padding-probe-v2',read(D/'padding-probe-v2.json'))]
for v in [3,4]:
 for name,row in read(D/f'portability-check-v{v}.json')['neural_counts'].items():runs.append((f'portable-v{v}-{name}',row))
counter={};autograd=backward=finite=0
for label,row in runs:
 c=row.get('model_call_counters',row.get('model_counters'))
 for key,n in c.items():counter[key]=counter.get(key,0)+n
 autograd+=row.get('autograd_calls',0);backward+=row.get('backward_calls',0);finite+=row.get('finite_difference_objective_evaluations',0);assert row.get('optimizer_updates',0)==0
assert autograd==30 and backward==6 and finite==168,(autograd,backward,finite)
summary={'passed':True,'current_core':'v4','current_data':'data-v2','current_model_check':'model-v4','current_target_check':'targets-v3','current_model_checks':284,'current_target_checks':18,'all_actual_runs':[{'name':name,'counters':row.get('model_call_counters',row.get('model_counters')),'autograd_calls':row.get('autograd_calls',0),'backward_calls':row.get('backward_calls',0),'finite_objective_evaluations':row.get('finite_difference_objective_evaluations',0)} for name,row in runs],'all_actual_neural_counters':counter,'all_actual_autograd_calls':autograd,'all_actual_backward_calls':backward,'all_actual_finite_difference_objective_evaluations':finite,'optimizer_updates':0,'performance_or_learning_quality_results':None,'no_full_Lab148_complete_claim':True}
put(D/'core-summary.json',summary)
fixed=['model-candidate.md','paper-candidate.md','experiment-design.md','adoption-next.md','core-summary.json','lab-file-index.json','package-manifest-v4.json','portability-check-v4.json'];put(D/'final-draft-source-lock.json',[rec(D/n) for n in fixed])
package=read(D/'package-manifest-v4.json');assert package['member_count']==30 and package['archive_bytes']==309360
put(R/'research/manifests/rule-drafts-core-v1.json',{'date':'2026-10-24','parent_commit':parent,'original_lab':rec(D/'lab-file-index.json'),'current_runtime':rec(L/'runtime-source-v4.json'),'sources':rec(L/'source-contracts.json'),'current_data':rec(L/'data-v2/MANIFEST.json'),'package':rec(D/'package-manifest-v4.json'),'source_snapshots':[rec(D/f'source-v{v}/mapping.json') for v in [1,2,3]],'upstream_materials_downloaded':0,'new_full_paper_or_Datawhale_credit':0,'source_lock':[rec(D/n) for n in fixed],'scope':'Original core implementation, not full training/speculative recovery/scoring'})
report=f'''# Lab148原创核心：规则修改、监督位置和MTP缓存

2026-10-24，父{parent}，Goal active。上一批Hy3采用边界与私有推送为实质进展，本批直接落实labs/148-rule-drafts。当前core-v4/data-v2，model-v4与targets-v3，正式仍327内容+7导航；完整训练、推测采样/检查点恢复、独立评分及正式页仍未完成。

## 已实现的内容

512规则世界，6至8条SET/REVOKE事件，四个命名键中随机一个从未定义，更正/撤销位置及干扰事件变化；同名D0/D1在题面中同时存在，不作为模型reset。六任务3072题×三模式9216目标，320/64/64/64世界划分，训练5760/验证1152；规范整个事件流和问题无跨划分重复，局部数字/短语可复用。生成器维护前向栈，独立oracle重新解析DSL后从撤销集合反向查找；3072答案和证书逐题一致。

字节1–256与结构257–265隔离，0PAD；direct空证书、brief引用所需有效SET、audit列完整有效规则ID及撤销核对。最长prompt218/target50/total263，保留context1024/maxnew256，没有截断。协议核3559独特目标的121422个前缀、22坏协议拒绝、6手算、7坏世界/5坏查询拒绝；不完整字节载荷在结构边界前保持pending，未声称每个无效前缀都立即判死。

原创四主层H64/Q4/KV2/d24（Q宽96）、首层Dense192、三层8Top2+共享1/expert32，固定偏置只选TopK、sigmoid选中归一化×2.826；QKnorm→RoPE、theta11158840。单MTP取[下一嵌入,归一化后主h]、128→64、辅助GQA/MoE/末norm、共享主输出；输入/主输出彼此不绑定。实数参数主312832、MTP新增82800、总395632，32冻结bias元素另列；矩阵公式独立静态复核与27个KV场景/1–8卡DDP设计，没有硬件内存/速度测量。

缓存保存输入ID/valid/docs/positions/KV，绑定请求/配置/权重/源码；扩展与crop返回独立存储，旧权重或坏缓存拒绝。完整生成还需候选、已提交长度和每请求RNG，当前缓存合同不能替代完整生成检查点。按行样本平均主/辅助有效损失；正常collate每行一道题的一种模式。辅助零域明确贡献0并报告，主零域拒绝，不用占位样本或跨文档词元。

## 实际验证与两处修复

最新284模型断言含FP32/FP64独立逐头/逐专家完整参考及有效参数梯度、14坐标28目标求值有限差分、默认长样本一次backward、主/MTP因果/同批/文档隔离、主逐词元与分块、两类缓存分支/crop、11坏缓存或旧权重拒绝、单层两次草稿递推。后一项只是神经块调用，不是完整投机采样。18目标断言含五张独立位置表、lambda0及辅助到共享权重/主层梯度、EOS与中间padding。

第一处复核发现MTP过滤无效相邻对后，消费位置会有缺口。v2的主注意力middle-padding检查通过，未覆盖完整MTP位置；专门probe复现Position identity异常。core-v3保留真实消费位置并要求同文档严格递增，补充独立标量参考与分块MTP检查，v3/v4通过。旧model-v1/v2结果与对应原源映射保留，未覆盖旧代码来伪称早期也已验证。

第二处复核发现v1的512缺失题输入写MISSING，任务名本身即可猜NA。data-v2统一为CURRENT查询，类别只作元数据，训练输入不含MISSING。世界/答案/系数不改，输入和manifest更新，独立重算及模型长样本检查重跑；旧data-v1和core-v3包保留。两个问题都在任何训练更新/质量发布前修复，没有把通过机械检查当作数据无捷径证明。

跨本批所有真实运行（含早期版本、复现、两次包外重跑），累计30次autograd、6次backward、168次有限差分目标求值，0优化更新。主/MTP/组合调用计数为{counter}，组合调用包含子调用，不能再相加伪造独立样本数。具体每run见core-summary.json。Python3.13.7、Torch2.9.1+cpu、2线程；没有GPU、推理API、上游模型权重或新依赖，没有学习质量/加速结论。

## 可移植核心和保持范围

当前ZIP30成员309360字节，排除旧data-v1/旧模型结果/runtime-v3记录；原源和数据保留在仓库研究路径。仓库外新目录7条命令：重建数据、独立数据核查、协议、模型、目标、静态估算成功；再次写同一数据目录按预期拒绝且字节保持。12份数据/结果与仓库逐字节相同。旧包也完成对应包外检查，其范围和缺陷单独保留，当前交付指定core-v4。

两候选仍各8节6题、设计8节，补入实际核心与待完边界；7展示公式严格KaTeX、14本地链接通过。一次候选复查误用exclusive旧输出名而EEXIST，改新版本输出后通过；旧日志保留。几次查找旧辅助/许可文件的猜测路径失败，随后rg定位正确LICENSE.md与研究package.py，无删除/覆盖旧成果。

2272旧缓存、65历史Mamba源、Lab145/146/147的72/99/105文件、14本地张量、十三旧候选锁及136最新正式源SHA不变；新增Lab当前及历史{len(read(D/'lab-file-index.json'))}文件，新cache0，不给论文或Datawhale阅读信用。无新代理、云费用、browser/preview；旧B音频与旧1503–1514审阅授权不扩用。

直接下一依adoption-next.md接train/validation/完整payload检查点，有限6与2+4，目标/单双候选生成、随机条件树与未验证候选暂停恢复、真实读隔离、独立评分及完整包外，再Hy3三正式页。完整三seed与GPU仍设计，不默认租用。HY2缺口、Hy4/混元多模态、其他家族/Datawhale/整书验收和公开保持；持续私有备份，Goal active，未公开或complete。
'''
p=R/'research/reading/rule-drafts-core-v1.md';assert not p.exists();p.write_text(report,encoding='utf8',newline='\n')
put(R/'research/rule-drafts-core-acceptance-v1.json',{'date':'2026-10-24','parent_commit':parent,'passed_bounded_core_acceptance':True,'goal':'active','formal_content':327,'navigation':7,'formal_integration':False,'Lab148_core_implemented':True,'Lab148_complete':False,'worlds':512,'questions':3072,'mode_targets':9216,'train_samples':5760,'validation_samples':1152,'current_data':'data-v2','current_model_check':'model-v4','current_targets_check':'targets-v3','parameters':395632,'main_parameters':312832,'mtp_added_parameters':82800,'model_assertions':284,'target_assertions':18,'protocol_prefixes':121422,'whole_batch_counts':rec(D/'core-summary.json'),'optimizer_updates':0,'full_training_or_speculative_recovery_run':False,'strict_formulas':7,'old_cache_unchanged':2272,'new_cache_files':0,'new_lab_files':len(read(D/'lab-file-index.json')),'new_paper_credit':0,'new_Datawhale_credit':0,'dependency_installs':0,'upstream_weights_downloaded':0,'GPU_executed':False,'generation_API_calls':0,'new_agents':0,'fees':0,'browser_preview_started':False,'whole_book_complete':False,'family_complete':False,'public_release':False,'archive':rec(D/'lab148-rule-drafts-core-v4.zip'),'portable':rec(D/'portability-check-v4.json'),'evidence':[rec(L/x) for x in ['data-check-v2/results.json','protocol-v2/results.json','model-v4/results.json','targets-v3/results.json','estimates-v3/estimates.json']],'next':'Lab148 full training/generation/recovery/scoring and formal integration'})
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes(),name
note='''
> **最新续作定位（Lab148原创核心已成）**：2026-10-24，Goal active，父e2452ac2。labs/148-rule-drafts当前data-v2/model-v4/targets-v3；512世界/3072题/9216模式目标独立核算，四主层单MTP总395632参数。详reading/rule-drafts-core-v1.md及rule-drafts-core-acceptance-v1.json；完整训练/推测恢复/评分与正式页未接，正式327+7。
>
> **检查与修复**：284模型/18目标、14坐标有限差分、121422协议前缀；MTP中间padding位置缺口已修，data-v2去掉缺失题输入MISSING捷径。旧源/结果/包保留；全批30求导/6backward/168有限差分目标、0更新，非学习质量。当前30成员309360B核心包仓库外7命令（6成功1预期覆盖拒绝）/12结果同字节。
>
> **直接下一与保留**：按rule-drafts-core-v1/adoption-next.md接训练6与2+4/完整payload、目标与单双候选采样/未验证候选恢复、读隔离/独立评分/完整包外，再Hy3三正式页。2272缓存/65历史源/72Lab145/99Lab146/105Lab147/136正式源/十三旧候选锁/14本地张量不变；新Lab43文件/八候选锁，无上游权重/依赖/GPU/API/代理/费用/browser/preview；旧B/旧审阅不扩，其他家族/多模态/Datawhale/整书验收公开继续，私有备份，未complete。
>

'''
for name,addition in [('HANDOFF.md',note),('research/first-edition-remaining-20261021.md','\n> 2026-10-24续更：Lab148原创核心data-v2/model-v4已成，395632参数、284模型/18目标检查；MTP位置缺口与缺失任务名泄漏已修。下一训练/推测恢复/读隔离/评分/完整包外和Hy3正式集成；正式327+7，全部家族/阅读/整书验收公开保持。见rule-drafts-core-v1/adoption-next.md，Goal active。\n\n')]:
 p=R/name;b=p.read_bytes();i=b.index(b'\n')+1;a=addition.encode();p.write_bytes(b[:i]+a+b[i:]);assert p.read_bytes().replace(a,b'',1)==b
p=R/'research/implementation-log.md';b=p.read_bytes();p.write_bytes(b+('\n\n## 2026-10-24 Lab148原创核心\n'+note).rstrip().encode()+b'\n');assert p.read_bytes().startswith(b)
inbox=R/'research/model-source-inbox.json';s=inbox.read_bytes().decode();decoder=json.JSONDecoder();start=s.rfind('{',0,s.index('"family": "混元 Hunyuan"'));old,n=decoder.raw_decode(s[start:]);end=start+n;part=s[start:end];a=part.rfind('{',0,part.index('"name": "Hy3与Hy4"'));entry,z=decoder.raw_decode(part[a:]);b=a+z;entry=copy.deepcopy(entry)
entry.update(state='Hy3_original_Lab148_core_done_training_speculative_recovery_scoring_next_Hy4_partial',next='按rule-drafts-core-v1/adoption-next.md接Lab148完整训练/推测恢复/评分，再Hy3正式集成；Hy4完整材料另续。',reading='reading/rule-drafts-core-v1.md',acceptance='rule-drafts-core-acceptance-v1.json',candidates=['rule-drafts-core-v1/model-candidate.md','rule-drafts-core-v1/paper-candidate.md'],design='rule-drafts-core-v1/experiment-design.md',formal_integration=False,Lab148_implemented=False,Lab148_core_implemented=True,Lab148_complete=False,lab_path='labs/148-rule-drafts',lab_data='data-v2',model_parameters=395632,model_forward_calls=None,model_forward_count_scope='All actual main/draft/combined counters stored separately; combined includes children',model_call_counters=counter,core_model_assertions=284,core_target_assertions=18,autograd_calls_this_batch=autograd,backward_calls_this_batch=backward,optimizer_updates=0,native_upstream_model_or_service_run=False,GPU_executed=False)
nl='\r\n' if '\r\n' in part else '\n'
def fmt(v,indent):
 lines=json.dumps(v,ensure_ascii=False,indent=2).splitlines();return lines[0]+''.join(nl+' '*indent+x for x in lines[1:])
part=part[:a]+fmt(entry,6)+part[b:]
for key,value in [('state','Large_Dense_A13B_TurboS_T1_formal_Hy3_Lab148_core_done_family_incomplete'),('next','Lab148完整训练/推测恢复/评分与Hy3正式集成；HY2原文、Hy4及相关多模态、其他家族、Datawhale与整书验收公开保持。'),('last_checked','2026-10-24'),('reading_records',old['reading_records']+['reading/rule-drafts-core-v1.md'])]:
 k=part.rindex('"'+key+'":');vstart=part.index(':',k)+1
 while part[vstart].isspace():vstart+=1
 _,vend=decoder.raw_decode(part[vstart:]);part=part[:vstart]+fmt(value,4)+part[vstart+vend:]
updated=s[:start]+part+s[end:];new=json.loads(updated);prev=json.loads(s);family=next(x for x in new['families'] if x['family']=='混元 Hunyuan')
assert family['entries'][:3]==old['entries'][:3] and family['entries'][4:]==old['entries'][4:]
assert [x for x in new['families'] if x['family']!='混元 Hunyuan']==[x for x in prev['families'] if x['family']!='混元 Hunyuan'];assert updated[:start]==s[:start] and updated[start+len(part):]==s[end:];inbox.write_bytes(updated.encode())
put(D/'maintenance-preservation.json',{'passed':True,'first_LF_insertions_only':True,'log_append_only':True,'other_families_and_entries_unchanged':True,'outside_Hunyuan_raw_bytes_unchanged':True,'files':[{'before':rec(D/'before'/p),'after':rec(R/p)} for p in maintenance]})
print({'passed':True,'new_lab_files':len(read(D/'lab-file-index.json')),'all_autograd':autograd,'all_backward':backward,'all_finite_objectives':finite,'neural_counters':counter,'source_lock':8,'formal':327,'goal':'active','next':'Lab148 full workflow'})
