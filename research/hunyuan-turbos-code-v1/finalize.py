from pathlib import Path
import json,hashlib,subprocess,copy,ast
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-turbos-code-v1'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def put(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
def write(p,s):
 with p.open('x',encoding='utf8',newline='\n') as f:f.write(s)
start=read(D/'start.json');parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==start['parent_commit']
cpu=read(D/'cpu-contracts-v3.json');assert cpu['passed'] and len(cpu['core_equivalence'])==48 and len(cpu['block_equivalence'])==6 and cpu['autograd_grad_calls']==108
drafts=read(D/'draft-check.json');assert drafts['passed'] and drafts['strict_display_formulas']==6
for row in drafts['files']:assert sha(R/row['path'])==row['sha256']
for p in D.glob('*.status.json'):
 expected=1 if p.name in ['cpu-contracts-v1.status.json','cpu-contracts-v2.status.json','drafts-check-v1.status.json'] else 0
 assert read(p)['exit_code']==expected,(p.name,expected)
oldgroups=read(R/'research/hunyuan-turbos-primary-v1/preservation-check.json')['old_cache']
groups=oldgroups+[{'batch':'hunyuan-turbos-primary-v1'}];n=0
for group in groups:
 rows=read(R/'research'/group['batch']/'cache-file-index.json')
 for row in rows:assert sha(R/row['path'])==row['sha256'],row['path']
 n+=len(rows)
assert n==1919
historical=read(D/'historical-source-lock.json');assert len(historical)==65
for row in historical:assert sha(R/row['path'])==row['sha256']
paper=R/'.references/selective-state/papers/mamba2-v1/source.pdf';assert sha(paper)=='6fe16414fa471a5ab150cddcba5840d3a94e347e96992c50c12c1fb8b919479f'
checks={}
for name,count in [('expert-cache-lab-v1/lab-file-index.json',72),('mode-boundaries-lab-v1/lab-file-index.json',99),('hunyuan-dense-a13b-formal-v1/final-source-lock.json',90)]:
 rows=read(R/'research'/name);assert len(rows)==count
 for row in rows:assert sha(R/row['path'])==row['sha256'],row['path']
 checks[name]=count
locks={}
for batch in ['hunyuan-intake-v1','hunyuan-code-v1','expert-cache-lab-v1','hunyuan-dense-a13b-intake-v1','hunyuan-dense-a13b-code-v1','mode-boundaries-lab-v1','hunyuan-turbos-primary-v1']:
 rows=read(R/'research'/batch/'final-draft-source-lock.json')
 for row in rows:assert sha(R/row['path'])==row['sha256'],row['path']
 locks[batch]=len(rows)
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','docs','labs'],cwd=R).strip()
cache=[rec(p) for p in sorted(C.rglob('*')) if p.is_file()];assert len(cache)==25;put(D/'cache-file-index.json',cache)
put(D/'preservation-check.json',{'passed':True,'old_cache':groups,'old_cache_files':n,'historical_mamba_files':65,'historical_mamba2_pdf_sha':sha(paper),'new_cache_files':len(cache),'verified_previous_files':checks,'seven_previous_candidate_locks':locks,'all_docs_labs_tracked_bytes_unchanged':True})
scope=[
('README.md',[[1,84]],'partial','Current install instructions distinguish core packaging from GPU execution; Mamba3 is a source pointer only, not newly read model coverage.'),
('LICENSE',[[1,20]],'license_identity_only','Apache-2.0 header read; entire file byte-mapped to historical license, not new full legal analysis.'),
('setup.py',[[1,70],[375,407]],'partial','CUDA opt-in flags, Python and dependency metadata; pure Python wheel does not mean complete CPU forward.'),
('mamba_ssm/__init__.py',[[1,7]],'full','Exports import Mamba1/2/3 and LM; selected AST extraction does not validate whole-package import.'),
('mamba_ssm/modules/mamba2.py',[[1,383]],'full_via_prior_base_plus_all_diffs_and_current_tail','Historical base1-200 reread; all current24 diff lines and current201-383 read. Both complete source identities fixed. Conv fix, cache/step mutation, group restrictions, dt_limit and D shape adopted scopes.'),
('mamba_ssm/modules/mamba2_simple.py',[], 'prior_full_plus_all_diff_mapping','Prior full1-199 retained; complete10-line current diff adds crop to original seqlen; not a second independent full reading.'),
('mamba_ssm/modules/ssd_minimal.py',[[1,103]],'full_reread','Unchanged from old text; four stages, initial chunk axis, finite log-decay, dense chunk-passing matrix and missing correctness assertion read.'),
('mamba_ssm/ops/triton/layernorm_gated.py',[[1,75],[373,437]],'partial_reread_unchanged','rms_norm_ref and exported norm interfaces; FP32 upcast and norm/gate order; middle Triton/autograd implementation not read this batch.'),
('mamba_ssm/ops/triton/ssd_combined.py',[[343,396],[596,778],[983,1054]],'partial','Forward orchestration, combined autograd interface, state_dtype, returned final gradient, reference paths and fused public signature. Kernel bodies/full backward not read or executed.'),
('mamba_ssm/ops/triton/selective_state_update.py',[[135,285]],'partial','GPU wrapper and pure Torch state-update reference; grouped BC expansion, in-place state and output cast; GPU kernel1-134 not read.'),
('mamba_ssm/ops/triton/ssd_chunk_scan.py',[[1846,1887]],'partial','chunk_scan_ref whole function: grouped repeat, causal mask, prefix subtraction, boundary-state readout, D and gate; remainder not read.'),
('mamba_ssm/utils/generation.py',[[1,35]],'partial','InferenceParams stores layer-index dictionary; reset changes metadata/lengths but keeps tensors. Sampling and generation loops not reviewed.')]
ledger=[]
for name,ranges,status,note in scope:
 p=C/name;lines=p.read_text(encoding='utf8').splitlines();assert all(1<=a<=b<=len(lines) for a,b in ranges)
 ledger.append({**rec(p),'commit':cpu['source_commit'],'line_count':len(lines),'read_ranges':ranges,'status':status,'observation':note,'download_is_not_reading':True})
