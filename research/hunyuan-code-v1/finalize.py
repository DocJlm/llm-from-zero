from pathlib import Path
import json,hashlib,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-code-v1'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']
labels=['acquire-v1','pristine-v1','model-v2','tokenizer-v2','keynorm-v1','acquire-training-v1','reading-v1','summary-v1','draft-v1']
for label in labels:assert read(D/(label+'.status.json'))['exit_code']==0
for label in ['model-v1','tokenizer-v1']:assert read(D/(label+'.status.json'))['exit_code']==1
manifest=read(R/'research/manifests/hunyuan-code-v1.json');assert len(manifest['sources'])==20 and all(x.get('status')==200 for x in manifest['sources'])
for row in manifest['sources']:assert sha(R/row['path'])==row['sha256']
summary=read(D/'execution-summary.json');model=read(D/'model-check-v2.json');token=read(D/'tokenizer-check-v2.json');key=read(D/'keynorm-check.json');draft=read(D/'draft-check.json');dedup=read(D/'source-deduplication.json')
assert all(x['passed'] for x in [summary,model,token,key,draft]);assert draft['strict_display_formulas']==8 and len(draft['files'])==3
assert token['pristine_initialized'] and len(model['checks'])==8 and len(token['checks'])==5
assert len(dedup['code_bodies'])==6 and len({r['sha256'] for r in dedup['vocab_files']})==1
assert read(D/'pristine-result.json')['failure']['class']=='AttributeError'
assert summary['counts_all_attempts_including_failures']['root_model_forward_attempts']==31 and summary['counts_all_attempts_including_failures']['root_model_forward_completed']==29
for row in draft['files']:assert sha(R/row['path'])==row['sha256']
records=[json.loads(line) for line in (R/'research/reading/hunyuan-large-code-files-v1.jsonl').read_bytes().splitlines()]
for row in records:assert sha(R/row['path'])==row['sha256']
prior=read(R/'research/proof-population-core-v1/preservation-check.json')['old_cache'];count=0
for group in prior:
 rows=read(R/'research'/group['batch']/'cache-file-index.json')
 for row in rows:assert sha(R/row['path'])==row['sha256']
 count+=len(rows)
