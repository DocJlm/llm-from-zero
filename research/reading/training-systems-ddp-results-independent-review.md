# Lab72 Linux 成功包独立只读审查

2026-09-21。结论：**固定两例的保存结果、来源、完整坐标对照与生命周期记录一致，本次只读审查无阻塞。** 这支持该次 Linux CPU/Gloo、54 参数模型和固定两例的 DDP/全批等价结论，不是重新运行实验，也不是 GPU 或扩展性证明。

本轮只写本文件。没有执行作者 CLI/verify、Torch、模型、CE、反向、优化器、worker 或通信；没有更改成功包、首个 Windows 失败包、源码或合同。实际执行仅为标准库文件/JSON/SHA、递归有限值和现存数组关系核对。

## 实际读取和来源

完整读取 `labs/72-data-parallel-training/results/reference-linux-v1/` 的 13 份文件字节。全文查看 run、sources、artifacts 和三个角色 progress 的状态、计数、事件、环境；六份案例的所有数字经结构读取、递归有限性检查及下述逐坐标比较，不仅看汇总最大误差。另全文读 `training-systems-ddp-linux-execution-addendum.md`，复用本人此前对固定源码的全文静态审读以及首个失败包审查。本轮没有重读该补充所引全部 Gloo 源码，根任务的工厂定位不冒作本人的新全文阅读。

成功清单绑定的 12 份生成文件逐个核字节/SHA；目录仅这 12 份加 artifacts 本身，共 13 份。来源三文件加五合同共八项也与当时当前文件身份完全匹配。成功包与失败包的 config、sources **逐字节相同**；三个生成源未变，变化是补充记录中的执行环境，Linux 同环境重建了参照，没有将旧 Windows 参照冒充本次全批对照。

固定驱动仍为 35803 字节、SHA `26e852cdec28a8ed4124e79f58cbfac1c4a1697783eecf22e3982aab564ee582`；模型 2323 字节、SHA `778a65289a3d26b29959e3d76a7dc3d6636f1417a85d7268a4267af4b3544950`。五份原合同的身份见本包 sources 与此前独立代码审查，不回改为后生成的补采说明。

| 保存文件 | 字节 | SHA-256 |
|---|---:|---|
| `artifacts.json` | 2247 | `ab1e3d3cf90932c2c37baa9d0c493793ab442609a3b06e5ceb3094a230d79ad6` |
| `config.json` | 6223 | `7ce8d2c30cfb88057372c847b7efc1e38bc75296314d6fdb72daec99c68a8c06` |
| `sources.json` | 1599 | `d79b70d8ea995680d041fac7249312d4abdb79f7beaa92e490771c7fea087432` |
| `run.json` | 4177 | `61be798ec6d546baf714221c0e9cf785876e95f859663eea4b44e330ac62cb73` |
| `reference-progress.json` | 24331 | `9fa59f3169049629a37140a474825f4e0af553471a27ef1f8ace90636eb1f227` |
| `reference-A_unequal_targets.json` | 9279 | `b86249b8a5cb78845c40997ee59f17b6ff8842f5ec9050f9fb5cce4aaf3dea29` |
| `reference-B_empty_rank.json` | 9255 | `c2ea32530cdeda54270412d5e390244c9c748be03cf981090cb15535daff4e0d` |
| `rank-0-progress.json` | 36726 | `70eae3efc37e99e7985a5135ab1f8dc1d9a8ebdda6e310e1a4e71902ca857343` |
| `rank-0-A_unequal_targets.json` | 14107 | `95b57405ede828e45590fab5d1de4d33d1a68530637b7d5e8a114bc77dd78805` |
| `rank-0-B_empty_rank.json` | 14088 | `d68c2581f2281b62837776dcd16dccad48534dc7a08d67b96f69bdcc00a24757` |
| `rank-1-progress.json` | 35159 | `6b5d0a6266fadef3b1f037ba0e88e3ed812ee982c885e1da8cba47723447d9e2` |
| `rank-1-A_unequal_targets.json` | 13342 | `e9f16a9fa5dc8836025d3c0fc7ba0714ae9295550187549eda9512f151b77188` |
| `rank-1-B_empty_rank.json` | 13288 | `c23e44f0b3b43b04d603725fb084a08373e43ccdfede70df7aa5370754f4f392` |

