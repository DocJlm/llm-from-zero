---
id: course-controlling-policy-changes
title: 为什么不让策略一次变太多
description: 从同一批旧回答出发，分清old、current和reference，逐步解释熵、KL方向、三种采样估计、计算图与前缀分布，再用有限概率表核对梯度和归约方式。
kind: course
part: 第十一编 · 强化学习与推理模型
order: 1104
prerequisites:
  - id: course-baselines-values-advantages
    title: 这次比平常好多少：基线、价值与优势估计
    link: /zh-cn/course/11-reinforcement/baselines-values-advantages
  - id: course-direct-preference-optimization
    title: 不单独训练奖励模型：DPO 怎样直接学习偏好
    link: /zh-cn/course/10-finetuning/direct-preference-optimization
related:
  - course-policy-gradients-from-expectations
  - course-learning-from-a-teacher
  - paper-seed-thinking
goals:
  - 说明old、current和reference各自承担的角色
  - 区分熵、两个方向的KL、完整词表求和与采样估计
  - 核查k1、k2、k3的支持集条件和梯度路径
  - 把单token比较接到完整回答，解释前缀分布和未来项
  - 说明奖励尺度、KL系数与归约分母怎样影响目标
code: labs/60-policy-divergence/run_lab.py
sources:
  - title: Approximating KL Divergence
    url: http://joschu.net/blog/kl-approx.html
    version: John Schulman作者博客，2020-03-07；完整正文、公式、两表及代码
  - title: Trust Region Policy Optimization
    url: https://arxiv.org/abs/1502.05477v5
    version: v5，2017-04-20；方法首稿2015，本章限策略变化与约束含义
  - title: Direct Preference Optimization
    url: https://arxiv.org/abs/2305.18290v3
    version: 接续1007的固定奖励与参考KL目标，不重述DPO损失推导
  - title: Lab60：概率变了多少，梯度从哪条路来
    url: https://github.com/DocJlm/llm-from-zero/tree/main/labs/60-policy-divergence
    version: cpu-formal-v1；固定三事件与两步树，0训练、0抽样
---

<script setup>
import KlGradient from '../../../.vitepress/theme/components/KlGradient.vue'
</script>

# 为什么不让策略一次变太多

学习助手先回答了一批题，然后根据分数调整参数。调整一次以后，我们还想继续利用这批回答，再训练几步。

这里有一个变化很容易漏掉：旧回答是在修改参数之前生成的。如果某种开头原来很少出现，更新后却变得很常见，模型接下来遇到的后续前缀也会改变。旧批次中“表现不错”的动作，未必覆盖了新策略将要频繁遇到的情况。

还有另一件要关心的事。助手原来会给例子、会承认不知道、会遵守输出格式。新的评分标准也许只检查数学答案。平均分提高时，我们仍希望检查原有行为偏离了多少。

这两件事需要两个参照：一个记录**本轮从哪里出发**，另一个记录**希望保留哪套行为**。先把它们分清，再讨论训练日志里经常出现的熵、KL和概率比。

下载[第十一编 CPU 实验包](/labs/reinforcement-experiments/reinforcement-experiments.zip)，解压后从包含 `labs` 的目录运行。Lab60 分开保存完整分布的散度和抽中一个动作时的估计值。

## 同一个助手，为什么会留三套概率

固定一个问题和回答前缀，暂时只允许下一个token是A、B、C。这是方便算账的教学词表，不是真实中文分词的结果。

| 角色 | A | B | C | 它记录什么 |
|---|---:|---:|---:|---|
| old | .50 | .25 | .25 | 生成这一批数据时的概率 |
| current | .20 | .30 | .50 | 正在更新的模型现在给出的概率 |
| reference | .10 | .60 | .30 | 用来比较原有行为的参考概率 |

**old**也常叫behavior policy，即产生这批行为的策略。拿同一批回答训练时，这份快照应保持不变。等下一轮重新生成数据，才记录新的采样快照。

**current**是当前参数。一次更新以后，它可能已经不同于old。前章普通策略梯度在采样点上的推导，不能不加条件地套到任意偏离后的参数。

**reference**是另一个明确指定的参照，例如开始强化学习前的SFT模型。本章把它固定下来；其他配方若定期更新reference，必须说明更新时间。reference和old有时恰好相同，但它们承担的角色仍不同。

因此，训练记录中至少有两种比较：

- 比较old与current，问这一轮改了多少。
- 比较current与reference，问离参考行为有多远。

刚采完数据时，current=old，第一种比较为0；reference如果更早就固定了，第二种比较仍可能不为0。不能只把变量都命名成`old_model`，然后希望读代码的人猜中各自用途。

