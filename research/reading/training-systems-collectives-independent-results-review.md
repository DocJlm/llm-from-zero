# Lab71 保存结果独立只读审查

状态：完成；在本次授权范围内未发现阻塞问题。审查日：2026-09-20。

对象是 `labs/71-distributed-collectives/results/reference-v1/` 的首次正式保存包。根任务通知该批生成源已备份到 `ca8286a`，数值源码来自未改动的 `2337ad9`；本次不运行 Git，这两个提交标识是交接信息，实际核验依据是下列文件字节与 SHA-256。

## 实际阅读与执行范围

- 本次全文阅读 `mechanisms.py`、`run_lab.py`、实验 `config.json`，以及 `training-systems-collectives-execution-design.md`、原设计 JSON。原设计 Markdown 已在紧接此前的 1209 章独立审读中全文读过；本次复用该阅读，对其原字节再次核 SHA，没有重读上游论文或 PyTorch 全库。
- 读取四份保存文件的完整字节。对 `report.json` 的元信息、八项调用记录、七个阶段、72 条消息、七个环形快照、四项元数据拒绝记录与 16 项检查记录作结构读取；对本文列出的保存关系另用标准库核对。
- 实际执行的是内联标准库 `json`、`hashlib`、`pathlib`、`collections.Counter`、`fractions.Fraction` 的读取、摘要和已存值关系检查。没有导入作者机制或驱动模块，没有调用作者 `run`、`verify`、`check_saved`，没有创建消息、重放环形模拟或增加负例。
- 本次新增模拟、模型、训练、Torch 导入、真实 collective、随机抽样、GPU 和性能计时均为零。根任务此前的异地 cwd 验证成功是交接事实，本次没有复跑，不能把本记录称为又一次作者 CLI 通过。

## 保存包与来源身份

目录恰有以下四份保存文件；逐个重新读取并计算长度、SHA，与交接和保存清单吻合。

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| `artifacts.json` | 562 | `45bf2b1b8b1ad342447b06740eabc20ee9bc43b30f6e5f2ea322f23d66b8047a` |
| `config.json` | 3342 | `2f3f4677bfdedd50e00c3f1b8a2f305a310d257ea81a7a8cd2ef56feec52365b` |
| `source_manifest.json` | 1198 | `fa9b1926d6bc7cfc95a01b2e4a4c38596cd2fcc2d3e18853abcd35bb2b88981c` |
| `report.json` | 97801 | `abd87826edf4ad7d245bc00cca73852f6bcf9f7f822d66c342d59c5e8410bc17` |

`artifacts.json` 绑定其余三份文件，不自包含自己的摘要。报告中的 `source_manifest_sha256` 与保存的来源清单一致。保存配置与当前实验配置逐字节相同。来源清单绑定的六项也均逐字节长度和 SHA 核对通过：

| 来源 | 字节 | SHA-256 |
|---|---:|---|
| `labs/71-distributed-collectives/mechanisms.py` | 8532 | `8e4852e6c12a91f58d5b8349a6f3abb3305d56e5eb8941e07df26ea39c487a28` |
| `labs/71-distributed-collectives/run_lab.py` | 17647 | `e97bf9962dd1e0c171f406ef31a80475851ff4347c071b3a88c2aa42d272dace` |
| `labs/71-distributed-collectives/config.json` | 3342 | `2f3f4677bfdedd50e00c3f1b8a2f305a310d257ea81a7a8cd2ef56feec52365b` |
| `research/reading/training-systems-collectives-design.md` | 13489 | `1509fc99f2ef93e4dd7e35bd04b027f090b2480f92c6eb7619087a2341b4ba52` |
| `research/reading/training-systems-collectives-design.json` | 2537 | `d09a62033afbe13fdc796227e3634f93f718301d04ba857ebae846af233ac837` |
| `research/reading/training-systems-collectives-execution-design.md` | 1809 | `d60d1b107e172c546777b0d8069bf07886e8967c158c2fca83d8055cc5caef64` |

原设计 JSON 保留当时的 `design_only_not_implemented_not_executed` 状态，后续执行由单独执行设计和本报告记录，不应为更新现状回改冻结设计。README 不在生成身份清单中，本次也没有以其可能更新后的文字判定旧包失效。

## 预算、消息与快照

报告保存 `status=current_stage=complete`，`failure=null`。`planned` 与配置预算完全一致；`actual` 保存一次尝试、一次完成，真实通信、训练、随机与计时均为零。八项调用分别为七个机制阶段和 `metadata_prechecks`，各尝试一次、完成一次；它们属于同一次固定模拟，不是八次完整实验。

独立按报告的 `phase`、`src`、`dst` 统计如下。这里的自包是本地保留的消息记录，不是跨进程发送。

| 阶段 | 总记录 | 远程 | 自包 | 远程载荷字节 |
|---|---:|---:|---:|---:|
| broadcast | 4 | 3 | 1 | 96 |
| reduce | 3 | 3 | 0 | 96 |
| ring | 24 | 24 | 0 | 192 |
| all_gather | 16 | 12 | 4 | 384 |
| all_to_all | 16 | 12 | 4 | 96 |
| variable_all_to_all | 7 | 5 | 2 | 48 |
| subgroup | 2 | 2 | 0 | 64 |
| 合计 | 72 | 61 | 11 | 976 |

