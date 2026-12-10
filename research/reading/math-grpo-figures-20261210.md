# 图里的裁剪比例，分母是哪一批位置？

复核固定数学对齐作业剩余 25 张图。1 张是组相对策略优化的算法图，24 张涉及基线、学习率、长度或标准差归一化、重复使用旧回答、裁剪和提示比较。逐图查看完整图例、横轴跨度、曲线和终点，在[逐项记录](math-grpo-figures-20261210.jsonl)中分别保留观察。连同[前一批的 17 张](math-sft-figures-20261210.md)，固定目录的 42 张 PNG 均有具体记录。下列复核只在构造的数学小张量上执行已读函数，没有重训、采样模型或从截图反推原始日志。[固定作业目录](https://github.com/datawhalechina/diy-llm/tree/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment5-alignment)

**组标准差的两个值都可能出现在同一次更新里。** 固定帮助函数有一条注释写总体标准差，实际计算优势的调用却传 `unbiased=True`；另行汇总的 `group_reward_std_mean` 采用总体标准差。对奖励 0、0、0、1，均值是 1/4，样本标准差是 1/2，总体标准差是 $\sqrt{3}/4$。在 CPU 上调用该函数，开启标准化且 epsilon 为 $10^{-6}$，优势接近 −0.5、−0.5、−0.5、1.5，记录的组标准差约 0.433。把组缩到一个元素，样本标准差无定义，开标准化时优势产生非有限值。实验图里的标准化开关、样本数和实际调用需要一起读。[作业帮助函数](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment5-alignment/cs336_alignment/gpro_helper.py) · [CPU 复核结果](math-grpo-figures-20261210.json)

**同一张布尔表能给出三个比例。** 给两份回答分别设优势 +1、−1，各取三个位置，当前策略与旧策略的比值依次都为 0.6、1、1.4。裁剪范围取 [0.8,1.2]。逐项取较小代理目标时，正优势只有第三项实际进入平台，负优势只有第一项进入平台。整张表有 2/6 项。假设第一条回答仅首项有效，第二条三项有效，合并回答位置后的比例为 1/4。如果把两条回答分到两个微批，每个微批先算有效位置比例，更新时再平均两个微批，结果是 $(0+1/3)/2=1/6$。固定训练脚本的 `train/clip_fraction` 正是先在各微批按 response mask 计数再平均；关闭裁剪时帮助函数直接给全假标志。这说明如何读图上的零值，也说明分子不等于所有越界比值数。[记录指标的训练循环](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment5-alignment/cs336_alignment/grpo_experiments.py)

**两种长度归一化也可以直接换算。** 为一条单位置回答填损失 1，为三位置回答填 2、3、4。逐回答按有效长度平均，再平均两条，结果是 $(1+3)/2=2$。逐回答用固定常数 1,024 除总和，再平均两条，结果为 $5/1024$；若全体位置直接平均，则为 2.5。原函数在前两种情况下的反传梯度也已保存。图上某条训练损失更接近零，可能首先来自尺度改变。

**核对一次更新后到底用了多少旧回答。** 固定驱动给出的 on_policy、off_policy_2x、4x、8x 同时改变了 epoch 数和部分批量。以确实有 256 份回答、每个 epoch 全遍历为条件，按该表的训练批量可分别执行 1、4、8、16 次更新。再看提示对照，question_only 和 r1_zero 两组同时替换了提示模板与评分函数；前者先尝试抽取答案，后者要求相应格式边界。用这两条曲线可以描述两套设置的表现，无法单独识别提示文字改变的效果。算法图中的旧策略、参考策略与内层循环可对照 DeepSeekMath 的原始算法定位。[DeepSeekMath `4.1](https://arxiv.org/html/2402.03300v2#S4.SS1) · [两种作业评分函数](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment5-alignment/cs336_alignment/drgrpo_grader.py)

顺带完整解析本作业的 uv.lock。共有 246 个包条目，Python 范围为 3.11 至低于 3.13，锁内 torch 为 2.5.1。CPU 小张量复核实际使用的 torch 版本另写在回执中。两种环境没有混记。[实跑程序](math-grpo-figures-20261210.py) · [固定依赖文件](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment5-alignment/uv.lock)
