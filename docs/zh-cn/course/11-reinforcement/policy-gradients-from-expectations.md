---
id: course-policy-gradients-from-expectations
title: 分数怎样产生梯度：从两种选择到整段回答
description: 从有限求和推导score-function，逐项解释log概率、轨迹梯度与reward-to-go，再用3参数概率树对照独立解析解、实际更新和保存恢复。
kind: course
part: 第十一编 · 强化学习与推理模型
order: 1102
prerequisites:
  - id: course-learning-from-scores
    title: 只给分数，没有标准回答，模型怎样学
    link: /zh-cn/course/11-reinforcement/learning-from-scores
  - id: course-derivatives-gradients
    title: 导数与梯度：动一点参数，结果会怎样变
    link: /zh-cn/course/03-math-ml/derivatives-and-gradients
  - id: course-torch-autograd
    title: 自动求导：让手算的链式法则变成可检查的程序
    link: /zh-cn/course/04-neural-networks/autograd
related:
  - model-glm45
  - paper-glm45
  - lab-glm45-reward-gradients
  - course-probability-from-counts
  - course-learning-from-a-teacher
  - course-preferences-reward-models
goals:
  - 从有限动作的期望求和推导策略梯度并说明适用条件
  - 解释log概率的导数怎样通过神经网络反向传播
  - 把单步推导扩到轨迹并解释延迟奖励
  - 用因果性推导reward-to-go，区分期望与有限样本
  - 核对实际参数更新、独立差分、回合归一化与保存恢复
code: labs/58-policy-gradient-tree/run_lab.py
sources:
  - title: Simple Statistical Gradient-Following Algorithms for Connectionist Reinforcement Learning
    url: https://link.springer.com/article/10.1007/BF00992696
    version: 1992，§4–5、§7、附录A；原文28页
  - title: Spinning Up：Intro to Policy Optimization
    url: https://github.com/openai/spinningup/blob/038665d62d569055401d91856abb287263096178/docs/spinningup/rl_intro3.rst
    version: 固定提交038665d62d569055401d91856abb287263096178；有限轨迹、log-derivative与reward-to-go
  - title: Lab58：评分怎样改变动作概率
    url: https://github.com/DocJlm/llm-from-zero/tree/main/labs/58-policy-gradient-tree
    version: cpu-formal-v1；3参数概率树，3配方各2次SGD，输入与输出独立保存
---

<script setup>
import SharedLogits from '../../../.vitepress/theme/components/SharedLogits.vue'
</script>

# 分数怎样产生梯度：从两种选择到整段回答

评分器只告诉模型：“这次拿了3分。”它没有告诉模型哪个权重该增加，也没有提供一段可以逐字照着学习的答案。

梯度从哪里来？答案藏在模型自己的选择概率里。模型知道这次动作原本有多大概率，也知道改变参数会怎样改变这个概率。把这项信息与反馈结合，就能构造一个更新方向。

先沿用上一章的二选一：A得3分，B得1分。等这两项算明白，再把A、B扩成整段回答。这样，每次出现求和号，都有一张可以逐项检查的表与它对应。

下载[第十一编 CPU 实验包](/labs/reinforcement-experiments/reinforcement-experiments.zip)，解压后从包含 `labs` 的目录运行。Lab58 保留了三种更新的逐步记录，可以从第一步的检查点重算第二步。

## 我们想提高的是哪一个函数

用 $\theta$ 表示模型参数，用 $\pi_\theta(a)$ 表示它选择动作 $a$ 的概率。暂时只有一个固定问题，先省略条件里的状态。奖励函数 $R(a)$ 给A记3分、给B记1分。

期望奖励就是：

$$
J(\theta)=\pi_\theta(A)R(A)+\pi_\theta(B)R(B).
$$

如果有更多动作，把两项改成有限求和即可：

$$
J(\theta)=\sum_a\pi_\theta(a)R(a).
$$

这里先固定评分规则。一个动作确定后，它拿多少分不再直接随模型参数变化。因此求导时：

$$
\nabla_\theta J(\theta)
=\sum_a R(a)\nabla_\theta\pi_\theta(a).
$$

这已经是正确的梯度，但还不方便用于真实模型：它要求把所有动作的奖励都列出来。两个候选没问题，所有可能回答就做不到了。

我们需要把这个有限求和改写成一种可以靠抽样估计的形式。

## log只是帮我们把权重写出来

对任意正数 $x$，$\log x$ 的导数是 $1/x$。结合链式法则：

