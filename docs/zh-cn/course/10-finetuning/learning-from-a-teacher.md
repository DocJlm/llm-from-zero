---
id: course-learning-from-a-teacher
title: 跟着教师学：示范、概率分布与学生自己的前缀
description: 从同一句解释的硬标签和软目标出发，推导温度、T平方、序列蒸馏与学生前缀梯度，再用34参数预测器核对六种明确区分的配方。
kind: course
part: 第十编 · 微调与后训练
order: 1008
prerequisites:
  - id: course-direct-preference-optimization
    title: 不单独训练奖励模型：DPO 怎样直接学习偏好
    link: /zh-cn/course/10-finetuning/direct-preference-optimization
  - id: course-chat-templates-labels
    title: 一段对话怎样变成训练样本：角色、模板与回答标签
    link: /zh-cn/course/10-finetuning/chat-templates-and-labels
related:
  - course-choosing-adaptation
  - course-lora-low-rank-updates
goals:
  - 分清教师提供的内容、训练前缀来源和匹配目标
  - 推导软交叉熵、KL、温度与T平方的梯度条件
  - 区分完整序列分布、众数和beam近似
  - 解释学生前缀上的半梯度与完整分布梯度
  - 根据教师接口、词表、数据与计算条件选择蒸馏方法
code: labs/56-distillation/run_lab.py
sources:
  - title: Distilling the Knowledge in a Neural Network
    url: https://arxiv.org/abs/1503.02531v1
    version: 2015-03-09 v1，重点第2–5页的温度、梯度与实验条件
  - title: Sequence-Level Knowledge Distillation
    url: https://aclanthology.org/D16-1139/
    version: EMNLP 2016正式版，重点§3–4及表1–3
  - title: On-Policy Distillation of Language Models
    url: https://arxiv.org/abs/2306.13649v3
    version: 2024-01-17 v3，重点§2–3、算法1及附录A
  - title: Thinking Machines On-Policy Distillation
    url: https://thinkingmachines.ai/blog/on-policy-distillation/
    version: 2025-10-27 博客，核对原表的共同起点、外推和实际教师
  - title: Tinker 蒸馏配方与历史成绩
    url: https://tinker-docs.thinkingmachines.ai/cookbook/recipes/distillation/
    version: 2026-12-29 核文档示例与成绩所用模型。局部反馈对应先前核读的 cookbook 1e53aa3d1cdd6389b3290c2574641eccc0503242
---

<script setup>
import PrefixGradient from '../../../.vitepress/theme/components/PrefixGradient.vue'
</script>

# 跟着教师学：示范、概率分布与学生自己的前缀

学习助手被问到：“什么是平均数？”

一个已经会解释的模型回答：“先把三天的花费加起来，再除以3。”我们可以收集这种回答，让另一个模型学习。它的输入是问题，训练目标是教师写好的文字；算损失时，仍然是在预测下一个token。

这已经是一种蒸馏。**知识蒸馏**指利用一个模型提供的信号训练另一个模型。“教师”和“学生”说的是角色：教师不一定在所有任务上更好，学生也不一定必须更小。有时是把十个模型的集成压成一个模型，有时是让已有小模型学会特定任务的表达方式。

上一章用“两个回答哪个更好”的标签训练模型。这章换一类信息：教师能直接写示范，也可能告诉我们，它还考虑过哪些token，以及各自有多大概率。

要复算教师和学生在不同前缀下给出的概率，可打开[第十编 CPU 实验包](/labs/finetuning-experiments/finetuning-experiments.zip)里的 `labs/56-distillation`。

## 教师能给什么，学生又在哪里学

假设教师写到“先”这个位置。两种接口给出的信息可能不同：

- 文字接口只给出最终选中的词，比如“举例”。
- 概率接口还给出其他候选的概率，告诉我们“列公式”“做练习”等选项在这个前缀下各自有多大概率。

再换一个条件：学生自己已经写成“平均数就是最大的数”。继续拿教师原来的正确示范作为前缀，和让教师读到学生这段话后提供下一步分布，显然不是同一个训练情境。后者也不保证教师一定会纠正错误，但至少教师看到的是学生实际走到的地方。

整理配方时，分开问三个问题：

| 轴 | 具体选择 | 改变了什么 |
|---|---|---|
| 监督内容 | 教师文字、完整词表概率、已采样token的logprob | 每个位置提供多少、哪一种信息 |
| 前缀来源 | 固定资料、教师生成的序列、学生生成的序列 | 训练会遇到哪些上下文 |
| 匹配目标 | 硬标签交叉熵、forward KL、reverse KL等 | 怎样惩罚学生与教师的差异 |

这些选择可以组合。让教师离线生成文字，再做SFT；让学生生成前缀，再比较完整分布；只对学生已经采到的token索要教师分数，都是不同的配方。不要看到“在线蒸馏”四个字，就假定它们的损失和梯度相同。

## 一个正确词，和一整行概率

先把下一个token的世界缩到三个事件：“例子”“公式”“练习”。这是手算词表，不是真实模型的分词结果。本章统一用 $P$ 表示教师分布，$Q$ 表示学生分布。

