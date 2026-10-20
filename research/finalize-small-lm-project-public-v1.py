from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[1]
LAB='labs/121-small-lm-project/'
STAGE='research/small-lm-project-public-intake-v1/'
DEST=ROOT/'research/small-lm-project-public-acceptance-v1.json'
NOTE=ROOT/'research/reading/small-lm-project-public-intake-v1.md'
assert not DEST.exists() and not NOTE.exists()
def raw(p):return (ROOT/p).read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
def obj(p):return json.loads(raw(p))
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()
assert parent=='e67ac52fb592c01309b8ed00999b4efa5f2337f9'
acquire=obj(STAGE+'acquire.json');conversion=obj(STAGE+'conversion-run.json')
assert acquire['exit_code']==0 and acquire['source_unchanged'] and conversion['passed'] and conversion['sources_unchanged']
assert obj(STAGE+'preflight.json')['exit_code']==0
assert b'Ran 7 tests' in raw(STAGE+'preflight.stderr') and b'OK' in raw(STAGE+'preflight.stderr')
assert obj(STAGE+'distributed-contract.json')['exit_code']==0
assert obj(STAGE+'distributed-contract-v2.json')['exit_code']==0
assert b'Ran 6 tests' in raw(STAGE+'distributed-contract-v2.stderr') and b'OK' in raw(STAGE+'distributed-contract-v2.stderr')
for name in ['acquire','convert','prepare-public','independent-public']:
    assert raw(STAGE+name+'.stderr')==b'',name
for name in ['preflight-inputs.json','conversion-inputs.json','distributed-contract-v2-inputs.json']:
    for entry in obj(STAGE+name):assert sha(raw(entry['path']))==entry['sha256'],entry['path']
for entry in obj(STAGE+'distributed-contract-inputs.json'):
    p=STAGE+'distributed-before-live-arm-check/'+Path(entry['path']).name if Path(entry['path']).name in ['train_distributed_v1.py','test_distributed_contract_v1.py'] else entry['path']
    assert sha(raw(p))==entry['sha256'],p
for entry in obj(LAB+'results/ddp-cpu-v1/before-execution-sources.json'):
    p=STAGE+'distributed-before-engineering-mode/'+Path(entry['path']).name if Path(entry['path']).name in ['train_distributed_v1.py','distributed-contract-v1.json'] else entry['path']
    assert sha(raw(p))==entry['sha256'],p
ddp_commands=obj(LAB+'results/ddp-cpu-v1/commands.json')
assert len(ddp_commands)==2 and all(c['exit_code']==1 for c in ddp_commands)
for rank in range(2):assert b'makeDeviceForHostname(): unsupported gloo device' in raw(LAB+f'results/ddp-cpu-v1/continuous-rank{rank}.stderr')
assert not (ROOT/LAB/'results/ddp-cpu-v1/continuous').exists()
assert not (ROOT/LAB/'results/ddp-cpu-v1/report.json').exists()
probes=obj(STAGE+'gloo-device-probes.json')['probes']
assert len(probes)==2 and all(json.loads(p['stdout'])['device_created'] is False for p in probes)
study=obj(STAGE+'study-material.json')
assert not study['effect_comparison_enabled'] and study['arms_identical_token_streams'] and study['training_exact_copies_removed']==0
assert not study['research_scores_observed']
independent=obj(STAGE+'independent-public.json')
assert independent['passed'] and independent['statistics']==study['statistics']
assert [study['statistics'][k]['documents'] for k in ['train-retain','train-dedup','validation','test']]==[15902,15902,4098,2000]
assert len(obj(STAGE+'selection-identities.json'))==22000
assert not obj(STAGE+'prepared-summary.json')['audit']['exact_groups']
assert not obj(STAGE+'prepared-summary.json')['audit']['cross_split_quarantined_ids']
prep=study['prepared_cache_directory']
assert raw(STAGE+'prepared-manifest-original.json')==raw(prep+'/manifest.json')
assert sha(raw(prep+'/manifest.json'))==study['prepared_manifest_sha256']=='6dec1b5cfc9f2ae5a070b33c9f502b8a7df487c8fd6b0ef730d8293ad2e3b6bc'
assert obj(STAGE+'prepared-manifest.json')==obj(prep+'/manifest.json')
assert raw(prep+'/train-retain.u16')==raw(prep+'/train-dedup.u16')
stop=obj(STAGE+'research-stop-check.json')
assert stop['passed'] and stop['expected_refusal_exit_code']==1 and stop['output_not_created'] and stop['actual_stream_equality_gate_rejected']
assert stop['source_sha256']==sha(raw(LAB+'train_distributed_v1.py')) and stop['study_material_sha256']==sha(raw(STAGE+'study-material.json'))
receipts=obj(STAGE+'acquisition-receipt.json')['files']
assert sum(f['bytes'] for f in receipts)==1943728838 and all(f['full_file_verified'] for f in receipts)
for entry in obj('research/manifests/small-lm-ddp-sources-v1.json')['files']:
    assert sha(raw(entry['path']))==entry['sha256']
