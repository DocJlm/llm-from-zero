from pathlib import Path
from collections import Counter
import hashlib,json,subprocess,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/142-music-hierarchy'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']=='2c97518c27955e6d9baa37e596aa4e45feb9f192'
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','docs','tests','labs'],cwd=R).strip()
assert not (R/'research/music-hierarchy-lab-acceptance-v1.json').exists()
data=read(L/'data-check-v1/results.json');rvq=read(L/'codebook-check-v1/results.json');reference=read(L/'reference-v1/results.json');model=read(L/'model-check-v2/results.json');media=read(L/'material-check-v1/results.json');doc=read(D/'doc-check.json');external=read(D/'external-check.json');package=read(D/'package.json')
assert all(x['passed'] for x in [data,rvq,reference,model,media,doc,external,package])
assert data['counts']['worlds']==192 and data['counts']['requests']==384 and len(data['negative_cases'])==15
assert rvq['worlds_roundtripped']==192 and rvq['train_vectors']==32620 and rvq['heldout_poison_does_not_change_fitted_books'] and len(rvq['negative_cases'])==5
assert len(read(L/'codebooks-v1/codebooks.json')['trace'])==80
assert len(reference['checks'])==552 and len(reference['negative_cases'])==10
assert model['parameters']=={'AR':145864,'Flow':76785} and len(model['checks'])==11 and len(model['checkpoint_negative_cases'])==18 and model['longest_contiguous_updates_per_stage']==3
assert model['calls']=={'AR_forward':19,'global_forward':19,'local_forward':19,'Flow_forward':12,'backward':20,'optimizer_updates':12}
assert read(D/'causality-diagnostic.json')['max_hidden_difference']==6.661338147750939e-16
assert read(D/'cli-resume-check.json')['passed'] and all(not x['actual_value_differences'] for x in read(D/'cli-resume-diagnostic.json'))
counts=read(D/'actual-call-accounting.json');assert counts['total']=={'AR_forward':64,'global_forward':72,'local_forward':120,'Flow_forward':35,'backward':54,'optimizer_updates':33}
for name in ['AR1','AR2','Flow1','Flow2','AR-continuous','Flow-continuous','AR-metadata-v2']:
    x=read(L/'smoke-evidence'/f'{name}.json');assert not x['full_design_budget_reached']
for n,h in read(L/'smoke-evidence/AR-metadata-v2.json')['source_sha256'].items():assert sha(L/n)==h
sample=read(L/'smoke-evidence/sample.json');assert sample['generated_frames']==8 and sample['split']=='train' and sample['calls']['global_forward']==8 and sample['calls']['local_forward']==56 and sample['calls']['Flow_forward']==4 and not sample['target_codes_or_features_used_in_generation']
assert sample['model_sha256']==sha(L/'tiny_model.py') and sample['sample_code_sha256']==sha(L/'sample.py')
score=read(L/'smoke-score-v1/scores.json');assert score['samples']==1 and score['rows'][0]['covered_frames']==8 and score['rows'][0]['total_frames']==267 and score['rows'][0]['split']=='train'
assert media['decoded_samples']==85333 and media['sample_rate']==8000 and not media['actually_listened']
assert len(doc['files'])==3 and all(x['sections']==8 for x in doc['files']) and sum(x['formulas'] for x in doc['files'])==3
for x in doc['files']:assert sha(R/x['path'])==x['sha256']
assert package['members']==52 and package['bytes']==623193 and package['sha256']==sha(R/package['path'])=='e36f5694a002f1c88d6e7c8a7fe9abb6bfcb5940f58c91cf0d2d642760bd9d2f'
with zipfile.ZipFile(R/package['path']) as z:
    assert len(z.namelist())==52
    for name in z.namelist():assert z.read(name)==(L/'/'.join(name.split('/')[1:])).read_bytes()
