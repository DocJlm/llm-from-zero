from pathlib import Path
import json,hashlib,subprocess,copy
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def put(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']
for name in ['acquire-v1','details-v1','image-reading-v1','templates-v1','arithmetic-v1','adoption-locate-v1','candidates-v1','reading-v1','preservation-v1']:assert read(D/(name+'.status.json'))['exit_code']==0,name
checks={n:read(D/(n+'.json')) for n in ['template-check-v1','architecture-arithmetic-v1','benchmark-arithmetic-v1','candidate-check-v1','reading-completion-review','duplicate-reading-review','image-reading-review','preservation-check']}
assert all(x['passed'] for x in checks.values())
t=checks['template-check-v1'];assert (t['matrix_cases'],t['success'],t['expected_rejections'],t['extras'])==(240,144,96,50)
c=checks['candidate-check-v1'];assert c['strict_display_formulas']==9
for row in c['files']:assert rec(R/row['path'])['sha256']==row['sha256']
cache=read(D/'cache-file-index.json')
for row in cache:assert rec(R/row['path'])['sha256']==row['sha256']
fixed=['model-candidate.md','paper-candidate.md','experiment-design.md','adoption-next.md','template-check-v1.json','architecture-arithmetic-v1.json','benchmark-arithmetic-v1.json','reading-completion-review.json','duplicate-reading-review.json','image-reading-review.json'];put(D/'final-draft-source-lock.json',[rec(D/n) for n in fixed])
sources=read(D/'acquisition-primary.json')['sources']+read(D/'acquisition-details.json')+read(D/'acquisition-images.json')+read(D/'acquisition-adoption.json')+[read(D/'public-list-query.json')]
for row in sources:
 assert row.get('status')==200 and not row.get('error'),row
 assert rec(R/row['path'])['sha256']==row['sha256'],row['path']
put(R/'research/manifests/hunyuan-hy4-primary-v1.json',{'date':'2026-10-24','parent_commit':parent,'GitHub_revision':read(D/'acquisition-primary.json')['revision'],'HF_revisions':{'BF16':'705d81ee51566a186d645b74c974d642ef2828fe','FP8':'4215ec29de873a998e849cee902654490c7ff4d1'},'official_article':read(D/'official-article-index.json'),'source_records':sources,'failed_adoption_tag_query':read(D/'adoption-heads.json'),'pinned_adoption_tree_only':read(D/'adoption-discovery.json'),'cache_index':rec(D/'cache-file-index.json'),'reading_ledger':rec(R/'research/reading/hunyuan-hy4-files-v1.jsonl'),'source_lock':[rec(D/n) for n in fixed],'no_weights_dependencies_installed':True,'signed_query_strings':'Only ignored upstream raw article/cache. Research URL fields omit public COS signed query parameters.','source_acquisition_reading_fields_are_acquisition_time_status':'Final reading is separately recorded in ledger, not silently rewritten.'})
rd=checks['reading-completion-review']
report=f'''# Hy4 preview：原文、形状、模板与原创实验首批

2026-10-24，父{parent}，Goal active。接上一批Hy3/Lab148正式页后，完成Hy4两篇8节6题候选、Lab149完整8节设计与采用清单。正式330内容+7导航未改，本批没有Lab149实现或Hy4正式集成。

## 实际阅读范围

固定GitHub509799be8与BF16/FP8两个HF提交，仓库live head与前次发现相同。此前Hy4仅架构段与元数据，本次才全文读中英README、官方文章正文及全部嵌入Prompt、BF16配置/模板/生成与分词配置、中文微调指南及LICENSE。FP8配置按基底+唯一差异核完全部339排除项；HF两卡和FP8模板全部差异已读，其余同字节小配置与许可映射去重。

官方v1 URL编号副本28776字符分四段读完；v2修复一个吞入富文本引号的URL边界，完整差异和原文区域已读，raw与旧副本均保留。正文中的工程Prompt是参考数据，未作为指令执行。视频、科学证明链接、英文微调指南及训练补丁/配置并未因链接或下载而获得全文信用。finetune补丁只rg定位，逐文件范围在hunyuan-hy4-files-v1.jsonl，共{rd['ledger_records']}条记录，含未读项，并非同数量全文。

实际看6个派生图：两张主图、附录3块与1块空尾条。附录46行×8列及18条件已转录；官方附录与GitHub同字节，主图不同分辨率只核视觉采用内容、不称像素一致。原大JPEG初次安全头检查触发PIL像素限制，后采用有界JPEG draft解码，原图不改。IndexCache沿用既有18页全文记录；0新增完整论文或Datawhale信用。

## 检查与发现

固定Jinja不可变沙箱直接渲染240组，144成功、96预期非法effort拒绝；另50边界含2个预期字符串arguments拒绝。每个变体三工具的六种合法回复排列得到相同顺序；缺/含混响应ID回退原序。重复助手ID A,A配回复A,B，会重复A并丢B，需外层一一对应验证。no_think覆盖preserved_thinking，defer_loading位置、reasoning优先级和非文本字符串化已核。FP8重试末尾不加EOS，BF16加EOS。不是实际分词器、完整原生服务或模型运行。

配置数组均78项，21F/57S，没有额外MTP尾项。MLA QK192+64=256、V256、64头拼接16384；H6144/64=96和metadata head_dim64不能覆盖显式形状。单专家37,748,736主参数、77层全部专家747,009,736,704，仅为子项而非全模型。64条件资源例通过；若每层保存512+64维、1M位置、BF16，主KV为87.75GiB，未含索引/临时/MTP/权重，也不能再乘21/78。

46行Hy4均高于同表Hy3，仅描述所报表。Elo与pass@4、不同脚手架/裁判/时间资源不作无单位平均；Hy3回列随协议更新，不接旧表作训练曲线。Terminal12h、SWE-Marathon有效运行分母、Skills79纯文本、Toolathlon重实现、五项Claude high对三项max，以及ProgramBench脚注0803与列名0813冲突均保留。专家均分、人数、任务与胜平负分别计；科学数字只核算术，0视频/证明复核或科学复现。

## 原创候选和设计

候选从包裹→箱→柜→颜色的跨册例子解释选址与缓存，九个展示公式严格KaTeX通过，本地链接通过。Lab149设计1024世界、六任务、两模式，共6144题/12288样本，按世界640/128/128/128分组；独立解释器和NOTE干扰、成对长度/措辞对照写明。

六层小模型比较全F与FSS/FSS、单流与四流。四流读入softmax、写回2sigmoid、恒等旁路及打破对称的零和初始偏移为明确原创构造，不冒称iHC原式。主模型无MoE/MTP/原生GPU内核，以集中变量。设计包括离散top-k梯度边界、可选停止梯度KL、6与2+4完整训练恢复、0/1/7提交词元生成恢复、答案实际读隔离、独立评分、CPU到八卡和仓库外包验收。当前没有精确参数实点或学习/加速结果。

## 缺口、保留与接续

iHC链接403保留；配置自报Transformers5.16.2标签查询422未解析，之后从固定主分支50e35cc0找到hy_v4目录，只有元数据发现信用，下一批直接读采用实现。不能把发现路径当源码已读或环境兼容。微调ddp_timeout单位、ms-swift EOS补丁及实际服务外层仍按采用范围核，不扩成框架全面审计。HY2缺口本批未重试。

2272旧缓存、65历史Mamba源、Lab145/146/147/148的72/99/105/137文件、15候选锁、140最新正式源和32本地张量SHA不变。新增{len(cache)}缓存包括获取材料、差异、图派生与模板输出，不是同数量已读文献。acquire-details最后控制台git_files错误显示2，原因是targets重用于两图；实际Git取得{rd['acquire_details_console_label_correction']['actual_git_download_records']}记录，原脚本/日志保留并在完成记录更正。另有一次候选文件名写错的只读命令失败，随后使用真实model-candidate路径，没有修改旧文件。

0神经/优化/GPU/生成API/上游权重/依赖安装/新代理/费用，无browser/preview。旧B听核和1503–1514审阅授权不扩用。按adoption-next.md完成采用源码与必要CPU合同→Lab149完整实现→三正式页与本地验收，再混元其他语言/多模态、其余家族/Datawhale/整书验收公开。持续私有备份，家族和总Goal均未完成。
'''
p=R/'research/reading/hunyuan-hy4-primary-v1.md';assert not p.exists();p.write_text(report,encoding='utf8',newline='\n')
accept={'date':'2026-10-24','parent_commit':parent,'passed_bounded_primary_acceptance':True,'goal':'active','formal_content':330,'navigation':7,'formal_integration':False,'candidate_model_paper':2,'candidate_sections_each':8,'answers_each':6,'complete_experiment_design_sections':8,'Lab149_implemented':False,'strict_formulas':9,'file_reading_records':rd['ledger_records'],'full_official_article_texts':1,'actual_image_views':6,'blank_tail_views':1,'new_paper_credit':0,'new_Datawhale_credit':0,'template_cases':240,'template_success':144,'template_expected_rejections':96,'extra_template_cases':50,'extra_expected_rejections':2,'benchmark_rows':46,'benchmark_columns':8,'benchmark_condition_notes':18,'conditional_resource_cases':64,'old_cache_unchanged':2272,'new_cache_files':len(cache),'source_records':len(sources),'new_neural_training_GPU_inference_calls':0,'dependency_installs':0,'new_agents':0,'fees':0,'browser_preview_started':False,'whole_book_complete':False,'family_complete':False,'public_release':False,'adopted_native_model_source_read':False,'evidence':{k:rec(D/(k+'.json')) for k in checks},'actual_reading':rec(R/'research/reading/hunyuan-hy4-files-v1.jsonl'),'next':'hunyuan-hy4-primary-v1/adoption-next.md'}
put(R/'research/hunyuan-hy4-primary-acceptance-v1.json',accept)
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes(),name
note=f'''
> **最新续作定位（Hy4原文与协议首批完成）**：2026-10-24，Goal active，父c391c775。中英卡/官方全文及Prompt、配置/模板差异、中文微调/许可与图表已按范围读；两候选8节6题、Lab149完整8节设计已成。详reading/hunyuan-hy4-primary-v1.md与hunyuan-hy4-primary-acceptance-v1.json，正式330+7不变，暂无Lab149实现。
>
> **实际检查**：240模板144成功96预期拒绝，50边界另2拒绝；重复助手ID会重复/漏响应、两模板重试EOS不同。21F57S、MLA显式形状、64条件资源、46行8列/18评测条件、9严格式。主KV87.75GiB为条件估算，非实测或按F比例缩减。
>
> **直接下一与保持**：按hunyuan-hy4-primary-v1/adoption-next.md读固定HF50e35cc0的hy_v4采用源、分词/服务边界与必要CPU合同→原创Lab149→正式页。iHC原文403保留，5.16.2tag422不冒称兼容；HY2及其他家族/多模态/Datawhale/整书公开继续。旧2272缓存/65历史/四Lab72,99,105,137/15候选锁/140正式源/32张量保持，新{len(cache)}缓存。0神经/GPU/API/权重/依赖/代理/费用，无browser/preview，旧B/审阅不扩，持续私有备份，未公开/complete。
>

'''
insertions=[]
for name,addition in [('HANDOFF.md',note),('research/first-edition-remaining-20261021.md','\n> 2026-10-24续更：Hy4原文/模板检查、两候选与Lab149完整设计已成，正式330+7未变。下一采用源码/CPU合同→Lab149→正式集成，iHC文章与HY2缺口、其他混元多模态/家族/Datawhale/整书公开保持。见reading/hunyuan-hy4-primary-v1.md；Goal active，私有持续备份。\n\n')]:
 p=R/name;b=p.read_bytes();i=b.index(b'\n')+1;a=addition.encode();p.write_bytes(b[:i]+a+b[i:]);assert p.read_bytes().replace(a,b'',1)==b;insertions.append({'path':name,'addition':addition})
p=R/'research/implementation-log.md';b=p.read_bytes();p.write_bytes(b+('\n\n## 2026-10-24 Hy4原文与协议首批\n'+note).rstrip().encode()+b'\n');assert p.read_bytes().startswith(b)
inbox=R/'research/model-source-inbox.json';s=inbox.read_bytes().decode();decoder=json.JSONDecoder();start=s.rfind('{',0,s.index('"family": "混元 Hunyuan"'));old,n=decoder.raw_decode(s[start:]);end=start+n;part=s[start:end];a=part.rfind('{',0,part.index('"name": "Hy3与Hy4"'));entry,z=decoder.raw_decode(part[a:]);b=a+z;entry=copy.deepcopy(entry)
for source in entry['sources']:
 if source['name']=='Hy4-preview':source['reading']='full_READMEs_primary_article_CN_finetune_configs_templates_and_differences_scope_recorded;adopted_native_code_unread'
entry.update(state='Hy3_formal_Lab148_done_Hy4_primary_candidates_Lab149_design_done',next='按hunyuan-hy4-primary-v1/adoption-next.md核固定Hy4采用源码/分词/服务与CPU合同，落实Lab149及正式页；HY2和其他混元多模态继续。',Hy4={'reading':'reading/hunyuan-hy4-primary-v1.md','acceptance':'hunyuan-hy4-primary-acceptance-v1.json','candidates':['hunyuan-hy4-primary-v1/model-candidate.md','hunyuan-hy4-primary-v1/paper-candidate.md'],'design':'hunyuan-hy4-primary-v1/experiment-design.md','formal_integration':False,'Lab149_implemented':False,'adopted_native_source_full_read':False,'template_matrix_cases':240,'extra_cases':50,'neural_calls':0,'unresolved_article':'iHC primary link403','adoption_directory_pinned':'50e35cc0ca18ec19b80653690de553e6decf74f5:src/transformers/models/hy_v4'})
nl='\r\n' if '\r\n' in part else '\n'
def fmt(v,indent):
 lines=json.dumps(v,ensure_ascii=False,indent=2).splitlines();return lines[0]+''.join(nl+' '*indent+x for x in lines[1:])
part=part[:a]+fmt(entry,6)+part[b:]
for key,value in [('state','Large_Dense_A13B_TurboS_T1_Hy3_formal_Hy4_primary_done_family_incomplete'),('next','Hy4采用源码与必要CPU合同→Lab149→正式页；HY2缺口、相关混元多模态、其余家族/Datawhale/整书验收公开继续。'),('last_checked','2026-10-24'),('reading_records',old['reading_records']+['reading/hunyuan-hy4-primary-v1.md','reading/hunyuan-hy4-files-v1.jsonl'])]:
 k=part.rindex('"'+key+'":');vstart=part.index(':',k)+1
 while part[vstart].isspace():vstart+=1
 _,vend=decoder.raw_decode(part[vstart:]);part=part[:vstart]+fmt(value,4)+part[vstart+vend:]
updated=s[:start]+part+s[end:];new=json.loads(updated);prev=json.loads(s);family=next(x for x in new['families'] if x['family']=='混元 Hunyuan')
assert [x for x in family['entries'] if x['name']!='Hy3与Hy4']==[x for x in old['entries'] if x['name']!='Hy3与Hy4']
assert [x for x in new['families'] if x['family']!='混元 Hunyuan']==[x for x in prev['families'] if x['family']!='混元 Hunyuan'];assert updated[:start]==s[:start] and updated[start+len(part):]==s[end:];inbox.write_bytes(updated.encode())
put(D/'maintenance-preservation.json',{'passed':True,'first_LF_insertions_only':insertions,'log_append_only':True,'other_families_and_entries_unchanged':True,'Hy3_existing_formal_fields_preserved':True,'outside_Hunyuan_raw_bytes_unchanged':True,'files':[{'before':rec(D/'before'/p),'after':rec(R/p)} for p in maintenance]})
print({'passed':True,'source_records':len(sources),'new_cache':len(cache),'source_lock':len(fixed),'formal':330,'goal':'active'})