$$
\nabla_\theta\log\pi_\theta(a)
=\frac{\nabla_\theta\pi_\theta(a)}{\pi_\theta(a)}.
$$

把分母移到另一边：

$$
\nabla_\theta\pi_\theta(a)
=\pi_\theta(a)\nabla_\theta\log\pi_\theta(a).
$$

代回上一节的式子：

$$
\begin{aligned}
\nabla_\theta J(\theta)
&=\sum_a\pi_\theta(a)
\left[R(a)\nabla_\theta\log\pi_\theta(a)\right]\\
&=\mathbb E_{a\sim\pi_\theta}
\left[R(a)\nabla_\theta\log\pi_\theta(a)\right].
\end{aligned}
$$

最后一行没有换一个问题，只是给“按各动作概率加权的和”换了个名字：期望。$a\sim\pi_\theta$ 表示动作按当前策略抽取；$\mathbb E$ 表示对这个随机过程取平均。

`score function`指的就是 $\nabla_\theta\log\pi_\theta(a)$，即**这个动作的log概率对参数的导数**。这里的`score`是统计学里的术语，和外部评分器给的奖励 $R(a)$ 不是同一个东西。一个来自模型的概率，一个来自任务反馈。

如果每次按当前策略独立抽取动作，那么多次计算 $R(a)\nabla\log\pi(a)$ 并平均，就得到真实梯度的一个估计。它不必对“答对得1分、答错得0分”的判断规则求导。

这一步有边界。我们用了固定的有限动作集合、可微且为正的动作概率，以及固定动作后不再直接依赖 $\theta$ 的奖励。固定词表的普通softmax适合这个入门推导；如果奖励含直接依赖当前参数的项，或者解码规则把一批动作的概率硬设成零，需要重新检查对应条件。

## 把每一项算成数字

让A对应 $a=1$，B对应 $a=0$，并用一个logit $z$ 控制A的概率：

$$
\begin{gathered}
p=\operatorname{sigmoid}(z),\\
\pi_z(a)=p^a(1-p)^{1-a}.
\end{gathered}
$$

代入0和1就能验证：$a=1$时是 $p$，$a=0$时是 $1-p$。取log后：

$$
\log\pi_z(a)=a\log p+(1-a)\log(1-p).
$$

再对z求导。由于 $dp/dz=p(1-p)$，得到：

$$
\begin{aligned}
\frac{d\log\pi_z(a)}{dz}
&=\left(\frac ap-\frac{1-a}{1-p}\right)p(1-p)\\
&=a-p.
\end{aligned}
$$

于是上一章那张更新表就有了来历：奖励乘上 $(a-p)$。

| 动作 | 概率 | 奖励R | score：a-p | 一次估计R(a-p) |
|---|---:|---:|---:|---:|
| A，a=1 | 1/4 | 3 | 3/4 | 9/4 |
| B，a=0 | 3/4 | 1 | -1/4 | -1/4 |

平均估计为：

$$
\frac14\times\frac94+
\frac34\times\left(-\frac14\right)=\frac38.
$$

直接对真实期望 $J=1+2p$ 求导，也得到：

$$
\frac{dJ}{dz}=2p(1-p)=\frac38.
$$

两种算法走了不同的路，最后碰到了同一个数。一种先算整体期望再求导；另一种对可能发生的每个样本计算更新，再按概率平均。

可以用几行分数运算核对：

```python
from fractions import Fraction as F

p = F(1, 4)
events = [(1, p, 3), (0, 1 - p, 1)]
estimated_gradient_mean = sum(
    probability * reward * (action - p)
    for action, probability, reward in events
)
direct_gradient = 2 * p * (1 - p)

assert estimated_gradient_mean == direct_gradient == F(3, 8)
print("两种算法都得到：", estimated_gradient_mean)
```

这段程序枚举两种事件，输出精确梯度3/8。它没有随机抽样，更没有证明任意一小批随机样本都恰好给出3/8。**无偏说的是估计量的期望等于真实量；一次估计仍可能偏得很远。**

## 换成词表，反向传播还在

一个真实模型通常输出很多个logit，再经softmax得到各token概率。若这次选中动作 $a$，第 $j$ 个logit的导数为：

$$
\frac{\partial\log\pi(a)}{\partial z_j}
=\mathbf1\{j=a\}-\pi(j).
$$

