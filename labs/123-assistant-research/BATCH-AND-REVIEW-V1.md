# Lab123：整批任务怎样重开、重试和交账

如果一个任务生成失败，而汇总脚本只扫描成功答案文件，它可能把“2道成功、2道失败、932道没做”写成“2/2成功”。这里从冻结的936项清单出发，逐项读取原工作库和进程回执。没有文件的项目仍占一个位置；机械通过的候选仍需要单独判断是否回答正确、引文是否支持断言。

本阶段完成按rank运行、有限重试、请求保存后的重开、显式评审和完整清单汇总。实际执行的是作者控制，不是模型研究成绩。正式模型矩阵未运行；本阶段没有新分词、权重加载、模型前向、ASR、训练或GPU计算。

## 1. 一个任务占哪个位置

`research-plan-v1/`的936项科学条件保持原样。`research-plan-v2/`至`research-plan-v4/`只加入并更新批处理源码身份；三个目录的文件都保留，不覆盖。**当前入口使用research-plan-v4/plan.json**，JSON schema仍为第二代计划格式。旧源码可在各运行目录的`sources/`中核回。

每种设备配置有180项测量：24题×2种文字取证方式×3次重复，加6组整图/数值裁剪×3次重复。每个rank另有4项预热，所以总计900项测量、36项预热。预热不进入质量率。

| 配置 | 各rank测量项数 | 各rank加预热后的项数 |
| --- | --- | --- |
| CPU FP32 | 180 | 184 |
| 单GPU FP32 | 180 | 184 |
| 单GPU BF16 | 180 | 184 |
| 两个完整模型副本 | 72、108 | 76、112 |
| 四个完整模型副本 | 30、42、42、66 | 34、46、46、70 |

测量项按问题ID的SHA256分配rank，同题的两种输入和三次重复在同一rank。每项使用自己的工作库，最多两个尝试位置。rank写锁跨整个运行调用保持；初始化共享绑定可等待最多5秒，实际rank写入和收集锁不等待。收集时碰到忙rank，会为这个rank的全部计划项记`rank_busy`，不会将其丢掉。

`run_rank_v1.py`的公开命令只能使用旧的真实模型执行入口。作者控制通过测试模块中的明确接口传入，并要求整个批次绑定为`authored_control`；两种来源不能在同一根目录混用。控制候选不会计入模型质量。

## 2. 重开时先读原操作

初始化、材料准备、模型启动、保存分别使用固定operation ID。程序在COMMIT后未写完旁边的说明文件，重开时仍从原操作取回相同receipt。每次准备都核对模型实际输入投影摘要与冻结输入，不根据答案更换材料。

同一次attempt已存在时，单次控制器只查询原运行。进程仍活着或生死无法确认，批处理保留pending，不能新建第二次。已有工作库在这种状态下也不会被初始化、重写或另起子进程。只有进程树明确终止，缺结果的原run才能归档为abandoned。

本协议只对明确超时、已终止的缺结果中断、结果登记前的进程失败考虑第二次。缺权重、权重校验错误、设备或上下文问题、格式/引用拒绝、语义失败均不换一次“碰碰运气”。未知的已归档错误保守地不重试。成功候选取第一次机械通过结果；不按确认组得分择优。第二次仍失败即耗尽，绝不生成attempt-3。

缺权重/设备不可用会停止当前rank，避免为剩余项目重复支付同样的启动成本。`--max-jobs`是本次最多处理的未完成job数，每job至多两次；已终结项目在再次运行rank命令时跳过。rank目录内的`STOP`在两个job之间检查，不等于中止正在运行的模型。单次300秒期限仍由原Windows Job后端执行。

## 3. 保存与评审是两个动作

主文字测量要求保存，图像诊断和预热不要求。机械通过后，先保存revision1为`unreviewed`，关闭工作库后重新打开，核回原保存回执、候选身份、材料身份和笔记修订。已有保存回执不会让再次启动生成。

`review_job_v1.py`接受一个明确的评审请求，绑定计划SHA、job ID、candidate SHA及packet SHA，要求逐条覆盖断言，并记录评审者、来源、整题正确性与理由。错误候选摘要、缺失/重复断言索引、空理由均拒绝。无断言回答也须填写判断理由。它不由rank运行器自动调用。

现有接口记录一次显式评审；它不自动重存笔记、不覆盖旧review，也不自动修订错误回答。初始笔记的“未审”快照保留，当前候选的“无支持”评审另存。需要更正评审或形成带评审的新笔记修订时，须使用原工作库明确的revision接口；不能改旧JSON来伪装历史。

作者控制刻意写了“结果是900克”，同时附一段确实存在的原文。机械引用检查通过，之后明确评为unsupported、整题incorrect。这验证了两个检查各管什么，不能声称模型真的说错了900克。

## 4. 实际运行、失败和核对

| 证据目录 | 实际结果 |
| --- | --- |
| `results/batch-v1/` | 计划生成相对路径错误后的失败探针，0项检查、0任务运行；源保留 |
| `results/batch-v2/` | 18项检查通过；主批4个作者任务、6次实际尝试，另1个rank预热控制 |
| `results/batch-extensions-v1/` | 首次双rank初始化锁争用，一方启动前退出；另一方完成1个作者预热；失败、两个控制拥有者及源码保留 |
| `results/batch-extensions-v2/` | 初始化短等待修复后，双rank并行和评审/汇总边界8项通过；2个作者预热 |
| `results/batch-audit-v1/` | 另一个程序直接查SQL/blob、OS进程身份、计划版本与资源算术；通过 |