factory=obj('research/manifests/small-lm-gloo-factory-v1.json')
assert sha(raw(factory['path']))==factory['sha256']
for entry in obj('research/small-lm-project-cpu-acceptance-v1.json')['files']:
    if entry['path'] in ['HANDOFF.md','research/curriculum-independent-research.md','research/implementation-log.md',LAB+'README.md']:continue
    assert sha(raw(entry['path']))==entry['sha256'],entry['path']
marker='下方保留历史迁移记录。'.encode();tail=raw('HANDOFF.md').split(marker,1)[1]
assert len(tail)==12558 and sha(tail)=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
note=f'''# 1707 / Lab121：公开语料链路、退化比较与多卡设计

2026-10-20，父{parent}，Goal active。147990/fbc1fa/ee3284核干净树、HEAD和断点；上一轮progress、本轮progress。没有缩小1707或全书范围，没有把分布式失败改写为通过。

## 公开文件与选择

新增public_data_v1.py，固定源锁、整文件长度/SHA、完整行分隔符、原字节偏移和原/规范SHA，规范正文hash与固定salt分桶。source_group只表示文件内观察到的精确正文组，不冒称生成家族。七前置方法用原创格式fixture及本地HTTP检查完整200/206、错误范围/长度/编码/摘要、短长响应、partial保留、来源变更、NFC/行边界、分桶和独立重建；ce9ef4退出0，3b4154读7 tests / 2.888s / OK。

bd0e2a启动真实获取，b7cd3d/ea8355核进度，e291e7确认终止成功：两份原文件共1,943,728,838B、预期LFS SHA均匹配，进程{acquire['process_seconds']:.3f}秒。它们和派生故事/流均在.references忽略目录，c99f0b实际check-ignore通过；不提交或再分发上游正文。完整下载不记语义通读。

d59c6c启动转换、准备、独立重建，105ce5/ab676c确认各阶段结束，所有命令退出0。耗时分别451.203/381.626/123.901秒，不能与并行诊断时长直接相加成占用总量。22,000个故事文件按固定原train前20k和原valid前2k选取；独立验证器从原故事重算规范组、正文、u16流和偏移，不导入生产准备器。计数：

| 角色 | 文档 | 规范字节 | 流位置 |
| --- | ---: | ---: | ---: |
| train-retain | 15902 | 14170150 | 14201954 |
| train-dedup | 15902 | 14170150 | 14201954 |
| validation | 4098 | 3639353 | 3647549 |
| test | 2000 | 1585638 | 1589638 |

没有检测到精确组重复或跨角色精确组，未完成近重复/生成提示关联审查。保留22k条选择身份与偏移、原index SHA、准备统计/处理决定、独立结果和清单。prepared-manifest.json是JSON语义复制；prepared-manifest-original.json另存精确原字节，SHA `{study['prepared_manifest_sha256']}`。上游正文不在研究记录中。

## 冻结问题确实没有形成两种条件

retain/dedup实际流逐字节相同，移除副本0，study-material.json设effect_comparison_enabled=false，按评分前协议停止本次效果研究。不是“去重无效”，也不是完成六次研究训练；没有公开语料模型分数。未修改20k/2k、salt、来源revision或规范化以追求差异。

62941d实际研究CLI用这份材料拒绝，退出1、目标目录未创建，错误位于profile/材料检查，未初始化CUDA或更新模型。另直接对实际两流运行字节身份门也拒绝。声明布尔字段与实时相同流检查均保留；如果另做人工重复或换材料，必须新问题/新协议，不能接在这次结果下面。

## 单卡与多卡实现和验收边界

新增train_distributed_v1.py及distributed-contract，复用原创decoder/AdamW，等长完整目标下按累积均值和rank均值计算；no_sync包括前向。单/四GPU结构均每更新8192目标，四卡不把模型状态除4；CPU通信结构独立为两rank、1层16维、4更新、每步64。rank0写文件/评分，每rank单独采样与CPU/Python/CUDA状态，保存前核公共模型/优化器摘要，之后同步。same-world/profile/purpose恢复，未实现elastic布局变化。

3725d0首轮真实双进程在init_process_group失败，2027ea确认两进程退出1；8f48ef/edc186原stderr为makeDeviceForHostname(): unsupported gloo device。未创建continuous目录，没有optimizer更新、checkpoint、prefix/resume或DDP通过report，不能按原计划记8步。两worker约67秒是含启动/失败等待的进程计时，不是训练吞吐。

4108a9检查四个相关环境变量均未设；b6c823既有Torch2.9.1+cpu、git5811a8d、Gloo API可用。05c2e3读固定工厂源码，71ac52用独立子进程显式UV/TCP、127.0.0.1设备构造均失败。只改变子进程环境，未安装/修改依赖或全局配置。根因没有被证明已修复，通信验证留待支持的后端，不把它变成必须租卡或修改用户环境的门槛。

随后新增明确用途：默认engineering只收原创fixture，GPU要求显式停在1..4次；research要求冻结公开材料且条件不同。不能把工程模式当作发布效果结果的后门。历史失败时源码/合同在distributed-before-engineering-mode保留；首版五方法通过后，又发现应核实时流而非只信材料旗标，先保存源码/检查在distributed-before-live-arm-check，再加真实等流门及一项检查。

927c3a五方法、3935c7/7983c4最终六方法通过：单进程autograd的rank均值/累积与同批合并对照（含错误倍数反例）、设备通用scorer与原CPU计数/数值一致、摘要改变、全局预算、研究身份/退化门和实时等流拒绝。7553e4读首版5 tests / 6.029s，最终日志另存。它们不建立真实Gloo/NCCL执行或恢复信用。audit_distributed_v1.py已写入，但因首轮设备失败，没有执行成功结果。

固定DDP资料读取范围见small-lm-project-ddp-primary-v1.md；设计笔记自称v1.4，不当成当前全部内部实现，源码no_sync/current doc选段另核。无新论文/Datawhale全文信用。

## 文档与直接继续

主README、PUBLIC-DATA-README和DISTRIBUTED-README更新；2d499c/7d4a9e完整作者复读两说明，讲来源/偏差/退化、工程与研究用途、8192目标推导、状态和资源边界。已有CPU结果保持，网站仍258内容+7导航，本批未放1707占位、未build或开浏览器。

直接下一步为保存完整固定提示的生成入口与真实输出（含UTF-8字节/特殊token边界）、完整项目报告，然后1707八节正文、练习答案、交互、原创读者包与正式站验收。当前公开问题的停止决定是报告内容，不再换数据/重跑旧CPU或22k链路。GPU/NCCL与真实DDP按完整实验设计如实标注验证边界，不默认购买计算资源。

1708—1710、三项目、家族/原文/Datawhale与全书最终公开继续；B完整听核沿用，短窗/词时间/TTS另核，Inter待全站性能审校。所有进程已终止，无待poll。历史12558B、首LF前缀、课程前缀/日志追加与旧1607保持，持续私有同步，Goal active。
'''
NOTE.write_bytes(note.encode())
def prepend(path,text):
    b=raw(path);i=b.index(b'\n')+1;(ROOT/path).write_bytes(b[:i]+b'\n'+text.encode()+b[i:])
