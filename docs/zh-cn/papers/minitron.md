---
id: paper-minitron
title: 带读 Minitron，剪完以后还要比什么
description: 从恢复前后的排名、校准数据和教师到学生层的映射，练习在等预算下读剪枝消融。
kind: paper
part: 结构剪枝与蒸馏
originalTitle: Compact Language Models via Pruning and Knowledge Distillation
originalUrl: https://arxiv.org/abs/2407.14679v2
order: 329
sourceChecked: 2026-11-14
code: labs/178-label-channel-pruning
prerequisites:
  - id: course-learning-from-a-teacher
    title: 跟着教师学：示范、概率分布与学生自己的前缀
    link: /zh-cn/course/10-finetuning/learning-from-a-teacher
related: [model-minitron, lab-label-channel-pruning, course-shared-key-values]
sources:
  - title: Compact Language Models via Pruning and Knowledge Distillation
    version: arXiv v2
    url: https://arxiv.org/pdf/2407.14679v2
  - title: NVIDIA Minitron 4B 模型卡与配置
    version: 3478fb8
    url: https://huggingface.co/nvidia/Minitron-4B-Base/blob/3478fb8d5e0a4347e4ab08727f9f95f33f97df3b/README.md
  - title: NVIDIA Minitron 8B 配置
    version: e2c30f2
    url: https://huggingface.co/nvidia/Minitron-8B-Base/blob/e2c30f2d4c8751f21b33be2b403d10d5f373ffc1/config.json
---

# 带读 Minitron，剪完以后还要比什么

如果只能保留一个小模型，你会挑刚剪完时损失最低的那一个吗？论文表 1 提供了两次挑选的机会。先把右边两列挡起来，只看刚剪完时与教师的差距；再把遮挡移开，看看给两个候选相同的恢复预算之后，名次有没有变。

## 表 1 的箭头两侧在比什么

只剪注意力头与前馈通道的候选，蒸馏损失从 5.07 变为 0.42。额外剪嵌入通道的候选，从 6.33 变为 0.37。箭头左边，小者是第一份；箭头右边，小者换成第二份。两行都经历约 18 亿词元的恢复训练。再向右看一列，作者用真实目标词元算语言模型验证损失，分别得到 2.101、2.049。读表时要为每个数字写下三个条件：哪种剪法、在训练的哪个时点、用什么目标评分。[表 1](https://arxiv.org/pdf/2407.14679v2) · [两份最终模型的形状](/zh-cn/models/minitron)

为什么要同时看两个目标？设教师认为三个去向分别有一半、三成、两成的概率，学生给出自己的三项概率。正向 KL 为 $\sum_i p_i\log(p_i/q_i)$，教师给出 $p_i$，学生给出 $q_i$。学生恰好跟教师一致时，这个值为零。语言模型若要预测文本中实际出现的下一个词元，则按学生赋给该词元的概率计算负对数。跟教师越来越像与猜中真实答案，这是两种可以分别测量的改进。[教师分布与监督信号](/zh-cn/course/10-finetuning/learning-from-a-teacher)

## 一份校准样本能决定什么

图 2 先在训练好的模型上收集数值，再排序、切掉一部分结构、蒸馏。正文用 1024 个校准样本估计重要性。附录表 13 在两条轴上分别尝试不同的归并方法，一条跨样本，一条跨序列位置。按“批维 L2、序列均值”选结构，刚剪完在 8T 验证集上的损失是 7.18；改为两维都求均值，是 7.21。换到 WikiText2，两种方法得到 7.23 和 6.89。要报告哪个候选更优，先指定评测数据和比较时点。[图 2、表 13](https://arxiv.org/pdf/2407.14679v2) · [更换校准样本](/zh-cn/labs/label-channel-pruning)

## 读表 17、18 时，先数学生有多少层

表 17 里的 29:13 表示教师第 29 层对应学生第 13 层，层号从零开始。这是 32 层教师和 **16 层**深度剪枝学生的实验。作者还尝试让学生模仿教师的中间表示。两者宽度不同时，在训练中学习一个映射，把学生的表示转换到可比较的宽度。只用输出分布时验证损失为 2.155，加上表中 29:13 的层输出与嵌入项后为 2.141。这个对照只指向它比较的两套训练设置。[第 6 页与表 17](https://arxiv.org/pdf/2407.14679v2)

表 18 改看下游成绩。固定 18.9B 词元，增加中间状态项时，MMLU 从 58.3 变成 58.0，HumanEval 从 26.2 变成 26.8。若拿这行去比只用输出、训练 94B 词元的另一行，训练预算也变了。比较不同监督信号，应该横着找预算相同的两行；比较额外训练的影响，则找监督信号相同的两行。[表 18](https://arxiv.org/pdf/2407.14679v2)

### 多出的 4.2 分该归给谁 {#equal-budget}

拿 HumanEval 一列做个核对。有人从 26.2 读到 30.4，声称“加中间监督提高了 4.2 个百分点”。用手指顺着两行往左移，两行都只用了输出分布，变化的是训练预算。把预算固定在 18.9B，比较有无中间监督，差才是 $26.8-26.2=0.6$ 个百分点。表中没有 94B 加中间监督的那一格，也没有给这三行的重复训练波动。无法据此判断在 94B 时同一改动会让分数升多少。

还有一个容易看漏的区别。表 17 的图注指定了剪到 16 层的实验学生，表 18 的表题写的是 Minitron 8B。两张表没有把 2.141 和 26.8 标成同一次运行的两项结果。读[标签通道实验](/zh-cn/labs/label-channel-pruning#two-losses)时可以练习怎样用保留的通道和更新次数对齐两列。

<details class="check-question"><summary>表 1 的 6.33 和 2.049 能直接相减衡量进步吗？</summary>

前者是刚剪完的蒸馏损失，后者是恢复后的语言模型验证损失。衡量蒸馏损失的变化应把 6.33 与同一行的 0.37 对照。

</details>

<details class="check-question"><summary>表 17 中学生的第 13 层是第几道工序？</summary>

从零编号，第 13 层是按顺序数的第十四道。这项消融的学生共 16 层。

</details>

<details class="check-question"><summary>表 18 如何比较多用训练词元的效果？</summary>

选择两行都只用输出分布的结果，再比较 18.9B 和 94B 时同一任务的成绩。

</details>
