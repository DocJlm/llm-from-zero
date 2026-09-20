# Lab74：实现作者静态检查

2026-09-21。依据已封版1212研究与root接收合同实现；本记录是作者自查，不是独立设计或代码复核。根任务另行复核并负责首次执行。

## 实际读取与执行边界

完整读 `training-systems-tensor-parallel-root-intake.md`、design.md、design.json、notes.md、handoff.md，对照固定两fixture实现。来源判断继承原研究台账；本轮没有重读Megatron论文/上游源码，没有把读笔记说成原文全文阅读。

实际执行仅文件读取/写作、标准库JSON复制/解析及冻结字段相等性、`ast.parse`/AST节点遍历/字面量合同映射读取、文件字节SHA。7源码最终均AST通过，无assert。所有Lab模块/Torch均未import；没有运行CLI、smoke、候选、参照、erf/exp/sqrt、F/B、autograd、更新、随机采样、FD、通信、实验worker、计时或故障注入。目录只有9个源/说明文件，没有results或`__pycache__`。

## 代码与合同

| 文件/范围 | 静态采用与核对 |
|---|---|
| scalar_ops.py 全文76行 | 候选标量matmul、矩阵求和、精确GELU/导数。输出buffer先附到共享sink；保存`*_complete`。前向CDF供反向复用，候选special调用有attempt/completed。参照不导入本模块 |
| mlp.py 全文115行 | TP使用完整复制X；SP先按全局token行AG。A列/a项/B行切片，输出贡献SUM后只加一次c；c是两个不同列表对象的物理副本。反向同一G/4，dX各特征片SUM；SP对c的不同token贡献SUM，TP不把同一复制c梯度再加两次 |
| context_attention.py 全文100行 | 固定4token、两个query owner；KV按全局位置拼齐，mask采用全局k≤q，稳定softmax只有合法位置调用exp。保存有限raw score、mask/P/O，未序列化负无穷。反向本地dQ及完整坐标partial dK/dV，SUM后按原owner归还；远端质量只读已有P |
| references.py 全文65行 | 延迟import Torch，完整CPU版本2.8.x+cpu校验；float64 dense matmul/GELU(approximate=none)或causal attention，各一个标量L、一次autograd.grad。不调用候选数学/导数/布局helper。该模块顶层没有import节点，verify路径也不导入此模块 |
| checks.py 全文203行 | 七组检查。全量比较U/H/Z/L与30个MLP导数，两候选共142项；CP比较有限raw score/P/O/L与24导数共65项；合计207，先finite再固定容差。另核独立固定坐标/owner、22逻辑参数/24物理值、复制c、SP纸面dc、10合法位置、dKV SUM/归还与remote位置 |
| protocol.py 全文129行 | 固定脚本相对来源、输入与合同SHA；strict JSON及失败时非有限值显式标记。verify无import节点，仅解析已保存JSON/字节/结构/计数，不计算候选或autograd，不使用结果路径选择代码。README不作严格生成源绑定 |
| run_lab.py 全文171行 | guard在其余import/mkdir前。排他新目录；5路径从pending开始，F/B各有attempt/completed，先共享sink再调用，路径完成立即持久化。失败保留前面所有路径与当前可用数组/成本，无自动重试；最终manifest最后写，保存IO失败另标第7组失败 |
| config.json / README.md | 配置包含冻结JSON完整fixture，字段静态相等。README明确未执行结果、预给输入、5F5B计数单位、真实通信/性能边界及只读verify。原输入设计状态字段保留历史，实际完成状态由未来report/manifest决定 |

构造每个owner的输入/权重切片不算新fixture；三个MLP路径复用同一组数据。CP候选拼完整KV用于解释函数依赖，没有ring内存/通信实现，不为“各段独立attention”多跑第三路径。TP2CP2DP2组表没有进入代码作为第三fixture。

MLP共22唯一参数+8输入导数；CP只对24个QKV输入数值求导，模型可训练参数0。所有路径均无optimizer。两种loss都显式除全局token数4；复制输出不创建第二份逻辑目标，SP loss为已有本地行贡献之和。

## 计划预算，不是运行成绩

