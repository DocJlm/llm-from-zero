---
id: model-gemma-3n
title: Gemma 3n：小设备上的大参数表，怎样少搬、少算
description: 从E2B为何含有五十多亿参数讲起，拆解MatFormer切片、PLE、AltUp、LAuReL、共享KV和音图接入，并分别核算参数、缓存和运行内存。
kind: model
part: 小模型与端侧架构
order: 114
family: Gemma
versions:
  - Gemma 3n E2B与E4B，PT及IT
sourceChecked: 2026-09-20
prerequisites:
  - id: course-decoder-block
    title: 完整的微型解码器
    link: /zh-cn/course/06-transformer/decoder-block
  - id: model-gemma-history
    title: Gemma 1到3
    link: /zh-cn/models/gemma-history
related:
  - paper-gemma-3n
  - lab-gemma-3n
  - resource-memory-ledger
sources:
  - title: Gemma 3n官方概览与模型卡
    url: https://ai.google.dev/gemma/docs/gemma-3n/model_card
    version: 2026-09-20正文快照
  - title: Gemma 3n发布技术博客
    url: https://developers.googleblog.com/en/introducing-gemma-3n-developer-guide/
    version: 2025-06-26发布介绍
  - title: 固定Transformers实现
    url: https://github.com/huggingface/transformers/blob/c587bc884db2c2e31fc2b8102314656b17aa07b1/src/transformers/models/gemma3n/modeling_gemma3n.py
    version: TextModel、DecoderLayer、AltUp、Laurel、Attention与PLE相关代码
  - title: MatFormer原论文
    url: https://arxiv.org/pdf/2310.07707v2
    version: v2，30页
---

# Gemma 3n：小设备上的大参数表，怎样少搬、少算

给中文学习助手加上拍题和听读功能之后，设备要同时放语言模型、图像编码器、音频编码器，还要记住对话的键和值。假如今天只做文字练习，图像与音频模块还需要全部驻留吗？一个 token 对应的固定表项，需要每层都把整张表搬到加速器吗？设备负载变大时，能否使用模型里已经学好的较小部分？

Gemma 3n 把这些问题放到了架构里。它在 2025 年发布 E2B、E4B 两种主要规格，各有预训练版 PT 和指令版 IT。本章讨论这一代的设计，不把它当作整个 Gemma 家族的最新进展。

## 1. E2B 为什么有五十多亿参数

先把“模型里有多少参数”和“这一步让哪些参数留在加速器上”分开。