lp=R/'research/reading/hunyuan-turbos-code-files-v1.jsonl'
write(lp,''.join(json.dumps(row,ensure_ascii=False)+'\n' for row in ledger))
acq=read(D/'acquisition.json');assert len(acq['sources'])==12 and all(s['status']==200 for s in acq['sources'])
put(R/'research/manifests/hunyuan-turbos-code-v1.json',{'date':'2026-10-24','historical_commit':start['historical_commit'],'current_commit':cpu['source_commit'],'network_sources':[read(D/'acquisition-head.json')]+acq['sources'],'cache_index':rec(D/'cache-file-index.json'),'version_map':rec(D/'version-map.json'),'scope_ledger':rec(lp),'paper_reading_reused':'reading/selective-state-mamba2-primary.md','historical_code_reading_reused':'reading/selective-state-code-review.md','new_full_papers':0,'upstream_snapshots_committed':False,'upstream_complete_package_imported':False,'selected_original_definitions_executed':True,'GPU_executed':False})
# Counts below distinguish explicit probe entrypoints and delegated step calls;
# do not add nested scan/step to enclosing forward as independent LM forwards.
delegated=sum(9-v for v in [1,2,4,8]);assert delegated==21
summary={'core_cases':48,'block_configs':6,'autograd_grad_calls':108,'optimizer_updates':0,'language_models_trained':0,'explicit_entrypoint_counts':cpu['counts'],'additional_step_calls_inside_forward':delegated,'total_actual_step_attempts':cpu['counts']['original_step']['attempts']+delegated,'total_actual_step_completed':cpu['counts']['original_step']['completed']+delegated,'forward_counts_overlap_with_nested_step':True,'max_core_output_state_error':max(x['max_output_state_error'] for x in cpu['core_equivalence']),'max_core_input_gradient_error':max(x['max_all_five_input_grad_error'] for x in cpu['core_equivalence']),'max_block_gradient_error':max(x['all_parameter_and_input_gradient_error'] for x in cpu['block_equivalence']),'example_three_layer_ssm_bytes':3*4*16*16*4,'example_three_layer_conv_bytes':3*(64+2*16)*4*4}
assert summary['total_actual_step_attempts']==92 and summary['total_actual_step_completed']==90
put(D/'execution-summary.json',summary)
rp=R/'research/reading/hunyuan-turbos-code-v1.md'
write(rp,f'''# TurboS采用Mamba2构造：源码边界与CPU检查

2026-10-24，父{parent}，Goal active。正式仍323内容+7导航；本批没有创建Lab147或正式页面。三候选、八节完整设计与adoption-contract.md在research/hunyuan-turbos-code-v1。

## 复用先前研究与本批实际阅读

Mamba2 v1的52页全文/原图阅读已在2026-09-20完成，见selective-state-mamba2-primary.md；论文PDF本批重核SHA为6fe16414fa471a5ab150cddcba5840d3a94e347e96992c50c12c1fb8b919479f。selective-state-code-review.md固定v2.2.2、七全文与两部分代码；Lab51早已实现核心递推/矩阵/分块与恢复，明确不含完整卷积/门/norm。此次不计新论文全文，也不把Lab51通过数算成Lab147通过数。

本批固定官方当前提交{cpu['source_commit']}，13网络源（head元数据+12文件），25缓存（再加12文本diff）；逐文件范围见hunyuan-turbos-code-files-v1.jsonl。完整Mamba2类按历史基底+全部差异+当前尾部映射，SSD minimal全文复读，Simple只核完整差异；其余限定接口、参考函数和安装元数据。大型SSD backward、CUDA/Triton核、TP/CP通信、generation采样循环及Mamba3未计读。当前README提到新研究，不自动扩入本轮实现。

## 当前和历史源码不能混写

历史完整块备用卷积使用不存在的dconv属性，本次实触发AttributeError。当前修复为d_conv并改裁剪方向；Simple也增加原seqlen裁剪。当前完整块在d_conv=1时仍产生[:0]空序列，本次CPU形状适配随后拒绝；原GPU环境没有运行，不能把适配器的具体异常栈当GPU栈。

当前完整step备用路径明确只支持ngroups=1；per-channel D形状在该分支不成立，两者本次实拒绝，而且拒绝前已修改卷积缓存。dt_limit只传整段scan，step没有应用；使用(.05,.05)并令dt_bias=2的构造得到step与遵守截断的CPU整段替代之间最大差0.0015991795808076859。这个差是路径合同检查，不是GPU性能或原生GPU前向实测。

cache默认dtype分别继承卷积/投影权重，BF16权重实分配BF16两缓存；显式dtype=FP32会同时改变两者。底层combined接口现有state_dtype，但完整类未透传。InferenceParams.reset保留张量，只重置位置等字段，调用_get_states_from_cache请求batch1仍返回先前batch2；正常全prefill覆盖两部分缓存，因此没有作每次生成必泄漏的泛化结论。Lab147需在任何修改前校验完整身份，并区分卷积与SSM精度。

## CPU执行究竟替代了什么

原函数/类体由AST从固定缓存选取，不加载整个包；Hub mixin为惰性空基类，TP/fused明确不可调用。整段scan替换为原创逐步CPU递推，Triton RMS替换为已读原rms_norm_ref；step在两可选内核都None时运行原Torch备用方法。19种重排、2种重复用显式Torch形状适配，未知模式拒绝。不能将这称为原生mamba-ssm完整CPU运行。

首轮导入发现未装einops；第二轮尝试已有Torch的functorch.einops，却因当前Python3.13不支持first-class dim而导入失败，均在模型计算前。v1/v2日志和源码原件保留，没有为此安装依赖。最终v3采用有界形状适配，原函数数值体不改。日志有一次requires_grad张量转标量的误差记录警告，检查仍通过，未把原日志抹去。

## 已核输出、梯度和缓存

48组SSD：FP64/FP32 × B/C组1/2/4 × 块长1/2/3/6 × 零/非零初态；组先展开为头，T12、batch2、H4/P3/N2。损失含全部输出和末状态，比较X/logA/B/C/初态全部梯度。FP64容差2e-11，FP32为3e-5；总最大输出/状态误差{summary['max_core_output_state_error']:.9g}，最大输入梯度误差{summary['max_core_input_gradient_error']:.9g}。六随机完整块分别检无norm、门后norm、门前norm、部分SSM+MLP、两组BC、per-channel D；参数数586/602/602/524/680/598，所有参数和输入梯度最大误差{summary['max_block_gradient_error']:.9g}。

四种prefill长度1/2/4/8接单token解码与全step一致；最大输出误差3.5762786865234375e-7，缓存误差4.470348358154297e-8。两个分支复制卷积与SSM后互不污染，并与从头独立计算同后缀对照；没有磁盘缓存或训练恢复检查，后者属于Lab147待实现范围。原pure Torch selective_state_update_ref另外对组1/2/4通过。

简明SSD拒绝中间组不展开、不整除长度和错误初态轴。将log衰减设-inf实现重置时出现72个非有限输出、24个非有限末状态；独立递推仍有限。原因是局部摘要的前缀和相减出现inf-inf，不据此否定递推数学。原创实现将直接处理零衰减或分文档段，padding用恒等转移，不复用这个非法数值路径。

## 执行计数与设计变化

最终v3有108次autograd.grad调用、0优化更新、0语言模型训练。显式入口：minimal52尝试49完成、独立核心49、当前类forward33尝试32完成、独立整块7、原step71尝试69完成、历史forward1拒绝、独立state-update-ref3；另CPU scan替代11。当前类forward中的21次step委派另记，实际step共92尝试90完成，不能把嵌套调用再加成92个语言模型前向。首两轮导入失败没有数值前向。

设计确定隐藏/SSM内宽64（expand1）、H4/P16/N16/G1、卷积4、门后RMS、每头D、FP32 SSM与独立卷积dtype。3层B1两缓存共16896字节，不含注意力KV、权重/激活/分支副本。显式文档清两种状态、padding不变、先校验后产新缓存、统一dt_limit路径。三候选各8节6题，设计/采用清单各8节，6条显示公式与本地链接静态检查通过；首轮链接误把Lab51当独立页，现指向真实910课程，原稿/失败日志留存。

## 保留与直接下一

旧1919缓存、65历史源码、原论文PDF、Lab14572/Lab14699、最新正式90源锁及七候选锁逐项SHA保持。docs/labs无改动。0新论文全文信用、GPU、生成API、依赖安装、模型权重、代理、费用；旧B试听和1503–1514独立审阅不扩范围。无browser/preview启动。

下一直接实现Lab147原创数据/协议/混合模型、核心/完整梯度、文档与padding、缓存拒绝无副作用、训练和生成恢复、答案隔离、独立评分与便携包。随后TurboS/T1正式页与交互下载。HY2.0原始技术全文仍待取得；其他混元、多模态、家族、Datawhale、整书验收公开范围保持。持续私有备份，不公开半成品，不标complete。
''')
ap=R/'research/hunyuan-turbos-code-acceptance-v1.json'
put(ap,{'passed':True,'date':'2026-10-24','parent_commit':parent,'goal':'active','scope':'bounded adopted source and CPU contracts only','formal_content':323,'navigation':7,'CPU_report':rec(D/'cpu-contracts-v3.json'),'execution_summary':rec(D/'execution-summary.json'),'reading':rec(rp),'source_manifest':rec(R/'research/manifests/hunyuan-turbos-code-v1.json'),'drafts':drafts,'preservation':rec(D/'preservation-check.json'),'expected_import_failures':2,'corrected_draft_link_failures':1,'Lab147_implemented':False,'formal_integration':False,'GPU_executed':False,'new_agents':0,'new_dependencies':0,'weights_downloaded':False,'new_full_papers':0,'HY2_full_original_technical_read':False})
note='''
> **最新续作定位（TurboS采用源码与CPU合同完成）**：2026-10-24，Goal active，父9a3aea17。复用Mamba2既有全文/历史源码和Lab51，新固定e9594ce1采用构造及接口；48核心/6整块/4预填充恢复/分支检查通过。详reading/hunyuan-turbos-code-v1.md及hunyuan-turbos-code-acceptance-v1.json，最终cpu-contracts-v3。
>
> **实际范围**：原函数体AST抽取，GPU scan/Norm与形状操作显式CPU替代；不是原生完整包运行。108次autograd求导、0优化更新/语言模型训练。Inf重置NaN、组/D失败先改卷积、dt_limit不同路径、宽1空裁剪与cache dtype已核；两导入失败和错误Lab51链接原件留存。三候选/完整设计/采用清单已更新。
>
> **直接下一与保留**：落实Lab147原创数据、协议、SSM/注意力/MoE、缓存、训练/生成恢复、独立评分/读隔离和包外验收，再正式页/交互。HY2原文及其余家族/多模态/Datawhale/整书范围保持。旧1919缓存/65历史源码/72Lab145/99Lab146/90正式源/七候选锁不变；新25缓存，正式323+7。0GPU/API/依赖/权重/代理/费用/新论文信用，无browser/preview；旧B和旧审阅不扩，持续私有备份，未公开/complete。
>

'''
maintenance=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for name,add in [('HANDOFF.md',note),('research/first-edition-remaining-20261021.md','\n> 2026-10-24续更：TurboS采用Mamba2构造源码/CPU合同完成，48核心/6整块及缓存边界已核，最终cpu-contracts-v3；详reading/hunyuan-turbos-code-v1.md。直接Lab147实现与正式集成；HY2原文及其余整书范围保留。正式323+7，Goal active，持续私有备份，未公开。\n\n')]:
 p=R/name;b=p.read_bytes();i=b.index(b'\n')+1;data=add.encode();p.write_bytes(b[:i]+data+b[i:]);assert p.read_bytes().replace(data,b'',1)==b
