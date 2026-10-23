"""Close this bounded CPU-core batch and preserve prior records byte-for-byte."""
from pathlib import Path
import hashlib,json,subprocess,collections,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/144-proof-population'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf8'))
def write(p,x):
 data=(json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
 if p.exists():assert p.read_bytes()==data,p
 else:
  with p.open('xb') as f:f.write(data)
def text(p,s):
 data=s.encode()
 if p.exists():assert p.read_bytes()==data,p
 else:
  with p.open('xb') as f:f.write(data)
def index(files):return [{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(files)]
parent=read(D/'start.json')['parent_commit'];assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','docs'],cwd=R).strip()
outside=read(D/'outside-package-v1.json');package=read(D/'package-check.json');core=read(L/'core-check-v2/results.json');data=read(L/'data-v2/MANIFEST.json')
assert outside['passed'] and core['passed'] and package['passed'];assert outside['commands_succeeded']==9 and outside['byte_identical_count']==21
old_cache=[]
for row in read(R/'research/minimax-speech-formal-v1/asset-check.json')['old_cache']+[{'batch':'maxproof-primary-v1','files_unchanged':156}]:
 rows=read(R/'research'/row['batch']/'cache-file-index.json');assert len(rows)==row['files_unchanged']
 for item in rows:assert sha(R/item['path'])==item['sha256'] and (R/item['path']).stat().st_size==item['bytes'],item['path']
 old_cache.append(row)
assert sum(r['files_unchanged'] for r in old_cache)==1300
locks=[]
for path in ['research/maxproof-primary-v1/final-draft-source-lock.json','research/maxproof-outputs-v1/final-source-lock.json','research/minimax-speech-formal-v1/final-source-lock.json','research/reference-voice-lab-v1/lab-file-index.json']:
 rows=read(R/path)
 for item in rows:assert sha(R/item['path'])==item['sha256'] and (R/item['path']).stat().st_size==item['bytes'],item['path']
 locks.append({'index':path,'files_unchanged':len(rows)})
assert [r['files_unchanged'] for r in locks]==[5,10,78,57]
write(D/'preservation-check.json',{'passed':True,'old_cache_files_unchanged':1300,'old_cache':old_cache,'old_locks':locks,'docs_diff_empty':True,'new_upstream_downloads':0})
files=[p for p in L.rglob('*') if p.is_file()];assert all(p.suffix in {'.py','.md','.json','.jsonl'} for p in files)
write(D/'lab-file-index.json',index(files));sourcefiles=list(L.glob('*.py'))+list(L.glob('*.md'))+list((L/'configs').glob('*.json'));write(D/'final-source-lock.json',index(sourcefiles))
canonical=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)
excluded={'witnesses.py','check-reference.py','environment.py','resource-budget.py'}
old_source=hashlib.sha256(canonical({p.name:sha(p) for p in sorted(L.glob('*.py')) if p.name not in excluded}).encode()).hexdigest()
for name in ['full-checkpoint.json','paused-checkpoint.json','resumed-checkpoint.json']:assert read(L/'core-check-v1'/name)['payload']['source_sha256']==old_source
write(D/'historical-core-v1.json',{'kept':True,'included_in_portable_archive':False,'reason':'Recorded before four independent utilities were added; source identity changes even though search implementation is unchanged','old_source_sha256':old_source,'final_source_sha256':package['source_sha256'],'historical_source_can_be_reconstructed_by_excluding':sorted(excluded),'search_and_kernel_files_changed_since_core_v1':False})
labels=collections.Counter(json.loads(line)['label']['accepted'] for line in (L/'data-v2/candidate-recipes.jsonl').read_text(encoding='utf8').splitlines());assert labels=={True:2560,False:3840}
evaluations={name:{k:v for k,v in read(L/name/'results.json').items() if k!='problem_results'} for name in ['evaluation-v1','evaluation-style-v1','evaluation-family-test-v1','evaluation-family-unseen-v1']}
record='''# Lab144 CPU核心实施与复跑记录

日期2026-10-23，父提交61491c9849385fe4eea98d7b5644cf919900edcf。Goal active。本批只完成Lab144的标准库CPU核心，不将整项实验、模型训练或整书首版记为完成。未新增上游阅读、Datawhale通读或模型能力证据。

## 实际实现

`labs/144-proof-population`含16个Python文件、两个搜索配置、8节README与6个自查答案、8节完整训练设计及来源许可。640道原创题按384/64/64/128划分为train/dev/test/unseen，6400份候选配方均用精确内核标记，2560有效、3840无效。题目与后代共享split；生成合同阻止重算SHA后偷换划分。unseen含更高次数与新结构，不声称只改变单一因素。

proposal的稠密多项式计算与kernel的稀疏计算分开，另有2560组直接整数代入辅查。精确内核检查每一步、原题绑定、先后引用、整数系数和归纳基例/增量；`expand`仍是明确可信的完整符号展开规则。有限代入不构成无界证明。

规则搜索保存完整请求输入输出、候选/父代、最低分对应批评、轮首摘要、随机状态、排序票及预算，显式保留论文/博客两套选择条件。重复表述不制造新证明身份；结构不同也不保证独立。预算单位是JSON词法单位，不能当模型token或费用。私有参考文件删除且kernel/dataset导入被封锁的子进程搜索仍完成。

## 实际检查与有限结果

最终`core-check-v2`共11组：19个错误证书/命题情形、16个坏检查点/恢复情形、判断合同、预算、数据隔离、六种协议组合及恢复一致性等。`reference-v1`另核14个非法操作/矩形情形；五数合法路径分别到64失败/32成功，4×4五矩形覆盖通过，只支持这些有限证书。

默认四题均来自首个模板：18候选、108角色调用、176763 JSON词法单位；内核有效7/无效11，裁判接收11，其中4份是假接收。联合错误4/18、假阳性4/11、接收中的错误4/11分母分别保留；最终4/4有效不等于没有错误放行，也不是模型测评。

补跑每模板一题：已见八模板共36候选/216调用，最终8/8有效，假接收10；未见两模板8候选/50调用，最终2/2有效，假接收3。两组分开记录，非完整测试集。关闭早停的两轮配置得到32候选/164调用/248702词法单位，连续运行与1轮保存后恢复的checkpoint/results逐字节相同。当前仅保证轮次边界，不保证任意模型请求中途或训练恢复；哈希不构成对任意恶意重写历史的认证。

## 包外复跑

`research/proof-population-core-v1/lab144-core-v1.zip`为CPU核心版，共51成员、1040810字节，50个负载文件加包清单。SHA256为`e1cbbea1e1aaeaa842c3c4f63df49ec94ec1eacb53d6ee7e6df08a472ff9e30e`。不含上游全文、依赖、模型权重或凭据。

已在仓库外新目录实际解包，51成员校验、9命令退出0、21输出与原文件逐字节相同；完整/恢复结果也一致。再次向同一数据目录生成以FileExistsError退出1，原5文件SHA不变。目录保留，路径、命令、退出码与输出SHA在`outside-package-v1.json`；未删除任何旧受阻目录。核心无需numpy/torch；环境读取可选包元数据，没有导入torch或探测CUDA。

## 失败与旧证据

初次data-v1因四次式常数超过旧字面量上限退出1，保留日志与修改前kernel文本；统一到既有系数上限10^12后，data-v2生成与合同检查通过。数据协议仍dataset-v1。第一次core-check-v1在四个独立工具加入前执行，其源身份不同；保留原始记录并说明如何重建，但不收入最终核心包。最终core-check-v2与所有CLI、包外复跑均绑定当前16文件的同一源SHA。

原1300份参考缓存、5份方法候选锁、10份完整输出批锁、78份Speech正式源和57份Lab143文件均复核不变。docs没有改动，正式目录沿前批314内容+7导航。旧Lab114材料B的用户试听确认继续只用于其原脚本，不转用于新材料。

## 继续位置

下一落实G/V/F/G-RL模型入口、真实分词器计数、必要短前向/梯度/更新/恢复诊断及CPU至8GPU完整设计的CLI对齐，再完成全Lab便携包、MaxProof/Lab144正式页与交互/下载/本地验收。完整训练与GPU运行是可选设计，不增加用户默认费用或强制长训练。其余家族、多模态、Datawhale逐篇阅读和整书验收公开继续；本批0神经运行、0GPU、0生成API、0新依赖、0新代理，仓库保持私有，goal未完成。
'''
text(R/'research/reading/proof-population-core-v1.md',record)
acceptance={'date':'2026-10-23','parent_commit':parent,'goal':'active','scope':'Lab144 CPU standard-library core only','lab144_complete':False,'formal_integration':False,'formal_content_unchanged':314,'navigation_unchanged':7,'python_files':16,'core_groups':len(core['groups']),'kernel_negative_cases':19,'bad_checkpoint_cases':16,'reference_negative_cases':14,'data':data,'valid_recipes':2560,'invalid_recipes':3840,'evaluations':evaluations,'full_vs_resumed_identical':True,'package':package,'outside':{'record':'proof-population-core-v1/outside-package-v1.json','commands_succeeded':9,'byte_identical_outputs':21,'overwrite_exit_code':1},'failed_attempts':['proof-population-core-v1/data-v1.status.json'],'historical_source_record':'proof-population-core-v1/historical-core-v1.json','old_cache_unchanged':1300,'source_locks':locks,'neural_model_runs':0,'torch_imported':False,'GPU_runs':0,'generation_API_calls':0,'new_dependencies':0,'new_agents':0,'new_upstream_downloads':0,'new_full_reading_credit':0,'remaining':['G/V/F/G-RL models and training entrypoints','actual tokenizer budget','necessary short neural checks and training recovery','CPU to 8GPU CLI and complete design alignment','whole Lab package and formal MaxProof/Lab144 pages','other families,multimodal,Datawhale,whole-book acceptance and public release'],'repository_target':'PRIVATE before complete first-edition acceptance'}
assert len(core['groups'])==11
write(R/'research/proof-population-core-acceptance-v1.json',acceptance)
write(R/'research/manifests/proof-population-core-v1.json',{'date':'2026-10-23','parent_commit':parent,'scope':'Original standard-library CPU teaching core; no new upstream ingestion','prior_sources':['maxproof-primary-v1.json','maxproof-outputs-v1.json'],'source_sha256':package['source_sha256'],'source_index':'../proof-population-core-v1/final-source-lock.json','lab_files':'../proof-population-core-v1/lab-file-index.json','package_index':'../proof-population-core-v1/package-manifest.json','package_sha256':package['sha256'],'dataset_manifest':'../../labs/144-proof-population/data-v2/MANIFEST.json','acceptance':'../proof-population-core-acceptance-v1.json','reading':'../reading/proof-population-core-v1.md','upstream_snapshots_committed':False,'neural_stages_pending':True})
message='''**最新续作定位（Lab144 CPU核心完成本批，神经阶段下一）**：2026-10-23，Goal active，父61491c98。16个Python文件实现640题/6400候选配方、精确内核、规则搜索、轮次边界恢复与评估；8节6答案及8节完整设计。详reading/proof-population-core-v1.md与proof-population-core-acceptance-v1.json。

**实际核验**：最终11组核心检查、19错误证明/命题、16坏检查点、14参考合同；默认四题18候选/108调用中4假接收，最终4/4不能等同模型能力。每模板小运行分test/unseen。51成员1040810B核心包，仓库外9命令0/21输出同字节，覆盖拒绝；2轮连续与1+恢复完全相同。初次data-v1失败与旧源core-v1均保留，最终用data-v2/core-check-v2。

**下一步**：落实G/V/F/G-RL模型、真实分词器、必要短诊断/训练恢复及CPU至8GPU CLI设计，再全Lab包与MaxProof/Lab144正式交互验收；其余家族/多模态/Datawhale/整书公开继续。正式314+7不变，原1300缓存/5+10前批锁/78正式源/57Lab143不变；0模型/GPU/API生成/依赖/费用/代理/上游下载/新增阅读信用。旧B确认不转移，受阻目录不触碰，完整训练仍可选，未公开/complete。'''
maintenance=['HANDOFF.md','research/implementation-log.md','research/first-edition-remaining-20261021.md','research/model-source-inbox.json'];before={name:(D/'before'/name).read_bytes() for name in maintenance}
for name in maintenance:assert (R/name).read_bytes()==before[name],name
assert before['HANDOFF.md']==subprocess.check_output(['git','show',parent+':HANDOFF.md'],cwd=R)
for name in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
 original=before[name];cut=original.index(b'\n')+1
 insert=('\n\n'+('\n'.join('> '+line if line else '>' for line in message.splitlines()) if name=='HANDOFF.md' else '> 2026-10-23续更：Lab144标准库核心已完成本批；640题/6400配方、11组检查、51成员包外9命令0/21输出同字节。神经G/V/F/RL、真实分词器与训练恢复、全Lab包/正式集成仍下一。正式314+7不变，其余整书范围继续；完整训练/GPU可选，详reading/proof-population-core-v1.md。')+'\n\n').encode()
 (R/name).write_bytes(original[:cut]+insert+original[cut:]);assert (R/name).read_bytes()[cut+len(insert):]==original[cut:]
name='research/implementation-log.md';(R/name).write_bytes(before[name]+('\n\n## 2026-10-23 Lab144标准库CPU核心与包外复跑\n\n'+message+'\n').encode());assert (R/name).read_bytes().startswith(before[name])
name='research/model-source-inbox.json';original=before[name].decode('utf8');key=original.index('"family": "MiniMax"');start=original.rfind('    {',0,key)+4;obj,n=json.JSONDecoder().raw_decode(original[start:]);end=start+n;assert obj['family']=='MiniMax'
entry=next(e for e in obj['entries'] if e['name']=='MaxProof');entry['state']='report_read_Lab144_CPU_core_checked_neural_and_formal_pending';entry['next']='Implement G/V/F/G-RL entrypoints,tokenizer andnecessaryshortneuralchecks/recovery;thenwholeLabpackage/formalpages';entry['core_record']='reading/proof-population-core-v1.md';entry['core_acceptance']='proof-population-core-acceptance-v1.json';entry['core_lab']='labs/144-proof-population';entry['core_package']='proof-population-core-v1/lab144-core-v1.zip';entry['lab144_complete']=False
obj['state']='MiniMax_formal_through_Speech_MaxProof_CPU_core_done_neural_formal_remaining';obj['next']='Lab144神经阶段/真实分词器/必要短诊断与训练恢复，再全Lab包及MaxProof正式带读/实验；其余家族/多模态/Datawhale和整书验收公开继续。';obj['reading_records'].append('reading/proof-population-core-v1.md')
replacement='\n'.join(('    '+line if i else line) for i,line in enumerate(json.dumps(obj,ensure_ascii=False,indent=2).splitlines()));newline='\r\n' if '\r\n' in original else '\n';replacement=replacement.replace('\n',newline)
updated=original[:start]+replacement+original[end:];(R/name).write_bytes(updated.encode());assert updated[:start]==original[:start] and updated[start+len(replacement):]==original[end:]
oldjson=json.loads(original);newjson=json.loads(updated)
assert [f for f in oldjson['families'] if f['family']!='MiniMax']==[f for f in newjson['families'] if f['family']!='MiniMax']
assert {k:v for k,v in oldjson.items() if k!='families'}=={k:v for k,v in newjson.items() if k!='families'}
write(D/'maintenance-check.json',{'passed':True,'handoff_old_bytes_preserved':len(before['HANDOFF.md']),'handoff_old_sha256':hashlib.sha256(before['HANDOFF.md']).hexdigest(),'log_old_prefix_preserved':True,'remaining_old_text_preserved':True,'inbox_only_MiniMax_changed':True,'files':index([R/name for name in maintenance])})
print({'passed':True,'lab_files':len(files),'source_files':len(sourcefiles),'old_cache':1300,'package_members':package['members'],'outside_commands':9,'formal_content':314,'goal':'active'})
