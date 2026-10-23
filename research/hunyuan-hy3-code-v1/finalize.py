from pathlib import Path
import json,hashlib,subprocess,copy
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def put(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']
for n in ['acquire-inventory','acquire-code','tokenizer-v1','index-v1','core-v1','training-boundaries-v1','candidates-v1','reading-v1','preservation-v1']:assert read(D/(n+'.status.json'))['exit_code']==0,n
checks={n:read(D/(n+'.json')) for n in ['tokenizer-check-v1','checkpoint-index-v1','cpu-core-v1','training-boundaries-v1','candidate-check-v1','preservation-check']}
for c in checks.values():assert c['passed']
assert checks['cpu-core-v1']['checks_count']==88 and checks['cpu-core-v1']['optimizer_updates']==0
assert len(checks['tokenizer-check-v1']['runtime_template_cases'])==40
assert len(checks['training-boundaries-v1']['cases'])==19
for row in checks['candidate-check-v1']['files']:assert rec(R/row['path'])['sha256']==row['sha256']
fixed=['model-candidate.md','paper-candidate.md','experiment-design.md','adoption-next.md','tokenizer-check-v1.json','checkpoint-index-v1.json','cpu-core-v1.json','training-boundaries-v1.json']
put(D/'final-draft-source-lock.json',[rec(D/n) for n in fixed]);cache=read(D/'cache-file-index.json');identities=read(D/'acquisition-inventory.json')
sources=identities['sources']+read(D/'acquisition-code.json')+read(D/'acquisition-proposer.json')
for row in sources:assert row.get('status')==200 and rec(R/row['path'])['sha256']==row['sha256'],row
put(R/'research/manifests/hunyuan-hy3-code-v1.json',{'date':'2026-10-24','parent_commit':parent,'repository_identities':identities['repositories'],'HF_identities':identities['hf'],'source_records':sources,'cache_index':rec(D/'cache-file-index.json'),'reading_ledger':rec(R/'research/reading/hunyuan-hy3-code-files-v1.jsonl'),'source_lock':[rec(D/n) for n in fixed],'scope':'Public code/tokenizer/index metadata; no tensor shards; AST body execution and CPU adapters explicit','dependencies_installed':False,'upstream_weights_downloaded':False,'reading_is_not_download_status':True})
report=f'''# Hy3采用骨干、分词与训练数据边界

2026-10-24，父{parent}，Goal active；上一轮原文与设计属实质进展。本轮完成可审查的源码/分词/CPU边界批次，修订两个8节6题候选与Lab148完整8节设计。正式仍327内容+7导航，没有修改docs/labs或公开站点。

## 固定版本与实际阅读

Transformers v5.6.0固定3e80155a968c1080f11b2710e8b31741ac5ab0ed；vLLM当前快照固定1a1540480dd202a14067cac3eb5c2449f6fd38ef，不能反推发布当天服务实现。四HF提交继承前批。源码/元数据获取{len(sources)}条，新缓存{len(cache)}文件包含分词器复制及合成模板优先级夹具，不是{len(cache)}份通读材料。

27条具体阅读记录见hunyuan-hy3-code-files-v1.jsonl。完整读生成模型/config/modular、固定模型文档与测试文件；vLLM主模型/MTP、推理和工具解析器全文，eagle适配与另一路MTP worker适配全文；propose仅511–780、speculative配置和tokenizer加载/模板路径按精确范围。正式微调中文指南、DeepSpeed train.py/train.sh、LLaMA-Factory小模板注册文件全文已读。模型测试文件只读未运行。

四tokenizer.json实际加载并只检查选定条目/往返，不把120000基础项逐项标已读。四索引全键程序统计，人工查看采用MTP键；无权重形状/dtype/数值读取。Base generate_config.json全文读。两大训练补丁、剩余中英指南、HF缓存/mask工具、解析器测试/registry等仍未读，明确列在adoption-next.md。0新增完整论文或Datawhale信用，整个框架、服务或家族没有完成。

## 证据所支持的结论

骨干显式head_dim、QK逐头RMSNorm在RoPE前；路由sigmoid+bias仅用于TopK选择，混合权重用无偏置分数、选中归一化后乘2.826，另加共享专家。HF偏置为buffer，没有前向更新。默认配置131072/combineTrue与发布配置262144/combineFalse不同；部分旧配置开关并不在这份forward中分支。不能凭配置名宣称已实现某个动态行为。

HF5.6.0明确不支持MTP，忽略第80层加载项；vLLM有独立MTP类，按step modulo layer_count复用一层，propose后步吃前候选和草稿表示。拼接[下一嵌入,前表示]，末端RMSNorm，输出权重来自主lm_head；位置0会原地清零传入embedding。完整目标验证、拒绝采样、调度及KV裁剪尚未整链核查，Spy调用不冒充神经MTP执行。

四分词器基础120000/总120818，与模型矩阵行120832不同；48选定边界编码和28往返通过。正式<think>拆3个普通词元，带opensource后才是120029。Base EOS120020，指令120025；Base生成文件名为generate_config.json，不能视为自动加载generation_config的证据。40模板输入32成功8预期拒绝，成功时文本渲染后编码与直接tokenize一致；另4工具arguments案例、外置覆盖内嵌及显式模板优先的合成夹具。全部离线本地文件，实际runtime Transformers4.57.3/tokenizers0.22.1/Jinja3.1.6，HF5.6.0路径另以源码阅读支持，没有冒称该整包实跑。

三份BF16索引各47138键/第80层593键；preview112分片、Base与formal99。FP8140432键/第80层1759键、101分片；额外scale不是新增网络层。BF16 metadata total_size597572342272是作者索引声明，不是实测磁盘/参数数。三个实际索引按训练脚本专家完成判据重放，提前完成0组；没有将潜在分片边界写成这些检查点已损坏。

正式微调中文默认慢思考说明与实际模板/脚本no_think冲突。LLaMA-Factory小模板硬编码预览拼写；尚未读大补丁，不宣称整套集成必然失败。vLLM输出解析器会把参数转成JSON字符串、流式生成ID，模板输入仍要求映射；外层字符串解析与工具响应关联待核。

## 实际CPU检查与反例

check-core.py抽取12个HF类/函数及3个vLLM方法，保留计算体，去可选kernel和动态RoPE装饰器，仅测default/eager；GradientCheckpointingLayer替成nn.Module，原生缓存换为原创append/clone/crop，三层执行器为本批组装。三组显式Q宽不同于H的小配置通过88检查，含独立逐头注意力和逐token/专家参考、全部参与参数与输入梯度、因果前缀/同批隔离、逐词元/分块/分支/回退、路由偏置只影响选择、MTP调度Spy及权重名/QKV重排。12次autograd调用、41次三层执行器调用；这些计数不是全部子模块forward的总次数。0优化更新，未运行完整HF/vLLM整包、MTP神经块或原检查点。

check-training-boundaries.py只抽取SFTDataset，不导入DeepSpeed或执行训练。19个受控案例记录原始失败：六个正常预览/正式输入在当前runtime因不存在的assistant6124c78e回退标记触发AttributeError。显式诊断适配仅设置assistant_token为120007对应拼写，修正后六例有有效监督；两个截断例非空但零监督；两个用户同形标签例把MISLABEL划入标签；正式非法effort进入回退再TypeError；空消息preview返回占位、formal回退TypeError。日志和错误保留，characterization passed表示这些边界复现符合检查，绝不是训练流程通过或学习效果。结果限定固定函数+实际runtime，不推广到所有软件版本。

## 原创设计变更与保留

Lab148明确监督从消息结构产生、正文同形字符串保持普通字节；编码失败和零主分母拒绝而非占位。QKnorm顺序/路由scale2.826/末端norm、MTP[embedding,h]拼接、共享输出、位置t+1、EOS监督域和辅助梯度写清。两步预测用前草稿表示，主与草稿缓存独立。已有骨干检查不能替代即将实现的原创四层/单MTP验收；Lab148仍只有完整设计，无新数据包/训练/性能结果。

7展示公式严格KaTeX和12本地链接通过。2197旧缓存、65历史Mamba源、Lab145/146/147的72/99/105文件、14本地张量、十一旧候选锁、136最新正式源SHA不变。新八文件候选锁保存。0依赖安装、上游权重/GPU/生成API/新代理/云费用、browser/preview。旧B听核和旧1503–1514审阅授权不扩用。

一次长源码输出截断后按遗漏片段补读；一次同路径delete/add补丁被工具拒绝，未改文件，改用普通update后成功。进度曾把40输入的双接口调用口误成80组，随后立即更正；正式产物一律40组。未执行上游安装/SSH/训练说明。下一按adoption-next.md核剩余必要训练与服务边界，再落实Lab148、正式集成；HY2缺口/Hy4/其余家族多模态/Datawhale/整书验收公开保持，持续私有备份，Goal active。
'''
p=R/'research/reading/hunyuan-hy3-code-v1.md';assert not p.exists();p.write_text(report,encoding='utf8',newline='\n')
accept={'date':'2026-10-24','parent_commit':parent,'passed_bounded_source_contract_acceptance':True,'goal':'active','formal_content':327,'navigation':7,'formal_integration':False,'Lab148_implemented':False,'actual_file_reading_records':27,'new_paper_credit':0,'new_Datawhale_credit':0,'actual_tokenizer_variants':4,'boundary_encodings':48,'roundtrips':28,'runtime_template_inputs':40,'template_success':32,'template_expected_rejections':8,'tool_argument_cases':4,'cpu_checks':88,'autograd_calls':12,'three_layer_executor_calls':41,'upstream_dataset_characterizations':19,'optimizer_updates':0,'native_full_model_or_service_run':False,'MTP_neural_execution':False,'strict_formulas':7,'old_cache_unchanged':2197,'new_cache_files':len(cache),'source_records':len(sources),'dependency_installs':0,'upstream_weights_downloaded':0,'GPU_executed':False,'generation_API_calls':0,'new_agents':0,'fees':0,'browser_preview_started':False,'whole_book_complete':False,'family_complete':False,'public_release':False,'evidence':{n:rec(D/(n+'.json')) for n in checks},'actual_reading':rec(R/'research/reading/hunyuan-hy3-code-files-v1.jsonl'),'next':'hunyuan-hy3-code-v1/adoption-next.md'}
put(R/'research/hunyuan-hy3-code-acceptance-v1.json',accept)
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes(),name
note=f'''
> **最新续作定位（Hy3采用骨干与分词合同本批完成）**：2026-10-24，Goal active，父b07c8349。固定HF5.6.0与vLLM Hy3主/MTP/解析器、正式微调中文和DS脚本按台账已读；两候选与Lab148完整设计修订。详reading/hunyuan-hy3-code-v1.md及hunyuan-hy3-code-acceptance-v1.json，正式327+7不变。
>
> **实际检查**：四分词器48边界/28往返/40模板32成功8预期拒绝；88骨干CPU检查、12求导/41三层执行器调用/0更新，19训练数据反例。HF5.6不执行MTP；vLLM单层递推复用。BaseEOS120020、指令120025，词表120000/120818/模型120832分开。AST抽取与原创缓存适配，非原生完整模型/服务，未跑MTP神经块。
>
> **直接下一与保留**：按hunyuan-hy3-code-v1/adoption-next.md核必要剩余训练补丁/指南、RL单位与服务外层→原创Lab148完整实现→正式页。2197缓存/65历史源/72Lab145/99Lab146/105Lab147/136正式源/十一旧候选锁/14本地张量不变；新{len(cache)}缓存和八文件候选锁。无上游权重/依赖/GPU/API/代理/费用/browser/preview；旧B/旧审阅不扩，HY2/Hy4及其余家族、多模态、Datawhale/整书范围继续，私有备份，未公开/complete。
>

'''
for name,addition in [('HANDOFF.md',note),('research/first-edition-remaining-20261021.md','\n> 2026-10-24续更：Hy3采用骨干/分词合同与训练数据反例完成，88CPU检查/19数据案例，完整模型/服务和Lab148仍未实现；下一按hunyuan-hy3-code-v1/adoption-next.md。正式327+7，全部家族/阅读/整书验收公开范围保持，Goal active。\n\n')]:
 p=R/name;b=p.read_bytes();i=b.index(b'\n')+1;a=addition.encode();p.write_bytes(b[:i]+a+b[i:]);assert p.read_bytes().replace(a,b'',1)==b
p=R/'research/implementation-log.md';b=p.read_bytes();p.write_bytes(b+('\n\n## 2026-10-24 Hy3采用骨干与分词合同\n'+note).rstrip().encode()+b'\n');assert p.read_bytes().startswith(b)
inbox=R/'research/model-source-inbox.json';s=inbox.read_bytes().decode();decoder=json.JSONDecoder();start=s.rfind('{',0,s.index('"family": "混元 Hunyuan"'));old,n=decoder.raw_decode(s[start:]);end=start+n;part=s[start:end];a=part.rfind('{',0,part.index('"name": "Hy3与Hy4"'));entry,z=decoder.raw_decode(part[a:]);b=a+z;entry=copy.deepcopy(entry)
entry.update(state='Hy3_adopted_backbone_tokenizer_contracts_done_Lab148_and_remaining_paths_next_Hy4_partial',next='按hunyuan-hy3-code-v1/adoption-next.md核剩余必要训练/服务/RL边界，再Lab148实现及正式集成；Hy4完整材料另续。',reading='reading/hunyuan-hy3-code-v1.md',acceptance='hunyuan-hy3-code-acceptance-v1.json',candidates=['hunyuan-hy3-code-v1/model-candidate.md','hunyuan-hy3-code-v1/paper-candidate.md'],design='hunyuan-hy3-code-v1/experiment-design.md',formal_integration=False,Lab148_implemented=False,full_adopted_model_code_read=False,HF56_Hy3_model_source_full_read=True,vLLM_Hy3_model_MTP_sources_full_read=True,full_Hy4_materials_read=False,model_forward_calls=None,model_forward_count_scope='41 original three-layer executor calls plus isolated core checks; not full-model runtime',CPU_core_checks=88,autograd_calls=12,optimizer_updates=0,tokenizer_template_inputs=40,training_dataset_characterizations=19,native_full_model_or_service_run=False,GPU_executed=False)
nl='\r\n' if '\r\n' in part else '\n'
def fmt(v,indent):
 lines=json.dumps(v,ensure_ascii=False,indent=2).splitlines();return lines[0]+''.join(nl+' '*indent+x for x in lines[1:])
part=part[:a]+fmt(entry,6)+part[b:]
for key,value in [('state','Large_Dense_A13B_TurboS_T1_formal_Hy3_source_contracts_done_family_incomplete'),('next','Hy3剩余必要采用边界与Lab148实现/正式集成；HY2原文、Hy4及相关多模态、其他家族、Datawhale与整书验收公开保持。'),('last_checked','2026-10-24'),('reading_records',old['reading_records']+['reading/hunyuan-hy3-code-v1.md','reading/hunyuan-hy3-code-files-v1.jsonl'])]:
 k=part.rindex('"'+key+'":');vstart=part.index(':',k)+1
 while part[vstart].isspace():vstart+=1
 _,vend=decoder.raw_decode(part[vstart:]);part=part[:vstart]+fmt(value,4)+part[vstart+vend:]
updated=s[:start]+part+s[end:];new=json.loads(updated);prev=json.loads(s);family=next(x for x in new['families'] if x['family']=='混元 Hunyuan')
assert family['entries'][:3]==old['entries'][:3] and family['entries'][4:]==old['entries'][4:]
assert [x for x in new['families'] if x['family']!='混元 Hunyuan']==[x for x in prev['families'] if x['family']!='混元 Hunyuan']
assert updated[:start]==s[:start] and updated[start+len(part):]==s[end:];inbox.write_bytes(updated.encode())
put(D/'maintenance-preservation.json',{'passed':True,'first_LF_insertions_only':True,'log_append_only':True,'other_families_and_entries_unchanged':True,'outside_Hunyuan_raw_bytes_unchanged':True,'files':[{'before':rec(D/'before'/p),'after':rec(R/p)} for p in maintenance]})
print({'passed':True,'source_records':len(sources),'new_cache':len(cache),'source_lock':len(fixed),'formal':327,'goal':'active'})