五条固定路径为MLP dense、TP、TP+SP，attention dense、CP，各计划1F/1B。合计5F5B，其中2次autograd、3次标准库解析反向。每条路径还完整记录两owner局部数组，未以“一个forward”掩去两块计算。

从源码固定循环纸面计数：候选sqrt5、erf32、exp42（GELU反向32+attention合法位置10）。这些是实施前预计的显式标准库调用，代码将记录实际attempt/completed；没有据此声称Torch内部算术只有同样次数。0update/显式随机抽样/FD/真实集合通信/分布式worker/计时。

207个数值对的数量由固定shape推得；当前没有任何误差/通过成绩。输入、owner、mask、载荷关系等结构比较不混入207数量。未设置8组/26sqrt这类Lab73特有预算；本实验是7个有意义检查组。

## 失败与只读核验

每个路径的forward/backward字典在report中预先存在；调用前登记阶段和attempt，返回后才标completed。候选matmul/非线性/求和数组先进入共享sink再写；局部owner保留complete状态。异常时保存已完成路径、当前部分值和traceback。未执行路径显式pending；未完成数组的初始零/部分累计值不作完整结果。Torch单次autograd若异常，没有返回的内部梯度不冒充已获得结果；已输出的前向数组仍在report。

run复制冻结设计JSON原字节为input.json，保存Python/Torch完整版本及CPU/float64/线程数。生成绑定为7Python+config和3冻结合同，共11条；README可正常增补说明，不使旧结果失去代码身份。report/progress写后核实际字节，manifest最后提交；failure标记会让verify拒绝成功包。底层介质无法再写或进程硬终止不能保证保存内存中所有记录，未设计通用故障矩阵。

AST核verify函数的调用范围为固定文件读、JSON、SHA、集合/记录条件；无Torch/Lab import、F/B、autograd或special函数。它核保存的207坐标不重复、passed标志、5路径计数、2autograd、候选special计数和零工作项，**不独立重新计算数学结果**，也不是防恶意重写整个manifest的签名系统。异地cwd及-O拒绝只做静态判断，未运行对应CLI。

## 最终文件身份

| Lab74文件 | 字节 | SHA256 |
|---|---:|---|
| checks.py | 12518 | `cff395bbcc11eb8d9548862bec37f38e0403523291ef65fecf92390c005395cd` |
| config.json | 6451 | `7e58d610984856941d6764ff03a6ac9b101ee5bbe8a8b6e22960035598664847` |
| context_attention.py | 5711 | `9c9074625e8dffa43dbbf416b33857600d84a9383a7d16dd35b2bcbeea7502f7` |
| mlp.py | 6699 | `bf010728cb6cc91c384a23fe70d02004903c7a8ffa26ed6d45a13f25eeec4361` |
| protocol.py | 6064 | `db796d78f71ee20ef5ca3ff2f27ff1b74a28894ab14e1757d375962155d345ee` |
| README.md | 7769 | `ae2addbbfb55437f052e84e2848f788e78b5270da6c184b1dcc6647abff9ae7c` |
| references.py | 2844 | `ecae57875ec922da2977e6ad71d5ef1338ba5818b414532872070044c4e3be3e` |
| run_lab.py | 8691 | `110e5a58652c96d900c1ed8ee0f12e16c59d187dc527b5442de161e003a8f956` |
| scalar_ops.py | 2620 | `cb289705d5c1850898509c07f113f4ff035807d6db47f6f01b11a79d0fe4accf` |

冻结依赖读取SHA均与protocol字面量匹配：design.md `ff8aeea1e9f7525a51e767741663c34e9a1cc7948488f4054c5dfd35a24a9893`；design.json `3ff7b4feed10a82b4ed22ed110b0ce9b1939688868fa3a88cef1ae09e6cf8f01`；notes.md `e6af9b330397a0df6d1a2889aa61738c8bdfd7440e7a3fc0e2e9d0b286bf953c`。

作者未发现需更改冻结设计的阻塞，但AST/纸面检查不等于程序正确运行。留待独立静态复核、源码备份及唯一首次执行后形成真实结果。没有修改Lab73或任何其他Lab、冻结研究、正文/Git。
