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
checks={name:read(L/name/'results.json') for name in ['data-check-v3','protocol-check-v2','state-check-v1','reference-check-v1','model-check-v2']};assert all(x['passed'] for x in checks.values())
proofs={name:read(D/(name+'.json')) for name in ['docs-check-v2','candidate-check','preservation-check','final-supplement','long-target-check','portability-check','portability-check-v2']};assert all(x['passed'] for x in proofs.values())
assert proofs['docs-check-v2']['strict_display_formulas']+proofs['candidate-check']['strict_display_formulas']==6
for name in ['docs-check-v2','candidate-check']:
 for row in proofs[name]['files']:assert rec(R/row['path'])['sha256']==row['sha256']
for p in D.glob('*.status.json'):assert read(p)['exit_code']==0,p.name
for row in read(D/'lab-file-index.json'):assert rec(R/row['path'])['sha256']==row['sha256'],row['path']
model_runs=[read(L/'model-check-v1/results.json'),checks['model-check-v2'],proofs['portability-check']['neural_counts']['model'],proofs['portability-check-v2']['neural_counts']['model']]
state_runs=[checks['state-check-v1'],proofs['portability-check']['neural_counts']['state']];ref_runs=[checks['reference-check-v1'],proofs['portability-check']['neural_counts']['reference']]
summary={'scope':'all actual core-batch numerical runs, including retained v1 and outside-worktree checks','model_root_forward_attempts':sum(v['forward_attempts'] for v in model_runs)+3,'model_root_forward_completed':sum(v['forward_completed'] for v in model_runs)+3,'expected_root_cache_refusals':56,'autograd_grad_calls':sum(v['autograd_grad_calls'] for v in model_runs+state_runs+ref_runs),'loss_backward_calls':sum(v['backward_calls'] for v in model_runs)+1,'direct_state_block_attempts':sum(v['block_calls'] for v in state_runs)+sum(v['direct_state_block_calls'] for v in ref_runs),'direct_state_block_completed':sum(v['block_calls']-3 for v in state_runs)+sum(v['direct_state_block_calls'] for v in ref_runs),'explicit_core_calls':sum(v['core_calls'] for v in state_runs)+sum(v['torch_core_calls'] for v in ref_runs),'finite_difference_objective_calls':sum(v['finite_difference_objective_calls'] for v in ref_runs),'optimizer_updates':0,'nested_model_components_not_added_to_model_root_counts':True,'neural_generation_runs':0,'GPU_runs':0}
assert summary['model_root_forward_attempts']==167 and summary['model_root_forward_completed']==111 and summary['autograd_grad_calls']==188 and summary['loss_backward_calls']==5 and summary['direct_state_block_attempts']==74 and summary['explicit_core_calls']==152
put(D/'execution-summary.json',summary)
manifest={'date':'2026-10-24','parent_commit':parent,'scope':'Lab147 core implementation; training/generation/recovery/evaluation pending','schema':'state-budget147-v2','codec':'bytes147-v2','lab_file_index':rec(D/'lab-file-index.json'),'source_contracts':rec(L/'source-contracts.json'),'previous_primary_and_source_records':['reading/hunyuan-turbos-primary-v1.md','reading/hunyuan-turbos-code-v1.md','reading/selective-state-mamba2-primary.md'],'data_manifest':rec(L/'data-v2/MANIFEST.json'),'current_core_package':rec(D/'lab147-state-budget-core-v2.zip'),'current_package_manifest':rec(D/'package-manifest-v2.json'),'old_core_package':rec(D/'lab147-state-budget-core-v1.zip'),'new_primary_sources':0,'new_full_reading_credit':0,'new_dependencies':0,'upstream_snapshots_committed':False}
mp=R/'research/manifests/state-budget-core-v1.json';put(mp,manifest)
rp=R/'research/reading/state-budget-core-v1.md';package=read(D/'package-manifest-v2.json');long=proofs['long-target-check']
write(rp,f'''# Lab147核心：两份账本、三种模式与混合状态

2026-10-24，父{parent}，上一goal turn为progress，Goal active。主目录labs/147-state-budget，研究目录research/state-budget-core-v1。当前采用data-v2、bytes147-v2、data-check-v3、protocol-check-v2、model-check-v2；state/reference-check-v1计算实现未改变。完整Lab训练、生成、落盘恢复、答案实际读隔离、独立生成评分仍未完成，不能标全Lab或整书验收。

## 本批实现及必须澄清的边界

实现1024个两账本世界、独立DSL解释器、三模式字节协议、有限乘积SSD、卷积/门/RMS完整状态块、S/A/S/S混合模型、纯状态/注意力与两Dense控制、内存缓存身份/校验。账本D0/D1是同一题内容，跨账本查询需要保留两者；reset只隔离独立打包样本。修正初稿把逻辑文档更换与模型独立样本边界混用的可能性。

默认混合740996参数，纯状态743856，纯注意力732416；Dense计算296580/近参数738948。S为H4/P16/N16/G1、expand1、卷积4，A为Q4/KV2/d16，无Lab146的额外q/k norm。专门时间参数不被通用线性初始化覆盖；A幅值采用对数均匀（不同于上游幅值均匀），delta为对数均匀目标的softplus逆；这些都是原创配方，未声称重建TurboS。

缓存同时保存卷积/SSM/KV、请求/文档、位置、参数/配置/词表/源码和校验值；输入缓存不原地修改，分支分别产生独立张量。完整模型缓存当前batch1、eval、非autocast；训练支持batch、有效mask和独立边界。CPU BF16仅在状态块验证卷积BF16、SSMFP32，不能写成完整GPU混精已验收。摘要用于完整性，不提供不可伪造认证。推理内存续接也不等于磁盘恢复已实现。

## 数据、教师和协议

640/128/128/128世界，6144题，18432模式样本，训练11520/验证2304。完整事件世界去重；独立检查实际1024不同账本对、6144不同规范题面、跨组重复0。首错分布2:265、6:245、8:251、0:263；402个已知0答案与NA分开。局部数字/操作可重复；unseen只改Records/Ask等DSL包裹措辞，不是广泛中文改写能力测试。

独立oracle不导入生成器，逐题重算全部答案和两份完整状态轨迹；手算fixture复核转移/覆盖/历史引用，当前9个坏DSL明确拒绝。short/trace/auto全18432目标解析并核监督边界，强制模式标记属于输入，自主标记属于目标；规则教师只按任务依赖类别给标签，没有调用教师模型、没有按测试答案替实际生成选模式。当前24种模式/答案与472切分、9坏协议、7非规范答案、非法UTF8和同形字节注入通过。

最长监督输入280，目标130；因此上下文从初稿256调整512，等预算从128调160，差异预算short32/trace160。补做两条训练集长trace/auto样本实际前向反向，形状{long['input_shape']}、监督{long['supervised_counts']}，梯度有限，0更新。训练诊断不读测试/验证标签；后续读隔离仍要在真实训练/生成入口验收。

## v1边界发现与v2修正

早期数据/协议/核心和包外检查都通过后，人工补查发现初值99可被第一步覆盖从而逃过范围检查，且合法50+50=100被旧codec两位数答案规则拒绝。grammar-boundary-before.json保留实际99/100观察；不是把旧passed当作全域证明。现先验初值[-50,50]，答案规范范围[-100,100]，新增±100端点与±99非法初值夹具。

common/codec身份升v2，数据重建为data-v2，相关数据/协议/完整模型及包外重跑；五JSONL与v1全部同字节，只有manifest身份改变，见final-supplement.json。旧代码在before/grammar-v1，旧37成员505804字节核心包和全部日志/结果留存。另把世界去重键从含查询元数据改为只含两份完整账本；实际种子147数据不变，独立再核再生成相同，没有借查询字段伪装新世界。

## 数值与全模型检查

36核心组覆盖FP64/32、T1/7/12、块长1/2/5、padding/reset/零衰减，输出/末态和所有输入梯度对照；空序列/全padding保非零初态且不共享存储。独立标准库oracle对两fixture共78坐标/156次目标算有限差分，最大误差3.333479325906552e-12；零衰减中心差分使用多项式延拓，不伪称负衰减是生产可用输入。整段Conv1d参考宽1/4核全部参数和输入梯度，最大约1.74e-18。

三完整状态块配置覆盖组1/2、卷积1/4、delta截断、样本重置、带洞mask、分段续算、独立分支与坏dtype拒绝。完整模型检查后缀不影响前缀、同行/左右/中间padding、独立边界、core算法与全部参数梯度、稳定Top2以及aux确实进入CE梯度。随机主fixture缓存续接最大误差2.980232238769531e-7；14种坏缓存每次在修改前拒绝。12有效词元混合cache实际19968字节、8个独立存储；全padding为16896字节和6个非空存储，空KV不误判为别名。

原始检查没有优化器更新、实际神经生成或答案正确率。全批含v1/v2和包外：模型根前向167尝试111完成（56预期坏缓存拒绝），188次autograd.grad、5次loss.backward、0更新；直接StateBlock74尝试68完成，显式core入口152，标量有限差分目标312。嵌套层调用不重复加成语言模型前向；细分见execution-summary.json。

## 便携与保留

最终核心包lab147-state-budget-core-v2.zip，{package['member_count']}成员、{package['archive_bytes']}字节、SHA {package['archive_sha256']}。v1包外7命令（6成功1预期覆盖拒绝）/11文件同字节；v2包外5命令（4成功1覆盖拒绝）/9文件同字节。未变的state/reference五源文件按SHA继承已完成v1包外执行，不无意义再跑；当前完整模型和数据/协议另重跑。包内没有上游源码、权重、虚拟环境或凭据。两个包外临时目录留存，未递归清理。

README8节6答案、完整8节训练至8GPU设计、三候选各8节6答案，合6条严格显示公式与本地链接通过；package/reading均明确core-only。46Lab文件有SHA；旧1944缓存/65历史Mamba源、72Lab145、99Lab146、90最新正式源及八旧候选锁保持。正式323内容+7导航不变，0新上游下载/论文通读/Datawhale信用、0GPU/API/依赖/代理/费用。旧B试听和旧审阅授权不扩，未启动browser/preview。

## 直接下一

接入train/generate/checkpoint/scoring与CLI，短训练6与2+4、生成中途恢复、实际答案读取隔离、世界级评分和预算统计，再完成完整Lab包和TurboS/T1正式页面/交互/下载验收。完整三seed1000更新、RL及单/多GPU仍按批准完整设计；不将本次0更新诊断伪称训练曲线。HY2.0原始技术全文继续定位，其余混元/多模态/家族/Datawhale和整书公开范围保持。持续私有备份，未公开、未complete。
''')
ap=R/'research/state-budget-core-acceptance-v1.json';put(ap,{'passed':True,'date':'2026-10-24','parent_commit':parent,'goal':'active','scope':'Lab147 core only','reading':rec(rp),'manifest':rec(mp),'lab_file_index':rec(D/'lab-file-index.json'),'current_data':'labs/147-state-budget/data-v2','current_core_package':rec(D/'lab147-state-budget-core-v2.zip'),'package_manifest':rec(D/'package-manifest-v2.json'),'v2_portability':rec(D/'portability-check-v2.json'),'checks':{name:rec(L/name/'results.json') for name in checks},'execution_summary':rec(D/'execution-summary.json'),'formal_content':323,'navigation':7,'full_lab_accepted':False,'training_generation_recovery_implemented':False,'actual_generation_scoring_and_read_isolation_implemented':False,'new_full_reading_credit':0,'GPU_executed':False,'new_agents':0,'new_dependencies':0})
note='''
> **最新续作定位（Lab147核心实现完成）**：2026-10-24，Goal active，父863f1ed9。1024两账本世界/6144题/18432模式样本、独立解释器、auto结构选择、原创S/A/S/S混合740996参数及四控制已实现；详reading/state-budget-core-v1.md和state-budget-core-acceptance-v1.json。当前data-v2/protocol-v2/model-check-v2，完整Lab未完成。
>
> **修正与实测**：题面D0/D1不触发reset，仅独立样本隔离；最长监督280/目标130，context512/预算160。v1补查初值越界和±100答案范围已修，旧源/包保留，五JSONL同字节。36核心/78坐标差分/3状态块/14坏缓存、整模型梯度与长目标通过；全批167根前向尝试111完成、188求导/5反向/0更新，无质量结果。46成员965376B核心v2包外5命令（4成功1预期拒绝）/9同字节。
>
> **直接下一与保留**：接train/generate/checkpoint/scoring、6与2+4训练恢复、生成中断、真实答案读隔离/评分及完整便携包，再TurboS/T1正式集成。HY2原文和其余家族/多模态/Datawhale/整书范围保持。旧1944缓存/65历史源/72Lab145/99Lab146/90正式源/八候选锁不变，正式323+7。0GPU/API/依赖/权重/新代理/费用/阅读信用，无预览；旧B与旧审阅不扩，持续私有备份，未公开/complete。
>

'''
maintenance=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for name,add in [('HANDOFF.md',note),('research/first-edition-remaining-20261021.md','\n> 2026-10-24续更：Lab147核心数据/协议/混合模型及有限CPU/包外验收完成；采用data-v2/bytes147-v2，见reading/state-budget-core-v1.md。下一训练/生成落盘恢复、读隔离/独立评分与完整Lab包，后正式集成。其余整书范围保持，正式323+7，Goal active，未公开。\n\n')]:
 p=R/name;b=p.read_bytes();i=b.index(b'\n')+1;data=add.encode();p.write_bytes(b[:i]+data+b[i:]);assert p.read_bytes().replace(data,b'',1)==b
