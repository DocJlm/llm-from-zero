from pathlib import Path
import hashlib,json,subprocess
from collections import Counter
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']=='2e7c9299485699b6f3f1e4db2a96a007a209fb14'
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','docs','labs','tests'],cwd=R).strip()
checks=read(D/'contract-checks-v3.json');duration=read(D/'duration-entry-check.json');draft=read(D/'draft-check.json');ledger=read(D/'source-reading.json');cache=read(D/'cache-file-index.json')
assert checks['passed'] and checks['checks']==611 and all(x['passed'] for x in checks['records'])
assert duration['passed'] and len(duration['cases'])==10 and duration['actual_source_min_duration']==5
assert draft['passed'] and draft['rendered_formulas']==2
assert read(D/'spatial-check-failure.json')['max_absolute_difference']==3.552713678800501e-15
assert len(cache)==77 and len(ledger)==77
for x in cache+draft['files']:assert sha(R/x['path'])==x['sha256']
old=[]
for row in read(R/'research/minimax-m3-formal-v1/asset-check.json')['old_cache']:
    files=read(R/'research'/row['batch']/'cache-file-index.json')
    for x in files:assert sha(R/x['path'])==x['sha256']
    old.append({'batch':row['batch'],'files_unchanged':len(files)})
assert sum(x['files_unchanged'] for x in old)==946
for x in read(R/'research/minimax-m3-formal-v1/lab140-before.json'):assert sha(R/x['path'])==x['sha256']
for x in read(R/'research/minimax-m3-formal-v1/final-source-lock.json'):assert sha(R/x['path'])==x['sha256']
acquisitions=[]
for p in sorted(list(D.glob('*acquisition.json'))+[D/'implementation-intake.json']):
    for x in read(p):
        assert x.get('status')==200
        assert sha(R/x['path'])==x['sha256'];acquisitions.append(x)
assert len(acquisitions)==71
counts=dict(Counter(x['state'] for x in ledger));assert counts['full_text_read']==34 and counts['partial_text_read']==8 and counts['image_fully_viewed']==5
accept={'date':'2026-10-23','parent_commit':parent,'goal':'active','previous_goal_turn':'progress','scope':'Hailuo02/2.3/H3 primary reading,selected fixed implementation arithmetic,8-section H3 candidate and complete8-section experiment design; no formal H3 integration',
 'formal_content_unchanged':308,'navigation':7,'remote_sources_acquired':71,'cache_files':77,'reading_states':counts,'release_body_lines':{'Hailuo02':27,'Hailuo23':24,'H3':81,'Speech28':42},'H3_model_card_lines':424,'H3_license_lines':84,'H3_license_FAQ_lines':65,'full_geometry_module_lines':310,'full_scheduler_lines':283,'selected_code_ranges':'minimax-h3-primary-v1/source-reading.json','viewed_static_images':5,'unread_discovered_media_urls':37,
 'pins':read(D/'pins-with-code.json'),'drafts':draft['files'],'strict_KaTeX_formulas':2,'CPU_checks':{'final_arithmetic_cases':611,'layout_entry_cases':10,'unique_final_cases':621,'completed_611_runs':['contract-checks.json','contract-checks-v3.json'],'failed_spatial_v2_attempts':2,'completed_cases_before_each_spatial_failure':478,'floating_oracle_difference':3.552713678800501e-15,'final_coordinate_atol':1e-12,'scope':checks['scope'],'layout_scope':duration['scope']},
 'new_model_forwards':0,'new_backwards':0,'new_optimizer_steps':0,'new_generation':0,'GPU_DDP_runs':0,'generation_API_calls':0,'weights_downloaded':0,'cloud_fees':0,'new_dependencies':0,'new_agents':0,'new_Datawhale_credit':0,
 'remaining_branches':{'Music3':'HF/Git pinned,66 explicit release lines read; model card/config/code/audio pending','Speech28':'Release body read; architecture/report and actual audio evidence pending; narrow empty HF search is not a universal availability conclusion','MaxProof':'Body acquired/extracted but not read'},
 'old_cache':old,'old_Lab140_files_unchanged':36,'old_formal_source_files_unchanged':53,'all_started_commands_terminal':True,'new_browser_sessions':0,'new_preview_processes':0,'old_policy_blocked_temp_directories_unchanged':True,'user_B_audio_confirmation_preserved':True,
 'public_release':False,'full_edition_acceptance':False,'next':['H3 adopted Ref2VA/preprocessing and latent boundaries,original Lab141 material and portable checks,then formal H3 integration','Music3/Speech/MaxProof primary work,other required families,Datawhale and full-book acceptance','Fulltraining/GPU remain optional execution of complete design,not an added release gate']}
