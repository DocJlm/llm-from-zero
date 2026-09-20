# Lab74 首次结果独立只读审查

2026-09-21。审查对象为 `labs/74-tensor-context-parallel/results/reference-v1/` 四份冻结产物。生成源码与静态审查先由根任务备份到 `6b54cb9721afdaead4b80a77988b790606394a59`，随后根任务执行唯一固定运行。本记录仅核已有结果，**不是第二次实验或机制重放**。

结论：没有发现保存身份、数值比较、归属、分母或部分贡献合并的矛盾。207 对数值均符合事前容差；保存的最大差与原报告一致。无需改动或重跑原包。

本次只执行标准库读取、JSON 解析、SHA、数组位置/相等关系、已有数的加减求和与误差核对；未导入 Torch/候选模块，未调用 Lab CLI/help/verify/run，未新算矩阵乘法、GELU、softmax、erf/exp/sqrt、反向、随机数、优化器或通信。根任务报告异地 cwd 唯一只读 verify 成功，该事实归属根任务，本次没有再次验证器运行。

## 1. 四份文件与11项来源

| 结果文件 | 字节 | SHA256 |
|---|---:|---|
| `input.json` | 5832 | `3ff7b4feed10a82b4ed22ed110b0ce9b1939688868fa3a88cef1ae09e6cf8f01` |
| `manifest.json` | 2357 | `2448cb4c485dfbfb5070dbf00d8613dacdc1bea294d3b1c8d2b0003a47f3f4c3` |
| `report.json` | 186743 | `02279ca7891051587353d8d7ebb401f49486477239c53add71c10a55e9e65455` |
| `progress.json` | 186743 | `02279ca7891051587353d8d7ebb401f49486477239c53add71c10a55e9e65455` |

实际读取全部四文件字节：report/progress 逐字节相同；input 与冻结 design.json 原字节相同。manifest 的三份产物 identity 与实际字节一致，report.input_identity 一致，没有 failure.json。manifest/report complete 为 true，最终 stage 为 complete。

采用独立固定的11路径读取来源，没有使用报告路径选择要执行的代码。源码、配置、三份冻结合同均与 report/manifest 的 bytes/SHA 相同；report.fixture、input.json 和 config.fixture 逐字段相等。README 不属于严格生成身份，后续如实补结果说明不影响本包。

| 生成文件（Lab文件省略 `labs/74-tensor-context-parallel/`） | 字节 | SHA256 |
|---|---:|---|
| `run_lab.py` | 8691 | `110e5a58652c96d900c1ed8ee0f12e16c59d187dc527b5442de161e003a8f956` |
| `protocol.py` | 6064 | `db796d78f71ee20ef5ca3ff2f27ff1b74a28894ab14e1757d375962155d345ee` |
| `scalar_ops.py` | 2620 | `cb289705d5c1850898509c07f113f4ff035807d6db47f6f01b11a79d0fe4accf` |
| `mlp.py` | 6699 | `bf010728cb6cc91c384a23fe70d02004903c7a8ffa26ed6d45a13f25eeec4361` |
| `context_attention.py` | 5711 | `9c9074625e8dffa43dbbf416b33857600d84a9383a7d16dd35b2bcbeea7502f7` |
| `references.py` | 2844 | `ecae57875ec922da2977e6ad71d5ef1338ba5818b414532872070044c4e3be3e` |
| `checks.py` | 12518 | `cff395bbcc11eb8d9548862bec37f38e0403523291ef65fecf92390c005395cd` |
| `config.json` | 6451 | `7e58d610984856941d6764ff03a6ac9b101ee5bbe8a8b6e22960035598664847` |
| `research/reading/training-systems-tensor-parallel-design.md` | 8505 | `ff8aeea1e9f7525a51e767741663c34e9a1cc7948488f4054c5dfd35a24a9893` |
| `research/reading/training-systems-tensor-parallel-design.json` | 5832 | `3ff7b4feed10a82b4ed22ed110b0ce9b1939688868fa3a88cef1ae09e6cf8f01` |
| `research/reading/training-systems-tensor-parallel-notes.md` | 15351 | `e6af9b330397a0df6d1a2889aa61738c8bdfd7440e7a3fc0e2e9d0b286bf953c` |