截至本章锁定的公开模型元数据，E2B 权重计数为 **5,439,438,272**，E4B 为 **7,849,978,192**。如果每个权重只占两字节，光权重数据就约为 **10.13 GiB、14.62 GiB**。这里用字节数除以 $2^{30}$，没有计入激活、缓存、量化额外信息或运行时缓冲区。[E2B公开元数据](https://huggingface.co/api/models/google/gemma-3n-E2B-it/revision/5e092ebca197cdcd8d8b195040accf22693501bc)、[E4B公开元数据](https://huggingface.co/api/models/google/gemma-3n-E4B-it/revision/c1221e9c62e34a43ab7ffacd1be0ea71f126ef10)

名字里的 E 是 *effective*。官方给 E2B 约 1.91B、E4B 约 3.98B 的核心参数口径，依赖把大表移到别处、按需要加载模态模块等安排。被卸载到 CPU 内存或其他存储的权重依然存在；“少占加速器内存”并不等于“整台设备只存这些参数”。[官方概览](https://ai.google.dev/gemma/docs/gemma-3n)

其中一张很大的表叫 **每层嵌入，PLE**。文本部分另有普通 token embedding。按公开结构的 PLE 词表 $V=262144$、每层宽度 $P=256$ 计算：

$$
N_{\mathrm{PLE}}=VLP.
$$

这里 $L$ 是层数。E2B 的 $L=30$，因此单独的 PLE 表有 2,013,265,920 个参数；普通词表的 $262400\times2048=537,395,200$ 个参数另算。两张表合计约 2.55B。官方示意图中约 2.55B 的嵌入部分，不能再当成单独 PLE 表然后额外重复加上普通表。

后面会看到，PLE大表按 token 查条目，整张表很大，单次取用的条目却很少。普通embedding在入口也用于查表，但共享为输出词表投影时，还要参与计算词表logits，不能把它的全部工作都算成一次lookup。节省来自合适的存放和搬运方式，同时也会付出访存和传输代价。

在 [Gemma 4 E2B 的逐层嵌入账本](./gemma-4#_2-e2b-为什么要存二十多亿个-ple-参数)中，词表规模和每层宽度仍是这两个数，层数从 30 增到 35。多出的五层让表增加 $5\times262144\times256=335544320$ 个参数。

## 2. 同一份权重，怎样取出较小的模型

已经学过的门控 FFN 把一个 $D$ 维向量投影到较宽的中间空间，再投影回来。用列向量写：

$$
\begin{aligned}
u&=\operatorname{GELU}(W_gx)\odot W_ux,\\
y&=W_du.
\end{aligned}
$$

$W_g,W_u$ 的形状是 $[M,D]$，$W_d$ 是 $[D,M]$。$M$ 是中间神经元数，$\odot$ 表示对应位置相乘。想只保留前 $m$ 个神经元，就取 gate/up 的前 $m$ 行、down 的前 $m$ 列：

$$
u_m=\operatorname{GELU}(W_g[:m]x)
\odot W_u[:m]x,
$$

$$
y_m=W_d[:,:m]u_m.
$$

输入输出仍是 $D$ 维，因此相邻层能接起来。这只是“可以计算”的条件；未经相关训练，任意裁掉一半神经元可能让效果大幅下降。

**MatFormer 的关键是让较小前缀在训练中也承担任务。** 原论文 v2 每步抽取一个预设宽度，使用这个宽度训练，各宽度共享前缀。Gemma 3n 的发布资料说明 E4B 内的 E2B 一起优化，但没有公开足以重建整个训练的抽样概率和全部优化配置。原论文训练算法能帮助理解机制，不能自动补齐发布模型未知的配方。[MatFormer 第4—5页](https://arxiv.org/pdf/2310.07707v2)

Gemma 3n 的两个端点具体是：

| 项目 | E4B | E2B |
|---|---:|---:|
| 主干宽度 $D$ | 2048 | 2048 |
| 层数 | 35 | 30 |
| FFN 中间宽度 | 16384 | 8192 |
| 查询头／KV头 | 8／2 | 8／2 |
| 每头宽度 | 256 | 256 |
| 文本上下文上限 | 32768 | 32768 |

打开[官方切片配置](https://huggingface.co/datasets/google/gemma3n-slicing-configs/blob/cf93a642430e7e6891ca38537b5c8d8dd9ba5a7e/configs.csv)，先看 `Main model` 行的层数 35，再找到 `Config for official E2B Model` 行。它的 `Layers Skipped` 列列出 **20、21、22、23、24**（从 0 开始编号）。去掉这五层，35 − 5 = 30，恰好对上这一行的 `# Layers`。如果从末尾删五层，层数也能对上，保留下来的权重却不同。

例如，原来的第 25 层现在排在第 19 层之后，新编号是 20。PLE 的层轴和对应投影也要按同一份保留列表重排。只缩 FFN 还得不到官方 E2B 配置。

Mix-n-Match 允许不同层选择不同宽度，寻找预算内效果较好的组合。公开的配置表给出 PT 模型的 MMLU 结果；它不保证任意组合都好，也不证明一套正在运行的服务可以无代价地切换规模。发布博客当时把动态弹性执行列为后续方向。

## 3. PLE：每层多一份 token 信息，表可以放在别处

普通 embedding 在模型入口提供向量。PLE 则为每个 token、每一层再准备一个较小向量。

设 token 编号为 $t$，PLE 表为 $E[t,\ell,:]\in\mathbb R^P$。只看这项，同一个 token 在同一层总能查到相同结果；这使提前准备或在 CPU 上查表成为可能。

实际实现还把**模型入口的 embedding** $e_t\in\mathbb R^D$ 投影到每层的 $P$ 维空间。记第 $\ell$ 层对应投影为 $A_\ell$：

$$
q_{t,\ell}=\operatorname{RMSNorm}
(A_\ell e_t/\sqrt D),
$$

$$
p_{t,\ell}
=\frac{\sqrt P\,E[t,\ell,:]+q_{t,\ell}}{\sqrt2}.
$$

这一步的 $e_t$ 是入口向量，并不是已经读过上下文的该层 hidden state。多模态入口可能来自编码器接入，不能一概当作纯文本查表。

真正执行某一层时，已经带有上下文信息的向量 $h$ 会生成门控：

$$
a=\operatorname{GELU}(G_\ell(s_\ell\odot h)),
$$

$$
\Delta h=\operatorname{RMSNorm}
\bigl(O_\ell(a\odot p_{t,\ell})\bigr).
$$

$G_\ell$ 将 $D$ 维变成 $P$ 维，$O_\ell$ 变回 $D$ 维，$s_\ell$ 是实现中的逐维缩放。RMSNorm 的分母含正数 $\epsilon$，避免零向量除零。

所以，两个位置出现同一个字词，查表项可以一样，当前 $h$ 不同却会使门控不同。不能把全部 PLE 支路输出都当作固定查表结果缓存。在本节后面的 AltUp 结构里，这个增量被加到第1—3路，活动路0保持本次校正后的值。[固定实现的 PLE 与 DecoderLayer](https://github.com/huggingface/transformers/blob/c587bc884db2c2e31fc2b8102314656b17aa07b1/src/transformers/models/gemma3n/modeling_gemma3n.py#L1274)

## 4. AltUp：保留四路表示，只让一路走昂贵计算

如果直接把模型宽度从 $D$ 扩到 $4D$，不少矩阵乘成本接近原来的16倍。AltUp 换了一种安排：保留四路 $D$ 维表示，用便宜的混合操作沟通，主要 Attention 和 FFN 仍只处理一路。

先用两路的小例子理解“预测—计算—校正”。设

$$
x_0=(1,2),\quad x_1=(3,-1).
$$

某个线性预测给出 $\hat x_0=(2.5,1.5)$、$\hat x_1=(2.75,-1.5)$。昂贵计算的真实结果是 $z=(2,4)$。于是预测误差为

$$
\delta=z-\hat x_0=(-0.5,2.5).
$$

给两路不同的校正系数 $g_0=0.5,g_1=2$，输出成为

$$
x'_0=(2.25,2.75),\quad x'_1=(1.75,3.5).
$$

昂贵结果为其他路提供了修正信号。这里的系数不是概率，可以有负数或大于1；活动路也只有在其校正系数为1时才恰好等于 $z$。

Gemma 3n 保留这个思路，同时改变了具体计算：

| 环节 | AltUp 原论文 Algorithm 1 | Gemma 3n 固定实现 |
|---|---|---|
| 混合系数 | 每层可学习标量 | 由当前输入经过 RMSNorm、投影和 tanh 产生 |
| 主干吃什么 | 旧的活动路 | 预测后的活动路 |
| 预测 | 线性混合 | 线性混合再加原路 |
| 活动路 | 默认逐层轮换 | 默认固定为0 |
| 初始多路 | 增宽embedding；Recycled版本复制 | 第0路加另外三份可学习投影，并匹配幅度 |

用 $R(x)$ 表示实现中的 router：

$$
R(x)=\tanh\left(W_r
\frac{\operatorname{RMSNorm}(x)}D\right).
$$

预测系数 $C_{ij}(x_0)$ 来自 $R(x_0)$ 的线性投影，然后

$$
\hat x_i=x_i+\sum_j C_{ij}(x_0)x_j.
$$

主干处理 $\hat x_0$ 得到 $z$。校正系数来自 $R(z)$ 的另一次投影，并加1，再用 $z-\hat x_0$ 校正各路。这样，混合方式也能随位置上的表示改变。最终多路经投影和幅度匹配、平均、归一化后回到一个 $D$ 维表示。

这是四路内部表示，并非四个独立聊天模型，也没有按 token 从四个 FFN 专家里路由选一个。[AltUp 原论文第4—6页](https://arxiv.org/pdf/2301.13310v2)、[Gemma 3n AltUp 实现](https://github.com/huggingface/transformers/blob/c587bc884db2c2e31fc2b8102314656b17aa07b1/src/transformers/models/gemma3n/modeling_gemma3n.py#L989)

## 5. LAuReL：残差也能学一个便宜的变换

熟悉的残差是 $f(x)+x$。如果还想让跳过主干的这条路调整信息，又不想加一个完整 $D\times D$ 矩阵，可以先降维再升维：

$$
u=Ux,\qquad \Delta=Vu,
$$

其中 $U\in\mathbb R^{r\times D}$，$V\in\mathbb R^{D\times r}$，$r\ll D$。两个矩阵共 $2Dr$ 个参数。Gemma 3n 用 $D=2048,r=64$，低秩矩阵合计262144参数，而完整矩阵为4194304参数。

LAuReL 原论文的裸低秩残差是 $x+V(Ux)$。Gemma 3n 的实际支路是

$$
\operatorname{Laurel}(x)
=x+\operatorname{RMSNorm}(V(Ux)).
$$

多了归一化，整个支路不再是一个固定线性矩阵。并且这里输入已经是归一化后的活动预测。实现把这条支路与“原活动预测加归一化 Attention 输出”的支路相加，再除以 $\sqrt2$，之后才做 FFN。把它简写成“在原残差随便加个 LoRA”会丢掉实际位置与顺序。

LoRA 通常用来在冻结基座上微调某个权重；这里是预训练架构中的残差增强。相似的低秩代数并不意味着训练目标相同。[LAuReL 第2—3、9页](https://arxiv.org/pdf/2411.07501v4)

## 6. 共享 KV：同一份记忆，可以接受不同查询

Gemma 3n 按四个局部层、一个全局层重复排列。局部窗口512；全局层可读更长历史。局部／全局 RoPE 基数分别为10000／1000000，使用 QK 归一化；固定实现显式使用 attention scaling=1，不应额外再乘 $1/\sqrt{256}$。

在默认 E4B 中，前20层各自生成 K/V；后15层不再生成新的 K/V。后面的局部层使用第18层的 K/V，全局层使用第19层的 K/V。这里仍按0编号。每一层有自己的 Q，所以读到的输出不同：

$$
o_\ell=\operatorname{softmax}
\bigl(q_\ell K_s^\top+\text{mask}\bigr)V_s.
$$

$s$ 是对应源层。共享 K/V 不等于整个层复制源层输出。

按 batch $B$、KV头数 $H$、每头维度 $d$、每元素字节数 $b$，保留源层的逻辑缓存为

$$
M_{\mathrm{KV}}
=2BHdb\left(16\min(T,512)+4T\right).
$$

前面的2分别计 K 和 V。取 $B=1,H=2,d=256,b=2,T=32768$，得到285212672字节，即 **272 MiB**。这不是模型总内存，也不是一次长提示处理时的峰值。

因为处理整段提示时，较早 query 仍要读对应的较早窗口。若立刻只留下整段最后511或512个位置，早期 query 就失去了所需 K/V。固定实现因此另外保留本次 forward 的完整源层 K/V 给共享层使用。进入逐 token 解码后，局部持久缓存才可以只留尾部；具体实现还可能留 $W-1$ 个旧位置，下一步再加入当前 token。

还有一个实际细节：张量切片是 view 时，虽然可见元素少了，底层整块存储可能还被引用。逻辑公式、持久缓存实现、prefill 临时张量，三笔账需要分别查。[缓存来源代码](https://github.com/huggingface/transformers/blob/c587bc884db2c2e31fc2b8102314656b17aa07b1/src/transformers/models/gemma3n/modeling_gemma3n.py#L1230)

## 7. 图像、音频和对话怎样接进来

Gemma 3n 使用 MobileNet-V5-300M 视觉编码器，支持256、512、768三种输入分辨率，每幅图变成256个软 token。软 token 是连续向量，不是把图片写成256个普通汉字。视觉编码器和接入层也有参数；文本任务可以按部署支持情况跳过加载它们。

音频路径基于 USM 思路：声音先变为时频特征，再经过卷积和 Conformer 等模块压缩时间轴。模型卡给出约每160毫秒一个音频 token，即6.25个／秒；首发实现处理最长30秒片段。实际张量长度还受 padding、mask和前处理影响，不应只用秒数乘6.25推断所有实现的数组形状。它接收声音、输出文本；本章没有把它描述成语音生成模型。[官方发布博客](https://developers.googleblog.com/en/introducing-gemma-3n-developer-guide/)

对于 IT 模型，还要遵循它的对话模板。公开模板把助手角色写成 `model`，把首条 system 内容并入首条 user 轮次，并要求后续 user／assistant 交替。一个形状示意是：

```text
<bos><start_of_turn>user
请用两句话解释这个词。<end_of_turn>
<start_of_turn>model
```

图像或音频占位随后由 processor 扩展成相应输入。把 `<start_of_audio>` 字符串贴进普通文本，不会自动产生音频特征。模板、processor、编码器和模型版本需要匹配。

## 8. 从资料中可以得出什么

官方模型卡写明约11T训练 token、超过140种语言、训练数据截止2024年6月，来源包括网页、代码、数学、图像和声音；硬件列出 TPUv4p/v5p/v5e，软件为 JAX 与 Pathways。这些信息支持规模和数据类型的判断，仍不足以重建全部配比、训练阶段、优化器调度和后训练数据。

评测需要同时看 PT／IT、few-shot 设置、指标和精度。例如模型卡 IT 的 MMLU 0-shot 为60.1／64.9，GPQA Diamond 为24.8／23.7，较大规格并非每个表格单元都更高。MatFormer 切片图的 PT MMLU 不能与 IT 表直接混比。模型卡的结果来自 float32，也不自动代表所有端侧量化格式的结果。[模型卡评测与数据说明](https://ai.google.dev/gemma/docs/gemma-3n/model_card)

选择实验时，可以先完成 [Lab 38](/zh-cn/labs/gemma-3n)：不用权重，检查这些机制的代数与存储。要理解原论文如何支持设计、哪些结果只在特定对照下成立，再读 [官方资料与机制带读](/zh-cn/papers/gemma-3n)。真正部署时，权重精度、卸载方案、输入模态、上下文、batch和后端共同决定内存与速度。

## 练习

### 1. E2B 的全部权重用两字节存储，大约占多少 GiB？

<details><summary>展开解答</summary>

计算 $5439438272\times2/2^{30}\approx10.13$ GiB。这只计算权重元素，不能称推理最低内存。若部分表在 CPU、部分核心在加速器，需要分设备记账；权重没有因卸载而消失。

</details>

### 2. 把门控 FFN 从中间宽度8切到4，要切哪几条轴？

<details><summary>展开解答</summary>

若 gate/up 为 $[8,D]$、down 为 $[D,8]$，取前两者前4行、后者前4列。输入输出仍为D维。剪主干D维会影响Attention、残差和相邻层，已经不是这个前缀切片操作。可执行也不保证质量，需要相应训练和评测。

</details>

### 3. 同一个 token 的 PLE 能否整条支路都缓存？

<details><summary>展开解答</summary>

固定 token／层的查表项可以复用。纯文本入口投影也由入口embedding确定，可视部署进一步安排，但当前层的门控使用上下文hidden，随位置而变，整条增量不能只按token编号缓存。多模态入口向量还可能不等于普通文本表项。

</details>

### 4. AltUp 活动路校正系数为0.5，输出一定等于昂贵计算结果吗？

<details><summary>展开解答</summary>

输出为 $\hat x_0+0.5(z-\hat x_0)$，通常是两者中点；只有 $z=\hat x_0$ 等特殊情况相等。若希望无条件等于z，需要系数1。Gemma的系数来自输入相关投影再加1，不等于固定1。

</details>

### 5. 两层共用 K/V，为什么还可能产生不同输出？

<details><summary>展开解答</summary>

它们的query来自不同层表示和各自投影。$q_1K^\top$ 与 $q_2K^\top$ 不同，softmax后的读取权重也不同。还可能有各自的输出投影。共享的是被读取的键和值，并非读取结果。

</details>

### 6. 一个模型说需要272 MiB KV，能否加上核心权重就作为峰值内存？

<details><summary>展开解答</summary>

272 MiB是在本节给定参数下的逻辑持久缓存预算。峰值还要加prefill临时K/V、Attention与FFN激活、输出logits、模态编码器、运行时缓冲区以及存储布局的实际影响。若改变batch、精度或上下文，也必须重算。

</details>
