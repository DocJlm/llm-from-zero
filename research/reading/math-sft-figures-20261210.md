# 数学答案筛选之后，图上的一步究竟做了多少次更新？

固定 Datawhale `diy-llm` 作业提交 `3afe8d3883167c1417d796f50c24e1f039f34a01`。本次逐图查看 17 张 SFT、专家迭代和对照资料，按图例回查 Notebook 的第 88、112、226 个零起算单元及固定实现的取数、筛选、损失和步进段落。每图的 Git 对象、原图尺寸、实际观察见[逐图台账](math-sft-figures-20261210.jsonl)。没有再次训练或重新生成作业中的曲线。[作业目录](https://github.com/datawhalechina/diy-llm/tree/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment5-alignment)

**两张外部资料有自己的横轴。** `sft_volume.png` 对应 Xu 等人论文 PDF 物理第 6 页图 3 左上面板。左轴给推理的 Pass@1、Pass@5，右轴给通用能力。此图观察训练样本量，作业的 `sft_eval_format` 则看训练过程中格式验收通过的比例。`computational_cost_comparison.png` 对应 JustRL v1 PDF 第 6 页表 4，表注将动态采样的过滤率作为估算条件，+1,000 与 +191 为接续前序权重的新增更新。两份 PDF 本次仅核上述页的图表和相邻说明。[Xu 等，图 3](https://aclanthology.org/2025.findings-emnlp.616.pdf#page=6) · [He 等，表 4](https://arxiv.org/pdf/2512.16649v1#page=6)

**先看谁在分母里。** 作业的监督微调帮助函数先按 response mask 把一个回答内各有效位置的负对数概率求和，再对样本取平均，另除以累积因子才反传。用固定文件中这个函数在 CPU 上输入两条构造记录：第一条有效损失为 1，第二条三个有效损失依次为 2、3、4。每回答求和再平均是 5；全体有效位置平均为 2.5。累积因子取 8，实际用于反传的标量为 0.625，四个有效 log-prob 位置的梯度均为 −1/16，其余为零。不能将图上 train/loss 的纵值直接当成逐词交叉熵去算 PPL。[损失函数](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment5-alignment/cs336_alignment/sft_helper.py) · [CPU 结果](math-sft-figures-20261210.json)

**再看每轮留下几份回答。** 固定的专家迭代脚本在五轮开始前抽一批问题。每轮用当前策略为每道题生成 $G$ 份回答，用答案奖励等于 1 的回答构造新的 SFT 集；没有保留下来的回答时跳过该轮训练。每个微批最多 4 条，每满 8 个微批更新一次，每轮内跨 epoch 累积。假设本轮保留 12 条，用 4 个 epoch 得到 12 个微批，触发 1 次更新，剩余 4 个没有触发更新；若保留 13 条，同样 4 个 epoch 有 16 个微批，可触发 2 次更新。这两行是根据代码构造的算术例子。曲线本身没有给出这两种保留条数。[取问题、筛选与更新代码](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment5-alignment/cs336_alignment/sft_math_reasoning_ei.py)

**图例还藏着一个同时变化的条件。** 调整每题候选数的三张图中，G1、G8、G16 的标签都写 Db512，作为参照的红色 G4 却写 Db1024。若题数取足，红线每轮尝试 $1024\times4=4096$ 个回答，Db512/G8 也尝试 4,096 个，问题覆盖数与各题的重复采样数却不同。Db512/G4 是 2,048 个尝试。比较这些线时应登记实际图例、尝试数、筛选后条数、更新次数及评测预算。等候选数并不能补全一项严格的单因素比较。[候选数对照原图](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment5-alignment/images/sft_ei_rollout_eval_acc.png)

固定产物、原文页与源码片段均只在忽略目录缓存。仓库保留原创说明、实际计算和文件摘要。执行 `python -X utf8 research/reading/math-sft-figures-20261210.py --fetch` 可以据清单补齐输入并重做算术与 CPU 梯度复核；人工图表观察在台账另列。本次不增加上游教程或整篇论文通读数。
