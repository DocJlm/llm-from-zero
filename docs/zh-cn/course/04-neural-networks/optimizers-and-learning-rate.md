---
id: course-optimizers-learning-rate
title: 梯度之后怎样走：优化器、学习率与梯度累积
description: 逐项手算 SGD、动量和 Adam，解释偏差修正及 AdamW 解耦衰减，再核对调度时点与不等大小 microbatch 的梯度累积。
kind: course
part: 第四编 · 神经网络与 PyTorch
order: 409
prerequisites:
  - id: course-loss-input-contracts
    title: 损失函数：分数、标签与平均分母
    link: ./loss-input-contracts
related:
  - paper-glm130b
  - lab-glm130b-gradient-shrink
  - course-regularization-early-stopping
  - course-torch-training-step
goals:
  - 用相同的指定梯度逐步核对不同优化器规则
  - 解释 Adam 的一二阶矩、零初值偏差修正与 epsilon
  - 区分 Adam 中的 L2 与 AdamW 的解耦权重衰减
  - 说明学习率调度使用哪一种时间单位
  - 正确累积不等大小 microbatch，核对一次大 batch 更新
sources:
  - title: SGD
    url: https://docs.pytorch.org/docs/2.8/generated/torch.optim.SGD.html
    version: PyTorch 2.8，更新公式与本地单张量实现
  - title: Adam
    url: https://docs.pytorch.org/docs/2.8/generated/torch.optim.Adam.html
    version: PyTorch 2.8，矩估计、修正、decoupled_weight_decay 与本地实现
  - title: AdamW
    url: https://docs.pytorch.org/docs/2.8/generated/torch.optim.AdamW.html
    version: PyTorch 2.8，解耦衰减及本地构造函数
  - title: StepLR
    url: https://docs.pytorch.org/docs/2.8/generated/torch.optim.lr_scheduler.StepLR.html
    version: PyTorch 2.8，调度定义、示例与本地调度实现
  - title: CS336 作业一的 AdamW 算法
    url: https://github.com/stanford-cs336/assignment1-basics/blob/a158843b20107949f1a8d7df1b05cd33b9166712/cs336_assignment1_basics.pdf
    version: Spring 2026，26.0.3，第 31–32 页，§4.3 与算法 1 第 7–11 行
  - title: CS336 的优化器测试
    url: https://github.com/stanford-cs336/assignment1-basics/blob/a158843b20107949f1a8d7df1b05cd33b9166712/tests/test_optimizer.py#L7-L48
    version: a158843，线性层输入、更新次数和两种比较途径
  - title: Adam 单张量更新的分母
    url: https://github.com/pytorch/pytorch/blob/v2.8.0/torch/optim/adam.py#L516-L535
    version: PyTorch 2.8.0，普通单张量分支，第 533 行在偏差修正后加 eps
  - title: diy-llm 系统作业中的 AdamW
    url: https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment2-systems/src/cs336_basics/optimizer.py#L55-L84
    version: 3afe8d3，核第 56、78、80 行的梯度跳过条件、参数更新和衰减次序
  - title: Adam 的两种分母写法
    url: https://arxiv.org/pdf/1412.6980v9#page=2
    version: Kingma 与 Ba，v9，第 2 页算法 1 和第 2.1 节前的重排
  - title: AdamW 如何把衰减写在矩更新之外
    url: https://arxiv.org/pdf/1711.05101v3#page=3
    version: Loshchilov 与 Hutter，v3，第 3 页算法 2，学习率、调度倍率与衰减系数
---

<script setup>
import AdamEpsilon from '../../../.vitepress/theme/components/AdamEpsilon.vue'
</script>

# 梯度之后怎样走：优化器、学习率与梯度累积

自动求导回答的是：在当前参数位置，损失朝哪个方向变化、变化多快。得到梯度后，究竟走多远、是否参考前几步、不同参数怎样缩放，由优化规则决定。

406使用的规则很直接：参数减去学习率乘梯度。现在先固定一串梯度，手算几种规则如何改变同一个数；再回到学习助手的四条回归记录，核对真正从数据算出的更新。

## 先把符号与动作对应起来

用 $\theta_{t-1}$ 表示第 $t$ 次更新前的参数，$g_t$ 表示在这个参数位置得到的损失梯度，$\eta_t$ 是本次学习率。最普通的SGD更新为：

$$
\theta_t=\theta_{t-1}-\eta_tg_t.
$$

先只看一个标量参数，初值1，学习率0.1。假设依次给它梯度 $[2,-1,3]$：

$$
1\rightarrow0.8\rightarrow0.9\rightarrow0.6.
$$