assert len(external['commands'])==9 and all(x['exit_code']==0 for x in external['commands']) and external['identical_output_files']==17 and external['overwrite_rejected_exit_code']==1 and external['existing_output_unchanged']
root=Path(external['external_cwd'])
for x in external['files']:assert sha(root/x['output'])==sha(L/x['reference'])==x['sha256']
assert read(root/'rerun-model/results.json')['calls']==model['calls']
statuses=[]
for p in sorted(D.glob('*.status.json')):
    x=read(p);assert x['exit_code']==(1 if p.name=='model-v1.status.json' else 0);statuses.append({'path':p.relative_to(R).as_posix(),'exit_code':x['exit_code']})
old=[]
for entry in read(R/'research/minimax-music3-primary-acceptance-v1.json')['old_cache']+[{'batch':'minimax-music3-primary-v1'}]:
    rows=read(R/'research'/entry['batch']/'cache-file-index.json')
    for x in rows:assert sha(R/x['path'])==x['sha256']
    old.append({'batch':entry['batch'],'files_unchanged':len(rows)})
assert sum(x['files_unchanged'] for x in old)==1056
for index,count in [('research/av-layout-lab-v1/lab-file-index.json',166),('research/minimax-h3-formal-v1/final-source-lock.json',185)]:
    rows=read(R/index);assert len(rows)==count
    for x in rows:assert sha(R/x['path'])==x['sha256']
