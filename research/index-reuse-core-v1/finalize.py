from pathlib import Path
import json,hashlib,subprocess,copy
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/149-index-reuse'
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def put(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']
for name in ['data-v1','data-check-v1','data-check-v2','data-check-v3','protocol-v1','kl-diagnosis-v1','model-v2','targets-v1','estimates-v1','package-v1','portable-v1','candidates-v1','preservation-v1']:assert read(D/(name+'.status.json'))['exit_code']==0,name
assert read(D/'model-v1.status.json')['exit_code']==1
checks={name:read(p) for name,p in [('data',L/'data-check-v3/results.json'),('protocol',L/'protocol-v1/results.json'),('model',L/'model-v2/results.json'),('targets',L/'targets-v1/results.json'),('estimates',L/'estimates-v1/estimates.json'),('portable',D/'portable-verification-v1.json'),('candidates',D/'candidate-check-v1.json'),('preservation',D/'preservation-check.json')]};assert all(x['passed'] for x in checks.values())
assert checks['model']['check_count']==162 and checks['targets']['check_count']==10 and checks['candidates']['strict_display_formulas']==18
for row in checks['candidates']['files']:assert rec(R/row['path'])['sha256']==row['sha256']
pack=read(D/'package-core-v1.json');assert rec(R/pack['archive']['path'])['sha256']==pack['archive']['sha256']
for row in pack['members']:assert rec(R/row['path'])['sha256']==row['sha256']
labfiles=[rec(p) for p in sorted(L.rglob('*')) if p.is_file()];assert len(labfiles)==34;put(D/'lab-file-index.json',labfiles);put(D/'cache-file-index.json',[])
roots=[('local_failed_model',L/'model-v1/execution.json',9,0),('local_KL_probe',D/'kl-diagnosis-v1.json',1,0),('local_model_current',L/'model-v2/execution.json',12,24),('local_targets',L/'targets-v1/results.json',1,0),('portable_model',Path(checks['portable']['outside_root'])/'149-index-reuse/checks-model/execution.json',12,24),('portable_targets',Path(checks['portable']['outside_root'])/'149-index-reuse/checks-targets/results.json',1,0)]
runs=[];totals={};grads=0;fd=0
for name,p,g,f in roots:
 obj=read(p);counter=obj['model_counters'];runs.append({'name':name,'path':str(p),'counters':counter,'autograd_calls':g,'finite_difference_objectives':f,'counter_source':'actual saved counters','optimizer_updates':0})
 for k,v in counter.items():totals[k]=totals.get(k,0)+v
 grads+=g;fd+=f
assert (totals['forward_attempts'],totals['forward_completed'],grads,fd)==(297,201,36,48)
accounting={'passed':True,'runs':runs,'aggregate_model_counters':totals,'autograd_calls':grads,'finite_difference_objectives':fd,'optimizer_updates':0,'GPU_calls':0,'backward_method_calls':0,'interpretation':'Attempts include expected invalid cache rejections; indexer/teacher/slot counts are nested, not additional root model forwards; no learning quality or speed claim'};put(D/'execution-accounting.json',accounting)
fixed=[D/n for n in ['model-candidate.md','paper-candidate.md','experiment-design.md','adoption-next.md']]+[L/n for n in ['README.md','training-design.md','SOURCES.md','LICENSE.md']];put(D/'final-draft-source-lock.json',[rec(p) for p in fixed])
put(R/'research/manifests/index-reuse-core-v1.json',{'date':'2026-10-24','parent_commit':parent,'lab_files_index':rec(D/'lab-file-index.json'),'source_contracts':rec(L/'source-contracts.json'),'source_snapshots':['core-source-v1','core-source-v2','core-source-v3'],'data':'data-v1','current_model_check':'model-v2','data_check':'data-check-v3','core_package':pack['archive'],'portable_verification':rec(D/'portable-verification-v1.json'),'execution_accounting':rec(D/'execution-accounting.json'),'upstream_cache_added':0,'new_upstream_reading_credit':0,'new_model_weights_or_dependencies':False,'core_only':True,'current_candidate_locks':[rec(p) for p in fixed]})
report=f'''# Lab149原创核心：档案、索引复用与四流残差

2026-10-24，父{parent}，Goal active。上一批Hy4采用实现已私有push，属于progress。本批新增labs/149-index-reuse原创核心与34文件，正式330内容+7导航不变；完整训练/生成/检查点/评分尚未接入，不把核心包当完整Lab或整书验收。

## 原创数据和协议

1024规范世界按640/128/128/128划分；两册各四选六包裹、四箱、四柜，24正式记录。六类题、两模式基础6144题/12288样本；测试三长度和成对措辞变体后，train7680/validation1536/test9216/transfer4608共23040样本，独立世界数不随变体增加。generator用数组算标签，oracle从原题DSL重新解析/遍历，所有样本与证据位置逐项核算。

各划分每个U/V包裹编号均有已知/缺失查询，缺失题无MISSING/NA输入标记；语义世界无跨划分重复、完整prompt+mode无重复。data-check-v1基础变形，v2补编号重命名，v3再用六任务各1条+固定随机18条，避免stride384只覆盖box任务；三个原记录均保留。非法重复节点、环、跨册、缺证据号及题面拒绝。公开文件不带答案/证明，角色读取隔离完整运行检查留后续。

字节0–255与程序结构ID256–265分开，direct/evidence协议、路径与NA含义明确。4114种答案/证据组合、8228完整目标、139715合法未完成前缀与7非法结束反例通过。最长prompt1674、target34、完整1706，未截断装入2048。训练/验证最长实际监督输入1699由默认模型执行，形状/有限损失通过，不评价答案质量。

## 模型与真实检查

六层H64/Q4/查询压缩32/KV压缩24，QK12+4、V16；FSS/FSS或全F，单流或四流。索引signed head weights、LayerNorm键、尾部RoPE与明确稳定有效top-k；S用当前F查询的位置，本层KV仍独立。主注意力gather所选位置，sink占分母、元素门在读值后；索引和可选教师仍有二次项。iHC式sigmoid读写、恒等旁路、动态head，普通精度FP32累计，FP64专用于数值检查。没有MoE/MTP/FP8或上游模型导入。

默认311365参数；全F四流316037、单流FSS285640、单流全F290312，与独立公式一致。36资源情形只估存储，峰值/速度为空。索引KL由本实验显式实现，教师去sink后条件归一化、组均值、detach；分母为有效F组×查询，教师下溢显式跳过。源HF no_grad不能冒称含本训练目标。

162模型合同包含独立FP64注意力/索引/HC参考、稳定并列和padding、源梯度/12坐标有限差分、F/S当前索引、packed独立文档、批隔离/因果性、dense覆盖等价、缓存分块与保存状态重放、重哈希坏状态、owner/权重/模式拒绝。10目标检查核成对模式、目标偏移与prompt/pad无直接logit梯度、元数据不入模型、跨epoch游标、实际长序列。U/V只是正文册名，不是模型文档重置。

model-v1在143断言后发现index_loss初始化logits.sum()*0引出head/后FFN零梯度连接；独立probe确认索引梯度非零、后两者为零张量，非教师未detach。改独立零标量后model-v2通过。旧源core-source-v1、诊断、失败execution均留存，后续源码快照和结果不覆盖；最终模型/cache数学来自v2，数据变形检查后补六任务覆盖。KL有限差分固定教师，不能把重算教师的数值变化当stop-gradient梯度。

## 便携包与计数

核心ZIP34成员/{pack['archive']['bytes']}B，SHA256={pack['archive']['sha256']}。在仓库外D:/llm-lab149-core-portable-v1解包，源码导入确认来自包内；使用已有解释器/依赖，并非打包运行时。8命令（7成功、1预期拒绝输出覆盖）；六条公开重做命令实际运行，13产物同字节，原提取34成员不变。没有后续训练CLI却标完整包的情况。

全批含失败、probe、本地及包外为297次根前向尝试/201完成、36autograd、48有限差分目标；无backward方法调用/优化更新。索引器/教师/槽位是内部计数，不与根调用相加。未生成语言模型学习结果，无准确率/速度/硬件费用。

## 保留与接续

2552旧缓存、65历史源、四旧Lab72/99/105/137文件、17候选锁、140最新正式源与32已有本地张量保持SHA。0新增上游读取/论文/Datawhale信用、0GPU/生成API/权重下载/依赖安装/新代理/费用，无browser/preview。本批无训练张量；包外目录保留实际证据。

两候选及完整设计v4已更新，README8节6题，共18展示公式/本地链接通过。训练设计顺便删除已不存在的流偏移优化器分组措辞。一次apply_patch同路径delete+add被工具拒绝，未改文件，随后普通写入更新本批adoption-next；旧候选不改。

直接下一按adoption-next.md实现train/checkpoint、6与2+4、greedy/随机与0/1/7恢复、独立评分/读隔离/完整包外，再Hy4三正式页/交互/本地验收。其他混元语言/多模态、其余家族、Datawhale真实通读与整书公开完整范围保持。旧B听核和1503–1514审阅不扩用；持续私有commit/push，Goal active，未公开/complete。
'''
p=R/'research/reading/index-reuse-core-v1.md';assert not p.exists();p.write_text(report,encoding='utf8',newline='\n')
accept={'date':'2026-10-24','parent_commit':parent,'passed_bounded_core_acceptance':True,'goal':'active','formal_content':330,'navigation':7,'Lab149_core':True,'Lab149_complete':False,'formal_integration':False,'design_version':4,'current_data':'data-v1','current_model':'model-v2','current_data_check':'data-check-v3','worlds':1024,'base_questions':6144,'base_mode_samples':12288,'all_variants_mode_samples':23040,'parameters_default':311365,'model_checks':162,'target_checks':10,'protocol_valid_prefixes':139715,'strict_formulas':18,'portable_members':34,'portable_commands':8,'portable_success':7,'portable_expected_refusal':1,'portable_same_byte_outputs':13,'root_forward_attempts':297,'root_forward_completed':201,'autograd_calls':36,'finite_difference_objectives':48,'optimizer_updates':0,'GPU_calls':0,'new_upstream_reading_credit':0,'new_Datawhale_credit':0,'new_agents':0,'dependency_installs':0,'fees':0,'old_cache_unchanged':2552,'public_release':False,'family_complete':False,'whole_book_complete':False,'evidence':{'model':rec(L/'model-v2/results.json'),'data':rec(L/'data-check-v3/results.json'),'protocol':rec(L/'protocol-v1/results.json'),'targets':rec(L/'targets-v1/results.json'),'estimates':rec(L/'estimates-v1/estimates.json'),'execution':rec(D/'execution-accounting.json'),'package':rec(D/'package-core-v1.json'),'portable':rec(D/'portable-verification-v1.json'),'candidates':rec(D/'candidate-check-v1.json'),'preservation':rec(D/'preservation-check.json')},'next':'index-reuse-core-v1/adoption-next.md'};put(R/'research/index-reuse-core-acceptance-v1.json',accept)
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes(),name
note='''
> **最新续作定位（Lab149原创核心本批完成）**：2026-10-24，Goal active，父f0b39687。labs/149-index-reuse：1024世界/6144题/12288基础模式样本，扩展23040；默认六层FSS/FSS四流311365参数。详reading/index-reuse-core-v1.md与index-reuse-core-acceptance-v1.json；data-v1/model-v2/data-check-v3，完整训练/生成/评分尚未接，正式330+7。
>
> **实际检查**：162模型/10目标、139715协议前缀；旧辅助零损失连接head已修，原source/失败/probe保留。34成员1553178B核心包外8命令（7成功1覆盖拒绝）/13同字节。全批297根尝试201完成、36autograd/48差分目标、0更新，无质量/加速成绩。
>
> **直接下一与保持**：按index-reuse-core-v1/adoption-next.md接train/checkpoint的6与2+4、greedy/随机0/1/7提交词元恢复、独立评分/实际读隔离/完整包外→Hy4三正式页。旧2552缓存/65历史/四Lab72,99,105,137/17候选锁/140正式源/32张量不变，新Lab34文件；0GPU/API/权重/依赖/代理/费用/新阅读信用，无browser/preview，旧B/审阅不扩。其他混元/家族/多模态/Datawhale/整书公开继续，私有备份，未complete。
>

'''
insertions=[]
for name,addition in [('HANDOFF.md',note),('research/first-edition-remaining-20261021.md','\n> 2026-10-24续更：Lab149原创核心与包外验收已成，默认311365参数、162模型合同；完整训练/生成恢复/评分尚未接，正式330+7不变。下一按index-reuse-core-v1/adoption-next.md完整流程→Hy4正式集成；其他混元/家族/多模态/Datawhale/整书验收公开保持，Goal active。\n\n')]:
 p=R/name;b=p.read_bytes();i=b.index(b'\n')+1;a=addition.encode();p.write_bytes(b[:i]+a+b[i:]);assert p.read_bytes().replace(a,b'',1)==b;insertions.append({'path':name,'addition':addition})
p=R/'research/implementation-log.md';b=p.read_bytes();p.write_bytes(b+('\n\n## 2026-10-24 Lab149原创核心\n'+note).rstrip().encode()+b'\n');assert p.read_bytes().startswith(b)
inbox=R/'research/model-source-inbox.json';s=inbox.read_bytes().decode();decoder=json.JSONDecoder();start=s.rfind('{',0,s.index('"family": "混元 Hunyuan"'));old,n=decoder.raw_decode(s[start:]);end=start+n;part=s[start:end];a=part.rfind('{',0,part.index('"name": "Hy3与Hy4"'));entry,z=decoder.raw_decode(part[a:]);b=a+z;entry=copy.deepcopy(entry);entry['state']='Hy3_formal_Lab148_done_Hy4_Lab149_core_done_runtime_next';entry['next']='按index-reuse-core-v1/adoption-next.md接Lab149训练/生成/恢复/评分/读隔离/完整包外，再Hy4正式页。';v=entry['Hy4'];v.update(reading='reading/index-reuse-core-v1.md',acceptance='index-reuse-core-acceptance-v1.json',candidates=['index-reuse-core-v1/model-candidate.md','index-reuse-core-v1/paper-candidate.md'],design='index-reuse-core-v1/experiment-design.md',design_version=4,Lab149_core_implemented=True,Lab149_implemented=False,Lab149_complete=False,lab_path='labs/149-index-reuse',data_version='data-v1',model_check='model-v2',model_parameters=311365,lab_model_checks=162,lab_target_checks=10,lab_mode_samples_all_variants=23040,lab_root_forward_attempts=297,lab_root_forward_completed=201,lab_autograd_calls=36,lab_finite_difference_objectives=48,optimizer_updates=0,lab_execution_accounting='index-reuse-core-v1/execution-accounting.json',full_learning_executed=False)
nl='\r\n' if '\r\n' in part else '\n'
def fmt(v,indent):
 lines=json.dumps(v,ensure_ascii=False,indent=2).splitlines();return lines[0]+''.join(nl+' '*indent+x for x in lines[1:])
part=part[:a]+fmt(entry,6)+part[b:]
for key,value in [('state','Large_Dense_A13B_TurboS_T1_Hy3_formal_Hy4_Lab149_core_done_family_incomplete'),('next','Lab149完整运行/恢复/评分/包外→Hy4正式页；其他混元多模态/家族/Datawhale/整书验收公开继续。'),('last_checked','2026-10-24'),('reading_records',old['reading_records']+['reading/index-reuse-core-v1.md'])]:
 k=part.rindex('"'+key+'":');vstart=part.index(':',k)+1
 while part[vstart].isspace():vstart+=1
 _,vend=decoder.raw_decode(part[vstart:]);part=part[:vstart]+fmt(value,4)+part[vstart+vend:]
updated=s[:start]+part+s[end:];new=json.loads(updated);prev=json.loads(s);family=next(x for x in new['families'] if x['family']=='混元 Hunyuan');assert [x for x in family['entries'] if x['name']!='Hy3与Hy4']==[x for x in old['entries'] if x['name']!='Hy3与Hy4'];assert [x for x in new['families'] if x['family']!='混元 Hunyuan']==[x for x in prev['families'] if x['family']!='混元 Hunyuan'];assert updated[:start]==s[:start] and updated[start+len(part):]==s[end:];inbox.write_bytes(updated.encode())
put(D/'maintenance-preservation.json',{'passed':True,'first_LF_insertions_only':insertions,'log_append_only':True,'other_families_and_entries_unchanged':True,'Hy3_existing_formal_fields_preserved':True,'outside_Hunyuan_raw_bytes_unchanged':True,'files':[{'before':rec(D/'before'/p),'after':rec(R/p)} for p in maintenance]})
print({'passed':True,'lab_files':34,'candidate_locks':8,'root_attempts':297,'root_completed':201,'grad_calls':36,'package_bytes':pack['archive']['bytes'],'goal':'active'})