这串梯度是我们人为提供的，用来隔离更新规则，不是某个模型训练时自动生成的记录。参数变小也不表示任务表现变好，因为这里根本没定义任务损失。

真实训练时，每次都要在新参数位置重新求梯度；下面的观测只是把“求梯度”暂时拿开，专门检查“用梯度更新”。

## 动量：保留过去方向的一部分

如果梯度每一步都略有抖动，可以在更新时保留一些历史方向。**动量（momentum）**的一种常用形式是：

$$
\begin{aligned}
u_0&=0,\\
u_t&=\mu u_{t-1}+g_t,\\
\theta_t&=\theta_{t-1}-\eta_tu_t.
\end{aligned}
$$

$u_t$ 是累积方向，$\mu$ 是保留比例，通常在0到1之间。这里采用PyTorch SGD在 `dampening=0`、无Nesterov、无衰减时的规则；其他写法有时还给新梯度乘 $1-\mu$，不能混着套同一个学习率。

取 $\mu=0.9$，仍使用梯度 $[2,-1,3]$：

$$
\begin{aligned}
u_1&=2,\\
u_2&=0.9(2)-1=0.8,\\
u_3&=0.9(0.8)+3=3.72.
\end{aligned}
$$

参数路径成为 $1\rightarrow0.8\rightarrow0.72\rightarrow0.348$。

第二步当前梯度为负，但历史方向仍为正，因此参数继续减小。动量不是“更准确的当前梯度”，而是另一种使用历史信息的更新规则。它可能平滑方向，也可能让更新越过合适位置，仍需合适学习率。