$\mathbf1\{j=a\}$ 在选中的位置等于1，其余位置等于0。它与前面分类、交叉熵里见过的导数是同一家人，只是这里用奖励决定一次样本的权重，并以提高回报为目标。

从logits到Transformer参数，还要继续用链式法则反向传播。强化学习不需要对一个离散的判分结果求导，却仍然可以大量使用自动求导。说“用了奖励，所以不需要反向传播”会把这两件事混在一起。

对于某个已经选中的token，反传的是“它在当前模型下的log概率”，不是对token编号本身求导。抽到编号123并不意味着把123当作一个连续变量，尝试改成123.01。

### 选中 A 得了正分，它的原始分数为什么反而下降？ {#one-shared-weight}

先猜一次。模型刚选了 A，拿到 3 分。更新一次以后，A 的概率从 28.57% 升到 30.05%，它送进 softmax 的原始分数却从 0.6931 降到 0.5646。两个数能同时算对吗？

把模型缩到只有一个可以调的数 $w$。A、B、C 的原始分数依次是 $w,2w,0$。调小 $w$ 时，A 降一点，B 会降两倍，C 保持原值。**概率还取决于另外两个候选。**

从 $w=\ln 2$ 出发。三个分数取指数得到 2、4、1，除以总和 7，概率就是 $2/7,4/7,1/7$。这次已经选定 A。按上面的公式，A 的 log 概率对三个原始分数的导数分别为 $5/7,-4/7,-1/7$。接下来要沿每条路回到同一个 $w$。

| 从哪一项往回算 | 这一项对 $w$ 的导数 | 乘起来，对最终导数贡献多少 |
| --- | ---: | ---: |
| A | 1 | $5/7$ |
| B | 2 | $-8/7$ |
| C | 0 | 0 |

三项相加得到 $-3/7$。乘上奖励 3，更新方向是 $-9/7$。学习率取 0.1，先算 $w_{\rm new}=\ln 2-0.1\times 9/7\approx0.5646$，保留完整精度再代入，A 的概率为

$$
\frac{e^{w_{\rm new}}}{e^{w_{\rm new}}+e^{2w_{\rm new}}+1}
\approx 0.300544.
$$

<SharedLogits />

试两次。保持奖励为 3，把选中的词改为 C。它的原始分数始终是 0，概率也能上升。再把起点改为 0，选回 A。此时三项贡献恰好抵消，奖励再高也推不动这一步。可以自己验算，A 的概率还能写成 $1/(e^{-w}+1+e^w)$，当 $w=0$ 时分母最小。

这里每次只看一个已选动作怎样影响一次更新。要判断策略的平均方向，还得知道另外两个动作的奖励，并按各自的采样概率加权。

## 自动求导用的loss，为什么不等于模型的表现

给定一批已经采好的动作和奖励，可以写一个标量：

$$
\mathcal L(\theta)
=-\frac1N\sum_{i=1}^N R_i\log\pi_\theta(a_i).
$$

$N$ 是样本数，$a_i$ 和 $R_i$ 是这份固定数据。对它作梯度下降，方向就是提高期望奖励所需的样本梯度。负号用来把“最大化回报”转成优化器常用的“最小化loss”。

但 $\mathcal L$ 的数值不是 $J$。它是为自动求导构造的目标，不能把2.0的loss读成平均得了2分，也不能因为它不断下降就宣布任务能力不断提高。

还有一个时间条件：动作是由采样时的策略产生的。刚拿这批数据算第一步时，当前参数与采样参数一致；更新后，若继续在同一批数据上不停算这个普通loss，旧动作的分布并不会自动变成新策略的分布。后面讲重要性比率与PPO，就是要处理这种区别，不能直接把同一批回答当普通监督训练数据反复优化。

奖励在这份loss中应当是固定权重。比如评分器用另一个网络得出了一个数，更新策略时不要顺着这个数无意中把评分器也一起改掉。否则程序在求另一个目标的梯度，与刚才的推导不再对应。

## 一段回答的概率，来自每一步条件概率相乘

回到上一章的两步树，概率记为：

- 起点选A的概率：$p$。
- 第一步已选A，第二步再选A的概率：$q_A$。
- 第一步已选B，第二步选A的概率：$q_B$。

四条路径的概率依次是：

$$
P(AA)=pq_A,\quad P(AB)=p(1-q_A),
$$

$$
\begin{aligned}
P(BA)&=(1-p)q_B,\\
P(BB)&=(1-p)(1-q_B).
\end{aligned}
$$

