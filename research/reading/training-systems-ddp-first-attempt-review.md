# Lab72 首次固定执行失败包独立只读审查

2026-09-20。结论：**首次固定执行失败，失败包与已完成成本记录一致；没有 DDP 数值等价通过结果。** 两份单进程全批参照已经完成，两个 worker 都在进程组初始化时失败，尚未创建候选模型或 DDP 包装。

本次只写本文件。没有改源码或失败包，没有运行作者 CLI/verify，没有导入 Torch、worker 或作者机制，没有前向、反向、优化器、通信、故障注入，也没有重新计算 CE。只执行标准库 JSON/SHA、有限值与保存数组关系核对。

## 实际读取范围和固定身份

完整读取 `results/reference-v1/` 八份文件的字节。全文查看父 run、sources、两个 worker progress 的字段及 traceback；reference-progress 与两份完成参照逐结构读取，对全部保存浮点递归检查有限性、对全部参数数组检查形状/坐标关系。源码沿用前一轮已全文读过的 678 行修后驱动与 54 行模型，本轮核其身份，没有重新导入或执行。根任务通知该源已私有备份到 `9b08520`；本轮不运行 Git，以文件 SHA 为核查依据。

目录实际只有以下八文件，没有 `artifacts.json`，也没有候选 rank 完成例文件。这符合失败路径不生成成功包清单的控制流，不应为凑齐成功包而补造文件。

| 文件，均在 `labs/72-data-parallel-training/results/reference-v1/` | 字节 | SHA-256 |
|---|---:|---|
| `config.json` | 6223 | `7ce8d2c30cfb88057372c847b7efc1e38bc75296314d6fdb72daec99c68a8c06` |
| `sources.json` | 1599 | `d79b70d8ea995680d041fac7249312d4abdb79f7beaa92e490771c7fea087432` |
| `run.json` | 3078 | `b347fd26145bfacf69b54e726b8163024cd544c308a4bea5ab8e8155875e1f63` |
| `reference-progress.json` | 24373 | `7a8bbcc9918f5f7c41df6a60591b21c8db9bf7df24182bb3ff906d73cdb84bcc` |
| `reference-A_unequal_targets.json` | 9279 | `4893250478518843bf1600c970dd838de55b1d6133c5fe83722508a02ca819cc` |
| `reference-B_empty_rank.json` | 9255 | `f31a102f5ac6c517fe6b40749464960f03b401f403e56d0b1e434e1f6dba7453` |
| `rank-0-progress.json` | 3270 | `47da23d052acdf1df05659fb0a46c36a66c4bac277ca4ed1abcab737886860d4` |
| `rank-1-progress.json` | 3270 | `e3411dd4edd2bbe5b8830361322eb816e86eeaa4af7d92402b0d1f184b3804fb` |

保存配置与当时当前实验配置逐字节相同；run 中 config/source SHA 与这两份保存文件一致。sources 中三份生成文件和五份研究合同共八项的字节/SHA 均实核通过。执行使用的驱动为修后 `26e852cdec28a8ed4124e79f58cbfac1c4a1697783eecf22e3982aab564ee582`（35803 字节），模型为 `778a65289a3d26b29959e3d76a7dc3d6636f1417a85d7268a4267af4b3544950`（2323 字节），不是作者交接中的修前驱动。五份合同仍为前次独立代码审查所列原身份。后续即便修源，也须保留本包的这些真实身份。

## 实际完成的成本

以下值来自保存的 attempted/completed 与事件记录，不是将成功预算复制成实际成绩：

| 范围 | 模型构造 | F | B | SGD step | 有效目标呈现 | 物理 CE 位置 |
|---|---:|---:|---:|---:|---:|---:|
| 两份全批参照，均已完成 | 2 | 2 | 2 | 2 | 11 | 24 |
| rank 0 候选，尝试/完成均为 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| rank 1 候选，尝试/完成均为 0 | 0 | 0 | 0 | 0 | 0 | 0 |

reference-progress 的八个模型构造/F/B/step 事件均为 `returned`，两个案例状态均 complete，参照整体 complete、failure=null。参照没有执行 DDP 构造、分母 all-reduce 或进程组初始化。

两个 worker 的 group_init 各为 `attempted=1, completed=0`；其余计数全部为零，`cases={}`，唯一事件是尚未返回的 `init_process_group`。故本次消耗是已完成的 2F/2B/2step，加两次失败的组初始化尝试与两个进程启动；不能说整次实验没有消耗，也不能说完成了计划的 10F/10B/6step/22 目标。

这里的 11 目标是参照两例的 6+5 次呈现，24 是两份全批各 12 个物理 CE 位置。两参照各从固定初值独立更新一次，不是一份模型连续训练两步。未来若重算参照，必须把重复成本另计；本审查没有授权或执行补跑。

## 已完成参照的保存值核对

两份完成例分别与 reference-progress 中对应案例逐字段相等。每例初值、梯度和更新数组均含三个参数、54 个标量，形状为 `[6,4]`、`[6,4]`、`[6]`，保存标签为 CPU/float64；全部保存浮点有限。初值逐坐标符合冻结字面值，记录的模型构造前后 RNG SHA 相同，每例只记录一次 zero_grad。

