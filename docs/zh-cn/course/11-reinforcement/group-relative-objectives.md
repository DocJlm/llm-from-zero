---
id: course-group-relative-policy-optimization
title: 每题采一组回答：GRPO、归一化和长度
description: 从四份回答的分数开始，算清组均值、标准差和长度分母，分别解释原始GRPO、Dr.GRPO与DAPO，并用完整有限分布核对梯度和采样预算。
kind: course
part: 第十一编 · 强化学习与推理模型
order: 1106
prerequisites:
  - id: course-ppo-clipping
    title: PPO究竟截断了什么：旧回答、概率比与裁剪
    link: /zh-cn/course/11-reinforcement/ppo-clipping
  - id: course-controlling-policy-changes
    title: 为什么不让策略一次变太多
    link: /zh-cn/course/11-reinforcement/controlling-policy-changes
  - id: course-baselines-values-advantages
    title: 这次比平常好多少：基线、价值与优势估计
    link: /zh-cn/course/11-reinforcement/baselines-values-advantages
related:
  - model-glmv
  - paper-glmv
  - lab-glmv-curriculum-sampling
  - model-glm45
  - paper-glm45
  - lab-glm45-reward-gradients
  - course-answer-verifiers
  - course-policy-gradients-from-expectations
  - course-preferences-reward-models
goals:
  - 手算一组回答的均值、标准差和优势，处理全同分组
  - 区分含自身均值的期望系数与LOO的逐组代数恒等式
  - 解释逐回答、全token和固定常数分母怎样改变目标
  - 分别写出原始GRPO、Dr.GRPO和DAPO采用的条件与目标
  - 把动态采样的保留分布和实际生成预算算清楚
code: labs/62-group-relative-objectives/run_lab.py
sources:
  - title: DeepSeekMath
    url: https://arxiv.org/abs/2402.03300v3
    version: v3，2024-04-27；p13–14式3/4与Algorithm1、p30式20
  - title: Understanding R1-Zero-Like Training：A Critical Perspective
    url: https://arxiv.org/abs/2503.20783v2
    version: v2，2025-10-06；Dr.GRPO，§3、Listing1及附录p13–14
  - title: DAPO
    url: https://proceedings.neurips.cc/paper_files/paper/2025/file/a4277440d50f1f15d2cb4c14f7e0c0d2-Paper-Conference.pdf
    version: NeurIPS 2025正式23页版；§3、式8–13、表1/2
  - title: DAPO官方公开配方
    url: https://github.com/verl-project/verl/blob/4f80e465c2ec79ab9c3c30ec74b9745de61d0490/recipe/dapo/README.md
    version: 固定提交4f80e46；与论文报告的原始运行身份分开
  - title: Dr.GRPO作者实现
    url: https://github.com/sail-sg/understand-r1-zero/blob/dfca49dd460ee7cc8e4a5a162c876a7fd6993b87/train_zero_math.py
    version: 固定提交dfca49d；当前入口与Oat 0.1.3.post1依赖
---

<script setup>
import GroupWeights from '../../../.vitepress/theme/components/GroupWeights.vue'
</script>

# 每题采一组回答：GRPO、归一化和长度

让学习助手计算 $2(3+4)$。它这一次答14，下一次答10，还有一次写了一长段说明，最后仍答错。

只看“这次得了几分”，很难知道该多鼓励它。PPO可以训练一个价值网络，估计当前前缀通常能得到多少回报，再算优势。还有一条更直接的路线：**同一道题多采几份回答，用这组回答相互比较。**

假设这题采四份，奖励是：

$$
[1,\ 0,\ 0,\ 0].
$$

1表示通过检查，0表示没有通过。这是本章为了算清楚而采用的简单评分，不是所有GRPO都要求二值奖励。

组平均是 $1/4$。把每份奖励减去平均，得到：

$$
[3/4,\ -1/4,\ -1/4,\ -1/4].
$$

第一份比这组的平均水平好，另外三份差。我们已经得到一组相对信号，还没有训练价值网络。接下来要问的不是“它是不是一种更厉害的算法”，而是几个具体问题：还要不要除标准差？同样的信号广播到长短回答时怎么平均？全组都对或都错怎么办？多采出来的回答究竟花在哪里？

下载[第十一编 CPU 实验包](/labs/reinforcement-experiments/reinforcement-experiments.zip)，解压后从包含 `labs` 的目录运行。Lab62 把四个位置、三种候选的 81 种有序组全部枚举出来，可查看哪些组给不出比较信号。

## 1. GRPO省掉了哪一个模型

GRPO是 Group Relative Policy Optimization，常译为组相对策略优化。同题的 $G$ 份回答组成一组，$G$ 是回答数，不是token数。

在结果监督的做法中，每份完整回答先得到一个分数，再用组内统计量产生优势。这样可以不训练用于逐步价值估计的critic。

