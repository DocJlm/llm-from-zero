from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='272f60011b3018331cfbbcd9de14bec2e92111a2'
assert not (R/'research/maxproof-methods-acceptance-v1.json').exists()
for label in ['intake-v1','extract-v3','render-v1','media-v1','arithmetic-v1','draft-v1','reading-v1']:assert read(D/(label+'.status.json'))['exit_code']==0
for label in ['extract-v1','extract-v2']:assert read(D/(label+'.status.json'))['exit_code']==1
a=read(D/'arithmetic-check.json');c=read(D/'draft-check.json');r=read(D/'previous-reading-reconciliation.json');assert a['passed'] and c['passed'] and sum(a['counts'].values())==231
assert len(r['paper_text_pages_read'])==33 and r['paper_text_pages_pending']==list(range(34,72)) and len(r['paper_images_viewed'])==15 and r['blog_images_viewed']==6 and not r['new_full_report_read']
assert c['candidate_sections']==c['full_design_sections']==8 and c['answers']==6 and c['strict_display_formulas']==3
cache=read(D/'cache-file-index.json');assert len(cache)==156
for row in cache:assert sha(R/row['path'])==row['sha256']
old=[]
for batch in read(R/'research/minimax-speech-formal-v1/asset-check.json')['old_cache']:
 rows=read(R/'research'/batch['batch']/'cache-file-index.json');assert len(rows)==batch['files_unchanged']
 for row in rows:assert sha(R/row['path'])==row['sha256']
 old.append({'batch':batch['batch'],'files_unchanged':len(rows)})
