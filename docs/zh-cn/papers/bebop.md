---
id: "paper-bebop"
title: "带读Bebop：把“多接受几个字”写成训练目标"
description: "从分布重叠和残差校正推导接受率，检查条件前缀、TV梯度、熵假设与额外token位置。"
kind: "paper"
part: "训练过程与实验方法"
order: 138
originalTitle: "Breaking Entropy Bounds: Accelerating RL Training via MTP with Rejection Sampling"
originalUrl: "https://arxiv.org/abs/2606.12370v1"
sourceChecked: 2026-10-22
code: "labs/132-bebop-rejection/README.md"
prerequisites:
  - id: course-inference-speculative-decoding
    title: 先让便宜模型猜几步，大模型怎样确认
    link: /zh-cn/course/13-inference-deployment/speculative-decoding
related:
  - model-glm51-glm52
  - lab-bebop-rejection
  - model-glm5
  - course-multi-token-prediction
sources:
  - title: "GLM-5.1官方发布文章"
    url: https://z.ai/blog/glm-5.1
    version: "2026-04-07，完整可见正文与指定图态；视频未完整观看"
  - title: "GLM-5.2官方发布文章"
    url: https://z.ai/blog/glm-5.2
    version: "2026-06-16，完整可见正文与六图"
  - title: "Bebop原报告v1"
    url: https://arxiv.org/abs/2606.12370v1
    version: "30页全文，图表与算法核读"
  - title: "IndexCache原报告v1"
    url: https://arxiv.org/abs/2603.12201v1
    version: "18页全文，13页图像覆盖图表与公式"
  - title: "固定SGLang拒绝采样核函数"
    url: https://github.com/sgl-project/sglang/blob/bffef64776ad9003ef93415a76d016952c39a19a/python/sglang/srt/speculative/reject_sampling.py
    version: "核函数与选定调用区段静态读取"
---

# 带读Bebop：把“多接受几个字”写成训练目标