但“没有critic”不等于“不需要评分”。DeepSeekMath提出GRPO时，原始实验仍训练了奖励模型；规则检查帮助提供奖励模型的训练标签，不能直接改写成“所有策略更新都只拿规则分数”。后来的可验证奖励配方可以直接用规则或验证器，是另一项选择。[DeepSeekMath §4，p13–16](https://arxiv.org/abs/2402.03300v3)

也不要把四个角色混在一起：

| 角色 | 在这里负责什么 |
|---|---|
| 当前策略 | 计算这些旧回答的当前概率，接收梯度 |
| 旧策略 | 生成本批回答，提供概率比的分母 |
| 奖励来源 | 给回答评分，可以是模型、规则或其他验证过程 |
| 参考策略 | 某些配方用它计算KL约束，不是本批采样分布的替身 |

原始GRPO移除了critic，但保留了奖励和参考约束。原论文Algorithm1还会在外层迭代更新参考策略及奖励模型；不能把“reference永远是初始SFT权重”写成GRPO的定义。

## 2. 除标准差，究竟又做了什么

把同题奖励写为 $R_1,\ldots,R_G$，均值记为 $\mu$：

$$
\mu=\frac1G\sum_{i=1}^G R_i,
\qquad
A_i^{\mathrm{center}}=R_i-\mu.
$$

减均值只回答“高于本组平均多少”。标准差则表示这一组分数有多分散。常见的两种约定是：

$$
\sigma_{\mathrm{pop}}
=
\sqrt{\frac1G\sum_i(R_i-\mu)^2},
$$

$$
\sigma_{\mathrm{sample}}
=
\sqrt{\frac1{G-1}\sum_i(R_i-\mu)^2}.
$$

前者按 $G$ 除，后者按 $G-1$ 除。名字里有“样本”不意味着所有实现必定该用它；这里要做的是固定算法约定。

对 $[1,0,0,0]$，平方差之和是：

$$
(3/4)^2+3(-1/4)^2=3/4.
$$

因此：

$$
\sigma_{\mathrm{pop}}=\sqrt3/4,
\qquad
\sigma_{\mathrm{sample}}=1/2.
$$

暂不加小常数，除以两种标准差分别得到：

$$
\begin{aligned}
&A^{\mathrm{pop}}\\
&=[\sqrt3,\ -1/\sqrt3,\ -1/\sqrt3,\ -1/\sqrt3],
\end{aligned}
$$

$$
A^{\mathrm{sample}}
=
[3/2,\ -1/2,\ -1/2,\ -1/2].
$$

这两组数字的正负关系相同，更新尺度不同。

本章实验明确采用样本标准差，并在开平方后加小常数：

$$
A_i^{\mathrm{std}}
=
\frac{R_i-\mu}
{\sigma_{\mathrm{sample}}+\varepsilon_{\mathrm{std}}},
\qquad
\varepsilon_{\mathrm{std}}=10^{-6}.
$$

这个小常数与PPO的clip幅度是两个不同参数。$\sqrt{\mathrm{variance}+\varepsilon}$ 和 $\sqrt{\mathrm{variance}}+\varepsilon$ 也不是同一个式子。

下面的标准库代码把这一个约定完整写出来。输入是一题的奖励列表，输出是同样长度的优势列表，不接收混在一起的多题数据：

```python
import math

def group_advantages(rewards, epsilon=1e-6):
    if len(rewards) < 2:
        raise ValueError("每题至少两份回答")
    if epsilon <= 0 or not math.isfinite(epsilon):
        raise ValueError("这里要求有限的正 epsilon")
    if not all(math.isfinite(r) for r in rewards):
        raise ValueError("奖励必须有限")
    mean = sum(rewards) / len(rewards)
    centered = [r - mean for r in rewards]
    sample_variance = sum(a * a for a in centered) / (len(rewards) - 1)
    denominator = math.sqrt(sample_variance) + epsilon
    return [a / denominator for a in centered]

print(group_advantages([1, 0, 0, 0]))
print(group_advantages([1, 1, 1, 1]))
```

第一行约为 `[1.499997, -0.499999, -0.499999, -0.499999]`，第二行全为0。在可自动求导的框架里，这些由旧回答算出的奖励统计还应明确停止梯度；纯数值代码本身没有替你验证一个复杂训练图的连接方式。


原始DeepSeekMath论文没有明确总体/样本标准差、epsilon及全同分组的具体实现细节。我们采用的约定属于本书实验；已读的后续公开代码还存在 $10^{-8}$、$10^{-6}$ 等不同选择，不能替原论文补造一个统一答案。

### 全组都对，或全组都错

若分数是 $[1,1,1,1]$ 或 $[0,0,0,0]$，居中后的分子全部为0。加正epsilon后，标准化优势仍全部为0。

这组没有提供“哪份比另一份好”的相对信号。它不代表该题已经没有任何价值，也不代表整个训练损失一定为0：独立的KL、熵或其他项可能仍在起作用。

若组大小是1，样本标准差的分母为0。本实验拒绝这种输入，不悄悄换成另一个算法。

### 为什么同一个错误，在不同组里系数不同

设一组二值奖励中有 $k$ 份正确，比例 $\hat p=k/G$。在 $0<\hat p<1$、使用总体标准差且不加epsilon时：

$$
\sigma_{\mathrm{pop}}=\sqrt{\hat p(1-\hat p)}.
$$

正确回答的优势是 $\sqrt{(1-\hat p)/\hat p}$，错误回答的是 $-\sqrt{\hat p/(1-\hat p)}$。

一组里只错一份，这份错误的相对负系数会比“一组里多数都错”更大。标准差归一化改变了题目和组之间的权重，不能简单叫作“不影响目标的数值稳定技巧”。$\hat p$还是有限采样中的正确比例，不等于模型对这道题的真实成功率。

## 3. 原始GRPO怎样接上PPO

沿用上一章的符号。问题为 $q$，第 $i$ 份旧回答为 $o_i$，长度为 $L_i$。在回答token位置 $t$：

$$
\rho_{i,t}
=
\frac{\pi_\theta(o_{i,t}\mid q,o_{i,<t})}
{\pi_{\mathrm{old}}(o_{i,t}\mid q,o_{i,<t})}.
$$

分子、分母比较同一个前缀下的同一个已选token。旧回答、旧logprob、奖励和优势在这一轮更新中固定。ratio是token条件概率比，不是两条回答的奖励比。

记裁剪单项为：

$$
\begin{aligned}
\bar\rho_{i,t}
&=\operatorname{clip}(\rho_{i,t},1-\epsilon,1+\epsilon),\\
C_{i,t}(A)
&=\min(\rho_{i,t}A,\bar\rho_{i,t}A).
\end{aligned}
$$

原始GRPO结果监督的目标结构是：

$$
\begin{aligned}
&J_{\mathrm{GRPO}}\\
&=\mathbb E_{q,\ o_{1:G}\sim\pi_{\mathrm{old}}}
\left[
\frac1G\sum_{i=1}^G
\frac1{L_i}\sum_{t=1}^{L_i}
\ell_{i,t}
\right],\\
&\ell_{i,t}=
\left(C_{i,t}(A_i^{\mathrm{std}})
-\beta k_{i,t}\right)
.
\end{aligned}
$$

注意这个式子的两层平均：先在每条回答内部除以自己的长度，再平均 $G$ 条回答。KL项也按这里展示的分母聚合。不同代码若改变这几层顺序，就要重新解释各条回答的权重。[DeepSeekMath p13，式3](https://arxiv.org/abs/2402.03300v3)

在结果监督下，第 $i$ 份回答的所有token共用同一个 $A_i$。一个最终分数被广播，并不表示评分器已经知道哪一步推理正确。

过程监督是另一种构造。原论文先归一化这一组回答的步骤分数，再让某token累加此后步骤的分数。若第 $j$ 步结束位置为 $e_{i,j}$，归一化分数为 $\widetilde r_{i,j}$，其形式是：

$$
A_{i,t}
=
\sum_{j:\ e_{i,j}\ge t}\widetilde r_{i,j}.
$$

例如两个步骤在位置3、7结束，分数为−0.5、1.5：位置2关联两步，合计1；位置5只关联后一步，得到1.5。它与整条回答广播一个结果分数不同。本章实验只做结果监督，不假装拥有过程评分。

## 4. 组均值包含自己，会少掉一个系数

我们在基线一章学过：与本次行动适当独立的基线，可以不改变策略梯度的期望。组均值却包含了本回答的奖励，不能直接套这句话。

固定一道题，同题 $G$ 份回答从当前策略独立同分布采样。令整条回答的score为：

$$
\begin{aligned}
h_i&=\nabla_\theta\log\pi_\theta(o_i\mid q),\\
g&=\mathbb E[R_i h_i\mid q].
\end{aligned}
$$

在通常的可求导与支持集条件下，$\mathbb E[h_i\mid q]=0$。因为 $\mu$ 包含 $R_i/G$：

$$
\begin{aligned}
&\mathbb E[(R_i-\mu)h_i\mid q]\\
&=g-\frac1Gg\\
&\quad-\frac1G\sum_{j\ne i}
\mathbb E[R_j\mid q]\mathbb E[h_i\mid q]\\
&=\frac{G-1}{G}g.
\end{aligned}
$$

再对 $i$ 平均，不会消掉这个系数。$G=4$ 时，期望是原梯度的 $3/4$。

排除自身的均值叫leave-one-out，简称LOO：

$$
\begin{aligned}
A_i^{\mathrm{LOO}}
&=R_i-\frac{\sum_{j\ne i}R_j}{G-1}\\
&=\frac{G}{G-1}(R_i-\mu).
\end{aligned}
$$

最后这个等式是**逐组代数恒等式**，每个 $G>1$ 的组都成立，经过筛选的组也不例外。它与“对原始题目分布仍是无偏估计”是两件事。

在上述未筛选、同题独立采样、未加随机std/长度分母、未进入clip平台的基础score条件下，LOO恢复 $g$。改变采样分布、筛组、标准化或重复使用旧数据后，不能仅凭这个恒等式宣布整个算法严格无偏。[Dr.GRPO 附录p13–14](https://arxiv.org/abs/2503.20783v2)

固定 $G$ 的常数尺度在简单SGD中容易理解；但AdamW的历史矩、epsilon、梯度裁剪和其他损失可能让“改学习率就完全等价”的说法不再严格成立。

## 5. 同样的负优势，长短回答怎么平均

回到一份正确、三份错误的组。其中有两份错误回答：一份短，一份长。因为所在组还有正确回答，它们才都会得到负的居中优势 $-1/4$。

如果每条回答先除自己的长度，长回答每个token前的直接系数会更小。假设两份错误长度分别20、200，其他条件相同，每token系数相差十倍。

这解释了公式如何分配系数，还不能推出某次更新必定让模型说得更长。真实模型共享参数，不同token的score方向不同，总变化要看所有贡献。

令 $u_{i,t}$ 表示已经算好的单token目标项，$N=\sum_i L_i$：

| 名称 | 聚合方式 | 分母的含义 |
|---|---|---|
| 逐回答token均值 | $\frac1G\sum_i\frac{\sum_tu_{i,t}}{L_i}$ | 每份回答除自己的实际长度 |
| 完整回答和的均值 | $\frac1G\sum_{i,t}u_{i,t}$ | 每条回答的所有项先相加 |
| 全组token均值 | $\frac{\sum_{i,t}u_{i,t}}{N}$ | 一组所有有效回答token共用分母 |
| 固定长度尺度 | $\frac{\sum_{i,t}u_{i,t}}{G L_{\max}}$ | $L_{\max}$事先固定，不随采样长度变化 |

在**同一个固定组**中，全组token均值等于“完整回答和的均值”乘 $G/N$，只差整体尺度。不能说这两者在该组内重新分配了回答间的相对权重。

逐回答token均值则确实给不同回答不同的分母。又因为跨组的 $N$ 是随机的，整体token均值的期望 $\mathbb E[g_{\mathrm{group}}/N]$ 通常不能改写成 $\mathbb E[g_{\mathrm{group}}]/\mathbb E[N]$。

是否改变方向取决于分母和梯度的相关性，不是每个随机分母都一定改变方向。Lab62会给出一个可以全部枚举的反例。

有效长度包括实际发出的EOS，排除PAD；提示参与条件计算，但不计为这批回答的行动目标。强制截断的处理还要另外规定，不能把“没有EOS”当普通padding。

## 6. Dr.GRPO去掉的是哪两个分母

Dr.GRPO关注两项选择：每题除组内奖励标准差、每条回答除自身长度。它用居中奖励替代标准化优势，并把长度尺度改成固定常数。

本章用下面的等比例写法表示它的核心结构：

$$
J_{\mathrm{Dr}}
=
\mathbb E
\left[
\frac1{G L_{\max}}
\sum_{i,t} C_{i,t}(R_i-\mu)
\right].
$$

这里 $L_{\max}$ 是事先固定的生成预算尺度，不是这次采出的总token数；不除这个常数的写法与它仅差固定倍数。旧logprob、PPO ratio和clip仍然存在。

该论文实验取 $\beta=0$，使用最终答案的规则奖励。去掉critic、去掉KL、去掉随机分母是不同选择，不能合成“用了规则检查就不需要任何漂移约束”。验证器仍可能有提取错误、格式门槛或覆盖不足。

论文报告在相应数据、基座和模板条件下，错误回答长度更受控，成绩可以接近原比较配方。它的图横轴主要是训练迭代；不能直接从长度曲线读出GPU小时或通用加速倍数。我们也不把“取消两个分母”说成恢复了任意多轮训练中完整新策略回报的无偏梯度。[Dr.GRPO §3、Listing1与附录C](https://arxiv.org/abs/2503.20783v2)

## 7. DAPO先松开正优势一侧的上界

上一章的对称clip区间是 $[0.8,1.2]$。DAPO的Clip-Higher保留下界0.8，把上界放到1.28：

$$
\begin{aligned}
\bar\rho_{i,t}
&=\operatorname{clip}\!\left(
\rho_{i,t},\right.\\
&\qquad\left.1-\epsilon_{\mathrm{low}},
1+\epsilon_{\mathrm{high}}\right),\\
C_{i,t}(A)&=\min(\rho_{i,t}A,\bar\rho_{i,t}A).
\end{aligned}
$$

对正优势，它等于 $A\min(\rho,1+\epsilon_{\mathrm{high}})$；对负优势，它等于 $A\max(\rho,1-\epsilon_{\mathrm{low}})$。

设 $A=2,\rho=1.25$。原上界给出2.4，已进入平台；新上界给出2.5，仍能获得增大这一比率的直接梯度。对 $A=-2,\rho=1.25$，两种上界都给−2.5：这是差回答概率上升的惩罚，放宽上界并未裁掉它。

这为正优势分支留下了更多上升空间，但不意味着动作概率被硬性限制在某个区间，也不保证熵一定增加。论文的上界消融并非越大越好，应连同任务和训练条件阅读。[DAPO 正式版p4、p9 Table2](https://proceedings.neurips.cc/paper_files/paper/2025/file/a4277440d50f1f15d2cb4c14f7e0c0d2-Paper-Conference.pdf)

固定公开配方还包含一项dual-clip：在负优势且ratio极大时额外限制loss。它与Clip-Higher不是同一个操作，也没有出现在论文所展示的这一基本式中。例如 $A=-2,\rho=12$ 时，普通最小化loss为24，该配方 $c=10$ 的额外分支给20。本章主实验不启用这项，以免一次改太多东西；读代码时则必须认出它。[固定实现的负优势分支](https://github.com/verl-project/verl/blob/4f80e465c2ec79ab9c3c30ec74b9745de61d0490/verl/trainer/ppo/core_algos.py#L354-L359)

## 8. 动态采样留下了哪些题

如果一组全对或全错，居中奖励全为0。DAPO的动态采样会把这类组筛掉，继续生成，攒够有比较信号的组。

它保留的是**整个混合组**，不是只挑正确回答。否则错误回答和正确回答之间的组比较已经被改掉。

假设某题每次回答成功率为 $p$，同题独立采 $G$ 份，保留条件为正确数既不是0，也不是 $G$。保留概率是：

$$
s(p)=1-p^G-(1-p)^G.
$$

这里的独立指给定问题后，完整回答的独立抽样，不是回答内部token独立。

取三类题，原先各占 $1/3$，成功率为 $1/4,1/2,3/4$，$G=4$：

| 成功率 | 保留概率 | 保留后的题目占比 |
|---|---:|---:|
| $1/4$ | $87/128$ | $87/286$ |
| $1/2$ | $7/8$ | $56/143$ |
| $3/4$ | $87/128$ | $87/286$ |

中间一类的占比由 $1/3$ 增加到了 $56/143$。动态采样改变了有效题目分布：

$$
P(q\mid\mathrm{keep})
=
\frac{P(q)s(p_q)}
{\sum_{q'}P(q')s(p_{q'})}.
$$

这可以是有意的训练安排，但不能再把保留组当作原始题目分布的无条件随机样本。模型能力变化后，成功率和保留率还会变化。

### 攒够两组，不等于只生成两组

下面是Lab62事先写好的六组记录，用来检查批量流程。A是正确分支、B/C是错误分支；各分支长度为2、3、5。程序读取这些固定记录，没有调用模型生成回答。

| 生成批次 | 题组 | 四份回答 | 是否混合 | 回答token总数 |
|---|---|---|---|---:|
| 1 | q1 | B B C C | 否 | 16 |
| 1 | q2 | A B B C | 是 | 13 |
| 1 | q3 | A A A A | 否 | 8 |
| 2 | q4 | A A B C | 是 | 12 |
| 2 | q5 | C C C C | 否 | 20 |
| 2 | q6 | A A A B | 是 | 9 |

目标是攒够两组。第一批生成完，只留下q2；第二批生成完，可以留下q4。q6虽然也合格，但已经超出这一批目标，按此流程丢弃，不留到下一次更新。

账目是：

| 去向 | 回答数 | 有效回答token数 |
|---|---:|---:|
| 全部记录对应的生成量 | 24 | 78 |
| 全同分淘汰 | 12 | 44 |
| 合格但超额裁掉 | 4 | 9 |
| 实际保留 | 8 | 25 |

只报告最后8份保留回答，会漏掉前面的生成成本。若最多允许一批，就应报告没攒够：已经对应12份回答、37个token，仍只有一个合格组。数据源先耗尽也是失败，但原因不同，不能静默拿一个小batch当完成。

对于无上限、逐组抽样且保留率固定的理想过程，攒 $B$ 组的平均尝试量是 $B/s$。实际批量生成、裁余、最多轮数和数据耗尽都需要另算，不能直接套这个均值作为实际预算。

固定公开DAPO配方的一次目标批是512题×16回答；一次生成批则是1536题×16回答，最多尝试10个生成批。是否补满还受数据流影响。这些是具体配方的响应数账，不是所有DAPO必须采用的数量，也不能直接换算为同倍率的GPU时间。[公开配方与动态采样说明](https://github.com/verl-project/verl/blob/4f80e465c2ec79ab9c3c30ec74b9745de61d0490/recipe/dapo/README.md)

## 9. token-level loss没有自动带来逐步评分

DAPO论文把原来的逐回答token均值改成单题组的token均值。它的结果监督目标结构可写为：

$$
\begin{aligned}
&J_{\mathrm{DAPO}}\\
&=\mathbb E_{\text{保留的题组}}
\left[
\frac{\sum_{i=1}^G\sum_{t=1}^{L_i}
C_{i,t}(A_i^{\mathrm{std}})}
{\sum_{i=1}^G L_i}
\right].
\end{aligned}
$$

这里采用不同的上下裁剪幅度，论文配方不含原始GRPO的reference KL项。外层的“保留题组”也不能省略成仿佛未经过滤的原数据分布。[DAPO p4式8、p6式12](https://proceedings.neurips.cc/paper_files/paper/2025/file/a4277440d50f1f15d2cb4c14f7e0c0d2-Paper-Conference.pdf)

token-level描述的是分母和有效位置，不表示每个token都得到单独的过程奖励。$A_i$仍然来自完整回答的最终分数。下一章会用同一份解答对照[终答检查与步骤监督](./answer-verifiers)，看清评分器究竟知道什么。

式子里展示的是**同一道题的 $G$ 条回答**。多题合并后怎样平均，也会产生区别。假设q2有13个有效位置，每项都放一个合成目标值1；q4有12个有效位置，每项放2。此处只是隔离聚合算术，不是模型测得的奖励。

先各题求均值，再平分两题：

$$
\frac{1+2}{2}=\frac32.
$$

把两题所有token放在一起：

$$
\frac{13\times1+12\times2}{13+12}
=
\frac{37}{25}.
$$

若把这两题拆成两个微批，先各算token均值，再按微批数平均，仍得到 $3/2$。要得到全局token均值，应按有效token数加权：

$$
\frac{13}{25}\times1+\frac{12}{25}\times2
=
\frac{37}{25}.
$$

因此，看到配置写“token-mean”还不够，要看它发生在单题、微批、优化批还是跨设备之后。已读的固定历史实现会在微批内算token均值，再按序列数量相关的比例累积；长度不均时不严格等于整个优化批的全token均值。这个观察只针对所读版本，不扩写成所有框架都如此。[固定actor的累积位置](https://github.com/verl-project/verl/blob/4f80e465c2ec79ab9c3c30ec74b9745de61d0490/verl/workers/actor/dp_actor.py#L328-L332)

同一组里有长回答也有短回答。先从[OLMo 的一次更新](/zh-cn/papers/olmo-3#一条rl更新里-为什么有两个概率比)圈出参与计算的位置，再把[两个小批次的计算](/zh-cn/labs/olmo-rl#分成两个microbatch-为什么还会算错)合回去。若先给每批同样的权重，哪条短回答中的一个词会分到更大的一份？

## 10. 回答太长：罚分、截断和mask分别处理什么

一份回答在长度上限被强制切断，可能还没写出最终答案。直接按错评分，会把“没有做对”和“被预算截断”混在一起。处理方法不止一种。

**长度罚分**改变奖励。我们用缩小的数字演示：最长10个token，从6开始进入软惩罚区，长度 $L$ 的罚分是：

$$
r_{\mathrm{len}}(L)=
\begin{cases}
0,&L\le6,\\
(6-L)/4,&6<L\le10.
\end{cases}
$$

四份都正确的回答，长度为 $[6,8,9,10]$，基础分都是1。最终奖励为：

$$
[1,\ 1/2,\ 1/4,\ 0].
$$

长度罚分只加一次到最终奖励上，不是每个token都再重复扣一次同样分数。真实DAPO公开配方的软区是16384到20480，以上6到10是本书为了手算采用的合成元数据，不是另一个模型实验。

**按正确性筛组**和**按最终奖励筛组**此时也不同。四份的正确性acc都是1，按acc过滤会把整组丢掉；最终奖励却不同，若改用最终奖励方差过滤，这组会保留。公开配方默认按acc筛选，不能笼统说“只丢最终奖励零方差的组”。

**截断mask**则决定哪些位置或回答贡献损失。它不是把奖励改成0，也不是删除数据后重算所有统计量。

假设最后一份被明确标记为截断。先拿全部四份最终奖励算均值，得到 $7/16$；若先删除最后一份再算，得到 $7/12$。第二份的奖励是 $1/2$，其居中优势分别是：

$$
\frac12-\frac7{16}=\frac1{16},
\qquad
\frac12-\frac7{12}=-\frac1{12}.
$$

连正负号都变了。所以“先算优势再mask”与“先删回答再算优势”不是同一操作。

这个元数据例只检查统计、优势符号和mask身份，不计算mask后的loss。原4条/33token、剩余3条/23token，或者别的明确约定，都可能成为某实现的分母；必须先说明实际采用哪一种，不能让一个mask暗中决定一切。长度等于上限也不能单独证明一定被截断，本例使用的是额外给定的截断标记。

原论文讨论的Overlong Filtering与Soft Overlong Punishment也应分开。公开README说明，多数实验及最佳运行未使用前一种filtering，该公开配方未实现它。不能只看递进表就拼成“最佳运行一定同时启用了两种处理”。[DAPO §3.4与公开说明](https://github.com/verl-project/verl/blob/4f80e465c2ec79ab9c3c30ec74b9745de61d0490/recipe/dapo/README.md)

## 11. 原GRPO的KL值和梯度，仍要问三件事

原GRPO使用的单token量是：

$$
\begin{aligned}
u&=\frac{\pi_{\mathrm{ref}}(a\mid s)}
{\pi_\theta(a\mid s)},\\
k_3&=u-\log u-1.
\end{aligned}
$$

在正支持条件下它非负；当该行动两边概率相同，它可以等于0，不是严格为正。

但要判断它在训练里表示什么，还要问：

1. 行动实际从old还是current采出？
2. 正在计算一个期望的数值，还是对固定样本反传？
3. 前缀分布也变了吗，还是只在这批旧前缀上比较？

固定前缀、从current采样且满足支持集条件时，$k_3$的期望等于当前到参考的KL。旧数据经过多轮更新后，old不再等于current，这个数值结论不能直接搬过来。

用三个动作做一次[旧策略采样的梯度复算](../../papers/deepseek-v32#ratio-gradient)。DeepSeek-V3.2 报告式（7）在外层乘了当前与旧策略的概率比。把这个比值固定在同一参数点，前向值依旧相同，梯度却变了。

即使在两者相等的一个参数位置，对固定样本里的 $k_3$ 求导得到：

$$
\nabla_\theta k_3
=
(1-u)\nabla_\theta\log\pi_\theta(a\mid s).
$$

完整KL还包含求期望分布随参数变化的部分，二者通常不是同一梯度。这些细节已在[策略变化与KL](./controlling-policy-changes)中逐步推过；放到GRPO里不会因改了算法名字而消失。[DeepSeekMath p14式4、p30式20](https://arxiv.org/abs/2402.03300v3)

本章有限实验统一设 $\beta=0$，是为了看清组统计和分母，不检验KL训练，也不声称完整复现了原始GRPO。

## 12. 用完整有限分布核对这些区别

Lab62的生成模型只有两个参数：

$$
(p_A,p_B,p_C)
=
\operatorname{softmax}(z_A,z_B,0).
$$

第一步选A、B或C，之后确定性输出到EOS：

| 分支 | 完整token序列 | 长度 | 奖励 |
|---|---|---:|---:|
| A | A、EOS | 2 | 1 |
| B | B、filler、EOS | 3 | 0 |
| C | C、filler、filler、filler、EOS | 5 | 0 |

这些不是自然文本经过某个分词器得到的真实长度，而是明确规定的三条有限路径。后续token的概率为1、score为0，但它们仍计入目标和长度；不声称真实语言模型的后续词元没有梯度。

旧概率为 $(1/4,1/2,1/4)$，每题独立采4份，共 $3^4=81$ 个有序组。每组的概率是四个分支概率的乘积，不能给81组统一权重。程序还按A/B/C各出现几次，将它们独立聚合为15种计数组，交叉核对。

只有首token可调时，完整回答的score为：

$$
h_b=
\left(
\mathbf1[b=A]-p_A,\,
\mathbf1[b=B]-p_B
\right).
$$

期望最终奖励是 $J=p_A$，真实梯度为：

$$
\begin{aligned}
g&=(p_A(1-p_A),-p_Ap_B)\\
&=(3/16,-1/8).
\end{aligned}
$$

下面是在同一个旧参数位置、完整枚举旧分布得到的梯度：

| 估计或分母 | 两参数梯度的期望 |
|---|---|
| 完整回报梯度 | $(3/16,-1/8)$ |
| 含自身组均值，完整score | $(9/64,-3/32)$ |
| LOO，完整score | $(3/16,-1/8)$ |
| 居中后逐回答除长度 | $(161/2560,-59/1280)$ |
| 居中后固定长度5 | $(9/320,-3/160)$ |

逐回答长度均值的结果不只是原梯度的整体倍数。令 $v$ 是它的向量，按这个顺序计算二维行列式：

$$
\det(v,g)=v_1g_2-v_2g_1=\frac1{1280}\ne0.
$$

全组token均值的固定输入结果也不平行，实验完整分数保存在报告中。这里证明的是**存在会改变期望方向的随机分母**，没有证明所有任务、所有batch都会改变方向。

这些结论是在当前等于旧策略、明确的组采样和奖励条件下得到的。实验另在固定概率 $(5/16,7/16,1/4)$ 处检查clip：首token ratio为 $(1.25,0.875,1)$。这两个位置是事先指定的函数求值点，不是两步训练。

还要小心目标值：确定性后续token可以贡献与参数无关的目标常数，梯度仍为0。因此替代目标的数值不一定等于期望奖励，更不能当作正确率。

### 目标值是零，为什么梯度还在？ {#zero-value-gradient}

先看一组 ABBC。只减去组均值，不除标准差，也不加 KL。四份回答的优势依次为 $3/4,-1/4,-1/4,-1/4$。新旧策略重合时，每个有效位置的比值都是 1。先在每份里取平均，就得到这四个数本身。四个数再平均，恰好为零。

现在只把 $z_A$ 调高一点。我们固定已经抽到的四份回答、优势和旧概率，重新算分子里的新概率。选 A 的比值上升，选 B、C 的比值下降。后两条路径恰好乘着负优势，所以三种路径都把目标往上推。**在一个点上算出来是零，不代表附近一直是零。**

逐份除长度时，第一份里只有首 token 的比值会变，它对 $z_A$ 的导数是 $1-1/4=3/4$。另三份的首 token 都给出 $-1/4$。把各自的优势和分母乘进去：

$$
\begin{aligned}
\frac{\partial L}{\partial z_A}
&=\frac{(3/4)(3/4)}{4\cdot 2}
+2\frac{(-1/4)(-1/4)}{4\cdot 3}\\
&\quad+\frac{(-1/4)(-1/4)}{4\cdot 5}
=\frac{161}{1920}.
\end{aligned}
$$

<GroupWeights />

把第 3 份从 B 换成 C。它仍得零分，对 $z_A$ 的首 token 导数也没变。逐份平均时，这一项从 $1/192$ 降到 $1/320$。全组平均时，分母从 13 变成 15，连第一份的权重都变了。固定除以 20 时，对 $z_A$ 的导数保持不动，目标值却变了。试着用多出来的两个负优势位置解释差额。

这里刻意盯住 $z_A$。对 $z_B$，B 和 C 的首 token 导数本来就不同。要跟上一张期望表比较，还得把所有组都算完，按各自的旧概率加权。

### 运行和阅读结果

实验使用Python 3.12，只需要标准库。解压实验包，进入同时包含 `labs` 和 `research` 的目录运行，不加 `-O` 或 `-OO`（优化模式会省略本实验需要执行的断言）：

```bash
python labs/62-group-relative-objectives/run_lab.py --output-dir labs/62-group-relative-objectives/outputs/my-run
python labs/62-group-relative-objectives/verify_saved.py labs/62-group-relative-objectives/outputs/my-run
```

输出目录必须尚不存在。只审计已保存参考结果时：

```bash
python labs/62-group-relative-objectives/verify_saved.py labs/62-group-relative-objectives/outputs/cpu-formal-v1
```

参考运行的28项检查通过，4个固定差分坐标的最大误差约 $1.47\times10^{-11}$。没有自动求导、随机rollout、critic拟合或优化器更新。

报告保留81组中间量、15计数组、不同分母的解析梯度、固定动态流的预算和阶段快照。验证器从固定输入重建，不只相信报告里写的“passed”。旧参考结果仍绑定生成时的源码；当前核验入口会检查受审的归档映射，不能随意替换来源。阶段快照帮助定位中途失败，并不是可以恢复训练的检查点。

三种配方结构对照会同时改变std、分母或clip等多项；单因素解释应看旁边保持其他条件一致的诊断。不能拿一个配置的梯度更大，就说它的语言能力更好。

## 13. 比较论文时，把哪些条件放在同一行

“都叫组相对方法”还不足以公平比较。至少需要交代：

| 条件 | 为什么会影响判断 |
|---|---|
| 基座、模板与数据 | 决定生成起点、格式和已有能力 |
| 每题回答数 $G$ | 影响全同分概率、组估计和rollout量 |
| 奖励来源与范围 | 规则、奖励模型、长度项及格式门槛可能不同 |
| std和epsilon | 决定组间缩放，全同组处理也依赖实现 |
| token/序列/微批分母 | 决定哪些回答或题目获得更大权重 |
| old/reference与KL | 采样身份和长期偏离约束不同 |
| 生成上限、保留率、裁余 | 优化批相同，不代表生成成本相同 |
| 评测采样和训练随机种子 | 多次生成平均不能代替多次独立训练 |

原DeepSeekMath的RL配置使用每题64回答、生成上限1024和奖励模型；Dr.GRPO论文表6使用每题8回答、上限3000、KL系数0；DAPO公开配方使用每题16回答，长回答预算和动态补采样又带来另一套开销。这是三组具体记录，不能只比较算法名字。

DAPO表1的结果是依次加入方法的递进比较，不是每个技巧相互独立的全因子实验。步数减少也不能直接写成相同比例的算力或费用减少。Dr.GRPO图中的标准差阴影不是自动得到的95%置信区间。分数的来源、分母和比较条件应随结论一起保留。

若原PPO使用独立critic，移除它可能省去对应的价值计算、参数和优化器状态；若原结构共享参数，资源变化又不同。同时每题要生成 $G$ 份回答，生成长度、KV cache、评分和筛掉的候选依然要付出成本。Lab62的小枚举不提供这些真实硬件消耗的测量。

## 14. 练习与详解

### 练习1：同一组能得到两套标准化优势吗

对奖励 $[1,0,0,0]$，分别算居中值、总体与样本标准差，以及不加epsilon的两套标准化优势。本书加 $10^{-6}$ 后能否仍写成完全相同的数？全同分组呢？

<details>
<summary>展开详解</summary>

均值是 $1/4$，居中为 $[3/4,-1/4,-1/4,-1/4]$。平方差和 $3/4$，总体方差为 $3/16$、样本方差为 $1/4$，标准差分别 $\sqrt3/4$ 与 $1/2$。

不加epsilon时，总体标准化得到 $[\sqrt3,-1/\sqrt3,-1/\sqrt3,-1/\sqrt3]$；样本标准化得到 $[3/2,-1/2,-1/2,-1/2]$。

本书实际样本标准化分母是 $0.5+10^{-6}=0.500001$。正确回答系数应写 $0.75/0.500001$，错误回答写 $-0.25/0.500001$；它们接近1.5和−0.5，但不精确等于。

全同分时，居中值和两种标准差都是0。加正epsilon后优势为0，不算0/0。它只说明没有这项组相对信号，独立KL等项仍可能非零。

</details>

### 练习2：筛组会让LOO恒等式失效吗

固定 $G=4$、同题独立采样，为什么含自身均值的基础score估计是原梯度的 $3/4$？筛掉全同分组后，LOO与centered的 $4/3$ 关系还成立吗？原分布无偏结论是否也自动成立？

<details>
<summary>展开详解</summary>

对第 $i$ 份回答展开组均值。它自己的 $R_i/4$ 与自己的score相关，贡献原梯度的 $1/4$；其他三份奖励与该score在给定题目后独立，且score期望为0，交叉项为0。

于是：

$$
\begin{aligned}
&\mathbb E[(R_i-\mu)h_i\mid q]\\
&=g-g/4=3g/4.
\end{aligned}
$$

对四份再平均，仍是 $3g/4$。在这组条件下，乘 $4/3$ 的LOO恢复 $g$。

不论某组是随机拿到、手写还是经筛选，只要 $G>1$，展开分式就有：

$$
R_i-\frac{\sum_{j\ne i}R_j}{G-1}
=
\frac{G}{G-1}(R_i-\mu).
$$

因此筛组不会破坏逐组代数恒等式。变的是对哪些组取期望，以及题目在保留数据里的比例。不能从“恒等式仍成立”跳到“对筛选前原题目分布仍无偏”。std、长度分母和clip还会进一步改变实际估计。

</details>

### 练习3：一组13个token，应该除几

某组为A、B、B、C，长度为2、3、3、5，$G=4$。分别列逐回答token均值、全组token均值、固定 $L_{\max}=5$ 时，每个有效token的聚合权重。若存成 $[4,5]$，有多少PAD？为什么不能统一除20？

<details>
<summary>展开详解</summary>

有效token数为 $2+3+3+5=13$，矩形有20格，所以PAD有7格。

逐回答token均值先各除长度，再除4。四条回答中的每个有效token权重分别为：

$$
[1/8,\ 1/12,\ 1/12,\ 1/20].
$$

全组token均值给所有有效token同一个权重 $1/13$。固定长度尺度给所有有效token同一个权重 $1/(4\times5)=1/20$。PAD在三种方法中都不进入分子。

若选择固定长度方法，除20是有意的算法尺度；若本来要算有效token均值，却把PAD也计入分母而除20，就是实现错误。相同数字出现在两处，不代表同一语义。

本组内，全组token均值是“完整回答和除4”的 $4/13$ 倍；跨组总长度变化后，这个倍数也变了，不能在期望之外随便换成一个常数。

</details>

### 练习4：提高上界，哪一项继续得到梯度

令ratio为1.25，优势先取+2，再取−2。比较区间 $[0.8,1.2]$ 与 $[0.8,1.28]$ 的目标值和对ratio的斜率。dual-clip是否就是把1.2换成1.28？

<details>
<summary>展开详解</summary>

优势+2时，原目标为 $2\min(1.25,1.2)=2.4$，已经在平台，对ratio斜率0。新目标为 $2\min(1.25,1.28)=2.5$，斜率2。

优势−2时，两者都是 $-2\max(1.25,0.8)=-2.5$，斜率−2。差行动更常见的惩罚保留了下来。

这些是对ratio的斜率；若改为对log ratio求导，还要乘ratio；若对模型参数求导，还要接上概率模型的链式法则。

dual-clip是在负优势的极大ratio等条件下加入另一道loss限制，不是放宽正优势上界的别名。也不能据单项平台说模型概率不会继续变，共享参数和其他项仍可能推动它。

</details>

### 练习5：为什么用了8份回答，却要记24份

按第8节的六组固定记录，目标保留两组，每轮完整处理三题。请计算各去向的回答数和token数；最多一轮时是否成功？能否用保留的25个token估计全部生成成本？

<details>
<summary>展开详解</summary>

第一轮q1/q2/q3共有12份回答，token为 $16+13+8=37$，仅q2合格。第二轮又增加12份，token为 $12+20+9=41$。合计24份、78token。

q1/q3/q5全同分，淘汰12份，token为 $16+8+20=44$。q2和q4保留8份，token为 $13+12=25$。q6合格但超额，裁掉4份、9token。

回答数核对为 $12+8+4=24$；token核对为 $44+25+9=78$。

最多一轮时只有一组合格，应报告不足，不能宣布两组目标已完成。若数据源只剩第一轮，是输入耗尽；与轮数上限是不同停止原因。

25只是保留数据的回答token数，漏掉被筛和被裁的53个token。完整费用还包含提示处理、模型计算、评分及并行效率，所以78也不是直接的GPU时间测量。此表来自固定合成记录，程序没有真的调用模型生成这24份回答。

</details>

### 练习6：都答对了，为什么优势还能一正一负

四份回答acc都为1，长度为 $[6,8,9,10]$，基础分1，使用第10节的软长度罚分。算最终奖励。按acc过滤与按最终reward过滤是否相同？若最后一份截断，先算均值后mask与先删除后算，第二份回答的居中优势分别是多少？

<details>
<summary>展开详解</summary>

长度罚分依次为 $[0,-1/2,-3/4,-1]$，最终奖励为 $[1,1/2,1/4,0]$。

acc全同，按acc方差筛选会拒绝该组；最终reward不同，按最终reward方差筛选则会保留。必须说明过滤指标在长度罚分之前还是之后计算。

全部四份的均值是：

$$
\frac{1+1/2+1/4+0}{4}=\frac7{16}.
$$

第二份的居中优势为 $1/2-7/16=1/16$。先删除最后一份时，剩余均值为 $7/12$，第二份优势为 $1/2-7/12=-1/12$。

这里仅比较统计、符号和截断mask身份，没有指定mask后loss的分母，因此不能继续声称算出了某个唯一loss。原4条/33token与剩余3条/23token是不同候选分母，真正实现要另外选择。

最终奖励中的长度代价也仍是回答级信号。把它广播给所有token，不等于得到了每一步推理是否正确的标签。

</details>


继续到[GLM-4.5带读](/zh-cn/papers/glm45)核原文中的奖励与轨迹，再用[Lab129](/zh-cn/labs/glm45-reward-gradients)比较两种归约的更新方向。


继续到[GLM-V带读](/zh-cn/papers/glmv)区分奖励验证、筛样与跨域证据，再用[Lab130](/zh-cn/labs/glmv-curriculum-sampling)检查有效组预算和领域占比。


沿[MiniMax‑M1专题](/zh-cn/models/minimax-m1)与[CISPO带读](/zh-cn/papers/minimax-m1-cispo)继续检查概率比、停止梯度与题组分母，再用[Lab137](/zh-cn/labs/cispo-weights)核对实际梯度和恢复。


四份正确解答若因长度与语言得到 1.1、1.0、1.0、0.9，组内便有正负优势。带着这四个数读归一与裁剪公式，再调节候选条件观察筛组结果。[Magistral 论文带读](/zh-cn/papers/magistral) · [奖励计算器](/zh-cn/labs/operation-order#magistral-rewards)
