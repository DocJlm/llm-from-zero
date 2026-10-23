from pathlib import Path
import json,hashlib,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/145-expert-cache'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def put(p,x):assert not p.exists();p.write_bytes(pack(x))
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']
statuses=[]
for p in sorted(D.glob('*.status.json')):
 label=p.name.removesuffix('.status.json');v=read(p);assert v['exit_code']==(1 if label in ['cache-v1','train-full-v1'] else 0),(label,v['exit_code']);statuses.append({'label':label,**v})
for name in ['draft-check.json','portability-check.json','package-manifest.json']:assert read(D/name)['passed']
checks={}
for name in ['data-check-v2','routing-check-v1','cache-check-v2','model-check-v1','owner-check-v1','score-v2','recovery-check-v1','reference-check-v1']:
 checks[name]=read(L/name/'results.json');assert checks[name]['passed']
assert len(checks['recovery-check-v1']['semantic_and_checksum_rejections'])==26
assert checks['score-v2']['requests']==6 and checks['score-v2']['correct']==0
sys.path.insert(0,str(L));import checkpoint
source_id=checkpoint.source_identity();assert source_id=='d3c022e20d760a35b4f746cf19dd8373cecad92b82096657da7befdaa7f2d86d'
# No model calls here: inventory completed runs, including failed post-forward operations.
rows=[]
failed_steps=len((L/'train-full-v1/metrics.jsonl').read_bytes().splitlines());assert failed_steps==3
rows.append({'run':'train-full-v1','root_forwards':3,'backwards':3,'updates':3,'status':'failed during scalar checkpoint hashing after actual updates','evidence':'train-full-v1/metrics.jsonl and train-full-v1.log'})
rows.append({'run':'cache-check-v1','root_forwards':14,'backwards':0,'updates':0,'status':'post-forward exact-equality assertion failed','count_basis':'preserved script: 1full+2*(4chunks+2restore)+1future before first-mode assertion; stack points to that assertion'})
for name in ['train-full-v2','train-paused-v2','train-resumed-v2','recovery-check-v1/isolated-training']:
 x=read(L/name/'summary.json');rows.append({'run':name,'root_forwards':x['forward_calls'],'backwards':x['backward_calls'],'updates':x['optimizer_updates_this_invocation'],'status':'complete invocation'})
for name in ['cache-check-v2','model-check-v1','owner-check-v1']:
 x=checks[name];rows.append({'run':name,'root_forwards':x.get('forward_calls',x.get('root_model_forward_calls')),'backwards':x['backward_calls'],'updates':x['optimizer_updates'],'status':'passed'})
for name in ['generate-full-v1','generate-paused-v1','generate-full-v2','generate-paused-v2','generate-resumed-v2','recovery-check-v1/isolated-generation']:
 x=read(L/name/'summary.json');rows.append({'run':name,'root_forwards':x['forward_calls_this_invocation'],'backwards':0,'updates':0,'generated_tokens_this_invocation':x['forward_calls_this_invocation'],'processed_positions':x['processed_positions_this_invocation'],'status':'superseded EOS policy' if name.endswith('-v1') else 'passed'})
portable=read(D/'portability-check.json');x=portable['training_summary'];rows.append({'run':'portable-training','root_forwards':x['forward_calls'],'backwards':x['backward_calls'],'updates':x['optimizer_updates_this_invocation'],'status':'passed'})
x=portable['generation_summary'];rows.append({'run':'portable-generation','root_forwards':x['forward_calls_this_invocation'],'backwards':0,'updates':0,'generated_tokens_this_invocation':x['forward_calls_this_invocation'],'processed_positions':x['processed_positions_this_invocation'],'status':'passed'})
totals={k:sum(r[k] for r in rows) for k in ['root_forwards','backwards','updates']};assert totals=={'root_forwards':225,'backwards':21,'updates':17},totals
execution={'passed':True,'rows':rows,'totals_including_failed_and_superseded_runs':totals,'root_forwards_completed':225,'direct_expert_calls':1,'backward_total_includes_direct_expert_backward':True,'longest_continuous_training_updates':6,'nested_expert_module_calls_not_added_as_root_forward':True,'full_three_seed_training_executed':False,'GPU_DDP_runs':0}
put(D/'execution-summary.json',execution)
# Prior snapshots and source locks are read-only.
cachegroups=read(R/'research/proof-population-core-v1/preservation-check.json')['old_cache']+[{'batch':'hunyuan-intake-v1'},{'batch':'hunyuan-code-v1'}];count=0
for group in cachegroups:
 cached=read(R/'research'/group['batch']/'cache-file-index.json')
 for row in cached:assert sha(R/row['path'])==row['sha256'],row['path']
 count+=len(cached)
