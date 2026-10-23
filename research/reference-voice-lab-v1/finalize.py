from pathlib import Path
from collections import Counter
import hashlib,json,subprocess,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/143-reference-voice'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']=='25a08e12b4d2b774afa099f8d1076b3743f18333';assert not (R/'research/reference-voice-lab-acceptance-v1.json').exists()
data=read(L/'data-check-v1/results.json');scalar=read(L/'reference-v1/results.json');model=read(L/'model-check-v1/results.json');media=read(L/'material-check-v1/results.json');doc=read(D/'doc-check.json');ext=read(D/'external-check.json');package=read(D/'package.json');preserve=read(D/'preservation-check.json');account=read(D/'actual-call-accounting.json')
assert all(x['passed'] for x in [data,scalar,model,media,doc,ext,package,preserve])
assert data['counts']['targets']==1024 and data['counts']['references']==64 and len(data['negative_cases'])==14
assert scalar['case_count']==135 and len(scalar['negative_cases'])==10 and len(scalar['offline_document_contracts'])==32
assert len(model['checks'])==25 and len(model['resumes'])==8 and len(model['checkpoint_negatives'])==40 and model['longest_contiguous_updates_per_variant']==3
assert model['calls']=={'AR_forward':46,'encoder_forward':36,'Classifier_forward':5,'VAE_forward':22,'VAE_encode':22,'VAE_decode':22,'coupling_forward':28,'coupling_inverse':2,'Flow_forward':10,'backward':60,'optimizer_updates':40}
assert account['total']=={'AR_forward':150,'Classifier_forward':12,'Flow_forward':36,'VAE_decode':53,'VAE_encode':64,'VAE_forward':52,'backward':144,'coupling_forward':64,'coupling_inverse':4,'encoder_forward':119,'optimizer_updates':104}
assert read(D/'cli-resume-check.json')['passed'] and len(read(D/'smoke-runs.json'))==12
for name in ['AR3','Flow3','PVC','Encoder','ARfrozen','ARprompt','LatentPlain','LatentFlow']:
    x=read(L/'smoke-evidence'/f'{name}.json');assert not x['full_design_budget_reached'] and x['end_update']<=3
for name in ['ARsample','Flowsample','PVCsample']:
    x=read(L/'smoke-evidence'/f'{name}.json');assert x['frames']==8 and not x['target_features_used_in_generation'];score=read(L/'smoke-evidence'/f'{name}-scores.json');assert score['samples']==1 and score['frames']==8 and not score['actual_listening']
assert not media['actual_listening'] and len(media['checks'])==2 and all(x['decoded_samples']==11520 and x['control_clips']==0 for x in media['checks'])
for row in doc['files']:assert sha(R/row['path'])==row['sha256'] and row['sections']==8
assert sum(x['formulas'] for x in doc['files'])==6
assert package['members']==57 and package['bytes']==337626 and sha(R/package['path'])==package['sha256']=='0c3214ebac7dff40c09128bc51b34df6cbae9050aa7f09432e77fbdcd5e39c39'
for row in read(D/'lab-file-index.json')+read(D/'runtime-file-index.json')+read(D/'cache-file-index.json'):assert sha(R/row['path'])==row['sha256']
with zipfile.ZipFile(R/package['path']) as z:
    assert len(z.namelist())==57
    for name in z.namelist():assert z.read(name)==(L/'/'.join(name.split('/')[1:])).read_bytes()
