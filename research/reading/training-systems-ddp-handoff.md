# 1210 DDP研究与有限实验设计交接

2026-09-20，限定研究已完成并停写；**不是章节验收或实验通过**。仅写 `.references/training-systems-ddp/` 与 `research/reading/training-systems-ddp-*` 本轮资料，没有改docs/labs/Git，没有创建Lab或启动训练。最终身份以同前缀 `freeze.json` 为准，freeze不自包含自己的SHA。

## 完成了什么

- 继承collectives notes/design/root-intake全文，去重既有Datawhale/CS336 DDP与assignment2实际阅读台账。没有把继承记录冒称本轮重读上游。
- 新全文阅读固定 [2020 DDP论文](https://arxiv.org/pdf/2006.15704v1)14页：全文文字、14张整页PNG、图1–12、表1、算法1及两个代码例；末页是参考文献，无附录。论文基于PyTorch1.5，未复跑其中CPU/GPU测量。
- 固定PyTorch2.8提交 `ba56102387ef21a3b04b357e5b183d48f0afefc7`，八个文档/源码文件中3个全文、5个仅限定选段。逐文件行号见reading及acquisition.json；未读完整distributed库。DDP设计文档内部的1.4历史声明、v1.7链接没有被网页2.8版本掩盖。
- 完成notes的初值/全局有效目标分母/no_sync/bucket/sampler/检查点教学结论，以及CPU两例和条件式GPU等价扩展的完整预设计。GPU性能仅指出今后真实研究的必要合同，没有新增性能实验。

## 交给正文作者的关键条件

1. 构造时同步参数、日常平均梯度、buffer广播是不同操作。DDP不能自动统一优化器历史、不同学习率或不一致step决策。
2. 默认DDP平均rank梯度；全局token均值应使每rank反向 `P/N * 本地损失总和`。N覆盖整个更新窗口；局部均值权重为 `P*n_r/N`，空rank不能对0求局部均值。
3. 有效目标为0的rank仍走连接全部模型参数的零损失和匹配通信；全组N=0则共同跳过。数据耗尽/join是另一协议，且不会自动替应用的计数all-reduce补调用。
4. no_sync的forward和backward都在scope；最后同步前不step、不清积累，不能无条件额外除微批数。它不禁止构造、buffer或应用自写通信。
5. 2.8普通路径首轮可先按很大上限成桶，之后重建；54参数/一次更新不证明bucket重叠或25MiB性能最优。论文2020“未来重建桶”不能写成2.8仍未实现。
6. DistributedSampler补齐复制的是有效样本，非自动无效PAD；它的drop_last与DataLoader批级drop_last不同。set_epoch先于新iterator；sampler epoch不代替已消费游标、RNG与预取状态。
7. 检查点限定完整同步更新边界。只存rank0权重不一般足以恢复优化器/各rank数据状态；本设计不追加半窗口恢复实验。

## 计划实验及实际执行严格分开

设计为54标量bigram小语言模型，固定字面初值，CPU float64/Gloo。两rank、每rank两个微批、首微批no_sync；两例分别有 `[5,1]` 与 `[5,0]` 个有效目标，每例从相同初值独立开始。rank1仅在DDP构造前加固定偏移，使用已有构造同步直接核同初值；不新增错误更新臂。每例对照独立全批loss/梯度/SGD更新，比较全部54个梯度与54个更新值，双方rank都核。

计划总量：候选8F/8B/4step，参照2F/2B/2step，合计 **10F、10B、6step、22有效目标呈现、48个物理CE位置**。逻辑上是两个独立更新案例，不是6步顺序训练。无热身、计时、Profiler、差分、抽样、故障矩阵或恢复训练；保存复核只读JSON/SHA，不以另cwd为由重跑机制。GPU等价扩展若未来实施，是另一次同预算运行，不能算进本轮结果或被称为性能测量。

本轮实际：**0 Torch导入、0模型调用、0分布式worker、0通信、0GPU、0benchmark**。执行过的仅为文件检索/读取、官方网页入口核查、9份上游下载、PDF文字提取/14页渲染/图读、写作，以及标准库JSON/身份检查。没有模型loss、梯度、更新误差或耗时结果可填。

## 已做的有限静态核对

- 九份缓存源的字节/SHA与获取记录逐项一致；所有源码读取行号落在对应文件内。
- 对design.json做11项只读数据关系核对：参数54/offset、四行rank/微批配置、合法ID与形状、两例mask和目标计数、总调用预算、目标呈现/CE位置预算、实际执行全0声明；全部通过。只计算设计元数据，不调用机制或生成数值报告。
- 纸面核算notes的1/3目标梯度反例与5条数据/两rank的sampler索引。正文作者仍应保持这些是解析示例，不把它们写成模型输出。

## 文件与边界

| 文件 | 用途 |
| --- | --- |
| `training-systems-ddp-acquisition.md/json` | 官方URL、固定版本、获取身份与阅读状态；保留最初尚未阅读的历史时点 |
| `training-systems-ddp-reading.md` | 14页逐页观察、全部源码实际行号、继承范围与未读范围 |
| `training-systems-ddp-notes.md` | 可供1210采用的概念/公式/源码条件 |
| `training-systems-ddp-design.md/json` | 两例固定输入、数值/存储合同、实际0调用及条件式GPU扩展 |
| `training-systems-ddp-handoff.md` | 本交接；freeze记录其身份 |
| `training-systems-ddp-freeze.json` | 七份本轮研究产物、九份一手来源、二十八份PDF派生阅读文件、七份继承台账依赖身份 |

上游快照与PDF派生文件只留.references，不提交；研究记录由root按项目约定备份。本轮未验证Gloo在当前机器可用性，也未验证真正进程启动/错误保存/数值等价；这些是下一步静态实现审查与唯一首次执行应落实的工作。没有FSDP/TP/PP/EP、整库审计或完整分布式训练恢复承诺。研究至此封版，等待root接收与后续明确分配。
