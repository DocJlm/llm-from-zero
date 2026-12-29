---
id: course-ppo-clipping
title: PPO究竟截断了什么：旧回答、概率比与裁剪
description: 从一份固定的旧回答开始，手算正负优势下的PPO-Clip，解释概率比、裁剪平台、共享参数、重复更新、价值网络和KL早停的边界。
kind: course
part: 第十一编 · 强化学习与推理模型
order: 1105
prerequisites:
  - id: course-controlling-policy-changes
    title: 为什么不让策略一次变太多
    link: /zh-cn/course/11-reinforcement/controlling-policy-changes
  - id: course-baselines-values-advantages
    title: 这次比平常好多少：基线、价值与优势估计
    link: /zh-cn/course/11-reinforcement/baselines-values-advantages
  - id: course-policy-gradients-from-expectations
    title: 分数怎样产生梯度：从两种选择到整段回答
    link: /zh-cn/course/11-reinforcement/policy-gradients-from-expectations
related:
  - model-glm5
  - paper-glm5
  - lab-glm5-async-credit
  - course-learning-from-scores
  - course-preferences-reward-models
goals:
  - 用具体概率解释为什么复用旧回答需要保留旧logprob
  - 分别推导正负优势下的裁剪目标和梯度
  - 区分样本目标的平台、概率硬约束和真实性能保证
  - 读懂PPO里actor、critic、熵、参考KL和早停各自的职责
  - 用共享小模型核对张量形状、有效分母与保存结果
code: labs/61-ppo-clipping/run_lab.py
sources:
  - title: Proximal Policy Optimization Algorithms
    url: https://arxiv.org/abs/1707.06347v2
    version: 2017，v2；§2–6、式6/7/9、Algorithm1、Table1与附录Table3
  - title: Trust Region Policy Optimization
    url: https://arxiv.org/abs/1502.05477v5
    version: v5；§3–5、Theorem1、最大KL界与实际平均KL约束
  - title: Spinning Up PPO文档
    url: https://github.com/openai/spinningup/blob/038665d62d569055401d91856abb287263096178/docs/algorithms/ppo.rst
    version: 固定提交038665d；PPO-Clip分段与早停说明
  - title: Spinning Up PyTorch PPO实现
    url: https://github.com/openai/spinningup/blob/038665d62d569055401d91856abb287263096178/spinup/algos/pytorch/ppo/ppo.py
    version: 固定提交038665d；buffer、actor/critic loss和update顺序
---

<script setup>
import PpoClipLab from '../../../.vitepress/theme/components/PpoClipLab.vue'
import PpoChecks from '../../../.vitepress/theme/components/PpoChecks.vue'
</script>

# PPO究竟截断了什么：旧回答、概率比与裁剪

学习助手刚完成一批题。生成回答要花时间，评分也要花时间。我们已经根据回报和价值估计，算出了每一步的优势：哪些选择比当时的通常水平好，哪些差。

如果每批回答只更新一次参数，就马上扔掉，成本不低。能否拿着这一批回答多学几次？

可以尝试，但第二次更新时有一个变化：回答还是旧模型生成的，正在修改的却已经是另一个模型。旧模型经常说的话，新模型未必还经常说。直接把两者当成同一个采样分布，[前面推导的策略梯度](./policy-gradients-from-expectations)解释就接不上了。

PPO 从这件具体的事出发：**保留旧回答的身份，在一批旧数据上做几轮有限的更新，然后重新生成数据。** 本章重点讲其中最常见的 PPO-Clip 目标。名字里的 clip 是“裁剪”，我们要看清它裁剪的是哪一段计算，以及它没有保证什么。

下载[第十一编 CPU 实验包](/labs/reinforcement-experiments/reinforcement-experiments.zip)，解压后从包含 `labs` 的目录运行。Lab61 保存着六个有效样本的概率比、两条补齐记录和逐项裁剪结果。

## 1. 同一个回答，旧模型给0.2，新模型给0.3

先把整段回答缩成一次选择。面对同一道题，旧模型选择回答 A 的概率是0.2；更新中的模型给 A 的概率是0.3。我们定义：

$$
\rho=\frac{0.3}{0.2}=1.5.
$$

这个数叫**概率比**，常见代码名是 ratio。它表示当前模型给这个旧选择的概率是原来的1.5倍。

假设回答 A 的旧优势是 $+2$。最直接的重加权项是：

$$
\rho\widehat A=1.5\times2=3.
$$

这个3不是回答获得了3分，也不是模型的正确率变成了3。回答早已拿过分，优势也已经算好。这里的3是训练目标中一个样本的贡献，我们通过它决定怎样调整概率。

后面始终区分三种模型身份：

| 身份 | 在本章做什么 | 什么时候改变 |
|---|---|---|
| 旧策略 $\pi_{\mathrm{old}}$ | 生成这一批回答，提供分母和旧 logprob | 换下一批采样策略时更新 |
| 当前策略 $\pi_\theta$ | 重新计算这些旧选择的概率，接收梯度 | 同一批数据的优化过程中改变 |
| 参考策略 $\pi_{\mathrm{ref}}$ | 某些后训练配方用它约束长期偏离 | 是否固定由具体配方决定 |

概率比的分母是**生成这批数据的旧策略**。参考策略即使是最初的 SFT 模型，也不能自动替代它。

对语言模型，状态 $s_t$ 是提示加上已经生成的前缀，行动 $a_t$ 是下一个 token。因此：

$$
\begin{aligned}
\rho_t(\theta)&=\frac{\pi_\theta(a_t\mid s_t)}{\pi_{\mathrm{old}}(a_t\mid s_t)}\\
&=\exp\!\bigl(\log\pi_\theta(a_t\mid s_t)\\
&\qquad-\log\pi_{\mathrm{old}}(a_t\mid s_t)\bigr).
\end{aligned}
$$

