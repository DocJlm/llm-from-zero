from pathlib import Path
import hashlib,json,subprocess,re,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/144-proof-population';N=L/'neural';sys.path.insert(0,str(N))
from runtime import source_identity
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf8'))
def write(p,obj):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def text(p,value):
 with p.open('x',encoding='utf8',newline='\n') as f:f.write(value)
def index(files):return [{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(files)]
parent=read(D/'start.json')['parent_commit'];assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','docs'],cwd=R).strip()
outside=read(D/'outside-check.json');package=read(D/'package-check-v2.json');checks=read(N/'model-check-v2/results.json');boundary=read(D/'boundary-check.json');recovery=read(D/'recovery-check.json')
assert all(x['passed'] for x in [outside,package,checks,boundary,recovery]);assert outside['commands_succeeded']==8 and outside['byte_identical_count']==8
source=source_identity();assert source==checks['source_sha256']==package['source_sha256'];assert len(checks['checks'])==8
training={name:read(N/'smoke-evidence'/(name+'.json')) for name in ['g3','g1','resumed','v3','f3','rl1']}
assert [training[n]['optimizer_updates'] for n in ['g3','v3','f3','rl1']]==[3,3,3,0]
assert training['g3']['weights_sha256']==training['rl1']['weights_sha256'];assert training['g3']['checkpoint_payload_sha256']==training['resumed']['checkpoint_payload_sha256']
old_cache=read(R/'research/proof-population-core-v1/preservation-check.json')['old_cache']
for row in old_cache:
 rows=read(R/'research'/row['batch']/'cache-file-index.json');assert len(rows)==row['files_unchanged']
 for entry in rows:assert sha(R/entry['path'])==entry['sha256']
assert sum(r['files_unchanged'] for r in old_cache)==1300
locks=[]
for name in ['research/maxproof-primary-v1/final-draft-source-lock.json','research/maxproof-outputs-v1/final-source-lock.json','research/minimax-speech-formal-v1/final-source-lock.json','research/reference-voice-lab-v1/lab-file-index.json']:
 rows=read(R/name)
 for row in rows:assert sha(R/row['path'])==row['sha256']
 locks.append({'index':name,'unchanged':len(rows)})
changed_core={'labs/144-proof-population/README.md','labs/144-proof-population/training-design.md','labs/144-proof-population/SOURCES.md'}
old_core=read(R/'research/proof-population-core-v1/lab-file-index.json')
for row in old_core:
 p=R/row['path']
 if row['path'] in changed_core:
  old=subprocess.check_output(['git','show',parent+':'+row['path']],cwd=R);assert hashlib.sha256(old).hexdigest()==row['sha256'];q=D/'before'/row['path'];q.parent.mkdir(parents=True,exist_ok=True)
  if q.exists():assert q.read_bytes()==old
  else:q.write_bytes(old)
 else:assert sha(p)==row['sha256']
assert sha(R/'research/proof-population-core-v1/lab144-core-v1.zip')=='e1cbbea1e1aaeaa842c3c4f63df49ec94ec1eacb53d6ee7e6df08a472ff9e30e'
write(D/'preservation-check.json',{'passed':True,'old_cache_unchanged':1300,'old_locks':locks,'core_files_unchanged':len(old_core)-len(changed_core),'core_docs_intentionally_updated':sorted(changed_core),'original_core_archive_unchanged':True,'formal_docs_diff_empty':True})
write(D/'lab-file-index.json',index([p for p in L.rglob('*') if p.is_file()]));write(D/'final-source-lock.json',index(list(L.glob('*.py'))+list(L.glob('*.md'))+list((L/'configs').glob('*.json'))+list(N.glob('*.py'))+list(N.glob('*.md'))+list(N.glob('*.txt'))))
write(D/'historical-initial-run.json',{'initial_G3_source':read(D/'g3-initial.json')['context']['source_sha256'],'current_source':source,'initial_G3_updates':3,'initial_checkpoint_retained_ignored':'tmp/proof144-neural-v1/g3/checkpoint.pt','changes':'Added checkpoint schema/runtime/RNG/scaler/scheduler validation and CLI range validation before final v2 runs','reconstruction_replacements':['checkpointing-initial.py.txt','training-initial.py.txt'],'final_G3_record':'labs/144-proof-population/neural/smoke-evidence/g3.json','initial_run_not_used_as_final_source_evidence':True})
brief={name:{k:r[k] for k in ['stage','parameters','optimizer_updates','rollout_or_training_attempts','status','weights_sha256','checkpoint_payload_sha256']} for name,r in training.items()}
acceptance={'date':'2026-10-23','parent_commit':parent,'previous_goal_turn':'progress','goal':'active','scope':'Lab144 neural training stage with bounded diagnostics; online search/full lab/formal website remain','lab144_complete':False,'formal_content':314,'navigation':7,'source_sha256':source,'model_parameters':279168,'vocabulary':320,'model_checks':checks,'training':brief,'recovery':recovery,'private_oracle_isolation':boundary,'package':package,'outside':{'record':'proof-population-neural-v1/outside-check.json','executed_archive':'lab144-training-v1.zip','commands_succeeded':8,'byte_identical_outputs':8,'training_states_identical_except_time':4,'current_v2_docs_changed':2,'other_members_identical':78},'GPU_executions':0,'actual_multi_process_executions':0,'generation_API_calls':0,'new_dependencies':0,'new_agents':0,'upstream_API_pages_partially_read':3,'successful_HTML_snapshots':0,'HTTP_snapshot_failure':'proof-population-neural-v1/api-sources-v1.log','new_full_reading_or_Datawhale_credit':0,'old_cache_unchanged':1300,'pending':['online neural search and replay','enforced local PATCH and sibling context','neural ranking and budget/recovery integration','whole Lab package and MaxProof/Lab144 formal pages/interactions','other families,multimodal,Datawhale,whole-book acceptance and public release'],'complete_training_and_GPU_are_optional_designs':True}
write(R/'research/proof-population-neural-acceptance-v1.json',acceptance)
write(R/'research/manifests/proof-population-neural-v1.json',{'date':'2026-10-23','parent_commit':parent,'source_sha256':source,'adopted_api_urls':['https://docs.pytorch.org/docs/2.9/generated/torch.nn.functional.scaled_dot_product_attention.html','https://docs.pytorch.org/docs/2.9/generated/torch.nn.parallel.DistributedDataParallel.html','https://docs.pytorch.org/docs/2.9/generated/torch.load.html'],'api_reading':'../proof-population-neural-v1/api-reading.md','HTML_snapshots':0,'failed_snapshot_log':'../proof-population-neural-v1/api-sources-v1.log','code_and_docs':'../proof-population-neural-v1/final-source-lock.json','lab_files':'../proof-population-neural-v1/lab-file-index.json','package':'../proof-population-neural-v1/package-manifest-v2.json','acceptance':'../proof-population-neural-acceptance-v1.json','weights_committed':False,'whole_lab_complete':False})
record='''# Lab144神经训练入口与有限诊断

2026-10-23，父提交975a7500dc1c01f8932e8279e486b826765ded1b。前一goal轮为progress，本轮继续真实实现，goal active。正式目录仍314内容+7导航，未新增论文全文或Datawhale通读信用。

## 实现与教学边界

neural目录新增11个Python文件、依赖清单及8节6答案。2层/96宽/4头/384前馈/256上下文/共享嵌入模型实有279168参数；320项固定JSON+UTF8词表完整保留数字、字符、转义和证书。128目标token分段与256上下文不是完整长程记忆；生成滚动上下文与分段训练的位置重置差异已明示。

G学习参考证书；V输入实际G采样和显式标记受控候选，以0.3类别/0.7错误项token均值训练；F输入实际G候选/V批评，用标明来源的离线参考证书作REWRITE教师。教师正确不等于模型修补成功，解析失败保留token而非补造文本。当前PATCH/兄弟摘要/在线神经排序与搜索尚未接入，不把训练入口当完整Lab交付。

## 实际运行

最终源G/V/F各3次CPU更新。G全3与1+2恢复的完整payload、权重、Adam、RNG、轨迹一致。V/F离线小语料各33例（2train题、1dev题，各1实际G样本+10受控候选），仅为必要检查；没有把它写成完整384题训练。G测试采样2题、上限各64token，保留实际解析失败，无成功证明能力声明。

G-RL短诊断一题四样本、每份最多8token，精确奖励全0，实际0次更新，attempt_budget_exhausted，权重与源G相同。主训练没有注入人为奖励。另一个明确标记的数值诊断给实际采样token配人工[0,1,0,1]，执行有限梯度与一次参数更新以检查反向路径；不计真实RL训练奖励或成功更新。

## 检查覆盖

最终model-check-v2八组：1281对象可逆编码、640证明/5692窗口/680511目标token覆盖、因果前缀与右侧填充、不等长两分片的全局分母梯度、CISPO裁剪停梯度、实际采样对数概率重放、人工奖励模型反向路径、14坏检查点拒绝且模型不变。分片是单进程代数检查，非实际DDP。旧v1诊断仅有标量转换警告，v2改detach并补反向路径，原记录保留。

模型采样另在参考文件缺席且kernel/dataset/corpus导入封锁的真实子进程运行，输出与原采样逐字节一致。覆盖目录、遗漏source和遗漏F corpus三例均退出1，原检查点SHA未变。

监督入口支持fp32/bf16/fp16、GradScaler与2/4/8进程DDP的全局token归一化；RL按完整题组分配，fp32手动梯度SUM。当前0GPU、0实际多进程执行，不能将代数检查当成分布式实跑。完整2000/2000/1000/1000更新与seed144/145/146、CPU至8GPU仍为读者可选设计，不产生默认费用。

## 包、版本与来源

训练阶段v1包81成员，仓库外完整8命令退出0；8产物同字节，G/V/F/RL四个training记录除wall_seconds外一致。v2只纠正README/SOURCES的两处旧CPU版描述，另78成员逐字节不变；v2未重复全部训练，以package-check-v2.json记录文档差异与v1执行映射。该包不含模型权重、依赖、上游全文或凭据。原始.pt保留在被忽略的tmp路径，公开证据仅为日志、SHA和原始生成token。

初次G3源在进一步加强检查点/CLI校验前运行，原证据与两个旧文件快照保留；最终实验和包外运行均绑定12fe57aec7ae7fe8f334bd357def5f0ec5a4b8bd89b3cf7511b3e01fec8d4edb。三个PyTorch2.9 API仅阅读采用段落；HTML下载首项403，未假称缓存成功。详api-reading.md，未新装依赖。

旧1300缓存、5+10前批源锁、78Speech正式源、57Lab143不变。旧Lab144核心55文件中52不变，仅README/SOURCES/完整设计按新增神经阶段更新；原51成员核心ZIP字节未变。维护记录的原文本与非MiniMax对象保留。旧B试听确认仍只用于原材料，旧受阻目录未触碰。

## 接着做什么

实现神经generate/verify/refine/rank与候选搜索的真实接口、局部PATCH约束、兄弟摘要、固定分词器预算和搜索恢复/回放；独立评估最终选择与池内证据，再完成全Lab便携包及MaxProof/Lab144正式页、交互、下载和本地验收。其他家族、多模态、Datawhale逐篇阅读、全书终审与公开发布继续，goal不可complete。
'''
text(R/'research/reading/proof-population-neural-v1.md',record)
message='''**最新续作定位（Lab144神经训练完成本批，在线搜索下一）**：2026-10-23，Goal active，父975a7500。新增11个神经Python文件、320词表、279168参数模型，G/V/F各3更新；G全3与1+2恢复payload完全一致。八组检查含1281可逆对象/680511目标token/14坏检查点；封锁私有答案的真实采样子进程通过。详reading/proof-population-neural-v1.md与proof-population-neural-acceptance-v1.json。

**实际范围**：V/F各33小语料，真实模型token与受控候选分开；RL四份全零奖励，0更新，人工梯度诊断单独标记。81成员训练阶段v1包外8命令0/8输出同字节/4训练状态同；v2只改两份旧描述，78成员不变。0GPU/多进程/生成API/新依赖/代理/费用；三个API定点阅读，HTML403保留，无全文信用。原1300缓存/5+10前批锁/78正式源/57Lab143不变，核心52文件及原ZIP保持，仅3文档更新。

**下一步**：在线神经generate/verify/refine/rank、局部PATCH与兄弟摘要、实际token预算/恢复/回放与独立选择评估，再全Lab包及MaxProof/Lab144正式交互验收；其余家族/多模态/Datawhale/整书公开继续。正式314+7不变，完整训练/GPU仍可选；旧B确认不转移、受阻目录不触碰，未公开/complete。'''
names=['HANDOFF.md','research/implementation-log.md','research/first-edition-remaining-20261021.md','research/model-source-inbox.json'];before={name:(D/'before'/name).read_bytes() for name in names}
for name in names:assert (R/name).read_bytes()==before[name]==subprocess.check_output(['git','show',parent+':'+name],cwd=R)
for name in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
 original=before[name];cut=original.index(b'\n')+1
 addition='\n'.join('> '+line if line else '>' for line in message.splitlines()) if name=='HANDOFF.md' else '> 2026-10-23续更：Lab144神经训练入口及G/V/F各3更新、G1+2恢复、八组有限检查完成本批；RL全零奖励正确0更新。81成员训练包外8命令0/8产物同，v2仅2文档修订。下一在线神经搜索/PATCH/排名/实际token预算与全Lab正式集成；正式314+7不变，整书其余范围继续。详reading/proof-population-neural-v1.md。'
 insert=('\n\n'+addition+'\n\n').encode();(R/name).write_bytes(original[:cut]+insert+original[cut:]);assert (R/name).read_bytes()[cut+len(insert):]==original[cut:]
name='research/implementation-log.md';(R/name).write_bytes(before[name]+('\n\n## 2026-10-23 Lab144神经训练与恢复\n\n'+message+'\n').encode())
name='research/model-source-inbox.json';original=before[name].decode();key=original.index('"family": "MiniMax"');start=original.rfind('    {',0,key)+4;obj,n=json.JSONDecoder().raw_decode(original[start:]);end=start+n;assert obj['family']=='MiniMax'
entry=next(e for e in obj['entries'] if e['name']=='MaxProof');entry['state']='report_read_Lab144_neural_training_checked_online_search_formal_pending';entry['next']='Integrate neural generation,verifier,PATCH/ranking,tokenbudget/searchrecovery;thenwholeLab/formalpages';entry['neural_record']='reading/proof-population-neural-v1.md';entry['neural_acceptance']='proof-population-neural-acceptance-v1.json';entry['neural_stage_package']='proof-population-neural-v1/lab144-training-v2.zip';entry['lab144_complete']=False
obj['state']='MiniMax_formal_through_Speech_MaxProof_training_done_online_search_formal_remaining';obj['next']='Lab144在线神经搜索/PATCH/排名/实际token预算与搜索恢复，再全Lab包及MaxProof正式页；其余家族/多模态/Datawhale和整书验收公开继续。';obj['reading_records'].append('reading/proof-population-neural-v1.md')
replacement='\n'.join(('    '+line if i else line) for i,line in enumerate(json.dumps(obj,ensure_ascii=False,indent=2).splitlines()));replacement=replacement.replace('\n','\r\n' if '\r\n' in original else '\n');updated=original[:start]+replacement+original[end:];(R/name).write_bytes(updated.encode());assert updated[:start]==original[:start] and updated[start+len(replacement):]==original[end:]
old=json.loads(original);new=json.loads(updated);assert [f for f in old['families'] if f['family']!='MiniMax']==[f for f in new['families'] if f['family']!='MiniMax'];assert {k:v for k,v in old.items() if k!='families'}=={k:v for k,v in new.items() if k!='families'}
write(D/'maintenance-check.json',{'passed':True,'historical_text_preserved':True,'inbox_only_MiniMax_changed':True,'files':index([R/n for n in names]),'before':[{'path':n,'bytes':len(before[n]),'sha256':hashlib.sha256(before[n]).hexdigest()} for n in names]})
print({'passed':True,'source':source,'training_updates':[3,3,3,0],'outside_commands':8,'package_members':81,'goal':'active'})
