---
id: course-mixture-of-experts
title: 一个 token 找几位专家：MoE 的路由、容量与参数账
description: 从六个向量的派发过程理解稀疏专家，核对门权梯度、容量溢出、负载辅助损失，以及总参数与实际计算的区别。
kind: course
part: 第九编 · 现代架构与规模规律
order: 907
prerequisites:
  - id: course-architecture-budgets
    title: 模型变大之前，先把预算和对照算清
    link: ./architecture-budgets
  - id: course-scaling-laws
    title: 参数多一点，还是数据多一点：读懂规模规律
    link: ./scaling-laws
  - id: course-residual-normalization-ffn
    title: 读完上下文以后：残差、归一化与前馈网络
    link: /zh-cn/course/06-transformer/residual-normalization-ffn
  - id: course-training-stability
    title: 训练突然不对劲，先检查哪几个数
    link: /zh-cn/course/08-data-pretraining/training-stability
related:
  - model-deepseek-v3
  - model-qwen3
  - course-multi-token-prediction
  - model-seed-thinking
  - model-seed-adaptive
goals:
  - 按原位置派发并收回专家输出，区分原门权与重新归一化
  - 解释离散选择和连续门权的不同梯度路径
  - 核算容量、溢出、负载统计及辅助损失的分母
  - 分别计算总参数、单个token的参数路径和整个batch触及的专家
code: labs/49-moe-mtp/run.py
sources:
  - title: Switch Transformers
    url: https://arxiv.org/abs/2101.03961v3
    version: v3；40页全文，尤其第5至11页、附录B至F
  - title: Mesh TensorFlow Switch gating
    url: https://github.com/tensorflow/mesh/blob/e6798a2610a2c2f4c4cd236d8214422cb1ecc00a/mesh_tensorflow/transformer/moe.py
    version: e6798a26；容量构造、派发回收及_switch_gating的指定片段
  - title: DeepSeek-V3 Technical Report
    url: https://arxiv.org/abs/2412.19437v2
    version: v2；路由与负载均衡，复用已完成专题阅读
  - title: Qwen3 Technical Report
    url: https://arxiv.org/abs/2505.09388v1
    version: v1；首发MoE架构，复用已完成专题阅读
---

# 一个 token 找几位专家：MoE 的路由、容量与参数账

学习助手读到六个 token，attention 已经把它们变成六行向量。接下来，普通 Transformer 会让每一行经过同一个前馈网络。

如果准备四个不同的前馈网络，每一行只选择其中两个，结果该怎么算？四套权重是不是只需要保存两套？如果大部分行都选同一个网络，剩下几个还能帮上忙吗？

这种按输入选择少量网络的做法叫**混合专家**，英文 Mixture of Experts，简称 MoE。这里的“专家”首先指有自己参数的子网络。它不天然等于数学老师、语文老师；是否出现某种可解释分工，需要另外研究。

## 先算两位专家的回答

暂时只有一行输入。一个小网络给四个专家的分数做 softmax，得到

$$
p=(0.5, 0.3, 0.15, 0.05).
$$

选择概率最高的两位，称为 Top-2。假设它们的输出分别为

$$
F_0(x)=(2,0),\qquad F_1(x)=(0,4).
$$

保留原概率作权重，专家分支输出是

$$
u=0.5(2,0)+0.3(0,4)=(1,1.2).
$$

两个权重的和为 0.8。它们没加到 1，并不意味着计算一定错了：剩下两位专家被省略，原始权重仍然保留。

也可以把选中的两个权重重新归一化：

$$
\begin{aligned}
\widetilde p_0&=\frac{0.5}{0.8}=0.625,\\
\widetilde p_1&=\frac{0.3}{0.8}=0.375.
\end{aligned}
$$

这样得到 $\widetilde u=(1.25,1.5)$。两种定义都能写成程序，但输出、梯度和适合的训练方式已经不同。看一份 MoE 配置，只知道“选两个专家”还不够，还要看权重从哪里来、是否重新归一化、是否另乘缩放因子。

## 路由器看见什么，输出什么