这里比较的是**同一个前缀下、同一个已选 token**。不能分子取 A、分母取 B；也不能在两边使用不同的提示或 chat template。

## 2. 为什么要除以旧概率

我们用一个可以全部枚举的例子看分母的作用。旧策略选择 A、B 的概率分别是0.25、0.75，当前策略分别是0.75、0.25。两个选择的分数分别是3、1。

如果现在按当前策略重新抽样，平均分是：

$$
0.75\times3+0.25\times1=2.5.
$$

但手中的数据来自旧策略。对旧数据乘上概率比，期望仍是：

$$
\begin{aligned}
&0.25\times\frac{0.75}{0.25}\times3\\
&\quad+
0.75\times\frac{0.25}{0.75}\times1
=2.5.
\end{aligned}
$$

旧数据里的 A 少，我们给它较大的权重；B 多，就降低它的权重。这叫**重要性加权**。在一个固定状态、完整求和的情况下，只是把概率乘回去了：

$$
\begin{aligned}
&\sum_a\pi_{\mathrm{old}}(a\mid s)
\frac{\pi_\theta(a\mid s)}{\pi_{\mathrm{old}}(a\mid s)}f(s,a)\\
&\qquad=\sum_a\pi_\theta(a\mid s)f(s,a).
\end{aligned}
$$

等式要求当前策略会选的行动，在旧策略下也有正概率。若旧策略把某行动的概率变成0，旧数据不会包含它，也不能靠除以0恢复信息。即使没有零概率，极小的旧概率也可能带来很大的权重和很不稳定的估计。

这一等式还没有证明“逐 token 乘 ratio 就能精确算出新模型所有回答的平均分”。完整轨迹的概率比通常包含沿途各步比值的乘积；更换策略也会改变后面遇见哪些前缀。PPO 常用的逐步替代目标仍以**旧策略访问过的状态和旧优势**为基础，不是把完整轨迹分布精确换成了新分布。

把旧数据记作 $\mathcal D_{\mathrm{old}}$，先写未裁剪的经验目标：

$$
L^{\mathrm{unclip}}(\theta)
=
\widehat{\mathbb E}_{t\in\mathcal D_{\mathrm{old}}}
\left[\rho_t(\theta)\widehat A_t\right].
$$

帽子表示用这批数据求平均，$\widehat A_t$ 是固定的优势估计。具体怎样给时间步加权，仍要服从前两章选择的回报目标与采样约定；一个 ratio 不会自动修正漏掉的折扣权重或错误的优势。

当当前参数恰好等于旧参数，$\rho_t=1$。对当前参数求导：

$$
\nabla_\theta L^{\mathrm{unclip}}
=
\widehat{\mathbb E}_t
\left[
\widehat A_t\rho_t
\nabla_\theta\log\pi_\theta(a_t\mid s_t)
\right].
$$

在旧参数位置，它接回了我们熟悉的策略梯度。离旧参数越远，旧前缀、旧优势还能多好地代表新策略，就越需要谨慎。这是局部替代目标的含义。

## 3. 优势为正：好回答的概率已经涨了很多

设裁剪幅度 $\epsilon=0.2$，区间是 $[0.8,1.2]$。PPO-Clip 对每个旧样本比较两个数：

$$
\rho\widehat A,
\qquad
\operatorname{clip}(\rho,0.8,1.2)\widehat A,
$$

然后取较小者。clip 的含义是把小于0.8的值变成0.8，大于1.2的值变成1.2，中间不动。

先看 $\widehat A=+2$。

概率比从1上升到1.5，未裁剪项是3，裁剪项是2.4：

$$
\ell=\min(3,2.4)=2.4.
$$

如果继续把概率比提高到1.8，两项变成3.6和2.4，最小值仍是2.4。**对这个样本而言，沿着已经明显改善的方向继续增加概率，不再增加它的裁剪目标。**

但如果概率比下降到0.5，两项是1和1.6：

$$
\ell=\min(1,1.6)=1.
$$

这里没有取1.6。好回答的概率下降，目标应该反映这件坏事，不能把惩罚也遮住。

所以，正优势的完整分段式很简单：

$$
\ell(\rho,\widehat A)
=
\widehat A\min(\rho,1+\epsilon),
\qquad \widehat A>0.
$$

只有概率提高得足够多时，目标进入平台。正优势下的下边界0.8并不造成这个目标的拐点。

## 4. 优势为负：差回答的概率下降也是改善

现在换成 $\widehat A=-2$。我们希望降低这个行动的概率。

若概率比降到0.5，未裁剪项是 $-1$，裁剪项是 $-1.6$：

$$
\ell=\min(-1,-1.6)=-1.6.
$$

最大化目标时，$-1$ 原本比 $-1.6$ 更好。取最小值后，模型不能继续靠把这个差回答的概率大幅压低来增加这一项的目标。

反过来，若概率比涨到1.5：

$$
\ell=\min(-3,-2.4)=-3.
$$

差回答反而更常出现，目标保留了这部分惩罚。

乘上负数会翻转大小关系，所以负优势的分段式是：

$$
\ell(\rho,\widehat A)
=
\widehat A\max(\rho,1-\epsilon),
\qquad \widehat A<0.
$$

把两种情况放到同一张表里，比较容易查出符号错误：

| 概率比 $\rho$ | $\widehat A=+2$ 的目标 | $\widehat A=-2$ 的目标 |
|---|---:|---:|
| 0.5 | 1 | −1.6 |
| 0.8 | 1.6 | −1.6 |
| 1.0 | 2 | −2 |
| 1.2 | 2.4 | −2.4 |
| 1.5 | 2.4 | −3 |