每条记录的 `remote` 都恰好等于 `src != dst`；元素个数、值列表和来源列表长度一致，载荷字节均为元素数乘 8。这里的 8 是固定 `int64` 载荷口径，Python 整数对象本身没有被测成 8 字节；976 也不是网络实测流量，不含协议、控制信息或传输重试。

环形阶段为三轮 reduce-scatter 和三轮 all-gather，共 24 条远程消息。每 rank 的已存发送载荷为 48 字节，全 rank 合计 192 字节。快照是初态一份、每轮结束一份，共七份；不是每条消息各存一份。

本次逐个核了消息内 148 个标量载荷：值均可由标注的原输入来源相加得到，来源没有重复。七快照的 112 个单元也逐个核了来源唯一、坐标一致和值的来源求和关系。对六组相邻已存快照，核对了已存消息来自上一轮对应发送单元，目标是右邻居且块号符合该阶段规则；没有修改和重新推进一个模拟状态。

归约三轮中，接收后的来源分别增至 2、3、4 个，且接收前已有来源与消息来源不重叠；聚集三轮中，目标单元等于所收到的完整块，采用复制而非再相加。每轮其他未触及单元与前一快照相同。中点所有权与 `reduce_scatter` 输出、末态与 `all_reduce` 输出均相等。

## 六原语、分母与组身份

对报告保存的输出，按输入的直接定义核对，而非调用作者机制：

- 广播四份输出都来自全局 rank 2 的 `[-1,-2,-3,-4]`；每个单元来源仍是 rank 2 对应坐标。
- reduce 只给 root 2 保存完整和 `[15,26,37,48]`，其他三个输出是 `null`。它们是报告的“无有效结果”标记，不能解释成后端把非 root 缓冲区清空。
- all-reduce 每 rank 都得到完整和，每个坐标来源恰为四个 rank；reduce-scatter rank 0–3 各持第 0–3 块，拼起来就是完整和。
- all-gather 输出按来源 rank 顺序拼接四份原始输入，没有把已求和片段冒充原输入。等长 all-to-all 输出按来源 rank 顺序得到输入矩阵对应列，逐个单元来源也正确。
- world 均值分别是 `15/4、13/2、37/4、12`。带目标计数的例子分母是 `1+2+0+1=4`，梯度和是 `2+8+0-2=8`，故全局目标均值为 `2`。错误地将各 rank 局部均值取等权平均并把空 rank 填零，得到 `(2+4+0-2)/4=1`。两值与报告的分数表示完全一致。
- 子组是全局 rank `[1,3]`，局部编号 `0→1、1→3`，除数为 2。四坐标和恰好也为 `[15,26,37,48]`，但来源只含 rank 1 与 3；这不能因为另外两份输入抵消就宣称它做了 world 归约。子组均值为 `15/2、13、37/2、24`，与报告一致。

这些检查覆盖数值和来源两个条件，避免仅凭相等的最终数字漏掉组身份错误。

## 变长交换与拒绝记录

16 对发送/接收元数据均满足 `send_rows[src][dst] == recv_rows[dst][src]`。七对非零分块各有一份消息；九对零分块没有载荷消息，但仍在配对元数据中。

逐份核对非零消息值与其发送者原输入的相应连续切片，并核对目的 rank 保存的拼接顺序是来源 rank 顺序。最终四份输出为：

```text
rank 0: [100, 300]
rank 1: [210, 310]
rank 2: [120, 121, 420]
rank 3: [230]
```

八个原始来源各出现一次，没有丢失或复制；其中六行跨 rank，两行自包。五条远程消息不是五行：`0→2` 的一包有两行，故远程载荷为 `6×8=48` 字节。

四项保存的元数据拒绝记录分别是 shape、operation、semantic label 和 split 配对不一致，均记 `rejected=true`、`new_messages=0`。本次只读其记录及相应源码路径，未注入或重新执行这些负例；它们属于模拟协议预检，不是 NCCL/Gloo 对错误输入一定能自动诊断的实测证明。

## 16 项检查与结论边界

保存的 16 项名称互异，全部 `passed=true`：`broadcast`、`reduce_root_only`、`all_reduce`、`all_gather_originals`、`reduce_scatter_ownership`、`all_to_all_equal`、`ring_contributions_and_copy`、`message_and_ring_byte_budget`、`midpoint_concatenation`、`means_and_target_denominator`、`subgroup_identity_despite_cancellation`、`variable_split_layout_and_zero_packets`，以及四项 mismatch 检查。上述独立读取对主要数值、来源、保存和预算关系作了额外核对，没有只复述这 16 个布尔值。

源码静态可见：`verify()` 读取保存值、配置和当前可信来源身份，再调用保存值检查；机制模块只在 `execute()` 分支由当前实验目录加载。单凭本次静态阅读不替代根任务已完成的 CLI 验收，也没有新增异地 cwd 成功次数。

本包能支持“固定整数模拟的通信语义、贡献与计数一致”的教学结论。它不提供多进程通信成功、Gloo/Windows 运行、NCCL 行为、网络带宽、时延、通信计算重叠、GPU 峰值、浮点归约顺序或任意规模正确性的证据。可选真实 Gloo 后续仍是设计范围。本次无必改项；保存四文件与生成源码、原设计均保持原字节。