PyTorch实现首步将动量缓存设为当前梯度，与这里的 $u_0=0$ 且无dampening等价。公式、实现差异和选项见 [SGD 文档](https://docs.pytorch.org/docs/2.8/generated/torch.optim.SGD.html)。

## Adam：历史方向与历史幅度分别记录

不同参数收到的梯度尺度可能相差很大。Adam为每个参数位置分别维护两组量：

$$
\begin{aligned}
m_t&=\beta_1m_{t-1}+(1-\beta_1)g_t,\\
v_t&=\beta_2v_{t-1}+(1-\beta_2)g_t^2.
\end{aligned}
$$

$m_t$ 是梯度的指数移动平均；$v_t$ 是梯度**平方**的指数移动平均。平方、后面的开平方和除法，均按每个参数元素分别计算。

这里的“移动平均”让旧记录的权重逐次乘 $\beta$：越久以前的梯度，贡献越小。$v_t$ 是二阶原点矩的估计，不是减去均值平方后的方差；不要因为变量名或一些代码注释就混淆两者。

从 $m_0=v_0=0$ 开始时，初期的平均会受零初值影响。先假设每一步梯度的期望都是某个固定的 $g$，则：

$$
\begin{aligned}
\mathbb E[m_t]
&=(1-\beta_1)g\sum_{k=0}^{t-1}\beta_1^k\\
&=(1-\beta_1^t)g.
\end{aligned}
$$

所以除以 $1-\beta_1^t$，可以在这个假设下去掉零初值造成的缩小；对梯度平方同理：

$$
\hat m_t=\frac{m_t}{1-\beta_1^t},
\qquad
\hat v_t=\frac{v_t}{1-\beta_2^t}.
$$

这叫**偏差修正**，不是在修改模型的偏置参数 $b$。真实训练的梯度分布会随参数变化，这个推导也不意味着最终更新方向在统计上无偏。

普通Adam的一步为：

$$
\theta_t
=\theta_{t-1}
-\eta_t\frac{\hat m_t}{\sqrt{\hat v_t}+\epsilon}.
$$

$\epsilon$ 是防止分母过小的小正数，本章为 $10^{-8}$，位于平方根外。它不是截断损失，也不是随意加上去的学习率。

手算首步：取 $\beta_1=0.9,\beta_2=0.99,g_1=2$，得到 $m_1=0.2,v_1=0.04$。修正后 $\hat m_1=2,\hat v_1=4$，学习率0.1时，更新幅度约为0.1，而SGD的幅度是0.2。相同的学习率数字，并不代表不同优化器迈出相同的一步。

本章用0.99作为 $\beta_2$ 便于核算；它不是PyTorch默认值。默认betas为(0.9,0.999)，本实验代码会显式覆盖。[Adam 文档](https://docs.pytorch.org/docs/2.8/generated/torch.optim.Adam.html)给出这些状态与参数的完整更新式。

同一张矩阵里，两列梯度若几乎指向同一方向，逐个数调步长能看见这种关系吗？读[Kimi K2 的矩阵例子](/zh-cn/models/kimi-k2#矩阵梯度里-不只有-大数字-和-小数字)，再对照[矩形矩阵的推导](/zh-cn/papers/kimi-k2#补读muon-矩形矩阵的-正交-是哪一侧)。在[五步近似实验](/zh-cn/labs/kimi-k2#实验二-五步近似与精度误差分开看)里把迭代次数减一，检查哪一个量先变。别把中间矩阵误当成更新后的参数。

## 运行指定梯度，检查每一步的数值

先不看最终损失。挑一个参数，逐步对照输入的梯度、优化器留下的状态和参数变化量。两个优化器拿到相同的梯度，步子也一定一样大吗？

[下载第四编 CPU 实验包](/labs/neural-networks/neural-networks-v1.zip)，按[第 402 课](./torch-tensors)准备环境。解压后，在能看到 `labs` 文件夹的那一层，用已安装 PyTorch 的 Python 运行下面这条命令。

~~~sh
python -X utf8 labs/15-batches-loss-optimization/batches_loss_optimization.py
~~~

以下代码没有拟合数据集，直接给 `.grad` 填入指定梯度，专门观察优化器。实际训练中这一步应由 `loss.backward()` 产生。

```python
import torch

factories = {
    "SGD": lambda p: torch.optim.SGD([p], lr=.1, foreach=False, fused=False),
    "Momentum": lambda p: torch.optim.SGD([p], lr=.1, momentum=.9,
                                         foreach=False, fused=False),
    "Adam": lambda p: torch.optim.Adam([p], lr=.1, betas=(.9, .99),
                                       eps=1e-8, weight_decay=0,
                                       foreach=False, fused=False),
    "AdamW": lambda p: torch.optim.AdamW([p], lr=.1, betas=(.9, .99),
                                         eps=1e-8, weight_decay=0,
                                         foreach=False, fused=False),
}
for name, create in factories.items():
    parameter = torch.nn.Parameter(torch.tensor(1., dtype=torch.float64))
    optimizer = create(parameter)
    values = []
    for gradient in [2., -1., 3.]:
        optimizer.zero_grad(set_to_none=True)
        parameter.grad = torch.tensor(gradient, dtype=torch.float64)
        optimizer.step()
        values.append(round(parameter.item(), 9))
    print(name, values)
```

输出约为：

| 规则 | 第一步后 | 第二步后 | 第三步后 |
|---|---:|---:|---:|
| SGD | 0.8 | 0.9 | 0.6 |
| Momentum | 0.8 | 0.72 | 0.348 |
| Adam | 0.9 | 0.873330058 | 0.809900837 |
| AdamW，衰减为0 | 0.9 | 0.873330058 | 0.809900837 |

这个表核对规则，不排名性能。就算换成真正的小数据训练，在同一个学习率下某条曲线更低，也不能推出这个算法普遍更好：输入尺度、批大小、初始化、训练步数、各自适合的学习率都可能改变结果。

### 同样四条数据，给两种规则各走五十步 {#equal-budget}

现在把指定梯度换成[练习用时的真实计算](./training-step#read-regression-log)。四条记录同时参加每次更新，起点都是零，目标都是平均平方误差。每次换规则或学习率都重建参数和优化器。先猜在学习率 0.05 时，第一步能不能复现上一章的 3.093125。

```python
import torch

torch.set_num_threads(1)
x = torch.tensor([1., 2., 4., 5.], dtype=torch.float64)
y = torch.tensor([3., 5., 8., 11.], dtype=torch.float64)
for rate in (0.01, 0.05):
    for rule in (torch.optim.SGD, torch.optim.AdamW):
        pair = torch.nn.Parameter(torch.zeros(2, dtype=x.dtype))
        opt = rule([pair], lr=rate, weight_decay=0., foreach=False, fused=False)
        for step in range(1, 51):
            opt.zero_grad(set_to_none=True)
            loss = (pair[0] * x + pair[1] - y).square().mean()
            loss.backward()
            opt.step()
            if step in (1, 5, 50):
                with torch.no_grad():
                    after = (pair[0] * x + pair[1] - y).square().mean()
                print(rate, rule.__name__, step, round(after.item(), 6))
```

<details><summary>第 1、5、50 次更新后，各自的损失是多少？</summary>

| 学习率 | 规则 | 1 次 | 5 次 | 50 次 |
| ---: | --- | ---: | ---: | ---: |
| 0.01 | SGD | 31.225725 | 3.458181 | 0.200091 |
| 0.01 | AdamW | 54.116850 | 51.622865 | 28.517102 |
| 0.05 | SGD | 3.093125 | 0.208529 | 0.169744 |
| 0.05 | AdamW | 51.621250 | 40.072367 | 0.261919 |

第一步两边得到的梯度都是 $[-50,-13.5]$。学习率 0.05 时，SGD 把斜率和偏置改到 2.5、0.675。AdamW 的两项首步梯度分别除以接近各自绝对值的数，两项参数都只走到约 0.05。从下一步开始，两边站的位置不同，算出的梯度也会跟着变。

这里关掉了两边的权重衰减。AdamW 使用默认的两项系数 0.9 和 0.999，与前面手算指定梯度时的第二项 0.99 有区别。只看 AdamW 的最后一列，换一次学习率就能让结果相差很远。四行比较限于这四条记录、两个学习率和固定的更新次数。

</details>

## Adam 的 L2 与 AdamW 的权重衰减

314讲过，给目标加 $\lambda\|\theta\|^2/2$，梯度会多出 $\lambda\theta$。对**无动量的普通SGD**：

$$
\begin{aligned}
\theta_t
&=\theta_{t-1}-\eta_t(g_t+\lambda\theta_{t-1})\\
&=(1-\eta_t\lambda)\theta_{t-1}-\eta_tg_t.
\end{aligned}
$$

这与按这个系数单独缩小参数等价。

但若把 $g_t+\lambda\theta_{t-1}$ 放进Adam，它会进入 $m_t,v_t$ 的历史统计，再接受逐元素的幅度缩放，通常不再等于单独乘 $1-\eta_t\lambda$。

**AdamW采用解耦权重衰减**：Adam的矩状态仍使用原任务梯度，参数单独按衰减系数缩小：

$$
\theta_t=(1-\eta_t\lambda)\theta_{t-1}
-\eta_t\frac{\hat m_t}{\sqrt{\hat v_t}+\epsilon}.
$$

“解耦”指衰减项不混进梯度矩估计，不表示衰减与学习率完全无关；公式里仍有 $\eta_t\lambda$。

一个只需一步的反例：全新参数 $\theta=1$，任务梯度为0，学习率0.1，衰减系数0.1。默认Adam先得到额外梯度0.1，经过首步归一化，参数约变成0.9；AdamW只把参数乘0.99，得到0.99。

```python
import torch

for kind in [torch.optim.Adam, torch.optim.AdamW]:
    parameter = torch.nn.Parameter(torch.tensor(1., dtype=torch.float64))
    optimizer = kind([parameter], lr=.1, betas=(.9, .99), eps=1e-8,
                     weight_decay=.1, foreach=False, fused=False)
    parameter.grad = torch.tensor(0., dtype=torch.float64)
    optimizer.step()
    state = optimizer.state[parameter]
    print(kind.__name__, round(parameter.item(), 9),
          state["exp_avg"].item(), state["exp_avg_sq"].item())
```

Adam约输出0.90000001，矩状态非零；AdamW输出0.99，两项矩仍为零。这里刻意给的是**实际保存的零梯度Tensor**，不是 `grad=None`。在本章使用的PyTorch版本中，AdamW会跳过 `grad=None` 的参数；不能将此例写成“参数完全没收到梯度也必然衰减”。

PyTorch2.8的 `Adam` 还提供 `decoupled_weight_decay=True`，显式打开后相当于AdamW的衰减方式。因此讨论代码时要看版本和选项，不能只看类名。[AdamW文档](https://docs.pytorch.org/docs/2.8/generated/torch.optim.AdamW.html)说明衰减不进入矩状态的设计。

把 `model.parameters()` 全交给一个有衰减的参数组时，偏置也在其中，优化器不会凭名字自动替你排除。是否给偏置等参数衰减，要按模型和训练配方明确分组；不能只在文字里说“不惩罚bias”，代码却把它交给同一衰减规则。

### 第一项梯度变为四倍，第一步能走多远？ {#first-adam-step}

拿同一个参数 0.3 做两遍试验，每次都清空优化器的历史。第一次给梯度约 0.037736528，第二次给它的四倍。这两个数来自[四个等长微批的实验](../../papers/ultrascale-pipeline#two-adam-steps)。

用没有动量和衰减的 SGD，学习率取 0.01，更新量是学习率乘梯度。若换成 AdamW，再设衰减系数为 0.01、$\epsilon=10^{-8}$，第一步会发生什么？

<details class="check-question"><summary>先把第一步的偏差修正代进去，四倍还剩多少？</summary>

一阶矩从 0 出发，第一步得到 $(1-\beta_1)g$，除以 $1-\beta_1$ 就是 $g$。二阶矩同理，修正后为 $g^2$，开方得到 $|g|$。代回去，第一步后的参数是

$$
0.3(1-0.01\times0.01)-0.01\frac{g}{|g|+10^{-8}}.
$$

两份梯度都为正，后面的分数都接近 1。因此两次的权重都约为 0.28997。若 $g$ 与 $\epsilon$ 大小相近，分数就不一定接近 1。到了下一步，还要把已有的矩带进去。可以[比较第一步乘四、第二步改乘三的结果](../../papers/ultrascale-pipeline#change-the-scale)。

</details>

### 同样填入 10⁻⁸，第一步为什么差了五倍多？ {#adam-epsilon}

把梯度换成 $10^{-8}$，学习率取 $0.1$，关闭权重衰减。沿用本章的 $\beta_1=0.9$、$\beta_2=0.99$。照上面的式子，第一步应该减去

$$
0.1\frac{10^{-8}}{10^{-8}+10^{-8}}=0.05.
$$

再翻到 [CS336 作业一第 32 页](https://github.com/stanford-cs336/assignment1-basics/blob/a158843b20107949f1a8d7df1b05cd33b9166712/cs336_assignment1_basics.pdf)的算法 1。第 7 行把偏差修正写进学习率。第一步，$\sqrt{1-0.99}$ 和 $1-0.9$ 都是 $0.1$，相除得到 1，调整后的学习率仍是 $0.1$。第 11 行用的是还没修正的矩。此时 $m_1=10^{-9}$，$\sqrt{v_1}=10^{-9}$。两处都把小量加在根号外，这次却只减去

$$
0.1\frac{10^{-9}}{10^{-9}+10^{-8}}=\frac{0.1}{11}\approx0.009091.
$$

**先看加法左边的数。** [PyTorch 的这段代码](https://github.com/pytorch/pytorch/blob/v2.8.0/torch/optim/adam.py#L516-L535)先把二阶矩的平方根除以修正系数，再加小量。讲义把同一个小量加到原来的平方根上。一个加在 $10^{-8}$ 上，另一个加在 $10^{-9}$ 上，影响自然不同。

先把梯度切到 2，看看差距缩小了多少。再切回 $10^{-8}$，选「沿用首步换算值」，从第 1 步切到第 10 步。条形的满格代表单步减去 0.1。图里的 `e-8` 表示乘以 $10^{-8}$。

<AdamEpsilon />

<details><summary>怎样每一步都对齐？试着把修正系数移到分母里</summary>

把 $q_t=\sqrt{1-\beta_2^t}$ 记在纸边。令 $\epsilon_P$ 是 PyTorch 收到的数，$\epsilon_C$ 是填进讲义的数。讲义一步中由梯度产生的减量为

$$
\begin{aligned}
\eta_t\frac{q_t}{1-\beta_1^t}
       \frac{m_t}{\sqrt{v_t}+\epsilon_C}
&=\eta_t\frac{m_t/(1-\beta_1^t)}
                  {\sqrt{v_t}/q_t+\epsilon_C/q_t} \\
&=\eta_t\frac{\hat m_t}{\sqrt{\hat v_t}+\epsilon_C/q_t}.
\end{aligned}
$$

再看 [Adam 原论文第 2 页](https://arxiv.org/pdf/1412.6980v9#page=2)。算法 1 的分母写作 $\sqrt{\hat v_t}+\epsilon$，第 2.1 节前面的重排式却写作 $\sqrt{v_t}+\hat\epsilon$。看清小帽子从哪个量上移到了哪个量上。若要求同一步的减量严格相等，上面的代数就给出了这两个小量的换算关系。

所以要让两边对同一组矩给出相同减量，可以用 $\epsilon_C=q_t\epsilon_P$。第一步换算得 $10^{-9}$。第十步 $q_t$ 已增至约 $0.30922$，需要约 $3.0922\times10^{-9}$。若还填首步的数，讲义公式会减去约 $0.07556$。选「每步重新换算」可以看到差距消失。

这里为了单独看清分母，每步都给相同的正梯度 $g$。所以 $\hat m_t=g$、$\hat v_t=g^2$，PyTorch 一边的减量保持不变。上面的等式本身只要求两边用同一组矩，梯度可以随步数变化。若恢复权重衰减，讲义第 8 行用原学习率做衰减，别把第 7 行调整过的学习率也用在那一项上。

</details>

<details><summary>用同一份矩状态复算第 1 步和第 10 步</summary>

每行依次打印步号、PyTorch 实际减量、讲义直接填原值的结果、讲义逐步换算的结果。两种手算都读取这一次更新刚写回的矩，避免比较时偷偷换了历史。

```python
import math
import torch

p = torch.nn.Parameter(torch.zeros(1, dtype=torch.float64))
opt = torch.optim.AdamW([p], lr=0.1, betas=(0.9, 0.99), eps=1e-8,
                        weight_decay=0, foreach=False, fused=False)
for t in range(1, 11):
    old = p.item()
    p.grad = torch.full_like(p, 1e-8)
    opt.step()
    m = opt.state[p]["exp_avg"].item()
    v = opt.state[p]["exp_avg_sq"].item()
    q = math.sqrt(1 - 0.99**t)
    rate = 0.1 * q / (1 - 0.9**t)
    if t in (1, 10):
        print(t, old - p.item(), rate * m / (math.sqrt(v) + 1e-8),
              rate * m / (math.sqrt(v) + 1e-8 * q))
```

保留六位小数，第一行是 `1  0.050000  0.009091  0.050000`，第二行是 `10  0.050000  0.023619  0.050000`。这里只比较该步的减量。把第十步的参数值直接当成第十步减量，会把前九步也算进去。

[同版作业的测试](https://github.com/stanford-cs336/assignment1-basics/blob/a158843b20107949f1a8d7df1b05cd33b9166712/tests/test_optimizer.py#L7-L48)用一个三输入、两输出的线性层更新 1,000 次。它先按容差和 PyTorch 比较，未通过再比保存的参考值。按这个输入设计，本书分别用 PyTorch 和按讲义公式写的更新做了对照，六个权重最后的最大绝对差约为 $5.96\times10^{-8}$，能通过绝对容差 $10^{-4}$ 的比较。若只看这次比较，能推断两种写法对任何梯度都相同吗？回到开头的 $10^{-8}$ 就有一个反例。[核对程序与结果](https://github.com/DocJlm/llm-from-zero/blob/main/research/first-edition-review/adam-epsilon-20261230.md)

</details>

<details><summary>把分母对齐以后，为什么一步得到 0.930，另一步得到 0.931？</summary>

还要查**衰减乘在谁身上**。把参数初值改为 1，学习率仍是 0.1，衰减系数设为 0.2。这样，每做一次衰减，就要乘 $1-0.1\times0.2=0.98$。沿用刚才的微小正梯度，按第一步的系数换算小量，让两边由梯度产生的减量都为 0.05。

- 先衰减旧权重，再减去 0.05，结果是 $1\times0.98-0.05=0.930$。
- 先减去 0.05，再对新权重做衰减，结果是 $(1-0.05)\times0.98=0.931$。

[PyTorch 的单张量实现](https://github.com/pytorch/pytorch/blob/v2.8.0/torch/optim/adam.py#L405-L411)先做衰减。[这份练习代码](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment2-systems/src/cs336_basics/optimizer.py#L55-L84)在第 78 行减去更新量，第 80 行又把改过的参数用于衰减。后一种写法把刚减去的 0.05 也缩小了 2%，正好多留下 0.001。即使完全没有舍入误差，也会有这项差。

试着把梯度反号。现在梯度带来的动作是加上 0.05。先衰减会得到 1.030，后衰减会得到 1.029，大小关系也反过来了。若给出零梯度且两个矩都从零开始，两边都得到 0.98，只试这个输入就看不出先后顺序。[查看八组逐项对照](https://github.com/DocJlm/llm-from-zero/blob/main/research/reading/optimizer-order-20261230.md)

</details>

<details><summary>原论文里也写着 λ，能把数值直接抄进优化器吗？</summary>

在 [AdamW 原论文第 3 页算法 2](https://arxiv.org/pdf/1711.05101v3#page=3)里，$\alpha$ 是基础学习率，$\eta_t$ 是调度器给的倍率。读解耦衰减这一支，参数每步因衰减而缩小的比例是 $\eta_t\lambda$。本章的 $\eta_t$ 已经是实际学习率。为了不混用两个记号，暂把论文里的倍率叫 $s_t$，实际学习率就写成 $s_t\alpha$。

按本文的 PyTorch 设置，衰减比例是实际学习率乘 `weight_decay`。要和论文的 $s_t\lambda$ 对上，取 $\alpha>0$，令 `weight_decay` 等于 $\lambda/\alpha$。例如倍率为 1、基础学习率为 0.1、论文里的衰减系数为 0.02，想保留旧权重的 98%，这里应填 0.2。若照抄 0.02，就会保留 99.8%。换实现时，先算它究竟拿哪个数去乘旧权重。

</details>

## step、epoch和学习率，各自用什么钟

**step**在训练记录里通常指一次参数更新，即一次 `optimizer.step()`。**epoch**是一轮数据遍历。407的四条记录每批3条，若每批更新一次，一轮有两个step；若把两批累积起来才更新，一轮只有一个step。

学习率可以固定，也可以随着训练推进变化。控制这一变化的对象叫**学习率调度器（scheduler）**。它不会猜测你说的“每隔两次”是两批、两次更新还是两轮；调用它的位置决定含义。

例如StepLR每经过指定数量的调度推进，就把学习率乘一个系数。下面明确在**每次参数更新后**推进一次：

```python
import torch

parameter = torch.nn.Parameter(torch.tensor(1., dtype=torch.float64))
optimizer = torch.optim.SGD([parameter], lr=.1, foreach=False, fused=False)
scheduler = torch.optim.lr_scheduler.StepLR(optimizer, step_size=2, gamma=.5)
for update in range(5):
    optimizer.zero_grad(set_to_none=True)
    parameter.grad = torch.tensor(1., dtype=torch.float64)
    used_lr = optimizer.param_groups[0]["lr"]
    optimizer.step()
    scheduler.step()
    next_lr = optimizer.param_groups[0]["lr"]
    print(update + 1, used_lr, next_lr, round(parameter.item(), 6))
```

五次更新实际使用的学习率为：

$$
[0.1,\ 0.1,\ 0.05,\ 0.05,\ 0.025].
$$

第一次调度后下次仍为0.1，第二次调度后下次变为0.05。若把 `scheduler.step()` 放在每轮数据循环外面，则相同的 `step_size=2` 变为每两轮推进到一个衰减点。

本章先执行 `optimizer.step()`，再执行调度，避免提前跳过预期的第一段学习率。打印当前学习率时也要说明是“这次用过的”还是“下次将用的”。[StepLR示例](https://docs.pytorch.org/docs/2.8/generated/torch.optim.lr_scheduler.StepLR.html)展示了按epoch调用的安排；我们的代码明确改成按更新次数调用。

有些训练配方先逐渐增大学习率，称为**预热（warmup）**，再保持或降低；这也是一个随进度变化的计划，不是额外求导步骤。预热长度与后续曲线必须说明按更新、样本还是token计数。没有一种学习率曲线能仅凭名称保证稳定训练。

## 显存只装得下一小批，怎样模拟一次大批更新

假设仍希望用四条回归记录的平均梯度更新一次，但每次只能计算3条。这时可以将四条拆成 **microbatch（微批次）**：先计算前三条并反传，再计算最后一条并反传，期间不更新参数，最后只做一次step。

这是**梯度累积**。它利用梯度对损失求和的线性关系：

$$
\nabla_\theta\left(\frac1N\sum_{i=1}^{N}\ell_i\right)
=\frac1N\sum_{i=1}^{N}\nabla_\theta\ell_i.
$$

设微批次 $k$ 有 $n_k$ 条，批内平均损失为 $\bar L_k$，总数 $N=\sum_kn_k$，则正确的大批损失为：

$$
L=\sum_k\frac{n_k}{N}\bar L_k.
$$

3+1拆分时，两个均值应分别乘3/4和1/4，不能都除以微批次数2。更不容易写错的方式是：每个微批次先求loss总和，都除以**整次更新的总分母**。

下面同一段代码独立跑三种模式，模型均从零开始：

```python
import torch
from torch import nn
from torch.nn import functional as F

x = torch.tensor([[1.], [2.], [4.], [5.]], dtype=torch.float64)
y = torch.tensor([[3.], [5.], [8.], [11.]], dtype=torch.float64)
for mode in ["large", "weighted", "wrong_equal"]:
    model = nn.Linear(1, 1, dtype=torch.float64)
    with torch.no_grad():
        model.weight.zero_()
        model.bias.zero_()
    optimizer = torch.optim.SGD(model.parameters(), lr=.05, foreach=False, fused=False)
    optimizer.zero_grad(set_to_none=True)
    if mode == "large":
        F.mse_loss(model(x), y).backward()
    else:
        for part in [slice(0, 3), slice(3, 4)]:
            loss_sum = F.mse_loss(model(x[part]), y[part], reduction="sum")
            if mode == "weighted":
                loss = loss_sum / y.numel()
            else:
                loss = loss_sum / y[part].numel() / 2
            loss.backward()
    gradients = [model.weight.grad.item(), model.bias.grad.item()]
    optimizer.step()
    print(mode, gradients, model.weight.item(), model.bias.item())
```

大批次与正确累积都得到梯度 $[-50,-13.5]$，一步后参数为 $w=2.5,b=0.675$。错误等权累积得到 $[-70,-49/3]$，参数变成 $w=3.5,b\approx0.816667$。

可以直接手算为什么：前三条在零参数处的平均权重梯度是 $-30$，最后一条为 $-110$。正确加权为 $(-30)(3/4)+(-110)(1/4)=-50$；错误各占一半则得到 $-70$。

## 累积等价需要哪些条件

上面的等价成立，是因为每条损失可相加、微批次之间参数未变化，模型也没有依赖“本批其他样本”的计算。浮点相加顺序改变时，允许出现很小的舍入差异，不应要求所有设备逐位一致。

若每个微批次后都执行 `optimizer.step()`，下一批就使用新参数，已经不是同一个大批更新。原回归数据按3条更新一次、再按1条更新一次，会得到约 $w=2.983333,b=0.83$。不是哪段代码必然错，而是它执行了另一个训练安排。

使用Adam等有状态优化器时，微批次之间也不能更新矩状态或推进优化器step计数。学习率调度若按优化器更新计数，同样只在最终那次step之后调用一次。

有随机前向行为或依赖批内统计的模块时，改变微批次可能改变前向结果。那些情况需要额外分析，本章不把当前Linear例子的等价推广到所有网络。

最后不足预设累积次数时，也应根据实际收到的样本总数归一化，而不是仍除以一个较大的计划值。对于有mask的序列目标，应使用这次更新的总有效位置数；有加权CE时，还应按408明确的权重分母计算。要么提前知道这个总分母，要么先累积总和梯度，再在step前统一除以实际分母。

不需要把多次前向的全部loss Tensor存在列表里最后一起反传。每个微批次及时 `backward`，让参数梯度相加，可以释放已用计算图。这里只讨论普通梯度累积，没有要求保留上一批计算图。

## 六个练习

### 1. 动量第二步

参数初值1，学习率0.1，动量0.9，梯度依次为2、−1，无衰减和dampening。两步后的动量和参数各是多少？

<details><summary>展开解答</summary>

第一步动量2，参数0.8。第二步动量 $0.9(2)-1=0.8$，参数 $0.8-0.1(0.8)=0.72$。当前梯度反号后，历史方向仍影响更新。

</details>

### 2. Adam首步修正

梯度为2，$\beta_1=0.9,\beta_2=0.99$，矩初值为零。$m_1,v_1,\hat m_1,\hat v_1$分别是多少？

<details><summary>展开解答</summary>

分别为0.2、0.04、2、4。前两项是移动平均状态，后两项除去了首步零初值导致的缩小。$v_1$不是梯度方差；它没有减去一阶矩平方。

</details>

### 3. L2与解耦衰减

在零任务梯度、参数1、学习率0.1、衰减系数0.1、全新状态下，为什么默认Adam约到0.9，而AdamW到0.99？

<details><summary>展开解答</summary>

默认Adam把L2梯度0.1送入矩估计，修正后的比值约为0.1/0.1=1，因而更新约0.1。AdamW的任务梯度与矩都为零，只执行 $1\times(1-0.1\times0.1)=0.99$。本题要求保存了零梯度Tensor，不能换成grad=None。

</details>

### 4. 累积的权重

两次微批次分别有5条和2条，每条一个有效输出。已有两个批内mean，模拟一次7条的大批更新时各乘多少？

<details><summary>展开解答</summary>

分别乘5/7与2/7，再各自反传并最后更新一次。两次都除以2会让第二组每条记录权重更大。若还有mask或类别权重，分母须按损失定义重新核定。

</details>

### 5. 轮数与更新数

10条数据每批4条、保留最后一批，一轮有3批。每3个微批次累积一次更新，一轮有多少optimizer step？最后2条应当按4条计入归一化吗？

<details><summary>展开解答</summary>

一轮只有一次optimizer step，前向分成4、4、2三次。总数是10，不是12，应按实际10条归一化。按更新计数的scheduler本轮也只推进一次。

</details>

### 6. 调度记录

初始lr=0.1，StepLR每2次推进乘0.5；每次optimizer.step之后调用scheduler.step。第2次更新用多少lr，完成调度后下次是多少？

<details><summary>展开解答</summary>

第2次仍使用0.1，随后调度把下次lr改为0.05。若日志只写一个lr而不标它对应更新前还是调度后，容易把训练过程错开一步。

</details>

仓库 `labs/15-batches-loss-optimization` 保留了分批、损失输入、指定梯度观测与真实回归更新的完整代码。它们共同检查一件事：数据分母、梯度尺度、优化器状态和更新次数，必须描述同一个训练过程。