for x in read(R/'research/minimax-music3-primary-acceptance-v1.json')['drafts']:assert sha(R/x['path'])==x['sha256']
labfiles=[rec(p) for p in sorted(L.rglob('*')) if p.is_file()];assert len(labfiles)==52
accept={'date':'2026-10-23','parent_commit':parent,'goal':'active','previous_goal_turn':'progress','scope':'OriginalLab142data,RVQ,scalarreferences,smallAR/Flow,CLIrecovery,sampling,material andportablepackage;Music3formal pending','formal_content_unchanged':310,'navigation':7,'dataset':data['counts'],'data_negative_cases':15,'RVQ':{'train_worlds':128,'train_vectors':32620,'layers':8,'iterations_per_layer':10,'actual_complete_fit_passes_including_checks':4,'roundtrip_worlds':192,'max_sum_residual_error':rvq['max_sum_residual_error'],'heldout_independence_passed':True,'negative_codes':5},'scalar_reference_cases':552,'scalar_negative_cases':10,'tiny_parameters':model['parameters'],'final_diagnostic_groups':11,'bad_checkpoints':18,'final_diagnostic_calls':model['calls'],'total_actual_neural_calls':counts['total'],'counter_scope':counts['counter_scope'],'longest_contiguous_updates_per_stage':3,'full_neural_training':False,'trained_fusion_mode':'hidden','mean_codes_modes_not_training_validated':True,'CLI_split_continuous_checkpoint_values_equal':True,'sampled_feature_runs':1,'smoke_score_scope':score,'material':media,'visually_viewed_images':[rec(L/'material-v1/waveform.png')],'actually_listened_new_audio':False,'drafts':doc['files'],'strict_KaTeX_formulas':3,'package':package,'external':{'commands_exit0':9,'identical_outputs':17,'overwrite_rejection_exit':1,'existing_output_unchanged':True,'temporary_directory_retained':True,'cleanup_attempted':False},'failures_preserved':['initial exact hidden-state equality rejects6.66e-16 no_grad-path rounding;explicit1e-10 tolerance afterdiagnosis','CLI equalityhelper rejected OrderedDict despiteidenticalvalues;fixedverifier withoutretraining'],'status_correction':'Progress message18outputs correctedtoactual17beforeacceptance','old_cache':old,'old_Lab141_files_unchanged':166,'old_H3_formal_sources_unchanged':185,'old_Music3_candidates_unchanged':2,'completed_command_records':statuses,'all_started_commands_terminal':True,'new_upstream_sources':0,'new_upstream_full_read_credit':0,'new_Datawhale_credit':0,'real_Music3_calls':0,'GPU_DDP_runs':0,'generation_API_calls':0,'cloud_fees':0,'new_dependencies':0,'new_agents':0,'new_site_builds':0,'new_browser_sessions':0,'new_preview_processes':0,'old_policy_blocked_temp_directories_unchanged':True,'user_B_audio_confirmation_preserved':True,'public_release':False,'full_edition_acceptance':False,'next':['Music3/Lab142 formalpages,interactions,downloads andlocalwebsiteacceptance','Speech/MaxProof,otherfamilies,multimodal,Datawhale andwholebookacceptance/publicrelease','Fulltraining/GPU execution remains optional,not addedreleasegate']}
writes={D/'lab-file-index.json':pack(labfiles),R/'research/music-hierarchy-lab-acceptance-v1.json':pack(accept),R/'research/manifests/music-hierarchy-lab-v1.json':pack({'date':'2026-10-23','parent_commit':parent,'lab_file_index':'../music-hierarchy-lab-v1/lab-file-index.json','package':package,'actual_execution':'../music-hierarchy-lab-v1/actual-call-accounting.json','reading':'../reading/music-hierarchy-lab-v1.md','prior_primary_reading':'../reading/minimax-music3-primary-v1.md','new_upstream_sources':0,'old_cache':old})}
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
note='''

> **最新续作定位（Lab142便携层次音乐实验）**：2026-10-23，Goal active，父2c97518c。原创192世界/384配对请求、15数据负例，训练集32620帧拟合8层RVQ/每层10轮，heldout污染不改码本；552标准库参考+10拒绝。AR145864/Flow76785参数，11组诊断/18坏检查点通过，各阶段最长连续3更新。README/候选各8节6答案、完整设计8节/3严格公式，正式仍310+7。详reading/music-hierarchy-lab-v1.md与music-hierarchy-lab-acceptance-v1.json。
>
> **运行与失败**：最终每模型诊断19AR/12Flow/20反向/12更新，含重放；总AR容器64/global72/local120/Flow35/反向54/优化33，组件含AR内部不能累加，非33连续步。AR/Flow各2步连续对分段恢复，权重/优化器/RNG一致；额外1AR更新验证源SHA元数据。一次训练集8帧采样MSE.891/音高控制误差88.32半音，不称学会音乐。初torch.equal被6.66e-16舍入差误触，明确1e-10容差修复；OrderedDict比较器误拒同值，修复只重验不重训，原证据保留。
>
> **素材与包**：W0000程序信号85333采样/8kHz双声道PCM16，完整解码/首音260Hz/声道比3.000001326通过，1波形图实看，新WAV未试听。ZIP623193B/52成员 SHAe36f5694a002f1c88d6e7c8a7fe9abb6bfcb5940f58c91cf0d2d642760bd9d2f，中文空格目录9命令0/17输出同字节/覆盖拒绝且原物不变；进度消息18已更正17。4次真实数值码本拟合另记，不把无完整神经训练写成完全未训练。
>
> **下一步与保护**：Music3/Lab142正式页、交互/下载/本地验收，再Speech/MaxProof、其他家族/多模态/Datawhale与整书公开。微型模型固定长度/数值条件，无生产KV/EOS/CFG，mean/codes未训练验证；完整2000AR/1000Flow三seed和GPU仍设计不新增门槛。旧1056缓存/166Lab141/185H3正式源及旧Music3候选SHA保持，docs/tests未改；全部命令终态无新浏览器/预览/费用/依赖/代理/上游阅读信用。B旧音频确认保留，临时目录原位不清理，维护字节保护、持续私有commit/push，未公开/Pages/complete。
>
'''
p=R/'HANDOFF.md';raw=p.read_bytes();i=raw.index(b'\n')+1;writes[p]=raw[:i]+note.replace('\n','\r\n').encode()+raw[i:];tail=hashlib.sha256(writes[p][-12558:]).hexdigest();assert tail=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
log='''

## 2026-10-23 Lab142原创层次音乐实验

父2c97518c；192世界/384请求和15拒绝，训练32620帧8层RVQ/10轮及heldout独立性、552参考/10拒绝通过。AR145864/Flow76785参数，11组梯度/双因果/恢复与18坏检查点；每诊断19AR/12Flow/20反向/12更新，各阶段最长3步。初逐位相等被6.66e-16舍入误触，1e-10容差修复；CLI OrderedDict比较器误拒同值，修复只重验。连续与分段2步的轨迹/权重/优化器/RNG一致；新增源SHA输出实际1步验证，旧脚本保留。

全批含包外计AR容器64/global72/local120/Flow35/反向54/更新33，不重复累加组件、不称33连续步；4次真实RVQ拟合另记。训练集8帧采样MSE.891/音高控制88.32半音，非学习成功。85333采样8k双声道原信号解码/数值核查，实看1图未听新WAV。52成员623193B包中文空格9命令0/17输出同字节/覆盖拒绝；18误报即时更正17。README/候选8节6答案、设计8节/3公式通过，正式310+7。

下一Music3/Lab142正式集成，再Speech/MaxProof、其他家族/多模态/Datawhale和整书验收公开。旧1056缓存/166Lab141/185正式源/旧候选SHA保持；维护字节保护，所有命令终态，无新浏览器预览/费用/依赖/代理/阅读信用。B旧确认保留，旧策略拒绝与新临时目录不清理。完整神经训练/GPU仍设计，私有commit/push，Goal active。
'''
p=R/'research/implementation-log.md';writes[p]=p.read_bytes()+log.replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';raw=p.read_bytes();i=raw.index(b'\n')+1
note='\r\n> 2026-10-23续更：Lab142原创192世界/RVQ/层次AR+Flow有限诊断/完整设计/52成员便携包完成本批，包外9命令0/17输出一致；正式310+7。下一Music3/Lab142正式页交互下载验收，再Speech/MaxProof、其他家族/多模态/Datawhale和整书公开。新WAV未听，完整神经训练/GPU不新增强制实跑。详reading/music-hierarchy-lab-v1.md。\r\n';writes[p]=raw[:i]+note.encode()+raw[i:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';a=s.rfind('{',0,s.index('"family": "MiniMax"'));obj,n=json.JSONDecoder().raw_decode(s[a:]);end=a+n
entry=next(x for x in obj['entries'] if x['name']=='MiniMax-Music3');entry.update({'state':'Lab142_original_RVQ_hierarchical_models_portable_checks_ready_formal_pending','reading':'reading/music-hierarchy-lab-v1.md','acceptance':'music-hierarchy-lab-acceptance-v1.json','candidate':'music-hierarchy-lab-v1/model-candidate.md','design':'../labs/142-music-hierarchy/training-design.md','lab':'../labs/142-music-hierarchy','formal_integration':False,'audio_listened':False,'next':'Music3/Lab142 formalpages,interactions,downloads andlocalwebsiteacceptance'})
obj['state']='MiniMax_text_M3_MSA_H3_formal_done_Music3_Lab142_ready_formal_Speech_MaxProof_remaining';obj['next']='Music3/Lab142正式集成与本地验收，随后Speech/MaxProof、其他家族/多模态/Datawhale和整书验收公开。';obj['reading_records'].append('reading/music-hierarchy-lab-v1.md');obj['last_checked']='2026-10-23'
ls=json.dumps(obj,ensure_ascii=False,indent=2).splitlines();replacement=ls[0]+''.join(nl+'    '+x for x in ls[1:]);updated=s[:a]+replacement+s[end:];assert updated[:a]==s[:a] and updated[a+len(replacement):]==s[end:];json.loads(updated);writes[p]=updated.encode()
writes[D/'maintenance-preservation.json']=pack({'HANDOFF_first_LF_insertion':True,'HANDOFF_historical_tail_bytes':12558,'HANDOFF_historical_tail_sha256':tail,'implementation_log_prefix_unchanged':True,'non_MiniMax_bytes_unchanged':True,'old_cache_verified':1056,'old_Lab141_verified':166,'old_H3_formal_source_verified':185})
for p,raw in writes.items():assert not p.exists() or p.relative_to(R).as_posix() in maintenance;p.write_bytes(raw)
print(json.dumps({'passed':True,'lab_files':52,'package_bytes':623193,'external_identical_files':17,'formal_content':310,'actual_calls':counts['total'],'goal':'active'}))
