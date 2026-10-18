# Lab113：同一张图的问答、重建、生成与编辑

[合同说明](DATA_AND_EVALUATION_CLARIFICATIONS_V1.md)纠正了控制样本按seed列表序号交替亮度的措辞，并明确G的背景任务域；原合同、代码和已运行结果身份保持。

本实验先把任务和评分规则做成可重建的材料。已有576张原创16×16小图、4032条请求、数据生成器和四类任务评价器；七组有限检查已通过。完整模型、训练/采样、交错输出、开放模型采用和CPU至多GPU实验设计仍需续作，当前没有训练结果。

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

解释与推导位于[1617候选正文第7节](../../research/reading/multimodal-unified-course-candidate.md)，尚未接入正式站点。此前Janus/Chameleon/Show-o/Transfusion有限机制与实际来源仍在research台账，本批不重复执行或扩大其验证信用。下一步是完整B模型/训练/采样、C开放模型和D资源/恢复设计，再练习、交互与正式章节。
