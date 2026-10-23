from pathlib import Path
from collections import Counter
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']=='e724f10fe7509438eb1634071550dd7294a014b3'
assert not (R/'research/minimax-speech-primary-acceptance-v1.json').exists()
cache=read(D/'cache-file-index.json');sources=read(D/'source-manifest.json');ledger=read(D/'source-reading.json');paper=read(D/'paper-reading.json');draft=read(D/'draft-check-v2.json');math=read(D/'math-check.json');inspection=read(D/'source-inspection.json');preserve=read(D/'preservation-check.json');ds=inspection['dataset']
assert len(cache)==len(ledger)==86 and len(sources)==39
for row in cache+sources+draft['files']:assert sha(R/row['path'])==row['sha256']
for row in ledger:
    assert sha(R/row['source_path'])==row['sha256'] and row['observation']
    if row['line_ranges']:
        n=len((R/row['source_path']).read_text(encoding='utf8').splitlines());assert all(1<=a<=b<=n for a,b in row['line_ranges'])
assert len(paper)==20 and all(x['text_read'] for x in paper) and sum(x['PNG_actually_viewed'] for x in paper)==9
assert draft['passed'] and all(x['sections']==8 for x in draft['files']) and draft['files'][0]['answers']==6 and sum(x['formulas'] for x in draft['files'])==3
assert math['passed'] and math['case_count']==135 and len(math['normalization_contract'])==32 and math['max_KL_error']<1e-10
assert math['table5_STOI_tie'] and math['table6_one_shot_Chinese_WER_worsens'] and len(math['table2']['WER_lower_languages'])==11 and len(math['table2']['WER_higher_languages'])==13
assert ds['languages']==24 and ds['total_records']==2400 and ds['audio_paths_in_metadata']==ds['prompt_transcriptions']==48 and ds['prompt_names_match_audio_basenames'] and not ds['issues']
yue=next(x for x in ds['rows'] if x['language']=='cantonese');pt=next(x for x in ds['rows'] if x['language']=='portuguese');assert yue['speaker_counts']=={'cantonese_female':62,'cantonese_male':38} and pt['distinct_texts']==99 and pt['duplicate_text_line_pairs']==[{'first':70,'second':71}]
assert inspection['demo_fixed_matches_live'] and inspection['speech28_body_matches_previous'] and not inspection['tree_truncated']
assert [len(x['native_media_urls']) for x in inspection['media']]==[110,0,0,0] and [len(x['embedded_media_urls']) for x in inspection['media']]==[0,7,5,0]
assert preserve['passed'] and preserve['total_old_cache_files']==1056 and preserve['Lab142_files_unchanged']==52
assert read(D/'render.json')['exit_code']==0 and read(D/'render.json')['pages']==20
norm=read(D/'text-normalization.json');assert norm['joined_surrogate_pairs']==67 and not norm['unmapped'] and norm['replacement_chars']==0
statuses=[]
for p in sorted(D.glob('*.status.json')):
    x=read(p);expected=1 if p.name in ['extract-v1.status.json','extract-v2.status.json','extract-v3.status.json','inspect-v1.status.json'] else 0;assert x['exit_code']==expected,p.name;statuses.append({'path':p.relative_to(R).as_posix(),'exit_code':x['exit_code']})
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','docs','labs','tests'],cwd=R).strip()
catalog=read(R/'docs/.vitepress/theme/data/catalog.json');counts=dict(Counter(x['kind'] for x in catalog));assert len(catalog)==319 and counts['navigation']==7
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for rel in maintenance:assert (R/rel).read_bytes()==(D/'before'/rel).read_bytes()
failures=[{'evidence':'minimax-speech-primary-v1/extract-v1.log','reason':'Default pdftotext output encoding is not UTF8;strict decode failed','resolution':'Explicit UTF8 raw output retained separately'}, {'evidence':'minimax-speech-primary-v1/extract-v2.log','reason':'Explicit UTF8 output contains surrogate code-unit pairs','resolution':'Lossless join67pairs,zero unmapped/replacement characters;equations checked against PNG'}, {'evidence':'minimax-speech-primary-v1/extract-v3.log','reason':'Paired newer pdftotext executable absent beside renderer','resolution':'No installation;used retained UTF8 bytes and existing project normalization approach'}, {'evidence':'minimax-speech-primary-v1/inspect-v1.log','reason':'Invalid Python encoding alias utf8-sig','resolution':'Corrected to utf-8-sig;full data count rerun passed'}, {'evidence':'conversation exec output;source-findings.md records scope','reason':'PowerShell inline replacement quoting interpreted pdf as command','resolution':'No extraction script changed by failed command;used apply_patch next;initial script copy retained'}]
accept={'date':'2026-10-23','parent_commit':parent,'goal':'active','previous_goal_turn':'progress','scope':'Speech2025report andselected2.6/2.8 sources,complete reading records,original arithmetic,candidate andfull experiment design','formal_content':312,'navigation':7,'content_counts':counts,'formal_site_unchanged':True,'sources_acquired':39,'cache_files':86,'paper':{'arxiv':'2505.07916v1','text_pages_read':20,'PNG_pages_rendered':20,'PNG_pages_actually_viewed':9,'figures_viewed':4,'tables_viewed':6,'equations_viewed':4,'referenced_papers_full_read_credit':0,'version_mapping':'Report corresponds toSpeech-02-HD;02-Turbo architecture differs;2.6/2.8 internals not inferred'},'reading_counts':dict(Counter(x['state'] for x in ledger)),'dataset':{'revision':ds['revision'],'languages':24,'requests':2400,'audio_metadata_paths':48,'prompt_transcriptions':48,'Cantonese_counts':yue['speaker_counts'],'Portuguese_unique_texts':99,'Portuguese_duplicate_lines':[70,71],'full_structural_parse':True,'all_language_semantic_read':False,'audio_downloaded':0,'audio_listened':False},'demo_revision':inspection['demo_fixed_revision'],'demo_fixed_matches_live':True,'media_inventory':{'demo_audio_URLs':110,'Speech26_embedded_URLs':7,'Speech28_embedded_URLs':5,'media_downloaded':0,'actually_listened':False},'math':{'affine_cases':135,'max_KL_error':math['max_KL_error'],'normalization_contract_cases':32,'source_table_arithmetic_checked':True,'no_service_measurements':True},'drafts':draft['files'],'experiment_design':{'target_worlds':1024,'separate_reference_clips':64,'train':576,'development':112,'unseen_voice_test':128,'seen_voice_new_content_test':96,'reserved':112,'AR_updates_per_seed':2000,'latent_updates_per_seed':1000,'FM_updates_per_seed':1000,'seeds':[143,144,145],'full_training_executed':False,'portable_Lab143_implemented':False},'old_cache':preserve['old_cache'],'old_Lab142_files_unchanged':52,'old_Music3_formal_source_files_unchanged':preserve['Music3_formal_source_files_unchanged'],'failures_preserved':failures,'command_statuses':statuses,'all_started_commands_terminal':True,'new_dependencies':0,'new_agents':0,'new_neural_model_runs':0,'new_audio_generation':0,'new_audio_listening':False,'GPU_DDP_runs':0,'API_calls':0,'weights_downloaded':0,'cloud_fees':0,'Datawhale_new_full_read_credit':0,'old_B_audio_confirmation_preserved':True,'old_policy_blocked_temp_directories_untouched':True,'new_browser_or_preview_started':False,'full_edition_acceptance':False,'public_release':False,'next':['Lab143 portable original reference-voice/latent-density experiment andboundedchecks','Speech formalpage,interactions,downloads andlocalacceptance','MaxProof actual primary reading;otherfamilies,multimodal,Datawhale andfullbook acceptance/publicrelease']}
reading='''# MiniMax Speech一手阅读与候选设计

2026-10-23，父e724f10fe7509438eb1634071550dd7294a014b3，上一Goal轮为progress。研究批落盘；正式站点仍312内容+7导航，未改docs/labs/tests。Goal active，全书未完成验收或公开。

## 实际阅读

采用arXiv2505.07916v1，20页文本逐页读完，20页PNG中实际看9页：3/5/6/7/9/10/11/12/13，覆盖4图、6表、4式，其余11页PNG只渲染。第16至19页参考条目不授予被引论文新增通读信用。逐页观察见minimax-speech-primary-v1/paper-reading.json。

报告对应Speech-02-HD，第8页脚注指出02-Turbo架构不同。对2.6/2.8只采用各自公开发布陈述和接口合同，不把论文架构外推为后续私有实现。2.6正文45行读完；2.8正文42行复核且与前批同字节，去重映射不新增全文信用。演示article474行文字读完，但110声音URL未听；多次生成/后处理/附加音效和非克隆对照的条件差异写入观察。固定演示Git990c6fc35eaff2498d81411cf014afa66c7801d9与线上HTML同字节。

当前接口渲染main320行已读，折叠child attributes未展开，记部分阅读；quality在四个指定2.6/2.8非流式版本外静默按basic处理。数据README实际通读；固定HF072144006475d33f8263481ab465c00747fe2c74的24文本及prompt表全结构解析，不称24语逐句语义通读。人工范围为中英各首4行、prompt首4行、葡语70/71、粤语所列边界抽样与全部连续ID段。source-reading.json及reading/minimax-speech-files-v1.jsonl逐文件记录状态和SHA。

39网络来源与派生文本/PNG共86缓存文件，仅.references保存不提交。备用论文HTML已取得未通读，旧编码输出保留。窄HF作者搜索为空、Pages子树无Python模型代码，只说明选定范围，不能声称全网不存在开放模型。MaxProof原文仍未通读，本批无新增Datawhale信用。

## 教学发现与核查

zero/one的定义应按是否有配对转写示例比较；参考与目标相同会泄漏。Flow-VAE的可逆映射与后续Flow Matching分开，原式1缺期望、式2需明确方向。原创u=az+b密度积分与解析KL核135组，最大差1.7763568394002505e-15；漏Jacobian与单样本负对数差的区别有具体算例。32组规范化真值表是离线文档规则，不是服务实测。

表2 WER11语更低/13语更高，SIM24语更高；表3七方向WER/SIM取舍；表4OnlyPrompt与固定嵌入各有较优指标；表5STOI持平，表6one中文Flow-VAE WER更高。历史图4两个领先点估计只差2分且区间重叠，不作为今天榜单或显著性结论。

公开集实核24×100=2400请求、48音频路径与48转写。粤语为62female/38male，非论文所述50/50；葡语70与71同文本且同speaker，只有99不同文本。原始文件不改，原版分母和去重敏感性分开。48音频只有元数据，没有下载、解码或听评。

model-candidate.md为8节6答案，3公式严格KaTeX通过；experiment-design.md为完整8节：1024原创目标+独立64参考、576训练/112开发/128未见音色测试/96已见音色新内容测试/112保留，三个seed的2000AR/1000潜在表示/1000FM预算，以及条件向量适配、CPU/单卡/2/4/8卡、分母、恢复和真实听评。便携Lab143实现与正式集成仍待做。完整训练/GPU是完整设计，不额外变成默认付费或强制全量运行门槛。

## 失败、保护与下一步

文本提取先后遇默认编码、显式UTF8代理对、配套新提取器不存在；保留v1/v2/v3脚本和日志，最终无损合并67对，0未映射/替换字符，公式核原图。一次PowerShell内嵌替换引号错误未改脚本，改apply_patch处理；结构检查首次编码别名utf8-sig无效，修为utf-8-sig后通过。所有失败范围保留，未改上游文件掩盖问题。

旧1056来源缓存、52Lab142文件与前批Music3正式源锁均同SHA。维护四文件保护首LF、HANDOFF12558字节历史尾、日志旧前缀和非MiniMax对象字节。所有已启动命令终态，无新浏览器/预览、依赖、代理、模型前反向/更新、语音生成、GPU、API、权重或费用。旧Lab114材料B用户听核继续有效，但不转移为本批音频听核。

下一实现Lab143原创参考声音条件/可逆密度便携实验并做必要小检查，随后Speech正式专题与网站验收；MaxProof、其他家族、多模态、Datawhale与整书验收公开范围保持。持续私有commit/push，研究草稿不当作已完成首版。
'''
writes={R/'research/minimax-speech-primary-acceptance-v1.json':pack(accept),R/'research/reading/minimax-speech-primary-v1.md':reading.encode(),R/'research/manifests/minimax-speech-primary-v1.json':pack({'date':'2026-10-23','parent_commit':parent,'sources':'../minimax-speech-primary-v1/source-manifest.json','cache':'../minimax-speech-primary-v1/cache-file-index.json','reading':'../reading/minimax-speech-primary-v1.md','per_file_reading':'../reading/minimax-speech-files-v1.jsonl','paper':'arxiv2505.07916v1','dataset_revision':ds['revision'],'demo_revision':inspection['demo_fixed_revision'],'actual_audio_listening':False,'candidate_only':True}),D/'tool-failures.json':pack(failures)}
note='''

> **最新续作定位（Speech一手与候选设计）**：2026-10-23，Goal active，父e724f10f。Speech2025报告v1的20页文本/9页PNG（4图6表4式）、演示article474行与2.6正文45行读完；2.8旧42行同字节去重，API main320行已读但折叠子属性未展开。39源/86缓存，逐文件状态见reading/minimax-speech-files-v1.jsonl；正式仍312内容+7导航。详reading/minimax-speech-primary-v1.md和minimax-speech-primary-acceptance-v1.json。
>
> **发现与检查**：固定公开集24语/2400请求/48声音元数据；粤语实际62/38、葡语70/71重复仅99不同文本，原文件/分母不改。20页原文区分02-HD与不同架构Turbo；两种flow分开，指标取舍/历史ELO区间保留。135组密度积分最大差1.78e-15，32组离线文档合同；8节6答案候选/3严格公式与8节完整CPU至8GPU设计完成。
>
> **边界**：Lab143设计1024目标+64独立参考、576/112/128/96/112分组，便携实现/正式集成尚待。无新模型运行/声音生成/试听/GPU/API/权重/费用/依赖/代理/Datawhale信用；110演示及2.6/2.8的7/5媒体URL均未听，旧B确认不转移。提取编码/代理对/缺提取器与编码别名失败保留，最终67对无损合并且0未映射。
>
> **下一步**：Lab143便携参考条件/密度实验和必要小检查、Speech正式页集成；再MaxProof实读、其他家族/多模态/Datawhale与整书验收公开。旧1056缓存/52Lab142/前批正式源SHA保持，所有命令终态，无新预览；旧策略拒绝目录不触碰，维护历史字节保护。持续私有备份，完整训练/GPU不新增强制实跑，尚未公开/Pages/complete。
>
'''
p=R/'HANDOFF.md';raw=p.read_bytes();i=raw.index(b'\n')+1;writes[p]=raw[:i]+note.replace('\n','\r\n').encode()+raw[i:];tail=hashlib.sha256(writes[p][-12558:]).hexdigest();assert tail=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
p=R/'research/implementation-log.md';addition=('\n\n## 2026-10-23 Speech一手阅读、密度核查与候选设计\n\n'+note.replace('> **','**').replace('\n>\n','\n\n')).rstrip()+'\n';writes[p]=p.read_bytes()+addition.replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';raw=p.read_bytes();i=raw.index(b'\n')+1;note='\r\n> 2026-10-23续更：Speech报告20文本页/9原页与指定发布/演示文字阅读、135密度积分/32离线合同、8节候选及完整实验设计完成；正式仍312+7。公开集粤语62/38、葡语70/71重复已记录，未听音频。下一Lab143便携实现与Speech正式集成，再MaxProof/其他家族/多模态/Datawhale和整书公开。详reading/minimax-speech-primary-v1.md，完整训练/GPU不新增强制实跑。\r\n';writes[p]=raw[:i]+note.encode()+raw[i:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';start=s.rfind('{',0,s.index('"family": "MiniMax"'));obj,n=json.JSONDecoder().raw_decode(s[start:]);end=start+n;entry=next(x for x in obj['entries'] if x['name']=='MiniMax-Speech2.8')
entry.update({'state':'Speech02HD_report_selected26_28_sources_read_candidate_andfullLab143design_done_portable_andformal_pending','reading':'reading/minimax-speech-primary-v1.md','acceptance':'minimax-speech-primary-acceptance-v1.json','architecture_report':'https://arxiv.org/abs/2505.07916v1','architecture_version_scope':'Speech-02-HD;02-Turbo differs;2.6/2.8 private internals unknown','candidate':'minimax-speech-primary-v1/model-candidate.md','design':'minimax-speech-primary-v1/experiment-design.md','formal_integration':False,'audio_listened':False,'dataset_revision':ds['revision'],'dataset_note':'24languages2400requests;Cantonese62/38;Portuguese70/71duplicate;metadata48audio,notlistened','availability_note':'Selected HF author/search empty andPages subtree lacks model Python;not proof that no other open model exists','next':'Lab143portable original reference-condition/density exercises,thenSpeechformal integration'})
obj['state']='MiniMax_text_M3_MSA_H3_Music3_formal_done_Speech_primary_Lab143design_ready_MaxProof_unread';obj['next']='Lab143便携实现与Speech正式集成；随后MaxProof实读、其他家族/多模态/Datawhale与整书验收公开。';obj['last_checked']='2026-10-23';obj['reading_records'].extend(['reading/minimax-speech-primary-v1.md','reading/minimax-speech-files-v1.jsonl'])
ls=json.dumps(obj,ensure_ascii=False,indent=2).splitlines();replacement=ls[0]+''.join(nl+'    '+x for x in ls[1:]);new=s[:start]+replacement+s[end:];assert new[:start]==s[:start] and new[start+len(replacement):]==s[end:];json.loads(new);writes[p]=new.encode()
writes[D/'maintenance-preservation.json']=pack({'HANDOFF_first_LF_insertion':True,'HANDOFF_historical_tail_bytes':12558,'HANDOFF_historical_tail_sha256':tail,'implementation_log_prefix_unchanged':True,'non_MiniMax_bytes_unchanged':True,'old_cache_files_verified':1056,'Lab142_files_verified':52,'Music3_formal_source_files_verified':preserve['Music3_formal_source_files_unchanged'],'formal_docs_labs_tests_unchanged':True})
for p,raw in writes.items():assert not p.exists() or p.relative_to(R).as_posix() in maintenance;p.write_bytes(raw)
print(json.dumps({'passed':True,'paper_text_pages':20,'paper_PNGs_actually_viewed':9,'sources':39,'cache':86,'density_cases':135,'contract_cases':32,'formal_content':312,'navigation':7,'goal':'active','candidate_only':True}))
