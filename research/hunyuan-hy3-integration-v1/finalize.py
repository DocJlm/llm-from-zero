from pathlib import Path
import json,hashlib,subprocess,copy
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def put(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']
for n in ['acquire-v1','acquire-v2','contracts-v2','candidates-v1','reading-v1','preservation-v1']:assert read(D/(n+'.status.json'))['exit_code']==0,n
assert read(D/'contracts-v1.status.json')['exit_code']==1
checks={n:read(D/(n+'.json')) for n in ['contracts-v2','candidate-check-v1','preservation-check','guide-version-mapping','adopted-boundaries']}
for c in checks.values():assert c['passed']
assert checks['contracts-v2']['check_count']==62 and checks['contracts-v2']['autograd_calls']==24
for row in checks['candidate-check-v1']['files']:assert rec(R/row['path'])['sha256']==row['sha256']
fixed=['model-candidate.md','paper-candidate.md','experiment-design.md','adoption-next.md','contracts-v2.json','reading-totals.json','guide-version-mapping.json','adopted-boundaries.json'];put(D/'final-draft-source-lock.json',[rec(D/n) for n in fixed])
cache=read(D/'cache-file-index.json');acq=read(D/'acquisition-v1.json');sources=acq['sources']+read(D/'acquisition-v2.json')+read(D/'acquisition-base.json')
for row in sources:
 if row.get('status')==200:assert rec(R/row['path'])['sha256']==row['sha256'],row
failed=[s for s in sources if s.get('error')];assert len(failed)==1 and failed[0]['path'].endswith('workers/actor/megatron_actor.py')
put(R/'research/manifests/hunyuan-hy3-integration-v1.json',{'date':'2026-10-24','parent_commit':parent,'repository_identities':acq['identities'],'source_records':sources,'successful_sources':len(sources)-len(failed),'failed_legacy_path_preserved':failed,'cache_index':rec(D/'cache-file-index.json'),'reading_ledger':rec(R/'research/reading/hunyuan-hy3-integration-files-v1.jsonl'),'source_lock':[rec(D/n) for n in fixed],'upstream_weights_downloaded':False,'dependencies_installed':False,'scope':'Adopted integration/loss source, actual reading range and explicit CPU function adapters; no full framework run'})
report=f'''# Hy3训练与服务采用边界：直接进入Lab148实现

2026-10-24，父{parent}，Goal active。上一轮完成采用骨干/分词合同及私有推送，本轮为实质进展。补齐当前候选需要的训练指南/补丁、RL批量与损失单位、工具消息往返采用路径；更新两候选和完整Lab148设计。正式仍327内容+7导航，Lab148尚无实现或训练结果，docs/labs不变。

## 实际阅读

24条逐文件范围见hunyuan-hy3-integration-files-v1.jsonl。新增完整通读preview训练中文/英文、正式微调英文、RL英文四指南；中文正式微调/RL已经在前批读过。中英与preview/formal差异映射保留，不给重复论文或Datawhale阅读信用。两大训练补丁、LLaMA-Factory入口、固定RL脚本和小型tool ID工具全文；verl模型/执行器、损失、vLLM消息预处理及拒绝采样按采用函数/范围读。转换工具只读开头155/110行，未采用其完整转换/磁盘I/O流程，也没有把剩余框架全部列作前置任务。

verl固定220e9039902c6db56860e2afd659803dc34ec005，vLLM继承1a1540480dd202a14067cac3eb5c2449f6fd38ef，Hy3继承b20268970234437e73665fdce202e574eda598f5。{len(sources)}条取得记录中24成功，旧megatron_actor.py路径404保留；随后按固定tree定位engine_workers/BaseEngine/Megatron引擎。新缓存24文件全为原始源码/树，未下载权重、数据集或依赖。Context7返回通用main文档仅用于定位，关键口径用固定源码核实。

## 改变解释的证据

固定RL示例配置128提示、每题16采样、mini128；ray trainer创建UID后重复提示，并在_update_actor将mini乘n，得到2048轨迹mini。actor默认epoch1；worker按DP切分mini，BaseEngine每mini一次optimizer_step。故示例计划每轮一次actor更新，不能把128直接理解为128回答或将microbatch数当更新数。这是静态路径+纯函数检查，不是128H20运行。PP/CP/EP也不能不分进程组简单相乘。

例子std归一化关闭，但实际loss_agg_mode为seq-mean-token-mean；固定DrGRPO文档要求另一种固定常数归一化等设置。关闭一个std开关不等于整个DrGRPO目标。组优势函数使用样本std，singleton采用mean0/std1；空有效序列的聚合分母会非有限，需要调用者明确拒绝。IcePop双界0.5_4.0置零区间外值，单上界4执行clamp；权重detach。本轮没有核指标函数正确性。

vLLM消息预处理将合法对象JSON字符串解析为对象，坏JSON/非对象回退空对象并告警，坏call条目/type拒绝，空tool_calls移除。所读同步/异步路径按输入顺序累积conversation，tool_call_id复制但未重排；Hy3两模板不序列化响应ID。实际同输入实验交换ID而不交换内容，渲染文本SHA不变；交换顺序则保留输入顺序。这只覆盖选定预处理+真实tokenizer，不是HTTP服务、全部客户端或关联安全性审计。

两训练补丁机制不同：LLaMA-Factory手工融合专家、重命名及补载buffer；ms-swift依赖所称5.8.1转换机制。前者小模板仍预览标记，后者只将EOS动态化但BOS/user/assistant仍预览拼写。未运行完整第三方框架，不宣称其所有版本都失败；补丁注释7GB内存也不能取代包含pending/fused/model/optimizer的峰值测量。原指南默认慢思考、路径train与finetune、宽泛bias警告等差异保留。

采用的vLLM随机拒绝函数与kernel显示标准路径p/q接受、首拒停止、全接受加bonus；draft_probs缺省对应确定性onehot草稿，不能当任意未知q。恢复kernel取正部差；GPU、FLy/synthetic分支和完整调度KV生命周期没有执行或全审，本书不以此宣称服务加速/分布质量。

## 有限CPU检查

contracts-v2：62项、24次autograd求导，0神经模型加载/前向、0优化更新。抽取8个固定纯函数，去注册decorator/延后annotation，原计算体不改；配置/异常容器为本批适配，IS metrics回调为空，DP仅单CPU进程分片平均。实际已有Torch2.9.1+cpu、Transformers4.57.3、tokenizers0.22.1，无安装。

检查包含交错组优势/单例、四种loss聚合×DP1/2/4及独立梯度、零分母反例、IcePop与TIS边界/错误阈值、正负优势非对称与dualclip、工具规范化/拒绝/空调用及两个真实模板的ID/顺序对照。不是完整PPO、Megatron或vLLM运行，没有新的学习质量或性能结果。

v1检查脚本缺一个字典闭括号，在任何导入/CPU运行前SyntaxError；原脚本保存check-contracts.failed-v1.py，日志/status保留，v2修复后通过。另一次PowerShell内嵌Python引号解析失败、未写文件，改为prepare-checks.py；宽输出有截断处按采用范围补读，没有把grep命中或下载算通读。

## 设计与接续

候选补入batch单位、实际归一化、IcePop和工具规范化；设计明确题数/模式样本/microbatch/参数更新不同字段，不等长目标梯度对照、坏参数显式状态与ID关联。两候选各8节6题、设计8节，7公式严格KaTeX、12本地链接通过。

2248旧缓存、65历史Mamba源、Lab145/146/147的72/99/105文件、14本地张量、十二旧候选锁及136最新正式源不变，新八文件候选锁。无GPU/上游权重/依赖/生成API/新代理/费用/browser/preview。旧B音频与旧1503–1514审阅授权不扩用。

当前采用证据足以支撑这些候选和原创设计，直接下一落实Lab148的512世界/独立解释器/字节协议、四主层单MTP及恢复/独立评分/包外验收，再正式集成。未审的GPU内核、完整框架和未采用转换流程不扩大成前置产品审计；正文若增加新结论，再核对应证据。HY2缺口、Hy4、混元多模态、其余家族/Datawhale/整书验收和公开范围保持。持续私有备份，Goal active，未公开或complete。
'''
p=R/'research/reading/hunyuan-hy3-integration-v1.md';assert not p.exists();p.write_text(report,encoding='utf8',newline='\n')
put(R/'research/hunyuan-hy3-integration-acceptance-v1.json',{'date':'2026-10-24','parent_commit':parent,'passed_bounded_adopted_integration_acceptance':True,'goal':'active','formal_content':327,'navigation':7,'formal_integration':False,'Lab148_implemented':False,'actual_file_reading_records':24,'new_full_guides':4,'new_paper_credit':0,'new_Datawhale_credit':0,'CPU_contract_checks':62,'autograd_calls':24,'neural_model_forward_calls':0,'optimizer_updates':0,'native_framework_or_service_run':False,'strict_formulas':7,'old_cache_unchanged':2248,'new_cache_files':24,'source_records':len(sources),'source_success':24,'preserved_failed_source_path':1,'dependency_installs':0,'upstream_weights_downloaded':0,'GPU_executed':False,'generation_API_calls':0,'new_agents':0,'fees':0,'browser_preview_started':False,'whole_book_complete':False,'family_complete':False,'public_release':False,'evidence':{n:rec(D/(n+'.json')) for n in checks},'actual_reading':rec(R/'research/reading/hunyuan-hy3-integration-files-v1.jsonl'),'next':'Original Lab148 implementation, see hunyuan-hy3-integration-v1/adoption-next.md'})
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes(),name
note='''
> **最新续作定位（Hy3当前采用边界已核，直接实现Lab148）**：2026-10-24，Goal active，父9b22f0ee。补齐四训练指南、两补丁/入口，固定verl批量/损失、vLLM消息/拒绝采用段；两候选和Lab148完整设计更新。详reading/hunyuan-hy3-integration-v1.md及hunyuan-hy3-integration-acceptance-v1.json，正式327+7，Lab148仍未实现。
>
> **实际检查**：62合同/24求导/0神经前向或更新。mini128乘n16→2048轨迹、默认epoch1计划一更新；seq-mean-token-mean不等于完整DrGRPO，IcePop双界置零。工具字符串解析/坏参数空对象、ID交换不改两模板文本。纯函数适配及单进程DP模拟，非完整RL/服务。v1语法失败源与日志保留，v2成功。
>
> **直接下一与保留**：按hunyuan-hy3-integration-v1/adoption-next.md实现原创512世界/独立解释器/字节协议、四主层单MTP、训练/候选恢复/评分/包外，再正式集成；未采用完整框架不扩大成前置审计。2248缓存/65历史源/72Lab145/99Lab146/105Lab147/136正式源/十二旧候选锁/14张量不变；新24缓存/八文件候选锁。无GPU/权重/依赖/API/代理/费用/browser/preview；旧B/旧审阅不扩，HY2/Hy4及其余家族、多模态、Datawhale/整书公开范围继续，私有备份，未complete。
>

'''
for name,addition in [('HANDOFF.md',note),('research/first-edition-remaining-20261021.md','\n> 2026-10-24续更：Hy3当前采用训练/服务边界已核，62合同/24求导、四新完整指南；直接实现Lab148，再正式集成，未采用框架不扩大前置审计。正式327+7及全部家族/阅读/整书验收公开范围保持。见hunyuan-hy3-integration-v1/adoption-next.md，Goal active。\n\n')]:
 p=R/name;b=p.read_bytes();i=b.index(b'\n')+1;a=addition.encode();p.write_bytes(b[:i]+a+b[i:]);assert p.read_bytes().replace(a,b'',1)==b
p=R/'research/implementation-log.md';b=p.read_bytes();p.write_bytes(b+('\n\n## 2026-10-24 Hy3训练与服务采用边界\n'+note).rstrip().encode()+b'\n');assert p.read_bytes().startswith(b)
inbox=R/'research/model-source-inbox.json';s=inbox.read_bytes().decode();decoder=json.JSONDecoder();start=s.rfind('{',0,s.index('"family": "混元 Hunyuan"'));old,n=decoder.raw_decode(s[start:]);end=start+n;part=s[start:end];a=part.rfind('{',0,part.index('"name": "Hy3与Hy4"'));entry,z=decoder.raw_decode(part[a:]);b=a+z;entry=copy.deepcopy(entry)
entry.update(state='Hy3_current_adopted_contracts_done_original_Lab148_next_Hy4_partial',next='按hunyuan-hy3-integration-v1/adoption-next.md直接实现Lab148及正式集成；Hy4完整材料另续。',reading='reading/hunyuan-hy3-integration-v1.md',acceptance='hunyuan-hy3-integration-acceptance-v1.json',candidates=['hunyuan-hy3-integration-v1/model-candidate.md','hunyuan-hy3-integration-v1/paper-candidate.md'],design='hunyuan-hy3-integration-v1/experiment-design.md',formal_integration=False,Lab148_implemented=False,full_adopted_model_code_read=False,current_candidate_adopted_claims_source_checked=True,whole_framework_audit=False,model_forward_calls=0,model_forward_count_scope='This integration batch: no neural forward; prior core88 checks/41 executor calls preserved separately',CPU_integration_checks=62,autograd_calls_this_batch=24,optimizer_updates=0,native_full_model_or_service_run=False,GPU_executed=False)
nl='\r\n' if '\r\n' in part else '\n'
def fmt(v,indent):
 lines=json.dumps(v,ensure_ascii=False,indent=2).splitlines();return lines[0]+''.join(nl+' '*indent+x for x in lines[1:])
part=part[:a]+fmt(entry,6)+part[b:]
for key,value in [('state','Large_Dense_A13B_TurboS_T1_formal_Hy3_adopted_contracts_done_Lab148_next_family_incomplete'),('next','直接实现Lab148及Hy3正式集成；HY2原文、Hy4及相关多模态、其他家族、Datawhale与整书验收公开保持。'),('last_checked','2026-10-24'),('reading_records',old['reading_records']+['reading/hunyuan-hy3-integration-v1.md','reading/hunyuan-hy3-integration-files-v1.jsonl'])]:
 k=part.rindex('"'+key+'":');vstart=part.index(':',k)+1
 while part[vstart].isspace():vstart+=1
 _,vend=decoder.raw_decode(part[vstart:]);part=part[:vstart]+fmt(value,4)+part[vstart+vend:]
updated=s[:start]+part+s[end:];new=json.loads(updated);prev=json.loads(s);family=next(x for x in new['families'] if x['family']=='混元 Hunyuan')
assert family['entries'][:3]==old['entries'][:3] and family['entries'][4:]==old['entries'][4:]
assert [x for x in new['families'] if x['family']!='混元 Hunyuan']==[x for x in prev['families'] if x['family']!='混元 Hunyuan'];assert updated[:start]==s[:start] and updated[start+len(part):]==s[end:];inbox.write_bytes(updated.encode())
put(D/'maintenance-preservation.json',{'passed':True,'first_LF_insertions_only':True,'log_append_only':True,'other_families_and_entries_unchanged':True,'outside_Hunyuan_raw_bytes_unchanged':True,'files':[{'before':rec(D/'before'/p),'after':rec(R/p)} for p in maintenance]})
print({'passed':True,'source_attempts':len(sources),'new_cache':len(cache),'source_lock':len(fixed),'formal':327,'goal':'active','next':'Lab148 implementation'})
