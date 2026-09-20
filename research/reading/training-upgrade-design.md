# 703–704 / Lab32：实施前固定设计

2026-09-20。根代理已核定本设计；在新实验训练前保存。本轮仅编辑training-upgrade研究/草稿及Lab32，Lab28/30保持冻结，不改依赖或站点。

## 703 实际对照

问题来自Lab30的真实失败：重复训练会记住句子，验证回升，长生成还丢失上下文。更多独立数据、字节覆盖、容量、历史长度、位置方案是不同假设，不一次混着改。

本次只实际对照可见历史长度8与32。复用Lab30原16篇训练笔记；原4validation+4test都已经被看过，合为8篇development，明确不再有未见test。仅用16篇train建立相同字符词表，未知开发字符仍UNK，比例单列。数据快照保留原来源id/split，记录派生映射。

每个原目标（字符或EOS）成为一个锚点样例，只有最后一个有效输入位置预测该目标，其他标签为ignore。最长取之前32项；短分支只保留其中最后8项。两分支使用同一个32行位置表，短分支保留长窗口中的位置编号，例如完整窗口位置0…11，短窗口使用4…11，不重新编号0…7。参数布局、初始化、目标列表、目标顺序、每步实际目标数、200更新、优化器和评估时点一致，唯一处理差异为删除较早可见token。

这与Lab30每段全部位置监督不同；不能把本次NLL与Lab30曲线作为方法升级前后直接比较。两分支之间口径相同才构成本次对照。200步、每步至多16个有效锚点、microbatch4；末批按实际数量；每40步完整train/development评估。固定seed20260920、shuffle7101，不选好seed，不根据结果再增预算或补材料。

网络独立可移植实现：2层pre-LN decoder、width32、heads4、FFN128、position_capacity32、V283、untied；44608参数。CPU float32初始化std0.1，无Dropout。AdamW lr.003/betas(.9,.95)/eps1e-8/decay.01，所有参数同组、clip1、foreachFalse、无scheduler。每步用各microbatch损失和除以整个有效目标数，更新一次。预先保存context8/32 JSON配置与数据SHA，正式结果保留失败。

预算为两条200更新的短CPU训练及有限行为复验，不训练到生成好看。原始float32权重+梯度+两矩张量约0.681MiB，排除激活/运行时；每批注意力形状[B,4,T,T]。不预填GPU速度或实测显存。

## 704 可移植训练与迁移

同一代码提供CPU fp32、CUDA fp32、CUDA bf16 autocast。GPU参数/梯度/Adam状态仍fp32，前向允许部分算子bf16；logits到loss明确float32、backward在autocast外。本实现不提供fp16，不启用GradScaler；讲明bf16不等于给模型整体`.bfloat16()`，fp16若另加需保存scaler状态。

单卡命令先运行可用性/原生bf16支持检查，CUDA模式明确选device；同步计时，记录峰值allocated/reserved的含义，预热不更新参数，吞吐只以真实有效目标数计算。当前执行范围只有CPU，GPU记录空值/未执行，不回填估算成实测。

检查点包含模型/优化器/步数/配置、词表/数据/程序SHA、当前排列游标与私有shuffle RNG、CPU/Python RNG、所选CUDA RNG（若运行CUDA）、固定评估和best。加载先重建对象，再load状态，最后恢复RNG。只允许同一运行设备/精度合同下的精确续训；跨CPU/GPU属于新迁移实验，无跨平台逐位承诺。同步主进程，无prefetch；只在完整optimizer更新后保存，不承诺中途microbatch恢复。

## 验证与交付

检查锚点/文档边界/EOS/UNK，8vs32目标和位置对应，参数初值/数据顺序一致；不等microbatch的按目标数累积与大batch对照，错误除法反例；CPU前向/有效目标loss/更新/同环境恢复；所有配置/数据来源及正式日志独立校验。CPU测试不冒充CUDA执行；GPU失败路径在无CUDA时应报清楚条件。

703拟稿`designing-controlled-experiments.md`，ID course-training-controlled-experiments，先修702，order703；704`moving-training-to-gpu.md`，ID course-moving-training-to-gpu，先修703与413，order704。每篇6题详解、独立可运行小例，仍先写research草稿交root移动。不预留虚假新页面链接。