报告保留 Python 3.12.10、Torch 2.8.0+cpu、单线程/CPU/float64 的实际运行条件。这里只登记实验维护身份，不据此提供用户硬件性能结论。

## 2. 207 对比较：不只检查 passed

从五条路径已有 forward/backward 数组读取各坐标，将每个比较记录回接到实际候选和参照值。比较键 `(field, coordinate)` 与全部目标数组的叶坐标完全相同，共207个，无漏项或重复。独立核每对 `abs(candidate-reference)` 与保存 absolute_error 一致，allowed_error 等于固定的 `1e-12 + 1e-10*abs(reference)`，逐项均在阈值内。

| 候选对参照 | 比较数 | 独立核得最大差 |
|---|---:|---:|
| MLP TP 对 dense | 71 | `2.220446049250313e-16` |
| MLP TP+SP 对 dense | 71 | `2.220446049250313e-16` |
| attention CP 对 dense | 65 | `5.551115123125783e-17` |
| 合计 | 207 | `2.220446049250313e-16` |

每个MLP候选含U16、H16、Z8、L1以及30个X/A/a/B/c导数；CP含raw_scores16、P16、O8、L1以及24个Q/K/V导数。这里比较的是原来两种独立实现留下的数组，没有重新算参照或解析反向。

递归读取report内1909个浮点出现位置，均finite；这些出现位置包括日志与副本中的重复数，不能叫1909个参数或独立数值对。所有76个 `complete`/`*_complete` 标志为true；五条路径的status及F/B phase_status均complete。标志检查与下面的实际数组关系核对同时进行，不单凭complete宣布正确。

目标保存值如下，用来定位原记录；未重新执行构成它们的矩阵运算：

| 路径 | 保存的 L |
|---|---:|
| mlp_dense | `0.5132453269009875` |
| mlp_tp | `0.5132453269009873` |
| mlp_tp_sp | `0.5132453269009873` |
| attention_dense | `-0.07382064624415918` |
| attention_cp | `-0.07382064624415917` |

这些是预定线性探针目标值，不是语言模型训练loss、任务准确率或性能成绩。float64结果在既定容差内吻合，也不是不同路径逐位相同的承诺。

## 3. MLP 前驱关系、全局分母和SP归属

对TP、TP+SP两条候选，完整读取两位owner的输入切片、U/H、局部Z和全部局部梯度，以及合并后的完整数组。核实以下已有关系：

- owner0/1分别管理中间特征 `[0,1]`/`[2,3]`，A列、a项、B行与冻结完整参数对应；c副本值一致。X_used与原X相同。
- 每个owner的U等于其已存XA加本地a；owner的U/H沿正确特征坐标填入完整U/H。没有重算XA或GELU。
- 各位置的partial_sum等于两份已存Z_partial之和；Z等于partial_sum再加一次冻结c。
- owner的dA/da/dB位于合并梯度中的正确全局列/项/行；完整dX等于两份已存dX_partial的同坐标和。没有重新求这些局部梯度。
- dZ_used全部等于冻结 upstream_numerator/4，与源码只有一个全局分母的合同一致，没有额外除输出宽度或rank数。

普通TP的输入、输出、输入梯度复制记录都与其逻辑完整对象相同；logical_loss_copies_counted为1，两份c_partials是同一逻辑dc的副本，没有在最终dc中重复相加。

SP的input_ag与upstream_ag来源顺序均为 `(0,0),(0,1),(1,2),(1,3)`。token_input_shards、output_shards、输入梯度分片分别回指原X、完整Z、完整dX的 `[0,1]`/`[2,3]` 行；RS保存的partial行也对应完整partial_sum。全局L等于两个**已保存**local_loss之和，本次没有重新执行输出与upstream的乘法求值来生成一个新目标。

SP的dc分别由已存dZ的本地行求和，与冻结纸面关系相同：

```text
owner 0: [ 0.3125, 0.125  ]
owner 1: [-0.125,  0.0625 ]
SUM:     [ 0.1875, 0.1875 ]
```