| 事件 | 教师P | 学生Q |
|---|---:|---:|
| 例子 | .7 | .2 |
| 公式 | .2 | .3 |
| 练习 | .1 | .5 |

若只保留教师选出的“例子”，硬标签是 $(1,0,0)$，损失为 $-\log .2\approx1.60944$。若保留完整分布，**软目标交叉熵**为：

$$
\operatorname{CE}(P,Q)=-\sum_iP_i\log Q_i.
$$

每个事件都参与，只是权重不同。这一行的软CE约为1.43672。教师认为“公式”仍有两成可能，这项信息在硬标签中没有保留。

用学生logits $z$ 经softmax得到Q。硬目标的logit梯度是 $Q-(1,0,0)=(-.8,.3,.5)$；软目标的是 $Q-P=(-.5,.1,.4)$。它们都希望提高“例子”的概率，但对三个方向施加的力度不同。

更多数字不自动等于更好的监督。教师若对“练习”的概率估错，学生也会学这份误差；训练领域、上下文和教师可靠性仍然重要。

### CE和KL差了一个什么量

教师熵与forward KL分别为：

$$
\begin{aligned}
H(P)&=-\sum_iP_i\log P_i,\\
D_{\mathrm{KL}}(P\|Q)&=\sum_iP_i\log\frac{P_i}{Q_i}.
\end{aligned}
$$

展开后得到：

$$
\operatorname{CE}(P,Q)=H(P)+D_{\mathrm{KL}}(P\|Q).
$$

刚才那一行约为 $1.43672=.80182+.63490$。**固定这个前缀和教师分布时**，H(P)不随学生参数变化，CE与forward KL对学生有相同梯度，数值却不同。因此看到两个实现的loss差一个数，先核目标定义，不急着判谁算错。

“固定这个前缀”是条件。后面让学生决定前缀出现的频率时，要再检查这个教师熵能否当常数删掉。

### 师生答得一样，为什么学生还会动？ {#same-answer-gradient}

只保留两个候选词。教师给它们的概率是 0.75、0.25。把学生也设成这个分布，单独计算蒸馏项。按上面的 $Q-P$，学生两个 logit 的梯度都该是零。这个例子适合在训练之前检查自己写的损失函数。

下面让学生先照着教师回答，再把第一个词的概率提高到 0.90。每一行是一种独立情形，温度取 1，没有加入硬标签的损失。

```python
import torch
from torch.nn import functional as F

teacher = torch.tensor([[0.75, 0.25]], dtype=torch.float64)
for first in (0.75, 0.90):
    logits = torch.tensor([[first, 1 - first]], dtype=torch.float64).log().requires_grad_()
    loss = F.kl_div(logits.log_softmax(-1), teacher, reduction="batchmean")
    gradient, = torch.autograd.grad(loss, logits)
    print(f"{first:.2f}", f"{loss.item():.5f}", [round(v, 4) for v in gradient[0].tolist()])
```

第一行损失在浮点舍入误差内为零，两个梯度也是零；第二行损失约 0.09233，梯度为 `[0.15, -0.15]`。梯度下降会压低学生给第一个词的分数。如果师生相同时损失看起来是零，梯度却还在拉动学生，值得逐个检查传入的张量。

