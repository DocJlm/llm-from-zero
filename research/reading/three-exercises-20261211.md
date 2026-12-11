# 2026-12-11 评分器、梯度和缺块数的三组复算

[本次脚本](three-exercises-20261211.py)和[输出](three-exercises-20261211.json)分别留存输入摘要、原程序返回值的检查和新增算例。复用先前阅读范围，另查与本次题目直接有关的代码、模型卡字段、图表说明和公式。未新增整份报告的通读记录。

## Tülu 的两份回执

对照[固定版本的卡、索引和评分代码](../manifests/tulu3-ifeval-20261210.json)，重跑[先前的人工答卷](tulu3-ifeval-20261210.md)。[OLMES 的 IFEval 实现](https://github.com/allenai/olmes/blob/a5d196f109ec2a1fa9e8247fddce3ae4bf5b1598/oe_eval/dependencies/ifeval/utils.py)在宽松检查里逐条尝试不同候选。甲写 `receipt FIN`，乙第一行写 `FIN`，第二行写 `receipt`。要求同时含 receipt 且以 FIN 结束。乙的原文满足第一项，去掉最后一行的候选满足第二项。核过乙的四个不同候选，没有一份同时通过两项。

按甲、乙顺序检查整题，严格得分为 1、0，宽松得分为 1、1。把每个分数减去这两份的均值，前一组是 +0.5、−0.5，后一组全为零。这一步是[课文自己定义的奖励练习](../../docs/zh-cn/models/tulu-post-training.md#receipt-credit)，不能据此推定训练时调用了哪个评分器。

8B 策略与奖励模型的权重索引分别记 16,060,653,568 和 15,009,923,072 字节。差额 1,050,730,496 恰等于 (128,264−1)×4,096×2，和上次读取的 BF16 输出头形状相符。复制同一行去凑齐词表大小，所得各词的分数相同。3.1 的方法变化按先前固定的[更新说明](https://huggingface.co/allenai/Llama-3.1-Tulu-3.1-8B/blob/46239c2d07db76b412e1f1b0b4542f65b81fe01f/README.md)复核，本轮网页读取失败，未声称这是当前最新说明。

## GLM 练习的分界点

[Lab129](../../docs/zh-cn/labs/glm45-reward-gradients.md#same-reward-new-start)沿用[六个输入](../../labs/129-glm45-reward-gradients/case-v1.json)和[原始目标函数](../../labs/129-glm45-reward-gradients/run.py)。先在零点核六例、每例两种归约。再只取 `length_conflict`，保留奖励和长度，令 z＝exp(θ)。按回答平均时，目标对 θ 的导数是 (2/(1＋z²)−1/(1＋z))/4。零点满足 z²−2z−1＝0。z 为正，只剩 θ＝ln(1＋√2)≈0.88137。按有效位置平均则为 (2/(1＋z²)−3/(1＋z))/8。通分后分子为 −3z²＋2z−1，恒负。

从 −8 到 8 每隔 1/16 取一个点，再加 0.4、0.8 和解析零点。PyTorch 2.8.0+cpu 在 260 个起点的 520 个自动微分值和解析式的最大绝对差为 1.67×10⁻¹⁶。零点上按回答平均的读数约 1.39×10⁻¹⁷。把起点改成 1，导数已为负。组内所有回答同分时，减去均值后的奖励本身全为零，这与只在某个起点两项抵消可以区分。以上只适用于本书简化目标。

## MiniMax M4 的分段与读取

[来源与版本](../manifests/minimax-m4-storage-20261211.json)中的两份报告已核散列。沿用[先前的页码、许可与文件实验](minimax-m4-pages-20261211.md)，对照 [M4 第 8 页](https://github.com/MiniMax-AI/MiniMax-M4/blob/d9eb072eccf724f68ad96c53d0a57cd887d4843c/docs/MiniMax_M4_Technical_Report.pdf#page=8)及 [MFlashKV 第 15 页](https://github.com/MiniMax-AI/MFlashKV/blob/bb41d635687cb3e2e5ae3ab09d13bcba4e5e1ae8/docs/MFlashKV-MiniMax.pdf#page=15)。[题目](../../docs/zh-cn/models/minimax-m4.md#separate-pairs)将 56×84 的六帧按相邻间隙切段。每段单独配对，长度为 n 时占 ⌈n/2⌉ 对，每对有 2×3 个位置。五个可切点共有 32 种选择，得到 18、24、30、36 个位置的分别有 4、18、9、1 种。按奇数段数再算一次配对数，逐种一致。

主路每块 4,096 字节。取 128 块时逐一检查命中数从 0 到 128 的情况，命中 96 块则还需 32×4,096＝131,072 字节。索引表示的 128×288＝36,864 字节单列。实际临时文件实验的三组读取次数仍为 9、6、4。两类计算分别说明块数和有效字节，未计物理读放大、吞吐或端到端延迟。三组习题均未运行完整模型。