同步后的两个dc副本与SUM相同。这些数据支持“SP不同token贡献相加”，没有把相同复制目标相加或把不同贡献平均。

JSON保存的是值，不能用解析后的列表对象重新证明运行时 `is not`。c物理副本确为不同对象的证据仍是已审源码中的独立list构造与原运行相应结构检查passed；本次没有伪称重建并运行这一对象身份测试。

## 4. CP的mask、已有概率与dKV归还

KV gather的来源顺序与全局位置分别为 `(0,0),(0,1),(1,2),(1,3)`，其K/V值等于冻结输入。两位query owner的Q是 `[0,1]`/`[2,3]` 行，K_all/V_all保留完整正确输入。

保存的mask与dense参照相同，明确为：

```text
T F F F
T T F F
T T T F
T T T T
```

10个合法位置，四行均非空。每个owner的有限raw_scores、mask、P、O均回指完整数组中的正确query行；没有把局部下标冒作全局位置。保存的row_max等于对应合法raw score的最大值，normalizer等于已有exp_shifted的行和；这里**只读先前求出的exp值，没有再执行exp或softmax**。

P逐项非负，四行和的本次保存值核对残差为0；非法位置的P、exp_shifted和已有E均为0。没有因序列长度4的成功推广到空行、PAD、多文档或其他mask。

全部保存dO等于冻结upstream_numerator/4。每位owner的dO/dQ按其query行回指完整对象；dK/dV各有两份全局 `[4,2]` partial，完整梯度逐位置等于两份partial之和。kv_gradient_shards再按原K/V owner位置返回相同行，没有拼错query轴，也没有额外平均。

远端诊断与已存P一致：

| query（owner1） | owner0的合法key | 保存概率质量 |
|---:|---|---:|
| 2 | `[0,1]` | `0.8022241853595719` |
| 3 | `[0,1]` | `0.5260778685345443` |

两个数均由原P对应列相加得到，为正。这支持本例原函数确实使用远端K/V；没有另外运行“各段独立attention”作为新对照，也没有据此声称实现了ring、测了显存或通信。

## 5. 原运行次数与611个检查细项

五条路径各保存F/B attempted=completed=1，原运行共5F5B。autograd attempted=completed=2；候选标准库显式sqrt/erf/exp分别为5/32/42次。optimizer、随机数、差分、分布式worker、真实collective和计时均为0。以上是原报告成本，本次审读未增加任何这些调用。

逐组检查状态与details如下：

| 组 | details数量 | 保存状态 |
|---|---:|---|
| input_contract | 24 | passed |
| mlp_equivalence | 303 | passed |
| mlp_ownership | 78 | passed |
| attention_equivalence | 138 | passed |
| context_ownership | 49 | passed |
| call_budget | 16 | passed |
| storage_identity | 3 | passed |
| 合计 | **611** | 全部details为passed |

按原报告数量求和为611；根任务消息中最初的711已更正，不是原结果文件变化。207个数值对是独立的comparison表，不与611个details相加成另一个“实验总次数”。本次除读取通过状态，也已对207对值及上述归属/求和关系作了独立核对。

## 真实范围与交接

本次完整解析四份产物与全部数组，有限性遍历覆盖全部浮点出现位置；独立数值工作仅为对既有数组取坐标、差值/容差、来源映射、部分贡献求和、全局分母及mask/概率记录关系检查。**没有重建矩阵乘法、GELU/softmax函数或解析反向来重复原实验。** 因而不能把本记录说成第二次独立autograd实现或新全量数值复现。

七源的数学路径与独立参照结构沿用本人此前完整静态审查；本轮核其字节身份，不冒称再次通读上游研究。没有故障注入、真实多卡、Megatron/TE兼容、任意shape、RNG或性能验收；成功包也不证明任意磁盘失败都可恢复。

唯一新增的是本记录。原四产物、源码/合同、静态审查及冻结设计均未修改。可按“首次固定运行完成、独立结果审读无阻塞”的真实状态备份，无需再运行Lab或verify。