p=R/'research/implementation-log.md';b=p.read_bytes();p.write_bytes(b+(('\n\n## 2026-10-24 Lab147核心与两账本协议\n'+note).rstrip()+'\n').encode());assert p.read_bytes().startswith(b)
inbox=R/'research/model-source-inbox.json';s=inbox.read_bytes().decode();decoder=json.JSONDecoder();a=s.rfind('{',0,s.index('"family": "混元 Hunyuan"'));old,length=decoder.raw_decode(s[a:]);b=a+length;part=s[a:b];e=part.rfind('{',0,part.index('"name": "TurboS与后续推理线"'));entry,size=decoder.raw_decode(part[e:]);end=e+size;entry=copy.deepcopy(entry)
entry.update(state='TurboS_T1_source_and_Lab147_core_done_recovery_scoring_next',next='接Lab147训练/生成中途恢复、真实读隔离、独立评分和完整包，再TurboS/T1正式集成；HY2原文续查。',reading='reading/state-budget-core-v1.md',acceptance='state-budget-core-acceptance-v1.json',candidates=['state-budget-core-v1/'+n for n in ['model-candidate.md','paper-candidate.md','t1-candidate.md']],design='../labs/147-state-budget/training-design.md',Lab147_implemented=False,Lab147_core_implemented=True,training_generation_recovery_implemented=False,formal_integration=False,model_forward_calls=167,model_forward_scope='whole core batch random original model root attempts111 complete;0 optimizer updates',execution_summary='state-budget-core-v1/execution-summary.json')
nl='\r\n' if '\r\n' in part else '\n'
def fmt(v,indent):
 lines=json.dumps(v,ensure_ascii=False,indent=2).splitlines();return lines[0]+''.join(nl+' '*indent+x for x in lines[1:])