prepend('HANDOFF.md','''> **最新续作定位（1707公开语料与多卡设计）**：2026-10-20，Goal active，父e67ac52f。两原文件1,943,728,838B已完整SHA核对；20k/2k故事转换、准备及独立重建通过，训练15902/验证4098/确认2000。retain/dedup实际流相同、精确副本0，按预定协议停止本次效果研究；真实CLI/实际流门均拒绝，未生成公开研究分数。见reading/small-lm-project-public-intake-v1.md及public-acceptance-v1.json。
>
> **单/多卡入口与失败**：原创train_distributed与用途/状态合同已写；单四GPU每步8192目标，engineering限原创fixture且显式≤4步，research须冻结非退化材料。真实双rank Gloo初始化报unsupported device，两worker退出1、零更新，无DDP通过。UV/TCP loopback探针亦失败，无环境修改；失败源码/日志保留。最终六单进程算术/计数/摘要/预算/研究门检查通过，不冒充通信/恢复或CUDA证据。
>
> **直接下一步**：固定提示生成与真实完整输出（UTF-8字节/特殊token边界）、完整项目报告，再1707八节正文/练习/互动/原创包/正式站验收。不要重跑已通过CPU或22k数据链路，不改数据制造去重差异。GPU与真实DDP按完整设计如实保留验证边界，不强制购卡。正式仍258+7；1708—1710/三项目/家族/原文/Datawhale/全书公开范围保持。
>
> **运行与来源**：上游全文及派生文本/流均.references忽略，仓库只保身份/选择偏移/统计和代码；下载、自动转换不计通读。固定DDP选段/工厂源码实际读，无新论文/Datawhale全文。无新代理/依赖/预训练权重/GPU/云费/公开站，无浏览器；所有命令终止无待poll。B完整听核沿用，短窗/词时间/TTS另核，Inter待全站性能审校。持续私有同步，首LF/历史12558B/课程前缀/日志追加/旧1607保持。
>

''')
prepend('research/curriculum-independent-research.md','''> **1707公开语料进展**：2026-10-20，父e67ac52f。完整两源校验、22k故事转换/独立重建通过；固定两训练流相同，按协议停效果研究，真实入口拒绝。单/多GPU入口与设计已写，Gloo真实初始化失败原件保留，最终六单进程检查通过且不冒充通信。见reading/small-lm-project-public-intake-v1.md；直接生成/综合报告与完整1707正文和正式验收，仍258+7，不重跑旧矩阵。

''')
with (ROOT/'research/implementation-log.md').open('ab') as f:
    f.write('''\n## 2026-10-20 — Lab121公开源链路、退化对照与分布式边界

父e67ac52f，上一轮/本轮progress。147990核干净树；ce9ef4七原创格式/本地HTTP方法通过；bd0e2a/e291e7真实下载完整1,943,728,838B并SHA核对。d59c6c/105ce5/ab676c完成固定20k/2k转换、准备与不导入生产模块的独立重建：15902/4098/2000，精确副本0，两训练流逐字节相同；study-material固定停止效果研究。62941d实际研究CLI及真实流门拒绝、无输出/优化，未把停止写成去重无效。22k选择身份/偏移、统计、原manifest6dec1b5cfc9f2ae5a070b33c9f502b8a7df487c8fd6b0ef730d8293ad2e3b6bc保留，c99f0b核上游源/派生文本与流忽略，不给通读信用。

单/多卡train_distributed与合同新增；3725d0双rank首轮init_process_group报unsupported gloo device，2027ea两进程退出1，零更新、无DDP通过。05c2e3实际读固定工厂，71ac52子进程UV/TCP设备构造亦失败；不改依赖/全局环境，不声称根因修复。保存失败版本后加engineering≤4步与research非退化门，927c3a五方法通过，再存旧版并加实时相同流拒绝，3935c7/7983c4六方法通过，只证明单进程算术/计数/摘要/条件，不替代通信。GPU/NCCL仍是完整执行设计与待目标环境验证边界，不设默认购卡任务。

2d499c/7d4a9e完整读回公开源/分布式说明；来源实际范围见ddp-primary，无论文/Datawhale全文信用。直接固定提示生成/完整项目报告、1707正文练习互动原创包与正式站验收，不再重跑CPU36步或22k链路、不改材料追求差异。站仍258+7，无build/browser/新代理/依赖/权重下载/GPU/云费/公开站；进程均终止。全目标active，B听核沿用，短窗/词时间/TTS及Inter仍分别收束，历史/前缀/追加及旧1607不变，持续私有push。\n'''.encode())
assert raw('HANDOFF.md').split(marker,1)[1]==tail
for p in ['HANDOFF.md','research/curriculum-independent-research.md']:
    old=subprocess.check_output(['git','show',parent+':'+p],cwd=ROOT)
    assert raw(p).endswith(old[old.index(b'\n')+1:])
