---
id: model-kimi-linear
title: Kimi Linear：把历史写进一张会遗忘、会纠错的表
description: 从固定大小的关联记忆推导KDA，连接逐通道遗忘、分块计算、3比1混合架构，以及长上下文质量与资源的取舍。
kind: model
part: 现代架构与长上下文
order: 110
family: Kimi
versions:
  - Kimi Linear 48B-A3B，2025年技术报告
sourceChecked: 2026-09-20
prerequisites:
  - id: course-causal-attention
    title: 亲手算一次因果Attention
    link: /zh-cn/course/06-transformer/causal-attention
  - id: course-decoder-block
    title: 把模块接起来：一个完整的微型解码器
    link: /zh-cn/course/06-transformer/decoder-block
  - id: course-optimizers-learning-rate
    title: 优化器、学习率与梯度累积
    link: /zh-cn/course/04-neural-networks/optimizers-and-learning-rate
related:
  - paper-kimi-linear
  - lab-kimi-linear
  - model-deepseek-v3
  - resource-memory-ledger
sources:
  - title: Kimi Linear技术报告
    url: https://github.com/MoonshotAI/Kimi-Linear/blob/8c1d85eb6b5f8fcefb15758691b0ce50b0827ce3/tech_report.pdf
    version: 固定提交8c1d85e；28页
  - title: FLA KDA逐步与分块参考实现
    url: https://github.com/fla-org/flash-linear-attention/blob/f0de028bf3a4a6bb7c39f9c9585c4f03a7b72641/fla/ops/kda/naive.py
    version: f0de028；发布时期参考，非模型训练版本声明
  - title: FLA KDA层与门控
    url: https://github.com/fla-org/flash-linear-attention/blob/f0de028bf3a4a6bb7c39f9c9585c4f03a7b72641/fla/layers/kda.py
    version: f0de028
  - title: Moonlight中的Muon规模实验
    url: https://arxiv.org/abs/2502.16982v1
    version: v1；仅用于优化器历史
  - title: Kimi K2与MuonClip
    url: https://arxiv.org/abs/2507.20534v2
    version: v2；仅用于共同训练设置的背景
---

# Kimi Linear：把历史写进一张会遗忘、会纠错的表

中文学习助手读完一段很长的学习记录，再回答“我上个月在哪类题上总是犯错”。普通因果注意力会保留历史位置的键和值，回答时再按查询寻找相关内容。记录越长，缓存和读取成本通常越大。

另一种办法是边读边修改一张固定大小的表。新内容来了，写进表；需要回答时，用查询从表中取出结果。问题也随之出现：表不会随着历史一起长大，内容可能互相干扰；旧答案已经写进去，新答案又来了，该累加还是覆盖？