注意第二步是条件概率。不能用同一个无条件的“第二步A概率”同时代替 $q_A$ 和 $q_B$，否则就丢掉了前一步选择的影响。

一条更长的轨迹记作 $\tau$。在纯文字续写中，固定问题后，动作可以按概率抽取。给定抽中的 token，下一前缀就由它和当前前缀确定，因此轨迹概率是各步token条件概率的乘积：

$$
P_\theta(\tau)=\prod_{t=0}^{T-1}\pi_\theta(a_t\mid s_t).
$$

这里 $t$ 是步骤编号，$T$ 是这一段包含的动作数，$s_t$ 是作出第t步选择前已有的信息，$a_t$ 是该步动作。若EOS是模型选出的结束动作，就应把这一步也计入轨迹概率；因固定长度上限而截断，则按另外的终止规则处理。对照[两步答题记录](./baselines-values-advantages#stop-once)，看看哪一步属于这次回答。

取log以后，乘积变成求和：

$$
\nabla_\theta\log P_\theta(\tau)
=\sum_{t=0}^{T-1}\nabla_\theta\log\pi_\theta(a_t\mid s_t).
$$

对整条轨迹重复前面的有限求和推导，就得到：

$$
\begin{aligned}
&\nabla_\theta J\\
&=\mathbb E_{\tau\sim\pi_\theta}
\left[G(\tau)\sum_{t=0}^{T-1}
\nabla_\theta\log\pi_\theta(a_t\mid s_t)\right].
\end{aligned}
$$

$G(\tau)$ 是这条轨迹的总回报。即使所有分数都在回答结束时才给出，公式仍然把这次回报与沿途所有动作的score联系起来。这就是延迟奖励也能提供训练信号的原因；它没有承诺已经精确识别了每个词对成功的因果贡献。

### 有外部工具时，环境概率去哪了

如果环境本身有随机性，完整轨迹概率还包含初始情况与状态转移的概率：

$$
\begin{aligned}
&P_\theta(\tau)\\
&=\rho(s_0)\prod_{t=0}^{T-1}
\pi_\theta(a_t\mid s_t)P_{\rm env}(s_{t+1}\mid s_t,a_t).
\end{aligned}
$$

若环境与初始分布没有直接依赖策略参数，固定一条轨迹后，取log再对 $\theta$ 求导，它们的对应项为0。剩下的仍是动作log概率的导数之和。

这不表示状态分布与策略无关。策略选择了不同动作，当然可能走到不同状态；这种影响已经通过整个轨迹的采样概率体现。我们只是不必知道环境内部怎样求导，便能用实际反馈估计策略梯度。奖励或环境若直接由当前参数决定，则要重新分析额外依赖。

## 三个参数的树，能否把所有梯度都算出来

给三个概率各配一个logit：

$$
\begin{gathered}
p=\sigma(z_0),\\
q_A=\sigma(z_A),\qquad q_B=\sigma(z_B).
\end{gathered}
$$

总回报表仍是AA=4、AB=0、BA=2、BB=0，因此整体期望非常短：

$$
J=4pq_A+2(1-p)q_B.
$$

分别对三个logit求导：

$$
\frac{\partial J}{\partial z_0}
=p(1-p)(4q_A-2q_B),
$$

$$
\begin{aligned}
\frac{\partial J}{\partial z_A}&=4pq_A(1-q_A),\\
\frac{\partial J}{\partial z_B}&=2(1-p)q_B(1-q_B).
\end{aligned}
$$

代入初始 $p=1/3,q_A=3/4,q_B=1/4$：

$$
J=\frac43,\qquad
\nabla J=\left(\frac59,\frac14,\frac14\right).
$$

用样本score也能核对。例如走AA时，root坐标的score是 $1-p=2/3$，after_A坐标是 $1-q_A=1/4$，没去过的after_B坐标是0。总回报4乘上这个向量，得到 $(8/3,1,0)$。

走BA时，对应score是 $(-1/3,0,3/4)$，乘回报2得到 $(-2/3,0,3/2)$。AB和BB的总回报为0，在当前“每步都乘总回报”的写法下贡献为0。再按AA的1/4、BA的1/6等路径概率加权，正好回到 $(5/9,1/4,1/4)$。

这棵树每个状态有独立参数，所以没访问的状态坐标为0。真实神经网络的许多状态会共用同一组权重，不能据此推断“一个回答只改它访问过的一小块独立参数”。

## 第二步不能改变第一步已经拿到的奖励

两步树中，第一步奖励记作 $R_0$，第二步奖励记作 $R_1$。直接用总回报的估计是：

$$
(R_0+R_1)g_0+(R_0+R_1)g_1,
$$

其中 $g_t=\nabla_\theta\log\pi_\theta(a_t\mid s_t)$。

第二步选择发生时，第一步奖励已经发放。用第二步动作去解释这笔过去的奖励，看起来没什么帮助。能不能去掉 $R_0g_1$？

先固定到第二步之前的所有历史，记为 $H_1$。它包含已经发生的状态、动作和奖励，所以给定这份历史后，$R_0$ 是一个已知数。当前动作score的条件期望为：

$$
\begin{aligned}
&\mathbb E[g_1\mid H_1]\\
&=\sum_{a_1}\pi_\theta(a_1\mid H_1)
\nabla_\theta\log\pi_\theta(a_1\mid H_1)\\
&=\nabla_\theta\sum_{a_1}\pi_\theta(a_1\mid H_1)=0.
\end{aligned}
$$

最后一步的原因很朴素：所有动作概率加起来是1，而常数1的导数是0。因此：

$$
\mathbb E[R_0g_1\mid H_1]
=R_0\mathbb E[g_1\mid H_1]=0.
$$

再对历史平均，这一项仍为0。去掉它不会改变整个估计的期望，于是可以使用：

$$
(R_0+R_1)g_0+R_1g_1.
$$

推广到更多步骤，就让每个动作乘从它发生时开始的剩余回报：

$$
\begin{gathered}
G_t=\sum_{u=t}^{T-1}R_u,\\
\nabla_\theta J
=\mathbb E\left[\sum_{t=0}^{T-1}G_tg_t\right].
\end{gathered}
$$

这叫 **reward-to-go**。这里仍是有限长度、不折扣的任务。后面引入折扣与价值估计时，需要明确目标和索引，不能直接给这条式子随意添几个 $\gamma$。

### 同一期望，有限样本可以给不同方向

看after_A这个参数即可。用整段回报时，只有AA贡献1，其余路径贡献0。用剩余回报时：

- AA：第二步奖励3，score为1/4，贡献3/4。
- AB：第二步奖励-1，score为-3/4，也贡献3/4。
- BA与BB：没访问after_A，贡献0。

按完整树的真实概率，两种估计的均值都为1/4。但它们对单条轨迹给出的数不同，所以一个有限批次不必相同。

还能算出这个坐标的方差。总回报写法是：

$$
\operatorname{Var}(X)=\frac14\times1^2-\left(\frac14\right)^2=\frac3{16}.
$$

剩余回报写法是：

$$
\begin{aligned}
&\operatorname{Var}(Y)\\
&=\left(\frac14+\frac1{12}\right)
\left(\frac34\right)^2-\left(\frac14\right)^2
\\&=\frac18.
\end{aligned}
$$

在这个坐标、这张固定树上，去掉过去奖励确实减小了方差。它说明减少无关反馈为什么有帮助；不能仅凭“删掉的项均值为0”，就对任意问题的所有联合方差作出结论。

如果奖励只在最后一步发放，所有更早奖励都是0，那么每一步的reward-to-go都等于这个最终奖励。换一个名字不会自动让终局奖励变成逐步监督，也不能直接定位究竟是哪一步推理错误。

## 用PyTorch核对一批固定轨迹

[Lab58](https://github.com/DocJlm/llm-from-zero/tree/main/labs/58-policy-gradient-tree)把这棵树做成了一个可运行实验。它的采样位置事先由人指定，用于覆盖各分支；程序再根据当前策略，实际决定路径。它不是用这八条路径估计某个真实语言任务的分数。

第一轮固定输入产生的路径为：

`AA、AB、AA、BA、BB、BA、BB、BB`。

把这八条轨迹拿出来，可以单独检查剩余回报loss：

```python
import math
import torch
import torch.nn.functional as F

z = torch.tensor(
    [math.log(1 / 2), math.log(3), math.log(1 / 3)],
    dtype=torch.float64, requires_grad=True,
)

# B=0，A=1。每行是一条已经固定的两步轨迹。
actions = torch.tensor([
    [1, 1], [1, 0], [1, 1], [0, 1],
    [0, 0], [0, 1], [0, 0], [0, 0],
])                                      # shape: (8, 2)
rewards = torch.tensor([
    [1, 3], [1, -1], [1, 3], [0, 2],
    [0, 0], [0, 2], [0, 0], [0, 0],
], dtype=torch.float64)                  # shape: (8, 2)

second_state = torch.where(actions[:, 0] == 1, 1, 2)
states = torch.stack([
    torch.zeros(8, dtype=torch.long), second_state,
], dim=1)                               # shape: (8, 2)

selected_logits = z[states]              # shape: (8, 2)
logp = torch.where(
    actions.bool(),
    F.logsigmoid(selected_logits),
    F.logsigmoid(-selected_logits),
)
return_to_go = torch.stack([
    rewards.sum(dim=1), rewards[:, 1],
], dim=1)                               # shape: (8, 2)

loss = -(logp * return_to_go).sum(dim=1).mean()
loss.backward()

print("loss：", loss.item())
print("loss对三个logit的梯度：", z.grad.tolist())
```

`z`有3个可训练数。`actions`和`rewards`是固定数据；每行先取root参数，再按第一步结果取after_A或after_B参数。`logp`与`return_to_go`均为8行2列，对齐每个回合、每个动作。

先沿两步求和，再对8个回合平均，得到一个标量loss。此时loss约为2.036967，梯度为 `[-0.5, -0.28125, -0.375]`。用梯度下降更新参数，因此对应的上升方向是 `[0.5, 0.28125, 0.375]`。

这个方向与精确梯度 `[5/9, 1/4, 1/4]`不同，原因是它来自这一批固定的八条轨迹，而不是按四条路径的真实概率完整加权。我们没有要求有限批次必定与精确期望相等，更没有把人为构造的位置当成无偏随机采样的证明。

如果把`return_to_go`改成“每行两个位置都使用该行总回报”，after_A的上升方向变成0.25。AB在总回报版本中整条贡献为0；在剩余回报版本中，第二步的-1分会抑制那个导致扣分的第二步动作。这解释了两个目标为什么在这批数据上不同。

## 真正更新两次，再读回检查点

实验的三个配方从同一组参数开始：精确枚举期望、固定输入的总回报梯度、固定输入的剩余回报梯度。每个配方使用学习率0.1的SGD，分别做两次更新，没有动量、baseline、KL或clip。每次样本更新前，用该配方的当前参数重新走本轮固定输入表。

从解压后包含 `labs` 的目录开始。在自己的 Python 3.12 环境中，如果还没有安装 PyTorch，可以按[官方 CPU 安装说明](https://pytorch.org/get-started/previous-versions/)安装。下面这条命令适用于 Linux 或 Windows 的 CPU 环境，需要联网。

```bash
python -m pip install -r labs/58-policy-gradient-tree/requirements.txt --index-url https://download.pytorch.org/whl/cpu
```

### 先复核自己刚跑出的结果 {#check-your-run}

下面三条命令要用同一个 Python。第一条打印版本，第二条写入新目录，第三条检查刚刚写出的报告和三个配方的恢复结果。

```bash
python -c "import platform, torch; print(platform.python_version(), torch.__version__)"
python labs/58-policy-gradient-tree/run_lab.py --output-dir labs/58-policy-gradient-tree/outputs/my-run
python labs/58-policy-gradient-tree/verify_saved.py labs/58-policy-gradient-tree/outputs/my-run
```

输出目录必须不存在，避免覆盖前一次记录。完整环境、输入表与排错说明在实验README里。

保存的`cpu-formal-v1`记录中，精确期望回报如下，显示到小数点后6位：

| 配方 | 初始J | 第1次更新后J | 第2次更新后J |
|---|---:|---:|---:|
| 精确枚举期望 | 1.333333 | 1.377092 | 1.422432 |
| 固定输入＋总回报 | 1.333333 | 1.377062 | 1.420238 |
| 固定输入＋剩余回报 | 1.333333 | 1.377859 | 1.421896 |

这些J都重新枚举了完整四条路径，并按更新后的概率计算。没有把一批样本的平均奖励、loss或多次采样挑出的最高分拿来替代它。

这六次更新展示了梯度确实改变了三个参数，以及每种明确配方得到什么结果。只有两个步骤、一个小环境和一组人工固定输入，无法据此判断哪种方法在大模型上更有效。尤其不能因为某一行第一步稍高，就倒过来挑一套输入宣布它获胜。

每个配方在第1步后保存检查点，再由一个新进程读回，执行第2步。恢复后的轨迹、loss、梯度、参数与连续执行两步的记录逐项相同。这里使用无动量SGD与固定输入表，需要保存的是参数、配方、学习率、下一轮输入位置和版本；它不等于已经验证了带Adam状态或真实随机采样的大模型恢复。

## 怎样确认梯度不是“两个程序一起算错”

实验用了两条不同的计算路径。

训练代码逐条计算路径log概率，交给PyTorch反传。独立核对程序只用Python标准库，对精确目标使用简化多项式 `4p*q_A+2(1-p)*q_B`；对固定轨迹，则用每一步的 `action-p` 手工组出梯度。两边没有调用同一个训练函数来当彼此的答案。

还做了中心差分：把一个logit轻轻增加、减少 $h=10^{-6}$，查看目标变化：

$$
\frac{\partial\mathcal L}{\partial z_j}
\approx\frac{\mathcal L(z+h e_j)-\mathcal L(z-h e_j)}{2h}.
$$

$e_j$ 表示只改第j个坐标的方向。对固定样本loss，动作和奖励必须保持不变，只重算同一动作的log概率。三个配方、两次更新、三个坐标，共核对18个坐标；保存记录的最大绝对误差约为 $1.78\times10^{-10}$，低于设定的 $2\times10^{-8}$ 门槛。

为什么不能在差分的两边重新选动作？如果输入位置 $u=0.5$，root概率正好处在0.5附近，参数稍微向两边挪动就可能从AA切换成BA。两个回报分别4和2；除以很小的参数差，会得到很大的数。那是在比较两个不同采样事件，不是在核对同一个固定样本loss的导数。

如果你想复核书中表格对应的原始记录，先看前面打印的版本。`cpu-formal-v1` 保存的是 **Python 3.12.10 和 PyTorch 2.8.0+cpu**。两项都相同，再运行下面这条命令。

```bash
python labs/58-policy-gradient-tree/verify_saved.py labs/58-policy-gradient-tree/outputs/cpu-formal-v1
```

例如，在 Python 3.12.14 上运行自己的实验和检查都能通过。用它直接核对书中记录，却会看到 `Software differs from the recorded exact replay`。程序在比较版本时就停下了，这条提示没有给出梯度检验的结果。要检查自己的计算，目录仍选 `my-run`。

上面的复核程序会核对来源身份、独立数值计算与恢复结果，不再执行优化器更新。梯度检查通过说明实现与目标一致；目标里的奖励是否真的代表用户需求，仍需要另一类评测。

## 排错时先看这些会改变问题的细节

**平均按什么单位算。** 本实验是两个动作项先求和，再按8个回合平均。如果直接把16个动作项平均，梯度会缩为1/2。更一般地，同一批有B个回合、N个有效动作，整批动作一起平均，与每回合先求和再除B，只差B/N这个整体倍数，批内各回合的相对权重没变；不同批的B/N可能不同。另一种写法是先将每个回合除以它自己的长度，再对回合平均，这才会在回合长短不同时改变它们的相对权重。不能只看到代码里有`.mean()`就认为目标相同。

**采样参数和更新参数是否对得上。** 普通REINFORCE估计依赖相应策略产生的数据。若悄悄混入很久以前生成的回答，或者把抽样换成固定取最大概率项，就不能直接引用同一无偏推导。

**固定权重有没有意外连进计算图。** reward-to-go、固定评分和已经选定的动作，在这个actor loss里都是数据。未来引入value、奖励模型或参考策略时，要明确哪些部分参与反传。

**延迟奖励是否真的提供了中间步骤信息。** 一个最终正确分数可能来自合理过程，也可能来自碰巧猜中；一个最终错误分数也不能自动告诉模型哪一步开始出错。数学上的梯度可计算，不等于信用分配已经简单。

**是否把模型会的东西与采到的东西混在一起。** 某条成功路径概率很小，一小批采样可能一次都碰不到它。换一个梯度公式不能保证立即获得不存在于这批数据中的反馈。如何保持探索、怎样设计可靠评分，还需要分别解决。

## 练习：把每一步的条件补完整

### 1. 奖励都减1，二选一的真实梯度会变吗

原奖励A=3、B=1。改成A=2、B=0，仍用p=1/4和logit z。请分别直接求导、按样本score加权，算出结果。

<details>
<summary>展开解答</summary>

新期望为 `J_new=2p`，原期望为 `J_old=1+2p`，只差常数1，所以导数仍是 `2p(1-p)=3/8`。

样本估计里，A贡献 `2×3/4=3/2`，B贡献0。按概率平均为 `(1/4)×(3/2)=3/8`。两个写法的期望相同，但单次样本给出的数与原来不同。后面讨论baseline时，会进一步研究这样的改写如何影响方差。

</details>

### 2. 只把被选动作的概率乘奖励，为什么不是同一条梯度

有人把loss写成`-R*probability`，没有取log。他说“奖励高就提高概率，意思相同”。仍在p=1/4时，求这种单样本梯度上升方向的期望。

<details>
<summary>展开解答</summary>

选A时，`dπ(A)/dz=p(1-p)=3/16`，乘奖励3得到9/16；选B时，`dπ(B)/dz=-3/16`，乘奖励1得到-3/16。

再按采样概率加权，得到 `(1/4)(9/16)+(3/4)(-3/16)=0`，而真实梯度是3/8。因为动作已经按π采样一次，直接再用概率导数没有实现所需的log-derivative改写。直觉上的“都在鼓励高分”不足以替代具体目标与采样分布。

</details>

### 3. 走AB时，两种回报写法分别给after_A什么反馈

AB的第一步奖励1、第二步奖励-1，初始q_A=3/4。计算after_A坐标的总回报估计与剩余回报估计，并解释符号。

<details>
<summary>展开解答</summary>

第二步选B，所以score为 `0-q_A=-3/4`。总回报为0，对after_A的贡献是0。剩余回报为-1，贡献为 `(-1)(-3/4)=3/4`，为正；提高after_A的logit会提高A概率、降低B概率，与抑制这次受罚的第二步B动作一致。

但不能只看AB就判断完整算法更好。期望要把AA、AB、BA、BB全算进去；本章已经核对两种写法的期望梯度相同。

</details>

### 4. 如果只在最后一步给分，reward-to-go还会不同吗

设所有中间奖励都是0，结束时给一个最终分数R。写出每个步骤的剩余回报，说明它是否自动提供了逐步正确性监督。

<details>
<summary>展开解答</summary>

对所有终止前的步骤，从该步起合计的奖励都等于最终R，所以每一步的reward-to-go仍为R。它没有自动产生“第3步正确、第4步错误”的标签。若要给过程评分，需要额外定义和核查相应监督，不能靠这个代数改写凭空得到。

</details>

### 5. 为什么差分时动作要固定

固定输入u=.5，当前root logit为0；其余概率仍为q_A=3/4、q_B=1/4，第二步输入u=.1。把root logit分别改成正的和负的极小值，重新选动作，分别会走哪条路径？这能用来检查固定样本loss的梯度吗？

<details>
<summary>展开解答</summary>

正的极小logit使root概率略高于.5，第一步选A，第二步.1小于.75，又选A，路径AA、总回报4。负的极小logit使root概率略低于.5，第一步选B，第二步.1小于.25，选A，路径BA、总回报2。

这两边的动作与回报都变了，不能核对固定样本loss。正确做法是先固定一条已生成轨迹和对应分数，在两侧参数处只重新计算它的log概率；若检查完整期望J，则要在两侧都完整枚举所有路径，而不是各抽一条。

</details>

### 6. 三个“分数”能不能放在同一列比较

一份报告同时记录：当前树的精确J、本轮八条轨迹的平均回报、反向传播用的loss。它们各自回答什么问题？如果loss下降、J也上升，是否已证明模型学会了语言推理？

<details>
<summary>展开解答</summary>

精确J回答当前策略在完整小环境里的概率加权表现；八条轨迹的均分描述这一批实际输入产生的回报，受样本组成影响；loss是为计算特定梯度构造的标量，其数值不是奖励单位。

本实验只有3个参数与人为规定的奖励表，没有文本、知识或语言推理任务。loss下降和J上升只证明这次机制更新在这个小环境中的表现。要评价语言模型，还需要真实模型、可靠任务、合理划分、多个条件与独立评测，不能把正确的梯度算术换成更大的能力结论。

</details>

剩下一个实际问题：即使梯度平均方向正确，单次反馈仍然很抖。对一道本来就简单的题拿3分，与对一道很难的题拿3分，也可能意味着不同的改进。下一步需要一个有条件的参照：当前策略从这个状态继续，平常能得到多少回报。


继续到[GLM-4.5带读](/zh-cn/papers/glm45)核原文中的奖励与轨迹，再用[Lab129](/zh-cn/labs/glm45-reward-gradients)比较两种归约的更新方向。
