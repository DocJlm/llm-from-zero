# Lab113：同一张图的问答、重建、生成与编辑

[合同说明](DATA_AND_EVALUATION_CLARIFICATIONS_V1.md)纠正了控制样本按seed列表序号交替亮度的措辞，并明确G的背景任务域；原合同、代码和已运行结果身份保持。

2026-12-09 更新。B 的 12 组小模型已在 CPU 各完成 2,000 步。全部 120 个验证点重算后，12 组选点与冻结记录一致。测试时完整条件、去源图和去文字各 8,064 条。消去亮度的六组都答对了 48/96 道亮度题。完整条件的 3,456 张图均未达到方块要求。C 的 1,446 条预训练请求和多 GPU 仍为设计。整书仍在制作，尚未公开发布。

[1617 课程](../../docs/zh-cn/course/16-multimodal/unified-multimodal.md#unified-observed) · [实验阅读页](../../docs/zh-cn/labs/unified-multimodal.md#unified-reader) · [下载实测包](../../docs/public/labs/unified-results/unified-results.zip) · [复做步骤与证据](../../research/first-edition-review/part16-lab113-protocol.md)

先读[数据与评价合同](DATA_AND_EVALUATION_V1.md)，再看[数据/评价实现](data_eval_v1.py)。数据文件的`input`是模型允许读取的内容，`target`只用于监督和评价。场景ID只作加载键，不能把它携带的属性拼进模型提示。

从项目根目录运行，仅需Python标准库：

```powershell
python -X utf8 labs/113-unified-multimodal/data_eval_v1.py build --output labs/113-unified-multimodal/results/my-data
```

输出目录必须新建。已有[数据清单](results/data-v1/manifest.json)、[场景索引](results/data-v1/scenes.jsonl)和[任务请求](results/data-v1/requests.jsonl)。训练384图/2688请求，验证96图/672请求，测试96图/672请求。G训练用多参考目标，G评价按合法条件集合及四次采样统计，与Q/R/E按场景评价分开。

数据是人工组合，全部前景属性在各背景族平衡。原图与编辑目标跨split没有完全相同像素；相同前景组合跨split有意重复，只考查不同背景下的已知属性，不是自然图像或未知组合泛化。

G的“背景未指定”指单方块/近灰背景这个人工任务域内，不要求某个特定背景灰度。固定检测器仍要求其他像素不成为额外彩色前景（通道差小于40）；这不是允许任意自然背景的开放图像生成评分。模型适配时应一起传达任务域说明，且为该说明记录版本，不能在测试后按结果改变它。

查看[首轮七组报告](results/data-eval-first-v1/report.json)不需要重跑。若需要复核，可使用新目录；除标准库外，需要既有PyTorch CPU来做一组标量自动微分：

```powershell
python -X utf8 labs/113-unified-multimodal/probe_data_eval_v1.py --data labs/113-unified-multimodal/results/data-v1 --output labs/113-unified-multimodal/results/my-probe
```

检查器独立按像素坐标重建576张图，核全部派生关系/计数/跨split哈希，验证粗表示上界、问答覆盖分母、生成条件组、图像格式拒绝及不等量归约。没有加载模型、下载权重、更新参数或启动多进程DDP。

四类任务的已知正确控制在[评价报告](results/data-eval-first-v1/oracle-evaluation/report.json)均成功；[复制原图的编辑控制](results/data-eval-first-v1/copy-input-edit-evaluation.json)全部失败。[oracle预测](results/data-eval-first-v1/oracle-predictions.jsonl)直接使用已知标签/绘图规则，是评价器检查材料，不能作为学习模型成绩，也不能作为G模型推理输入。

对实际模型保存的输出进行评价：

```powershell
python -X utf8 labs/113-unified-multimodal/data_eval_v1.py evaluate --data labs/113-unified-multimodal/results/data-v1 --predictions path/to/predictions.jsonl --split validation --output labs/113-unified-multimodal/results/my-metrics
```

预测记录的最小形状如下。Q填写答案；R/G/E填写16×16×3的整数RGB数组；运行错误用`status: "error"`和`reason`保留。下面两个ID只是结构示例，应从对应请求清单取真实ID：

```json
{"request_id":"对应的请求ID","status":"ok","answer":"red"}
{"request_id":"另一个请求ID","status":"error","reason":"本次模型调用失败"}
```

评价器不会替输出裁剪数值、修正大小或选择最好的一次采样。缺失结果计入分母；重复ID、陌生ID或混入另一split的记录会拒绝。结果保存逐项状态、按任务分母、G逐条件亮度分布及输入身份。全部请求失败时条件质量为null，不能伪装成0误差。

解释、推导、六道完整题解和六个机制交互已接入[1617正式课程](../../docs/zh-cn/course/16-multimodal/unified-multimodal.md)，并完成本地生产构建和浏览器验收；[早期候选正文](../../research/reading/multimodal-unified-course-candidate.md)保留作制作记录。题解覆盖信息损失、联合词表、混合监督与可见范围、遮罩/CFG、损失归约、配对评价和资源恢复。Janus/Chameleon/Show-o/Transfusion的实际阅读与有限检查仍以research台账为准，不重复计信用；完整B训练、C真实模型请求和多GPU运行仍是设计范围，全书尚未公开发布。

## B模型的训练、采样与恢复

读[完整B设计](B_EXPERIMENT_DESIGN_V1.md)、[配置](b-experiment-v1.json)和[实现](b_unified_experiment_v1.py)。每核心84759参数，shared共用一份，separate四份339036参数；两个输入表示为full和brightness_blind。四任务使用固定协议token，Q预测单个答案类别，图像预测像素空间噪声；没有自然语言预训练、VAE或真实模型权重。

[九组首轮报告](results/b-first-v1/report.json)验证了输入隔离/288亮度对、69/133序列和attention、共同初始化/梯度归属、DDIM解析oracle、微批梯度、磁盘恢复、采样与选点拒绝、图文引用。三次短程train CLI共4次更新：1步、恢复到2步、连续2步。参数、AdamW、next_step和RNG逐位一致；第2步checkpoint只是有限检查产物，不能作为训练好的模型。

[计划](results/b-plan-v1/jobs.jsonl)和[计划汇总](results/b-plan-v1/plan.json)保留冻结时的 not_started 标记，实际进度见[训练核验](../../research/first-edition-review/part16-lab113/training-audit.json)。下面用 shared/full/seed11 演示，其他组合按清单分别指定新目录。

~~~powershell
python -X utf8 labs/113-unified-multimodal/b_unified_experiment_v1.py train --sharing shared --representation full --seed 11 --updates 2000 --micro-batch 2 --output labs/113-unified-multimodal/results/my-b-shared-full11
python -X utf8 labs/113-unified-multimodal/b_unified_experiment_v1.py sample --checkpoint labs/113-unified-multimodal/results/my-b-shared-full11/step-000200.pt --split validation --output labs/113-unified-multimodal/results/my-b-val200
~~~

依次对200、400直到2000的十个预定checkpoint运行完整validation。每次672请求、图像32步、full条件，不使用limit或两步检查覆盖正式结果。sample同时保存predictions、raw浮点/越界比例、全分母metrics和身份记录；G的验证/测试phase参与随机种子派生。

同环境、同micro2恢复到总400步的示例：

~~~powershell
python -X utf8 labs/113-unified-multimodal/b_unified_experiment_v1.py train --sharing shared --representation full --seed 11 --updates 400 --micro-batch 2 --resume labs/113-unified-multimodal/results/my-b-shared-full11/step-000200.pt --output labs/113-unified-multimodal/results/my-b-resume400
~~~

改micro、sharing、representation、seed、device、数据或代码会被恢复身份拒绝。要比较新的设置，应开新实验分支。已存deliberately-corrupted.pt用于SHA拒绝，勿把它当恢复点。

## 验证选点与条件对照

固定共享骨干、完整亮度、种子 11 后重跑的 2,000 次 CPU 更新，保存了从 200 到 2,000 的十个检查点。用标准库重算 6,720 条验证预测，选中第 1,800 步。原来十二组的候选与胜出步数也已逐组复核。[实测包](../../docs/public/labs/checkpoint-selection/checkpoint-selection.zip) · [同一训练条件复做与十二组历史核对](../../research/first-edition-review/selection-steps-history.json)

正式选点使用[完整计划入口](b_select_complete_v2.py)，先读[资格补充](B_SELECTION_ADDENDUM_V1.md)。它要求96个R都有格式有效、可评分输出，再按最弱Q/G/E、均值、R误差和较早步数排序。旧入口可能在Q/G/E相同时偏好只有很少R成功输出的低条件MSE，保留作历史；[补充检查](results/b-selection-coverage-v1.json)记录这个分母反例和修正。

--runs须列出本作业全部十个预定validation目录；下面构造完整路径列表。程序先核每份候选的实际身份，再检查每个预定步数恰好出现一次。缺失、重复或多交均不产生选择结果。[十步实测与可下载的预测](../../docs/zh-cn/labs/unified-multimodal.md#ten-validation-steps)

~~~powershell
$validationBDirs = (1..10 | ForEach-Object { 'labs/113-unified-multimodal/results/my-b-val{0}' -f ($_ * 200) })
python -X utf8 labs/113-unified-multimodal/b_select_complete_v2.py --runs $validationBDirs --output labs/113-unified-multimodal/results/my-b-selection
~~~

冻结选择后，用selection.json的chosen.checkpoint运行test。额外的no_image和no_text沿同一已选checkpoint作推理条件敏感性对照，保持全部请求分母，不再用于重新选点：

~~~powershell
$selectedBCheckpoint = (Get-Content -LiteralPath 'labs/113-unified-multimodal/results/my-b-selection/selection.json' -Encoding UTF8 | ConvertFrom-Json).chosen.checkpoint
python -X utf8 labs/113-unified-multimodal/b_unified_experiment_v1.py sample --checkpoint $selectedBCheckpoint --split test --output labs/113-unified-multimodal/results/my-b-test
python -X utf8 labs/113-unified-multimodal/b_unified_experiment_v1.py sample --checkpoint $selectedBCheckpoint --split test --condition-mode no_image --output labs/113-unified-multimodal/results/my-b-no-image
python -X utf8 labs/113-unified-multimodal/b_unified_experiment_v1.py sample --checkpoint $selectedBCheckpoint --split test --condition-mode no_text --output labs/113-unified-multimodal/results/my-b-no-text
~~~

早期[四条输出](results/b-first-v1/sample/predictions.jsonl)和[指标](results/b-first-v1/sample/metrics.json)只覆盖每任务一条、两步采样。正式实验另存[全量选点记录](../../research/first-edition-review/part16-lab113/selection.json)及[三种测试条件](../../research/first-edition-review/part16-lab113/test-audit.json)。图像统一用 32 步。生成后再问答另有 24 张图和 96 条引用，图片均不可解析。

## 图文编排与资源分档

~~~powershell
python -X utf8 labs/113-unified-multimodal/b_unified_experiment_v1.py mixed --checkpoint $selectedBCheckpoint --output labs/113-unified-multimodal/results/my-b-mixed
~~~

mixed先生成两张图，每张后面用实际生成像素回答四问，文本ref与图像slot/SHA绑定。这是显式程序编排，不等于模型自主决定模态或一直沿同一KV混合解码。有限[两步结果](results/b-first-v1/mixed/mixed.json)含两个图像/八段文字，生成图均不可由人工方块检测器解析，真值不可用及全部分母保留，不能用来展示模型画图质量。

shared配置的G和Q调用同一核心；separate配置按任务调用各自核心。两者输出格式相同，不意味着两者内部都共享参数。

[D资源与恢复](D_RESOURCE_AND_RECOVERY_V1.md)给出CPU、单GPU、多GPU独立作业/推理、DDP与模型切分边界，列出全局分母、随机流、状态、计时与OOM处理。当前B CLI是单进程；没有执行GPU/DDP/模型切分或云作业。D中的字节计算是结构账本，不是显存实测。C的具体资产、接口及资源补充已写在[完整C设计](C_EXPERIMENT_DESIGN_V1.md)中。

[16P算例校正](D_MEMORY_CLARIFICATION_V1.md)明确了动态任务与grad=None的影响：16P是假设完整参数/梯度/两个矩同时驻留的算账，不是当前程序每一步的固定内存下界。

## C原版Janus的固定采用与请求

读[完整C设计](C_EXPERIMENT_DESIGN_V1.md)、[源与资产清单](c-release-v1.json)、[许可及修改说明](C_THIRD_PARTY_NOTICE.md)。源码固定78aa8ad，模型资产固定2cf2f40；Q/G走公开入口，codec_R仅为VQ编码解码诊断，不冒称统一模型的重建或编辑能力。

[计划清单](results/c-plan-v1/requests.jsonl)包含6预检及1440主请求（Q1152、G192、codec_R96），[输入索引](results/c-plan-v1/inputs.json)绑定98张PNG的原始16与384像素身份。所有模型job均not_started，计划器只生成原创输入与JSON：

~~~powershell
python -X utf8 labs/113-unified-multimodal/c_plan_eval_v1.py plan --output labs/113-unified-multimodal/results/my-c-plan
~~~

[C七组首轮报告](results/c-first-v1/report.json)验证19源/7非权重身份、98图整数放大与PNG读回、计划/分片/配对、严格答案解析、三步替代评分器、原生/缩图反例和缺资产门槛。没有导入Janus模型或加载权重。synthetic-controls文件使用绘图规则和真值，只检查评分器；不是模型输出。缺model.safetensors时CLI退出1是预期拒绝，不能记作完整模型运行失败或成功。

作者随后在未覆盖的execute路径发现v1缺少hashlib导入。[补充说明](C_RUNTIME_ADDENDUM_V2.md)保留原件，正式入口改为[c_runtime_v2.py](c_runtime_v2.py)。[补充结果](results/c-runtime-v2/report.json)重现旧错误，并以替代模型对象检查真实请求循环：六条正常落盘、普通错误后继续、模拟OOM后保留一条错误及五条缺失。它没有导入Janus，也不表示真实模型或候选环境已验证。

## C环境与本地模型准备

只有决定实际运行C时才准备独立环境和权重。约4.18GB权重未由本批取得。候选使用Python3.10与[固定直接依赖](c-environment-candidate-v1.txt)，未在完整Janus上验证，安装后还需记录全部实际依赖版本与wheel构建。

~~~powershell
py -3.10 -m venv .references/c-janus-venv
.references/c-janus-venv/Scripts/python.exe -m pip install -r labs/113-unified-multimodal/c-environment-candidate-v1.txt
git clone --no-checkout https://github.com/deepseek-ai/Janus.git .references/c-janus-source
git -C .references/c-janus-source checkout 78aa8ad49dfb6f97470b230e0c4258a3454f65f7
~~~

从[指定模型修订](https://huggingface.co/deepseek-ai/Janus-1.3B/tree/2cf2f4092e27d56c18860bb21ff910fb54cd77cb)取得c-release清单中的7个非权重文件及model.safetensors，保存在.references/c-janus-model，文件名保持。源码目录保留LICENSE-CODE/LICENSE-MODEL；模型使用条件由原许可说明。本适配器不会代为下载、接受账户条件或改用最新版。

先做本地身份与环境核查：

~~~powershell
.references/c-janus-venv/Scripts/python.exe labs/113-unified-multimodal/c_runtime_v2.py audit --source-dir .references/c-janus-source --model-dir .references/c-janus-model --output labs/113-unified-multimodal/results/my-c-audit
~~~

若只检查非权重，可加--metadata-only，此时local_weight_verified和complete_model_ready为false，不是运行许可或全链路通过证明。实际加载还会核对missing/unexpected等键、pad/图像标记、模板与归一化。候选环境不匹配或权重缺失时停止，不在已有工作环境自动升级依赖。

## C预检、分片和汇总

下面示范CPU float32入口；显式使用支持bf16的GPU时改为--device cuda --dtype bfloat16，并把设备/精度差异记入结果。这里没有GPU运行成绩或显存承诺。

~~~powershell
.references/c-janus-venv/Scripts/python.exe labs/113-unified-multimodal/c_runtime_v2.py run --plan labs/113-unified-multimodal/results/my-c-plan --stage preflight --source-dir .references/c-janus-source --model-dir .references/c-janus-model --device cpu --dtype float32 --output labs/113-unified-multimodal/results/my-c-preflight
python -X utf8 labs/113-unified-multimodal/c_plan_eval_v1.py evaluate --plan labs/113-unified-multimodal/results/my-c-plan --stage preflight --runs labs/113-unified-multimodal/results/my-c-preflight --output labs/113-unified-multimodal/results/my-c-preflight-metrics
~~~

确认来源、输出、原生图片和分母后再以--stage main运行主清单；不根据测试效果临时调提示/阈值。--rank与--world-size只把固定请求分给独立完整模型，当前每worker仍需装下整模型；不是参数并行。每worker写新目录，完成后将全部目录传给evaluate的--runs，重复ID拒绝，漏项计入全1440分母。

中断后可用--job-id明确重试原计划请求，写到新目录；汇总时必须选择每个ID的一条最终记录并保留旧尝试作为审计，不能把重复尝试同时塞入评分器。未实现图码生成中途KV恢复；同seed从头重跑不是从第300码继续。

每条G保存384原生PNG、float原件/越界比例、576图码及16探针。Q保留raw文字/token、模板长度与像素范围；codec_R的结果单列。原生结构和缩图模板结果分栏，人工审阅表仍待填写。实际性能、全部模型请求和候选环境都需运行后据实记录，不把请求计划或有限检查充当成绩。

图码列表位于每条record.json；归档时对记录文件计算SHA，覆盖其中图码与解码设置。运行器已给PNG/raw单独SHA，尚不单独给图码列表一个摘要。归档示例：

~~~powershell
Get-ChildItem -LiteralPath 'labs/113-unified-multimodal/results/my-c-preflight' -Filter record.json -Recurse -File | Get-FileHash -Algorithm SHA256 | Export-Csv -LiteralPath 'labs/113-unified-multimodal/results/my-c-record-sha.csv' -NoTypeInformation -Encoding UTF8
~~~

当前计时与CUDA峰值字段覆盖每条请求，CPU RSS为null。C设计中的加载、视觉编码、语言解码、VQ各阶段测量是实际运行时进一步加测的项目，当前CLI没有提供分阶段实测。未运行的硬件数据保持空缺。


## Seed视觉的独立增量附件

[seed-vision-v1](seed-vision-v1/README.md)新增标准库预算、事件时刻、两种mask与时间表实验，配完整CPU→小模型→公开BAGEL→多GPU设计。它不改变上文Q/R/G/E、B4次有限optimizer更新与C1446请求未运行的记录。正式说明见[Seed视觉路线](../../docs/zh-cn/models/seed-vision.md)、[SeedVL带读](../../docs/zh-cn/papers/seed-vl.md)与[BAGEL带读](../../docs/zh-cn/papers/bagel.md)。


## 图像奖励与加速的补充

Lab151的[Seed图像伴随包](../151-preserve-edits/seed-image-v1/README.md)进一步核奖励概率、逐token元查询、ODE梯度和原权重prefill的条件边界。该独立目录没有改写本Lab的原任务、训练与请求状态；正式带读分别为RewardDance和Hyper-BAGEL。