p=R/'research/implementation-log.md';b=p.read_bytes();p.write_bytes(b+(('\n\n## 2026-10-24 TurboS采用源码与CPU合同\n'+note).rstrip()+'\n').encode());assert p.read_bytes().startswith(b)
inbox=R/'research/model-source-inbox.json';s=inbox.read_bytes().decode();decoder=json.JSONDecoder();a=s.rfind('{',0,s.index('"family": "混元 Hunyuan"'));old,length=decoder.raw_decode(s[a:]);b=a+length;part=s[a:b]
e=part.rfind('{',0,part.index('"name": "TurboS与后续推理线"'));entry,length=decoder.raw_decode(part[e:]);end=e+length;entry=copy.deepcopy(entry)
entry.update(state='TurboS_T1_primary_and_adopted_Mamba2_source_CPU_contracts_done_Lab147_next',next='直接落实Lab147原创数据/协议/混合模型/缓存与恢复/评分及包外验收，再正式集成；HY2完整原文继续定位。',reading='reading/hunyuan-turbos-code-v1.md',acceptance='hunyuan-turbos-code-acceptance-v1.json',candidates=['hunyuan-turbos-code-v1/'+n for n in ['model-candidate.md','paper-candidate.md','t1-candidate.md']],design='hunyuan-turbos-code-v1/experiment-design.md',adoption_contract='hunyuan-turbos-code-v1/adoption-contract.md',full_adopted_source_read=True,adopted_source_scope='Mamba2 class/SSD minimal and explicitly recorded references; excludes GPU kernels and complete runtime',Lab147_implemented=False,formal_integration=False,model_forward_calls=33,model_forward_scope='adapted random Mamba2 block attempts,32 completed; not language model',execution_summary='hunyuan-turbos-code-v1/execution-summary.json')
nl='\r\n' if '\r\n' in part else '\n'
def fmt(v,indent):
 lines=json.dumps(v,ensure_ascii=False,indent=2).splitlines();return lines[0]+''.join(nl+' '*indent+x for x in lines[1:])
