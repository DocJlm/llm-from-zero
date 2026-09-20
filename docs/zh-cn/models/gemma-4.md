---
id: model-gemma-4
title: Gemma 4：图像、声音与历史上下文，分别怎样进入模型
description: 从一条图文语音请求讲起，拆开PLE有效参数、12B原始像素与波形输入、稀疏专家、部分RoPE和KV表示，连接训练与评测证据。
kind: model
part: 多模态与高效架构
order: 115
family: Gemma
versions:
  - Gemma 4 E2B、E4B、12B Unified、26B-A4B、31B
sourceChecked: 2026-09-20
prerequisites:
  - id: course-decoder-block
    title: 完整的微型解码器
    link: /zh-cn/course/06-transformer/decoder-block
  - id: model-gemma-3n
    title: Gemma 3n的参数与计算
    link: /zh-cn/models/gemma-3n
related:
  - paper-gemma-4
  - lab-gemma-4
  - model-gemma-history
  - resource-memory-ledger
sources:
  - title: Gemma 4 Technical Report
    url: https://arxiv.org/pdf/2607.02770v2
    version: v2，17页，2026-07-24
  - title: 官方模型卡
    url: https://ai.google.dev/gemma/docs/core/model_card_4
    version: 2026-09-20缓存正文
  - title: JAX核心实现
    url: https://github.com/google-deepmind/gemma/blob/0513283af5afffa27390b6ede2facc35d0f16e08/gemma/gm/nn/gemma4/_modules.py
    version: Embedder、Attention、Block
  - title: Unified参考实现
    url: https://github.com/huggingface/transformers/blob/c587bc884db2c2e31fc2b8102314656b17aa07b1/src/transformers/models/gemma4_unified/modeling_gemma4_unified.py
    version: 原始像素与音频输入、有效位置选择
---

# Gemma 4：图像、声音与历史上下文，分别怎样进入模型

给学习助手一张手写笔记，再录一句“帮我检查第二行”，模型要先解决一个很具体的问题：照片是一组三维像素，录音是一串采样值，文字是一串 token ID，怎样把它们放到同一个序列里？

它们最终都要成为向量。文字可以按 ID 查 Embedding；图像和音频则需要另一条输入通路。模型开始作答以后，又会产生新的问题：每步要读多少权重，过去的内容要保存多少，录音和图片占了多少上下文位置？

Gemma 4 的几种尺寸，对这些问题给出了不同答案。本章按这些计算过程展开。动手部分在 [Lab 40](/zh-cn/labs/gemma-4)，报告中的比较条件放在 [原文带读](/zh-cn/papers/gemma-4)。

## 1. 同一个家族，三种参数账

先区分三个数字：

- **总参数**：模型保存了多少可学习的数。
- **有效参数**：官方为 E2B/E4B 使用的统计方式，把大型 PLE 查表与主要计算部分区分开。
- **激活参数**：MoE 处理一个 token 时，实际选中的专家加其他参与计算的参数。

它们都不是运行内存。运行还要装下历史 KV、临时激活、输入模块和其他数据。

| 型号 | 模型卡给出的参数口径 | 输入路径的主要差异 |
|---|---|---|
| E2B | 2.3B effective，计入 embeddings 为5.1B | PLE；150M视觉编码器；305M音频编码器 |
| E4B | 4.5B effective，计入 embeddings 为8B | PLE；相同规模的两类编码器 |
| 12B Unified | 11.95B | 原始像素与波形投影，无独立视觉/音频编码器 |
| 26B-A4B | 25.2B total、3.8B active | 稀疏专家；550M视觉编码器；无音频输入 |
| 31B | 30.7B | Dense；550M视觉编码器；无音频输入 |

