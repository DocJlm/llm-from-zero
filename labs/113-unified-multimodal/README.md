# Lab113：同一张图的问答、重建、生成与编辑

[合同说明](DATA_AND_EVALUATION_CLARIFICATIONS_V1.md)纠正了控制样本按seed列表序号交替亮度的措辞，并明确G的背景任务域；原合同、代码和已运行结果身份保持。

本实验已有576张原创16×16小图、4032条请求、数据/评价器及七组数据检查。B原创小模型、训练/采样/恢复和显式图文编排已实现，完整B设计与D资源方案已写；九组B有限检查通过，实际只有4次optimizer调用，没有完整训练成绩。C开放模型采用、第8节及全章交付仍待续。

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

解释与推导位于[1617候选正文第7节](../../research/reading/multimodal-unified-course-candidate.md)，尚未接入正式站点。此前Janus/Chameleon/Show-o/Transfusion有限机制与实际来源仍在research台账，本批不重复执行或扩大其验证信用。下一步是C开放模型采用与资源补充、第8节，再练习、交互与正式章节。

## B模型的训练、采样与恢复

读[完整B设计](B_EXPERIMENT_DESIGN_V1.md)、[配置](b-experiment-v1.json)和[实现](b_unified_experiment_v1.py)。每核心84759参数，shared共用一份，separate四份339036参数；两个输入表示为full和brightness_blind。四任务使用固定协议token，Q预测单个答案类别，图像预测像素空间噪声；没有自然语言预训练、VAE或真实模型权重。

[九组首轮报告](results/b-first-v1/report.json)验证了输入隔离/288亮度对、69/133序列和attention、共同初始化/梯度归属、DDIM解析oracle、微批梯度、磁盘恢复、采样与选点拒绝、图文引用。三次短程train CLI共4次更新：1步、恢复到2步、连续2步。参数、AdamW、next_step和RNG逐位一致；第2步checkpoint只是有限检查产物，不能作为训练好的模型。

完整实验的12个训练作业在[计划](results/b-plan-v1/jobs.jsonl)中，全部not_started；[计划汇总](results/b-plan-v1/plan.json)是预算计数，不是执行进度。下面用shared/full/seed11演示，其他组合按清单分别指定新目录。命令只有显式执行才开始作业：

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

正式选点使用[完整R覆盖入口](b_select_complete_v1.py)，先读[资格补充](B_SELECTION_ADDENDUM_V1.md)。它要求96个R都有格式有效、可评分输出，再按最弱Q/G/E、均值、R误差和较早步数排序。旧入口可能在Q/G/E相同时偏好只有很少R成功输出的低条件MSE，保留作历史；[补充检查](results/b-selection-coverage-v1.json)记录这个分母反例和修正。

--runs须列出本作业全部十个预定validation目录；下面构造完整路径列表。程序检查每个候选的步数合法性和身份，候选列表仍须与作业清单一致，不能临时挑选好点。

~~~powershell
$validationBDirs = (1..10 | ForEach-Object { 'labs/113-unified-multimodal/results/my-b-val{0}' -f ($_ * 200) })
python -X utf8 labs/113-unified-multimodal/b_select_complete_v1.py --runs $validationBDirs --output labs/113-unified-multimodal/results/my-b-selection
~~~

冻结选择后，用selection.json的chosen.checkpoint运行test。额外的no_image和no_text沿同一已选checkpoint作推理条件敏感性对照，保持全部请求分母，不再用于重新选点：

~~~powershell
$selectedBCheckpoint = (Get-Content -LiteralPath 'labs/113-unified-multimodal/results/my-b-selection/selection.json' -Encoding UTF8 | ConvertFrom-Json).chosen.checkpoint
python -X utf8 labs/113-unified-multimodal/b_unified_experiment_v1.py sample --checkpoint $selectedBCheckpoint --split test --output labs/113-unified-multimodal/results/my-b-test
python -X utf8 labs/113-unified-multimodal/b_unified_experiment_v1.py sample --checkpoint $selectedBCheckpoint --split test --condition-mode no_image --output labs/113-unified-multimodal/results/my-b-no-image
~~~

当前实际只做过每任务1条、两步采样的有限[四条输出](results/b-first-v1/sample/predictions.jsonl)，[指标](results/b-first-v1/sample/metrics.json)仍按672请求记录缺失。没有执行32步完整验证、120点选点或最终测试；人工排序夹具不算模型成绩。

## 图文编排与资源分档

~~~powershell
python -X utf8 labs/113-unified-multimodal/b_unified_experiment_v1.py mixed --checkpoint $selectedBCheckpoint --output labs/113-unified-multimodal/results/my-b-mixed
~~~

mixed先生成两张图，每张后面用实际生成像素回答四问，文本ref与图像slot/SHA绑定。这是显式程序编排，不等于模型自主决定模态或一直沿同一KV混合解码。有限[两步结果](results/b-first-v1/mixed/mixed.json)含两个图像/八段文字，生成图均不可由人工方块检测器解析，真值不可用及全部分母保留，不能用来展示模型画图质量。

shared配置的G和Q调用同一核心；separate配置按任务调用各自核心。两者输出格式相同，不意味着两者内部都共享参数。

[D资源与恢复](D_RESOURCE_AND_RECOVERY_V1.md)给出CPU、单GPU、多GPU独立作业/推理、DDP与模型切分边界，列出全局分母、随机流、状态、计时与OOM处理。当前CLI是单进程；没有执行GPU/DDP/模型切分或云作业。D中的字节计算是结构账本，不是显存实测。C选定公开模型后还需具体资产/接口与资源补充。

[16P算例校正](D_MEMORY_CLARIFICATION_V1.md)明确了动态任务与grad=None的影响：16P是假设完整参数/梯度/两个矩同时驻留的算账，不是当前程序每一步的固定内存下界。
