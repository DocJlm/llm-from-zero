from pathlib import Path
import hashlib,json,subprocess
from collections import Counter
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']=='2ad6b3cc11df8e9a3e9e72709124ed5f98836cd8'
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','docs','labs','tests'],cwd=R).strip()
assert not (R/'research/minimax-music3-primary-acceptance-v1.json').exists()
checks=read(D/'contract-checks-v2.json');ledger=read(D/'source-reading.json');cache=read(D/'cache-file-index.json');draft=read(D/'draft-check-v2.json');sources=read(D/'source-manifest.json')
assert checks['passed'] and checks['checks']==len(checks['records'])==574 and all(x['passed'] for x in checks['records'])
assert read(D/'contracts-v1.status.json')['exit_code']==1 and read(D/'contracts-v2.status.json')['exit_code']==0 and read(D/'resources-v2.status.json')['exit_code']==0
assert read(D/'resource-estimates-check.json')['passed'] and draft['passed'] and sum(x['formulas'] for x in draft['files'])==2
assert len(sources)==len(cache)==32 and len(ledger)==44
for x in cache+draft['files']:assert sha(R/x['path'])==x['sha256']
for x in ledger:
    assert sha(R/x['source_path'])==x['sha256']
    if x['line_ranges']:
        lines=(R/x['source_path']).read_text(encoding='utf8').splitlines()
        assert all(1<=a<=b<=len(lines) for a,b in x['line_ranges'])
for x in sources:assert x['status'] in [200,206] and sha(R/x['path'])==x['sha256']
C=R/'.references/minimax-music3-primary-v1';meta=read(C/'hf-meta-current.json');git=read(C/'github-head-current.json');pr=read(C/'diffusers/PR14456.json')
assert meta['sha']=='fbdf52fbaaca799592917417eb05f1899f1255ec' and meta['private'] is False and meta['gated'] is False and git['sha']=='945655064d59b98004dd70002e7eb5c8c6e11373'
assert pr['merged'] and pr['merged_at']=='2026-08-13T23:47:58Z'
old=[]
for row in read(R/'research/minimax-h3-formal-v1/asset-check.json')['old_cache']:
    files=read(R/'research'/row['batch']/'cache-file-index.json')
    for x in files:assert sha(R/x['path'])==x['sha256']
    old.append({'batch':row['batch'],'files_unchanged':len(files)})
assert sum(x['files_unchanged'] for x in old)==1024
for index,n in [('research/av-layout-lab-v1/lab-file-index.json',166),('research/minimax-h3-formal-v1/final-source-lock.json',185)]:
    rows=read(R/index);assert len(rows)==n
    for x in rows:assert sha(R/x['path'])==x['sha256']