原文为[Bebop，arXiv 2606.12370v1](https://arxiv.org/abs/2606.12370v1)，30页。先读[投机解码](/zh-cn/course/13-inference-deployment/speculative-decoding)，需要熵与softmax基础时回到[主线](/zh-cn/course/03-math-ml/logarithms-entropy-cross-entropy)。配套[Lab132](/zh-cn/labs/bebop-rejection)使用原创小概率表，不复制论文训练日志。

## 1. 作者想省掉哪一段等待？

强化学习先要生成轨迹，再评价、更新。长推理和多轮工具调用可能让轨迹生成成为瓶颈。MTP让轻量预测头先拟几个后续token，再交给目标模型一起验证；如果经常只接收第一个，省下的目标计算就会变少。

论文研究Qwen系列中的草稿接受行为，比较目标独立检查TO与经典拒绝采样RS，并用总变差TV训练草稿头。它把生成加速接到RL系统中；并不因此改变PPO/GRPO的优化目标，也不等于重做整个异步调度系统。

## 2. 接受率为什么等于两个分布的重叠？

固定一个前缀，目标分布为p，实际提议分布为q。先从q抽y，再以`min(1,p(y)/q(y))`接受，联合接受质量为`min(p(y),q(y))`。把所有y加起来：

$$
\alpha_{RS}=\sum_y\min(p_y,q_y)=1-\frac12\sum_y|p_y-q_y|=1-\mathrm{TV}(p,q).
$$

拒绝后从正残差`(p−q)+`归一化采样，补回缺少的质量，才能保持最终输出为p。只做接受测试、拒绝后随便从p重抽，会破坏这个推导。q=0位置不会被q抽中；p=q时拒绝分支不可达，不需要除以0。

TO则固定选择q最大的符号，接受概率为该符号在p中的概率。它可以看作点质量提议的特例，最终目标输出仍可随机。RS比TO接受率更高，当且仅当`TV(p,q)<1−p(argmax q)`；这不是“RS在任何分布与任何硬件都更快”。

<RejectionSamplingLab mode="distribution" />

## 3. 连续几步，不能直接乘三个平均数

令L为一轮接受的草稿数、最多γ步。至少接受j步，意味着前j步都通过。用尾概率求期望：

$$
\mathbb E[L]=\sum_{j=1}^{\gamma}\Pr(A_1\cap\cdots\cap A_j)
=\sum_{j=1}^{\gamma}\prod_{i=1}^{j}\Pr(A_i\mid A_1,\ldots,A_{i-1}).
$$

这里每个概率以此前通过为条件；也可以对完整历史逐分支积分。把不同前缀上测得的无条件平均接受率直接相乘，会忽略“容易通过的前缀更常进入下一步”。Lab132精确例子给1.12，错误算法给0.96。

论文Eq.12写的是草稿数，γ=3时不超过3；一些图却到3.7左右。代码能帮忙澄清：所核SGLang版本在核函数内计算草稿数，返回时明确加1，把校正或额外token纳入输出长度。于是γ=3时每轮输出可到4。这说明必须给出指标定义，不能不加区别地把论文图与公式视为同一计数。[固定调用处](https://github.com/sgl-project/sglang/blob/bffef64776ad9003ef93415a76d016952c39a19a/python/sglang/srt/speculative/eagle_utils.py#L560)

<RejectionSamplingLab mode="chain" />

## 4. TV损失直接对准了什么？

在单前缀上最小化TV，就最大化期望接受率。目标p停止求导，q为草稿logits的softmax；不在相等折点时，令`S=Σq·I(q<p)`：

$$
\frac{\partial\mathcal L_{TV}}{\partial z_j}
=q_j\left(S-\mathbf1[q_j<p_j]\right).
$$

论文还用多步接受长度作为目标，让能延长连续接受的改动得到不同权重。早期位置出现在更多乘积项，但权重受当前各步接受率影响；Lab132中第二步偏导1.71比第一步1.19更大，不能写成早一步总是更重要。

forward KL和软标签CE对logit的梯度都为q−p，也有绝对值不超过1的界。TV梯度有界不是它独有的性质。q很小可能使TV对该项推动很弱，但p可能很大，因此不能把“草稿觉得概率低”直接称为“无关尾部”。

在q=p折点，可以选择不同合法次梯度；论文用指示函数的一侧选择，当前PyTorch minimum在相等输入处分半。融合实现要固定选择，并让前向截断、mask和反向导数一致。

## 5. “熵越高越难接受”需要哪些条件？

在作者的若干训练轨迹中，熵与接受长度呈负相关；TV训练后拟合斜率明显减弱。这是有实验范围的发现。

论文进一步把最大概率视作Shannon熵的单调函数。一般多类别分布上这一步不成立：`(.600,.399,.001)`的熵约.680、最大值.6；`(.70,.15,.15)`的熵约.819、最大值.7，两者一起增加。Jensen提供的`max p≥exp(−H)`是下界，不能推出所有分布间的单调性。固定logits只改温度是一条受约束路径，要另行讨论。

TV后的“熵不敏感”推导也包含额外假设。若每一项都满足相对误差上界，则：

$$
|q_y-p_y|\le\delta p_y\ \forall y
\quad\Longrightarrow\quad
\mathrm{TV}(p,q)\le\delta/2.
$$

这条蕴含成立，但“用TV训练”不会自动证明前提。若只在有效支持内成立，还要加上支持外的剩余质量。附录与limitations也承认误差模型是启发式假设，覆盖外熵范围可能重新出现退化，需要在线联合训练。

第7.3节把TO描述为目标排名一交换就从接受跳为拒绝，也与本篇概率定义不一致：固定草稿最大符号0时，目标该项从.31降到.29，接受概率连续下降，没变成必拒绝。这样的内部差异应保留，不能替作者编造另一种未声明算法。

### 前两项都对上了，丢掉的那一成在哪 {#outside-mass}

只检查概率最大的两项，有时会错过所有拒绝。假设词表里只有甲、乙、丙、丁四个符号。目标模型和草稿模型各给出一行概率。

| 分布 | 甲 | 乙 | 丙 | 丁 |
|---|---:|---:|---:|---:|
| 目标 $p$ | 0.6 | 0.3 | 0.1 | 0 |
| 草稿 $q$ | 0.6 | 0.3 | 0 | 0.1 |

草稿提出甲、乙时全部接受。它偶尔会提出丁，目标给丁的概率却是零。此时拒绝丁，正残差只剩丙，必须补出丙。十次里平均有一次需要这一步，这样补回丙，最终各符号的概率才与目标一致。

回到[命题 4 的式 15](https://arxiv.org/pdf/2606.12370v1#page=8)。设只在检查过的集合 $S$ 内确认了 $|q_y-p_y|\le\delta p_y$。记 $p(S)$ 为目标分给这一组符号的总概率，$S^c$ 是剩下的符号。将总变差的和拆开，集合外只能先用 $|q_y-p_y|\le q_y+p_y$，于是

$$
\mathrm{TV}(p,q)\le
\frac{\delta p(S)+p(S^c)+q(S^c)}{2}.
$$

表中 $S$ 只含甲、乙。集合内可以取 $\delta=0$，集合外两行却各有 0.1。上界为 0.1，直接算出的总变差恰好也为 0.1。若把草稿那 0.1 从丁挪回丙，集合外的总量保持不变，实际总变差就变成了零。只知道剩余质量，可以给上界，还不能精确求出拒绝概率。

## 6. 图表真正支持多少结论？

表2在特定SFT/评测设置下报告TV与端到端TV的接受率收益，增量3—8应读作百分点，不能当相对百分比。表3混合了模型尺寸、代际与训练损失，部分旧模型在Agent列反而更高；它不能单独证明“越大越好”或某种loss的纯因果收益。

系统图中的每步RL时延、rollout平均时延与模型纯推理吞吐是不同指标。1.8倍端到端、2.4倍某类rollout等是作者所列实验结果，不能转成读者设备上的承诺。冻结MTP权重在这些实验里足够，不表示任何分布漂移下都无需更新。

还有原文内部冲突需要记下来：图10正文图注的相关系数，与图内图例不一致；图12b两条均值随生成位置总体上升，第7.6节却借它描述初高后低。附录称top-K近似误差可忽略，正文图14却展示截断退化。没有原始数据或作者澄清时，不从中选择一个版本冒充核定事实。

## 7. 从伪代码走到真实实现

附录算法3/4的额外token位置写得含混：γ个草稿全部接受后，需要目标对新前缀的第γ+1个分布。所核SGLang实现明确给TargetProbs多一行，在全接受分支使用新位置，且不越界读取只有γ行的DraftProbs。Lab132故意错用旧位置，会得到可观的输出分布偏差。[固定核函数](https://github.com/sgl-project/sglang/blob/bffef64776ad9003ef93415a76d016952c39a19a/python/sglang/srt/speculative/reject_sampling.py)

该实现还限定链状topk=1、词表一致与支持的EAGLE分支；目标p在温度及top-k/top-p处理之后，q是实际草稿采样分布。q不必与p采用同样截断，只要接受和残差都使用真正的q，就能保持数学校正。

工程细节包括CDF使用严格大于随机阈值，避免u=0挑到零质量格；提议缓存需O(γV)空间；TP间同步采样结果。所核代码对浮点退化的全零残差还有最后词表项回退，不能因此宣称每种数值边界都严格无偏。它的GSM8K测试是质量门槛，不代替完整分布测试；本书没有执行Triton或上游GPU测试。

## 8. 六个复述与动手题

<details><summary>接受测试正确，为什么还要残差采样？</summary>
接受部分只有min(p,q)的质量。拒绝后按(p−q)+归一化，才能把每项补回p；直接重抽p会给已经覆盖的部分再分配质量。
</details>

<details><summary>p=q且熵很高，RS一定很差吗？</summary>
不会。分布完全相等时TV=0、接受率1。熵本身不足以决定RS接受率。
</details>

<details><summary>三步草稿的“平均接受长度3.7”必然错吗？</summary>
先核指标。纯草稿数最多3；若额外校正或bonus计入，每轮输出最多4。只凭名称无法知道分母与计数。
</details>

<details><summary>TV梯度很小，说明该token不重要吗？</summary>
不一定。它含q因子，草稿低估而目标高概率的位置也可能被弱推动。要同时检查p、q和优化器动态。
</details>

<details><summary>怎样检查融合TV kernel，而不是只看loss接近？</summary>
在非折点用解析/自动求导/有限差分交叉核对；再单测相等点、截断、padding、分片归一化和非有限输入。前向相近不足以证明反向正确。
</details>

<details><summary>下一步训练什么，怎样避免伪造论文复现？</summary>
按Lab132训练设计做八符号任务与完整三步树，报告自己的真实输入、预算、结果和失败；把它标成机制实验。论文模型权重、训练语料、GPU日志与系统提速仍属于作者证据。
</details>