把一批 token 的表示记为 $X\in\mathbb R^{B\times T\times d}$。$B$ 是序列条数，$T$ 是长度，$d$ 是每行表示的宽度。先假定没有 padding，把前两维展平，得到 $X\in\mathbb R^{S\times d}$，其中 $S=BT$。

**路由器**就是决定输入去哪些专家的模块。本章用最简单的线性投影：

$$
Z=XW_r,\qquad W_r\in\mathbb R^{d\times E}.
$$

$E$ 是专家总数。$Z$ 的每一行有 $E$ 个分数，softmax 在这一行的所有专家间计算：

$$
p_{s,e}=\frac{\exp z_{s,e}}
{\sum_{j=0}^{E-1}\exp z_{s,j}}.
$$

再为第 $s$ 行选出 $k$ 个专家编号，组成集合 $A_s$。每位专家在本章都是一个无偏置的两层网络：

$$
\begin{aligned}
F_e(x)&=\operatorname{ReLU}(xW_{1,e})W_{2,e},\\
W_{1,e}&\in\mathbb R^{d\times m},\\
W_{2,e}&\in\mathbb R^{m\times d}.
\end{aligned}
$$

$m$ 是中间层宽度。沿用残差结构，最终输出为

$$
y_s=x_s+\sum_{e\in A_s}g_{s,e}F_e(x_s).
$$

$g$ 是实际采用的门权，可以是原始 $p$，也可以是明确说明过的其他定义。路由器、专家和输出的维度分别为：

|对象|形状|每一行表示什么|
|---|---|---|
|输入 $X$|`[S,d]`|一个有效 token 的表示|
|分数与概率|`[S,E]`|这个 token 对全部专家的分数或权重|
|选中编号与门权|`[S,k]`|这个 token 实际使用的专家|
|某专家收到的输入|`[S_e,d]`|被派给这位专家的那些行|
|收回后的输出|`[S,d]`|恢复到原 token 顺序的结果|

有 padding 时，$S$ 应指真正参与路由的有效行数。把 PAD 也派给专家，会同时改变负载统计、容量与辅助损失的分母。

## 真正的派发与“先全部算完”有什么区别

给六行输入和一个初始为单位矩阵的 router，分数恰好就是输入本身：

```text
行0：[3, 1, 0, -1] → 专家0、1
行1：[2, 0, 1, -1] → 专家0、2
行2：[2, 1, 0, -1] → 专家0、1
行3：[0, 3, 1, -1] → 专家1、2
行4：[1, 2, 0, -1] → 专家1、0
行5：[0, 1, 3, -1] → 专家2、1
```

专家 0 收到行 0、1、2、4；专家 1 收到行 0、2、3、4、5；专家 2 收到行 1、3、5；专家 3 没收到任何行。

算完以后，还要按原行号放回去。一行被派给两位专家，所以要**累加**两个结果，不能用第二个结果覆盖第一个。

下面是一段可以独立运行的例子。参数只是固定的小数，没有经过训练。

```python
import torch

torch.set_num_threads(1)
dtype = torch.float64
x = torch.tensor([[3,1,0,-1], [2,0,1,-1], [2,1,0,-1],
                  [0,3,1,-1], [1,2,0,-1], [0,1,3,-1]], dtype=dtype)
router = torch.eye(4, dtype=dtype)
a = torch.tensor([[1,2,3], [2,1,2], [1,3,1], [.5,.5,.5]], dtype=dtype)
b = torch.tensor([[1,-1,2,0], [0,1,1,-2], [2,0,-1,1]], dtype=dtype)
w1 = torch.stack([(e + 1) / 10 * a for e in range(4)])
w2 = torch.stack([(e + 1) / 20 * b for e in range(4)])

p = torch.softmax(x @ router, dim=-1)
# 同分时保留较小编号，避免依赖未约定的topk同分顺序。
ids = torch.argsort(p, dim=-1, descending=True, stable=True)[:, :2]
branch = torch.zeros_like(x)
for e in range(4):
    rows = (ids == e).any(dim=1).nonzero(as_tuple=True)[0]
    if rows.numel() == 0:
        continue
    expert_y = torch.relu(x[rows] @ w1[e]) @ w2[e]
    branch = branch.index_add(0, rows, expert_y * p[rows, e, None])
y = x + branch
print(ids.tolist())
print([round(v, 6) for v in y[0].tolist()])
```