Kimi Linear的核心 **KDA，Kimi Delta Attention**，就在处理这些问题：先按通道衰减旧状态，再根据当前预测的误差修正它。完整模型把这种定长状态层与周期性的全局注意力层混合。本篇讲2025年报告中的这套设计，后来的Kimi分支另按各自资料分析。[固定报告](https://github.com/MoonshotAI/Kimi-Linear/blob/8c1d85eb6b5f8fcefb15758691b0ce50b0827ce3/tech_report.pdf)

## 先造一张只有两行的记忆表

把一个头的状态写成矩阵$S$。这里用两行两列：

$$
S=\begin{bmatrix}2&1\\4&2\end{bmatrix}.
$$

取查询$q_A=[1,0]^\top$，读出的值是$S^\top q_A=[2,1]^\top$；取$q_B=[0,1]^\top$，读到$[4,2]^\top$。在这个刻意简单的例子里，查询像是在选择一行。真实查询可以同时使用多行，分量也可以为负。

一般情况下，各对象的形状是：

| 对象 | 形状 | 用途 |
|---|---|---|
| 查询$q$、写入键$k$ | $d_k$维 | 从状态读取，或指定要修改的方向 |
| 写入值$v$、输出$o$ | $d_v$维 | 希望记住的内容、读出的内容 |
| 状态$S$ | $d_k\times d_v$ | 保存键到值的线性关联 |

读操作为$o=S^\top q$。一个头采用$d_k=d_v=128$时，状态有$128\times128=16384$个数。若每个数存4字节，仅这个状态就是64KiB。固定的是这张矩阵的形状；它内部的数会随着每个新token变化。

这里的键、值并不等于人类命名的知识条目。模型会从隐藏向量学出投影，把文本变成适合写入和查询的向量。两行例子只是让矩阵作用可见，不能据此认为真实模型给每个单词分配一行。

## 从“再加一遍”改成“只补差额”

现在键$k_A=[1,0]^\top$对应的新值应为$v_A=[5,0]^\top$。一种最简单的写法是累加外积：

$$
S\leftarrow S+k_Av_A^\top.
$$

做两次，第一行从$[2,1]$变成$[12,1]$。这种写法会加强反复出现的关联，却没有直接检查表里已经存了什么。

Delta规则先用键查询旧值，再补上差额。写入率用标量$\beta$表示：

$$
\begin{aligned}
\hat v&=S^\top k,\\
e&=v-\hat v,\\
S_{\mathrm{new}}&=S+\beta k e^\top.
\end{aligned}
$$

$e$是$d_v$维误差，$ke^\top$是$d_k\times d_v$矩阵，能与状态相加。上面的例子取$\beta=1$，第一行就变成$[5,0]$。再写同一对键值，误差为零，状态保持不变。第二行仍为$[4,2]$。

这个“精确改写”有条件。若$\|k\|_2=1$，更新后沿同一个键查询：

$$
\begin{aligned}
S_{\mathrm{new}}^\top k
&=\hat v+\beta\|k\|_2^2(v-\hat v)\\
&=(1-\beta)\hat v+\beta v.
\end{aligned}
$$

所以$\beta=1$时才恰好写成$v$。与$k$正交的查询方向不受这次外积直接影响；其他相关方向则会一起变化。KDA对键做L2归一化，这让更新率的含义更容易控制。

## 这一步也能从损失函数推出来

暂时只把$S$看成待调整的变量，定义当前键值的重构损失：

$$
\ell(S)=\frac12\|S^\top k-v\|_2^2.
$$

平方损失在值空间里的误差是$S^\top k-v$，它通过键$k$传回状态，得到：

$$
\nabla_S\ell=k(S^\top k-v)^\top.
$$

用学习率$\beta$做一次梯度下降，恰好得到前面的Delta更新。这里更新的是**当前上下文的状态**，常被称为fast state或快速记忆。训练模型时被优化的Q/K/V投影、门控和其他参数，是另一组跨样本学习的权重。平时做一次推理，这些模型权重保持固定，状态仍会随着输入更新。

这个区别也让“小型验证”变得具体：可以对两行状态求真实梯度，检查一次状态更新是否符合公式。无需把一个完整语言模型训练完，才能验证这一步代数。[配套实验](../labs/kimi-linear)正是这样做的。

## KDA让不同通道忘得快慢不同

有些旧关联值得保留，有些应该尽快淡出。KDA为键空间的每个通道产生一个遗忘系数，组成向量$\alpha_t\in(0,1)^{d_k}$。下标$t$表示当前位置。先把状态的各行分别衰减：

$$
\bar S_t=\operatorname{diag}(\alpha_t)S_{t-1}.
$$

如果两行的系数是$[0.5,1]$，第一行减半，第二行保持。随后在衰减后的状态上求误差并修正：

$$
\begin{aligned}
e_t&=v_t-\bar S_t^\top k_t,\\
S_t&=\bar S_t+\beta_t k_t e_t^\top,\\
o_t&=S_t^\top q_t.
\end{aligned}
$$

把中间两行合在一起，就是报告第4页的核心递推：

$$
\begin{aligned}
S_t={}&\bigl(I-\beta_t k_tk_t^\top\bigr)
\operatorname{diag}(\alpha_t)S_{t-1}\\
&+\beta_t k_tv_t^\top.
\end{aligned}
$$

$I$是$d_k\times d_k$单位矩阵。括号里的矩阵负责沿键方向纠错，对角矩阵负责逐行遗忘。次序对应“先衰减，再根据衰减后的记忆纠错”。当各通道的遗忘速度不同，交换两个矩阵一般会得到不同结果。

较早的Gated DeltaNet用一个标量遗忘系数统一衰减所有行。把KDA的$\alpha_t$所有分量设成同一个数，就得到这个特殊情形。KDA因此多了一种选择：某些键空间方向保留得久些，另一些更快更新。这个自由度也增加了门控计算与训练难度，需要实验判断它是否值得。[报告第3—6页](https://github.com/MoonshotAI/Kimi-Linear/blob/8c1d85eb6b5f8fcefb15758691b0ce50b0827ce3/tech_report.pdf)

## 门、卷积和归一化怎样接进一个层

实际KDA层先从隐藏向量生成Q、K、V，各支路经过短因果卷积和SiLU激活。短卷积让相邻位置先发生局部交流；“因果”表示当前位置只使用自己和过去。Q、K随后做L2归一化，再进入上述状态更新。参考算子另把查询乘$d_k^{-1/2}$；写公式时可以把这个尺度并入$q$，做数值比较时要采用同一种约定。

一层还有三种容易混淆的门：

| 门 | 控制什么 | 形状或位置 |
|---|---|---|
| 遗忘门$\alpha_t$ | 旧状态各行保留多少 | 每个头有$d_k$个系数 |
| 写入率$\beta_t$ | 本次误差修正的步幅 | 每个头一个标量 |
| 输出门 | 状态读出多少内容送回主干 | 头内RMSNorm之后、输出投影之前 |

发布时期参考实现的遗忘门可写为：

$$
\begin{aligned}
g_{t,j}&=-e^{A_h}\,\operatorname{softplus}(f_j(x_t)+b_j),\\
\alpha_{t,j}&=e^{g_{t,j}}.
\end{aligned}
$$

$h$是头编号，$j$是这个头内的键通道；$A_h$是每头参数，$b_j$是通道偏移，$f$由较窄的中间投影生成门信号。softplus把输入变成正数，因此$g$为负，$\alpha$落在0到1之间。较小的$\alpha$对应更强遗忘。原Linear这条公式没有额外的固定下界去夹住$g$。

KDA的输出经过头内RMSNorm和sigmoid输出门，再投影回主干。模型仍保留归一化、残差连接和前馈层，首层使用普通稠密前馈网络，之后采用MoE。MoE让每个token只计算选中的一部分专家；报告中模型约48B总参数、约3B激活参数，前者决定需要存放多少全部权重，后者描述一次计算涉及的规模。[报告第9页](https://github.com/MoonshotAI/Kimi-Linear/blob/8c1d85eb6b5f8fcefb15758691b0ce50b0827ce3/tech_report.pdf)、[层实现](https://github.com/fla-org/flash-linear-attention/blob/f0de028bf3a4a6bb7c39f9c9585c4f03a7b72641/fla/layers/kda.py)

## 固定状态会遗失什么

仍用两个键通道，把三个键设为$k_A=[1,0]^\top$、$k_B=[0,1]^\top$和$k_C=(k_A+k_B)/\sqrt2$。如果表里A对应1、B对应2，那么C的读出已经被线性关系确定为$3/\sqrt2$，约2.12。

若现在要求C对应10，状态必须变化。实验用$\beta=1$写入C后，C确实读出10，A和B却变成约6.57和7.57。两行状态无法同时满足这三项互相冲突的线性要求。

真实网络有许多头、许多层和非线性投影，能力远强于这个小例子。但有限状态需要压缩历史，压缩就会带来选择和干扰。Kimi Linear因此采用**三层KDA后接一层全局MLA**的混合安排。MLA保留可按历史位置查询的信息，具体机制见[DeepSeek专题](./deepseek-v3)。这相当于在定长摘要之外周期性地保留细查历史的途径。

该报告的MLA层使用NoPE，即不额外加入显式位置编码。整体模型仍有顺序：KDA按时间更新，因果卷积也区分先后。把输入句子颠倒，读到的状态通常会改变。

## 逐个更新，训练时会不会太慢

逐token递推很适合生成下一个token：只需旧状态和当前输入。不过训练或读入长提示时，逐个执行小矩阵操作会浪费GPU的并行能力。

报告把一段位置分成块。块内的误差依赖写成单位下三角线性系统，用三角求解和较大的矩阵乘法求出整块结果；块与块之间再传状态。这种UT形式与逐步递推描述同一个更新规则。它改变计算的组织方式，状态所能表示的关联关系仍由原公式决定。

“Linear”指这类固定状态注意力核心对长度的计算增长方式。门控、激活和整个模型仍含非线性；完整混合架构也保留全局注意力层，所以超长输入的总计算还含随长度平方增长的部分。完整UT推导放在[原文带读](../papers/kimi-linear)，对应的小矩阵结果可以逐项检查。

## 读训练结果，要先分清是哪一组比较

报告安排了不同层次的实验：

| 问题 | 对照条件 | 能说明的内容 |
|---|---|---|
| 状态更新是否更有表达能力 | 回文、关联检索、独立栈等合成任务 | 在所设任务和训练预算中能否学会规则 |
| 为什么选3比1 | 小规模混合比例与门控消融 | 该尺度的损失和实现成本取舍 |
| 换注意力核心后怎样 | 共用1.4T数据、48B/3B规模及训练设置的MLA、GDN-H、KDA比较 | 较接近控制变量的能力比较 |
| 最终发布模型怎样 | 训练5.7T后的发布结果 | 完整模型的最终表现，包含整套配方 |

3比1消融的验证PPL为5.65，1比1为5.66，7比1为5.70。差异与测试尺度共同构成选型依据。1.4T对照里，KDA多项表现较好，也有其他模型领先的任务：例如base的EvalPlus，GDN-H为63.1、KDA为60.2。附录的5.7T模型与Moonlight比较，总参数还从16B变为48B，不能把所有差距都归因于注意力这一项。

共同训练使用MuonClip等设置。Muon先对梯度动量矩阵进行近似正交化，MuonClip再处理过大的注意力logit；它们优化的是模型权重。KDA在上下文里更新状态，是前向计算的一部分。两者都出现“更新”，作用对象却不同。优化器历史来自[Moonlight](https://arxiv.org/abs/2502.16982v1)和[K2报告](https://arxiv.org/abs/2507.20534v2)，不把模型得分单独算作某一种优化器的收益。

可以跟着 [K2 的矩阵更新例子](./kimi-k2#被整理的是更新方向)看动量矩阵怎样改变一步参数更新，再看 [K3 的有界遗忘门](./kimi-k3#有界门改变了哪一段计算)怎样改变一次前向里的状态保持率。两处例子各自写出了被更新的量。

后训练继续使用K2配方中的数据子集。SFT先训练较广泛的指令跟随，再安排更集中的推理任务，尤其是数学和代码。随后RL主要使用数学、代码和STEM问题，选题难度要与起始模型相匹配：全会的题很难提供新信号，几乎从不成功的题也很难产生有用比较。

报告还指出，生成训练样本的推理引擎与训练引擎可能使用不同数值精度，导致两边算出的策略概率不完全相同。为减轻这种偏差，训练加入截断重要性采样，并调整KL惩罚和每轮更新量；同时混入高质量、分布较广的监督目标PTX，减少只追少数推理任务时丢掉原有能力的风险。这些是后训练稳定性措施，和KDA状态里的遗忘门处在不同层面。原报告没有给出足以完全重建全部数据、系数和调度的细节。[报告第10页](https://github.com/MoonshotAI/Kimi-Linear/blob/8c1d85eb6b5f8fcefb15758691b0ce50b0827ce3/tech_report.pdf)

## 缓存省多少，取决于序列有多长

一个头64KiB的状态在128个token和100万个token时都一样大。全局MLA的历史缓存却会随长度增长。用$T$表示token数，一个条件账本可以写成：

$$
\begin{aligned}
B_{\mathrm{cache}}={}&
N_{\mathrm{KDA}}H d_kd_v b_s\\
&+N_{\mathrm{MLA}}T d_c b_c\\
&+B_{\mathrm{conv}}+B_{\mathrm{other}}.
\end{aligned}
$$

$N$是对应层数，$H$是KDA每层头数，$b_s$是状态每个数的字节数；$d_c$是所用MLA实现每token保存的元素数，$b_c$是其字节数。还要另算卷积和其他缓存。批量推理时，每条序列都需要自己的这些状态。

实验专门设了一个假想四层网络：3层KDA、每层16头、头宽128、float32状态；1层MLA、每token存512个2字节数。在4096个token时，缓存从四层MLA的16MiB降到7MiB；长度达到1,048,576时，从4GiB降到1GiB加3MiB。这里节省的是列出的缓存项，权重和临时内存另算。

同样配置只读128个token时，混合缓存约3.125MiB，反而大于四层MLA的0.5MiB。固定状态的代价要靠足够长的序列摊薄。“最长上下文可大幅省缓存”和“所有长度都更省”是两个不同判断。[资源实验](../labs/kimi-linear)

## 练习

### 1. 一张三行两列的状态表，键和值各几维？一次查询得到几维？

<details><summary>展开解答</summary>

$d_k=3$、$d_v=2$，键和查询均为3维，写入值和输出均为2维。$S^\top$为$2\times3$，乘3维查询得到2维输出。三个键通道不是三个历史token；历史会累计进同一张状态表。

</details>

### 2. 单位键目前读出2，希望写成6，写入率是0.25。写完读到多少？

<details><summary>展开解答</summary>

读出为$(1-0.25)\times2+0.25\times6=3$。本次只纠正四分之一的差额。只有单位键且$\beta=1$时，这一步才恰好把同键关联改为目标6。

</details>

### 3. 遗忘系数为[0.5,1]，写入率为0，状态怎样变化？

<details><summary>展开解答</summary>

第一行乘0.5，第二行不变；写入率0只关闭纠错。它并没有关闭遗忘。这也是将$\alpha$与$\beta$分开理解的原因。

</details>

### 4. 为什么同一组键值写两次，Delta规则可能不再变，简单累加却继续变？

<details><summary>展开解答</summary>

在单位键、无遗忘、写入率1的条件下，第一次Delta更新已令预测等于目标，第二次误差为零。简单累加不检查预测是否正确，仍再加一次$kv^\top$。若存在遗忘或写入率小于1，第二次Delta更新也可能继续修正。

</details>

### 5. 3比1混合模型能否因此被写成“全部缓存与长度无关”？

<details><summary>展开解答</summary>

KDA状态大小固定，余下全局MLA仍保存随历史增长的信息。因此总缓存包含常数项和$T$的一次项。若层数比例固定，长序列时可接近省掉四分之三的全局缓存，但仍需存放KDA状态、卷积缓存和全部权重等。

</details>

### 6. 5.7T的Kimi Linear比5.7T的Moonlight得分高，能否直接证明KDA优于MLA？

<details><summary>展开解答</summary>

还要控制模型规模与配方。两者激活规模相近，但报告的总参数为48B和16B，其他训练细节也可能不同。这张表展示最终系统表现。研究注意力替换的效果，应先看共用1.4T、同等规模和设置的对照，并逐任务检查结果。

</details>
