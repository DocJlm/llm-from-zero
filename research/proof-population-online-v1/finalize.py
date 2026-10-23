from pathlib import Path
import json,hashlib,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/144-proof-population';N=L/'neural';sys.path.insert(0,str(N))
from online_common import online_identity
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
package=read(D/'package-check.json');outside=read(D/'outside-check.json');live=read(D/'live-boundaries.json');contracts=read(N/'online-contract-check-v2/results.json')
assert all(x['passed'] for x in [package,outside,live,contracts]);assert outside['commands_succeeded']==10 and outside['byte_identical_count']==9 and len(outside['recreated_training_states'])==5
assert package['online_source_sha256']==online_identity()==live['online_source_sha256'];assert source_identity()=='12fe57aec7ae7fe8f334bd357def5f0ec5a4b8bd89b3cf7511b3e01fec8d4edb'
old_cache=read(R/'research/proof-population-core-v1/preservation-check.json')['old_cache']
for batch in old_cache:
 rows=read(R/'research'/batch['batch']/'cache-file-index.json');assert len(rows)==batch['files_unchanged']
 for row in rows:assert sha(R/row['path'])==row['sha256']
assert sum(b['files_unchanged'] for b in old_cache)==1300
locks=[]
for name in ['research/maxproof-primary-v1/final-draft-source-lock.json','research/maxproof-outputs-v1/final-source-lock.json','research/minimax-speech-formal-v1/final-source-lock.json','research/reference-voice-lab-v1/lab-file-index.json']:
 rows=read(R/name)
 for row in rows:assert sha(R/row['path'])==row['sha256']
 locks.append({'index':name,'unchanged':len(rows)})
changed={'labs/144-proof-population/README.md','labs/144-proof-population/SOURCES.md','labs/144-proof-population/training-design.md','labs/144-proof-population/neural/README.md'};previous=read(R/'research/proof-population-neural-v1/lab-file-index.json')
for row in previous:
 if row['path'] in changed:
  old=(D/'before'/row['path']).read_bytes();assert hashlib.sha256(old).hexdigest()==row['sha256'];assert old==subprocess.check_output(['git','show',parent+':'+row['path']],cwd=R)
 else:assert sha(R/row['path'])==row['sha256']
for batch,check,filename in [('proof-population-core-v1','package-check.json','lab144-core-v1.zip'),('proof-population-neural-v1','package-check-v2.json','lab144-training-v2.zip')]:assert sha(R/'research'/batch/filename)==read(R/'research'/batch/check)['sha256']
write(D/'preservation-check.json',{'passed':True,'old_cache_unchanged':1300,'old_locks':locks,'prior_Lab144_files_unchanged':len(previous)-len(changed),'intentional_doc_updates':sorted(changed),'core_and_training_archives_unchanged':True,'original_training_source_identity_unchanged':source_identity(),'formal_docs_diff_empty':True})
labfiles=[p for p in L.rglob('*') if p.is_file()];assert not any(p.suffix in {'.pt','.pth','.safetensors'} for p in labfiles);write(D/'lab-file-index.json',index(labfiles))
sources=list(L.glob('*.py'))+list(L.glob('*.md'))+list((L/'configs').glob('*.json'))+list(N.glob('*.py'))+list(N.glob('*.md'))+list(N.glob('*.txt'))+list((N/'configs').glob('*.json'));write(D/'final-source-lock.json',index(sources))
hist=[]
for name in ['patch3','rank3']:
 old=read(R/'tmp/proof144-online-v1'/name/'training.json');new=read(R/'tmp/proof144-online-v2'/name/'training.json');assert old['weights_sha256']==new['weights_sha256'];hist.append({'stage':new['stage'],'old_source':old['context']['online_source_sha256'],'final_source':new['context']['online_source_sha256'],'weights_identical':True,'final_updates':3})