这是模型卡口径。报告 Table 1 又把 embedding、主要矩阵、编码器、drafter 分列；名字中的整数 B 也经过取整。做设备预算时，需要先声明计入哪些模块，不能把这些数强行当成同一个精确加总。官方给出的输出模态都是文字；支持音频输入不等于能生成语音。[模型卡](https://ai.google.dev/gemma/docs/core/model_card_4)、[报告第2页](https://arxiv.org/pdf/2607.02770v2#page=2)

E2/E4 的上下文配置为131072个位置，其余三种为262144。配置里的“最大长度”说明模型允许接收的范围，任务能否在这个长度内成功，还要看评测。

## 2. E2B 为什么要存二十多亿个 PLE 参数

在 [Gemma 3n](/zh-cn/models/gemma-3n) 中，我们见过按层提供额外 token 向量的方法。Gemma 4 的 E2/E4 继续使用 PLE，每个 token、每层各有256个数。

设词表大小为 $V$，层数为 $L$，每层额外宽度为 $P$。表的形状是 $[V,L,P]$：

$$
N_{\mathrm{PLE}}=VLP.
$$

E2 的固定配置为 $V=262144,L=35,P=256$，因此：

$$
\begin{aligned}
N_{\mathrm{PLE}}&=262144\times35\times256\\
&=2348810240.
\end{aligned}
$$

这张表超过二十亿参数。处理一个具体 token 时，查出的却是 $35\times256=8960$ 个数，不是把整张表都乘一遍。E4 的42层对应2818572288个表参数。**表可以查得少，保存它的空间仍然存在。**

实际每层输入还包含投影。设 $e_t$ 是位置 $t$ 的输入向量，$E[u_t,\ell]$ 是 token $u_t$ 在第 $\ell$ 层的表项。一种按固定 JAX 实现写出的表达是：

$$
\begin{aligned}
c_{t,\ell}
&=\operatorname{RMSNorm}
\left(e_tW_{\ell}/\sqrt D\right),\\
p_{t,\ell}
&=\frac{c_{t,\ell}+\sqrt P\,E[u_t,\ell]}{\sqrt2}.
\end{aligned}
$$

$D$ 是主干宽度，$W_\ell$ 把 $D$ 维投到 $P$ 维。这里的 $e_t$ 是接入主干时的输入表示；对纯文字通常来自主 Embedding，多模态位置还会有媒体向量替换。它不是“先看完整段上下文才得到的当前层 hidden”。

在第 $\ell$ 层完成 Attention 和 FFN 的残差连接后，得到 $h_{t,\ell}$。模型用当前状态决定如何注入 PLE：

$$
\begin{aligned}
g_{t,\ell}
&=\operatorname{GELU}(h_{t,\ell}G_\ell),\\
\Delta h_{t,\ell}
&=\operatorname{RMSNorm}
\left((g_{t,\ell}\odot p_{t,\ell})U_\ell\right),\\
h'_{t,\ell}
&=h_{t,\ell}+\Delta h_{t,\ell}.
\end{aligned}
$$

$G_\ell$ 的形状为 $[D,P]$，$U_\ell$ 为 $[P,D]$，$\odot$ 是对应元素相乘。查表内容相同，也不意味着每层注入量相同，因为门控依赖当前状态。随后还有实现中的 block scale。

因此可以缓存的是查表部分；投影、归一化、门控和上投影仍有计算。普通词嵌入还和输出词表投影共享权重，它的输出用途也不能概括成“只查一行”。本章所用实现没有沿用3n的整套 AltUp/LAuReL 连接；沿用 PLE 不代表其它模块一并保留。[固定 Embedder 与 Block](https://github.com/google-deepmind/gemma/blob/0513283af5afffa27390b6ede2facc35d0f16e08/gemma/gm/nn/gemma4/_modules.py)

## 3. 一张图片，两条不同的路

先看有视觉编码器的 E2/E4、26B、31B。图片被分成16×16的小块，经过视觉 Transformer，才把相邻3×3个**表示**池化。报告附录举的例子是：72个小块先编码，得到8个合并表示，再交给语言主干。

12B Unified 的流程不同。它把相邻3×3个原始小块里的像素，按空间顺序重新排列为一个48×48的RGB块：

$$
48\times48\times3=6912.
$$

这6912个数仍是原始像素经过预处理后的值。没有先算出9个视觉语义向量再求平均。

一个2×2灰度小例子就能说明差别：

$$
A=\begin{bmatrix}0&2\\0&2\end{bmatrix},
\qquad
B=\begin{bmatrix}2&0\\2&0\end{bmatrix}.
$$

两张图的均值都为1。但按行展平分别是 $(0,2,0,2)$ 和 $(2,0,2,0)$；一个关注左列的投影可以分辨它们。平均池化已经丢掉这种排列信息，拼接还保留着它。这个例子比较的是两种运算；训练好的视觉编码器会先提取信息，不能用这个原始像素反例推断它一定更差。

固定 Unified 参考实现中的完整输入链为：

```text
6912维原始块
  → LayerNorm
  → 有偏置Linear(6912→3840)
  → LayerNorm
  → 加上x轴与y轴位置向量
  → LayerNorm
  → 无缩放RMSNorm
  → 无偏置Linear(3840→3840)
  → 放入文字序列中的图像位置
```

位置向量告诉模型“这是左上块还是右下块”。这里的 soft token 是3840维连续向量，不是从文本词表里挑出的一个字符 ID。实现可以先用特殊 ID 标记待填位置，再把对应 Embedding 替换成这条通路算出的向量。[原始块重排](https://github.com/huggingface/transformers/blob/c587bc884db2c2e31fc2b8102314656b17aa07b1/src/transformers/models/gemma4_unified/image_processing_gemma4_unified.py)、[投影与替换](https://github.com/huggingface/transformers/blob/c587bc884db2c2e31fc2b8102314656b17aa07b1/src/transformers/models/gemma4_unified/modeling_gemma4_unified.py)

报告用约35M描述输入投影；参考代码中，第一段大矩阵是26542080参数，加二维位置、偏置与归一化后为35176704。再计入末尾3840×3840矩阵，整段视觉输入模块是49922304。**“35M”与“49.9M”可以对应不同模块边界**；我们能核实代码的边界，不能代作者补充报告没写的计数定义。

减少独立视觉编码器之后，视觉表征需要在主干训练中学出来。投影层短了，并不表示几行线性代数已足以理解照片。Lab只验证这条输入链的计算。

## 4. 一小段声音，需要几个位置

16 kHz 音频每秒有16000个采样点。40 ms 是0.04秒：

$$
16000\times0.04=640.
$$

12B Unified 把每640个原始采样值组成一帧，做无缩放 RMSNorm，再投到3840维。矩阵参数量为 $640\times3840=2457600$。它没有先求 Mel 频谱，也没有独立 Conformer；E2/E4 则保留 Mel 和305M音频编码器。[报告第2—3页](https://arxiv.org/pdf/2607.02770v2#page=2)

假设录音有641个采样点。第一帧用完640个，第二帧还有1个有效值，应当保留，并在帧内补639个零。这个**部分帧仍是有效帧**。如果批次里的另一条录音只需1帧，为了拼成矩形而添加的第2个整帧才是无效帧。

对应的计数为：

$$
N_{\mathrm{audio}}
=\left\lceil\frac{n_{\mathrm{samples}}}{640}\right\rceil.
$$

30秒、16kHz正好是750帧。这是音频 soft token 数；实际提示还包含文字和模态边界标记。给模型8000Hz数据却仍按640点一帧，会把每帧时间改成80ms，所以采样率属于输入协议。固定处理函数里的计数不会替调用者自动重采样。[音频提取器](https://github.com/huggingface/transformers/blob/c587bc884db2c2e31fc2b8102314656b17aa07b1/src/transformers/models/gemma4_unified/feature_extraction_gemma4_unified.py)

报告说音频不需要额外位置编码，指的是这条音频输入通路；向量进入 decoder 以后，仍处于主干的序列位置中。

## 5. “K=V”为什么还能存两组不同的数

现在关注生成阶段。一次注意力通常有：

$$
k_t=x_tW_K,\qquad v_t=x_tW_V.
$$

Gemma 4 的12B、26B、31B在**全局层**共用这次原始投影；E2/E4明确不采用这项设计。设共同投影为 $r_t$，先定义无缩放 RMS 向量：

$$
u_t=\frac{r_t}
{\sqrt{\frac1d\sum_{j=1}^{d}r_{t,j}^2+\epsilon}}.
$$

固定 JAX 代码里，V就是 $u_t$；K还要乘可学习 scale $\gamma$，并按位置做部分旋转：

$$
v_t=u_t,\qquad
k_t=R_t^{(p)}(\gamma\odot u_t).
$$

$d$ 是每个 KV 头的宽度，$\epsilon=10^{-6}$，$R_t^{(p)}$ 只旋转比例 $p$ 的坐标。即便原始投影相同，scale 与旋转之后的 K、V 通常不同。把最后的 K 直接替换成 V，会改变注意力分数。[Attention 与 RMSNorm](https://github.com/google-deepmind/gemma/blob/0513283af5afffa27390b6ede2facc35d0f16e08/gemma/gm/nn/gemma4/_modules.py)

### 5.1 部分旋转到底转哪几维

这份实现把一个16维头分成两半，按 $(0,8),(1,9),\ldots,(7,15)$ 配对。$p=1/4$ 时只旋转前两对，也就是坐标0、1、8、9。

对于第 $j$ 对，角度为：

$$
\theta_{t,j}=t\,b^{-2j/d},
\qquad b=10^6.
$$

频率公式的分母仍是完整的 $d=16$，不是旋转坐标数4。每对的变换为：

$$
\begin{aligned}
a'&=a\cos\theta-c\sin\theta,\\
c'&=a\sin\theta+c\cos\theta.
\end{aligned}
$$

这里 $a,c$ 是这对输入分量，$a',c'$ 是输出。也可直接把它看作二维旋转矩阵，Lab用这份矩阵独立核验程序。[固定位置实现](https://github.com/google-deepmind/gemma/blob/0513283af5afffa27390b6ede2facc35d0f16e08/gemma/gm/math/_positional_embeddings.py)

### 5.2 37.5% 从哪里来

未旋转的K坐标可以由 $\gamma_jv_{t,j}$ 重建。于是可以保存：

- 完整的 $d$ 维V；
- K中已经旋转的 $pd$ 维。

这样保留了旋转结果，无需在读历史key时重新旋转。保存量从 $2d$ 变成 $(1+p)d$。当 $p=1/4$：

$$
1-\frac{(1+1/4)d}{2d}
=37.5\%.
$$

这是**这份全局KV表示**的节省率。局部层、权重、媒体输入和临时计算都没有包含在分母里。

数学上能这样存，也不代表代码已经这样分配。固定 JAX 的 `init_cache` 逐层分配完整 K 和 V，并给局部层同样的 `cache_length`。E2/E4跨层共享又是另一项优化：后20/35层、后18/42层分别复用较早局部/全局层的KV。共享来源、窗口长度和物理分配，必须逐项核对。

Lab的小例子原来用1280 bytes保存K+V，紧凑表示用800 bytes；但为了计算而重建完整K后，光这两份返回张量就同时占1440 bytes，还未计其它中间量。实际推理要把压缩表示与使用它的算子一起设计，才有机会降低峰值。

## 6. 26B-A4B：选8个专家，还要算共享部分

每个路由专家都是门控FFN。设主干宽度 $D=2816$，单专家中间宽度 $H=704$，两条上投影加一条下投影约有 $3DH$ 个矩阵参数。

每层有128个路由专家，每token选择8个；另有一个中间宽度2112的共享FFN，即单专家宽度的3倍。只看这些FFN矩阵：

$$
\begin{aligned}
N_{\mathrm{all}}&=3DH(128+3),\\
N_{\mathrm{selected}}&=3DH(8+3).
\end{aligned}
$$

两者比值为 $11/131\approx8.40\%$，而非 $8/128=6.25\%$。整模型还有Attention、词表投影、路由和归一化，因此也不能把8.40%当整模型 FLOPs 比例。

路由先给128个专家打分，softmax后取top-k，再在选中的8个内归一化。若选中的原概率为0.2和0.1，最终混合权重就是2/3和1/3；被丢掉的概率不留在分母里。实际源码还包含router自身的RMS、宽度缩放、可学习scale和每专家输出scale。

计算效率则取决于派发实现：参考 `MoE` 路径会广播计算各专家再掩码；`MoERagged` 把token按专家排序，只做对应分组计算，再放回原序列。模型卡的active参数描述，不能代替对某个后端实际执行工作的检查。[固定MoE源码](https://github.com/google-deepmind/gemma/blob/0513283af5afffa27390b6ede2facc35d0f16e08/gemma/gm/nn/gemma4/_moe.py)

## 7. 训练和评测告诉了我们多少

报告说明预训练涉及网页、代码、图像，E2/E4/12B还包括音频，数据截止2025年1月；带编码器型号在预训练时冻结媒体编码器。12B从头训练统一输入路线。公开资料没有给出足够的token总量、混合比例、优化超参数和完整后训练配方，无法据此重建等规模训练。

后训练增加了thinking，模型可以先生成推理轨迹再回答；数据过滤还包括个人信息、重复、错误自我识别等，并加入支持引用、保留不确定性和拒答的数据。报告只说方法与Gemma3相近；不能自行补成某一种RL算法。

QAT让训练考虑量化误差。报告的移动端方案涉及混合int2/int4权重与int8激活，另有Q4_0方案。MTP则用一个小drafter读主模型激活和KV，依次提出候选，再由主模型验证。小drafter不需要重复主模型的prefill，仍要付候选生成与验证成本。两者节省的对象不同。[报告第3—5页](https://arxiv.org/pdf/2607.02770v2#page=3)

效果也要逐任务看。例如12B在1120视觉token时，InfographicVQA为88.4；280token时为58.7。细字读取很依赖输入预算。E2的MATH-Vision却是低预算53.0、高预算52.4，不能推出所有任务随分辨率单调上升。表中的thinking、分辨率、音频语言集合和长上下文长度，都是结果的一部分。

## 8. 练习

### 1. “E2B只要保存2.3B参数”错在哪里？

<details><summary>展开解答</summary>

2.3B是effective口径。固定PLE表本身已有2348810240个参数，此外还有主Embedding、主干和媒体模块。查表只取少量行，改变的是一次访问的工作量，不会让其余权重消失。若采用卸载或分层加载，还需说明权重放在哪里、何时搬运；不能直接用effective数乘每参数字节数得到完整常驻量。

</details>

### 2. 为什么“3×3合并”不足以说明图像算法？

<details><summary>展开解答</summary>

需要知道合并发生在什么表示上、用什么运算。带ViT路线先编码16×16小块，再池化9个表示；12B把9个原始小块按空间顺序重排成48×48×3。前者输出宽度通常维持表示宽度，后者输入坐标数扩大9倍。相同均值、不同左右排列的两份图像能检验两者不是同一操作。

</details>

### 3. 641点和17点音频组成一个批次，mask是什么？

<details><summary>展开解答</summary>

两条分别需要2帧和1帧，批次形状为 $[2,2,640]$。mask为 `[[true,true],[true,false]]`。641点的第2帧包含1个有效采样，帧内补零不使它失效；17点的第2帧完全由批次对齐添加。输入采样率须为16kHz。

</details>

### 4. 只有一半KV内存来自采用压缩的全局层，总KV节省多少？

<details><summary>展开解答</summary>

设压缩前总KV为 $M$，全局部分为 $M/2$，该部分减少37.5%，其余不变。因此总节省 $0.5\times37.5\%=18.75\%$。这是常驻KV表示，仍不含权重和重建临时张量；不应继续推广成总运行内存降18.75%。

</details>

### 5. 共享FFN宽度是单专家3倍，为什么不是“128选8即算6.25%”？

<details><summary>展开解答</summary>

只看FFN矩阵，总量按131个单专家等价宽度计算，每token算11个等价宽度，比例11/131约8.40%。共享部分每token都走。Attention、router等还会进一步改变整模型比例，实际速度还受派发、带宽和批次影响。

</details>

### 6. 想验证原始图像输入比ViT更省且不降质量，应补什么实验？

<details><summary>展开解答</summary>

先固定主干规模、训练数据与预算、视觉token数量、图像预处理和任务集合，再分别训练两条输入路线。报告质量、参数/激活内存、同硬件同后端的prefill与decode时延，并说明是否计入图像预处理。Gemma4不同尺寸之间同时改变了很多条件，现有分数不能单独隔离“去掉ViT”的因果效果。

</details>
