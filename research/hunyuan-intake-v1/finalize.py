from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-intake-v1'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']
for label in ['acquire-v1','acquire-fixed-v1','extract-render-v1','acquire-code-v1','acquire-configs-v1','reconcile-v1','arithmetic-v1','record-reading-v1','source-contract-v1','draft-check-v2']:assert read(D/(label+'.status.json'))['exit_code']==0
assert read(D/'draft-check-v1.status.json')['exit_code']==1
m=read(R/'research/manifests/hunyuan-intake-v1.json');scope=read(D/'reading-scope.json');mini=read(D/'minimax-scope-check.json');old=read(D/'existing-reading-reconciliation.json');ar=read(D/'arithmetic-check.json');draft=read(D/'draft-check.json');contract=read(D/'source-contract.json')
assert mini['passed'] and mini['counts']=={'model':8,'paper':5,'lab':9} and mini['source_files_verified']==623
assert len(old['records'])==17 and scope['paper_text_pages']==18 and len(scope['original_pages_viewed'])==10
assert ar['passed'] and ar['cache_cases']==270 and ar['lr_cases']==40 and ar['routing_cases']==5367
assert draft['passed'] and draft['strict_display_formulas']==4 and contract['passed']
for row in m['sources']:
 if 'sha256' in row:assert sha(R/row['path'])==row['sha256']
for row in draft['files']+mini['source_files']:assert sha(R/row['path'])==row['sha256']
for file in ['hunyuan-large-pages-v1.jsonl','hunyuan-large-files-v1.jsonl']:
 for line in (R/'research/reading'/file).read_bytes().splitlines():
  x=json.loads(line)
  if x.get('text_path'):assert sha(R/x['text_path'])==x['text_sha256']
  if x.get('visual_path'):assert sha(R/x['visual_path'])==x['visual_sha256']
  if x.get('sha256'):assert sha(R/x['path'])==x['sha256']
cache_prior=read(R/'research/proof-population-core-v1/preservation-check.json')['old_cache'];prior_count=0
for group in cache_prior:
 rows=read(R/'research'/group['batch']/'cache-file-index.json')
 for row in rows:assert sha(R/row['path'])==row['sha256']
 prior_count+=len(rows)
assert prior_count==1300
for row in read(R/'research/proof-population-online-v1/lab-file-index.json'):assert sha(R/row['path'])==row['sha256']
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','docs','labs'],cwd=R).strip()
org={x['name']:x for x in read(C/'organization.json')}
groups=[
 ('Large与早期7B',['Tencent-Hunyuan-Large','Tencent-Hunyuan-7B-0124'],'Large报告及有限源码已读；完整采用源码/分词/缓存与原创Lab145下一；早期7B待研究'),
 ('A13B与小型Dense',['Hunyuan-A13B','Hunyuan-7B','Hunyuan-0.5B','Hunyuan-1.8B','Hunyuan-4B'],'固定历史/现代发布物，核A13B与Large不同路由；小型Dense不能仅当A13B缩放'),
 ('TurboS与后续推理线',['Hunyuan-TurboS','Hunyuan-TurboS3'],'从官方报告研究Mamba混合与推理；T1/HY2.0发布沿官方主页继续定位，当前未读'),
 ('Hy3与Hy4',['Hy3-preview','Hy3','Hy4-preview'],'均有独立仓库版本线索；仅metadata及网页发现，不当完整报告/模型卡已读'),
 ('视觉理解与OCR',['HunyuanVision','HunyuanOCR'],'区分理解/OCR、产品公告与实际公开实现；文档发布日期/可用性逐版本核'),
 ('图像生成',['HunyuanDiT','HunyuanImage-2.1','HunyuanImage-3.0'],'关键架构演进；3.5预览在官网发现但未固定实读，不由3.0推私有结构'),
 ('视频与声音',['HunyuanVideo','HunyuanVideo-1.5','HunyuanVideo-I2V','HunyuanVideo-Foley','AuK'],'优先语言关联、视频生成和音频条件机制；实际媒体未看/听，不能登记效果'),
 ('三维与世界表示',['Hunyuan3D-1','Hunyuan3D-2','Hunyuan3D-2.1','HY-World-2.0'],'既有Datawhale文字范围保留；按独立教学价值选关键原文，不扩张为全部产品审计'),
 ('翻译与专用模型',['Hunyuan-MT','Hy-MT','Hy-MT2'],'作为已批准专用模型方向的候选，评测/数据与通用语言模型分开')]