## 初值、CE 与全坐标对照

六份完成案例都与各自 progress 中案例逐字段相等。初值、每微批梯度、最终梯度和更新张量全部读取检查，参数名为 embedding.weight/head.weight/head.bias，形状 `[6,4]`、`[6,4]`、`[6]`，每份 54 标量，标签 CPU/float64，数字有限。

每例参照与 rank 0 的构造前初值符合 `(j%7-3)/16`，rank 1 构造前每坐标额外 `1/8`；两 rank 构造后的初值均精确等于原始字面值。构造前后的 RNG 摘要各自相同。这里核的是已保存同步前后值，不是本次又执行一次广播。

每例窗口只记录一次 zero_grad。参照四行 mask 独立计数，A/B 的 N 为 6/5；候选局部计数分别为 `[5,1]` 和 `[5,0]`，保存的全局 N 一致。两微批 no_sync 标记分别为 true/false，与已静态读过的前后向作用域相符；JSON 标记本身不被单独拿来证明控制流。

保存 logits、CE 的形状分别为 `[B,3,6]` 和 `[B,3]`。本次没有重求 CE，只从已存 CE 与固定 mask 求和，核对每条 loss_sum 及反向标量：参照为 `sum/N`，候选为 `2*sum/N`，没有额外除以两微批。另将候选相应行的已存 CE 与同环境参照已存 CE 按容差比较，结果相符。

| 案例/角色 | 微批反向标量（保存值） |
|---|---|
| A/reference | `1.775188104900523` |
| A/rank 0 | `1.795679097724289`，`1.171797620991356` |
| A/rank 1 | `0.0`，`0.5828994910854011` |
| B/reference | `1.7804860312293869` |
| B/rank 0 | `2.154814917269147`，`1.4061571451896273` |
| B/rank 1 | `0.0`，`0.0` |

rank 1 的第一微批在两例中都是空微批，所存未同步梯度全零。第二微批之后的最终梯度包含非零坐标；尤其 B 的空 rank 两次局部损失皆为零，仍保存与 rank 0 相同的全局梯度。它没有被当作全组 N=0 跳过。

两个案例 × 两 rank × 梯度/更新两个字段 × 54 坐标，共 432 组候选/参照标量比较，全部满足冻结容差 `abs(a-b) <= 1e-12 + 1e-10*abs(reference)`。本次直接从这些数组重新计算最大绝对差，恰与保存汇总一致，而非仅复述布尔通过标记：

| 案例 | 每个 rank 的梯度最大差 | 每个 rank 的更新最大差 |
|---|---:|---:|
| A | `2.0816681711721685e-17` | `8.809142651444724e-20` |
| B | `6.938893903907228e-18` | `8.131516293641283e-20` |

同例两 rank 的最终梯度和更新 JSON 值还逐字段完全相等。每份最终梯度与最后微批的同步梯度快照一致；六份案例的 54 坐标均满足已存 `updated ≈ initial - 0.1*gradient` 关系。SGD 状态为空，参数组映射和 lr/momentum/weight_decay 与配置一致。每个检查点只表达本例完成一次同步更新后的状态；resume_executed=false，没有因此宣布分布式续训验证通过。

上述属于现存数值关系的独立核对，不是第二份梯度算法实现或重新运行 autograd。三参数模型和 CE 实现仍是本实验共用的被比较对象。

## 本次成本与两次累计

三个角色的 attempted 与 completed 相等，全部边界事件为 returned；按角色核计数并与 run.validation.actual_completed 相等：