PPO 的 min 很重要。若只写“裁剪 ratio，再乘优势”，正优势且 ratio=0.5、负优势且 ratio=1.5时都会算错。我们要限制过度改善带来的额外收益，同时保留朝坏方向走的惩罚；只裁剪 ratio 做不到这件事。[原论文 §3、式7与 Figure1](https://arxiv.org/abs/1707.06347v2)

<PpoClipLab />

## 5. 从一项到一批：先取min，再平均

完整目标是：

$$
\begin{gathered}
\bar\rho_t=\operatorname{clip}(\rho_t,1-\epsilon,1+\epsilon),\\
L^{\mathrm{clip}}(\theta)
=\widehat{\mathbb E}_t\!\left[
\min\!\left(\rho_t\widehat A_t,\bar\rho_t\widehat A_t\right)\right].
\end{gathered}
$$

先对每个样本取 min，再求平均。顺序不能交换。例如两个样本的优势是 $+2,-2$，ratio 都为1.5：

- 两个未裁剪项为3、−3；
- 两个裁剪项为2.4、−2.4；
- 逐项取 min 后求和：$2.4-3=-0.6$；
- 两条分支各自求和再取 min：$\min(0,0)=0$。

算出来的是不同函数。如果再取均值，两者分别是−0.3与0，错误不会消失。

训练软件通常最小化损失，因此 actor 的损失写成 $-L^{\mathrm{clip}}$。有 padding 时，用有效位置 $m_t\in\{0,1\}$：

$$
\mathcal L_\pi
=
-\frac{\sum_t m_t\,\ell_t}
{\sum_t m_t}.
$$

PAD 不仅不能贡献分子，也不能进分母。提示 token 是否作为行动计分、EOS 是否属于回答，都要按生成轨迹的定义明确设置，不能因为张量里有它就默认纳入策略损失。

在非折点位置，单项梯度可以写为：

$$
\nabla_\theta\ell_t
=
c_t\,\widehat A_t\rho_t
\nabla_\theta\log\pi_\theta(a_t\mid s_t),
$$

其中：

$$
c_t=
\begin{cases}
1,&\widehat A_t>0,\ \rho_t<1+\epsilon,\\
1,&\widehat A_t<0,\ \rho_t>1-\epsilon,\\
0,&\begin{gathered}\text{改善侧已进入平台，}\\\text{或 }\widehat A_t=0.\end{gathered}
\end{cases}
$$

平台处这一项的梯度为0。在 $\widehat A>0,\rho=1+\epsilon$ 或 $\widehat A<0,\rho=1-\epsilon$ 的折点，左右斜率不同，没有唯一的普通导数。程序会按算子的约定给出某个梯度值；检查数学时应比较两边斜率，不能把对折点做中心差分的平均斜率当唯一答案。

$\epsilon$ 是**概率比的容许幅度参数**，不是学习率，也不是“参数最多改变20%”。若旧概率是0.2，上边界 ratio=1.2对应当前概率0.24，连单个概率也不是“允许增加0.2”。

## 6. 用两个参数把张量计算接起来

我们给学习助手准备三道抽象小题，用 $x=-1,0,1$ 编号。每题只在 A、B 中选一次，然后终止。用两个共享参数控制概率：

$$
\begin{aligned}
z(x)&=b+wx,\\
p_\theta(A\mid x)&=\sigma(z(x)),\\
p_\theta(B\mid x)&=1-p_\theta(A\mid x).
\end{aligned}
$$

$\sigma$ 是 sigmoid。这里没有 Transformer；小模型的好处是每个概率和梯度都能核对。

三个问题等概率出现。旧参数为 $(b,w)=(0,0)$，所以各题 A、B 都各有0.5概率。我们给定的奖励如下：

| 问题 | A 的奖励 | B 的奖励 | 旧状态价值 |
|---|---:|---:|---:|
| $x=-1$ | +2 | −2 | 0 |
| $x=0$ | +2 | −2 | 0 |
| $x=1$ | −1 | +1 | 0 |

每题只做一步，旧价值又是0，所以本例的旧优势恰好等于奖励。六个“问题、行动”事件在旧分布下各占 $1/6$。我们直接枚举全部事件，没有抽样误差，也没有拟合价值网络或标准化优势。

选择一个当前参数位置 $(b,w)=(\log3,\log3)$，三个 A 概率是：

$$
\begin{aligned}
\sigma(0)&=0.5,\\
\sigma(\log3)&=0.75,\\
\sigma(\log9)&=0.9.
\end{aligned}
$$

为了练习带 mask 的张量写法，把六个事件装成两行，每行补一个 PAD：

| 行 | $x$ | 行动（A=1、B=0） | 旧优势 | 有效标记 |
|---|---|---|---|---|
| 0 | [−1,−1,0,0] | [1,0,1,0] | [2,−2,2,0] | [1,1,1,0] |
| 1 | [0,1,1,0] | [0,1,0,0] | [−2,−1,1,0] | [1,1,1,0] |

两行是存储块，**不是两条连续轨迹**，不能沿着一行计算 GAE。下面的代码只做一次前向求值，不更新参数：

```python
import math
import torch
import torch.nn.functional as F

torch.set_num_threads(1)
dtype = torch.float64
theta = torch.tensor(
    [math.log(3), math.log(3)],
    dtype=dtype,
    requires_grad=True,
)
x = torch.tensor(
    [[-1., -1., 0., 0.], [0., 1., 1., 0.]], dtype=dtype
)
actions = torch.tensor([[1, 0, 1, 0], [0, 1, 0, 0]])
advantages = torch.tensor(
    [[2., -2., 2., 0.], [-2., -1., 1., 0.]], dtype=dtype
)
valid = torch.tensor(
    [[1., 1., 1., 0.], [1., 1., 1., 0.]], dtype=dtype
)

old_logp = torch.full_like(x, math.log(0.5)).detach().clone()
fixed_adv = advantages.detach().clone()
z = theta[0] + theta[1] * x
logp = torch.where(actions.bool(), F.logsigmoid(z), F.logsigmoid(-z))
ratio = torch.exp(logp - old_logp)
raw = ratio * fixed_adv
bounded = ratio.clamp(0.8, 1.2) * fixed_adv
terms = torch.minimum(raw, bounded)
loss = -(terms * valid).sum() / valid.sum()

print(ratio.detach().tolist())
print(int(valid.sum().item()))
print(loss.item())
```

输入 $x$、行动、旧优势、mask 和两种 logprob 的形状都是 $[2,4]$；参数是 $[2]$；最终 loss 是一个标量。有效分母是6，当前位置的 loss 约为 $0.1333333$，不是除以整个矩形的8。

logsigmoid 直接计算稳定的对数概率。旧 logprob 和优势 detach，是要把它们作为这一批数据的固定量；clone 则避免后续原地写入时意外共享存储。这些操作阻断计算图，**并不会让本来在统计上相关的样本突然变得独立**，也不会修复[基线与优势一章](./baselines-values-advantages)讨论过的样本依赖问题。

PAD 的中间值仍须有限。不能先产生 $-\infty-(-\infty)$ 或 NaN，再希望乘0就能消掉；NaN 乘0仍是 NaN。本例给 PAD 填了有限的旧 logprob，并用 mask 排除其贡献。

## 7. 进入平台，为什么概率还能继续改变

在刚才的当前位置，六个有效 ratio 依次是：

$$
1,\ 1,\ 1.5,\ 0.5,\ 1.8,\ 0.2.
$$

中间问题 $x=0$ 的 A 优势为正、ratio为1.5；B 优势为负、ratio为0.5。两项都进入改善侧的平台，各自对模型参数的梯度为0。

但它们共用的参数 $b$，还被另外两道题使用。以 $L^{\mathrm{clip}}$ 的上升方向计算，另外两题的贡献是：

| 问题 | 对 $b$ 的梯度贡献 | 对 $w$ 的梯度贡献 |
|---|---:|---:|
| $x=-1$ 的两项，已经计入 $1/6$ 权重 | $1/3$ | $-1/3$ |
| $x=0$ 的两项 | 0 | 0 |
| $x=1$ 的两项，已经计入 $1/6$ 权重 | $-3/50$ | $-3/50$ |
| 全部相加 | $41/150$ | $-59/150$ |

这些数可以用 Bernoulli 的 score 逐项检查。把 A 编成 $a=1$、B 编成 $a=0$：

$$
\begin{aligned}
&\nabla_{(b,w)}\log\pi_\theta(a\mid x)\\
&\qquad=(a-p_\theta(A\mid x))(1,x).
\end{aligned}
$$

例如 $x=1$ 选 A 时，优势为−1、ratio为1.8，score是 $(0.1,0.1)$，所以该项梯度为 $(-0.18,-0.18)$。选 B 时算出相同的梯度。两项加起来再除以6，就是 $(-0.06,-0.06)$。

再看平台中那个概率：

$$
\begin{aligned}
p_\theta(A\mid x=0)&=\sigma(b)=0.75,\\
\nabla_{(b,w)}p&=(3/16,0).
\end{aligned}
$$

沿全部样本的目标梯度方向，概率的方向导数是：

$$
\nabla p^\top\nabla L^{\mathrm{clip}}
=
\frac{3}{16}\times\frac{41}{150}
=
\frac{41}{800}>0.
$$

这意味着即使中间题自己的两项不再提供梯度，其他题仍能通过共享参数让它的 A 概率继续上升。这里只计算局部方向，没有执行优化步骤；大步长的实际变化还要重新计算。

所以，“目标进入平台”不等于“模型把这个概率锁住了”。同理，梯度裁剪、参数裁剪、概率比目标裁剪也是不同操作，不能互相替代。

### 一个更直接的硬约束反例

只考虑一题，旧 A/B 概率各0.5，优势为 $+1,-1$。取两个当前策略，A 概率分别为0.6和0.99。

两个策略的完整旧分布加权裁剪目标都是：

$$
L^{\mathrm{clip}}
=
\frac12(1.2)+\frac12(-0.8)=0.2.
$$

但旧策略到当前策略的 KL 分别约为：

$$
\begin{aligned}
&D_{\mathrm{KL}}(\mathrm{Bern}(0.5)\Vert\mathrm{Bern}(0.6))\\
&\qquad\approx0.020411,
\end{aligned}
$$

$$
\begin{aligned}
&D_{\mathrm{KL}}(\mathrm{Bern}(0.5)\Vert\mathrm{Bern}(0.99))\\
&\qquad\approx1.614463.
\end{aligned}
$$

目标值相同，KL 可以很不一样。裁剪目标本身没有施加“KL必须小于某个阈值”的硬约束。

原论文称它是较保守的替代目标，因为每个样本都取两项中较小的一个，确实不高于同一批数据的未裁剪项。这个比较的对象是**未裁剪替代目标**，不能直接改写成“真实平均回报的可证下界”或“每次更新保证提高成绩”。[PPO §3，式6/7](https://arxiv.org/abs/1707.06347v2)

## 8. 同一批旧回答，具体怎样用几次

把公式放回训练顺序，旧数据的含义才完整：

1. 暂定一份采样策略为旧策略，生成一批回答。保存每个有效行动的前缀、行动、奖励、旧价值和旧 logprob。
2. 按真实终止与采样截断的区别，计算回报目标和优势。选定本轮是否标准化优势，并固定这份训练数据。
3. 用当前模型重新计算同一批旧行动的 logprob。分子参与求导，分母和优势不参与这次 actor 求导。
4. 在这批数据上做预定的多轮更新，必要时分成小批次，观察 KL 等诊断，并按事先规定的条件停止。
5. 结束这轮优化，用更新后的策略重新生成一批回答，建立新的旧 logprob 和优势。

一遍看完某批数据叫一轮 epoch；一次取其中一部分计算梯度叫一个 minibatch。不同实现的轮数、批次划分、优势处理、价值损失和早停条件可能不同。知道“用了PPO”还不足以重现训练。

有两种常见的旧 logprob 错误。

**每更新一步就把旧 logprob 改成当前值。** 这样 ratio 又回到1，但手中的回答没有重新生成；分母不再代表它的采样来源，约束的比较起点也被不断移动。新批次才能重建旧策略身份，不能只改一列数字假装重新采样。

**让分子、分母实际上是同一个可求导张量。** 此时 logprob减自己，计算图上的导数也会相消；与“当前数值恰好等于固定旧值，但只有分子求导”完全不同。

语言模型还要检查真实采样时的 temperature、top-k、top-p等变换。若实际从变换后的分布采样，却把未变换分布直接当作精确的重要性分母，解释可能不成立；特别是截掉支持集后，某些 token 原本就不可能出现在旧数据中。配方可以采用近似，但必须说明近似在哪里。

重复更新的吸引力是节省重新采样和评分的成本。代价是当前策略越来越偏离这批旧前缀的来源，且可能过度利用这一批优势估计里的噪声。epoch越多并不自动越好。

## 9. actor、critic和熵为什么会一起出现

actor 是给行动概率的策略网络。critic 是预测状态价值的网络。PPO 的裁剪公式解决的是 actor 的一个更新目标，不能独自承担整个训练流程。

### 价值网络在学另一个目标

假设一个前缀的价值回归目标固定为 $\widehat R_t$，价值网络输出 $V_\phi(s_t)$。常见的基本损失是：

$$
\mathcal L_V(\phi)
=
\frac{\sum_t m_t
\left(V_\phi(s_t)-\widehat R_t\right)^2}
{\sum_t m_t}.
$$

critic要学的是未来回报的水平，actor用的是相对这个水平的优势，两者不是同一列标签。例如回报目标5、旧价值3时，简单差值优势为2；critic仍应朝5拟合，不能把2误当作它的绝对价值目标。

采用 GAE 时，可以构造 $\widehat A_t+V_{\mathrm{old}}(s_t)$ 作为一种价值目标，也可以另用带bootstrap的回报目标。具体实现须查清；“优势是GAE”不等于价值目标必然使用同一种公式。计算 actor loss 时固定优势，与另一个优化过程训练 critic，并不矛盾。

某些 PPO 实现还会裁剪 value 的变化，那是价值损失的额外设计，不是本章 ratio裁剪式自动包含的步骤。

### 熵关注概率分布有多集中

一个状态下的策略熵是：

$$
\begin{aligned}
&H(\pi_\theta(\cdot\mid s))\\
&\qquad=-\sum_a\pi_\theta(a\mid s)\log\pi_\theta(a\mid s).
\end{aligned}
$$

加正的熵奖励，通常是在鼓励别过早把所有概率压到少数行动上。若用统一的“最小化”记法，一个可能的联合损失是：

$$
\begin{aligned}
\mathcal L_{\mathrm{total}}&=-L^{\mathrm{clip}}+c_V\mathcal L_V\\
&\quad-c_H\widehat{\mathbb E}_t[H_t],\\
&\qquad c_V,c_H\ge0.
\end{aligned}
$$

不是所有实现都真的加入了所有项。若actor与critic共享底层参数，价值损失也能改变行动概率；即使某个actor样本在平台，另外的损失仍可能移动这些参数。

我们读的固定 Spinning Up PyTorch 实现，把actor和critic分开优化；actor损失只有负的裁剪目标，熵被记录成日志，没有作为熵奖励加进actor损失。价值网络拟合buffer中的回报目标。不能看见日志名Entropy，就断言训练启用了熵正则。[固定实现的 loss 与 update](https://github.com/openai/spinningup/blob/038665d62d569055401d91856abb287263096178/spinup/algos/pytorch/ppo/ppo.py#L227-L289)

### 参考模型KL有另一项职责

语言模型后训练中，常会额外约束当前策略不要偏离某个参考模型太远。这可以通过奖励中的惩罚或明确的正则项等方式加入。它关注的比较对象是参考模型，而本批旧策略往往已经经历过多次更新。

本章小实验将参考 A 概率固定为0.25，旧策略为0.5。当前策略等于旧策略时，ratio都是1，旧到当前的KL是0；当前到参考的KL仍然大于0。因此，参考KL不能替代“这批数据距离当前策略有多远”的诊断。

还要区分求导对象：KL以什么方向定义、用哪种样本估计、哪些量停止梯度，会决定实际梯度。不能只因两个实现都把字段命名为kl，就认为它们做了相同的更新。

## 10. 日志里的clip fraction和approx KL

训练时通常看不到全词表、所有可能前缀的精确整体变化，所以日志很容易被误读。

### 越过区间，不代表进入平台

常见的 clip fraction 统计：

$$
\frac{\#\{t:\rho_t<1-\epsilon\ \text{或}\ \rho_t>1+\epsilon\}}
{\#\{\text{有效位置}\}}.
$$

它通常不看优势符号。我们的小例中，ratio为1.5、0.5、1.8、0.2的四项都越界，所以是 $4/6$。

但只有 $x=0$ 的两项进入改善侧平台。$x=1$ 的 A 是负优势却变得更常见，B 是正优势却变得更少，目标继续保留梯度。所以平台比例是 $2/6$。

报告clip fraction为2/3，不表示2/3的参数被冻结，也不表示2/3的样本梯度必定为0。

### 采样KL日志可能为负

固定 Spinning Up 代码记录的是：

$$
\begin{aligned}
\widehat D&=\operatorname{mean}_{t\sim\mathrm{old}}\bigl[
\log\pi_{\mathrm{old}}(a_t\mid s_t)\\
&\qquad-\log\pi_\theta(a_t\mid s_t)\bigr].
\end{aligned}
$$

在恰当的旧策略抽样条件下，它是旧到当前KL的一种样本估计。单项可以为负：旧策略选A概率0.5，当前概率0.75，这次恰好选到A，则日志项为 $\log(0.5/0.75)<0$。完整KL对A、B按旧概率加权后仍非负。

本章实验正好对每个问题完整枚举A、B，旧概率又都是0.5，所以六项平均恰好等于完整KL。这是例子的特殊条件；真实小批次一般不会恰好如此。

### 早停是在什么时候判断的

固定 Spinning Up 实现在每次actor更新**之前**计算当前KL估计，若超过 $1.5\times\text{target\_kl}$，就不再执行下一次梯度更新。

这能限制继续偏离，却不是参数投影：

- 已经执行的更新没有自动撤回；
- 若某一步导致超阈值，通常要到下一次循环才发现；
- 若刚好完成最后一个预定更新，代码不保证还会额外做一次更新后检查；
- 有限样本平均KL小，也不保证每个状态的KL都小。

这个版本默认最多做80次actor迭代，每次使用拿出的整个buffer；不是在这里按原论文写法不断切minibatch。它还会对buffer优势做标准化。本章实验没有启用这项处理，读者比较梯度时要先对齐条件。[固定实现的更新顺序](https://github.com/openai/spinningup/blob/038665d62d569055401d91856abb287263096178/spinup/algos/pytorch/ppo/ppo.py#L257-L278)

这里的优势标准化先减去这批优势的均值，再除以标准差。减均值可能改变某些样本的优势符号，进而改变它进入哪一侧的裁剪平台。因此，这项处理不能一概看成只是在缩放学习率，也不能直接套用未裁剪策略梯度中的基线抵消结论。

### 同样写着 StopIter = 2，究竟更新了几次？ {#last-policy-check}

把循环编号和完成的更新次数分开看。假设只在一台机器上跑，旧策略对 A、B 各给一半概率，保存的数据里 A、B 各有一条。为了读懂控制流程，我们事先写好一串概率。开始时 A 的概率是 0.50，每允许一次更新，就依次读到 0.55、0.625、0.70。这里没有运行优化器，这些数只用来检验日志会记到哪里。

给定当前 A 的概率 $p$，两条记录的平均 KL 估计是

$$
\tfrac12\log\frac{0.5}{p}
+\tfrac12\log\frac{0.5}{1-p}.
$$

先把最多尝试次数设为 3，目标 KL 取 0.01。三次检查的编号从 0 到 2。第三次检查得到约 0.03227，超过阈值 0.015，于是停下。**编号 2 进了循环，但没有执行第三次更新。**

<PpoChecks />

把目标 KL 改为 0.03，阈值就变成 0.045。编号 2 看到的仍是 0.03227，这次通过了检查。已经更新了三次，记录的编号仍然是 2。最后的 A 概率变成 0.70，另算一次才知道 KL 约为 0.08718。它超过了阈值，但循环已用完预算。

再看[这份实现的记录语句](https://github.com/openai/spinningup/blob/038665d62d569055401d91856abb287263096178/spinup/algos/pytorch/ppo/ppo.py#L257-L289)。同一行日志里的字段可能来自不同时刻。

| 字段 | 在这份实现里从哪里读 |
| --- | --- |
| `StopIter` | 最后进入的策略循环编号，从 0 起计 |
| `Entropy` | 进入策略循环之前保存的 `pi_info_old` |
| `KL`、`ClipFrac` | 最后一次调用策略损失时得到的 `pi_info`，当次若继续更新，还没算入这次变化 |

多进程时还要分清，决定是否停止用的是各进程 KL 的平均值。这里的表按单进程解释。要确认最后保存的参数到底离旧策略多远，就用同一批前缀和同一份旧概率，对保存的参数再算一次。

## 11. PPO和TRPO到底有什么关系

TRPO 也从旧状态、旧优势的替代目标出发，但它更直接地讨论：允许新策略离旧策略多远。

其理论分析使用所有状态中最大的策略差异来控制替代目标与真实回报的偏差。在适当的折扣、支持集、有界优势等条件下，可以得到相应的性能界。理论中的精确分布、期望和最大差异，与有限采样训练的近似要分开。

实际 TRPO 把难处理的最大状态KL约束改成旧状态分布下的平均KL约束，再用局部近似、共轭梯度和线搜索寻找更新。这些步骤已经引入了近似，不能直接声称实际每一步继承了原理论的全部保证。[TRPO §3–5与 Theorem1](https://arxiv.org/abs/1502.05477v5)

PPO-Clip 则把保守更新的意图写入一个容易用一阶优化器处理的目标函数，不需要按TRPO的方式计算那套约束步。代价是：裁剪没有变成硬KL约束，前面的反例已经说明了这一点。

原PPO论文还讨论**KL惩罚版本**：

$$
\widehat{\mathbb E}_t[\rho_t\widehat A_t]
-
\beta\,
\widehat{\mathbb E}_{s\sim\mathrm{old}}
[D_{\mathrm{KL}}(\pi_{\mathrm{old}}\Vert\pi_\theta)].
$$

其中 $\beta$ 控制惩罚强度。论文的自适应方案先在当前这批旧数据上做若干 epoch 的小批次优化，再计算本轮结束时的平均KL：若低于目标的 $1/1.5$ 就把系数减半，高于目标的1.5倍就加倍。新系数用于下一轮策略更新，并非每做一个小批次的梯度更新就调整一次。它是另一种算法选择，不是PPO-Clip公式里的隐藏一项，也不是自动指向SFT参考模型的那个KL。[PPO §4](https://arxiv.org/abs/1707.06347v2)

“PPO通常比较好用”与“PPO有某个无条件保证”是两种不同说法。前者要靠具体任务和完整配方验证，后者必须写出保证的前提。

## 12. 论文中的0.82说明了什么

原论文 Table1 给出的 $\epsilon=0.2$ 分数是0.82。它不是82%的问答正确率，也不是跨领域通用的提升比例。

这里的实验是7个MuJoCo连续控制任务，每项3个随机种子，每次训练100万环境步。每次运行取最后100个回合的平均总奖励，再在各环境内平移、缩放：随机策略为0，比较中的最好结果为1，最后在21次运行上求平均。

这一组实验使用两层、每层64单元的tanh策略MLP；策略与价值网络不共享参数，没有加入熵奖励。附录 Table3 给出的相关设置包括采样长度2048、10个优化epoch、minibatch64、$\gamma=0.99$、$\lambda=0.95$。论文其他实验的设置并不完全相同。[PPO §6.1、Table1与附录 Table3](https://arxiv.org/abs/1707.06347v2)

这些结果支持的是当时条件下的比较。换成长回答、大词表、奖励模型、不同token分母和参考KL后，不能只照搬一个 $\epsilon=0.2$ 就说复现了同样的稳定性。

## 13. 运行Lab61：核公式，不制造训练曲线

实验目录是 `labs/61-ppo-clipping/`。它用同一份固定旧分布，在三个事先指定的位置计算函数：

| 位置 | 当前参数 $(b,w)$ | actor loss | loss梯度 |
|---|---|---:|---|
| old_point | $(0,0)$ | 0 | $(-1/2,\ 1/2)$ |
| inside | $(0.1,-0.1)$ | 约−0.0997509 | 约 $(−0.4958568,\ 0.4966888)$ |
| mixed | $(\log3,\log3)$ | $2/15$ | $(-41/150,\ 59/150)$ |

三个位置不是一次训练的三个时刻。表格中loss变大或变小，也不能被描述成“训练先收敛后发散”。

在解压后同时包含 `labs` 和 `research` 的目录里运行下列命令。程序还要核对设计记录和输入清单，别只复制一个 `61-ppo-clipping` 文件夹。使用 Python 3.12 和 PyTorch 2.8.0 的 CPU 版，安装方法可沿用[上一课](./controlling-policy-changes)。

```bash
python labs/61-ppo-clipping/run_lab.py --output-dir labs/61-ppo-clipping/outputs/my-run
python labs/61-ppo-clipping/verify_saved.py labs/61-ppo-clipping/outputs/my-run
```

输出目录必须尚不存在，避免覆盖之前的结果。也可以只核对已保存的参考报告：

```bash
python labs/61-ppo-clipping/verify_saved.py labs/61-ppo-clipping/outputs/cpu-formal-v1
```

原报告由当时的工具生成，包里保留了旧验证脚本供核对。用上面的现行入口检查时，查看输出里的 `verifier_identity`，其中 `generating_verifier` 与 `current_verifier` 可以不同。验证器会核对已知旧版本的归档，只在内存中对齐这一项工具身份。其余数值源码和报告仍要逐项匹配。

参考运行通过32项具名检查，使用5次自动求导和6个固定差分坐标，0次优化器更新、价值拟合和rollout抽样。中心差分与解析梯度的最大绝对误差约 $9.67\times10^{-11}$。保存核验用标准库重建公式、检查来源和完整输入，不执行自动求导。

重点观察：

- 正负优势下，clip-only为什么会给出不同答案；
- ratio越界四项，而改善平台只有两项；
- 平台自身梯度为0，总共享梯度仍能推动它的概率；
- 当前等于旧策略时，ratio为1，参考KL却不必为0；
- 修改保存的旧logprob、分母或梯度后，核验为何应拒绝。

实验规模刻意很小：两参数、六事件，没有环境调用或语言模型权重，CPU即可检查。它验证的是公式和实现的一致性，不测真实rollout方差，不评估PPO训练成本或大模型效果。

真实PPO训练的费用还包括生成回答、计算奖励、保存或重算旧logprob、价值估计，以及多轮actor/critic前向反向。可训练参数和优化器占用、回答长度、有效token数、采样策略与并行方式都会影响资源；只有这里的两参数运行时间，无法推导这些成本。

## 14. 练习：从数字检查到训练判断

### 练习1：3究竟是什么

旧模型选A的概率为0.2，当前为0.3，旧优势为2，$\epsilon=0.2$。求ratio、未裁剪项和裁剪目标。为什么不能用 $0.3\times2$ 直接替代？能否说回答的奖励变成了3？

<details>
<summary>展开详解</summary>

ratio是 $0.3/0.2=1.5$。未裁剪项是 $1.5\times2=3$，裁剪项是 $1.2\times2=2.4$，取最小值得2.4。

手中的样本来自旧分布，所以重加权使用概率比。直接乘当前概率得到0.6，遗漏了旧采样分布的校正；即使再对旧样本平均，也不是同一个目标。

3是加权后的单项训练目标，2是已固定的旧优势，真正奖励是此前评分过程给出的另一个量。这个例子甚至没有单独提供原奖励和基线，不能从3倒推出新的奖励。

</details>

### 练习2：把负号算到底

分别取优势 $+2,-2$，ratio取0.5、1.5，$\epsilon=0.2$。计算四个裁剪目标，以及它们对ratio的斜率。若直接使用clip后的ratio乘优势，哪两项错了？

<details>
<summary>展开详解</summary>

正优势时用 $2\min(\rho,1.2)$：

- ratio=0.5，目标1，斜率2；
- ratio=1.5，目标2.4，斜率0。

负优势时用 $-2\max(\rho,0.8)$：

- ratio=0.5，目标−1.6，斜率0；
- ratio=1.5，目标−3，斜率−2。

clip-only会把第一项写成1.6，把最后一项写成−2.4，遮住了朝坏方向走的影响。另外两项刚好一致，不能据此证明clip-only正确。

这里的四个ratio都不在改善折点上，所以普通斜率明确。若改成正优势的1.2或负优势的0.8，就要分别给左右斜率。

</details>

### 练习3：越界比例为什么是平台比例的两倍

小实验mixed位置的有效ratio依次为 $1,1,1.5,0.5,1.8,0.2$，对应优势 $2,-2,2,-2,-1,1$。计算clip fraction与平台比例。若张量有两个PAD，可否把分母改成8？

<details>
<summary>展开详解</summary>

ratio为1.5、0.5、1.8、0.2的四项在区间 $[0.8,1.2]$ 外，clip fraction为 $4/6=2/3$。

结合优势符号看：第三项正优势且ratio超过1.2，第四项负优势且ratio低于0.8，都进入改善平台。第五项差行动概率升高，第六项好行动概率降低，仍保留梯度。因此平台比例为 $2/6=1/3$。

PAD不是一次行动，不进入这两个统计量，也不进入loss分母。除以8会把本批有效贡献缩小成原来的 $6/8$，还会让同样的数据仅因补齐长度不同而获得不同权重。

这两个比例统计的是样本位置，不是可训练参数的比例。

</details>

### 练习4：平台位置还能往哪走

已知mixed位置的总目标梯度为 $(41/150,-59/150)$。对 $x=0$，A概率为0.75。求沿总目标上升方向的概率方向导数，并解释与平台梯度为0为何不矛盾。

<details>
<summary>展开详解</summary>

因为 $p(A\mid0)=\sigma(b)$，对两个参数的梯度为：

$$
\begin{aligned}
\nabla p&=(0.75(1-0.75),0)\\
&=(3/16,0).
\end{aligned}
$$

内积为：

$$
\begin{aligned}
&(3/16,0)\cdot(41/150,-59/150)\\
&\qquad=41/800.
\end{aligned}
$$

它为正，说明沿这个方向做足够小的移动时，该概率会增加。若用正的步长 $\eta$ 表示小移动，一阶变化约为 $\eta\,41/800$；实际有限步的值要再用sigmoid求一次，不能把线性近似当精确值。

平台为0的是中间问题自己的两项目标梯度。总梯度还包含另外两题，它们通过共享参数b改变了中间题的概率。实验检查的是这个方向导数，没有执行训练步骤或声称奖励提高。

</details>

### 练习5：为什么old和reference都不能随手换

同一批回答来自A概率0.5的旧策略，参考模型A概率0.25。当前一开始与旧模型相同。有人把ratio分母换成reference；另一个人每次更新后把old logprob覆写成current logprob。两种做法分别改变了什么？如果分子与分母共享同一个计算图呢？

<details>
<summary>展开详解</summary>

正确ratio在这个起点对A、B都是1。换成reference后，A的比值变成 $0.5/0.25=2$，B变成 $0.5/0.75=2/3$。这是当前相对参考的比值，已经不是这批旧采样数据的校正因子；明明尚未偏离采样策略，却会被当成发生了明显变化。

每步覆写old logprob，则不断移动分母的比较起点。手中的回答仍来自最初的旧策略，并未因覆写而重新采样。即使把新分母detach，统计含义也已经错了。

若分子与分母直接引用同一个可求导logprob，差值对参数的导数也相消。正确的“数值相同”是在起点分子与固定旧常数相等，仅分子有梯度，不是让两个图中的同一项相减。

旧到当前KL为0、当前到参考KL大于0可以同时成立。它们回答不同的问题。

</details>

### 练习6：看到KL没超标，能宣布训练安全了吗

某次实现按每步更新前的平均KL日志做早停，阈值是0.015。最后一条日志是0.014，clip fraction是0.7，训练目标比以前高。请说明这些信息还不能支持哪些结论，并给出接下来应检查的项目。

<details>
<summary>展开详解</summary>

不能据此断言最后参数的KL一定不超过0.015。若记录发生在最后一步更新之前，更新后的策略还没有重新检查。早停也未必回退已经导致偏离的步骤。

平均KL不限制所有状态的最大KL；若是有限样本估计，还带有抽样误差。clip fraction为0.7不能推出70%的参数被冻结，也不能推出70%的样本处于改善平台，要结合优势符号与mask。

训练替代目标提高，不保证新问题上的真实奖励提高。它可能更贴合这一批旧优势里的噪声；奖励本身也可能被投机利用。

可以先核对日志对应的参数时点、old身份、KL方向与估计式、有效分母、早停是否回退，以及更新后是否重新计算诊断。随后用事先保留的问题评价正确性、格式、拒答和原有能力，并同时记录生成长度与采样、评分、训练成本。验收条件应在看结果前确定，不能只选最漂亮的一条训练曲线。

</details>


继续到[GLM-5带读](/zh-cn/papers/glm5)区分异步任务里的概率、权重和梯度，再用[Lab131](/zh-cn/labs/glm5-async-credit)复算与检查轨迹记录。


沿[MiniMax‑M1专题](/zh-cn/models/minimax-m1)与[CISPO带读](/zh-cn/papers/minimax-m1-cispo)继续检查概率比、停止梯度与题组分母，再用[Lab137](/zh-cn/labs/cispo-weights)核对实际梯度和恢复。