part=part[:e]+fmt(entry,6)+part[end:]
for key,value in [('state','Large_Dense_A13B_formal_done_TurboS_T1_source_done_Lab147_next_HY2_partial_family_incomplete'),('next','落实Lab147和TurboS/T1正式集成；HY2原文续查及其余混元/家族/多模态/Datawhale/整书公开。'),('last_checked','2026-10-24'),('reading_records',old['reading_records']+['reading/hunyuan-turbos-code-v1.md','reading/hunyuan-turbos-code-files-v1.jsonl'])]:
 k=part.rindex('"'+key+'":');v=part.index(':',k)+1
 while part[v].isspace():v+=1
 _,size=decoder.raw_decode(part[v:]);part=part[:v]+fmt(value,4)+part[v+size:]
updated=s[:a]+part+s[b:];new=json.loads(updated);previous=json.loads(s);family=next(x for x in new['families'] if x['family']=='混元 Hunyuan')
assert family['entries'][:2]==old['entries'][:2] and family['entries'][3:]==old['entries'][3:]
assert [x for x in new['families'] if x['family']!='混元 Hunyuan']==[x for x in previous['families'] if x['family']!='混元 Hunyuan']
assert updated[:a]==s[:a] and updated[a+len(part):]==s[b:];inbox.write_bytes(updated.encode())
put(D/'maintenance-preservation.json',{'passed':True,'HANDOFF_and_remaining_insertions_only':True,'implementation_log_append_only':True,'other_Hunyuan_entries_and_families_preserved':True,'outside_Hunyuan_raw_bytes_preserved':True,'files':[{'before':rec(D/'before'/x),'after':rec(R/x)} for x in maintenance]})
lock=[D/n for n in ['model-candidate.md','paper-candidate.md','t1-candidate.md','experiment-design.md','adoption-contract.md','draft-check.json','cpu-contracts-v3.json','check-cpu-contracts.py','execution-summary.json','preservation-check.json','cache-file-index.json','historical-source-lock.json','version-map.json']]+[ap,rp,lp,R/'research/manifests/hunyuan-turbos-code-v1.json']
put(D/'final-draft-source-lock.json',[rec(p) for p in lock]);print({'passed':True,'source_lock':len(lock),'new_cache':len(cache),'old_cache':n,'goal':'active','Lab147_implemented':False})