| 范围 | F | B | step | 有效目标呈现 | 物理 CE 位置 |
|---|---:|---:|---:|---:|---:|
| Linux 两份全批参照 | 2 | 2 | 2 | 11 | 24 |
| Linux rank 0 的两例 | 4 | 4 | 2 | 10 | 12 |
| Linux rank 1 的两例 | 4 | 4 | 2 | 1 | 12 |
| Linux 成功运行合计 | 10 | 10 | 6 | 22 | 48 |
| 原 Windows 失败包中已完成参照 | 2 | 2 | 2 | 11 | 24 |
| 两次尝试累计 | **12** | **12** | **8** | **33** | **72** |

累计数从本包与原包 progress 的 completed 字段相加核得，未删除失败成本。原 Windows 的两 worker 尚未发生候选模型/F/B/step，因此不增加这些列；组初始化另有两次失败尝试。Linux 本次组初始化两个 rank 各尝试一次、完成一次；两次尝试合计四个 rank 侧初始化尝试、两个完成，不能混成一次顺利启动。

Linux 还完成六次模型构造、四次 DDP 构造 rank 调用、四次显式分母 all-reduce rank 调用。分母调用对应两次组操作，不代表全部 Reducer/初始化通信包数。没有热身、计时、差分或恢复后的模型调用；6step 属于不同副本/参照，非一份模型连续六步。33 个目标也是包含两轮参照重复呈现的累计计数，不是 33 个不同训练样本。

## 环境、退出和清理

三角色环境字段完全相同：Python `3.12.3 (main, Jun 19 2026, 12:46:00) [GCC 13.3.0]`、Torch `2.8.0+cpu`、CUDA=null、Linux WSL2 系统，intra-op/inter-op 各 1、Gloo 编译可用。这次又有实际 group_init 完成与候选数值，因此不止于构建可用标志。这里的环境身份只用于维护与复现，不能推成任意 Linux/Windows 或其他构建也通过。

父 run 与三个 progress 均 complete、failure=null；父保存两个 worker 启动并完成、exitcode 均 0、alive 均 false。两个 worker 的 group_cleanup 均 complete；父临时目录/store 清理 complete，清理身份与 rendezvous 对应。没有 timeout，cleanup_actions 为空，因此本次仍未测试超时 terminate/kill 分支。

FileStore 为 `/tmp/llm-ddp72-h_f_3bqx/store`，URI 与两个 worker 保存值一致，创建前不存在、未使用 TCPStore。审查在 Windows 进程中读取 Linux 保存路径，特意按 `PurePosixPath` 核路径/URI 文字关系，没有把 Windows 的 `/tmp` 存在性当成 Linux 文件系统清理实测。Linux 路径实际清理由记录支持；本次没有再启动 WSL 命令。

根任务交接已完成一次 Linux `/tmp` cwd 的只读 verify，0 新模型/通信；本次未执行第二次 verify，也未将 Windows 审查解释为作者跨操作系统路径 CLI 通过。根交接还说明有未安装 NumPy 的警告；保存源码采用 Tensor.tolist 与 JSON，不走 NumPy 转换，本次未重读安装日志，不把该提示扩大成数值失败或依赖完整性证明。

## 可以采用与仍然未测的结论

可以采用：这一次固定 CPU/Gloo 实验在 Linux 完成两 rank 参与，构造初值同步、P/N 归约、第一微批 no_sync 和空 rank 在该模型/目标下得到与同环境全批参照容差一致的完整梯度及一次更新。原 Windows 失败必须作为独立失败记录保留，不能被后来的成功覆盖。

没有测：任意动态图/unused 参数、全组 N=0 实跑、异步/重叠性能、GPU/NCCL、吞吐、延迟、网络包数、跨环境 bitwise 重放、半窗口恢复或训练质量。现存数组核对也不证明此前未返回函数的中间状态可恢复。本次无必改项，所有来源与两结果包保持原字节；接下来继续此前暂停的 1212 原文研究。
