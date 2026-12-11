## 从一份权重到另一层

`0c0d209bf` 在第一次执行前保存了[问题、条件与判据](../../labs/117-replication-target/adapter-reload/plan.json)、[采集器](../../labs/117-replication-target/adapter-reload/collect.py)及[复算器](../../labs/117-replication-target/adapter-reload/replay.py)。接续 [Lab116 的 C5](lab116-source-check-20261211.md)与 [Lab117 的近零方向](lab117-precision-20261211.md)。以前查同一对象的状态切换，这次把张量写到文件，再读到一个新对象里。所有样例均为本书构造，无训练、无论文模型权重、无云计算。

### 采用了哪些资料

固定微软仓库 `c4593f060e6a368d7bb5af5273b8e42810cdef90`，另取四个文件核 Git 树给出的长度和 blob 身份，并核 SHA-256。[MIT 许可](https://github.com/microsoft/LoRA/blob/c4593f060e6a368d7bb5af5273b8e42810cdef90/LICENSE.md)保留在本地源目录。读者包不带上游源码、模型参数文件或上游文档。原始 LoRA 论文采用范围沿用 C5，不能把后期的代码版本当成论文当年所用的程序。

- [README 第 101 至 114 行](https://github.com/microsoft/LoRA/blob/c4593f060e6a368d7bb5af5273b8e42810cdef90/README.md#L101-L114)给的是单独保存适配参数、先加载预训练状态再加载增量的用法。[第 134 至 146 行](https://github.com/microsoft/LoRA/blob/c4593f060e6a368d7bb5af5273b8e42810cdef90/README.md#L134-L146)另谈偏置、评估时合并和训练时撤销。没有把“评估时的整层字典能直接交给另一层”当作作者承诺。
- [LoRALayer 的普通属性](https://github.com/microsoft/LoRA/blob/c4593f060e6a368d7bb5af5273b8e42810cdef90/loralib/layers.py#L12-L29)包括初始未合并标记。[Linear 的条件与分支](https://github.com/microsoft/LoRA/blob/c4593f060e6a368d7bb5af5273b8e42810cdef90/loralib/layers.py#L90-L153)按标记决定是否写权重、是否另算低秩乘积。[工具函数](https://github.com/microsoft/LoRA/blob/c4593f060e6a368d7bb5af5273b8e42810cdef90/loralib/utils.py#L30-L49)默认只选名字中带 `lora_` 的项。阅读了这两个类、整个 utils、小节和许可。执行只从核过的语法树取两个类和一个筛选函数。
- [PyTorch 2.9 的状态字典](https://docs.pytorch.org/docs/2.9/generated/torch.nn.Module.html#torch.nn.Module.state_dict)是浅复制，保留参数和持久缓冲区的引用。[严格加载](https://docs.pytorch.org/docs/2.9/generated/torch.nn.Module.html#torch.nn.Module.load_state_dict)检查键的匹配，不能由此推断普通 Python 标记已经保存。这里还显式对照了类型、方向和数值。8 个实际改变了权重的来源条件中，提前取得的字典也随之变化，取出的克隆没有改变。

### 一次运行包含什么

用 CPU、PyTorch 2.9.1+cpu、单线程、种子 11703、确定性算法。预先规定的三种输入分别是容易手算的秩一、在同一组输入上将 B 置零、原先的三维方向题。每种遍历两种精度、两种物理存放方向、合并开关和保存时模式，共 48 组。每组写四份文件，逐份用 `weights_only=True` 读回。记录初次前向、连续两次评估与连续两次回到训练的结果。即使是普通线性层，也记录同一顺序。所有偏置固定，dropout 为零。这里不比较优化器、随机源恢复或性能。

| 路径 | 全五次且所有坐标均符合一次增量 | 能说明什么 |
| --- | ---: | --- |
| 整层字典到同配置新 LoRA 层 | 40/48 | 8 个不符条件同时满足评估保存、允许合并和非零增量。全部严格加载成功。 |
| A、B 到原基座 | 48/48 | 另备原始权重、偏置与层配置，加载报告只缺预期的两项。 |
| A、B 到故意改坏的基座 | 0/48 | 只把逻辑权重左上角加 1。键检查仍给同样的缺项，至少一个输入会暴露变化。 |
| 权重与偏置到普通线性层 | 24/48 | 16 组零增量与 8 组已合并非零增量符合。其余只带走了基座。 |

这些分母是列出的工程条件。不能写成发生故障的概率。简单例中，输入 (3,1) 在正确路径为 10，整层重复加为 15，只带走未合并权重为 5，错误基座路径为 13。输入 (2,−1) 的增量恰好为零，漏加和多加均得到 5。它仍可区分特意改变基座的对照，该路径给出 7。三维例中，两种精度、两种方向上的整层错误都只在第三行超差。连续切换没有继续把错误叠成三份。

[原始输出](../../labs/117-replication-target/adapter-reload/results.json)及[摘要](../../labs/117-replication-target/adapter-reload/results.sha256)保留每次读回的状态、键与判分。[另一种核法](adapter-reload-20261211.py)逐一打开本地的 192 份文件，核张量字段、形状、精度和预期矩阵。重算时先形成逻辑矩阵再右乘输入列，与读者程序先算 A、B 两次投影对照。960 次观察均符合各自的机制预测，含预期失配。复核用同一份预先固定的容差。[文件身份与差异编号](adapter-reload-20261211.json)只指向这一次本地输出。单独拿到读者包可以复算输出，无法据此证明看过原始二进制文件。