assert sum(x['files_unchanged'] for x in old)==1144
previous=read(R/'research/minimax-speech-formal-v1/final-source-lock.json');assert len(previous)==78
for row in previous:assert sha(R/row['path'])==row['sha256']
for row in read(R/'research/reference-voice-lab-v1/lab-file-index.json'):assert sha(R/row['path'])==row['sha256']
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','docs','labs'],cwd=R).strip()
catalog=read(R/'docs/.vitepress/theme/data/catalog.json');assert sum(x['kind']!='navigation' for x in catalog)==314 and sum(x['kind']=='navigation' for x in catalog)==7
ex=read(D/'extraction.json');assert len(ex['normalization']['unmapped'])==8 and ex['normalization']['joined_surrogate_pairs']==5915 and ex['blog']['same_as_previous_body']
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
accept={'date':'2026-10-23','parent_commit':parent,'previous_goal_turn':'progress','goal':'active','scope':'MaxProof methods reading and original checks; fullpaper andformal integration incomplete','paper_version':'2606.13473v1','paper_total_pages':71,'paper_text_pages_read':list(range(1,34)),'paper_text_pages_unread':list(range(34,72)),'paper_original_pages_viewed':r['paper_images_viewed'],'blog_body_lines_read':155,'blog_images_viewed':6,'new_cache_files':156,'old_cache':old,'previous_formal_source_files_unchanged':78,'Lab143_files_unchanged':57,'arithmetic_case_counts':a['counts'],'arithmetic_cases':231,'source_math_checks':['p31 printed9 equals8; n9 exact factor argument; valid replacement225','p29 congruence and ascending weight invariant refuted by legal transitions','Table4 R4 count8 vs prose9; trajectory differences retained','Python membership differs from continuous interval'],'source_protocol_differences':['reward scale0–1 vs0–7','RFTaccept no_errors/minor_gaps vsstrictno_errors','earlystop tournament perfectonly vsalways topK','verifier training split and reference-input contract incomplete'],'candidate':c,'formal_content':314,'navigation':7,'new_neural_model_runs':0,'generation_API_calls':0,'GPU_runs':0,'new_dependencies':0,'cloud_fees':0,'new_agents':0,'new_Datawhale_credit':0,'new_audio_listening':False,'old_B_audio_confirmation_preserved':True,'full_report_read':False,'full_contest_proofs_independently_verified':False,'upstream_full_report_credit':0,'old_policy_blocked_temp_directories_untouched':True,'failures_preserved':['Own broad rg scan stopped after specific cache discovery;exit1','fitz absent in existing venv;noinstallation','extractv1 failed on8 unpaired surrogate code units','extractv2 fallback pdftotext binary absent','extractv3 retains8 markers;PDF p8/p16 inspected,p50 remainsunread'],'all_started_commands_terminal':True,'new_browser_or_preview':False,'public_release':False,'full_edition_acceptance':False,'next':['Read appendixD p34–71 and record actual verification scope','Implement Lab144 originalproofkernel,search/checkpoint andboundedmodel checks','FormalMaxProof/Lab144 pages,widgets,downloads andbrowseracceptance','Otherfamilies,multimodal,Datawhale,fullbook acceptance andpublicrelease']}
reading='''# MaxProof方法阅读与原始算术核查（部分报告）

2026-10-23，父272f60011b3018331cfbbcd9de14bec2e92111a2。上一Goal轮为progress；本轮继续active，未缩小整书范围。

本批实际读arXiv2606.13473v1第1–33页文字，含正文、参考目录、A/B/C和D引言；71页中的第34–71页完整模型解答尚未读。实际查看PDF第1、6、7、8、9、11、16、17、19、20、21、26、27、29、31页，其他渲染图不计已看。博客155行正文和6张静态图全部已读；正文与旧H3批缓存同SHA，旧条目当时仅取得未读，现新增正文阅读，不重复冒领信用。

主要发现与逐项处理见[maxproof-primary-v1/source-findings.md](../maxproof-primary-v1/source-findings.md)。第31页专家反例算式实际为8；本书用精确因子对证明9不满足，并以225给出另一个有效反例，仅否定相应全称分类。第29页同余和递增权重不变量有整数反例；不据此判定原巨大目标是否可达。表4/正文/图8轮次冲突、修补接收条件、早停最终集合、评分尺度与参考解答输入合同分别保留，未猜测真实内部实现。

原创算术实际通过16独立误判、5相关混合、12早停、144复合奖励、6非传递括号、48预算情形，共231组，另有来源算术与表格核对。四判断共同错误不自动按独立概率下降；FPR/FDR/联合比例按各自分母；默认完整搜索条件下681角色调用仅为算式，不是实测。0新神经模型、生成API、GPU、依赖、费用或代理。

已写八节六解答的带读候选和八节完整Lab144实施设计；3个展示公式严格KaTeX通过，2个本地链接目标存在。候选明确未正式集成，Lab144实现/便携包/网页均未完成。正式仍314内容+7导航，本批未改docs/labs，无新增网站构建或浏览器验收要求。

新156缓存均有SHA。核原1144缓存、前批78正式源与57Lab143文件字节保持。PDF提取先遇旧pdftotext把数学Unicode拆开，5915可配对项归一，8处不配对保留显式标记；原始输出及两次失败脚本/日志保留。p8根号/权重横线及p16索引已按原图阅读；p50所在未读附录仍待。备用二进制不存在及fitz缺失均未触发安装。宽范围rg进程7160核命令后停止，不作阅读证据。

来源原件仅存.references不提交；arXiv许可链接为CC BY-NC-ND4.0，正文/图不复制发布。博客脚本/导航不计阅读，arXivHTML仅取得，GitHub组织内MaxProof查询为空只能说明该次查询结果。没有新增Datawhale通读或全报告通读信用，旧Lab114B试听确认保留且不转移。

下一步先续读D的34–71页，再原创Lab144实现、完整设计落实和正式网页验收。其他模型家族、多模态、Datawhale及完整首版验收公开仍属goal；持续私有备份，尚未公开。
'''
writes={R/'research/maxproof-methods-acceptance-v1.json':pack(accept),R/'research/reading/maxproof-methods-v1.md':reading.encode(),R/'research/manifests/maxproof-primary-v1.json':pack({'date':'2026-10-23','parent_commit':parent,'paper':'https://arxiv.org/abs/2606.13473v1','paper_license_metadata':'http://creativecommons.org/licenses/by-nc-nd/4.0/','blog':'https://www.minimax.io/blog/minimax-maxproof-math-proof-evolution','cache_index':'../maxproof-primary-v1/cache-file-index.json','actual_reading':'../maxproof-primary-v1/reading-records.json','reading_summary':'../reading/maxproof-methods-v1.md','acceptance':'../maxproof-methods-acceptance-v1.json','full_report_read':False,'read_pages':[1,33],'pending_pages':[34,71],'new_Datawhale_credit':0})}
note='''

> **最新续作定位（MaxProof方法阅读，报告未读完）**：2026-10-23，Goal active，父272f6001。报告v1共71页，本批实读1–33文字/15原页；博客155行+6图读完，和旧H3缓存同正文SHA。34–71完整比赛解答仍未读，不能标全文或独立证明验收。详reading/maxproof-methods-v1.md、maxproof-methods-acceptance-v1.json。
>
> **本批成果**：八节六题带读候选+八节Lab144完整实施设计；3严格公式/2链接通过。231组原创概率/奖励/选择/预算算术通过；另核附录错误反例9实际8、有效替代225、错误不变量及图表轮次冲突。博客/论文修补接收、早停集合和奖励尺度差异保留，不推断发布内部实现。正式314+7不变。
>
> **下一步**：D第34–71页实际阅读与限定证明检查→Lab144原创建构/搜索/恢复/必要模型小检查→MaxProof正式页/交互/包/本地验收；再其余家族/多模态/Datawhale/整书验收公开。新156缓存有SHA，旧1144缓存/78正式源/57Lab143不变；0新模型/GPU/生成API/费用/依赖/代理/Datawhale信用。旧B试听不转移；原提取失败和8显式Unicode标记保留，p50未读。持续私有备份，未公开/complete。
>
'''
p=R/'HANDOFF.md';raw=p.read_bytes();i=raw.index(b'\n')+1;writes[p]=raw[:i]+note.replace('\n','\r\n').encode()+raw[i:];tail=hashlib.sha256(writes[p][-12558:]).hexdigest();assert tail=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
p=R/'research/implementation-log.md';addition=('\n\n## 2026-10-23 MaxProof方法阅读、来源差异与原创算术\n\n'+note.replace('> **','**').replace('\n>\n','\n\n')).rstrip()+'\n';writes[p]=p.read_bytes()+addition.replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';raw=p.read_bytes();i=raw.index(b'\n')+1;more='\r\n> 2026-10-23续更：MaxProof已读报告1–33/71文字、15原页与博客155行/6图；八节候选/设计、231原创算术完成本批。34–71完整解答未读，Lab144与正式页未制作；正式仍314+7。来源算术、图表和协议差异保留，详reading/maxproof-methods-v1.md；下一续读D，再实验/正式集成与其余整书范围。\r\n';writes[p]=raw[:i]+more.encode()+raw[i:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';start=s.rfind('{',0,s.index('"family": "MiniMax"'));obj,n=json.JSONDecoder().raw_decode(s[start:]);end=start+n;entry=next(x for x in obj['entries'] if x['name']=='MaxProof');entry.update({'state':'methods_blog_read_report_pages1_33_of71_read_D34_71_pending_candidate_design_ready','reading':'reading/maxproof-methods-v1.md','acceptance':'maxproof-methods-acceptance-v1.json','paper':'https://arxiv.org/abs/2606.13473v1','full_report_read':False,'formal_integration':False,'candidate':'maxproof-primary-v1/paper-candidate.md','design':'maxproof-primary-v1/experiment-design.md','next':'Read appendixD p34–71; then implementLab144 andformal integration'});obj['state']='MiniMax_formal_through_Speech_MaxProof_methods_partial_remaining';obj['next']='MaxProof附录D34–71实读，再Lab144与正式集成；其余家族/多模态/Datawhale和整书验收公开继续。';obj['reading_records'].append('reading/maxproof-methods-v1.md');obj['last_checked']='2026-10-23';ls=json.dumps(obj,ensure_ascii=False,indent=2).splitlines();replacement=ls[0]+''.join(nl+'    '+x for x in ls[1:]);new=s[:start]+replacement+s[end:];assert new[:start]==s[:start] and new[start+len(replacement):]==s[end:];json.loads(new);writes[p]=new.encode()
writes[D/'maintenance-preservation.json']=pack({'HANDOFF_first_LF_insertion':True,'HANDOFF_historical_tail_bytes':12558,'HANDOFF_historical_tail_sha256':tail,'implementation_log_prefix_unchanged':True,'non_MiniMax_bytes_unchanged':True,'old_cache_files_verified':1144,'previous_formal_source_files_verified':78,'Lab143_files_verified':57})
writes[D/'final-draft-source-lock.json']=pack([rec(D/x) for x in ['paper-candidate.md','experiment-design.md','source-findings.md','check-arithmetic.py','arithmetic-check.json']])
for p,raw in writes.items():assert not p.exists() or p.relative_to(R).as_posix() in maintenance;p.write_bytes(raw)
print(json.dumps({'passed':True,'paper_read_pages':33,'paper_pending_pages':38,'blog_body_read':True,'arithmetic_cases':231,'formal_content':314,'goal':'active'}))