参考模型需要停止参数更新和相应反传。`eval()`主要改变Dropout等模块的运行模式，本身并不会把所有参数冻结；这与前面的[DPO实验](../10-finetuning/direct-preference-optimization)是同一个工程问题。

## 熵看有多分散，KL还要问“跟谁比”

先看两行概率：`(.2,.3,.5)`和`(.5,.3,.2)`。它们只是把A、C的概率交换了。两行同样分散，但偏爱的token已经变了。

衡量一行概率有多分散，常用**熵**：

$$
H(c)=-\sum_i c_i\log c_i.
$$

$c_i$是第i个token的概率。这里使用自然对数，单位叫nats；它不是正确率，也不是百分比。固定有限词表时，概率全集中在一项上的熵为0，均匀分布达到最大的熵$\log V$，$V$是词表大小。

前面两行的熵都约为1.029653。熵没有告诉我们概率移给了谁。如果参考分布偏爱“给例子”，把概率转到“直接下结论”可能仍保持相同的熵。

要比较两套概率，需要把事件一一对齐。记current为$c$，reference为$r$，定义：

$$
D_{\mathrm{KL}}(c\|r)
=\sum_i c_i\log\frac{c_i}{r_i}.
$$

这个量叫**KL散度**。它按左边的$c$加权，比较每个事件在两套分布里的概率。对于本章三事件表：

$$
\begin{aligned}
D_{\mathrm{KL}}(c\|r)
&=.2\log2+.3\log(1/2)\\
&\quad+.5\log(5/3)\\
&\approx .186098.
\end{aligned}
$$

把方向反过来，权重也跟着改：

$$
D_{\mathrm{KL}}(r\|c)\approx .193326.
$$

两个数不同。看到某个实现写“forward”或“reverse”时，还要看它把哪一方当作基准；写出分布名字和公式更可靠。

完整KL非负，两个分布相同时为0。它也不应被读成普通几何距离或“改变了18.6%”。[1007](../10-finetuning/direct-preference-optimization)已经用对数凹性证明过非负性，本章稍后会看到：完整KL非负，不代表每个采样token记下的数都非负。

熵和KL有一个有用的特殊关系。若参考分布在**同一个有限词表**上均匀，$u_i=1/V$，则：

$$
\begin{aligned}
D_{\mathrm{KL}}(c\|u)
&=\sum_i c_i\log c_i+\log V\sum_i c_i\\
&=\log V-H(c).
\end{aligned}
$$

所以朝均匀分布减小这项KL，相当于增大熵。参考是一个非均匀的SFT模型时，就不能直接这样替换。即使熵提高，也只说明选择概率更分散；这些新选择是否有帮助，需要任务评价，不能由熵单独判断。

## 两种约束，分别放在哪里

在固定前缀上，$D_{\mathrm{KL}}(old\|current)$可以用来观察当前策略离本轮采样点多远。本章表中它约为.239278。这个数比较的是行为概率，不是权重文件中的参数差了多少。

另一种用途是在目标中加入reference代价。仍固定一个前缀，并假定每个动作的任务奖励$R_i$已给定，可以写：

$$
J(c)=\sum_i c_iR_i
-\beta D_{\mathrm{KL}}(c\|r)
+\alpha H(c).
$$

$\beta\ge0$控制偏离reference的代价，$\alpha\ge0$控制熵奖励。第一项让模型多选高奖励动作；第二项计入行为偏离；第三项鼓励这行概率保持一定分散程度。实际配方可能只采用其中部分项。

一旦改成完整回答、多个问题或许多前缀，还要写清每项在哪个分布下平均，是否按回答长度归一化。不能只复制这三个符号，就认为各个实现优化了同一个目标。

**惩罚项**和**硬约束**也不同。给每单位KL扣一些分，允许优化器在奖励与偏离之间作取舍；要求KL始终不超过某个上限，则是另一个优化问题。计算某批前缀上的平均KL，也不代表每个前缀都满足同一上限。