assert read(N/'online-full-v1/checkpoint.json')['payload']['requests']==read(N/'online-full-v2/checkpoint.json')['payload']['requests']
write(D/'historical-version-check.json',{'initial_source_snapshots':'initial-online-source','changes':'Deep JSON parsing failures become recorded rejections; added explicit evaluation denominators','role_models':hist,'initial_and_final_actual_request_records_identical':True,'historical_v1_outputs_preserved_not_packaged':True})
main=read(N/'online-full-v2/results.json');evaluation=read(N/'online-evaluation-v2/results.json');family=read(D/'family-cases.json');role_data=read(N/'online-role-data-v2/MANIFEST.json')
assert main['candidates']==16 and main['requests']==66 and evaluation['valid_candidates']==0;assert live['sampled_output_tokens']==759 and live['scored_output_tokens']==108
acceptance={'date':'2026-10-23','parent_commit':parent,'previous_goal_turn':'progress','goal':'active','scope':'Lab144 CPU online neural search,local PATCH,pairwise ranking,token accounting,recovery/replay and standalone package','lab144_complete':False,'formal_integration':False,'formal_content':314,'navigation':7,'training_source_sha256':source_identity(),'online_source_sha256':online_identity(),'PATCH_examples':role_data['PATCH_examples'],'RANK_examples':role_data['RANK_examples'],'role_training':hist,'controlled_protocol_groups':len(contracts['groups']),'controlled_bad_checkpoint_cases':21,'controlled_PATCH_rejection_cases':8,'deep_JSON_nesting_rejected':1500,'real_search':main,'real_evaluation':{k:v for k,v in evaluation.items() if k not in ['repairs','results']},'family_diagnostics':family,'recovery_and_isolation':live,'package':package,'outside':{'record':'proof-population-online-v1/outside-check.json','commands_succeeded':10,'byte_identical_JSON_outputs':9,'recreated_checkpoint_files_identical':5},'GPU_executions':0,'actual_multi_process_executions':0,'generation_API_calls':0,'new_dependencies':0,'new_agents':0,'new_upstream_downloads':0,'new_full_reading_or_Datawhale_credit':0,'old_cache_unchanged':1300,'limitations':['All actual free generations in this online diagnostic capped at16tokens, not quality evaluation','Current F/PATCH offline examples have empty siblings; nonempty online context requires separate study','Online and PATCH/RANK adaptation entrypoints currently CPU; GPU paths documented as extension design','Replay checks structural consistency of supplied outputs, not their model provenance'],'next':['MaxProof/Lab144 formal pages,interactions,downloads and local acceptance','preserve CPU-to8GPU design and explicit implementation/verification boundaries','other families,multimodal,Datawhale,whole-book acceptance and public release']}
write(R/'research/proof-population-online-acceptance-v1.json',acceptance)
write(R/'research/manifests/proof-population-online-v1.json',{'date':'2026-10-23','parent_commit':parent,'upstream_intake':'none; prior MaxProof and PyTorch source records retained','training_source_sha256':source_identity(),'online_source_sha256':online_identity(),'source_index':'../proof-population-online-v1/final-source-lock.json','lab_index':'../proof-population-online-v1/lab-file-index.json','package':'../proof-population-online-v1/package-manifest.json','acceptance':'../proof-population-online-acceptance-v1.json','reading':'../reading/proof-population-online-v1.md','weights_committed':False,'formal_integration':False})
record='''# Lab144在线神经搜索、局部修补与回放

2026-10-23，父提交48659985cdeb36cc9f48cf6b2907f8c2fe9fd7ea。前一goal轮为progress；本轮完成CPU在线接入及有限验证，goal active，正式仍314内容+7导航，未新增上游或Datawhale阅读信用。

## 实现范围

新增10个Python文件、两个配置及8节6答案ONLINE.md。G/V/F保持原训练源与权重，PATCH从F、RANK从V各做3次短适配。离线角色数据同3道题，15个单字段PATCH例、330个有序比较例；不能当345道独立题。真实G样本与受控候选的来源保留，精确内核只在离线准备/独立评估中使用。

PATCH只按被选批评修改一个获准字段和位置，拒绝越权、错误类型与题目绑定改变；失败保留原输出，父代不变，不把未变父代冒充成功修补。RANK比较左右候选，按等长数字标签0/1/2加EOS的序列似然投票，左右展示交替、平局按ID种子解析。排序提示词对两边保留头尾，明确不是通读完整长证明。

在线档案保存全部请求前缀/原始token/对数概率/种子、候选、父代、批评、冻结结构摘要、括号和票。结构摘要不调用模型、不看精确答案。两套论文/博客选择条件保留。请求种子绑定ID，预算计逻辑提示词加采样/评分输出token，实际处理上下文另记；排序评分不是自由生成。完成调用的超额照计，未完成验证不冒充完整候选。

## 真实结果及其限制

最终v2两道同首模板test题：16候选、66请求，其中48采样/18排序；33580逻辑输入、759采样输出、108评分输出，合34447预算token，实际处理上下文196058。单次自由输出仅16token，是接口诊断，不能据此评价模型解题能力；精确内核0有效候选/0有效最终选择。FDR和有效父代新错误率因分母0给null，不写成0%。

每模板一题另跑：已见8模板64候选/264请求，未见2模板16候选/66请求，分别报告；包括归纳和高次式输入，均未获有效证书。不是完整测试集，也未合并成能力成绩。原G/V/F与新P/R权重在搜索前后SHA不变。

## 恢复、隔离与合同

真实两轮连续与一轮暂停后恢复的checkpoint/results逐字节相同；无模型回放的checkpoint也相同。参考文件缺席且kernel/dataset/corpus/proposal导入被封锁的真实模型子进程仍得到相同两份输出。再封锁torch/numpy进行回放，退出0。真实token预算1只完成一条G调用，136token含135超额，0完整候选，正确留下该调用。覆盖已有目录退出1且原文件未变。

受控夹具9组明确记0神经调用：8非法PATCH操作、21坏检查点、1500层JSON的G/V/PATCH解析拒绝、结构身份、两种暂停恢复、预算、六种选择/聚合、左右换位。夹具中的正确修补与成功选择不能转写成真实模型效果。

## 包外执行与版本

121成员、1615358字节的lab144-online-v1.zip含CPU核心、训练、在线实现、原创数据与真实结果，不含权重、依赖、上游全文或凭据。仓库外新目录实际执行10命令：重新生成G/V/F/PATCH/RANK各3更新的五份检查点，再做全搜/暂停/恢复/独立评估/回放。五份checkpoint文件SHA与原文件一致，9份JSON逐字节一致，训练记录除时间外一致。目录保留，无删除旧受阻目录。

初版在线源6280fcd51bc8506e40bf20576cdd0b1f864e198cf94f20c04f02a88598dff61a已成功运行；随后完善深JSON失败处理与评估分母。九个原源快照、旧数据/输出保留，最终用v2源7851c834473cd2f48677fb7d044086c80bfa5f9673a17490f5d942827ad93453。两版适配模型权重及真实请求记录相同，旧版本不入当前包。

旧1300缓存、5+10前批源锁、78Speech正式源、57Lab143均不变。前批Lab144的85文件中81不变，4份说明按在线接入更新；原核心和训练ZIP保留。原训练源12fe57aec7ae7fe8f334bd357def5f0ec5a4b8bd89b3cf7511b3e01fec8d4edb不变。旧B试听确认继续仅用于原材料。

## 继续范围

下一MaxProof/Lab144正式页面、交互、下载和本地验收。在线入口与P/R适配目前CPU，单/多GPU扩展设计在ONLINE.md；不把设计或单进程分母检查当GPU实跑。当前离线F/PATCH的siblings为空，在线非空摘要是要另外对照的输入变化，不宣称已经训练或证明其收益。完整训练/GPU仍为可选设计，不增加默认费用。其他家族、多模态、Datawhale逐篇阅读、整书验收公开继续，goal不可complete。
'''
text(R/'research/reading/proof-population-online-v1.md',record)
message='''**最新续作定位（Lab144在线CPU接入完成本批，正式集成下一）**：2026-10-23，Goal active，父48659985。G/V/F接入局部PATCH/左右排序/冻结摘要/真实token预算/恢复/回放；P/R各3更新，15修补例/330比较例仍只3题。详reading/proof-population-online-v1.md与proof-population-online-acceptance-v1.json。

**实际核验**：最终v2两题16候选/66请求，33580输入+759采样+108评分=34447预算token，0有效证明；16token上限仅接口诊断。九组夹具/21坏检查点/8非法PATCH/深JSON拒绝。真实全搜与恢复及无torch回放同字节，私有答案隔离通过。121成员1615358B包外10命令0、五模型checkpoint SHA一致、9JSON同字节；旧版源/结果保留，当前用v2。

**下一步**：MaxProof/Lab144正式页、交互、下载和本地验收，再其余家族/多模态/Datawhale/整书公开。在线/P/R GPU仍扩展设计，空siblings训练与在线非空变化明示；完整训练/GPU可选。正式314+7不变，原1300缓存/5+10前批锁/78正式源/57Lab143与81既有Lab文件不变，仅4说明更新。0GPU/多进程/生成API/依赖/费用/代理/上游下载/新增阅读信用；旧B不转移、受阻目录不触碰，未公开/complete。'''
names=['HANDOFF.md','research/implementation-log.md','research/first-edition-remaining-20261021.md','research/model-source-inbox.json'];before={n:(D/'before'/n).read_bytes() for n in names}
for name in names:assert (R/name).read_bytes()==before[name]==subprocess.check_output(['git','show',parent+':'+name],cwd=R)
for name in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
 original=before[name];cut=original.index(b'\n')+1;addition='\n'.join('> '+line if line else '>' for line in message.splitlines()) if name=='HANDOFF.md' else '> 2026-10-23续更：Lab144在线CPU搜索/PATCH/排序/token预算/恢复/回放完成本批；两题16候选均无有效证明，16token仅接口诊断。121成员包外10命令0、五模型SHA一致、9JSON同字节。下一MaxProof/Lab144正式集成，再整书其余范围；正式314+7不变，GPU/完整训练仍可选设计。详reading/proof-population-online-v1.md。';insert=('\n\n'+addition+'\n\n').encode();(R/name).write_bytes(original[:cut]+insert+original[cut:]);assert (R/name).read_bytes()[cut+len(insert):]==original[cut:]