counts=dict(Counter(x['state'] for x in ledger));assert counts['full_text_read']==26 and counts['deduplicated_full_text_read']==1 and counts['partial_text_read']==2 and counts['image_fully_viewed']==1
media=read(D/'media-inventory.json');assert len(media['items'])==92 and Counter(x['tag'] for x in media['items'])=={'img':76,'audio':16}
for x in media['items']:assert not x['url'].startswith('data:')
wave=read(D/'wave-header-acquisition.json');assert wave['status']==206 and wave['bytes_read']==4096
geometry=next(x for x in checks['chunk_geometry'] if x['frames']==7500);assert geometry['kept_latents']==25874 and geometry['output_samples_per_channel']==13247488
accept={'date':'2026-10-23','parent_commit':parent,'goal':'active','previous_goal_turn':'progress','scope':'Music3 selected primary reading/implementation arithmetic,8section6answer candidate andcomplete8section experiment design;formal pending','formal_content_unchanged':310,'navigation':7,'new_source_responses':32,'complete_responses':31,'partial_wave_header_responses':1,'new_cache_files':32,'reading_records':44,'reading_states':counts,'source_reading':'reading/minimax-music3-files-v1.jsonl','current_release_body_ranges':[[1,30],[340,399],[590,732]],'release_not_full_read':True,'pins':{'HF':meta['sha'],'GitHub':git['sha'],'Diffusers':'d035dcd7cc7c88e0a154609b62887d50bba9fdc2','public':True,'gated':False},'drafts':draft['files'],'strict_KaTeX_formulas':2,'isolated_checks':574,'check_groups':dict(Counter(x['case'] for x in checks['records'])),'check_scope':checks['scope'],'geometry_7500_frames':geometry,'reference_audio_header_only':checks['reference_audio_header'],'media_attributes':{'img':76,'audio':16},'static_images_actually_viewed':1,'actual_audio_listening':0,'known_source_differences':['BlogQwen3.5versuscard/licenseQwen3;trainingmigrationunknown','Native44.1kHzversusreference32kHzresampling','Five-minuteabilityclaimversus9000framebudget','OldtwoGPUdeploymentversusdifferentoffloadbackend','OldwaitingPRinstallationtextversusmergedPR'],'failures_retained':['bootstrap missing run-command path then copiedexisting helper','initial AST tupleassignment selectionfailedbeforecases;fixed574pass','resource byte reproductionLF/CRLF mismatch;valuesunchangedandoriginalreportpreserved'],'new_neural_model_forwards':0,'new_backwards':0,'new_optimizer_steps':0,'new_music_generation':0,'GPU_DDP_runs':0,'generation_API_calls':0,'weights_downloaded':0,'cloud_fees':0,'new_dependencies':0,'new_agents':0,'new_Datawhale_credit':0,'new_real_tokenizer_calls':0,'old_cache':old,'old_Lab141_files_unchanged':166,'old_H3_formal_source_files_unchanged':185,'all_started_commands_terminal':True,'new_browser_sessions':0,'new_preview_processes':0,'new_site_builds':0,'old_policy_blocked_temp_directories_unchanged':True,'user_B_audio_confirmation_preserved':True,'public_release':False,'full_edition_acceptance':False,'next':['Lab142 original RVQ/music material,portable code andbounded diagnostics,then Music3 formal integration','Speech/MaxProof,other model families,multimodal directions,Datawhale andwhole-book acceptance/public release','Fulltraining/GPU remain optional execution of complete design,not added release gate']}
writes={R/'research/minimax-music3-primary-acceptance-v1.json':pack(accept),R/'research/manifests/minimax-music3-primary-v1.json':pack({'date':'2026-10-23','parent_commit':parent,'pins':accept['pins'],'sources':sources,'cache_file_index':'../minimax-music3-primary-v1/cache-file-index.json','actual_reading':'../reading/minimax-music3-files-v1.jsonl','drafts':draft['files'],'media_inventory':'../minimax-music3-primary-v1/media-inventory.json','old_cache':old})}
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
note='''

> **最新续作定位（Music3一手与实现）**：2026-10-23，Goal active，父2ad6b3cc。Music3 HFfbdf52fb/Git94565506当前仍公开非gated，采用Diffusers d035dcd7。新增32缓存（31完整响应+1份4096B WAV头），44阅读记录中26完整文字/1映射去重GitREADME/2局部/1实看架构图，其余如实未读或元数据。模型候选8节6答案、完整实验设计8节/2严格公式；正式仍310+7。详reading/minimax-music3-primary-v1.md及minimax-music3-primary-acceptance-v1.json。
>
> **教学与检查**：标签同一行歌词丢弃；八码本沿深度、25Hz帧沿时间；先预备一轮再输出帧；隐藏态融合而非仅编号解码。574隔离CPU检查通过，全部真实模型/分词/卷积/声码器用显式替身，不称完整框架或生成。200窗/100hop、172传递与86/258裁切分开；7500帧74窗按代码几何为13247488采样/300.396553秒，非生成实测。30Flow步默认两CFG预测每窗60前向，与H3计数不同。
>
> **来源边界**：博客Qwen3.5与卡/许可Qwen3差异保留，采用路径Qwen3类不还原训练历史；五分钟能力介绍不等9000帧预算。原生44.1kHz与参考服务32kHz重采样分开；WAV头PCM双声道32k/16bit仅部分头读取，未全文件解码或试听。92媒体属性（76图/16音频）只索引，1架构图实看。初AST元组采集失败、资源LF/CRLF校验失败及辅助脚本路径问题均保留，修复不改生产来源。
>
> **下一步与收尾**：Lab142原创RVQ/音乐素材/便携实现/有限梯度恢复，再Music3正式页交互下载验收；之后Speech/MaxProof、其他家族/多模态/Datawhale和整书公开。0真实模型前反向/更新/生成/GPU/API/费用/依赖/代理/新Datawhale信用，完整训练/GPU仍完整设计。旧1024缓存/166Lab141/185H3正式源SHA保持，docs/labs/tests未改，全部命令终态无新浏览器预览。B旧确认沿用，旧策略拒绝目录不触碰；维护字节保护、持续私有commit/push，未公开/Pages/complete。
>
'''
p=R/'HANDOFF.md';raw=p.read_bytes();i=raw.index(b'\n')+1;writes[p]=raw[:i]+note.replace('\n','\r\n').encode()+raw[i:];tail=hashlib.sha256(writes[p][-12558:]).hexdigest();assert tail=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
log='''

## 2026-10-23 Music3一手阅读与实现算术

父2ad6b3cc；HFfbdf52fb/Git94565506当前核公开非gated，采用Diffusers d035dcd7；新增32缓存含1份4096B WAV头。44台账记录为26全文/1Git映射去重/2局部/1图实看，其余元数据/媒体属性/未读。发布体仅本批233行；WAV头PCM双声道32k/16bit，不称完整解码或听核。原生44.1k与参考32k、博客Qwen3.5与卡Qwen3、五分钟能力与9000帧预算分别记录。PR已合并，旧卡安装提示不沿用。

574隔离检查覆盖文本合同、CFG、预备帧/EOS、码本反馈、452窗口、融合/插值/传递/裁切、调度与WAV头；真实模型/分词/学习投影/声码器替身明确，0真实前反向/更新/生成/GPU。7500帧几何为300.396553秒，非歌曲实测。参数/内存公式单列。初AST元组采集、资源LF/CRLF校验和helper路径问题保留并修复。8节6答案候选、8节完整CPU至8GPU设计与2严格公式通过。

下一Lab142原创实现与有限检查、Music3正式集成，再Speech/MaxProof、其他家族/多模态/Datawhale与整书验收公开；大训练不新增强制实跑。旧1024缓存/166Lab141/185H3正式源SHA保持，正式310+7不变；维护字节保护，B旧音频确认保留，无新浏览器预览/费用/依赖/代理/Datawhale信用，私有commit/push，Goal active。
'''
p=R/'research/implementation-log.md';writes[p]=p.read_bytes()+log.replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';raw=p.read_bytes();i=raw.index(b'\n')+1
note='\r\n> 2026-10-23续更：Music3固定一手/采用源码、574隔离检查、8节6答案候选及完整8节实验设计完成本批；正式310+7。下一Lab142原创RVQ/音乐素材与便携实现，再Music3正式集成；Speech/MaxProof、其他家族/多模态/Datawhale和整书公开继续。新音频未试听，完整训练/GPU仍设计不新增强制实跑。详reading/minimax-music3-primary-v1.md。\r\n';writes[p]=raw[:i]+note.encode()+raw[i:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';a=s.rfind('{',0,s.index('"family": "MiniMax"'));obj,n=json.JSONDecoder().raw_decode(s[a:]);end=a+n
entry=next(x for x in obj['entries'] if x['name']=='MiniMax-Music3');entry.update({'state':'selected_primary_code_read_574isolated_checks_candidate_design_ready_Lab142_formal_pending','reading':'reading/minimax-music3-primary-v1.md','acceptance':'minimax-music3-primary-acceptance-v1.json','candidate':'minimax-music3-primary-v1/model-candidate.md','design':'minimax-music3-primary-v1/experiment-design.md','formal_integration':False,'audio_listened':False,'wave_header_only':True,'full_release_read':False,'next':'Lab142 originalmaterial/portableimplementation/boundeddiagnostics,then formalpage/interactions/localacceptance'})
obj['state']='MiniMax_text_M3_MSA_H3_formal_done_Music3_primary_ready_Lab142_formal_Speech_MaxProof_remaining';obj['next']='Lab142原创素材/便携实验和Music3正式集成；随后Speech/MaxProof、其他家族/多模态/Datawhale及整书验收公开。';obj['reading_records']+=['reading/minimax-music3-primary-v1.md','reading/minimax-music3-files-v1.jsonl'];obj['last_checked']='2026-10-23'
ls=json.dumps(obj,ensure_ascii=False,indent=2).splitlines();rep=ls[0]+''.join(nl+'    '+x for x in ls[1:]);new=s[:a]+rep+s[end:];assert new[:a]==s[:a] and new[a+len(rep):]==s[end:];json.loads(new);writes[p]=new.encode()
writes[D/'maintenance-preservation.json']=pack({'HANDOFF_first_LF_insertion':True,'HANDOFF_historical_tail_bytes':12558,'HANDOFF_historical_tail_sha256':tail,'implementation_log_prefix_unchanged':True,'non_MiniMax_bytes_unchanged':True,'old_cache_verified':1024,'old_Lab141_verified':166,'old_H3_formal_sources_verified':185})
for p,raw in writes.items():assert not p.exists() or p.relative_to(R).as_posix() in maintenance;p.write_bytes(raw)
print(json.dumps({'passed':True,'new_cache':32,'reading_records':44,'isolated_checks':574,'formal_content':310,'goal':'active'}))