TRPO研究了限制策略变化与局部目标可靠性之间的关系。它的理论保证有准确优势、最大状态差异等条件，实际算法还做了近似。本章先学会把变化量算清，下一章再接TRPO和PPO怎样利用这些信息；小KL本身不保证事实正确、奖励没有漏洞或每次更新都提高任务表现。[TRPO原论文，第3页](https://arxiv.org/pdf/1502.05477v5)

## 日志里的一项“KL”，可能只看了抽中的词

对真实语言模型，一个前缀可能对应几万项词表。若保留两套完整分布，就能沿词表求和。批量张量可能是`[B,T,V]`：B个回答、T个位置、V个token事件。求每个位置的完整KL后，形状变成`[B,T]`。

有时日志只保存被选中token的两个log概率，形状从一开始就是`[B,T]`。这时无法恢复整行词表，只能构造一个采样估计。

为避免把角色与字母绑死，下面暂用$q$表示**实际采样分布**、$p$表示**比较分布**。令：

$$
\begin{gathered}
u_i=\frac{p_i}{q_i},\\
D_{\mathrm{KL}}(q\|p)
=\mathbb E_{i\sim q}[-\log u_i].
\end{gathered}
$$

如果q=current、p=reference，抽到B时：

$$
-\log u_B=\log\frac{.3}{.6}=-\log2<0.
$$

它表示reference给这一个事件的概率更高。这个样本的log比值为负很正常；把三个事件按current概率加权以后，完整KL仍是.186098。

如果实际用了top-k、top-p、不同温度或硬过滤，抽样分布可能已经不同于原始softmax。公式中的q应对上实际分布。只保存原始模型logprob，却按另一套解码分布采样，不能直接引用这条期望恒等式。

## k1、k2、k3：先看数值估计在做什么

Schulman的[KL估计博客](http://joschu.net/blog/kl-approx.html)讨论了三种常见写法。保持$i\sim q$、$u=p/q$：

$$
\begin{aligned}
k_1&=-\log u,\\
k_2&=\frac12(\log u)^2,\\
k_3&=(u-1)-\log u.
\end{aligned}
$$

在本章current/reference表上，各事件的数值如下：

| 事件 | q=current | p=reference | k1 | k2 | k3 |
|---|---:|---:|---:|---:|---:|
| A | .2 | .1 | .693147 | .240227 | .193147 |
| B | .3 | .6 | −.693147 | .240227 | .306853 |
| C | .5 | .3 | .510826 | .130471 | .110826 |
| 按q加权的均值 | | | .186098 | .185349 | .186098 |

这里把三个事件全部列出求和，没有抽样。所谓k1或k3“无偏”，是说真按q抽样时，其平均值的期望等于目标KL；某一批有限样本仍可能偏离这个数。

### k3加了一项，为什么均值没变

当p没有概率落在q完全抽不到的事件上时：

$$
\begin{aligned}
\mathbb E_q[u-1]
&=\sum_iq_i\frac{p_i}{q_i}-1\\
&=\sum_i p_i-1=0.
\end{aligned}
$$

所以k3是在k1上加了一个均值为0的量。这种改写称为**控制变量**。又因为$\log u\le u-1$，每个k3都非负。

这对观察KL很方便，但不能接着说k3在所有分布下方差都更小。若q给某个token概率.001、p给它.5，概率比就是500；它虽然很少被抽到，一旦出现却会带来很大的k3。估计器的方差仍取决于具体分布。

### k2为什么常常接近，又不能当成相等

在两套分布很接近时，写$u=1+\delta$，其中$\delta$很小。对数展开给出：

$$
\log(1+\delta)=\delta-\frac{\delta^2}{2}+O(\delta^3).
$$

因此k2和k3的开头都是$\delta^2/2$。k1还含有$-\delta$，而满足前面条件时$\mathbb E_q[\delta]=0$。这说明它们的均值具有相同的局部二阶近似。

“局部”不能省掉：本例k2已经与KL不完全相同，分布走得更远时偏差也可能更明显。这里只依靠附近的展开，不需要把$.5(\log u)^2$的生成函数当作全域凸函数；它的二阶导数$(1-\log u)/u^2$在$u>e$时已经为负。

### 支持集条件怎样在代码里出问题

一个分布有正概率的事件集合，叫作它的**支持集**。在这里的有限离散词表上，只要某个事件的q概率大于0、p概率等于0，$D_{\mathrm{KL}}(q\|p)$就为正无穷。

k3还多用了一步$\mathbb E_q[p/q]=1$，需要p不能在q完全抽不到的地方藏着概率。例如：

$$
q=(1,0),\qquad p=(.5,.5).
$$

q只能抽到第一项。完整KL是$\log2$，但此时$\mathbb E_q[p/q]=.5$，所以k3的均值是$\log2-.5$，已经不等于KL。

普通同词表、全正的softmax通常满足这些支持条件，硬截断或词表不对应时需要另查。悄悄加epsilon、把负k1夹成0、裁剪比率，都会改变正在计算的量。数值稳定可以使用`log_softmax`或`expm1`等实现，但“改了分布”应当作为配方的一部分说明。

## 继续往下：数值估计正确，反向传播为什么还会错

到这里，我们一直在比较数值。若把某个估计器直接放进loss，还要问：**当前参数出现在哪些地方？**

假设抽样分布$q_\theta$本身也随参数变化，某个事件上的数值为$k_\theta(i)$。从有限求和展开：

$$
\begin{aligned}
&\nabla_\theta\sum_iq_\theta(i)k_\theta(i)\\
&=\sum_iq_\theta(i)\nabla_\theta k_\theta(i)\\
&\quad+\sum_i k_\theta(i)\nabla_\theta q_\theta(i)\\
&=\mathbb E_{q_\theta}[\nabla_\theta k_\theta]\\
&\quad+\mathbb E_{q_\theta}[k_\theta\nabla_\theta\log q_\theta].
\end{aligned}
$$

第一项是在已选事件上改变数值；第二项来自改变“各事件出现的概率”。这个第二项，就是1102里见过的score-function形式。

把采出来的离散token当固定数据，只对它的k直接反传，通常只得到第一项。是否已经通过另一个策略梯度项处理了第二项，要看整个目标和代码，不能只检查有没有`detach()`。

### 情况一：q是固定old，p是current

这时外面的old权重不随当前参数变化。在完整支持等条件下，k1与k3的期望都是$D_{\mathrm{KL}}(old\|current)$；对current的logit求导，期望也相同：

$$
\begin{gathered}
\frac{\partial D_{\mathrm{KL}}(old\|current)}{\partial z_i}
\\=current_i-old_i.
\end{gathered}
$$

本章表上得到$(-.3,.05,.25)$。有限样本的k1/k3梯度仍可能不同，但按固定old精确加权后是一致的。

### 情况二：q是current，p是固定reference

这时current既决定抽样，也出现在k的表达式里。对于k1：

$$
k_1(i)=\log current_i-\log reference_i.
$$

固定抽中的i直接求导，只得到$\nabla\log current_i$。它在current分布下的期望为0：

$$
\begin{gathered}
\sum_i current_i\nabla\log current_i\\
=\nabla\sum_i current_i=0.
\end{gathered}
$$

完整KL的梯度一般不为0。对于softmax logits，令$K=D_{\mathrm{KL}}(c\|r)$，可得：

$$
\frac{\partial K}{\partial z_i}
=c_i\left(\log\frac{c_i}{r_i}-K\right).
$$

Lab60在同一个参数点得到：

| 求导对象 | 前向值 | 对current三个logit的梯度 |
|---|---:|---|
| 完整KL(c\|r) | .186098094 | [.101409817,−.263773582,.162363765] |
| 固定样本直接k1导数的期望 | .186098094 | [0,0,0] |
| 固定样本直接k3导数的期望 | .186098094 | [.1,−.3,.2] |

三行前向值相同，梯度不同。k3的直接导数是$(1-r_i/c_i)\nabla\log c_i$；按c平均后，对logits得到$c-r$，也没有自动变成完整KL梯度。

这不是说训练中不能使用k3，或者所有停止梯度都不对。它说明：数值无偏只解决“平均算出来是什么”；梯度还要看采样分布与计算图中的每条路径。

### k2 的数值有偏，直接求导却能对上？ {#square-log-gradient}

先看一个反常的组合。保留上面三行概率，选 k2，固定外层权重。你会看到，按 current 加权的 k2 约为 0.185349，与完整 KL 不相等。可对三个 logit 求出的导数，竟然都对上了。再把外层权重也接进计算图，数值没动，导数却变了。

<KlGradient />

要解释这件事，先把 $d_i=\log c_i-\log r_i$ 写在纸上。k2 就是 $d_i^2/2$。给定抽到的事件 $i$，对它单独求导：

$$
\nabla_\theta k_2(i)
=d_i\nabla_\theta\log c_i.
$$

因为 reference 固定，右边正好是 k1 的数值乘上 current 的 score。按当前概率对三项求平均：

$$
\begin{aligned}
\sum_i c_i\nabla_\theta k_2(i)
&=\sum_i d_i\nabla_\theta c_i\\
&=\nabla_\theta D_{\rm KL}(c\|r).
\end{aligned}
$$

最后一个等号里，完整 KL 求导本来还会出现 $\sum_i c_i\nabla_\theta\log c_i$，但这项等于 $\nabla_\theta 1=0$。所以这一次，固定外层权重计算出的 k2 梯度正好给出了想要的方向。若外层权重也跟着求导，就又多出 $\sum_i k_2(i)\nabla_\theta c_i$，求的是 k2 均值的梯度。

可以再试两次。保持 k2，交换 A 和 C 的概率，看看这个关系是否还在。然后让 current 和 reference 相同。此时三种写法的值和梯度都为零，只用这一个测试点，根本看不出有没有漏掉一条求导路径。

这里有三个前提。两行概率对应同一组事件且都为正，reference 固定，外层使用**求导点的 current 概率**。若拿 old 的记录反复更新，不能直接套这个结论。即使用 current 抽样，单次抽到的一个词也未必给出整行的精确梯度。

## 用几行代码看见这两条路径

下面遍历三个事件并按current精确加权，用来代表相应样本梯度的期望。它没有真的随机抽token。

```python
import torch

torch.set_num_threads(1)
z = torch.tensor([.2, .3, .5], dtype=torch.float64).log()
z.requires_grad_()
reference = torch.tensor([.1, .6, .3], dtype=torch.float64)
logc = z.log_softmax(dim=0)       # [3]
c = logc.exp()                  # [3]
log_ratio = reference.log() - logc
k1 = -log_ratio
k3 = torch.expm1(log_ratio) - log_ratio

full_kl = (c * k1).sum()
direct_k1 = (c.detach() * k1).sum()
direct_k3 = (c.detach() * k3).sum()
# 这个标量为产生“直接项 + score项”而构造，前向值不叫KL。
corrected_k3 = (
    c.detach() * (k3 + k3.detach() * logc)
).sum()

objectives = {
    "完整KL": full_kl,
    "直接k1": direct_k1,
    "直接k3": direct_k3,
    "k3补score项": corrected_k3,
}
for name, objective in objectives.items():
    gradient = torch.autograd.grad(objective, z, retain_graph=True)[0]
    print(name, gradient.tolist())
```

`z`是3个可训练logit；reference是固定常量；所有中间概率和k数组形状都是`[3]`。每个标量对同一组z求导，没有更新z。

`c.detach()`保留当前概率的数值，切断它作为外部权重的梯度。`k3.detach()*logc`提供score项；另一份没有detach的k3保留直接项。因此最后一行的梯度会与完整KL相同。

但`corrected_k3`的前向数值不是KL。它约为−.025316，只是一个产生所需梯度的代理标量。像1102中的策略梯度loss一样，不能把它的数值直接当作任务指标。

另外，detach没有把“current产生的数据”改造成统计上独立于current的数据。1103里自包含baseline的样本依赖不会被detach修好；这里缺失的分布导数，也不会因为变量名称写成`fixed_probs`就自行补上。

## 把token加起来，何时得到整个回答的KL

固定问题x，一条回答y包含一串动作。若两套模型使用同一个事件空间，EOS和长度上限规则也已定义，完整序列概率可写为条件概率的乘积。

令$h_t=(x,y_{<t})$表示第t个动作之前的前缀。对current记$C$，reference记$R$，有：

$$
\begin{gathered}
D_{\mathrm{KL}}(C(y\mid x)\|R(y\mid x))\\
=\mathbb E_{y\sim C}
\left[\log\frac{C(y\mid x)}{R(y\mid x)}\right]\\
=\mathbb E_{y\sim C}
\left[\sum_t\log\frac{C(y_t\mid h_t)}{R(y_t\mid h_t)}\right].
\end{gathered}
$$

对每个前缀的下一token再取条件期望，就等于**current自己遇到的前缀分布下**，局部完整token KL的和。

前缀分布这一句很重要。沿用研究里的一棵两步树：

| 前缀 | current下一步选A | reference下一步选A | old下一步选A |
|---|---:|---:|---:|
| 起点 | .4 | .5 | .7 |
| 已选A | .8 | .6 | .9 |
| 已选B | .3 | .1 | .2 |

每次还有选B的互补概率；两步以后任务结束。记三个前缀上的current-reference完整KL为$K_0,K_A,K_B$。它们约为.020136、.091516、.153664。

完整序列KL是：

$$
\begin{aligned}
K_{\rm seq}&=K_0+.4K_A+.6K_B\\
&\approx .1489401544.
\end{aligned}
$$

独立列出AA、AB、BA、BB的完整概率，current为`[.32,.08,.18,.42]`，reference为`[.3,.2,.05,.45]`，直接算四项序列KL也得到同一数。

若把后继前缀权重换成old的.7/.3，则为：

$$
K_0+.7K_A+.3K_B\approx .1302959449.
$$

这个数可以作为旧前缀上的诊断，但它已不是当前完整序列分布的KL。对当前动作乘一个概率比，也不会顺带修正“怎么走到此前缀”的频率；前面动作造成的分布变化还在。

### 即使每行词表KL都精确，仍可能漏掉前缀梯度

让根选A概率为$p_0=\sigma(z_0)$。完整目标是：

$$
K_{\rm seq}=K_0+p_0K_A+(1-p_0)K_B.
$$

若先把$p_0$作为权重detach，再对局部K求导，根处会少：

$$
p_0(1-p_0)(K_A-K_B).
$$

本例这项约为−.0149153676。冻结前缀权重的根梯度为−.0973116259；完整序列根梯度为−.1122269935。

这与[蒸馏章节的学生前缀](../10-finetuning/learning-from-a-teacher)相连：固定给定前缀的分布匹配，以及允许学生改变前缀出现概率的完整目标，可以有不同梯度。局部精确求和并不能解决外层权重的求导问题。

### 为什么完整序列反馈里会出现“后面的KL”

把每步已选token的log比值记作：

$$
\begin{gathered}
\ell_t=\log C_\theta(a_t\mid h_t)-\log R(a_t\mid h_t),\\
L=\sum_t\ell_t.
\end{gathered}
$$

本节reference固定，不直接依赖$\theta$。对$K_{\rm seq}=\mathbb E_C[L]$求导，有直接项和轨迹分布项：

$$
\begin{gathered}
\nabla K_{\rm seq}\\
=\mathbb E_C\left[\sum_t\nabla\log C_\theta(a_t\mid h_t)\right]\\
+\mathbb E_C\left[L\sum_t\nabla\log C_\theta(a_t\mid h_t)\right].
\end{gathered}
$$

直接项的期望为0，因为给定每个前缀后，下一动作score的条件均值为0。这一步依赖reference不参与求导；若它与current共享可训练参数，还要加上reference的导数。

再用1102的因果性：当前动作不能改变已经发生的log比值，过去项乘当前score的条件均值为0。于是：

$$
\begin{gathered}
\nabla K_{\rm seq}\\
=\mathbb E_C\left[
\sum_t\nabla\log C_\theta(a_t\mid h_t)
\sum_{u\ge t}\ell_u\right].
\end{gathered}
$$

早一步的选择会改变以后遇到哪个前缀，所以需要后续log比值。只乘当前$\ell_t$通常会漏掉这层影响。Lab60把四条路径逐项列出，这个future log-ratio形式与完整序列求导一致；没有用随机试几条的均值代替它。

## KL系数还取决于奖励与长度怎样计量

回到固定前缀，先不加熵项，写：

$$
J=\mathbb E_c[R]-\beta D_{\mathrm{KL}}(c\|r).
$$

如果只把奖励从0–1放大到0–100，β保持不变，相对而言偏离reference的代价就轻了。β没有脱离奖励单位的通用含义。

若把所有奖励和β同时乘同一个正常数a，则：

$$
J'=\mathbb E_c[aR]-a\beta K=aJ.
$$

整体目标的最大点不变，梯度整体乘a。在本章奖励`[3,1,0]`、β=.2、a=7的固定条件下：

| 改动 | 目标值 |
|---|---:|
| 原奖励与β | .8627803812 |
| 奖励和β都乘7 | 6.0394626686 |
| 只把奖励乘7 | 6.2627803812 |

第二行是第一行的7倍，第三行不是。若另加熵或其他正则项，要维持整个目标同比例变化，也需相应处理它们的系数。

这里说的是目标及梯度。无动量、无其他项的普通SGD，一次更新可用学习率除以a补偿梯度放大；Adam的历史矩与epsilon、梯度裁剪、奖励标准化、附加损失等会改变这种对应。不能从$J'=aJ$直接宣布任何训练器只改学习率就得到完全相同的训练过程。

### 回答求和与token平均，也会改变这把尺子

记第i条回答有$T_i$个有效动作，其log比值之和为$S_i$。三个常见归约是：

$$
\frac1B\sum_iS_i,\qquad
\frac{\sum_iS_i}{\sum_iT_i},\qquad
\frac1B\sum_i\frac{S_i}{T_i}.
$$

第一种是每个回答先求和，再按B个回答平均。第二种是全部有效token一起平均；在同一批中，它等于第一种乘$B/\sum_iT_i$，没有改变批内回答的相对系数。第三种先除各自长度，长短回答的相对权重会改变。

不同批次的总长度会变，第二种与第一种之间的倍数也可能变。跨batch取期望时，随机分母还可能与梯度相关，不能把它当成预先固定常数。两步等长树里第二种恰好除以2，只是这个特例。

Lab60另有一个合法变长小环境：起点可以选A继续，也可以选EOS结束；选A后再做一个动作，就到固定任务上限。三条完整事件是AA、A-EOS、EOS。

为了单看归约，把三条**各列一次**，长度为2、2、1。这是人工固定批次，并没有按current的真实概率`.32,.08,.6`抽样。计算结果如下：

| 固定批次的归约 | 平均log比值 |
|---|---:|
| 回答求和后除3 | −.2231435513 |
| 全部5个有效token平均 | −.1338861308 |
| 每回答先除自己长度，再除3 | −.0811848495 |

负数不违反KL非负性：这里平均的是一份指定批次的log比值。真正按三条序列概率加权的完整KL是.0567420023。不要把两个量都放进名为“精确KL”的一列。

EOS作为被选动作出现时，应进入轨迹概率。PAD只为补齐数组，不是模型作出的动作；它的损失项与相应位置梯度应被mask掉，也不进入有效token分母。终止规则若改变了允许的完整序列集合，应先重新定义分布，再讨论KL。

## 亲手核对Lab60

实验使用CPU、float64和单线程，直接构造固定logits，按有限词表与四条路径精确枚举。它没有优化器、critic或随机采样。

进入解压后包含 `labs` 的目录，在 Python 3.12 环境中运行。已有 PyTorch 2.8.0 的 CPU 版本时跳过第一条安装命令。后两条要使用同一个 Python。

```bash
python -m pip install -r labs/60-policy-divergence/requirements.txt --index-url https://download.pytorch.org/whl/cpu
python labs/60-policy-divergence/run_lab.py --output-dir labs/60-policy-divergence/outputs/my-run
python labs/60-policy-divergence/verify_saved.py labs/60-policy-divergence/outputs/my-run
```

`my-run` 必须是新目录。报告保存事件顺序、三套分布的角色、梯度和归约方式。验证器会先比较运行身份。用 Python 3.12.14 检查自己刚生成的报告可以通过。若改去检查用 3.12.10 保存的报告，版本比较就会拦下这次检查，还没走到梯度核对。

要复核随包保存的那份报告，先确认 Python 为 3.12.10、PyTorch 为 2.8.0+cpu，再运行下面这条命令。

```bash
python labs/60-policy-divergence/verify_saved.py labs/60-policy-divergence/outputs/cpu-formal-v1
```

完整环境与版本要求见[实验README](https://github.com/DocJlm/llm-from-zero/tree/main/labs/60-policy-divergence)。验证器不调用自动求导，使用标准库公式重新核算，并检查保存身份是否匹配。软件或源码版本改变后，应另存对应的新运行，不能把旧报告的字段改到“能通过”为止。

实际核对包含28项数学与协议检查，以及11项CLI/保存行为检查。完整current-reference KL和完整两步序列KL各取3个坐标做中心差分，h为$10^{-6}$，最大绝对误差约$4.66\times10^{-11}$，低于预设$2\times10^{-8}$门槛。

另一次从不同工作目录启动的等义运行，与首次完整报告一致。修改PAD处的有限值不影响有效结果；篡改数值、事件ID顺序、分布角色、归约、精度、源码身份、软件身份或schema的副本，都按对应规则被拒绝。这些检查保证本实验记录可核对，不能由此推断语言模型训练会更稳或解题能力提高。

## 出现异常数值时，先查哪几件事

**KL偶尔为负。** 先看记录的是完整分布KL，还是单token/有限批的k1。不要先把负数裁成0；那会改变估计量。

**值相同，梯度却不同。** 画出q与k谁依赖current参数，检查外层概率、局部表达式和前缀权重三处。只打印loss值看不见漏掉的路径。

**把所有回答概率比都算对了，整体仍不对应。** 再看前缀来自old还是current，是否使用了本轮解码后的真实采样分布，以及是否把局部目标当成完整序列目标。

**换batch或长度上限后β似乎失灵。** 检查奖励尺度和每项分母。一个项按回合求和，另一个按token平均，相对权衡会随长度组成改变。

**保存结果突然不能验证。** 查看最先失败的是源码/fixture身份、角色和归约，还是数值。先确认是否在比较同一个版本、同一套任务。不要只保留一个漂亮的KL曲线，却丢掉产生它的协议。

## 练习：把比较对象和求导对象写完整

### 1. 本轮KL为0，是否已经回到reference

刚生成新批次时，old=current=`(.5,.25,.25)`，reference仍为`(.1,.6,.3)`。判断两个KL是否为0，并说明下一轮old更新以后，各自记录的是什么。

<details>
<summary>展开解答</summary>

`KL(old||current)=0`，因为两行相同。`KL(current||reference)`仍为正，本表约为.540271；它们没有变成同一个参照。

下一轮生成数据时，可以把新的采样策略记为old。这样，本轮变化重新从0开始记录；固定reference则继续衡量相对于那份早期行为的偏离。若配方另有reference更新规则，也要同时保存版本，不能从变量名推断它永远固定。

</details>

### 2. 熵相同，为什么参考KL不同

current的`(.2,.3,.5)`换成`(.5,.3,.2)`，reference不变。解释熵为什么相同；再推导均匀参考下KL与熵的关系，并说明能否用于任意reference。

<details>
<summary>展开解答</summary>

熵是三项`−c_i log c_i`的和，排列顺序不会改变总和，两行都约1.029653。但reference的列没有跟着换：A与C原来分别对应.1与.3，现在拿到不同的current质量。因此参考KL从约.186098变为.515682。

对均匀参考`u_i=1/V`，展开得到`KL(c||u)=Σc_i log c_i+log V=log V−H(c)`。本例V=3时约为.068959。非均匀reference的`−Σc_i log r_i`通常随c变化，不能换成常数log V。

</details>

### 3. k3每项非负，为什么仍可能有偏

先算本章抽到B时的k1。再令q=`(1,0)`、p=`(.5,.5)`，计算完整KL、k1均值和k3均值，指出是哪一步推导不再成立。

<details>
<summary>展开解答</summary>

抽到B时k1为`log(.3/.6)=−log2`，为负；三个事件按q加权时均值仍非负。

在支持集反例中，q只抽到第一项，完整KL与k1均值都是log2。概率比始终为.5，所以k3为`.5−1−log(.5)=log2−.5`，约.193147。

问题在`E_q[p/q]`只数到q能到达的p质量，本例为.5而非1。每个k3非负依然成立，但它所加控制项的均值已不是0，因此不再是这个KL的无偏估计。用epsilon填满支持集会改分布，需要另行定义那个目标。

</details>

### 4. 直接反传k1，为什么得到零均值梯度

设q=current、p=固定reference，保持普通全正softmax。解释固定样本直接k1梯度的期望，写出漏掉的那一项，并说明`detach()`是否会让采样分布变得统计独立。

<details>
<summary>展开解答</summary>

`k1(i)=log c_i−log r_i`，固定i的直接导数是`∇log c_i`。按c平均得`Σc_i∇log c_i=∇Σc_i=0`。

完整`Σc_i k1(i)`还需对外层c求导，得到`E_c[k1∇log c]`。本例完整logit梯度约为`[.101410,−.263774,.162364]`。k1的直接项期望为零，所以完整梯度由这个score项给出；别把这个k1特例误套给任意依参数的k。

detach只切断计算图。它不会改变当初是谁抽到了i，也不会使使用当前样本算出的统计量与该样本独立。统计来源和自动求导路径必须分别说明。

</details>

### 5. 两步树为什么还需要后续KL反馈

给定`p0=.4`、`K_A=.0915162218`、`K_B=.1536635868`，求冻结current前缀权重时遗漏的根logit导数。再解释用old的.7/.3加权，与只detach当前.4/.6有什么不同，并写出future log-ratio形式的条件。

<details>
<summary>展开解答</summary>

遗漏项为`.4×.6×(K_A−K_B)`，约`−.0149153676`。它来自根动作改变后续前缀的概率。冻结current权重时，前向仍是`.4/.6`，所以当前点的值相同，梯度少一项；换old权重则把前向也改成`.7/.3`，目标值约从.148940变为.130296。

固定reference、合法且可微的完整序列分布下，直接`∑∇log current`的期望为0；过去log比值乘当前score的条件均值也为0。因此完整梯度可写`E_C[Σ_t score_t Σ_{u≥t}ell_u]`。它让早期选择接收后续分布偏离的反馈。reference若直接依赖current参数，或完整序列/终止规则没有定义好，应重新推导。

</details>

### 6. 奖励乘7，再把loss按token平均，能只改学习率吗

原目标`E[R]−βK`。分别讨论：只把R乘7；R与β都乘7；把三条长度2、2、1的固定批次从“每回合求和后平均”改成“全部token平均”。最后说明Adam是否必然可用学习率调整抵消这些变化。

<details>
<summary>展开解答</summary>

只乘R改变奖励与KL的相对权衡，一般不是原目标的倍数。R与β都乘7才得到7倍原目标和梯度；若还有其他项，也要一起检查其尺度。

这份固定批有B=3、N=5，同一组token项从回合sum mean改为whole-token mean，只乘3/5。若改为每条先除各自长度，则长度1回答与长度2回答的相对系数也变化。不同批的N还可能不同，不能把跨批随机分母的影响都塞进一个固定学习率。

简单SGD在整个梯度同乘一个固定常数、没有其他项时，可相应调整一次步长。Adam的历史矩、epsilon以及clip等使这种关系需要另查。目标最大点不变、当前梯度成比例与完整训练轨迹相同，是三个不同的判断。

</details>

现在已经能给一条KL记录写出完整说明：谁采样、和谁比较、在哪些前缀、怎样平均、沿哪些路径求导。接下来再看PPO怎样使用旧概率与优势，限制一次更新继续推远某些动作的收益。