assert len(ext['commands'])==8 and all(x['exit_code']==0 for x in ext['commands']) and ext['identical_output_files']==14 and ext['overwrite_rejected_exit_code']==1 and ext['existing_outputs_unchanged']
outside=Path(ext['external_cwd'])
for x in ext['files']:assert sha(outside/x['output'])==sha(L/x['reference'])==x['sha256']
assert preserve['total_old_cache_files']==1142 and preserve['Speech_primary_drafts_unchanged']
statuses=[]
for p in sorted(D.glob('*.status.json')):
    x=read(p);assert x['exit_code']==(1 if p.name in ['docs-v1.status.json','docs-v2.status.json','doc-check-v1.status.json'] else 0);statuses.append({'path':p.relative_to(R).as_posix(),'exit_code':x['exit_code']})
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','docs','tests','labs/142-music-hierarchy','research/minimax-speech-primary-v1'],cwd=R).strip()
counts=dict(Counter(x['kind'] for x in read(R/'docs/.vitepress/theme/data/catalog.json')));assert sum(counts.values())==319 and counts['navigation']==7
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
failures=[{'evidence':'conversation bootstrap tool output','reason':'Patch creation already made Lab143 directory;initial mkdir raised FileExistsError before maintenance copies','repair':'Verified exact three newly created filenames,then allowed that existing directory;no unrelated overwrite'}, {'evidence':'reference-voice-lab-v1/docs-v1.log','reason':'PyTorch rendered HTML fetch returned403','repair':'Used publicly accessible official v2.9.1 tagged source files;prior web rendering supplied the selected documentation'}, {'evidence':'reference-voice-lab-v1/docs-v2.log','reason':'Retry attempted mkdir on existing cache directory','repair':'Allow existing directory but refuse existing source files'}, {'evidence':'reference-voice-lab-v1/doc-check-v1.log','reason':'Earlier download failure prevented candidate link rewrite,so its old relative design link was missing','repair':'After successful preparation,final candidate links point toLab143 anddoc check passes'}, {'evidence':'reference-voice-lab-v1/model-v1.log andexternal-5.log','reason':'PyTorch warns when Jacobian assertion converts a requires-grad tensor toPython float','resolution':'Diagnostic scalar comparison only;retained warning,all Jacobian/gradient/resume assertions passed'}]
sources=read(D/'documentation-sources.json');reading_rows=[]
for x in sources:
    ranges=[[1151,1205],[1278,1305]] if x['path'].endswith('activation.py') else [[41,66],[109,144],[216,281]]
    reading_rows.append({'source_path':x['path'],'sha256':x['sha256'],'state':'partial_text_read','line_ranges':ranges,'observation':'核MHA布尔True屏蔽与mask类型一致；构造段只看所列部分。' if x['path'].endswith('activation.py') else '核共享storage、state_dict与weights_only范围；没有把限制反序列化当作本项目完整合同校验。'})
