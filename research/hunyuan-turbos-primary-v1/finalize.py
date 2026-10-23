from pathlib import Path
import json,hashlib,subprocess,copy
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def put(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']
proofs={n:read(D/(n+'.json')) for n in ['version-review','lineage-review','report-arithmetic','state-budget-reference','draft-check','preservation-check']};assert all(v['passed'] for v in proofs.values());assert proofs['draft-check']['strict_display_formulas']==6
for row in proofs['draft-check']['files']:assert rec(R/row['path'])['sha256']==row['sha256']
for p in D.glob('*.status.json'):
 code=read(p)['exit_code'];assert code==(1 if p.name=='public-list-v1.status.json' else 0),(p.name,code)
cache=proofs['preservation-check']['new_cache_files'];sources=read(R/'research/manifests/hunyuan-turbos-primary-v1.json')['unique_network_sources']
report=f'''# TurboS报告、T1发布资料与后续版本线索

2026-10-24，父{parent}，上一goal turn为progress。Goal active。本批主线转入TurboS/T1历史语言路线；正式仍323内容+7导航，未创建Lab147或正式页面，未公开仓库/Pages。

## 实际阅读与去重

TurboS固定仓库870eadc2的26页报告文本全读，含作者、参考文献与附录标题；原页1/4/5/7/8/14/15/16/17/26实际查看，覆盖5图、5表和精度/架构段。逐页具体观察见hunyuan-turbos-pages-v1.jsonl；引用文献列表不等于被引论文通读。README全部文字与3张配图实际查看。

固定TurboS3仓库4a5f4b33仍是TurboS标题，25页旧报告与主报告按144原始差异块逐一阅读映射；同一TurboS仓库Figures下另有25页PDF，与S3文件不同SHA但全部25页提取文本同字节，沿已读基底去重。arXiv v1/v2/v3分别26页，对主报告29/1/3差异块全部读完；没有重复计3篇论文。新全文论文信用仅1。对齐只证明对应文本关系，不声称不同文件全部像素相同。

旧25页版本有top8而正文仍top7，缺架构标题和附录，加一处科学题verifier用于拒绝采样的句子，并改作者名单/排版。v1还改编号和作者排列；v2仅水印/页眉；v3另有一处作者名次序。arXiv提交日期5月21日、5月22日、7月4日，与PDF页眉5月23日、6月12日、7月8日分开记录。S3 README的PDF相对文件名和3个Figures图路径均不在固定tree，不把该仓库当第三代新架构证据。

T1 c5652457的中英文README全部文字实际读过；共同链接的logo、14任务表、8任务柱图都实际查看。两张技术图来自官方说明链接的外部ronggan123/image仓库，固定当前commit和SHA，只证明本次取得的图像，不证明2025历史图像身份。T1-Preview中型底座与正式TurboS底座分开。96.7%是后训练阶段算力比例，2倍解码与50%稳定性缺完整实验定义；不扩大为全程成本或确定性能保证。

官方云文档只读明确范围：发布历史24–160及416–505行、退役公告24–130行、短T1发布正文，以及ADP中T1/TurboS/HY2.0四行输入输出限制。其余产品、迁移步骤和公告全表不标通读。确认2025-03-21正式T1，HY2.0 Think/Instruct产品记录为2025-11-09/11-11；2026-06-22所列旧语言API停服，原平台9月30日整体停服。这些是平台限定的历史事件，不推断全腾讯产品状态。

## 未闭合的HY2.0来源

定向搜寻找到一篇明确自称转载的腾讯云社区文章，内含406B/32B等技术数字。已从公开页面sourceLink定位微信原文；web打开失败，直接下载返回环境验证页，未得到原文。因此这些转载参数和训练细节没有升级成已核一手架构。

官方当前主页只返回JS壳，沿页面实际脚本定位publicList接口。首次把页面origin当API根得到404；继续检查createAxiosInstance中的官方host映射，改到api.hunyuan.tencent.com同一公开只读接口，成功取得11条当前公开目录元数据，没有HY2.0。没有调用inner/admin/login等接口、没有读取任何私人内容；目录不包含某项不等于整网不存在。上述源与失败均保留，HY2.0完整原始技术材料仍需续查。

## 数值核对改变了哪些讲法

表2的25行和表4的23行均从原页核对后转录。提取文本原有数字/行标签错位，不能直接当表格真值。预训练对Llama共11可比行9胜2负，对DeepSeek共25行20胜5负，对Qwen共11行6胜1平4负；这些只是该表逐行关系，不是统一评测下的新排名。指令HumanEval89低于其余六列。

23项中AlignmentBench、MTBench先从10分转换到100分，再等权平均：TurboS为78.6869565，原表AVG77.9；七列中只有Doubao按这一口径四舍五入与原AVG一致。未知权重/聚合方式保留，不把自己的平均改成作者原成绩。T1当前图表对R1为4胜2平8负，同样不制造综合排名。

表5输出1207.8/2283.5/2979.2的比例为52.8925%和40.5411%。原文混合6000题、30%STEM、每题5次；未证明与另一个Arena集合等质量，词元数量不直接等于费用。附录图5的TurboS-20250416 Rank UB7、StyleCtrl13、score1356±7/4863票，分数排序、统计排名与风格控制结果分开。

架构公开7A+57M+64F合128，但AMF和MF两种块的任意组合必有M=F；7AMF+50MF只能121构件。本批以算术明确该重建缺口，不自行补7F，也不把H/Q当SSM投影头维。报告的16T基础、300B退火、30B/20B长文阶段按相加口径为16.35T；单独标注这种阶段加和假设。

## 原创参考与候选

5461条短仿射序列，92844前缀、109227两段切分、16383局部贡献合并和64结合律检查精确通过；涵盖零衰减重置、恒等padding、非交换顺序。另核3长度×4状态精度的标量舍入，BF16明确采用先FP32再最近偶数转换；8192步时FP32约0.99972427、FP16约0.75585938、BF16约0.25，只是标量例子，不是Mamba模型曲线。96组条件形状计算把KV、SSM精度和未知头维分开，不伪造实测显存。

三个候选model/paper/T1各8节6自查题，Lab147完整设计8节，共6个展示公式严格KaTeX与本地链接检查通过。Lab147计划原创双文档账本、独立解释器、纯注意力/纯状态/混合对照、自主模式、状态/卷积/KV缓存、分支快照、CPU梯度/恢复/读隔离、完整3seed训练与RL设计、单GPU/DDP/CP/EP至8卡。当前尚未创建实验源码，实际训练/生成/多GPU没有发生。

## 保存与接续

本批{sources}个独立网络源、{cache}个原始或派生缓存有SHA，上游PDF/网页/脚本/图像都留.references且不提交。原始gzip网页直接UTF8读取失败后，按magic字节解压为另文件；原网络体保留。1698旧缓存、72Lab145、99Lab146、90最新正式源、六份候选锁保持，docs/labs跟父提交同字节。0新模型前向/训练/GPU/生成API/权重/依赖/代理/费用；没有浏览器或预览。

下一固定阅读Mamba2原始算法及采用实现，核必要CPU状态/卷积/分块/梯度合同，落实Lab147，再进入TurboS/T1正式讲解、带读与实验交互。HY2.0原始材料继续查，其他混元语言/多模态、所有既定家族、Datawhale实际阅读和整书最终验收公开保持。旧B听核与旧独立审阅授权不转移，持续私有commit/push，不标complete。
'''
rp=R/'research/reading/hunyuan-turbos-primary-v1.md';assert not rp.exists();rp.write_text(report,encoding='utf8',newline='\n')
accept={'date':'2026-10-24','parent_commit':parent,'goal':'active','passed_bounded_primary_research':True,'formal_content':323,'navigation':7,'new_primary_full_paper_credit':1,'primary_text_pages':26,'primary_visual_pages':10,'other_PDF_text_mappings':5,'README_linked_image_views':6,'including_logo_only':1,'T1_CN_EN_text_read':True,'HY2_full_original_technical_read':False,'HY2_reprint_parameters_adopted_as_primary':False,'new_Datawhale_credit':0,'table_rows':{'base':25,'instruction':23,'T1':14},'strict_display_formulas':6,'candidate_pages':3,'complete_lab_design_sections':8,'affine_sequences':5461,'affine_prefix_checks':92844,'two_chunk_checks':109227,'local_contribution_checks':16383,'associativity_checks':64,'conditional_memory_geometries':96,'new_model_forward_training_GPU_calls':0,'new_model_API_generation_calls':0,'new_dependencies':0,'new_agents':0,'fees':0,'new_cache_files':cache,'network_source_files':sources,'old_cache_unchanged':1698,'Lab145_files_unchanged':72,'Lab146_files_unchanged':99,'latest_formal_files_unchanged':90,'six_previous_candidate_locks_unchanged':True,'Lab147_implemented':False,'formal_integration':False,'browser_preview':False,'family_complete':False,'whole_book_complete':False,'public_release':False,'next':'Adopted Mamba2 algorithm/source andCPU contracts, originalLab147, formaltopics; HY2 primarygap remains; fullgoal scope retained','evidence':{k:rec(D/(k+'.json')) for k in proofs}}
ap=R/'research/hunyuan-turbos-primary-acceptance-v1.json';put(ap,accept)
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
note=f'''
> **最新续作定位（TurboS/T1原文首批完成）**：2026-10-24，Goal active，父a078e313。TurboS26页文本/10原页、5PDF变体映射、T1中英说明/链接图、官方时间线已核；详reading/hunyuan-turbos-primary-v1.md与hunyuan-turbos-primary-acceptance-v1.json。TurboS3固定仓库为旧版同题报告，不当独立新代；HY2.0仅一手事件/接口/退役，完整原技术文章仍待固定。
>
> **发现与检查**：AMF/MF无法直接还原7A57M64F；23项等权78.69与原AVG77.9分开；UB7/StyleCtrl13、输出词元比与费用分开。25/23/14表格行核原图；5461仿射序列、92844前缀/109227切分/16383贡献/64结合律、96条件资源与标量精度算例通过。三候选8节6题、Lab147完整8节设计/6严格式，尚无Lab147实现。
>
> **下一与保留**：固定读Mamba2采用算法/源码→必要CPU合同→Lab147→正式页/交互；HY2.0原文续查，混元其余语言/多模态、家族/Datawhale/整书公开范围不缩。新{cache}缓存/{sources}网络源有SHA，旧1698缓存/72Lab145/99Lab146/90正式源/六候选锁保持；正式323+7。0新模型/GPU/生成API/依赖/代理/费用，无browser/preview；旧B与旧审阅不扩，私有持续备份，未公开/complete。
>

'''
for name,add in [('HANDOFF.md',note),('research/first-edition-remaining-20261021.md','\n> 2026-10-24续更：TurboS/T1原文首批、版本映射与三候选/Lab147完整设计完成，详reading/hunyuan-turbos-primary-v1.md。下一Mamba2采用算法/源码/CPU合同和Lab147；HY2原文缺口仍在，其他家族/多模态/Datawhale/整书公开范围保留。正式323+7、Goal active、未公开。\n\n')]:
 p=R/name;b=p.read_bytes();i=b.index(b'\n')+1;data=add.encode();p.write_bytes(b[:i]+data+b[i:]);assert p.read_bytes().replace(data,b'',1)==b
p=R/'research/implementation-log.md';b=p.read_bytes();addition=('\n\n## 2026-10-24 TurboS/T1原文与状态预算研究\n'+note).rstrip()+'\n';p.write_bytes(b+addition.encode());assert p.read_bytes().startswith(b)
inbox=R/'research/model-source-inbox.json';s=inbox.read_bytes().decode();decoder=json.JSONDecoder();start=s.rfind('{',0,s.index('"family": "混元 Hunyuan"'));old,n=decoder.raw_decode(s[start:]);end=start+n;part=s[start:end];a=part.rfind('{',0,part.index('"name": "TurboS与后续推理线"'));entry,z=decoder.raw_decode(part[a:]);b=a+z;entry=copy.deepcopy(entry)
entry['sources'][0]['reading']='full26page_report_text;10visual_pages;README_and3images;fixed_variants_mapped'
entry['sources'][1]['reading']='same_TurboS_older25page_report_mapped_via144_read_differences;README_missing4relative_targets;not_separate_model_evidence'
entry['sources'].append({'name':'Hunyuan-T1 official release','url':'https://github.com/Tencent/llm.hunyuan.T1','pinned_commit':'c5652457d8e4d8dd3003a731fa5f5c6c6a3c021e','reading':'CN_and_EN_full_text;3linked_images_current_identity_fixed'})
entry.update(state='TurboS_report_T1_release_read_HY2_lineage_partial_adopted_source_and_Lab147_next',next='固定Mamba2原始算法/采用源码与必要CPU合同，落实Lab147后正式集成；HY2.0原始技术说明继续定位。',reading='reading/hunyuan-turbos-primary-v1.md',acceptance='hunyuan-turbos-primary-acceptance-v1.json',candidates=['hunyuan-turbos-primary-v1/model-candidate.md','hunyuan-turbos-primary-v1/paper-candidate.md','hunyuan-turbos-primary-v1/t1-candidate.md'],design='hunyuan-turbos-primary-v1/experiment-design.md',TurboS3_distinct_model_confirmed=False,HY2_full_original_technical_read=False,full_adopted_source_read=False,Lab147_implemented=False,formal_integration=False,model_forward_calls=0,GPU_executed=False)
nl='\r\n' if '\r\n' in part else '\n'
def fmt(v,indent):
 lines=json.dumps(v,ensure_ascii=False,indent=2).splitlines();return lines[0]+''.join(nl+' '*indent+x for x in lines[1:])
part=part[:a]+fmt(entry,6)+part[b:]
for key,value in [('state','Large_Dense_A13B_formal_done_TurboS_T1_primary_done_HY2_partial_family_incomplete'),('next','继续TurboS/T1采用算法源码与Lab147；HY2原文续查及其余混元/家族/多模态/Datawhale/整书公开。'),('last_checked','2026-10-24'),('reading_records',old['reading_records']+['reading/hunyuan-turbos-primary-v1.md','reading/hunyuan-turbos-pages-v1.jsonl','reading/hunyuan-turbos-files-v1.jsonl'])]:
 k=part.rindex('"'+key+'":');vstart=part.index(':',k)+1
 while part[vstart].isspace():vstart+=1
 _,vend=decoder.raw_decode(part[vstart:]);part=part[:vstart]+fmt(value,4)+part[vstart+vend:]
updated=s[:start]+part+s[end:];new=json.loads(updated);previous=json.loads(s);nf=next(x for x in new['families'] if x['family']=='混元 Hunyuan');assert nf['entries'][:2]==old['entries'][:2] and nf['entries'][3:]==old['entries'][3:];assert [x for x in new['families'] if x['family']!='混元 Hunyuan']==[x for x in previous['families'] if x['family']!='混元 Hunyuan'];assert updated[:start]==s[:start] and updated[start+len(part):]==s[end:];inbox.write_bytes(updated.encode())
put(D/'maintenance-preservation.json',{'passed':True,'HANDOFF_and_remaining_firstLF_insertions_only':True,'implementation_log_append_only':True,'other_Hunyuan_entries_and_families_preserved':True,'outside_Hunyuan_raw_bytes_preserved':True,'files':[{'before':rec(D/'before'/x),'after':rec(R/x)} for x in maintenance]})
lock=[D/n for n in ['model-candidate.md','paper-candidate.md','t1-candidate.md','experiment-design.md','draft-check.json','version-review.json','lineage-review.json','tables-transcribed.json','report-arithmetic.json','state-budget-reference.json','preservation-check.json','cache-file-index.json']]+[ap,rp,R/'research/manifests/hunyuan-turbos-primary-v1.json',R/'research/reading/hunyuan-turbos-pages-v1.jsonl',R/'research/reading/hunyuan-turbos-files-v1.jsonl'];put(D/'final-draft-source-lock.json',[rec(p) for p in lock]);print({'passed':True,'goal':'active','formal_content':323,'new_cache_files':cache,'source_lock':len(lock),'HY2_full_original_technical_read':False,'Lab147_implemented':False})
