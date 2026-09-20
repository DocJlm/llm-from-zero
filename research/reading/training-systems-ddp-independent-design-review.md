# 1210 DDP 有限实验独立设计审查

2026-09-20。结论：**未发现需要修改模型、固定输入、数学目标或运行预算的阻塞问题，可以据此进入静态实现。** 本文末列少量必须在实现中落清的接口与进程生命周期条件，不增加实验分支、故障注入或性能研究。

本次仅新增此文件。没有创建 Lab，没有 import Torch、启动 worker/通信、执行 F/B/step/exp、运行模型或 GPU。标准库实际执行仅为只读 JSON、文件身份核对、参数形状和 mask 计数；推导与调用预算在纸面核对，没有模型数值结果。

## 实际读取及版本

五份记录全文已读。初次合并读取输出中段被截断，随后单独完整补读 design.md 和 design.json；不将截断输出当完整阅读。

| 文件（均在 `research/reading/`） | 范围 | 字节 | SHA256 |
|---|---|---:|---|
| `training-systems-ddp-notes.md` | 1–94 行全文 | 12531 | `4b142cc30a4b81326e195aa373e4e7502c62bf0e74552ae5608515efd6a97531` |
| `training-systems-ddp-design.md` | 1–103 行全文 | 13241 | `d05e81de885c8d40402a74fa0bc8deadf77351025ff4cf121d5b0d95d44a48a1` |
| `training-systems-ddp-design.json` | 1–129 行全文 | 4976 | `c7f1863fa5b26b1a8fc7e5906074f43870a8baa013c30747d1c44c424d7ba2e5` |
| `training-systems-ddp-handoff.md` | 1–47 行全文 | 5754 | `eb7bc4e9c0e212ef36a55a8b1e0fe68122fa15aa785f98b6772dbbe6af00fee2` |
| `training-systems-ddp-reading.md` | 1–67 行全文 | 10713 | `b1812a747490cd66627da7a20f608e29cb209b6844beeca05daed9a40a897aca` |

五份研究记录与下面四份 DDP 源文件的字节/SHA 均与作者 freeze 中对应九项匹配；没有重新核全 51 项冻结清单。论文 14 页的全文与图读是作者既有研究，本轮没有重新打开原论文，不增加自己的原文通读数量。

本轮定点读取下列 PyTorch 2.8 固定提交 `ba56102387ef21a3b04b357e5b183d48f0afefc7` 缓存；范围外未声称已读。前四项在 `.references/training-systems-ddp/pytorch/`，末两项继承 `.references/training-systems-collectives/pytorch/`。

| 源文件 | 本次实际行号 | 支撑判断 | 完整文件 SHA256 |
|---|---|---|---|
| `torch/nn/parallel/distributed.py` | 537–576、832–856、1421–1452、1503–1642 | CPU/default init_sync、no_sync 全 forward 范围、pre/post forward 对 Reducer 的准备；只读选段 | `1045aff705a6d95f69e912456e1440358ed2f35581e5fe33223c5bb1ae7dfa22` |
| `torch/distributed/utils.py` | 284–323 | 构造参数及可选 buffer 广播辅助完整函数 | `76294bc63531dc1bc1c6733a399a1125ffa98d4048a96b93a23b29851234ba18` |
| `torch/csrc/distributed/c10d/reducer.cpp` | 353–447、543–563 | dense grad 入桶先除默认组大小；包含相邻残段，不是整库审查 | `dddd12b3816026b4029aec172c38c6d8c7f9ccba8c8a02d376b9e64e9ec56230` |
| `torch/csrc/distributed/c10d/default_comm_hooks.cpp` | 44–61 | 默认 `_AllReduceBySumCommHook` 的 SUM 调用 | `672c76d6da61ce05d581bd457591b7de9a1b8087980af4627a4726e6c8a7d54a` |
| `distributed.md` | 53–95 | Windows prototype、非 NCCL 后端、Windows rendezvous 格式与 CPU/Gloo 建议 | `bb02a2d73440ff6e646c55f90ce19e68f7e6b88772ec1050ce6180f5d1d35f2e` |
| `distributed_c10d.py` | 1238–1245 | `is_gloo_available()` 返回编译可用标志，不是连接测试 | `e4c6153239d6ff863ebc89187c5dda41dc93fd1b728c033bd50bbb1429cd385b` |

另外仅检索 collectives notes/reading/root-intake 的相关行定位继承边界，不把该检索称为三文件全文重读。没有新的上游下载或扩展源码审计。

## 固定模型、图与预算成立

参数数为 `6×4+6×4+6=54`。显式固定初始化可避免模块默认随机初始化；rank1 构造前加 `1/8` 的差异有限且形状不变，适合借已有 DDP 构造观察同步，不需要新增错误训练臂。每例新模型/新普通 SGD，例 B 没有继承例 A 的更新，故这两例不能画成连续训练两步的曲线。

两组 mask 独立按四行分配计数，A 是 `[5,1]`，B 是 `[5,0]`，全局分别为 6、5。候选每例两 rank×两微批产生 4F/4B/2step；全批参照各 1F/1B/1step。两例合计 10F/10B/6step。有效目标呈现为候选 11 加参照 11，共 22；物理 CE 位置为候选 24 加参照 24，共 48。22 是包含对照重复呈现的计数，非 22 个不同样本。

输入 y 已经是目标，不二次 shift。全词表六类别保留，包括输出 PAD 类。mask=0 只取消该位置的损失；本例没有 `padding_idx`，不通过删除 PAD 参数行来改模型。

