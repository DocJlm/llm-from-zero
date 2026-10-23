from pathlib import Path
import json,hashlib,subprocess,copy
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def put(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']
for name in ['acquire-v1','details-v1','images-v1','duplicates-v1','templates-v1','arithmetic-v1','candidates-v1','reading-v1','preservation-v1']:assert read(D/(name+'.status.json'))['exit_code']==0,name
checks={n:read(D/(n+'.json')) for n in ['template-check-v1','benchmark-arithmetic-v1','architecture-arithmetic-v1','candidate-check-v1','lineage-review','preservation-check']}
for x in checks.values():assert x['passed']
t=checks['template-check-v1'];assert (t['case_count'],t['success'],t['expected_rejections'])==(192,160,32) and len(t['extra_checks'])==9
c=checks['candidate-check-v1'];assert c['strict_display_formulas']==7
for row in c['files']:assert rec(R/row['path'])['sha256']==row['sha256']
fixed=['model-candidate.md','paper-candidate.md','experiment-design.md','adoption-next.md','template-check-v1.json','benchmark-arithmetic-v1.json','architecture-arithmetic-v1.json','lineage-review.json','duplicate-reading-review.json']
put(D/'final-draft-source-lock.json',[rec(D/n) for n in fixed]);cache=read(D/'cache-file-index.json')
sources=[]
for name in ['acquisition-primary.json','acquisition-details-v1.json','acquisition-hf-v1.json','acquisition-images-v1.json']:
 obj=read(D/name);sources+=obj['sources'] if isinstance(obj,dict) else obj
sources.append(read(D/'public-list-query.json'))
for row in sources:
 if row.get('status')==200:assert rec(R/row['path'])['sha256']==row['sha256'],row['path']
assert not any(row.get('error') for row in sources)
put(R/'research/manifests/hunyuan-hy3-primary-v1.json',{'date':'2026-10-24','parent_commit':parent,'repository_identities':read(D/'acquisition-primary.json')['repositories'],'source_records':sources,'cache_index':rec(D/'cache-file-index.json'),'reading_ledger':rec(R/'research/reading/hunyuan-hy3-files-v1.jsonl'),'source_lock':[rec(D/n) for n in fixed],'no_weights_dependencies_installed':True,'upstream_outputs':'Ignored .references only; public signed image query strings not copied to research records','reading_is_not_download_status':True})
report=f'''# Hy3预览与正式版：原文、形状和协议首批

2026-10-24，父{parent}，Goal active。上一批四正式页已私有推送；本批接Hy3预览/正式路线，并复查HY2缺口、定位Hy4。形成两个8节6答案候选与Lab148完整8节设计、采用源码下一步清单。正式仍327内容+7导航，本批没有改docs/labs。

## 实际阅读与去重

Hy3-preview固定38ac237d、Hy3固定b2026897；两仓中英README全文4份已读，官方preview/正式两篇文章文本及全部嵌入文字样例已读。公开读接口当前11条与上一批快照同字节；本批首次实际读采用文章，不把先前仅取得JSON算已读。四HF配置全文、两生成配置、正式模板全文、预览全部模板差异、RL中文指南全文已核。其他训练/微调指南虽已下载仍未读，未读英文RL不算已读。

四HF卡按已读GitHub基底与全部差异去重，正式/FP8模板同字节，预览内嵌/外置模板AST相同；Base简模板单独读。tokenizer_config只读顶层与选定特殊ID/模板，818项未逐项通读。共36条具体文件记录在hunyuan-hy3-files-v1.jsonl，10张实际图像阅读；正式主图另一个副本同字节。较大图像在工具中缩放，采用数值清晰可读，未宣称像素级全等。视频、链接DOCX和各产品现场未看/运行。没有新增完整论文或Datawhale信用。

既有Datawhale Hy3教程早已全文读过；本次仅核原记录与一手身份，部分尺寸/日期/许可声明有了来源，路径、端口、model name和固定天气假输出问题仍不由这些材料解决。Hy4只读网页返回的架构段和元数据，不给其完整材料信用；HY2原链接仍为环境验证页，没有绕过或把转载替换成一手原文。

## 技术与教学发现

两版主要配置相同：80主层、H4096、64Q/8KV、显式128维；Q投影8192，不能按H/64误写64维。首层Dense中间13312与79层专家1536分开；192路由选8加1共享。按公开大矩阵计数主项295032848384、选中专家约定主项20675035136，未包括全部norm/bias/MTP共享，不冒称精确张量普查。MTP另列一层/3.8B，服务两个候选不表示两层辅助块。

正式协议标记添加:opensource，Base、指令、量化变体与模板身份分开。192模板组合160成功/32预期拒绝，另9边界通过；预览非法effort回退，正式拒绝；历史推理字段默认与显式保留语义不同。工具arguments需对象，响应不直接序列化call id/name；外部封装与实际tokenizer/服务执行待下一阶段核查。

20项基座表、30项预览附录与40项正式附录逐采用列保存；基座20行中8行严格最高，仅描述这张表。正式40项回列中Hy3均高于preview，不作统计显著或单方法因果声明。Terminal2.0/2.1、Skills72/79、Backend/Backend2.0和WideSearch70.2/67.8保留不同身份，不能串成同任务曲线。最高effort不等于相同预算，*作者自测/外部值/不同脚手架和裁判明确。中文标准差与英文variance冲突未擅改；内部幻觉12.5→5.4是−7.1pp/−56.8%，均分2.67/2.51不是胜率。

96资源组合独立逐层/分片求和通过；80层256K单序列BF16主KV为80GiB，理想TP8每份10GiB，不含MTP/临时/训练激活。FP8配置保留embedding与lm_head，不能按全部一字节估算。RL原图实际看6面板：初段差值可超过.015、验证非单调；只记录作者128H20设置，不当本批成绩或完整生产训练。mini_batch单位和std开关等进入采用核查清单。

## 原创候选与实验设计

两候选均8节6自查题，设计8节；7展示公式严格KaTeX、本地链接通过。Hy3正文从规则修订例子讲形状、版本身份、模式条件、工具往返、MTP和评测分母；带读区分发布材料、精选样例、矩阵形状、协议路径、评测条件与训练图可支持的结论。

Lab148设计为512规则世界、3072题、三模式9216样本；首层Dense、三MoE主层，显式Q宽不同于H，单MTP与直接/证书目标、greedy及随机候选验证、待验证状态恢复、请求级独立随机流、独立规则评分、CPU至八卡。已有Lab49/78仅读范围复用，没有重跑。新模型参数精确数和任何训练结果尚不存在；完整实现/采用源码、包外与正式页验收均待续。

## 保留与接续

1944旧缓存、65历史Mamba源、三个实验72/99/105文件、14本地张量、十份旧候选锁和136最新正式源均核SHA不变。新缓存{len(cache)}文件包括原始取得材料、提取副本、差异和160个模板输出；不是{len(cache)}篇已读文献。网络请求只是公开资料获取，模板渲染使用现有Jinja3.1.6不可变沙箱，0神经前向/训练/GPU/生成API/依赖安装/新代理/费用。旧B和旧1503–1514授权不扩用；没有browser/preview。

一次宽输出被截断后，官方preview文字按三个连续片段重新完整读；嵌入模板的大文本diff截断没有伪记全文，另以AST映射和同渲染记录其范围。一次主线目录搜索路径写错，随后通过rg找到真实13-inference-deployment；不据失败搜索宣称文件不存在。未执行上游文档中的安装、训练或外部通信指令。

直接下一按adoption-next.md完成Hy3采用源码、分词/协议/缓存/MTP与必要CPU小配置，然后实现Lab148并正式集成。HY2缺口、Hy4和其余混元多模态/家族/Datawhale/整书验收公开继续，Goal active，持续私有备份。
'''
p=R/'research/reading/hunyuan-hy3-primary-v1.md';assert not p.exists();p.write_text(report,encoding='utf8',newline='\n')
accept={'date':'2026-10-24','parent_commit':parent,'passed_bounded_primary_acceptance':True,'goal':'active','formal_content':327,'navigation':7,'formal_integration':False,'candidate_model_paper':2,'candidate_sections_each':8,'answers_each':6,'complete_experiment_design_sections':8,'Lab148_implemented':False,'strict_formulas':7,'actual_file_reading_records':36,'full_official_article_texts':2,'actual_image_views':10,'new_paper_credit':0,'new_Datawhale_credit':0,'template_cases':192,'template_success':160,'template_expected_rejections':32,'extra_template_checks':9,'base_table_rows':20,'preview_table_rows':30,'formal_table_rows':40,'conditional_resource_cases':96,'old_cache_unchanged':1944,'new_cache_files':len(cache),'source_records':len(sources),'new_neural_training_GPU_inference_calls':0,'dependency_installs':0,'new_agents':0,'fees':0,'browser_preview_started':False,'whole_book_complete':False,'family_complete':False,'public_release':False,'evidence':{k:rec(D/(k+'.json')) for k in checks},'actual_reading':rec(R/'research/reading/hunyuan-hy3-files-v1.jsonl'),'next':'adoption-next.md'}
put(R/'research/hunyuan-hy3-primary-acceptance-v1.json',accept)
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes(),name
note=f'''
> **最新续作定位（Hy3原文与协议首批完成）**：2026-10-24，Goal active，父4d755137。preview/正式中英卡、两官方文章文本、四配置与采用模板、RL中文指南和10图已按范围读；两候选8节6题、Lab148完整8节设计已成。详reading/hunyuan-hy3-primary-v1.md及hunyuan-hy3-primary-acceptance-v1.json，尚无Lab148实现/正式集成。
>
> **检查与发现**：192模板160成功32预期拒绝+9边界；20/30/40表行与96资源情形，7严格式。显式Q8192/H4096、Dense13312/专家1536、192选8+共享、80GiB条件主KV；effort拒绝/保留规则和token拼写变化。评测集合/模式/脚手架及std/variance差异保留；RL图不是本批实测。
>
> **直接下一与保留**：按hunyuan-hy3-primary-v1/adoption-next.md核完整采用源码、分词/MTP/缓存/必要CPU合同→Lab148→正式页；HY2原文仍受验证、Hy4只有架构局部，余家族/多模态/Datawhale/整书继续。1944缓存/65历史源/72Lab145/99Lab146/105Lab147/136正式源/十旧候选锁/14本地张量不变；新{len(cache)}缓存含派生输出，正式327+7。0神经/训练/GPU/生成API/依赖/代理/费用/新增论文或Datawhale信用，无browser/preview；旧B/旧审阅不扩，持续私有备份，未公开/complete。
>

'''
for name,addition in [('HANDOFF.md',note),('research/first-edition-remaining-20261021.md','\n> 2026-10-24续更：Hy3预览/正式原文、模板有限检查及两候选/Lab148完整设计已成，正式327+7未变。下一采用源码/CPU合同与Lab148实现，HY2缺口、Hy4和其他既定家族/多模态/Datawhale/整书继续；见reading/hunyuan-hy3-primary-v1.md。Goal active，持续私有备份。\n\n')]:
 p=R/name;b=p.read_bytes();i=b.index(b'\n')+1;a=addition.encode();p.write_bytes(b[:i]+a+b[i:]);assert p.read_bytes().replace(a,b'',1)==b
p=R/'research/implementation-log.md';b=p.read_bytes();p.write_bytes(b+('\n\n## 2026-10-24 Hy3原文与协议首批\n'+note).rstrip().encode()+b'\n');assert p.read_bytes().startswith(b)
inbox=R/'research/model-source-inbox.json';s=inbox.read_bytes().decode();decoder=json.JSONDecoder();start=s.rfind('{',0,s.index('"family": "混元 Hunyuan"'));old,n=decoder.raw_decode(s[start:]);end=start+n;part=s[start:end];a=part.rfind('{',0,part.index('"name": "Hy3与Hy4"'));entry,z=decoder.raw_decode(part[a:]);b=a+z;entry=copy.deepcopy(entry)
for source in entry['sources']:
 source['reading']='fixed_full_READMEs_and_selected_primary_materials_scope_recorded' if source['name'] in ['Hy3','Hy3-preview'] else 'architecture_excerpt_and_metadata_only;full_materials_unread'
entry.update(state='Hy3_primary_templates_design_done_adopted_code_and_Lab148_next_Hy4_partial',next='按hunyuan-hy3-primary-v1/adoption-next.md核Hy3采用源码/分词/MTP/CPU合同，落实Lab148；Hy4完整材料另续。',reading='reading/hunyuan-hy3-primary-v1.md',acceptance='hunyuan-hy3-primary-acceptance-v1.json',candidates=['hunyuan-hy3-primary-v1/model-candidate.md','hunyuan-hy3-primary-v1/paper-candidate.md'],design='hunyuan-hy3-primary-v1/experiment-design.md',formal_integration=False,Lab148_implemented=False,full_adopted_model_code_read=False,full_Hy4_materials_read=False,model_forward_calls=0,GPU_executed=False)
nl='\r\n' if '\r\n' in part else '\n'
def fmt(v,indent):
 lines=json.dumps(v,ensure_ascii=False,indent=2).splitlines();return lines[0]+''.join(nl+' '*indent+x for x in lines[1:])
part=part[:a]+fmt(entry,6)+part[b:]
for key,value in [('state','Large_Dense_A13B_TurboS_T1_formal_Hy3_primary_done_family_incomplete'),('next','Hy3采用源码/CPU合同与Lab148实现；HY2原文、Hy4及相关多模态、其他家族、Datawhale与整书验收公开保持。'),('last_checked','2026-10-24'),('reading_records',old['reading_records']+['reading/hunyuan-hy3-primary-v1.md','reading/hunyuan-hy3-files-v1.jsonl'])]:
 k=part.rindex('"'+key+'":');vstart=part.index(':',k)+1
 while part[vstart].isspace():vstart+=1
 _,vend=decoder.raw_decode(part[vstart:]);part=part[:vstart]+fmt(value,4)+part[vstart+vend:]
updated=s[:start]+part+s[end:];new=json.loads(updated);prev=json.loads(s);family=next(x for x in new['families'] if x['family']=='混元 Hunyuan')
assert family['entries'][:3]==old['entries'][:3] and family['entries'][4:]==old['entries'][4:]
assert [x for x in new['families'] if x['family']!='混元 Hunyuan']==[x for x in prev['families'] if x['family']!='混元 Hunyuan'];assert updated[:start]==s[:start] and updated[start+len(part):]==s[end:];inbox.write_bytes(updated.encode())
put(D/'maintenance-preservation.json',{'passed':True,'first_LF_insertions_only':True,'log_append_only':True,'other_families_and_entries_unchanged':True,'outside_Hunyuan_raw_bytes_unchanged':True,'files':[{'before':rec(D/'before'/p),'after':rec(R/p)} for p in maintenance]})
print({'passed':True,'source_records':len(sources),'new_cache':len(cache),'source_lock':len(fixed),'formal':327,'goal':'active'})
