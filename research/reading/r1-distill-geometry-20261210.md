# 读 DeepSeek-R1 蒸馏版本的模型名、参数账和评测表

一个带有“1.5B”字样的权重文件，到底保存了多少个数？先顺着发布件找到学生自己的基座，再数实际矩阵。第十一编已经按 v2 核过 Zero、冷启动、两轮监督微调和强化学习的训练关系。本次补查初版论文第 2.4、3.2、4.1 节、官方仓库的发布表和六份学生配置，另核最小版本的 safetensors 文件头。[原有训练路线](../../docs/zh-cn/course/11-reinforcement/reasoning-model-pipeline.md) · [2025 年 1 月论文 v1](https://arxiv.org/html/2501.12948v1#S2.SS4)

**谁给样本，谁给初始权重。** 原始 R1 与 R1-Zero 从 V3-Base 出发。六个叫 Distill 的学生分别从下表列出的 Qwen 和 Llama 权重开始。论文说这些公开学生使用约八十万条整理过的样本做监督微调。第 4.1 节另列直接做强化学习的 32B 对照。两者的训练数据、获得教师解答的成本和优化路径均有差别。[论文中的独立对照](https://arxiv.org/html/2501.12948v1#S4.SS1) · [固定发布 README](https://github.com/deepseek-ai/DeepSeek-R1/blob/0cf78561f1d51c84a21b2190626b21116d5c68bb/README.md#3-model-downloads)

| 学生 | 官方列出的基座 | 配置按形状算出的参数个数 | 一条序列每多一 token 的 BF16 键值缓存 |
| --- | --- | ---: | ---: |
| Qwen-1.5B | Qwen2.5-Math-1.5B | 1,777,088,000 | 28 KiB |
| Qwen-7B | Qwen2.5-Math-7B | 7,615,616,512 | 56 KiB |
| Qwen-14B | Qwen2.5-14B | 14,770,033,664 | 192 KiB |
| Qwen-32B | Qwen2.5-32B | 32,763,876,352 | 256 KiB |
| Llama-8B | Llama-3.1-8B | 8,030,261,248 | 128 KiB |
| Llama-70B | Llama-3.3-70B-Instruct | 70,553,706,496 | 320 KiB |

六个参数数分别与模型仓库给出的 BF16 元素总数相等。每层单独计投影、前馈和归一化参数，再加词嵌入、独立输出投影和末层归一化。四个 Qwen 配置还要计 Q、K、V 偏置。最小版的 Q 投影为 1,536 × 1,536，K 和 V 投影各为 256 × 1,536。在该固定权重的 38,621 字节前缀内读得 339 个参数张量，分段偏移连续，末端为 3,554,176,000 字节。这里读了文件头，未加载权重或运行推理。[1.5B 固定配置](https://huggingface.co/deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B/blob/ad9f0ae0864d7fbcd1cd905e3c6c5b069cc8b562/config.json) · [六个固定版本与形状复算](r1-distill-geometry-20261210.json)

缓存算术按一条序列、各层保留全部历史、每元素两字节计算，每 token 的字节数等于层数 × 两份键值 × 键值头数 × 每头宽度 × 两字节。最小版 28 层、2 个键值头、每头 128 维，得到 28,672 字节。4,096 个位置正好 112 MiB。它单列键值缓存；权重、分配器、工作区、量化和设备放置需要分别估计。[复算程序](r1-distill-geometry-20261210.py)

**同一比较对象有两种原文数字。** v1 表 5 和表 6 都把 QwQ-32B-Preview 的 AIME 2024 pass@1 写作 50.0，固定仓库 README 的蒸馏模型表却写作 44.0，三处对应的 cons@64 都是 60.0。来源没有在这两处解释差异。本书引用时保留版本和列，不合并数字或自行选定真值。表 6 的 Qwen-32B 直接 RL 对照为 47.0/60.0，蒸馏学生为 72.6/83.3，两列用不同的交卷规则。64 次采样可以用于估单次命中率，也可以投票选一次答案。[论文表 5](https://arxiv.org/html/2501.12948v1#S3.T5) · [论文表 6](https://arxiv.org/html/2501.12948v1#S4.T6) · [仓库结果表](https://github.com/deepseek-ai/DeepSeek-R1/blob/0cf78561f1d51c84a21b2190626b21116d5c68bb/README.md#4-evaluation-results)

仓库另列发布件与各基座的许可来源，Qwen 派生项指向 Apache 2.0，两项 Llama 分别指向对应版本的许可。此次只保留原创阅读记录、配置与文件头的摘要、形状及计数，没有再分发仓库权重。报告阅读范围只覆盖前述章节与表格。[发布许可说明](https://github.com/deepseek-ai/DeepSeek-R1/blob/0cf78561f1d51c84a21b2190626b21116d5c68bb/README.md#7-license)

进一步把最小学生同 Qwen2.5-Math-1.5B 基座的实际文件头对齐。基座用共享词嵌入，头内有 338 个 BF16 张量。学生多出独立的 `lm_head.weight`，其余 338 个名称、类型和形状一一对应。151,936 × 1,536 = 233,373,696 个元素，恰好补足 1,543,714,304 与 1,777,088,000 的差，BF16 相差 466,747,392 字节。形状对齐只检验保存结构，两份权重的数值没有在本项比对。[基座固定配置](https://huggingface.co/Qwen/Qwen2.5-Math-1.5B/blob/4a83ca6e4526a4f2da3aa259ec36c259f66b2ab2/config.json) · [两个文件头的复算](r1-distill-geometry-20261210.json)