最后一行打印：

```text
[3.1633, 1.012808, 0.03202, -1.01601]
```

另一种写法是先为六行计算全部四位专家，再把没选中的结果乘零。它能得到同样答案，适合检查数学实现；但专家计算从 12 行变成了 24 行，省算量的目的已经丢了。

Lab49 同时实现这两条路径，并用不依赖 Torch 的逐行标量程序复算。正式结果中，四种门权/容量配置的输出差异不超过 $4.5\times10^{-16}$，全输入与参数梯度差异不超过 $1.2\times10^{-16}$。这些数是在检查两个实现是否相符，不是比较语言能力。

把一个输入复制给两位专家，和把它交给一位专家再走一条公共路径，返回时都可能收到两份数。对照[Llama 4 的路由计算](/zh-cn/models/llama-4#_2-路由器怎样把一个向量送进专家)和[派发实验](/zh-cn/labs/llama-routing#_1-先选专家-再把输入缩放)，在每条路径旁写明谁决定它是否执行，以及权重在哪里乘进去。

## 参数更多，不等于每个 token 都用更多参数

仍取 $d=4,m=3,E=4$。每位专家有

$$
dm+md=2dm=24
$$

个参数；router 有 $dE=16$ 个。因此本模块一共

$$
\begin{aligned}
N_{\rm total}&=dE+E(2dm)\\
&=16+96=112.
\end{aligned}
$$

单个 token 选择一位或两位专家时，经过的权重分别是

$$
N_{\rm path}=dE+k(2dm),
$$

即 40 或 64 个。这个数只是本模块的路径计数，没有包括 attention、embedding、归一化和其他层。

它也不是应该分配的权重内存。四位专家依然有可能被之后的输入选中，单进程通常仍需保存全部 112 个参数。float64 下仅这些权重占 $112\times8=896$ 字节；反向梯度、优化器状态、激活和框架开销还要另算。

整个 batch 又是第三种统计。上面的每行最多选两位，但六行合起来使用了三位不同专家。说“每 token 激活两个”不能推出“整个 batch 只访问两个”。真实多卡系统还要把输入发到保存相应专家的设备，再把结果送回来；通信和队伍长短可能成为瓶颈。

现代报告里的“总参数”和“激活参数”通常按完整模型统计。换了共享专家、门控 FFN 或 bias 后，公式也要跟着改，不能直接把这里的 112 套上去。

## 离散选择和连续门权分别怎样求梯度

TopK 的编号会突然改变。两个专家分数交换大小时，被选集合可能从一组跳到另一组。普通自动求导不会对“编号跳过去了”这件事给出一个平滑导数。

但在选中集合不变的一小段范围内，门权仍是连续函数。以 Top1 为例，选中专家为 $a$：

$$
u=p_aF_a(x).
$$

暂时固定输入和专家输出，只看 router 分数 $z_j$ 的变化：

$$
\frac{\partial u}{\partial z_j}
=F_a(x)\,p_a(\mathbf1[j=a]-p_j).
$$

$\mathbf1[j=a]$ 在两者相等时为 1，否则为 0。即使 $j$ 对应未选中的专家，$p_j$ 仍在 softmax 分母里，因此其 router 分数也可能收到梯度。**未选专家的 FFN 没有这次主损失梯度，不代表相应的 router 列也没有梯度。**

如果把唯一选中门权重归一化成 $p_a/p_a=1$，专家分支变成 $u=F_a(x)$。在编号不变、也没有其他辅助目标时，主损失到 router 的这条连续路径消失了。Switch 的 Top1 保留原门权，正是不能随手把这一步“简化”的例子。[原文第5至8页](https://arxiv.org/pdf/2101.03961v3#page=5)

Lab49 用 $L=\sum y^2/(S d)$ 暴露这些梯度，分母为 24。它不是要训练有用模型的任务。固定输入下，原门权的 router 梯度最大绝对值约 0.127159；唯一门权重归一化后约为 $1.6\times10^{-18}$，处于浮点零的量级。

梯度差分检查也有前提：扰动前后必须保持 TopK 集合不变，并且避开 ReLU 的零点。本实验对这些条件逐项检查，再对 136 个输入及参数坐标做独立中心差分。选中编号变了时，不能用“差分和自动求导不一致”直接宣布程序有 bug。

门和专家可以读不同宽度的向量。把两份发给专家的数据压成完全相同的两个数，门还能将它们送往不同专家吗？可以沿 [Nemotron 的四维例子](../../models/nemotron-latent-width#who-routes)逐行计算。

## 一个专家只能收两行时

把 Top2 改为 Top1，六行的目的地是

```text
[0, 0, 0, 1, 1, 2]
```

假设每位专家最多接收 $C=2$ 行，这个上限叫**容量**。按输入行的顺序排队，分配如下：

|输入行|专家|在该专家队伍中的位置|是否接收|
|---|---|---|---|
|0|0|0|是|
|1|0|1|是|
|2|0|2|否|
|3|1|0|是|
|4|1|1|是|
|5|2|0|是|

位置从 0 开始，所以接收条件是 `slot < C`。行 2 溢出了，它的专家分支为零，残差仍输出 $y_2=x_2$。本例没有从序列删掉这个 token，也没有删除它的训练标签。

```python
expert_ids = [0, 0, 0, 1, 1, 2]
capacity = 2
seen = [0, 0, 0, 0]
accepted = []
for row, expert in enumerate(expert_ids):
    slot = seen[expert]       # 先记录此前已经来了几行
    seen[expert] += 1
    if slot < capacity:
        accepted.append(row)
print(accepted)               # [0, 1, 3, 4, 5]
```

如果先加一再比较 `<2`，每个队伍的第一行编号变成 1，第二行就会错误地被拒绝，最后只剩三行被接收。Switch 的固定官方代码使用排除当前项的累计和，即 `exclusive=True`，来生成从 0 起的 slot；论文伪代码没有完整展示这个参数，照搬示意代码前需要核实。[固定实现](https://github.com/tensorflow/mesh/blob/e6798a2610a2c2f4c4cd236d8214422cb1ecc00a/mesh_tensorflow/transformer/moe.py#L1403-L1412)

容量常从本地路由组大小 $S$、专家数 $E$ 和容量因子 $c$ 算起：先考虑 $cS/E$，再按实现规定取整、设最小值或上限。这里还要核对 $S$ 怎样计数。Lab49先取出有效行；Switch的这份固定实现则用张量的物理 `group_size` 构造容量，之后才处理无效位置，因此有padding时，它不一定等于有效token数。不是所有程序都向上取整，也不能拿全局训练batch的token数去算一个小路由组的容量。[容量构造源码](https://github.com/tensorflow/mesh/blob/e6798a2610a2c2f4c4cd236d8214422cb1ecc00a/mesh_tensorflow/transformer/moe.py#L384-L394)

容量越大通常需要更多缓冲与计算，容量太小则可能频繁跳过专家。改成不丢弃、重新派给下一位专家、限制跨设备路由，都是另外的设计，需要检查各自的代价。不能仅凭丢弃数更少就断言质量一定更好；Switch 附录中的重派尝试就没有得到预期收益。

### 把六行倒过来，谁会被挤出去？ {#which-row-overflows}

先把每行的原编号写在纸上。现在按 5、4、3、2、1、0 的顺序派发，仍然只选第一名。专家 0 收到的是原行 2、1、0。两个名额给了 2 和 1，溢出的是原行 0。派发完再按编号把输出放回去，变化发生在原行 0 和 2。两次的接收负载都是 `[2,2,1,0]`。

六行一共能排成 $6!=720$ 种顺序。只看去专家 0 的三行，任何一行都有三分之一的机会排在最后。用下列程序只数谁溢出，不计算专家网络。

```python
from collections import Counter
from itertools import permutations

destinations = [0, 0, 0, 1, 1, 2]
drops = Counter()
for order in permutations(range(6)):
    used = [0] * 4
    for original in order:
        e = destinations[original]
        if used[e] == 2:
            drops[original] += 1
        else:
            used[e] += 1
print(sorted(drops.items()))
assert drops == {0: 240, 1: 240, 2: 240}
```

用 Lab49 的固定小网络真正跑完这 720 种顺序，每次都把输出恢复到原顺序，再计算前面定义的平方均值。结果可以按溢出的原行归为三类。

| 溢出原行 | 排列数 | 主损失 |
| --- | ---: | ---: |
| 0 | 240 | 2.419196 |
| 1 | 240 | 2.436191 |
| 2 | 240 | 2.436980 |

只看每个专家收了几行，分不出这三种情况。要解释损失差异，还得保留哪一行少了专家分支。这个例子只交换已经送到路由器的向量，没把原文倒过来重新做注意力。

## 辅助损失到底在均衡什么

如果所有输入都挤向专家 0，其他专家长期没有学习机会，也可能浪费设备。Switch 增加了一项鼓励均衡的辅助损失。

先只讨论 Top1、一个含 $S$ 个有效 token 的路由组。定义

$$
\begin{aligned}
f_e&=\frac1S\sum_s\mathbf1[\arg\max_j p_{s,j}=e],\\
P_e&=\frac1S\sum_s p_{s,e},\\
L_{\rm aux}&=\alpha E\sum_e f_eP_e.
\end{aligned}
$$

$f_e$ 是实际选中该专家的比例，$P_e$ 是给该专家的平均概率，$\alpha$ 控制这项辅助目标的权重。这里的 $f$ 按容量过滤**之前**统计，不用接收成功的行数偷偷替换它。

为什么同时出现两个量？只算离散选中次数，普通反传没有连续路径；概率 $P_e$ 能提供可微的部分。在当前选中集合固定时，$f_e$ 作为常量参与这一小步的梯度。对第 $s$ 行第 $j$ 个分数，

$$
\frac{\partial L_{\rm aux}}{\partial z_{s,j}}
=\frac{\alpha E}{S}p_{s,j}
\left(f_j-\sum_e f_ep_{s,e}\right).
$$

这来自 softmax 导数：先对第 $s$ 行的概率 $p_{s,e}$ 求导，得到 $\alpha E f_e/S$，再乘 $p_{s,e}(\mathbf1[e=j]-p_{s,j})$ 并对 $e$ 求和。它会给负载较高的专家相应压力，但它本身不是模型回答质量，也不是一个能严格排列所有失衡情况的刻度。

还有一个容易漏的条件：在哪些 token 上计算 $f$ 和 $P$？Lab49 全六行作一组时得到约 `0.01417643`；把前三行、后三行各算一次再平均，得到约 `0.02347010`。两个组里的负载状况不同，而公式含有两个均值的乘积，因此它们不是简单的样本加权关系。

普通主损失的有效目标加权能恢复大 batch 的梯度，不代表所有路由统计和容量操作也能自动恢复。拆分路由组可能已经改变了前向派发本身。

<details>
<summary>深入一点：为什么不把这个辅助数值当绝对均衡指标</summary>

取四个 token，其中两行概率是 `[.260,.222,.259,.259]`，另两行是 `[.222,.260,.259,.259]`。每行最大值都唯一，实际负载比例是

$$
\begin{aligned}
f&=(.5,.5,0,0),\\
P&=(.241,.241,.259,.259).
\end{aligned}
$$

于是 $E\sum f_eP_e=4\times.241=.964$。另一方面，若四行分别把 `[.253,.249,.249,.249]` 的最大项放在不同专家上，便有 $f=P=(.25,.25,.25,.25)$，数值为 1。

前者更不均匀，辅助数值却更低。这个同样四行的反例说明，不能把“减小该辅助项”说成“对所有情况严格减小失衡”。它不否定该目标在实际训练中有用；应该同时看负载、溢出率、主损失和任务表现。

</details>

### 把辅助系数改成零，能发现什么？ {#change-router-alpha}

上面两个数采用 $\alpha=0.01$。假如程序在计算整组损失时读了配置，分成两组时却忘了传这个系数，函数恰好也默认用 0.01。只跑默认例子，你能发现差别吗？

实验包保留了早期的 v1 程序和修正后的 v2 程序。固定同一批概率，把传给报告程序的系数换成三个值，分别计算整组结果与两个三行小组的平均值。

| 系数 | 整组，两版相同 | v1 分组平均 | v2 分组平均 |
| ---: | ---: | ---: | ---: |
| 0 | 0 | 0.02347010 | 0 |
| 0.01 | 0.01417643 | 0.02347010 | 0.02347010 |
| 0.03 | 0.04252928 | 0.02347010 | 0.07041031 |

可以先算出两条检查规则。固定概率和分组，系数归零时结果也应归零，系数变成三倍时结果也应变成三倍。早期程序在分组时沿用了函数默认值，所以这一列始终没有动。当前程序把同一个系数传给两组。修正之后，整组与分组平均仍然可以不同，原因才是前面讲的统计范围不同。

打开 `labs/49-moe-mtp/run.py`，在 `moe_report` 中查找 `grouped`。要看早期写法，在同一个实验包的 `research/reading/moe-mtp-repair-before/labs/49-moe-mtp/run.py` 查同一行。随包的两份原报告都用 0.01，表中另外两行是专门改配置后重算的。

其他模型可能采用反馈式路由偏置：发现某专家拥挤，就在以后选择时降低它的吸引力。DeepSeek-V3 的偏置参与选择，而合并门权仍根据原始分数计算；其“无辅助损失”负载均衡说法也不能扩大成整个模型完全没有序列辅助项。Qwen3 首发的路由专家与共享专家配置又不同。先辨认实现中的四件事：**选谁、怎样加权、在哪里统计、怎样调整**，再比较名称。

## 怎样运行和解读这个实验

从[第九编 CPU 实验包](/labs/architecture-experiments/architecture-experiments.zip)解压后包含 `labs` 的目录运行：

```bash
python -X utf8 labs/49-moe-mtp/check_examples.py
python -X utf8 labs/49-moe-mtp/run.py
python -X utf8 labs/49-moe-mtp/verify_saved.py
```

第一条检查派发、容量、标签、梯度和错误对照；第二条只打印当前机制结果；第三条用标准库独立复算已经保存的正式结果，包括全部参数的中心差分。保存自己的输出可给主程序添加 `--output 一个新的目录`，目录已存在时会拒绝覆盖。

这不是 Switch 的缩小训练复现。原论文主实验采用 T5 式编码器—解码器和文本片段破坏目标，速度比较还有 TPU、容量、任务与质量门槛条件。本例只检查机制，不产生训练曲线，也不能用几百字节的手算权重推断真实框架内存或 GPU 吞吐。

如果结果不对，先看形状和行号。常见错误包括收回时覆盖而非相加；把未选专家 FFN 和 router 的梯度混为一谈；把 padding 算进负载；队伍编号从 1 开始却仍用 `<C`；或者在差分时刚好跨过 TopK 边界。完整程序会检查有限数、维度、合法 $k$ 与容量条件。

[混元Large专题](/zh-cn/models/hunyuan-large#capacity-order)进一步区分报告回收、发布容量和自回归分配顺序；[Lab145](/zh-cn/labs/expert-cache)可运行完整缩小实验。

[A13B专题](/zh-cn/models/hunyuan-a13b)进一步比较无丢弃TopK与依赖整组容量的分配；[Lab146](/zh-cn/labs/mode-boundaries#model-contract)给出原创因果路由和辅助损失检查。

## 练习

### 1. 一层 MoE 到底有多少参数

无偏置的 $d=4,m=3,E=4$ 模块采用 Top2。计算总参数、单 token 的参数路径，以及 float64 权重字节数。它能否只保存被当前 token 选中的参数？

<details>
<summary>查看解答</summary>

router 为 $4\times4=16$，每位专家为 $4\times3+3\times4=24$，全部 $16+4\times24=112$。单 token 路径为 $16+2\times24=64$。全部权重为 $112\times8=896$ 字节。

下一 token 可能选到其他专家，所以单进程通常仍保存全部专家；若分放多卡，则需另算通信与每卡权重。896 也没有包括梯度、优化器、激活和框架内存。

</details>

### 2. 两种门权只是写法不同吗

概率为 `[.5,.3,.15,.05]`，前两位专家输出 `(2,0)`、`(0,4)`。分别用原权重和重归一化权重求输出。

<details>
<summary>查看解答</summary>

原权重输出是 $(1,1.2)$。重归一化后权重为 $.625,.375$，输出是 $(1.25,1.5)$。这是专家分支的值；若有残差，两种结果都还要加上输入 $x$。输出不相同，梯度也会不同，不能把其中一种无说明地换成另一种。

</details>

### 3. 容量 2 为什么只保留五行

Top1 目的地为 `[0,0,0,1,1,2]`，按输入顺序接收。列出 slot、保留的行号与各专家最终负载。

<details>
<summary>查看解答</summary>

slot 为 `[0,1,2,0,1,0]`。满足 `<2` 的行是 `[0,1,3,4,5]`，负载是 `[2,2,1,0]`。行 2 溢出但保留残差。若错用 `[1,2,3,1,2,1]` 再比较 `<2`，仅保留行 0、3、5，说明容量边界必须与编号起点一致。

</details>

### 4. Top1 为什么不必失去路由学习

选中专家 $a$ 的集合保持不变时，比较门权 $p_a$ 与 $p_a/p_a$ 的主损失梯度路径。

<details>
<summary>查看解答</summary>

$p_a$ 随全部 router 分数变化，导数为 $p_a(\mathbf1[j=a]-p_j)$，专家输出因此把主损失梯度传回 router。$p_a/p_a=1$ 在该区域是常数，这条路径为零。辅助目标仍可能给 router 梯度，输入也仍可通过专家与残差接收梯度。不能据此把所有 Top1 方法说成不可训练。

</details>

### 5. 分组平均为什么不能恢复全局辅助项

两个等大的路由组、两位专家。第一组的 $f=(1,0),P=(.9,.1)$，第二组的 $f=(0,1),P=(.1,.9)$。取 $\alpha=1$，分别计算全局辅助项与组内辅助项的平均。

<details>
<summary>查看解答</summary>

全局 $f=P=(.5,.5)$，所以 $2\sum f_eP_e=1$。每个组单独计算都是 $2\times.9=1.8$，平均仍为 1.8。

这里先平均 $f,P$ 再相乘，与先相乘再平均不是同一运算。即使两个组样本数一样，也不能靠简单加权使两种统计相等。容量若按组执行，还可能连前向接收结果都改变。

</details>

### 6. 数值相同就能证明更快吗

六个 token 各选两位专家。实际派发计算了 12 行专家输入；参考程序为每个 token 计算四位专家，再把未选输出乘零。两个程序结果一致，可以得出什么结论？

<details>
<summary>查看解答</summary>

可以说它们在相同参数、门权和选择规则下实现了同一数学输出，若梯度也核对一致，还支持反传实现相符。参考程序计算了 24 行专家输入，结果一致不说明它省计算。

即使实际派发少算了一半专家行，也不能立即写“墙钟快两倍”：小矩阵效率、索引开销、padding、通信和设备利用率都会影响时间。必须另有规定硬件、批量与实现条件的测量，才能报告速度。

</details>


## 延伸：对照早期Mixtral的输出门

[Mixtral带读](/zh-cn/papers/mixtral)把八选二权重、共享模块、驻留参数与激活参数逐项算开。[Top2交互](/zh-cn/papers/mixtral#mistral-router)可以直接比较漏掉归一的输出，再用[抽屉标签实验](/zh-cn/labs/label-window)设计dense容量与稀疏专家对照。


## 延伸：组内最高单项不一定决定入选组

[Mistral通用原文带读](/zh-cn/papers/mistral-general)用(0.40,0.01)与(0.30,0.29)说明按组内top2之和选组为何得到第二组，并单独加回共享分支。[修订单实验](/zh-cn/labs/revision-ledger)给出8路专家、top2、1共享的单卡设计，把全库443392参数和单token所涉148480参数分开；尚未训练，不预先把某个分支叫作“撤销专家”。