首轮18项包括：结果前真实exit17触发第二次；两次exit17后无第三次；作者缺权重分类不重试；同job再调用不启动、数据库字节不变；先存未审再重开；显式unsupported不改变旧笔记；忙rank完整分母；额外/重复目录拒绝；控制来源不能换为真实模型；错误rank拒绝。真实缺权重分类另外只读上一阶段的实际旧CLI失败，不重跑模型入口。

修后8项包括两个真实拥有者进程的时间窗重叠、各rank独立库、预热不保存、错误评审覆盖不占住请求文件、改正后的显式评审可提交、unknown生死状态不写库不启动、即使构造“预热已审正确”的内存行也不算质量率，以及完整缺项清单。最后那个内存行是纯函数合同输入，没有写入模型工作库。

独立审计检查了14个真实Job进程树的当前终止状态、8个工作库、10条材料attempt、7条authored_control run/result、6个控制候选、2条初始note、2条unsupported review。3次结果登记前exit17没有model_run，但其启动和资源仍保留。外层rank拥有者与内层attempt属于嵌套Job，不能把两者资源相加。

主控制批的汇总仍有936行：accepted2、failed2、not_attempted932；6次实际尝试墙钟合计10.099554秒，Job用户CPU3.25秒、内核1.484375秒，最大PeakJobMemoryUsed为56958976字节。修后双rank控制批为accepted2、not_attempted934；两个内层attempt墙钟合计5.916526秒。这些是作者控制的流程成本，不是模型时延、显存、吞吐或质量结果。

## 5. 运行命令与查看顺序

下列命令从仓库根目录运行。现有环境与固定元数据目录只用于明确示例；入口不会下载缺失的权重或依赖。先确认本地模型目录符合旧锁文件，再决定运行范围。普通运行仍是每请求一个新进程，每次加载成本都在内；不是常驻服务吞吐实验。

```powershell
# 只处理此rank接下来的一个未完成job；首次从预热开始。
& .venv-resolution/Scripts/python.exe -X utf8 labs/123-assistant-research/run_rank_v1.py --plan labs/123-assistant-research/research-plan-v4/plan.json --root labs/runs/lab123-model-batch --profile cpu-fp32 --rank 0 --model-dir .references/multimodal-resolution/qwen2-vl-code-v1/model --max-jobs 1

# 再次调用相同root/profile/rank从原回执恢复；另存一次完整清单快照。
& .venv-resolution/Scripts/python.exe -X utf8 labs/123-assistant-research/collect_batch_v1.py --plan labs/123-assistant-research/research-plan-v4/plan.json --root labs/runs/lab123-model-batch --output labs/runs/lab123-model-collection-1

# 阅读实际候选与材料后手工写评审请求，不能复制作者控制的判定当模型评审。
& .venv-resolution/Scripts/python.exe -X utf8 labs/123-assistant-research/review_job_v1.py --plan labs/123-assistant-research/research-plan-v4/plan.json --root labs/runs/lab123-model-batch --request labs/runs/lab123-explicit-review.json
```

评审请求字段为`plan_sha256/job_id/candidate_sha256/packet_sha256/assessment/claim_reviews/no_claims_reason`。`assessment`含`reviewer/reviewer_origin/answer_verdict/reason`；真实模型批次的评审来源必须为`human`，整题判定为`correct/incorrect/partial/unjudgeable`之一。每个claim评审含`claim_index/verdict/reason`，支持判定为`supported/partial/unsupported/unknown`之一。所有身份取自本批实际collection和候选，不能沿用旧控制样例。

多GPU完整副本以同一批root、同一profile、不同rank启动，每个rank使用`cuda:<rank>`。不要同时启动使用同一设备的其他profile来解释性能；当前程序没有全机GPU排他锁。跨主机批次绑定会拒绝，不把两台机器的文件夹拼成一次本机并行实验。模型切分不是这个副本入口，也不是DDP训练。

已有控制结果无需重复。需要验证修改时，输出使用新目录。`probe_batch_v1.py`、`probe_batch_extensions_v1.py`是作者控制入口；`audit_batch_v1.py`是本批具体版本证据的独立审计，后续新增版本应写新的审计记录，不能拿旧参数证明新代码。

## 6. 汇总能说明什么，还有哪些边界

每个profile/文字方式/测量重复的分母固定24题，图像诊断单列6组，预热单列。多次重复仍只有6组父材料。没有显式模型评审时质量率为null；有部分评审时，已核正确、断言支持且保存条件满足的数量除以**完整计划分母**，缺项/失败/未审不会消失。这是已确认成功的占比，不是对未审答案正确性的猜测。

资源汇总包含所有有回执的失败尝试，缺回执另计。墙钟之和不是多rank总历时，Job内存不是RSS或GPU显存。collector没有协调全机统一起止窗，所以全局吞吐为null。忙rank暂不提供其资源，快照会明确标busy，须在rank终止后重新收集才能得到完整账。

实际旧模型执行的预处理/生成/归档阶段沿用上一阶段记录；新增rank调用记录开始与结束时间，含它的初始化与保存工作，但没有分别采样准备/保存进程的内存与CPU。尚需在完整资源指南中明确这一测量缺口、GPU生成峰值与加载峰值的差异。GPU、BF16、两卡/四卡实际模型能力及POSIX所有权后端均未实测或实现，不能从作者并行控制外推。

下一阶段完成完整CPU至多GPU指南、综合报告、1709正文八节/题解/交互/读者包及正式站验收。本阶段没有新增正式内容页，仍262内容页+7导航页；全书Goal保持active。