全零 mask 仍作用于有限逐 token CE。CE 的 logits 依赖 embedding、head.weight、head.bias 三个 Parameter，零乘法不会断开它们的 autograd 路径；这里要求完整参数张量存在零梯度，而非所有词表行都产生非零梯度。空微批仍执行 backward；整个空 rank 的最终同步也不能省略。最后同步后，空 rank 取得全局梯度，不能要求其同步后梯度仍全零。

## 分母与 no_sync

固定默认 DDP 平均路径、P=2，窗口分母 N 包含两个 rank 的两个微批。各微批反向 `P*S_rk/N`，最终同步累积得到：

\[
\frac1P\sum_r\sum_k \nabla\!\left(\frac{P}{N}S_{r,k}\right)
=\frac{\sum_{r,k}\nabla S_{r,k}}{N}.
\]

N 来自固定数据且不依赖参数，推导成立。例 A 的系数为 2/6，例 B 为 2/5；空 rank 的局部总和为零，不对其局部有效数 0 求均值。不额外除微批数，不使用各 rank 局部均值直接相加。已读 Reducer 默认先除组大小、再 SUM 的实现与这个数学平均口径一致，不要求浮点加法逐位重排相同。

no_sync 覆盖第一微批的 forward 与 backward，最后一个同步 backward 前既不清累积梯度也不 step。固定模型没有 Dropout、BatchNorm 或按微批变化的其他状态，因此全批参照与微批路径比较隔离了目标归约及通信。最后完整梯度保存后再 SGD 更新，比较两 rank 全 54 梯度及全 54 更新值，不仅比较范数或 rank0。

全组 N=0 只作静态合同，两 rank 完成相同分母归约后共同跳过，不新增第三例。例 B 的全局 N=5，应完成既定 4F/4B/2step，不能把“有空 rank”读成“整组无需更新”。

全批参照按四行直接构造总和/总有效数，不调用 rank loss 缩放助手，不依赖候选报告中的 N。共享模型是被比较对象；独立的是归约路径，不是声称底层 CE 或 autograd 也由两个独立实现提供。

## 初始化与平台边界

固定源码中的 `init_sync=True` 先核参数形状，再以 src=0 同步参数。`broadcast_buffers=False` 只排除 buffer，并不关闭构造参数广播。两 rank 同步后与 rank0 字面初值逐位比较合理；各例 SGD 状态为空，学习率等一致，避免用参数广播冒充优化器状态广播。

CPU `device_ids=None`、float64、Gloo、spawn 是与本实验目的相符的计划，但不能由静态源码推断当前系统已经可运行。2.8 文档仍将 Windows distributed 标为 prototype；Gloo 可用标志仅说明构建中有后端，不证明 rendezvous、端口、接口或双进程连接成功。现设计正确保留后续记录完整构建、环境与真实失败的义务，不以 mock/world_size=1 替代。

本次不扩 NCCL、GPU 性能、FSDP 或其他并行方向。GPU 等价扩展仍是将来的另一次有条件运行，不计入当前实际 0 次模型执行。

## 静态实现需落清的最小合同

下列是对现有约束的具体化，没有发现必须改写冻结设计的数学错误，也不要求新增实验：

1. **CE 类别轴明确。** logits 是 `[B,3,6]`，PyTorch 的交叉熵接口不能直接把最后维自动当类别轴。可用 `logits.reshape(-1,6)` 与 `y.reshape(-1)` 得到 `reduction='none'` 后恢复 `[B,3]`，再乘 mask 求和。不要切掉 PAD 类，也不要把全零 mask 分支改为独立零张量。已有数值检查中须确认各参数 grad 非 None、形状正确、有限，无需额外 F/B。
2. **一个父进程截止期限。** 120 秒应是这组两个 worker 的共同等待上限，不是给每个 worker 顺序各等 120 秒。记录实际端点/初始化方法与组超时 60 秒；父进程只终止、回收自己持有的 worker，不能按端口杀其他进程。正常 worker 用有条件的清理释放已建立的进程组，失败路径不再添加可能无限等待的 barrier；父进程超时清理与 exit code 也要落盘。这只需要有界 join/终止与独立进度文件，不需要通用进程管理框架。
3. **保存值必须是边界快照。** 梯度与更新前/后参数转为独立数字记录后再推进，不能只保存会被 step 原地改变的 Tensor 引用。父/各 rank 写各自文件；先持有已完成参照、当前案例和次数再计算下一项。函数未返回的局部数组、磁盘故障/强杀不应承诺完整保存。早期启动失败仍保留已经执行的两份参照成本，不自动重试。
4. **只读核验不要隐含载入模型。** config 与完整生成源码身份先落盘；成功清单绑定各 rank、参照、汇总及已完成更新的 JSON 数值状态，复核使用显式异常。仅验证时不导入 Torch/worker，不从报告目录动态加载 Python，不执行 F/B/通信；通过来源哈希、完整路径及保存数组比较核关系即可。相同输入和来源的完整进程重跑不属于只读验证预算。

两 rank 各两例、两份全批参照、来源/配置一致、全部有限值和全坐标比较、实际调用预算与进程退出状态共同决定成功；“rank0 退出 0”不能单独决定 complete。现设计已表述这个总体条件，实施时保持即可。

## 未验证项

本轮没有 loss、梯度误差、参数更新、进程启动、后端可用性、超时回收或保存恢复的实测。没有把 JSON 形状计数当模型通过，没有重复论文实验。保存同步边界的 JSON 能表达本例有限状态，但未执行恢复训练，不能称为已经验证任意分布式续训。下一步应先静态实现/审查，再按既定唯一首次运行取得真实结果。