每例只有一份全批 `[4,3]` 记录，行顺序、mask、logits `[4,3,6]` 和 CE `[4,3]` 的保存形状正确；y 已由固定配置指定，不重新 shift。记录的 loss 仍连图，未使用 no_sync。

| 参照 | 保存的 mask 后损失和 | 保存的反向标量 | N |
|---|---:|---:|---:|
| A | 10.651128629403138 | 1.775188104900523 | 6 |
| B | 8.902430156146934 | 1.7804860312293869 | 5 |

本次仅用已存 CE 与 mask 加权，核其与保存 loss_sum、loss_sum/N 的一致性；没有从 logits 求 exp/log/softmax，没有重新求 CE。这些数是参照保存值，不能当候选通信或训练质量成绩。

用保存的初值、梯度和更新坐标核 `updated = initial - 0.1 * gradient`，两例最大保存关系残差均为 0；这只支持这些保存数组的 SGD 关系，不是独立重做 autograd。两例优化器状态均为空，参数组和 lr/momentum/weight_decay 正确，检查点明确各完成一次更新、消费四行、参照 world_size=1、未恢复执行。没有以这些检查替代尚缺的两 rank 梯度/更新对照。

## 两个 worker 的失败证据

两份 progress 都保存：

```text
status: failed
current: init_process_group
failure.type: RuntimeError
failure.message: makeDeviceForHostname(): unsupported gloo device
group_cleanup: not_initialized
```

traceback 均从 driver 的 `worker → boundary → torch.distributed.init_process_group`，进入固定环境的 `distributed_c10d.py::_new_process_group_helper`，在构造 `ProcessGroupGloo` 时抛错。两份记录都尚未进入案例循环，因此候选参数初始化、rank 1 偏移、DDP 初值同步、窗口目标数 SUM、no_sync、空 rank 梯度参与均没有被本次实测。

三角色保存的运行环境字段一致：Python 3.12.10、Torch `2.8.0+cpu`、CUDA=null、Gloo 编译可用、intra-op/inter-op 各 1，OS 为记录中的 Windows 环境。这是维护记录中的实际环境，不写入读者正文作为用户设备配置。`gloo_compiled=true` 与实际组初始化失败可以同时成立；编译可用标志并不证明运行设备工厂选择或连接可用。

失败文字定位到 Gloo 设备构造，不能仅凭它断定数值算法错误、数据问题、FileStore 本身不可用、端口冲突或所有 Windows/Gloo 环境均不可用。也不能由应用层 collective 计数为零推断初始化内部绝无文件或网络活动；本包没有底层流量记录。固定源码/环境选择的根因排查由根任务另行记录，本轮不扩大诊断或执行环境试探。

## 父进程状态、退出和清理

run 保存两次启动尝试、两次启动完成，worker rank 列表为 `[0,1]`；两个 exitcode 均为 1，alive 均为 false。父 run 状态为 failed，阶段 wait_workers，保存 `ValueError: one or more workers failed`；validation=null，没有把单进程参照 complete 误当整组通过。本次没有读取独立 shell 运行日志，父 CLI 的具体退出码不作为本次独立核验字段。

`timed_out=false`，`cleanup_actions=[]`。因此这次记录的是 worker 自行错误退出后的回收，不是 120 秒超时、terminate 或 kill 路径成功的测试。共同截止字段仍保存为参照完成后启动、两 worker 共享 120 秒、两阶段清理各 5 秒；本次没有利用日志制造精确耗时或性能结论。

两 worker 的 FileStore URI 与父 run 一致；父记录 store 创建前不存在，未使用 TCPStore。temporary_cleanup 标 complete，目录/store 身份与 rendezvous 相同。本次另作只读路径存在性查询，两者在审查时均不存在，与清理记录一致，没有重新创建或删除任何文件。

两个 worker 的 `group_cleanup=not_initialized` 与初始化未返回相符，不等于成功初始化后又成功销毁了 Gloo 组。父临时目录清理完成不证明未来故障、活跃 worker 或超时分支均已验收。

## 后续使用边界

本包可作为真实失败记录和两份完整全批参照的来源，不能标为 Lab72 成功验收。没有候选数值可比较，也没有保存核验 CLI 成功成绩；成功模式的 verify 本来要求完整包，不能为让它通过而改写首包状态或补造清单。

若根任务依据固定 Gloo 工厂源码明确了必要机械修复，应先另记原因、新源身份、选择依据和新增执行预算，再用新目录记录那一次范围。是否复用本包参照、若复用如何绑定来源及检查、若重算如何累计成本，都须事先说明；保留八文件原字节，不将失败抹成“仅探测”或假称候选已经训练过。当前没有进行这种修复或补采。

独立审查结论：失败位置、保存状态、已有参照、成本与退出清理记录相互一致，未发现需要改写首包的矛盾。尚未验证的核心问题仍是固定 DDP 候选能否初始化并与全批参照一致。