PyTorch 的第一个实参接收学生的**对数概率**。第二个实参默认接收教师的**概率**；写了 `log_target=True` 就要给教师的对数概率。如果把两份普通概率传进去再打开这个开关，相等的输入仍可能算出零损失，却给出非零梯度。这里的张量是“样本 × 候选词”，`batchmean` 对词求和后按样本数除。扩展到有补齐的句子，要先明确哪些预测位置算一个样本及其分母。[PyTorch 2.8 的 KL 输入和归约约定](https://docs.pytorch.org/docs/2.8/generated/torch.nn.KLDivLoss.html)

若教师给第二名也留了不少概率，只交第一名会丢掉多少信息？把[四个候选的概率](/zh-cn/papers/gemma-2#_2-从四个候选推到真实词表)代进[四词学生的更新实验](/zh-cn/labs/gemma-history#_5-让四词学生真的更新一步)，看一次更新后第二名往哪个方向走。再把监督换成只有第一名，比较梯度的符号。

## 温度让哪些信息变得明显

教师给每个事件一个logit $v_i$，学生给 $z_i$。使用温度 $T>0$：

$$
P_{T,i}=\frac{e^{v_i/T}}{\sum_j e^{v_j/T}},\qquad
Q_{T,i}=\frac{e^{z_i/T}}{\sum_j e^{z_j/T}}.
$$

增大T会使分布更平缓，原本很小的候选概率可能更容易参与训练。它也改变了目标，不能只把温度理解成一个无关紧要的显示选项。

用另一组固定logits隔离这个变化：教师为`[2,0,-1]`，学生为`[.3,-.2,.1]`。

```python
import math

teacher_logits = [2.0, 0.0, -1.0]
student_logits = [0.3, -0.2, 0.1]

def distribution(logits, temperature):
    scaled = [v / temperature for v in logits]
    peak = max(scaled)
    weights = [math.exp(v - peak) for v in scaled]
    total = math.fsum(weights)
    return [v / total for v in weights]

for temperature in [1.0, 2.0, 10.0, 100.0]:
    p = distribution(teacher_logits, temperature)
    q = distribution(student_logits, temperature)
    scaled_gradient = [temperature * (s - t) for s, t in zip(q, p)]
    print(temperature,
          [round(v, 6) for v in p],
          [round(v, 6) for v in scaled_gradient])
```

T=1时，教师约为`[.843795,.114195,.042010]`；T=2时约为`[.628532,.231224,.140244]`。这段代码的最后一列是什么，下面推导。

### 为什么经常乘T平方

对软CE求学生logit的导数。先用softmax的导数：

$$
\frac{\partial\log Q_{T,i}}{\partial z_j}
=\frac{\mathbf1[i=j]-Q_{T,j}}{T}.
$$

因此：

$$
\begin{aligned}
&\frac{\partial\operatorname{CE}(P_T,Q_T)}{\partial z_j}\\
&=-\frac1T\sum_i P_{T,i}\big(\mathbf1[i=j]-Q_{T,j}\big)\\
&=\frac{Q_{T,j}-P_{T,j}}{T}.
\end{aligned}
$$

若损失乘上 $T^2$，精确梯度就是 $T(Q_T-P_T)$，也就是代码打印的向量。

再看高温近似。记 $\bar z$ 为学生所有logit的均值，V为词表大小。当logit之间的相对差比T小时，一阶展开给出：

$$
Q_{T,i}\approx\frac1V+\frac{z_i-\bar z}{VT}.
$$

教师同理。所以：

$$
T(Q_{T,i}-P_{T,i})
\approx\frac{(z_i-\bar z)-(v_i-\bar v)}{V}.
$$

乘T²使梯度量级在这个近似下不再随着T增大而快速缩小。这里比较的是**分别去均值的logits**：给教师全部logits加7，softmax不变；直接拿未中心化logits做平方误差却会变。

这不是“加了T²，任何温度下梯度都一样”。上面例子的第一个梯度坐标在T=1/2/100时约为−.43147/−.51181/−.47977，明显不同。它们在高温时趋近中心化差的极限−.47778。温度改变概率目标，T²补偿梯度量级，二者作用不同。[Hinton论文第2–3页](https://arxiv.org/abs/1503.02531v1)

历史实验也没有统一最佳温度：这篇论文的MNIST例用T=20，语音实验的候选温度中最佳是2；Kim/Rush的Word-KD实验在1、1.5、2中选到1。换模型、容量、任务或数据，要重新验证，不能将某个温度当通用训练定律。

## 学教师写的一句话，省掉了什么

概率接口不总能拿到。教师只给文字时，可以将它当作学生的训练回答。一个完整序列的概率按条件概率相乘：

$$
Q(y\mid x)=\prod_t Q(y_t\mid x,y_{<t}).
$$

取负对数，就是对这条固定序列的token NLL求和。学生学教师文字时仍用给定的回答前缀，一次前向即可给序列评分，不必先碰巧生成出整条序列。

不过，“学一条教师回答”和“学教师的全部序列分布”不同。后者的序列交叉熵是：

$$
\mathbb E_{y\sim P}\left[-\log Q(y\mid x)\right].
$$

它要按教师可能生成的各种序列加权。实际中序列太多，常用近似。Kim/Rush的Sequence-Level KD先用教师分布的众数，也就是概率最高的整条序列，替代完整分布；再用beam search近似找这条序列。[原论文§3.2](https://aclanthology.org/D16-1139/)

### 一棵两步树，看清greedy和众数

只允许A、B两个事件，输出恰好两步。教师在根选A/B的概率为.6/.4；在A后为.55/.45；在B后为.05/.95。四条完整轨迹是：

| 轨迹 | 计算 | 教师联合概率 |
|---|---|---:|
| AA | .6×.55 | .33 |
| AB | .6×.45 | .27 |
| BA | .4×.05 | .02 |
| BB | .4×.95 | .38 |

greedy第一步选择A，第二步还是A，得到AA。全局概率最高的却是BB。第一步保留A、B两个候选的beam2在这棵小树上能找到BB；真实长序列的beam2没有这种保证。

这里有两层近似：

1. 把全部概率放在众数这一条序列上（点质量），替代教师的整个分布。
2. 用有限宽度搜索近似找到众数。

确定性选众数不是从P随机采样，不能说它是完整序列CE的无偏样本。真正按P采样多条序列，在适当条件下可以做Monte Carlo估计；两者保留的多样性和不确定性不同。

如果教师写好的文字可以存下来，后续能重复使用，也不必保存每个位置的整个词表概率。代价是许多备选事件及其相对概率丢失了。老师写错的文字同样可能被稳定地学进去。

### 固定gold前缀也不等于所有教师前缀

假如资料只给AA，逐位置软目标会查看根、A这两个前缀。完整教师序列期望还会按教师走到B的概率查看B前缀。两种训练数据上的前缀分布不同，不能只因为每个位置都用了教师概率，就说已经匹配了整个序列分布。

另用一个手写学生Q来复算：根A/B各.5，A后为.8/.2，B后为.1/.9。这不是后面网络的随机初态。

```python
import math

p_root, p_after_a, p_after_b = [0.6, 0.4], [0.55, 0.45], [0.05, 0.95]
q_root, q_after_a, q_after_b = [0.5, 0.5], [0.8, 0.2], [0.1, 0.9]

def joint(root, after_a, after_b):
    return [root[0] * after_a[0], root[0] * after_a[1],
            root[1] * after_b[0], root[1] * after_b[1]]

def cross_entropy(p, q):
    return -math.fsum(a * math.log(b) for a, b in zip(p, q))

p = joint(p_root, p_after_a, p_after_b)
q = joint(q_root, q_after_a, q_after_b)
full_sequence = cross_entropy(p, q)
hard_mode = -math.log(q[3])  # 教师众数BB
fixed_aa_prefix = cross_entropy(p_root, q_root) + cross_entropy(p_after_a, q_after_a)
print(round(full_sequence, 8), round(hard_mode, 8), round(fixed_aa_prefix, 8))
```

得到约`1.28742149、.79850770、1.54012319`。它们分别是完整序列CE、教师众数硬NLL、固定AA前缀的Word-CE，各自回答不同的问题。这里都按两步求和，没有夹入长度平均。

## 两个词表大小相同，仍可能对不上

教师的三列如果按`[A,B,C]`排列，学生却按`[B,A,C]`排列，直接逐列做KL，会拿教师的A去比较学生的B。即使两个张量都是`[batch,length,3]`，计算也没有语义依据。

需要对齐的不仅是列，还包括前缀和预测位置。一个模型把“平均数”当一个token，另一个分成几个token，对同一段文字的逐token概率也不能直接相减。它们甚至没有相同数量的预测事件。

只蒸馏文字时，可以先取得教师文本，再用学生tokenizer重新编码，按学生的标签规则做SFT。完整分布蒸馏则需要相同事件空间，或专门设计、验证概率映射。教师API若只给top-k值，剩余概率质量怎样处理也属于目标定义；截掉再归一化并非原始完整分布。

接真实LM时，继续检查1002的聊天模板，以及1007的prompt/EOS/PAD和shift规则。概率轴对齐，不会自动替你解决标签边界。

可以拿[两份 R1 分词器的交接练习](../../models/deepseek-r1#copy-the-ids)检查这件事。先让两边交换“把书放回架上。”的编号，再改成传文字。比较第一个编号和“架上”这两个字对应的位置，看看词表对不上和序列长度对不上分别发生在哪里。

## 让教师跟着学生走，梯度又多了一层

固定资料提供的前缀可能一直很正确。学生部署时却会走到自己的前缀，甚至是训练中很少见的错误前缀。**On-policy蒸馏**把学生当前生成的轨迹纳入训练，让教师在这些状态上提供信号。

GKD的一种做法是：学生先生成，教师对学生前缀给完整分布，再匹配师生分布。论文明确停止生成轨迹分布的梯度；生成出来的离散token在本次更新中被当作数据。[GKD §2–3、算法1](https://arxiv.org/abs/2306.13649v3)

为了看清这是什么意思，令 $d_\theta(y)$ 是在一条轨迹y上的平均token散度。若真的定义完整目标：

$$
J(\theta)=\sum_y Q_\theta(y\mid x)d_\theta(y),
$$

乘法求导会得到两项：

$$
\begin{aligned}
\nabla_\theta J
&=\mathbb E_Q[\nabla_\theta d_\theta(y)]\\
&\quad+\mathbb E_Q[d_\theta(y)\nabla_\theta\log Q_\theta(y\mid x)].
\end{aligned}
$$

第一项是在这批已经选定的轨迹上调整预测。第二项来自学生改变“走到各条轨迹的概率”。GKD所述的停止采样分布梯度，只保留第一项，常称这种更新为**半梯度**。

即使把所有轨迹枚举出来、没有抽样噪声，两项仍然不同。不能因为离散采样无法直接做普通路径反传，就说整个期望对参数没有导数；也不能把第一项写成两项都算了。

### 两步时，可以把差别写得很短

对某个提示，学生第一步选A的概率为 $q_A$。记根、A后、B后的token散度为 $D_0,D_A,D_B$。每条两步平均的期望为：

$$
J=\frac12\big[D_0+q_AD_A+(1-q_A)D_B\big].
$$

半梯度先固定当前 $q_A$，再求D的梯度。完整梯度还会多出：

$$
\frac12(D_A-D_B)\nabla_\theta q_A.
$$

这项比较学生更常进入哪一个后继前缀所带来的目标变化。它不是一个更复杂写法下自动等于0的项。

还要分清KL方向。forward KL是 $\sum_iP_i\log(P_i/Q_i)$，reverse KL是 $\sum_iQ_i\log(Q_i/P_i)$。温度1下对学生logit的梯度分别为：

$$
\begin{aligned}
&\partial_{z_i}D_{\mathrm{KL}}(P\|Q)=Q_i-P_i,\\
&\partial_{z_i}D_{\mathrm{KL}}(Q\|P)\\
&=Q_i\left[\log\frac{Q_i}{P_i}-D_{\mathrm{KL}}(Q\|P)\right].
\end{aligned}
$$

在容量受限、教师有多个模式时，方向可能影响学生怎样分配有限能力；若学生能精确表示教师分布，两种KL都可以在Q=P处达到0。reverse KL不是“天然更正确”的损失。

完整forward**序列**KL要按教师的前缀分布展开；GKD的学生前缀上逐token forward KL，用的是另一种前缀权重。完整reverse序列KL虽然涉及学生前缀，也仍要核清是否求了那一层分布梯度，不能只凭函数名判断。

<details>
<summary>深入：教师固定，为什么完整CE与KL的梯度还可能不同？</summary>

固定前缀时，两者差H(P)。但教师在A后和B后的熵可以不同。学生前缀完整期望的CE与KL之差为：

$$
\begin{aligned}
&\frac12\big[H(P_0)+q_AH(P_A)\\
&\qquad +(1-q_A)H(P_B)\big].
\end{aligned}
$$

其梯度为：

$$
\frac12\big[H(P_A)-H(P_B)\big]\nabla_\theta q_A.
$$

教师固定，是说每个给定前缀下的P不随学生参数变化；学生到达哪个前缀的概率仍会变。若固定访问概率、两个后继熵相等，或所检查的参数方向根本不改变访问概率，这一项就为零。用`.9/.1`和`.1/.9`这样的对称后继分布举例，会恰好掩盖这项，所以实验专门用了不等熵的教师表。

</details>

### 第一步该往哪边调？ {#which-prefix}

回到刚才那棵两步树。只让学生第一步的 A 分数 $w$ 变化，B 分数固定为 0。于是 $q_A=\sigma(w)$。走到 A 后，学生下一步选 A 的概率仍是 0.8。走到 B 后，仍是 0.1。这两个后继分布都不随 $w$ 改变。

教师第一步选 A 的概率为 0.6。先让学生取 0.58。如果只看第一步，我们会想把学生的概率调高。现在看第二步。走到 A 后，学生和教师的分布差得更多。改变第一步的分数，也会改变学生遇到这个难点的次数。

<PrefixGradient />

算一遍“前向 KL”。半梯度是 $(0.58-0.60)/2=-0.01$，除以 2 来自两步平均。两个后继的 KL 约为 0.158837、0.016707。访问概率带来的那一项为

$$
\frac{0.158837-0.016707}{2}\times0.58\times0.42
\approx0.017312.
$$

两项相加约为 0.007312。用梯度下降时要减去梯度，所以半梯度会调高第一步的 A 分数，完整梯度却会调低它。这是因为完整目标还允许学生通过少走难分支来降低损失。

把概率调到 0.60。第一步已经和教师一致，半梯度为零。完整梯度仍约为 0.017056。再切到“软交叉熵”，看看哪一项变了。这里特意把根和后继的参数分开，下面的 34 参数网络会在不同前缀之间共享参数。

## 用34个参数实际检查一次

Lab56把上面的两步树扩成两个提示：A代表“例子”、B代表“练习”，每次输出两个动作。教师仍是一张人工固定的条件概率表。它不代表某个真实模型对“怎样教学”的判断。

| 提示 | 空前缀P(A) | A后P(A) | B后P(A) |
|---|---:|---:|---:|
| 学新概念 | .60 | .55 | .05 |
| 回顾旧概念 | .45 | .95 | .40 |

每行P(B)都等于1−P(A)。学生看到的是2维提示one-hot加3维前缀one-hot。六个上下文组成 $X\in\mathbb R^{6\times5}$，经过一个小网络：

$$
\begin{aligned}
H&=\tanh(XW_{\mathrm{in}}+b_h),\\
z&=HW_{\mathrm{out}}+b_o.
\end{aligned}
$$

$W_{\mathrm{in}}$形状5×4，$b_h$有4项，$W_{\mathrm{out}}$形状4×2，$b_o$有2项，共 $20+4+8+2=34$ 个参数。H为6×4，输出logits为6×2。

每行已经编码完整前缀，预测下一事件。这里固定两步，没有EOS/PAD、变长终止或token移位；它负责展示分布和前缀选择，完整LM的序列接口已经在前几章实现过。

初始化seed为5601，完整34个数也存在fixture里。六个分支都从同一初态各更新一次，使用CPU float64、SGD学习率.05，无动量、无weight decay和裁剪：

| 配方 | 更新前loss | 一步后的同目标loss |
|---|---:|---:|
| 教师众数硬NLL | .69547679 | .69395009 |
| 固定资料前缀forward KL，T1 | .02326589 | .02250430 |
| 同固定前缀软CE，T2并乘T² | 2.78330922 | 2.78253779 |
| 学生前缀精确期望，冻结测度 | .13572912 | .13516127 |
| 同一期望，完整分布梯度 | .13572912 | .13539279 |
| 每提示3条采样轨迹，冻结轨迹 | .12907840 | .12878496 |

这是作者固定概率表上的实际计算。各行的目标、缩放或前缀不同，不能按loss大小宣布胜负。尤其硬众数与固定资料KL同时改变了监督内容和前缀来源，不能将差异单独归因于“软标签更好”。

最后三个分支更适合看梯度条件。精确期望的两行初态loss相同，梯度范数却约为.10718和.08220；它们算的导数不同。冻结测度的分支更新后，沿用本步测度的目标是.13516127，若按更新后的学生分布重新加权，则是.13530048。报告将两者分开保存。

采样轨迹来自运行前固定的uniform输入，没有挑好看的样本。此次两个提示各采到AB、BA、BB，空/A/B前缀的访问次数都是3/1/2。六条两步轨迹共有12个目标位置，loss除12；小样本的.12907840不必等于精确期望的.13572912。

对两个提示平均时，精确期望是：

$$
\begin{aligned}
&\frac14\sum_{x=0}^{1}\big[D_0(x)\\
&\qquad +q_A(x)D_A(x)\\
&\qquad +(1-q_A(x))D_B(x)\big].
\end{aligned}
$$

分母4来自两个提示各两步；6个独特上下文不能简单等权除6。固定资料的两条序列也是4个位置。硬NLL在本例也额外除固定长度2，以统一位置平均口径；这与原序列NLL只差已声明的常数缩放。变长时还要区分逐序列平均和有效token平均，不能沿用这个固定因子。

实验还独立检查了六个分支加完整CE诊断的全部参数和输入梯度：$7\times(34+30)=448$ 个坐标，用纯Python重新实现前向和中心差分，最大误差约 $4.13\times10^{-10}$，低于预定容差。没有只挑几条看起来正常的梯度方向。

运行命令如下，输出目录必须是新的：

```powershell
.venv/Scripts/python.exe -B -X utf8 labs/56-distillation/run_lab.py --output labs/56-distillation/outputs/my-distillation
.venv/Scripts/python.exe -B -X utf8 labs/56-distillation/checks.py
.venv/Scripts/python.exe -B -X utf8 labs/56-distillation/verify_saved.py labs/56-distillation/outputs/my-distillation/report.json
```

依赖和其他系统的解释器路径在实验README。验证器从初始数组重新计算轨迹、损失、梯度和更新，并核对全部JSON字段。只做这次确定性一步，不提供通用长训练恢复接口。

## 现代工程里，教师可能只给已采样token打分

完整词表分布很有用，但并非所有接口都返回它。Thinking Machines在2025年公布的on-policy蒸馏实验采用另一种信号：学生先生成，教师只给这些**已采样token**的logprob，不要求top-k或完整logits。[原博客](https://thinkingmachines.ai/blog/on-policy-distillation/)

设学生用 $Q_{\mathrm{old}}$ 采到动作 $a_t$，前缀为 $h_t$，记录：

$$
k_t=\log Q_{\mathrm{old}}(a_t\mid h_t)-\log P(a_t\mid h_t).
$$

一个k_t可以为负。例如学生对这个token概率.2，教师为.6，log比值就是 $\log(1/3)$。只有按学生条件分布求期望时，才得到非负的reverse KL；单个token的log比值不是一个必然非负的“KL分数”。

固定公开配方默认把k_t当已记录的数值，使用当前策略与采样策略的概率比来提供梯度。将其写成对应的局部损失形式：

$$
\sum_t
\frac{Q_\theta(a_t\mid h_t)}{Q_{\mathrm{old}}(a_t\mid h_t)}
\operatorname{stopgrad}(k_t).
$$

`stopgrad`表示本次反传不穿过这份系数。在当前参数等于采样参数时，一项的梯度为 $k_t\nabla\log Q_\theta(a_t\mid h_t)$。把k_t也连回当前图，会变成另一种有限样本更新。官方接口在这里逐token求和，归约方式也不能默认为token均值。[公开损失定义](https://tinker-docs.thinkingmachines.ai/tinker/losses/importance-sampling/)

在本节核读的固定版本里，默认折扣参数为 0，只使用当前位置的反馈；完整序列reverse KL还涉及早期决策怎样影响以后遇到的前缀。其完整期望梯度在相应条件下包含未来的log比值和：

$$
\mathbb E_Q\left[
\sum_t\nabla\log Q(a_t\mid h_t)
\sum_{u\ge t}k_u
\right].
$$

因此，这个默认局部估计、GKD的完整分布匹配、完整序列KL梯度，要分别讲。它们都能从学生前缀获得信号，却不因此成为同一算法。带工具观察和折扣时，还需要检查哪些位置是学生动作、哪些只是上下文；不能把所有可见token都作为同一种决策。

### 同一页里的命令和成绩用了同一对模型吗？

在[蒸馏配方的推理实验](https://tinker-docs.thinkingmachines.ai/cookbook/recipes/distillation/)里，先遮住命令，只看成绩旁边的括号。再打开命令，核对学生、教师和 LoRA 的秩。按 2026 年 12 月 29 日核到的页面，可以分出三条记录。

| 看哪里 | 学生和教师 | 这条记录能说明什么 |
|---|---|---|
| [2025 年博客的推理实验](https://thinkingmachines.ai/blog/on-policy-distillation/) | 学生从 Qwen3-8B-Base 出发，脚注说实际用 8B 教师 | 计算量对照按 32B 教师估算，要分开记 |
| 配方页的历史成绩 | Qwen3.5-9B-Base 和 Qwen3.5-9B | 秩 128，在线蒸馏 200 步后 AIME ’24 约 76.7%。页面注明该底座于 2026 年 12 月 14 日退役 |
| 配方页的示例命令 | Inkling-2-Mini-Base 和 Inkling-2-Small | 命令给的是秩 64，还要传入监督微调后的检查点 |

所以，不能把 76.7% 填进最后一行的实验日志。再查一次长度。命令中的 16,384 是训练时生成的上限，文档另列的 64,000 用于评估。即使两处参数都叫 `max_tokens`，也要记下各自用在哪一步。

## 省下的计算，要从哪里开始算

教师不反传，也仍需要权重和前向计算。学生on-policy生成通常是逐步解码，之后还要做带梯度的训练前向和反向。离线硬文本可以多次重用；在线教师评分更贴近当前学生，却可能反复发生。

仅看完整logits的存储：batch=8、长度1024、词表32768、每元素2字节，一份张量需要：

$$
\begin{aligned}
&8\times1024\times32768\times2\\
&=536870912\text{ 字节}\\
&=0.5\text{ GiB}.
\end{aligned}
$$

教师和学生两份就是1 GiB。这还没算权重、激活、梯度、优化器和更高精度的中间值，不是峰值显存。Lab56的34个float64学生权重只有272字节，也不能拿来外推真实LM的总开销。

读论文的“节省多少倍”时，列出教师成本、学生成本和共同起点。前述博客的后续OPD教师/学生FLOPs为 $8.4\times10^{19}$ 和 $8.2\times10^{19}$，合计 $1.66\times10^{20}$；离线对照写 $3.4\times10^{21}$ 和 $1.5\times10^{21}$。若离线数据已经给定或可多次摊销，分子只计离线学生，分母仍计OPD教师加学生，得到 $1.5\times10^{21}/(1.66\times10^{20})\approx9.036$ 倍；连离线教师生成一起计，才是 $4.9\times10^{21}/(1.66\times10^{20})\approx29.518$ 倍。

但这里共同的400K SFT起点另列，离线2M数据的性能还是外推值。博客另述50—100倍自蒸馏加速也不计先训练出RL教师的费用，并有batch和上下文差异。它们不能直接变成某张显卡的收费倍数或从零训练总成本。[原文预算表与注释](https://thinkingmachines.ai/blog/on-policy-distillation/)

实际选方法时，先核这些条件：教师究竟返回文字、采样token的logprob还是完整分布；师生词表能否对齐；已有多少可复用文本；学生当前输出是否足以提供有用前缀；评测是否覆盖新任务和需要保留的旧能力。小学生的部署成本较低，并不意味着造出教师、整理数据和完成蒸馏也便宜。

教师分布接近不是事实验证。教师可能学错、忽略题意，或对学生的错误前缀继续自信回答。蒸馏后的模型可以在某些评测上超过教师，也可能在未测能力上退化；要用独立任务和数据评估，不能由训练KL下降直接推出“能力完整传过去了”。

## 练习

### 1. 三种教师信号，改了哪几个轴

教师写好十万条解释，学生重新分词后做SFT；学生自己写出回答，教师返回整行词表概率；学生自己写出回答，教师只返回已采样token的logprob。这三种情形分别用了什么监督和前缀？第三种是否自动等同于第二种？

<details>
<summary>展开解答</summary>

第一种用硬文本，前缀来自教师生成的固定序列，训练时做给定序列NLL。学生可重新分词，但要重新构造自己的模板和标签。

第二种前缀来自学生，监督是完整分布；仍要注明forward/reverse等目标以及是否对前缀分布求导。

第三种同样用学生前缀，但只看采样token的分数。它通常需要相应采样估计与停止梯度的系数，不能假装已经拿到每个位置全部事件的概率。词表、前缀和位置仍需兼容，“只要logprob”没有自动消除对齐问题。

</details>

### 2. T平方能保证什么

教师logits为`[2,0,-1]`，学生为`[.3,-.2,.1]`。写出乘T²后的软CE对学生logit的精确梯度与高温极限。给教师全部logits加7，会怎样？

<details>
<summary>展开解答</summary>

精确梯度为 $T(Q_T-P_T)$。教师均值为1/3，学生均值为1/15，因此高温极限为：

$$
\begin{gathered}
\frac{(z-\bar z)-(v-\bar v)}3\\
\approx\begin{pmatrix}
-.47777778\\ .02222222\\ .45555556
\end{pmatrix}.
\end{gathered}
$$

给全部教师logits加7不会改变任何温度下的softmax，也不会改变这条软目标梯度；中心化后的教师logits同样不变。原始未去均值的logit平方误差会改变，所以“高温等于logit匹配”必须注明中心化与近似条件。

固定T=2，损失乘4与不乘4的梯度恰差4倍；比较T=1和T=2则还改变了P/Q分布，不能承诺梯度相同。

</details>

### 3. 为什么最高概率的第一步会错过整句众数

用正文第一棵两步树，算AA/AB/BA/BB的概率、greedy和众数。用众数作硬标签，是否是在无偏估计完整教师序列CE？

<details>
<summary>展开解答</summary>

四条概率为.33/.27/.02/.38，和为1。greedy先选.6的A，再选.55的A，得到AA；BB的整句概率.38更高。

beam2在本树第一步保留两个分支，因此能找到BB；长句和大词表不保证。把P换成BB上的点质量，丢掉了其他三条概率。固定选BB不是按P采样，所以不是无偏Monte Carlo估计。序列分布变点质量和有限beam找众数，是两层不同近似。

</details>

### 4. 同一个前向值，怎样有不同梯度

单提示两步目标为 $J=[D_0+q_AD_A+(1-q_A)D_B]/2$。固定q_A求导和完整求导相差什么？在固定轨迹上，改最后一个采样token，为什么未必改变全分布KL？

<details>
<summary>展开解答</summary>

完整梯度减半梯度为 $(D_A-D_B)\nabla q_A/2$。D本身也依赖学生，半梯度仍要对它们求导；停止的是状态概率这条路径，不是把所有学生概率都detach。

第二步全分布KL比较的是给定首token前缀下的P和Q，包含A/B两类。采样最后选A还是B，不改变已经固定的前缀，因此不改变这一步完整分布KL。若改成只对采到的token算硬NLL或log-ratio，监督数值就可能改变。这正是两种接口信息不同的地方。

</details>

### 5. 教师不更新，教师熵是否就一定是常数

设A后的教师分布为(.55,.45)，B后为(.05,.95)。学生根选择A的概率为q_A。为什么完整学生前缀期望中的CE与KL可能有不同梯度？

<details>
<summary>展开解答</summary>

两者差的是加权教师熵，不是某一个固定前缀的H(P)：

$$
\begin{aligned}
&\frac12\big[H(P_0)+q_AH(P_A)\\
&\qquad +(1-q_A)H(P_B)\big].
\end{aligned}
$$

两个后继熵约为.68813881和.19851524，差约.48962357。梯度差为 `.48962357/2`乘 $\nabla q_A$。若像Lab56那样还有第二提示并等权平均，本提示的系数再除2，成为熵差除4。

教师概率本身没变，但学生访问两个前缀的比例会变。冻结q_A时，这一项对本次更新才是常数；若用互为排列的两种教师分布，则熵相同、差恰好为0，这个特例不能支持一般结论。

</details>

### 6. 算一次分母，再算一次资源

Lab56两个提示各固定一条两步参考序列，或各采三条两步轨迹，位置平均的分母分别是多少？精确学生期望为什么不是6？34个float64学生参数和B=8、L=1024、V=32768的一份BF16 logits分别需要多少存储？

<details>
<summary>展开解答</summary>

固定参考序列有2×2=4个位置；采样有2×3×2=12个位置。精确期望对两个提示平均，并对两步平均，分母为4；第二步A/B前缀按学生概率加权，6个独特上下文不是等权6个样本。

学生权重34×8=272字节，若另列一份同精度梯度还需272字节。BF16 logits为8×1024×32768×2=536870912字节，即0.5 GiB。后者尚不含教师另一份logits、权重、图和优化器；前者也不是程序内存。

一个目标下降只能说明这次更新改善了该目标。不能据此推出教师没有错误、学生学到了全部能力、运行速度更快，或从零算总成本一定便宜。真实选择还需要质量评测、教师费用和实际运行条件。

</details>


## 延伸：教师保持不变，学生的起点逐级缩小

[Ministral3带读](/zh-cn/papers/ministral3)把本章的概率匹配放进剪枝恢复流程：14B、8B、3B的初始化逐级传递，预训练教师仍是原Small3.1。[教师身份交互](/zh-cn/models/mistral-small-models#ministral-cascade)将初始化与软目标画成两条路径；[两区门店实验](/zh-cn/labs/shop-count)进一步设计随机/剪枝初始化与硬/软监督四分支，单独记录前级投入。已有Lab56的前缀与一次更新结果不替代这些新增训练设计。

如果学生从教师的权重中剪出来，刚剪完的排名还可能在恢复训练后改变。[Minitron 的等预算对照](/zh-cn/papers/minitron)给出两行名次翻转的实数；[标签通道实验](/zh-cn/labs/label-channel-pruning)可以逐张查看学生和教师分布。

同一段中文在教师和学生那里会占几个位置？[R1‑0528 的六个编号和学生的七个编号](../../models/deepseek-r1#tokenizer-identity)给出了可对照的实际编码。

再换一个条件。假设你只有两份从同一基座出发的适配权重，已经拿不到教师对每个词打的分。能把两份改动各取一半吗？下一课[把几份适配权重合成一份模型](./combining-adapted-models)，先算两个任务把同一个参数往相反方向推时会发生什么。
