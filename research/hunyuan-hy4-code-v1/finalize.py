from pathlib import Path
import json,hashlib,subprocess,copy
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def put(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']
for name in ['acquire-code-v1','acquire-boundaries-v1','acquire-mapping-v1','acquire-config-boundary-v1','core-v1','mechanisms-v2','mapping-v1','index-v1','tokenizers-v1','config-boundary-v1','candidates-v2','reading-v1','preservation-v1']:assert read(D/(name+'.status.json'))['exit_code']==0,name
assert read(D/'mechanisms-v1.status.json')['exit_code']==1
checks={n:read(D/(n+'.json')) for n in ['cpu-core-v1','mechanism-check-v2','checkpoint-index-v1','checkpoint-mapping-v1','tokenizer-check-v1','config-boundary-v1','candidate-check-v2','reading-totals','execution-accounting','preservation-check']};assert all(x['passed'] for x in checks.values())
assert checks['cpu-core-v1']['check_count']==66 and checks['mechanism-check-v2']['check_count']==18 and checks['candidate-check-v2']['strict_display_formulas']==13
for row in checks['candidate-check-v2']['files']:assert rec(R/row['path'])['sha256']==row['sha256']
fixed=['model-candidate.md','paper-candidate.md','experiment-design.md','adoption-next.md','cpu-core-v1.json','mechanism-check-v2.json','checkpoint-index-v1.json','checkpoint-mapping-v1.json','tokenizer-check-v1.json','config-boundary-v1.json','execution-accounting.json','reading-totals.json'];lock=[rec(D/n) for n in fixed];put(D/'final-draft-source-lock.json',lock)
cache=read(D/'cache-file-index.json');assert len(cache)==20
for row in cache:assert rec(R/row['path'])['sha256']==row['sha256']
sources=read(D/'acquisition-code.json')['sources']
for n in ['acquisition-boundaries.json','acquisition-mapping.json','acquisition-config-boundary.json']:sources+=read(D/n)
for row in sources:assert row.get('status')==200 and rec(R/row['path'])['sha256']==row['sha256']
put(R/'research/manifests/hunyuan-hy4-code-v1.json',{'date':'2026-10-24','parent_commit':parent,'repository':'huggingface/transformers','revision':read(D/'acquisition-code.json')['revision'],'checkpoints':read(D/'acquisition-code.json')['checkpoints'],'source_records':sources,'cache_index':rec(D/'cache-file-index.json'),'reading_ledger':rec(R/'research/reading/hunyuan-hy4-code-files-v1.jsonl'),'source_lock':lock,'reading_is_not_acquisition_status':True,'weights_downloaded':False,'framework_installed':False,'AST_execution_scope':'Specific original bodies with removed dispatch decorators/annotations, original eager registry/config/cache dispatcher and initialization; not native full model/package','source_copyright':'Tencent/HuggingFace Apache2.0 headers retained in ignored snapshots; test/reference code original; future derived Lab must preserve attribution/changes/license'})
report=f'''# Hy4采用实现：缓存、iHC、词表与CPU合同

2026-10-24，父{parent}，Goal active。上一批primary已私有push且本批开始干净，属于progress。本批固定HF50e35cc0采用实现，修订两候选及Lab149设计v3；正式330内容+7导航不变，没有修改docs/labs或实施Lab149。

## 真实阅读范围

configuration/modeling/modular/init、模型使用页、模型专用tests共6文件全文已读，长文件按连续分段无截断。动态缓存、loss、Hy4的12条名称映射、旧层名迁移按逐文件台账范围读，未宣称全框架。源LICENSE只读前15行及代码许可头，slow-tokenizer转换器仅缓存未读。词表结构、12个选定附加项与权重索引采用名称已看；120000基础词/119744合并/832附加项不是逐项通读。

20缓存含16新取得源与4同字节旧配置/模板副本，逐文件20记录保留未读/局部/重复身份。BF16与FP8真实词表同字节。IndexCache和primary阅读沿用，0新增论文/Datawhale/图片阅读。官方iHC文章403与HY2缺口不因代码采用而补成文章全文。

## 源码明确的计算

配置post_init把KV头改为Q头、head_dim指向旋转部分；父配置将旧deepseek_sparse_attention迁为indexed_attention。默认类34层/H2816/16索引头与发布78/H6144/32不同。MLA先缓存压缩latent512及旋转键64，再展开整个历史K/V。eager完整算分数矩阵再掩码，不能从索引稀疏推内核加速。sink进入分母但无值，读出后乘元素sigmoid门。

索引键LayerNorm、尾部RoPE，点积ReLU后乘有符号头权重及缩放；不是softplus。forward为no_grad，未自动有KL训练。topk按总缓存长取，可能含masked占位；主注意力再次屏蔽。返回int32位置与旧类注释的additive mask不同，并列无稳定序声明。

iHC先线性混合乘整体逆RMS，再独立sigmoid加epsilon产生pre/post；pre无softmax/和归一化，post有magnitude2。读入加权和，子层输出经post加回恒等四流，最终另有动态门汇合。门与残差FP32；scale .01/pre base−log3/post base0。源文档Independent与官方identity、IndexShare与论文IndexCache名称差异保留。原生HF不执行MTP，忽略其权重。专家gate只上限、up双侧clamp，共享Dense不限幅；源码并未按文档说法在limit<=0禁用。

## 实际检查与边界

66核心检查通过，6次autograd、8个有限差分目标、8次原创三层F/S/F驱动；真实动态缓存层体参与分块/恢复。另18机制检查含逐元素独立索引评分、iHC门与dtype、meta形状核算；5个旧层名迁移检查。这里只移除框架分派装饰器/类型注解、保留torch.no_grad，使用原创配置、受控初始化、eager注册器及外层缓存驱动，不是完整HF5.x原生执行。

float掩码路径因果、未来扰动与批隔离、压缩KV及索引缓存恢复通过；手工传bool mask给eager却会漏屏蔽，此结论限定手工调用，不宣称正常框架float路径受影响。S层缺donor时在cache追加后才抛错；教学实现应先验再写或丢弃失败状态。全ignore交叉熵均值NaN，不能假装有有效监督。零clamp使路由专家输出零，非禁用；这些实际反例与通过合同一起保留。

meta只建立形状，得到主可训练参数769907389085，独立公式同值；另19712路由bias缓冲，MTP不计。12规则按顺序重命名后1979BF16主状态名完全匹配，FP8含同1979基础名及820额外量化名，无碰撞；这是名称/形状，不是读取发布张量或执行量化加载。权重索引分别2006/2838条、131/130分片，MTP27/39条。

真实词表24协议边界、16往返、32模板输入（16成功16预期拒绝）及12附加边界通过。重复助手ID导致重复/遗漏回复、BF16/FP8重试EOS差异在兼容封装复现。现有Transformers4.57.3/Tokenizers0.22.1显式PreTrainedTokenizerFast加载，TokenizersBackend类型警告原样保留，不冒称5.x原生加载。附加标记special=false与结构EOS=true分开；服务解析/ID验证/完整生成仍未跑。

## 修订与保持

两候选各8节6题，设计8节；13展示公式及本地链接通过。设计v3使用signed索引分数、sink/读后门、iHC式sigmoid读写和动态末端汇合，替换v2 softmax/人为流偏移/平均；原primary版本仍保留。稳定有效top-k、可微KL训练分支属于原创明确选择，不冒称上游行为。四选六编号避免永远缺P4捷径，主KL0.1和0消融分开，六层Dense实验不复刻全Hy4 MoE/MTP。

mechanisms-v1误从配置顶层读rope_theta而失败；原脚本/日志留存，v2读已有nested rope_parameters后通过。v1失败前的1索引/1旋转/2HC/2逆RMS调用按到达行推导，未冒称捕获记录；与实际core/v2计数分别存execution-accounting。两次文本patch因末尾半段上下文不匹配原子失败，检查文件未改后按完整段重试；configuration_utils宽rg截断后采用范围重读。没有原结果覆盖。

2532旧缓存、65历史源、四Lab72/99/105/137文件、16候选锁、140最新正式源与32本地张量核SHA不变。0优化更新/GPU/大模型权重/生成API/依赖安装/新代理/费用，无browser/preview。原B听核和1503–1514审阅授权不扩用。

下一直接按adoption-next.md实现Lab149核心与完整CPU流程，继而三正式页/交互/本地验收，再相关混元多模态、其他家族、Datawhale真实阅读与整书验收公开。没有将未采用训练/服务框架全面审计作为原创Lab前置。持续私有commit/push，家族及Goal均未complete。
'''
p=R/'research/reading/hunyuan-hy4-code-v1.md';assert not p.exists();p.write_text(report,encoding='utf8',newline='\n')
accept={'date':'2026-10-24','parent_commit':parent,'passed_bounded_adoption_acceptance':True,'goal':'active','formal_content':330,'navigation':7,'formal_integration':False,'Lab149_implemented':False,'design_version':3,'candidate_sections_each':8,'answers_each':6,'strict_formulas':13,'full_new_files':6,'reading_records':20,'core_checks':66,'mechanism_checks':18,'config_remap_checks':5,'actual_autograd_calls':6,'finite_difference_objectives':8,'original_three_block_driver_calls':8,'captured_source_calls':rec(D/'execution-accounting.json'),'tokenizer_template_cases':32,'tokenizer_template_success':16,'tokenizer_expected_rejections':16,'tokenizer_extra_cases':12,'meta_only_main_parameters':769907389085,'native_full_model_or_service_run':False,'checkpoint_weights_read':False,'optimizer_updates':0,'GPU_calls':0,'new_dependency_install':False,'new_agents':0,'fees':0,'new_Datawhale_credit':0,'new_paper_credit':0,'old_cache_unchanged':2532,'new_cache_files':20,'whole_book_complete':False,'family_complete':False,'public_release':False,'evidence':{k:rec(D/(k+'.json')) for k in checks},'next':'hunyuan-hy4-code-v1/adoption-next.md'};put(R/'research/hunyuan-hy4-code-acceptance-v1.json',accept)
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes(),name
note='''
> **最新续作定位（Hy4采用算子与词表本批完成）**：2026-10-24，Goal active，父eb1be859。固定HF50e35cc0主干/config/modular/专用tests全文，缓存/loss/重命名/迁移按范围读；两候选与Lab149设计v3修订。详reading/hunyuan-hy4-code-v1.md及hunyuan-hy4-code-acceptance-v1.json，正式330+7，无Lab149实现。
>
> **实际检查**：66核心/18机制/5迁移，6autograd/8差分目标/8三层driver，0优化。压缩缓存+F/S复用、signed评分、sink及iHC非归一sigmoid已核；手工bool mask与缺donor后写cache边界保留。真实词表24边界/16往返/32模板16成功16拒绝、12附加；meta769907389085主参数/1979状态名映射，非发布权重或全模型运行。
>
> **直接下一与保持**：按hunyuan-hy4-code-v1/adoption-next.md直接实现Lab149核心→完整CPU恢复/评分/包外→三正式页。v3采用iHC式门/sink，教学稳定top-k与KL明示差异；mechanisms-v1字段错读原件保留、v2通过。旧2532缓存/65历史/四Lab72,99,105,137/16候选锁/140正式源/32张量不变，新20缓存。0GPU/API/权重/依赖/代理/费用，无browser/preview；旧B/审阅不扩，其他混元/家族/多模态/Datawhale/整书公开继续，私有备份，未complete。
>

'''
insertions=[]
for name,addition in [('HANDOFF.md',note),('research/first-edition-remaining-20261021.md','\n> 2026-10-24续更：Hy4采用源码/真实词表与CPU算子合同已成，Lab149设计v3改为iHC式读写/signed索引/sink；正式330+7不变。下一直接Lab149实现→完整流程→正式集成，其他家族/多模态/Datawhale/整书验收公开保持。见reading/hunyuan-hy4-code-v1.md；Goal active。\n\n')]:
 p=R/name;b=p.read_bytes();i=b.index(b'\n')+1;a=addition.encode();p.write_bytes(b[:i]+a+b[i:]);assert p.read_bytes().replace(a,b'',1)==b;insertions.append({'path':name,'addition':addition})
p=R/'research/implementation-log.md';b=p.read_bytes();p.write_bytes(b+('\n\n## 2026-10-24 Hy4采用算子与词表\n'+note).rstrip().encode()+b'\n');assert p.read_bytes().startswith(b)
inbox=R/'research/model-source-inbox.json';s=inbox.read_bytes().decode();decoder=json.JSONDecoder();start=s.rfind('{',0,s.index('"family": "混元 Hunyuan"'));old,n=decoder.raw_decode(s[start:]);end=start+n;part=s[start:end];a=part.rfind('{',0,part.index('"name": "Hy3与Hy4"'));entry,z=decoder.raw_decode(part[a:]);b=a+z;entry=copy.deepcopy(entry)
for src in entry['sources']:
 if src['name']=='Hy4-preview':src['reading']='fixed_primary_materials_and_HF_main_code_full_selected_cache_loss_mapping_recorded'
entry['state']='Hy3_formal_Lab148_done_Hy4_HF_code_tokenizers_CPU_contracts_done_Lab149_next';entry['next']='按hunyuan-hy4-code-v1/adoption-next.md直接落实Lab149核心/完整CPU流程和Hy4正式页，其他混元多模态继续。'
v=entry['Hy4'];v.update(primary_reading=v['reading'],primary_acceptance=v['acceptance'],reading='reading/hunyuan-hy4-code-v1.md',acceptance='hunyuan-hy4-code-acceptance-v1.json',candidates=['hunyuan-hy4-code-v1/model-candidate.md','hunyuan-hy4-code-v1/paper-candidate.md'],design='hunyuan-hy4-code-v1/experiment-design.md',design_version=3,adopted_native_source_full_read=True,full_framework_read=False,cache_reading='selected classes/methods',core_checks=66,mechanism_checks=18,actual_autograd_calls=6,optimizer_updates=0,native_full_model_or_service_run=False,captured_source_calls='hunyuan-hy4-code-v1/execution-accounting.json',neural_calls='source blocks only; nested captured and failed-run-derived counters separate',tokenizer_loader='existing4.57.3 PreTrainedTokenizerFast explicit, not5.x TokenizersBackend')
nl='\r\n' if '\r\n' in part else '\n'
def fmt(v,indent):
 lines=json.dumps(v,ensure_ascii=False,indent=2).splitlines();return lines[0]+''.join(nl+' '*indent+x for x in lines[1:])
part=part[:a]+fmt(entry,6)+part[b:]
for key,value in [('state','Large_Dense_A13B_TurboS_T1_Hy3_formal_Hy4_adopted_code_done_family_incomplete'),('next','直接实现Lab149并正式集成Hy4；HY2缺口、混元相关多模态、其余家族/Datawhale/整书验收公开继续。'),('last_checked','2026-10-24'),('reading_records',old['reading_records']+['reading/hunyuan-hy4-code-v1.md','reading/hunyuan-hy4-code-files-v1.jsonl'])]:
 k=part.rindex('"'+key+'":');vstart=part.index(':',k)+1
 while part[vstart].isspace():vstart+=1
 _,vend=decoder.raw_decode(part[vstart:]);part=part[:vstart]+fmt(value,4)+part[vstart+vend:]
updated=s[:start]+part+s[end:];new=json.loads(updated);prev=json.loads(s);family=next(x for x in new['families'] if x['family']=='混元 Hunyuan')
assert [x for x in family['entries'] if x['name']!='Hy3与Hy4']==[x for x in old['entries'] if x['name']!='Hy3与Hy4'];assert [x for x in new['families'] if x['family']!='混元 Hunyuan']==[x for x in prev['families'] if x['family']!='混元 Hunyuan'];assert updated[:start]==s[:start] and updated[start+len(part):]==s[end:];inbox.write_bytes(updated.encode())
put(D/'maintenance-preservation.json',{'passed':True,'first_LF_insertions_only':insertions,'log_append_only':True,'other_families_and_entries_unchanged':True,'Hy3_existing_formal_fields_preserved':True,'outside_Hunyuan_raw_bytes_unchanged':True,'files':[{'before':rec(D/'before'/p),'after':rec(R/p)} for p in maintenance]})
print({'passed':True,'source_records':len(sources),'cache_files':20,'source_lock':len(lock),'formal':330,'goal':'active'})
