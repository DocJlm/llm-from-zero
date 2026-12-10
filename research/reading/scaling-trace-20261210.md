# 文件名里的 70M、记录中的训练量与计算最优线

这次复核 Datawhale `diy-llm` 固定提交 `3afe8d3883167c1417d796f50c24e1f039f34a01` 的缩放作业。读了固定数组的全部 3,556 条数值、两张图的内容，并对照训练记录、拟合与作图相应代码。数组用对象格式保存，核对程序在验证 Git blob 后提取固定字段，没有调用上游的对象重建代码。没有运行训练或重新绘制原图。[固定作业目录](https://github.com/datawhalechina/diy-llm/tree/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment3-scaling) · [全部数值与来源核查](scaling-trace-20261210.py) · [摘要与范围](scaling-trace-20261210.json)

| 字段 | 首条 | 末条 | 逐行检查 |
| --- | ---: | ---: | --- |
| 步数 | 200 | 711,200 | 相邻步数差都为 200 |
| 名义 token 位置 | 409,600 | 1,456,537,600 | 每步 2,048 个位置 |
| 保存的损失 | 10.456306 | 1.724072 | 全表最低约 1.358362；3,555 对相邻记录中有 1,738 次上升 |

训练脚本每隔 200 步保存当时的训练损失。记录的 FLOPs 是按 $6ND$ 估算的累计计算量。每条用该值除以六倍的 token 位置数，均得 $N=61,830,912$。这与[先前按原始类核算](diy-llm-scaling-counts-20261210.md)的第一档“扣掉输入和位置嵌入后仍包含输出头”的口径一致。原配置文本、这些记录、一次全新实验分别具有自己的范围。每步 2,048 个位置不证明这些是 2,048 个不同的训练词，也不等于每个配置的理论满批位置数。[训练记录代码](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment3-scaling/train.py)

第一张图有散点与固定 $6.0\times 10^7$ 的拟合线。第二张图只有由公式画出的“Optimal Curve”。函数的自变量约定为参数数 $N$ 和训练 token 数 $D$，但两处调用把累计 FLOPs 传到第一个自变量。即使修正这一处，本文件的 $N$ 也始终相同。若损失模型为 $E+A/N^\alpha+B/D^\beta$，固定 $N_0$ 时只能看见合项 $E+A/N_0^\alpha$。用归一化的玩具量 $N_0=4$，$1+4/N$ 与 $1.5+8/N^2$ 都等于 2。给它们加同一个数据项，已见规模下的整条曲线完全相同，到 $N=8$ 却分别给出 $1.5$ 和 $1.625$ 的规模项。多个模型规模的独立观测才有机会辨别这些解释。[作业拟合调用](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment3-scaling/fit_scaling.py) · [Hoffmann 等人论文 §3.3](https://arxiv.org/html/2203.15556#S3.SS3)

作图函数另外把最优数据量的系数写反了。在正参数、内部最优点且 $6ND$ 固定时，平衡条件为 $\alpha A/N^\alpha=\beta B/D^\beta$，所以 $D^\beta=(\beta B/(\alpha A))N^\alpha$。取 $A=4,B=1,\alpha=\beta=1,ND=16$，正确解 $(8,2)$ 的可变损失为 1，倒用系数得到 $(2,8)$ 时为 $17/8$。以上是约束函数的精确算术，无法由此恢复上游实验的真实最优预算或硬件成本。[作图函数](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment3-scaling/scaling.py)

源数组与两张 PNG 留在忽略提交的固定快照。本书只保存数值范围、原创核查代码与[三条配套资料记录](scaling-trace-20261210.jsonl)。