assert raw('research/implementation-log.md').startswith(subprocess.check_output(['git','show',parent+':research/implementation-log.md'],cwd=ROOT))
paths=set()
for cmd in [['git','diff','--name-only','-z'],['git','ls-files','--others','--exclude-standard','-z']]:
    paths.update(p for p in subprocess.check_output(cmd,cwd=ROOT).decode().split('\0') if p)
assert all(p=='HANDOFF.md' or p.startswith(('research/','labs/121-small-lm-project/')) for p in paths)
assert all('1607' not in p and '__pycache__' not in p for p in paths)
receipt={'parent':parent,'goal_status':'active','scope':'public source preparation/stop decision and bounded distributed design; not 1707 formal acceptance',
         'data_stage_passed':True,'public_model_scored':False,'source_payload_bytes':1943728838,'selected_stories':22000,
         'study_decision':study['decision'],'prepared_manifest_sha256':study['prepared_manifest_sha256'],
         'ddp_execution_passed':False,'ddp_failure':'unsupported gloo device before any optimization','distributed_single_process_methods':6,
         'research_stop_gate_passed':True,'GPU_executed':False,'formal_content':258,'navigation':7,
         'history_suffix_bytes':len(tail),'history_suffix_sha256':sha(tail),
         'files':[{'path':p,'bytes':len(raw(p)),'sha256':sha(raw(p))} for p in sorted(paths)]}
DEST.write_bytes((json.dumps(receipt,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'files_before_receipt':len(paths),'data_passed':True,'ddp_passed':False,'goal':'active'}))