assert count==1300
intake=read(R/'research/hunyuan-intake-v1/cache-file-index.json');assert len(intake)==100
for row in intake:assert sha(R/row['path'])==row['sha256']
for row in read(R/'research/hunyuan-intake-v1/final-draft-source-lock.json'):assert sha(R/row['path'])==row['sha256']
formal=read(R/'research/hunyuan-intake-v1/minimax-scope-check.json')['source_files'];assert len(formal)==623
for row in formal:assert sha(R/row['path'])==row['sha256']
for row in read(R/'research/proof-population-online-v1/lab-file-index.json'):assert sha(R/row['path'])==row['sha256']
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','docs','labs'],cwd=R).strip()
cache=[rec(p) for p in sorted(C.rglob('*')) if p.is_file()];assert len(cache)==20
reading=f'''# Hunyuan-Large：固定源码与CPU合同检查

2026-10-23，父{parent}，Goal active。上一轮原文阅读/设计已push，属于progress。本批补齐采用源码，运行有限CPU诊断，更新模型候选、新增带读候选及完整Lab145设计；尚无Lab145便携实现或正式集成，正式316+7不变。

## 真实阅读和去重

固定Git源码沿用{manifest['github_commit']}，HF沿用{manifest['hf_commit']}。本批补读modeling1114行，与前批601行合1715行完整；train补1–230，与前批231–381合381行完整。tokenization343行、test35行、train.sh、examples123行含保存日志、社区LICENSE77行/Notice78行全读。上游正文中的下载/SSH/服务命令没有执行；示例历史日志不是本书结果。

新增20源均200并锁SHA：Git词表、HF三个变体各词表/模型代码/分词代码/模板/生成配置、旧版Cache源码/当前缓存说明、两训练依赖配置。HF三份模型和分词代码共6份AST与已读Git主体一致，只许可头/空行有差异，去重映射不新增6次全文信用。四字典同字节，机器遍历不当人工逐token通读。

Transformers4.41.2缓存只读/执行Cache和DynamicCache前188行，Sink/Static不读不执行。4.57.3官方缓存说明全文读，当前安装Trainer仅读1210–1325接口/默认分组部分，不称完整Trainer审计。逐文件{len(records)}记录见hunyuan-large-code-files-v1.jsonl；旧18页/10原图不重复计。没有新Datawhale信用。

## 原样失败与兼容范围

既有环境Python3.13.7、CPUtorch2.9.1、Transformers4.57.3、tiktoken0.12，无新安装。原样小模型138080参数导入/构造/无缓存前向成功，有缓存失败于get_usable_length缺失。保留原错误、完整栈和运行终态；捕获脚本退出0只表示记录成功，不表示缓存通过。

后续仅把已读官方4.41.2 Cache/DynamicCache类绑定到诊断进程中的模型模块，仍使用当前4.57.3其他工具，故不是完整原依赖环境复现。Hunyuan源文件始终未改。当前GenerationMixin警告保留，没有调用generate或下载权重。

## 缓存、路由和损失的实际结果

最终model-v2八组通过。相同权重eager/SDPA最大logits差8.94e-8；各自全序列与3位置预填充再逐词至6位置最大差7.83e-8/7.45e-8，缓存保存恢复后下一步完全相同。显式mask/position的左padding对照差0。

FP32/batch1/4层/2KV头/8头维，预填充3位置张量1536B、唯一storage1152B（6块）；第4位置起8块分配，6位置3072B，未达到两组理想1536B。只是缓存张量口径，不是RSS/显存峰值。另把第二层key_norm权重人为乘1.25，成对K不相等、V仍相等，logits改变0.01359；受控改参数不是训练。共享原始投影不保证经逐层key_norm后仍同K，紧凑缓存要先规定等价变换或共享norm。

SDPA output_attentions原路径实报无k_proj，因为回退漏kv_states。单独诊断修补只继续传该参数，logits与eager精确相同，原错误和修补后结果分开；不冒充原样成功。Flash源码已读但GPU内核未运行，vLLM/TRT未核为同一实现。

实际loss等于移位CE，四层gate辅助量对loss的autograd路径均None，四个router权重仍有非零梯度。辅助量未进入总loss不等于路由器无梯度。Top1均匀四专家权重和0.25，Top2归一到1；回收flag输出不变却消耗RNG。3词元/4专家的实际专家输入形状都是1×3×32，共12行，含padding，不能把逻辑Top1直接当该实现仅计算3行。

全批含失败共31次根模型前向尝试/29完成，1次backward及另1次aux autograd.grad，0优化器更新；另3次直接gate、1次直接MoE调用。不要把嵌套专家调用再加作独立语言模型训练。真实检查点在本批自有tmp中，SHA与恢复记录保存。

## 分词、模板和训练目标

原分词器在当前环境直接初始化成功，未用预备的初始化顺序兼容分支。127957普通词元+209特殊词元=128166；最大128165，base/instruct分别预留346/858嵌入行。8文本NFC编码解码与字典保存重载再8次一致；组合字符规范化不是原始字节无损承诺，非法预留ID与普通新增token被拒绝。

两模板×8消息例，14个原本可渲染例在安全语法替换前后相同。两空system例原生dict.update被Jinja ImmutableSandbox拒绝；换成受支持namespace赋值，沙箱保留，没有放开update权限。该语法修补仍保留旧模板双SOT行为，没有静默修正其语义。原v1异常与v2结果分别保存。

真实提取的SFTDataset/collator类检查：正常mask含extra0；用户正文含extra0会把后续用户文字纳入监督；用户正文含eos、未完对话或截断到答案前可得到零目标。这里用原创测试文字，没有真实用户资料。模板add_generation_prompt在这些例中被忽略，GitHub/HF首user处理不同。源训练CLI/DeepSpeed/PEFT未运行，真实388B级微调没有发生。

## 修订、检查与接续

model-v1验收脚本把预填充唯一存储算式中的6块错写为3块，5次已完成前向后断言失败；旧脚本/结果/日志保留。修正计数后v2把实际storage逐步落盘，并完整重跑相关核验。不是站点或模型修复，也不能丢掉失败轮的运行次数。

新版两候选各8节6题、完整设计8节、8展示公式严格KaTeX通过。设计新增结构化段mask/特殊符号策略/零目标拒绝、真实接入辅助loss、保存路由RNG、Top1权重口径、缓存owner的key_norm等价合同。报告0.31方向仍未知，未用默认Trainer或此次CPU结果强行解释。

下一直接实现Lab145数据/容量/owner缓存/小模型/恢复/评分/资源/便携包，必要短诊断与完整CPU至8GPU设计对应，再正式Large模型/带读/实验和交互验收。其余混元版本、多模态、其他家族/Datawhale和全书验收公开保留。

1400旧缓存（1300+前批100）、623正式源锁、Lab144136文件及前批候选源锁均保持。0GPU/多进程/生成API/权重/依赖/代理/云费；未试听/看视频，无新浏览器或预览，所有命令终态。上游代码/词表/许可快照只在.references，不进公开分发；旧策略拒绝目录不动，旧B听核不转移。持续私有commit/push，未公开/complete。
'''
# Correct model-size wording in the maintenance narrative without changing source claims.
reading=reading.replace('真实388B级微调','真实389B级微调')
accept={'date':'2026-10-23','parent_commit':parent,'goal':'active','scope':'Fixed Large code andboundedCPU contracts plusupdateddrafts/design','reading_records':len(records),'modeling_cumulative_lines':1715,'modeling_new_lines':1114,'train_cumulative_lines':381,'tokenizer_full_lines':343,'deduplicated_HF_code_bodies':6,'upstream_sources':20,'cache_files':20,'execution':summary,'model_checks':8,'keynorm_checks':1,'tokenizer_checks':5,'drafts':draft,'unresolved':['0.31 expertLR direction','GPU/Flash/vLLM/TRTstorage','originalpretraining/posttrainingrecipeandability'],'failures_preserved':['pristine currentDynamicCache API mismatch','model-v1harnessstoragefactor typo,correctedv2','SDPA fallbackmissingkv_states,explicitdiagnosticrepair','Jinjaimmutable sandboxrejects mutatingdict; safe namespacesyntaxusedwithoutweakening sandbox'],'old_cache_files_unchanged':1400,'formal_source_files_unchanged':623,'Lab144_files_unchanged':136,'formal_content':316,'navigation':7,'formal_integration':False,'Lab145_implemented':False,'new_Datawhale_credit':0,'new_paper_fullread_credit':0,'GPU_DDP_runs':0,'generation_API_calls':0,'weights_downloaded':0,'new_dependencies':0,'new_agents':0,'fees':0,'browser_or_preview_started':False,'all_commands_terminal':True,'public_release':False,'full_edition_acceptance':False,'next':'ImplementLab145 thenformalLarge model/paper/lab;remainingwholefamilyandbook unchanged'}
paths=[x['path'] for x in draft['files']]+['research/hunyuan-code-v1/runtime.py','research/hunyuan-code-v1/check-model.py','research/hunyuan-code-v1/check-tokenizer.py','research/hunyuan-code-v1/check-keynorm.py','research/hunyuan-code-v1/execution-summary.json','research/hunyuan-code-v1/model-check-v2.json','research/hunyuan-code-v1/tokenizer-check-v2.json','research/hunyuan-code-v1/keynorm-check.json','research/reading/hunyuan-large-code-files-v1.jsonl']
writes={D/'cache-file-index.json':pack(cache),D/'final-draft-source-lock.json':pack([rec(R/p) for p in paths]),R/'research/reading/hunyuan-large-code-v1.md':reading.encode(),R/'research/hunyuan-large-code-acceptance-v1.json':pack(accept)}
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
note='''

> **最新续作定位（Large采用源码与CPU合同完成，Lab145直接下一）**：2026-10-23，Goal active，父dd6cb23e。modeling累计1715/本批补1114、train381、tokenizer343及采用文档已读，6份HF代码AST去重/四字典同字节。详reading/hunyuan-large-code-v1.md与hunyuan-large-code-acceptance-v1.json。
>
> **实际检查**：138080参数随机小模型；全批含失败31根前向尝试/29完成、1backward+1aux梯度调用、0更新，另3gate/1MoE。最终8模型+1key_norm+5分词组通过。两路径缓存恢复精确，逐步后仍逐层storage；SDPA回退漏KV实报并单列修补；均衡aux未接CE、Top1权重/RNG/padding工作量已核。字典128166有效ID，模板/分隔符错mask和零目标已复现。
>
> **下一与边界**：直接Lab145便携数据/路由/owner缓存/小模型/恢复/评分/资源实现，再Large三正式页/交互下载验收；新版model/paper候选各8节6题、完整设计8节/8严格式已存hunyuan-code-v1。保留原cacheAPI失败、验收存储系数笔误和Jinja空system拒绝；namespace兼容不削弱沙箱。0GPU/API生成/权重/依赖/代理/费用，原LR0.31方向未知；正式316+7、1400旧缓存/623源锁/136Lab144不变，旧B不转移、受阻目录不碰、未开预览，未公开/complete。
>
'''
p=R/'HANDOFF.md';raw=p.read_bytes();pos=raw.index(b'\n')+1;add=note.replace('\n','\r\n').encode();writes[p]=raw[:pos]+add+raw[pos:];tail=hashlib.sha256(writes[p][-12558:]).hexdigest();assert tail=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
p=R/'research/implementation-log.md';add=('\n\n## 2026-10-23 Hunyuan-Large源码与CPU合同\n'+note.replace('> **','**').replace('\n>\n','\n\n')).rstrip()+'\n';writes[p]=p.read_bytes()+add.replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';raw=p.read_bytes();pos=raw.index(b'\n')+1;add='\r\n> 2026-10-23续更：Large采用源码累计完整与有限CPU合同完成，最终8模型/1键归一化/5分词组通过；新版两候选与Lab145完整设计已保存，直接下一Lab145便携实现与正式集成。全批31前向尝试/29完成、1反向、0更新，不代表原模型能力；0GPU/费用，正式316+7不变。详reading/hunyuan-large-code-v1.md，其余家族/多模态/Datawhale与整书公开范围保留。\r\n'.encode();writes[p]=raw[:pos]+add+raw[pos:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';start=s.rfind('{',0,s.index('"family": "混元 Hunyuan"'));obj,n=json.JSONDecoder().raw_decode(s[start:]);end=start+n
entry=next(x for x in obj['entries'] if x['name']=='Hunyuan-Large');entry.update({'state':'adopted_source_cumulative_full_read_CPU_contracts_done_Lab145_implementation_next','reading':'reading/hunyuan-large-code-v1.md','acceptance':'hunyuan-large-code-acceptance-v1.json','candidate':'hunyuan-code-v1/model-candidate.md','paper_candidate':'hunyuan-code-v1/paper-candidate.md','design':'hunyuan-code-v1/experiment-design.md','full_code_read':False,'adopted_modeling_tokenizer_train_full_text_read':True,'code_scope':'1715modeling/381train/343tokenizer;Flashstaticonly;vLLM/TRTnotread;notentirerepository','code_record':'reading/hunyuan-large-code-files-v1.jsonl','full_environment_reproduction':False,'formal_integration':False,'Lab145_implemented':False})
obj['state']='Large_fixed_adopted_source_CPU_contracts_done_Lab145_implementation_remaining';obj['next']='直接实现Lab145便携数据、容量/owner缓存、小模型/恢复/评分/资源及正式三页验收，再后续混元语言/多模态和其余整书范围。';obj['last_checked']='2026-10-23';obj['reading_records'].extend(['reading/hunyuan-large-code-v1.md','reading/hunyuan-large-code-files-v1.jsonl'])
lines=json.dumps(obj,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+''.join(nl+'    '+x for x in lines[1:]);new=s[:start]+replacement+s[end:];assert new[:start]==s[:start] and new[start+len(replacement):]==s[end:];json.loads(new);writes[p]=new.encode()
writes[D/'maintenance-preservation.json']=pack({'HANDOFF_first_LF_insertion':True,'HANDOFF_historical_tail_bytes':12558,'HANDOFF_historical_tail_sha256':tail,'implementation_log_prefix_unchanged':True,'non_Hunyuan_bytes_unchanged':True,'formal_docs_labs_unchanged':True,'old_cache_files_verified':1400,'formal_source_files_verified':623,'Lab144_files_verified':136,'previous_intake_draft_source_lock_unchanged':True})
for p,data in writes.items():assert not p.exists() or p.relative_to(R).as_posix() in maintenance
for p,data in writes.items():p.write_bytes(data)
print({'passed':True,'reading_records':len(records),'cache_files':20,'drafts':3,'forward_attempts':31,'forward_completed':29,'goal':'active'})