name='research/implementation-log.md';(R/name).write_bytes(before[name]+('\n\n## 2026-10-23 Lab144在线神经搜索与独立评估\n\n'+message+'\n').encode())
name='research/model-source-inbox.json';original=before[name].decode();key=original.index('"family": "MiniMax"');start=original.rfind('    {',0,key)+4;obj,n=json.JSONDecoder().raw_decode(original[start:]);end=start+n;assert obj['family']=='MiniMax'
entry=next(e for e in obj['entries'] if e['name']=='MaxProof');entry['state']='report_read_Lab144_CPU_online_checked_formal_integration_pending';entry['next']='MaxProof/Lab144 formalpages,interactions,downloads andboundedlocalacceptance';entry['online_record']='reading/proof-population-online-v1.md';entry['online_acceptance']='proof-population-online-acceptance-v1.json';entry['online_package']='proof-population-online-v1/lab144-online-v1.zip';entry['lab144_complete']=False
obj['state']='MiniMax_formal_through_Speech_MaxProof_CPU_lab_checked_formal_remaining';obj['next']='MaxProof/Lab144正式页面、交互、下载和本地验收；在线/P/R GPU保持扩展设计，其他家族/多模态/Datawhale和整书验收公开继续。';obj['reading_records'].append('reading/proof-population-online-v1.md')
replacement='\n'.join(('    '+line if i else line) for i,line in enumerate(json.dumps(obj,ensure_ascii=False,indent=2).splitlines()));replacement=replacement.replace('\n','\r\n' if '\r\n' in original else '\n');updated=original[:start]+replacement+original[end:];(R/name).write_bytes(updated.encode());assert updated[:start]==original[:start] and updated[start+len(replacement):]==original[end:]
old=json.loads(original);new=json.loads(updated);assert [f for f in old['families'] if f['family']!='MiniMax']==[f for f in new['families'] if f['family']!='MiniMax'];assert {k:v for k,v in old.items() if k!='families'}=={k:v for k,v in new.items() if k!='families'}
write(D/'maintenance-check.json',{'passed':True,'historical_text_preserved':True,'inbox_only_MiniMax_changed':True,'files':index([R/n for n in names]),'before':[{'path':n,'bytes':len(before[n]),'sha256':hashlib.sha256(before[n]).hexdigest()} for n in names]})
print({'passed':True,'lab_files':len(labfiles),'source_files':len(sources),'package_members':121,'outside_commands':10,'goal':'active'})