writes={R/'research/minimax-h3-primary-acceptance-v1.json':pack(accept),R/'research/manifests/minimax-h3-primary-v1.json':pack({'date':'2026-10-23','parent_commit':parent,'pins':accept['pins'],'sources':acquisitions,'cache_file_index':'../minimax-h3-primary-v1/cache-file-index.json','actual_reading':'../reading/minimax-h3-files-v1.jsonl','drafts':draft['files'],'media':'../minimax-h3-primary-v1/unread-media.json','old_cache':old})}
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
note='''

> **最新续作定位（H3固定一手阅读与算术）**：2026-10-23，Goal active，父2e7c9299。71远程源/77缓存；Hailuo02/2.3/H3/Speech2.8正文27/24/81/42行，H3模型卡424/许可84/FAQ65行已读，5静态图实看。Diffusers0.40.0几何310/调度283行全读、其他采用代码按行段选读。H3专题候选8节6答案、完整实验设计8节/2公式严格渲染。正式仍308内容+7导航。详reading/minimax-h3-primary-v1.md与minimax-h3-primary-acceptance-v1.json。
>
> **关键边界**：H3 HF42ed227e已公开非gated，开放Base不等托管Context-IR/2K；同配置不代表同权重。固定Diffusers d035dcd7按17n+5帧→5n+2潜在帧，实际最低5秒不同于模型卡通用4秒；240→243帧/72潜在帧，346→362超15秒拒绝。20网格点通常19主干调用，两调度器不是38次；t=1干净/速度正号。参考/目标、物理时间/去噪进度与左右声道分开。
>
> **实际检查**：最终611算术+10布局入口共621用例，0模型前反向/更新/生成/GPU/API/权重/费用/依赖/代理。v1/v3各611完成；补空间v2及诊断重现均在478项后因逐位浮点相等失败，3.55e-15差异以明确1e-12容差修复，旧脚本/堆栈保留。状态接线/调度mixin被隔离替代，不称完整框架或模型验收。资源数字是公式估算。
>
> **下一步**：补H3实际采用Ref2VA/预处理与潜在边界，原创Lab141材料/便携算术/有限梯度恢复，再正式页/交互/下载验收。其后Music3/Speech/MaxProof与其他家族/Datawhale/整书验收公开。Music3仅66行选读+HF/Git锁定，Speech演示未听，MaxProof未通读；37媒体URL只发现未听看。B音频用户确认沿用，不挪作新媒体证据；大训练/GPU继续完整设计不强制实跑。
>
> **收尾**：旧946缓存/36Lab140/53正式源文件SHA保持，docs/labs/tests未改。全部命令终态，无新浏览器/预览。首LF/12558B历史尾/日志前缀/非MiniMax对象保护，持续私有commit/push；此前策略拒绝清理的临时目录原位保持，未公开/Pages/complete。
>
'''
p=R/'HANDOFF.md';old_bytes=p.read_bytes();i=old_bytes.index(b'\n')+1;writes[p]=old_bytes[:i]+note.replace('\n','\r\n').encode()+old_bytes[i:]
assert hashlib.sha256(writes[p][-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
log='''

## 2026-10-23 H3固定一手阅读与CPU算术

父2e7c9299；71远程源/77缓存固定SHA，34完整文字、8局部文字、5实看静态图，HTML正文映射与元数据/未读分开。Hailuo02/2.3/H3/Speech28正文读完，H3 HF42ed227e卡424行/许可84/FAQ65；Diffusers d035dcd7几何310/调度283行全读，其余代码限实际行段。两提示指南部分读、Music3选66行、MaxProof未读，37网页媒体未听看，无新增Datawhale信用。

H3候选8节6答案、完整8节CPU至8GPU设计和两严格公式完成，正式仍308+7。Base与托管IR/2K分开；所选端口17n+5/5n+2及最低5秒与卡通用4秒不同，10入口核接受/拒绝；20网格点通常19主干调用，双调度器和条件固定行核清。最终611+10用例；v1/v3各611完成，v2/诊断重现各478后因3.55e-15逐位相等失败，1e-12容差修复，旧证据保留。仅隔离数值/布局，不称完整框架、真实模型或音画质量；0模型前反向/更新/生成/GPU/API/权重/费用/依赖/代理。

下一H3 Ref2VA采用源码与原创Lab141材料/便携检查/正式集成，再Music3/Speech/MaxProof、其他家族/Datawhale/整书验收公开。完整训练与GPU不新增强制实跑。旧946缓存/36Lab140/53正式源SHA、维护字节保护，所有命令终态无新浏览器预览；B音频确认沿用，旧策略拒绝目录原位不动，Goal active私有备份。
'''
p=R/'research/implementation-log.md';writes[p]=p.read_bytes()+log.replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';raw=p.read_bytes();i=raw.index(b'\n')+1
note='\r\n> 2026-10-23续更：H3固定一手与历史正文/5图、采用实现行段、最终621项隔离CPU检查、8节6答案候选及8节完整实验设计完成本批；正式仍308+7。H3下一Ref2VA/预处理和Lab141/正式集成；Music3局部/Speech演示/MaxProof未读及其他家族/Datawhale全范围继续，完整训练/GPU不新增强制实跑。详reading/minimax-h3-primary-v1.md。\r\n';writes[p]=raw[:i]+note.encode()+raw[i:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';a=s.rfind('{',0,s.index('"family": "MiniMax"'));o,n=json.JSONDecoder().raw_decode(s[a:]);end=a+n
generic=next(x for x in o['entries'] if x['name']=='Multimodal, speech, music and mathematical-proof research');generic['state']='split_into_H3_Music3_Speech28_MaxProof_entries;not_collectively_read_or_verified';generic['split_record']='reading/minimax-h3-primary-v1.md'
o['entries'].extend([
 {'name':'MiniMax-H3 and Hailuo02/2.3 history','url':'https://huggingface.co/MiniMaxAI/MiniMax-H3','state':'fixed_primary_and_selected_code_read_arithmetic_passed_candidate_written_formal_pending','revision':accept['pins']['h3']['sha'],'private':False,'gated':False,'reading':'reading/minimax-h3-primary-v1.md','acceptance':'minimax-h3-primary-acceptance-v1.json','candidate':'minimax-h3-primary-v1/model-candidate.md','design':'minimax-h3-primary-v1/experiment-design.md','formal_integration':False,'media':'5static_images_viewed;video_audio_unread','next':'AdoptedRef2VA/preprocessing,Lab141 material/portable arithmetic andboundeddiagnostics,formalpage/interactions/localacceptance'},
 {'name':'MiniMax-Music3','url':'https://huggingface.co/MiniMaxAI/MiniMax-Music3','state':'fixed_HF_Git_metadata_and66_release_lines_only;modelcard_code_audio_pending','revision':accept['pins']['music3']['sha'],'private':False,'gated':False,'github_commit':accept['pins']['music3_github']['sha'],'reading':'reading/minimax-h3-files-v1.jsonl','full_release_read':False,'audio_listened':False},
 {'name':'MiniMax-Speech2.8','url':'https://www.minimax.io/news/minimax-speech-28','state':'42line_release_body_read;original_architecture_report_and_audio_evidence_pending','reading':'reading/minimax-h3-files-v1.jsonl','audio_listened':False,'availability_note':'Narrow HF author/search returned empty;not evidence that no other open model exists'},
 {'name':'MaxProof','url':'https://www.minimax.io/blog/minimax-maxproof-math-proof-evolution','state':'source_acquired_and_extracted_not_full_read','reading':'reading/minimax-h3-files-v1.jsonl'}
])
for e in o['entries']:
    if e.get('pending','').startswith(('Remaining MiniMax-M1','Remaining MiniMax-M2')):e['pending']='本项正式集成已完成；其他MiniMax多模态/相关研究及全书验收仍待继续。生产权重/GPU没有执行，不额外要求必须执行。'
o['state']='MiniMax_text_M3_MSA_formal_done_H3_primary_candidate_ready_H3formal_audio_MaxProof_remainingfamily_pending';o['next']='H3实际采用Ref2VA/预处理与Lab141/正式集成；随后Music3/Speech/MaxProof、其他家族/Datawhale与整书验收公开。'
o['reading_records']+=['reading/minimax-h3-primary-v1.md','reading/minimax-h3-files-v1.jsonl'];o['last_checked']='2026-10-23'
ls=json.dumps(o,ensure_ascii=False,indent=2).splitlines();rep=ls[0]+''.join(nl+'    '+x for x in ls[1:]);new=s[:a]+rep+s[end:];assert new[:a]==s[:a] and new[a+len(rep):]==s[end:];json.loads(new);writes[p]=new.encode()
writes[D/'maintenance-preservation.json']=pack({'HANDOFF_first_LF_insertion':True,'HANDOFF_historical_tail_bytes':12558,'HANDOFF_historical_tail_sha256':hashlib.sha256(writes[R/'HANDOFF.md'][-12558:]).hexdigest(),'implementation_log_prefix_unchanged':writes[R/'research/implementation-log.md'].startswith((D/'before/research/implementation-log.md').read_bytes()),'non_MiniMax_bytes_unchanged':True,'old_cache_verified':946,'old_Lab140_verified':36,'old_formal_source_files_verified':53})
for p,raw in writes.items():assert not p.exists() or p.relative_to(R).as_posix() in maintenance;p.write_bytes(raw)
print(json.dumps({'passed':True,'formal_content':308,'cache_files':77,'sources':71,'final_checks':621,'old_cache_unchanged':946,'goal':'active'}))