assert count==1420
formal=read(R/'research/hunyuan-intake-v1/minimax-scope-check.json')['source_files'];assert len(formal)==623
for row in formal:assert sha(R/row['path'])==row['sha256']
lab144=read(R/'research/proof-population-online-v1/lab-file-index.json');assert len(lab144)==136
for row in lab144:assert sha(R/row['path'])==row['sha256']
for group in ['hunyuan-intake-v1','hunyuan-code-v1']:
 for row in read(R/'research'/group/'final-draft-source-lock.json'):assert sha(R/row['path'])==row['sha256']
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','docs','labs'],cwd=R).strip(),'Old docs/labs changed'
for row in read(D/'draft-check.json')['files']:assert sha(R/row['path'])==row['sha256']
package=read(D/'package-manifest.json');assert sha(R/package['zip_path'])==package['zip_sha256']
for row in package['files']:assert sha(L/row['path'])==row['sha256']
labfiles=[rec(p) for p in sorted(L.rglob('*')) if p.is_file() and p.suffix not in ['.pt','.pyc'] and '__pycache__' not in p.parts];put(D/'lab-file-index.json',labfiles)
put(D/'preservation-check.json',{'passed':True,'old_cache_files':1420,'formal_source_files':623,'Lab144_files':136,'prior_two_candidate_source_locks_unchanged':True,'old_docs_labs_tracked_bytes_unchanged':True,'old_cache':cachegroups})
put(D/'cache-file-index.json',[])
put(R/'research/manifests/expert-cache-lab-v1.json',{'date':'2026-10-23','parent_commit':parent,'new_upstream_sources':[],'new_upstream_cache_files':0,'source_identity':source_id,'lab_files':labfiles,'package':{'path':package['zip_path'],'bytes':package['zip_bytes'],'sha256':package['zip_sha256'],'members':package['members']},'all_code_data_original':True,'weights_or_dependencies_distributed':False})
put(D/'user-confirmation-scope.json',{'source':'Direct human answer retained in current conversation','answer':'已完整试听，与脚本一致且清楚','applies_only_to':'labs/114-multimodal-evidence/material-b-v1/speech-scripts.json and the two original/correction clips referred to in the question','script_sha256':sha(R/'labs/114-multimodal-evidence/material-b-v1/speech-scripts.json'),'numbers':'12 total,9 answered,6 supported; correction6to7,12and9unchanged','new_listening_performed_by_assistant':False,'applies_to_new_media':False,'historical_material_records_not_rewritten':True,'subagent_permission_scope':'1503-1514 review; no new subagents used in Lab145'})
reading=f'''# Lab145专家路由与来源组缓存：原创实现和有限验收

2026-10-23，父{parent}，Goal active。这是原创实验制作记录，没有新增上游全文/Datawhale阅读信用。固定来源沿用Large原文和采用源码两批，旧字节锁不变。正式仍316内容+7导航；Large三正式页/交互下载尚未接入。

## 原创实现与教学观察

默认512档案世界/3072题，按世界320/64/64/64隔离；独立题面解释器全部核答案，训练/验证标签分文件。261ID字节协议从结构化片段确定mask，特殊字面串不充当边界。最长监督序列164位置，不截断答案。

整批先偏好后回收会受未来词元影响，因此保留batch练习、另外实现逐样本因果窗口规则；5367批算例、1458前缀/增量/padding例、6拒绝通过。计数随机源由种子/层/请求键/有效位置确定，窗口负载进入cache。默认4层/宽64/4Q头/2KV头/4路由+1共享/FFN128，共550880参数；真正gather选中行，Top1/重派概率不归一成1。

owner共享KV投影、key_norm及RoPE，逐层query_norm独立。共享/复制模式输出精确相同，缓存保存恢复下一步精确相同；三路由宽32全前向/增量最大差1.1921e-7，容差2e-6。未来扰动最大差8.9407e-8，另查前方输出对未来embedding梯度为精确0。3层/间隔2另核ceil两组，存储比例2/3。存储只统计KV，非进程峰值；身份哈希和Python路由有检查开销，不声称生产速度。

回答CE和均衡辅助项真实接入；λ0/.03对照路由梯度改变，4个专家控制输入均有非零梯度。两组参数157664/393216，专家倍率.31是原创设置，原论文方向未知仍保留。

## 训练、生成、恢复与失败

连续6更新与2+4恢复，全payload/逐步metrics精确一致；状态SHA9c3a06d0dd88908daa2d41021be6dd8157bdd57a90a35181c6e799f38d97fb48。最终生成6请求/44token，全程与4token后保存恢复payload与samples同字节。6题正确0、解析0，1无答案题拒答正确0；只一个测试世界，不是完整测试集或Large能力。

26坏checkpoint语义/校验和拒绝，另12坏cache；真实1步训练读取封锁只允许manifest/train，真实1词元生成只允许manifest/public。包外再次短训练与guarded训练完整payload精确一致，采样2请求/4token仍0正确。校验和检测误改，不认证第三方来源。

保留四类失败/修复：启动脚本与六个starter文件的时序断言；缓存v1对舍入差误用torch.equal；train-v1完成3更新后标量张量view(uint8)哈希失败；generation-v1的CPU logits视图导致EOS被错误屏蔽。分别保存原源/栈/实际输出；最终reshape标量后哈希保留键类型，采样clone且只屏蔽四个非EOS角色。旧52次生成前向不作为最终结果。data-v1也是旧格式，data-v2另隔离validation标签，不删原产物。

全批含失败、旧策略、包外共225根前向完成、21反向、17优化器更新；另1直接专家调用，其反向已在21内；最长连续训练6步。不是17步连续训练，嵌套专家不重复计根模型。逐运行拆分见execution-summary.json。

## 便携与完整设计

62成员/272337字节ZIP，不含.pt、依赖或上游文件。包外10命令：9正常退出0，1预期覆盖拒绝退出1且旧字节保持；8条标准库命令封锁Torch/NumPy导入。11产物同字节，包逐文件SHA核验。当前python源均AST可解析；保存外部绝对路径与日志，不清理原受阻或新临时目录。

README8节6答案，两研究候选各8节6答案，设计8节；9展示公式严格KaTeX、3本地链接通过。单CPU/CUDA入口实现，实际只CPU；三seed1000步与2/4/8卡DDP/专家并行是完整扩展设计。详述全局CE分母、全局频率×局部概率和的DDP梯度归一、rank状态/容量/逆置换、4专家不能八卡独立均分。没有不存在的torchrun命令或未运行曲线。

1420旧缓存、623正式源锁、136Lab144及两批候选锁保持。0上游下载/权重/依赖/GPU/多进程/生成API/代理/费用，新Datawhale/论文通读信用0。旧B用户试听确认按原两段素材保存，不转移到新媒体；本批无音频/浏览器/预览。持续私有commit/push，未公开/Pages/complete。

直接下一：Large模型专题、原文带读、Lab145正式三页/交互/下载和本地验收，再其余混元型号、多模态、其他家族、实际Datawhale阅读及整书验收公开。完整训练和GPU按批准要求保留设计，不新增强制云成本。
'''
reading_path=R/'research/reading/expert-cache-lab-v1.md';assert not reading_path.exists();reading_path.write_text(reading,encoding='utf8',newline='\n')
accept={'date':'2026-10-23','parent_commit':parent,'goal':'active','scope':'Original Lab145 CPU implementation, recovery and portable package; formal integration next','passed_bounded_acceptance':True,'checks':{k:rec(L/k/'results.json') for k in checks},'worlds':512,'problems':3072,'parameters':550880,'batch_route_cases':5367,'causal_cases':1458,'checkpoint_rejections':26,'cache_rejections':12,'execution':execution,'final_generation_requests':6,'final_generation_tokens':44,'correct':0,'parseable':0,'training_recovery_full_payload_exact':True,'generation_recovery_full_payload_exact':True,'package_members':62,'package_bytes':272337,'portable_commands':10,'portable_expected_refusals':1,'same_byte_outputs':11,'source_identity':source_id,'formal_content':316,'navigation':7,'formal_integration':False,'Lab145_implemented':True,'DDP_expert_parallel_implemented':False,'full_training_GPU_executed':False,'old_cache_files_unchanged':1420,'formal_source_files_unchanged':623,'Lab144_files_unchanged':136,'upstream_downloads':0,'new_reading_credit':0,'new_dependencies':0,'new_agents':0,'generation_API_calls':0,'fees':0,'browser_preview':False,'public_release':False,'full_edition_complete':False,'commands_before_finalization':statuses,'next':'Large three formal pages,interactions,downloads andsite acceptance; rest of approved book unchanged'}
put(R/'research/expert-cache-lab-acceptance-v1.json',accept)
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
note='''

> **最新续作定位（Lab145便携实验完成，Large正式三页下一）**：2026-10-23，Goal active，父4795c6cc。512世界/3072题、550880参数原创因果MoE/ownerKV、训练6与2+4恢复/生成44token恢复、独立评分/资源/包外验证完成。详reading/expert-cache-lab-v1.md及expert-cache-lab-acceptance-v1.json。
>
> **实际验收**：5367批+1458因果路由、26坏checkpoint/12坏cache、真实答案文件读取封锁；6请求正确0/解析0。含失败与包外225根前向/21反向/17更新，最长连续6步。62成员272337B包外10命令（9成功+1预期覆盖拒绝）、11同字节、短训练payload精确；8节6题与9严格式。原bootstrap/舍入断言/标量哈希/EOS视图错误及v1产物保留。
>
> **下一与边界**：直接Large模型/带读/Lab145三正式页、交互/下载验收；其余家族/多模态/Datawhale/全书公开范围保留。单CPU/CUDA入口实现，三seed完整训练/多GPU仍完整扩展设计。正式316+7、1420旧缓存/623源锁/136Lab144不变。0GPU/API/权重/依赖/代理/费用/新增上游通读；旧B试听仅原素材，受阻目录不触碰，无浏览器/预览，持续私有备份，未公开/complete。
>
'''
writes={};p=R/'HANDOFF.md';raw=p.read_bytes();pos=raw.index(b'\n')+1;writes[p]=raw[:pos]+note.replace('\n','\r\n').encode()+raw[pos:];assert writes[p].endswith(raw[pos:])
p=R/'research/implementation-log.md';writes[p]=p.read_bytes()+('\r\n\r\n## 2026-10-23 Lab145专家路由与缓存便携实验\r\n'+note.replace('\n','\r\n')).encode()
p=R/'research/first-edition-remaining-20261021.md';raw=p.read_bytes();pos=raw.index(b'\n')+1;add='\r\n> 2026-10-23续更：Lab145原创便携实现/有限CPU验收完成；512世界/3072题、训练6与2+4及44token生成恢复、26坏checkpoint、62成员包外验证通过，6实际测试题0正确。正式仍316+7；直接下一Large三正式页/交互下载与本地验收。三seed完整训练/多GPU仍设计，其余整书范围不缩减。详reading/expert-cache-lab-v1.md。\r\n'.encode();writes[p]=raw[:pos]+add+raw[pos:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';start=s.rfind('{',0,s.index('"family": "混元 Hunyuan"'));obj,n=json.JSONDecoder().raw_decode(s[start:]);end=start+n;entry=next(x for x in obj['entries'] if x['name']=='Hunyuan-Large');entry.update({'state':'Lab145_CPU_portable_accepted_Large_formal_integration_next','reading':'reading/expert-cache-lab-v1.md','acceptance':'expert-cache-lab-acceptance-v1.json','candidate':'expert-cache-lab-v1/model-candidate.md','paper_candidate':'expert-cache-lab-v1/paper-candidate.md','design':'expert-cache-lab-v1/experiment-design.md','Lab145_implemented':True,'lab':'../labs/145-expert-cache/README.md','formal_integration':False,'full_training_GPU_executed':False});obj['state']='Large_Lab145_CPU_portable_done_formal_three_pages_next';obj['next']='Large模型/带读/Lab145正式三页、交互、下载及本地验收，再其余混元语言/多模态和整书其余范围。';obj['last_checked']='2026-10-23';obj['reading_records'].append('reading/expert-cache-lab-v1.md');lines=json.dumps(obj,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+''.join(nl+'    '+x for x in lines[1:]);new=s[:start]+replacement+s[end:];assert new[:start]==s[:start] and new[start+len(replacement):]==s[end:];json.loads(new);writes[p]=new.encode()
for p,value in writes.items():p.write_bytes(value)
put(D/'maintenance-preservation.json',{'passed':True,'HANDOFF_first_LF_insertion_only':True,'implementation_log_original_prefix_unchanged':True,'remaining_first_LF_insertion_only':True,'non_Hunyuan_inbox_bytes_unchanged':True,'previous_cache_source_and_lab_locks_verified':True})
lock=[D/n for n in ['model-candidate.md','paper-candidate.md','experiment-design.md','draft-check.json','execution-summary.json','package-manifest.json','portability-check.json','preservation-check.json','lab-file-index.json','lab145-expert-cache-v1.zip']]+[reading_path,R/'research/expert-cache-lab-acceptance-v1.json',R/'research/manifests/expert-cache-lab-v1.json'];put(D/'final-draft-source-lock.json',[rec(p) for p in lock])
print({'passed':True,'lab_files':len(labfiles),'totals':totals,'package_members':62,'old_cache_files':1420,'goal':'active'})