visual={'path':'labs/143-reference-voice/material-v1/waveform.png','sha256':sha(L/'material-v1/waveform.png'),'actually_viewed':True,'finding':'1200×480两条原始PCM波形，target/reference标签和1.44s刻度清楚；同音色不同内容，未据此推断可听质量','actual_listening':False}
accept={'date':'2026-10-23','parent_commit':parent,'goal':'active','previous_goal_turn':'progress','scope':'Lab143 original data,all8teachingmodel variants,bounded gradient/resume andCLI checks,fulltrainingdesign,portablepackage','formal_content':312,'navigation':7,'formal_site_unchanged':True,'dataset':data['counts'],'data_negative_cases':14,'scalar_cases':135,'scalar_negative_cases':10,'offline_contract_cases':32,'parameters':model['parameters'],'model_diagnostic_groups':25,'model_variants':8,'negative_checkpoints':40,'longest_contiguous_updates_per_variant':3,'CLI_training_commands':12,'CLI_AR_Flow_resume_all_values_equal':True,'short_samples':3,'frames_per_sample':8,'actual_call_accounting':account,'program_audio':{'files':2,'samples_each':11520,'sample_rate':8000,'channels':1,'PCM_bits':16,'seconds_each':1.44,'first_frame_peaks_Hz':[134,146],'full_decode':True,'actual_listening':False},'visual':visual,'docs':doc['files'],'portable_package':package,'external_commands':8,'external_identical_outputs':14,'external_overwrite_rejection':True,'external_temp_retained':True,'old_cache':preserve['old_cache'],'old_source_sets':preserve['previous_source_sets'],'Speech_primary_drafts_unchanged':True,'new_documentation_cache':2,'partial_documentation_read':reading_rows,'new_upstream_full_read_credit':0,'new_Datawhale_credit':0,'failures_preserved':failures,'command_statuses':statuses,'all_started_commands_terminal':True,'new_dependencies':0,'new_agents':0,'real_MiniMax_model_calls':0,'GPU_DDP_runs':0,'generation_API_calls':0,'upstream_weights_downloaded':0,'cloud_fees':0,'full_training_completed':False,'old_B_audio_confirmation_preserved':True,'old_policy_blocked_temp_directories_untouched':True,'new_browser_or_preview_started':False,'public_release':False,'full_edition_acceptance':False,'next':['Speech/Lab143 formal pages,interactions,downloads andlocalsite acceptance','MaxProof actual primary reading;otherfamilies,multimodal,Datawhale andfullbook acceptance/publicrelease','Fulltraining/GPU remain complete designs,not mandatory full execution']}
reading='''# Lab143：原创参考条件与可逆密度实验

2026-10-23，父25a08e12b4d2b774afa099f8d1076b3743f18333，上一Goal轮为progress。本批实现labs/143-reference-voice，正式仍312内容+7导航，没有改docs或全站测试。Goal active，整书未公开。

## 数据与模型

原创16音色×32内容×两节奏=1024目标，另外两条参考内容×16音色×两节奏=64参考。34内容序列固定seed143去重，参考和目标内容集合互斥。划分576训练/112开发/128未见音色测试/96已见音色新内容测试/112保留；36或60帧，25Hz八维控制，非人类语言音素。1024请求各保存目标和参考身份。14负例覆盖自目标参考、错音色、改内容重签SHA、划分/ID/类型/非有限值与重复JSON键。

标准库135组一维变量替换积分核解析KL，10非法输入拒绝与32离线接口规则；微/宏分母1%/50%和漏Jacobian反例独立保留。这些不是模型推理或服务请求。

参考编码器两Conv1d后16维条件；AR两层宽64/4头/FFN128，prefix双向、声音因果且prefix不能读未来声音。joint/frozen总106232，frozen可训练86344；prompt85256，固定60参考位置避免批次长度改变位置。分类器20092；latent plain3088/flow3544，交替仿射耦合；速度网络9028；PVC总106248但只优化16个条件参数。FM目标是后验均值，程序渲染器只用谐波合计与固定比例，不声称复现私有Flow-VAE或自然语音声码器。

## 实际运行边界

25组有限诊断通过：三AR模式的padding/未来扰动/梯度与全局分母，采样忽略目标特征，两个latent的独立分母与有限差分、耦合完整4×4Jacobian/逆变换、Flow梯度，以及8个变体连续3步和1+2恢复全等；40坏检查点在修改模型/RNG前被拒绝，冻结权重与旧优化器快照保持。最长连续3更新；诊断中的frozen编码器没有冒充完整预训练结果。

12条真实CLI训练命令覆盖Encoder、ARjoint/frozen/prompt、latent plain/flow、Flow与PVC；AR和Flow另外比较连续3步与1+2恢复，完整检查点值、RNG、优化器和轨迹相同。Encoder/frozen/PVC等烟雾只有2更新，不是500/2000/1000/100的完整计划。

三个生成样本各8帧：AR与AR+Flow用训练世界W0000，MSE0.9856601/0.5585817，三bit符号准确率0/0.125；PVC适配音色14的4世界后用内容不重叠W0904，MSE0.7917516、准确率0.125，已不是无适配的零样本结果。实际记录含数据、源码、父检查点SHA；神经检查点只留.references/runtime，便携包不含权重。

全部调用（含原诊断、外部复跑、12CLI与3采样）见actual-call-accounting.json：AR150、encoder119、Classifier12、VAE forward52/encode64/decode53、coupling正64/逆4、Flow36、反向144、优化104。组件调用嵌套于父调用，不能相加作总模型run数。完整神经训练、真实MiniMax、GPU/DDP、生成API和云费用均0。

原创target/reference程序波形各11520采样、8kHz单声道PCM16、1.44秒；完整PCM解码，首帧频率峰134/146Hz与控制134.064459/146.198329Hz相符，0控制裁切。1200×480波形PNG实际查看1张。新声音未实际试听，更不称语言自然度验证；旧Lab114 B用户确认不转移。

## 便携包、来源与失败

README/模型候选各8节6答案，完整设计8节，合6严格KaTeX公式，本地链接通过。57成员ZIP共337626B，SHA256 0c3214ebac7dff40c09128bc51b34df6cbae9050aa7f09432e77fbdcd5e39c39。独立中文/空格临时路径解包，8命令全部exit0，14产物逐字节相同；重复构造已存在输出exit1且旧内容不变，临时目录保留。

本批只定点读PyTorch2.9遮罩与序列化说明，2.9.1官方源文件缓存2份并记范围，没有整文件通读信用或Datawhale新增信用。HTML抓取403后改公开固定tag官方源；重试mkdir和下游候选旧链接失败均保留，最终文档检查通过。初始bootstrap因patch已建目录而报FileExistsError，核精确3新文件后继续，未覆盖旧成果。模型检查标量转换UserWarning保留，属于Jacobian断言取值，实际梯度/逆变换/恢复检查通过。

旧1142来源缓存、52Lab142、72Music3正式源和Speech原候选/设计SHA不变。新18烟雾证据JSON与30本地运行文件身份有索引，正式站点不变。所有命令终态，无新浏览器/预览、依赖或代理。维护首LF/12558字节历史尾/日志前缀/非MiniMax字节保护；旧策略拒绝临时目录未触碰。

下一Speech与Lab143正式页、交互和下载/浏览器验收，再MaxProof实读、其他家族、多模态、Datawhale与整书验收公开。持续私有commit/push；完整训练与GPU保留完整设计，不新增强制实跑或默认付费。
'''
writes={R/'research/reference-voice-lab-acceptance-v1.json':pack(accept),R/'research/reading/reference-voice-lab-v1.md':reading.encode(),D/'source-reading.json':pack(reading_rows),D/'visual-review.json':pack(visual),D/'tool-failures.json':pack(failures),R/'research/manifests/reference-voice-lab-v1.json':pack({'date':'2026-10-23','parent_commit':parent,'lab':'../../labs/143-reference-voice','lab_index':'../reference-voice-lab-v1/lab-file-index.json','package':package,'reading':'../reading/reference-voice-lab-v1.md','inherited_research':'../reading/minimax-speech-primary-v1.md','runtime_index':'../reference-voice-lab-v1/runtime-file-index.json','new_upstream_full_reads':0,'actual_listening':False})}
note='''

> **最新续作定位（Lab143便携参考条件实验）**：2026-10-23，Goal active，父25a08e12。Lab143原创1024目标+64独立参考、严格划分/14负例、135密度算例/10拒绝/32离线规则；8微型训练变体、25组诊断、40坏检查点、3步与1+2恢复通过。joint/frozen106232、prompt85256、latent3088/3544、Flow9028、PVC仅16可训练参数。详reading/reference-voice-lab-v1.md与reference-voice-lab-acceptance-v1.json；正式仍312+7。
>
> **实际运行与交付**：12CLI训练命令及AR/Flow完整值恢复对照，3个8帧样本只有低质量控制结果，不是学会语音；原/外部诊断及全部CLI采样合AR150/encoder119/Classifier12/VAEforward52/Flow36/反向144/更新104，组件嵌套计数见台账，各变体最长连续3更新。2原创1.44s程序波形完整解码/首帧频率核134/146Hz，实看1PNG，未听。8节6题README/候选+8节设计/6严格式，57成员337626B包外8命令0/14同字节，覆盖拒绝1且旧文件不变。
>
> **范围与下一步**：Speech/Lab143正式页、交互、下载与本地浏览器验收；再MaxProof实读、其他家族/多模态/Datawhale及整书公开。无真实Speech/完整训练/GPU/API/费用/依赖/代理/新增上游通读信用；完整训练/GPU仍完整设计，B旧音频确认不转移。旧1142缓存/52Lab142/72正式源/原Speech候选SHA保持；文档403/mkdir/旧链接失败与诊断UserWarning保留，2官方源码片段范围已记。
>
> **收尾约束**：所有命令终态，无新浏览器或预览；旧策略拒绝和新包外临时目录均不清理，四维护文件历史字节保护。持续私有commit/push，未公开/Pages/complete。
>
'''
p=R/'HANDOFF.md';raw=p.read_bytes();i=raw.index(b'\n')+1;writes[p]=raw[:i]+note.replace('\n','\r\n').encode()+raw[i:];tail=hashlib.sha256(writes[p][-12558:]).hexdigest();assert tail=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
p=R/'research/implementation-log.md';addition=('\n\n## 2026-10-23 Lab143参考条件与可逆密度便携实验\n\n'+note.replace('> **','**').replace('\n>\n','\n\n')).rstrip()+'\n';writes[p]=p.read_bytes()+addition.replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';raw=p.read_bytes();i=raw.index(b'\n')+1;note='\r\n> 2026-10-23续更：Lab143原创1024+64数据、八模型变体有限检查、完整训练入口/设计与57成员便携包完成；外部8命令0、14输出同字节，正式仍312+7。下一Speech/Lab143正式集成，再MaxProof/其他家族/多模态/Datawhale与整书验收公开；程序声音未听，完整训练/GPU不新增强制实跑。详reading/reference-voice-lab-v1.md。\r\n';writes[p]=raw[:i]+note.encode()+raw[i:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';start=s.rfind('{',0,s.index('"family": "MiniMax"'));obj,n=json.JSONDecoder().raw_decode(s[start:]);end=start+n;entry=next(x for x in obj['entries'] if x['name']=='MiniMax-Speech2.8');entry.update({'state':'Speech_Lab143_original_reference_models_density_portable_checks_ready_formal_pending','reading':'reading/reference-voice-lab-v1.md','acceptance':'reference-voice-lab-acceptance-v1.json','candidate':'reference-voice-lab-v1/model-candidate.md','design':'../labs/143-reference-voice/training-design.md','lab':'../labs/143-reference-voice','formal_integration':False,'audio_listened':False,'next':'Speech/Lab143formalpages,interactions,downloads andlocalwebsite acceptance'});obj['state']='MiniMax_text_M3_MSA_H3_Music3_formal_done_Speech_Lab143_ready_formal_MaxProof_unread';obj['next']='Speech/Lab143正式集成与本地验收，随后MaxProof实读、其他家族/多模态/Datawhale与整书验收公开。';obj['last_checked']='2026-10-23';obj['reading_records'].append('reading/reference-voice-lab-v1.md');ls=json.dumps(obj,ensure_ascii=False,indent=2).splitlines();replacement=ls[0]+''.join(nl+'    '+x for x in ls[1:]);new=s[:start]+replacement+s[end:];assert new[:start]==s[:start] and new[start+len(replacement):]==s[end:];json.loads(new);writes[p]=new.encode()
writes[D/'maintenance-preservation.json']=pack({'HANDOFF_first_LF_insertion':True,'HANDOFF_historical_tail_bytes':12558,'HANDOFF_historical_tail_sha256':tail,'implementation_log_prefix_unchanged':True,'non_MiniMax_bytes_unchanged':True,'old_cache_files_verified':1142,'Lab142_files_verified':52,'Music3_formal_source_files_verified':72,'Speech_primary_drafts_unchanged':True})
for p,raw in writes.items():assert not p.exists() or p.relative_to(R).as_posix() in maintenance;p.write_bytes(raw)
print(json.dumps({'passed':True,'Lab143_files':57,'external_commands':8,'identical_outputs':14,'formal_content':312,'navigation':7,'goal':'active'}))