queue=[]
for title,names,note in groups:
 sources=[]
 for name in names:
  repo=org[name];p=C/'heads'/(name+'.json');head=read(p)['sha'] if p.exists() else (m['large_github_commit'] if name=='Tencent-Hunyuan-Large' else None)
  sources.append({'name':name,'url':repo['html_url'],'pinned_commit':head,'reading':'Large scope separately recorded' if name=='Tencent-Hunyuan-Large' else 'not_read;metadata_or_discovery_only'})
 queue.append({'group':title,'sources':sources,'next':note,'complete':False})
writes={D/'family-queue.json':pack({'date':'2026-10-23','groups':queue,'organization_count':90,'all_repos_required':False,'latest_whole_family_verified':False,'additional_official_discovery':'https://hunyuan.tencent.com/','discovery_only_notes':['Root website returnedemptytext inwebopen; indexedofficialmodelquery page displayedHy3/Vision2.0/Image3.5; notfixedfullreading','GitHubweborganization showed89repos whileactualAPIreturned90; separateobservationsnotforcedequal']})}
matrix='''# MiniMax既定范围对账：已有教学链与剩余门槛

2026-10-23。对照PROJECT/EDITORIAL、实际目录和九批正式验收，22页为8模型/5带读/9实验。623个去重路径按最新来源锁核SHA通过。旧锁同路径后续有互链/目录改动时，保留版本链，不用过期hash误判。这里核元数据、节标题、互链、原验收记录及文件身份，未重新全文审校22页。

| 范围 | 已有主要教学链 | 当前边界 |
| --- | --- | --- |
| MiniMax01 Text/VL | 模型、报告带读、Lab136，线性状态/视觉裁切与长文检索 | 原权重/GPU内核与完整训练仍非本批实跑 |
| M1/CISPO | 模型、CISPO带读、Lab137，停止梯度/长度分母 | 在线完整训练和DDP仍有完整设计边界 |
| M2/Forge | 模型、系列带读、Lab138，共享前缀/调度 | 完整MTP/FP8后端和全量在线训练未宣称验收 |
| M2.1/2.5/2.7 | 对照专题与Lab139，工作流程和模型选择分开 | 各发布版本固定来源，非当前全部版本总核 |
| M3/M3.1/MSA | 模型、稀疏注意力带读与Lab140 | 私有结构/测量协议冲突保留 |
| H3与Hailuo历史 | 模型与Lab141，多模态序列布局 | 既有原图与本书合成信号范围；无真实H3生成或试听结论 |
| Music3 | 模型与Lab142，时间/深度两类自回归 | 发布稿部分阅读及未听媒体明示；不声称音乐质量实证 |
| Speech | 模型与Lab143，参考条件/密度与生成 | 报告版本与后续服务分开；真实声音质量和服务私有结构未知 |
| MaxProof | 报告带读与Lab144，裁判/修补/选择 | 71文本/37原页及有限证明核验沿用；非比赛重评，在线GPU扩展设计 |

这些资料足以把当前制作队列推进至混元；不把22页或本表当家族最终验收。发布前仍需统一版本的内容、最新来源、许可、媒体采用范围、网站性能与线上验证。上游未采用的全部演示视频或音频不自动成为全产品审计任务；凡正文依赖实际听看才能成立的判断，必须补真实证据或撤掉判断。旧Lab114材料B用户确认只适用于原材料。

完整训练和多GPU执行保持可选，不能把原来的完整实验设计要求升级为必须支付云费。MiniMax family与全书均未标complete。证据见minimax-scope-check.json及其中的逐页/版本链。
'''
writes[D/'minimax-scope.md']=matrix.encode()
reading=f'''# 混元首批：Hunyuan-Large原报告与可执行路线

2026-10-23，父{parent}。上一轮MaxProof正式集成属于progress。本批完成MiniMax已有22正式页/623最新源锁对账后，进入批准范围中的混元；正式内容仍316+7，Goal active。

## 旧阅读与新来源

实际核7个旧JSONL中的17条记录，包括A13B的文字/Notebook/两图、Hunyuan3D-2四篇、Hy3教程、两语言规模章及M1书目。它们不证明已读混元一手报告，且原范围与疑点保留。模型错列、部署路径、媒体未审等按原记录，不重复获得Datawhale信用。

官方组织API返回90仓库，仅作元数据目录。9组语言/视觉/图像/视频声音/三维/翻译路线在family-queue.json；不要求覆盖每个工具仓库。Large Git固定{m['large_github_commit']}，HF固定{m['large_hf_commit']}，14个后续官方仓库head已锁但正文未读。Hy4/Hy3等是独立后续，不能把2024Large称为最新模型。

## 实际阅读

报告2411.02265v3全部18页文本读完，原图3/4/5/6/7/8/11/12/13/14共10页实看，覆盖4图6表3编号公式。文字提取式1丢两个平方根、多个表错列，原图校正；提取保留，无修改源PDF。书目阅读不算被引CLA/Surge等外部论文已读。

固定README全文读完，10个文件全文、2个源码文件局部、18份metadata字段、2空文件、9未读和2获取失败逐文件记录。modeling只读1–227、394–499、512–718、1340–1400；train只读231至末尾，不将关键词检索算全文。许可证、CN README、示例说明、其余模型分支等继续待采用范围核读。没有导入或执行上游代码。

## 会影响讲解的发现

一、报告ε(B)/ε(B/16)约0.31，却说按此缩小路由专家学习率。公式与文字方向冲突未解决；反解x=61.5仅教学示例，不证明作者实际batch。

二、95%是GQA+CLA相对80头/64层MHA的理论KV节省；相对GQA是50%。每批1、262144token、bf16的400/40/20GiB是逻辑估计，权重、工作区和物理重复缓存另计。普通源码逐层cache.update，物理去重待继续核验。

三、固定Top1函数容量N、TopK函数kN，capacity_factor没有在该modeling文件被读取；drop_tokens只存一次。以N个Top1词元无法超过每专家N容量，因此不能据这条源码声称复现论文容量溢出/回收。不是关于作者内部预训练的断言。

四、HF根config.json内容是downloads counted，非合法模型JSON；有效配置在三个子目录。Base词表128512/长度262144，Instruct129024/131072，模板的1048576不是能力证明。先前把子目录名误当独立仓库的两个请求返回401，已保留并依据README找到正确公开非gated仓库，不绕过权限、不把401解释为真实模型不可用。

五、报告强项与弱项分开：MMLU-Pro60.2<61.6，GPQA42.4<51.1，IFEval85<86；RULER前三档低于对照，最后档高；LV-Eval改LLM裁判，不能直接拼原严格指标。README词表28K/29K与表格新增行按版本口径保留。

## 原创内容与检查

八节六题模型候选和完整八节Lab145设计已落盘，尚未正式接站点，计划CLI未实现。设计包括512世界六任务分组隔离、容量/共享缓存参考、四层小模型、损失与辅助项、三seed1000步完整方案、6步与2+4恢复、CPU/单GPU/2/4/8GPU、独立评分/资源/便携包。短诊断不替代完整方案或生成假曲线。

本批标准库精确检查270缓存布局、40学习率比值、5367有限路由组合通过，其中2035组实际重派；输入顺序保留及seed空位打乱是原创合同，不等价原实现。4展示公式严格KaTeX通过。首次检查脚本误用URL编码的中文路径失败，改fileURLToPath后v2通过，原脚本/日志保留。

## 接续与保护

直接下一：补固定采用源码的Flash/SDPA/缓存/词表/训练损失与优化器合同，必要小配置检查，再Lab145便携实现与正式模型/报告带读/交互下载验收。其后A13B/TurboS/Hy3/Hy4及多模态、其他家族、Datawhale和整书验收公开继续。

旧1300缓存、Lab144136文件与623正式源锁核SHA保持；本批不改docs/labs。0神经模型执行、GPU/多进程、生成API、权重下载、依赖、代理、云费、音频试听/视频观看；没有浏览器或预览服务启动，所有命令终态。旧策略拒绝目录不动。持续私有备份，未公开/Pages/complete。
'''
writes[R/'research/reading/hunyuan-large-primary-v1.md']=reading.encode()
cache=[rec(p) for p in sorted(C.rglob('*')) if p.is_file()];writes[D/'cache-file-index.json']=pack(cache)
evidence_paths=['model-candidate.md','experiment-design.md','minimax-scope-check.json','existing-reading-reconciliation.json','source-contract.json','arithmetic-check.json','draft-check.json','reading-scope.json']
lock=[rec(D/p) for p in evidence_paths]+[rec(R/'research/reading'/p) for p in ['hunyuan-large-pages-v1.jsonl','hunyuan-large-files-v1.jsonl']];writes[D/'final-draft-source-lock.json']=pack(lock)
accept={'date':'2026-10-23','parent_commit':parent,'goal':'active','previous_goal_turn':'progress','scope':'MiniMax scope reconciliation,Hunyuan primary intake,Large report reading,partial selected code,original draft/design andfinite arithmetic','MiniMax_existing_pages':22,'MiniMax_latest_source_files_unchanged':623,'old_reading_records_reconciled':17,'official_repository_metadata_count':90,'source_attempts':len(m['sources']),'source_fetch_failures':2,'cache_files':len(cache),'paper_version':'2411.02265v3','paper_text_pages_read':18,'original_pages_viewed':10,'figures_viewed':4,'tables_viewed':6,'numbered_formulas_viewed':3,'file_reading_counts':scope['file_status_counts'],'code_full_read':False,'source_contract':contract,'arithmetic':{k:ar[k] for k in ['cache_cases','lr_cases','routing_cases','routing_cases_with_reassignment']},'drafts':draft,'source_disagreements':['LR ratio direction unresolved','rootHFconfig notJSON;subdirs differ','logicalKV savings notphysicalbackend guarantee','releasedcapacityN doesnotexerciseoverflow','roundedtokenizer/benchmark protocol/version differences'],'failures_preserved':['two inferredHFsiblings401 repairedbycorrectcanonicalpath','URLencodedWindowsdraftpath fixedwithfileURLToPath;v1log retained'],'formal_content':316,'navigation':7,'formal_new_pages':0,'prior_cache_files_unchanged':1300,'Lab144_files_unchanged':136,'new_Datawhale_credit':0,'new_model_runs':0,'GPU_DDP_runs':0,'API_generation_calls':0,'weights_downloads':0,'new_dependencies':0,'new_agents':0,'fees':0,'audio_listening':False,'upstream_execution':False,'browser_or_preview_started':False,'all_commands_terminal':True,'old_policy_blocked_temp_directories_untouched':True,'public_release':False,'full_edition_acceptance':False,'next':'Large selectedcode/cache/tokenizer/optimizationcontracts,Lab145 implementation andformal pages;then remainingHunyuan/families/Datawhale/fullbook'}
writes[R/'research/hunyuan-large-primary-acceptance-v1.json']=pack(accept)
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
note='''

> **最新续作定位（混元Large首批原文完成，源码/实验下一）**：2026-10-23，Goal active，父7b0202be。MiniMax22正式页/623最新源锁对账后接混元；旧17阅读记录不重复计。Large v3报告18文本页/10原页（4图6表3式）、固定README/配置全文与两源码局部已读，官方90仓库仅元数据。详reading/hunyuan-large-primary-v1.md及hunyuan-large-primary-acceptance-v1.json。
>
> **本批成果**：八节六题候选+八节Lab145完整CPU至8GPU设计；270缓存/40学习率/5367原创路由算术、4严格式通过。保留LR0.31方向冲突、容量N不产生溢出、逐层缓存物理去重待核、HF根config非JSON及base/instruct词表/窗口差异；两误推HF路径401和中文URL路径脚本失败已定位，旧日志保留。
>
> **直接下一**：固定采用源码Flash/SDPA/缓存/词表/损失与优化器合同和必要小检查→Lab145便携实现→Large正式专题/带读/交互/下载；后续混元各版本、多模态、其他家族/Datawhale/整书验收公开保留。正式316+7不变，1300旧缓存/136Lab144/623源锁保持；0新模型/GPU/API生成/权重/依赖/代理/费用/新Datawhale信用，旧B不转移、受阻目录不碰，未开浏览器或预览，未公开/complete。
>
'''
p=R/'HANDOFF.md';raw=p.read_bytes();pos=raw.index(b'\n')+1;add=note.replace('\n','\r\n').encode();writes[p]=raw[:pos]+add+raw[pos:];tail=hashlib.sha256(writes[p][-12558:]).hexdigest();assert tail=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
p=R/'research/implementation-log.md';add=('\n\n## 2026-10-23 混元Large首批阅读与设计\n'+note.replace('> **','**').replace('\n>\n','\n\n')).rstrip()+'\n';writes[p]=p.read_bytes()+add.replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';raw=p.read_bytes();pos=raw.index(b'\n')+1;add='\r\n> 2026-10-23续更：MiniMax22页/623最新源锁对账，转混元Large：18文本/10原页、候选与Lab145完整设计和有限算术完成，正式316+7未变。下一固定源码/缓存/词表/损失合同、Lab145实现及正式集成；后续家族/多模态/Datawhale与整书公开不缩小。详reading/hunyuan-large-primary-v1.md。\r\n'.encode();writes[p]=raw[:pos]+add+raw[pos:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';spans=[]
for family in ['MiniMax','混元 Hunyuan']:
 start=s.rfind('{',0,s.index('"family": "'+family+'"'));obj,n=json.JSONDecoder().raw_decode(s[start:]);end=start+n
 if family=='MiniMax':obj.update({'state':'selected_formal_coverage_reconciled_22pages_family_release_audit_pending','next':'发布前统一时效/内容/许可/媒体采用范围/性能总审；当前制作转混元，原分批边界不删。','scope_reconciliation':'hunyuan-intake-v1/minimax-scope-check.json','last_checked':'2026-10-23'})
 else:
  obj.update({'state':'Large_report_read_selected_code_partial_draft_andLab145_design_done_remaining_family_pending','last_checked':'2026-10-23','reading_records':['reading/hunyuan-large-primary-v1.md','reading/hunyuan-large-pages-v1.jsonl','reading/hunyuan-large-files-v1.jsonl'],'existing_reading_mapping':'hunyuan-intake-v1/existing-reading-reconciliation.json','family_queue':'hunyuan-intake-v1/family-queue.json','next':'固定Large采用源码/缓存/词表/优化器合同，Lab145实现与正式集成，再后续语言与多模态分支及其余整书范围。','entries':[{'name':'Hunyuan-Large','url':'https://arxiv.org/abs/2411.02265v3','github':'https://github.com/Tencent-Hunyuan/Tencent-Hunyuan-Large','github_commit':m['large_github_commit'],'hf_commit':m['large_hf_commit'],'state':'report_read_code_partial_candidate_andLab145_design_done','reading':'reading/hunyuan-large-primary-v1.md','acceptance':'hunyuan-large-primary-acceptance-v1.json','candidate':'hunyuan-intake-v1/model-candidate.md','design':'hunyuan-intake-v1/experiment-design.md','full_report_read':True,'full_code_read':False,'formal_integration':False,'Lab145_implemented':False}]+[{'name':x['group'],'sources':x['sources'],'state':'registered_not_read','next':x['next']} for x in queue[1:]]})
 lines=json.dumps(obj,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+''.join(nl+'    '+line for line in lines[1:]);spans.append((start,end,replacement))
new=s
for start,end,replacement in sorted(spans,reverse=True):new=new[:start]+replacement+new[end:]
original=json.loads(s);changed=json.loads(new)
assert [{k:v for k,v in x.items()} for x in original['families'] if x['family'] not in ['MiniMax','混元 Hunyuan']]==[x for x in changed['families'] if x['family'] not in ['MiniMax','混元 Hunyuan']]
# Reverse the two replacements to verify every byte outside the intended objects.
cursor=0;rebuilt=[]
for start,end,replacement in sorted(spans):rebuilt.append(s[cursor:start]);rebuilt.append(replacement);cursor=end
rebuilt.append(s[cursor:]);assert ''.join(rebuilt)==new
writes[p]=new.encode();writes[D/'maintenance-preservation.json']=pack({'HANDOFF_first_LF_insertion':True,'HANDOFF_historical_tail_bytes':12558,'HANDOFF_historical_tail_sha256':tail,'implementation_log_prefix_unchanged':True,'only_MiniMax_and_Hunyuan_objects_changed':True,'other_inbox_bytes_preserved':True,'formal_docs_and_labs_unchanged':True,'old_cache_files_verified':1300,'Lab144_files_verified':136})
for p,data in writes.items():assert not p.exists() or p.relative_to(R).as_posix() in maintenance
for p,data in writes.items():p.write_bytes(data)
print({'passed':True,'cache_files':len(cache),'sources':len(m['sources']),'paper_pages':18,'original_pages':10,'drafts':2,'formal_content':316,'goal':'active'})