part=part[:e]+fmt(entry,6)+part[end:]
for key,value in [('state','Large_Dense_A13B_formal_done_TurboS_T1_Lab147_core_done_family_incomplete'),('next','继续Lab147训练/生成恢复与完整验收及TurboS/T1正式集成；HY2原文、其余混元/家族/多模态/Datawhale/整书公开保持。'),('last_checked','2026-10-24'),('reading_records',old['reading_records']+['reading/state-budget-core-v1.md'])]:
 k=part.rindex('"'+key+'":');v=part.index(':',k)+1
 while part[v].isspace():v+=1
 _,size=decoder.raw_decode(part[v:]);part=part[:v]+fmt(value,4)+part[v+size:]
updated=s[:a]+part+s[b:];new=json.loads(updated);previous=json.loads(s);family=next(x for x in new['families'] if x['family']=='混元 Hunyuan');assert family['entries'][:2]==old['entries'][:2] and family['entries'][3:]==old['entries'][3:];assert [x for x in new['families'] if x['family']!='混元 Hunyuan']==[x for x in previous['families'] if x['family']!='混元 Hunyuan'];assert updated[:a]==s[:a] and updated[a+len(part):]==s[b:];inbox.write_bytes(updated.encode())
put(D/'maintenance-preservation.json',{'passed':True,'HANDOFF_and_remaining_insertions_only':True,'implementation_log_append_only':True,'other_Hunyuan_entries_and_families_preserved':True,'outside_Hunyuan_raw_bytes_preserved':True,'files':[{'before':rec(D/'before'/x),'after':rec(R/x)} for x in maintenance]})
lock=[D/n for n in ['model-candidate.md','paper-candidate.md','t1-candidate.md','candidate-check.json','docs-check-v2.json','execution-summary.json','preservation-check.json','lab-file-index.json','package-manifest-v2.json','portability-check-v2.json','long-target-check.json','final-supplement.json']]+[ap,rp,mp]
put(D/'final-draft-source-lock.json',[rec(p) for p in lock]);print({'passed':True,'goal':'active','source_lock':len(lock),'Lab147_core':True,'full_Lab147':False,'formal_content':323,'root_attempts':summary['model_root_forward_attempts']})
