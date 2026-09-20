---
id: course-inference-prefill-decode
title: 第一个字出现前，程序在忙什么
description: 从提示和后续单token输入的形状出发，算清缓存前后的主要计算、权重与KV访问，区分首token等待、相邻token间隔和可见文本块。
kind: course
part: 第十三编 · 推理与端侧部署
order: 1302
prerequisites:
  - id: course-shared-key-values
    title: 查询头不必各存一份历史：MHA、MQA与GQA
    link: /zh-cn/course/09-modern-architectures/shared-key-values
  - id: course-rotary-long-context
    title: 旋转位置与长上下文：公式能延伸到哪里
    link: /zh-cn/course/09-modern-architectures/rotary-and-long-context
  - id: course-compute-and-bandwidth
    title: 算得少，为什么不一定更快
    link: /zh-cn/course/12-training-systems/compute-and-bandwidth
related:
  - course-training-profiling
  - course-causal-attention
  - course-flash-attention
goals:
  - 对照完整逻辑前缀、实际forward输入宽度和已有KV的位置数
  - 从矩阵形状推导prefill与decode的主要前向FLOPs
  - 说明缓存避免了哪些历史重算，为什么没有免除权重和KV访问
  - 在相同精度与存储边界下解释batch、长度和硬件怎样影响瓶颈
  - 用明确观测点计算TTFT与ITL，区别token时刻和可见文本块
  - 只读旧实验与做纸面记录，避免把机制结果当成速度测试
sources:
  - title: Orca — A Distributed Serving System for Transformer-Based Generative Models
    url: https://www.usenix.org/system/files/osdi22-yu.pdf
    version: OSDI22官方稿；印刷522–523页的initiation/increment与KV历史，第525–526页不同阶段的输入形状
  - title: Efficient Memory Management for Large Language Model Serving with PagedAttention
    url: https://arxiv.org/pdf/2309.06180v1
    version: arXiv v1；第3–4页自回归生成与KV需求，第10页端到端归一化指标
  - title: Transformers 4.57.6生成输入准备与单路循环
    url: https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/utils.py
    version: 753d611；采用449–481缓存切片、546–608输入准备、2510–2514 logits_to_keep及2781–2805循环片段
  - title: Transformers 4.57.6文本输出器
    url: https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/streamers.py
    version: 同一commit；TextStreamer/TextIteratorStreamer的已核27–230行范围
---

# 第一个字出现前，程序在忙什么

你把一段笔记发给学习助手，屏幕安静了片刻，才开始出现回答。随后文字一段段冒出来。

这段等待里，可能有人在你前面排队，程序可能正在整理输入，也可能正在处理整段提示。回答开始以后，模型又会反复走过同一组层。第一次和后面每一次，输入的形状却不一样。

先不拿“每秒几个字”判断快慢。我们把一次请求拆开，回答三个具体问题：**这一轮实际送进模型多少个位置？模型还要读取哪些旧数据？我们到底从哪个时刻开始计时？**

本章固定为普通decoder-only、自回归、每条请求一条生成分支，模型权重和位置规则全程不变。没有草稿模型、beam、前缀跨请求命中，也不包含训练反向。先按无padding、同长请求讲清形状，再讨论这些条件怎样影响成本。这里的纸面数字和时间都不是硬件实测。

## 1．提示已经给定，回答还没有给定

假设模板和分词完成后，输入正好有四枚token，记为

```text
[x0, x1, x2, x3]
```

它们只是位置标签，不表示四个汉字，也不对应某个实际词表的ID。模型收到的整数数组在单请求下是`[1,4]`：1条序列，4个位置。Embedding后每个位置变成一个$d$维向量，形状为`[1,4,d]`。

这四枚token都已经知道。在同一层中，可以一起算它们的Q/K/V投影和FFN；因果mask负责保证位置0看不到1、2、3，而不是靠把四个位置分别调用四次模型来实现因果。各层之间仍有先后依赖，不能把“位置可并行”理解成整个网络没有依赖。

这样的提示处理通常叫**预填充**，英文**prefill**：读入已知输入，建立历史状态，为下一token提供分布。Orca早期论文称首轮为initiation，描述的正是一次处理提示全部位置的过程。[Orca，印刷522–523页](https://www.usenix.org/system/files/osdi22-yu.pdf)

处理完位置3，模型的最后位置表示经过词表投影，给出“接下来选哪枚token”的分数。生成器据此选出$y_1$。注意，此时不能同时确定$y_2$：下一步的条件包含刚选出的$y_1$，而它还没有被模型处理。

**解码**，英文**decode**，在这里指随后反复处理新输入、选择下一token的阶段。普通单路自回归每轮选一枚新token；生成之后才知道下一轮要输入什么。这就是后续步骤之间的依赖。

## 2．看起来有七枚token，缓存可能只处理到六枚

为了不每次重算开头那段笔记，我们留下各层已经算出的K/V。后面读一个新token时，计算它的新Q/K/V，再让新查询读取历史K/V。

令提示长度$P=4$，这次恰好新增$N=3$枚token后停止。$N$包含本次约定所计的新增ID；本表没有提前EOS。生成器的逻辑前缀和实际forward输入如下：

| 用来选出谁 | forward前完整逻辑前缀 | 有缓存时本次输入 | 本次处理后有效KV长度 | 选出后逻辑ID长度 |
| --- | --- | --- | ---: | ---: |
| $y_1$ | $x_0,x_1,x_2,x_3$ | 四枚提示token | 4 | 5 |
| $y_2$ | 提示加$y_1$ | 仅$y_1$ | 5 | 6 |
| $y_3$ | 提示加$y_1,y_2$ | 仅$y_2$ | 6 | 7 |

最后$y_3$已经选出，却尚未作为输入计算自身K/V。如果就在这里结束，不必为了一个不再使用的状态额外运行一次forward。

所以，对这个首次处理提示、之后正常使用缓存的合同，新增$N\ge1$枚token，需要一次prefill和$N-1$次后续decode forward。累计新处理的位置数是

$$
P+N-1.
$$

它不是$P+N$。这里说的是模型输入位置与调用边界，不是一般软件中任何函数名字的调用计数；把prefill拆成多个计算块以后，底层forward调用次数还会改变。

### 为什么外层数组变长，forward却只有一列

生成器可能一直维护完整IDs，用于输出、停止条件或依赖前缀的分数处理。到了模型输入准备阶段，再根据已经处理的位置，只取尚未处理的token。因此看到外层`input_ids`长了，不代表整个数组都又经过了模型各层。

在固定Transformers 4.57.6的通用路径中，缓存相关输入准备会按`cache_position`切出未处理位置；随后单路循环从输出最后位置取得logits。不同模型可以覆盖输入准备方法，不能只凭这个通用函数断言所有模型的缓存布局。[固定输入准备与循环](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/utils.py#L449-L481)

下面只写普通成功路径的伪代码，约定每次模型调用返回新的缓存、下一位置的分数；位置、mask和实际模型接口已经正确匹配：

```text
先处理完整提示，得到缓存和下一token分数
重复进行下一token选择：
    根据分数选择一个ID，加入完整逻辑序列
    若已经满足停止条件：结束，不再为这枚ID补算K/V
    否则：只处理这枚新ID，并带上缓存
          更新缓存及下一token分数
```

这不是可以粘进任意库运行的接口代码。它明确的是先处理、再选择，以及“尚未处理的新ID”怎样进入下一轮。真实模板、位置规则和缓存有效范围应遵守[此前的RoPE与分块缓存合同](/zh-cn/course/09-modern-architectures/rotary-and-long-context)。

## 3．从形状看，旧计算省在哪里

先对$B$条同长请求使用以下记号：

| 符号 | 含义 |
| --- | --- |
| $P$ | 每条提示的有效token数，无padding |
| $d$ | 每个位置进入一个Transformer块时的向量宽度 |
| $H_q,H_{kv}$ | 查询头数、紧凑K/V头数 |
| $d_k,d_v$ | 每头K/Q通道数、V通道数 |
| $T$ | 本次decode新位置加入后，查询可见的总位置数 |

沿用GQA的头映射，每个查询头读取所属K/V头。这里按`[batch, head, time, channel]`表示注意力内部张量：

| 对象 | 一次完整prefill | 一次单token decode |
| --- | --- | --- |
| 本次隐藏输入 | $[B,P,d]$ | $[B,1,d]$ |
| 新Q | $[B,H_q,P,d_k]$ | $[B,H_q,1,d_k]$ |
| 新K | $[B,H_{kv},P,d_k]$ | $[B,H_{kv},1,d_k]$ |
| 新V | $[B,H_{kv},P,d_v]$ | $[B,H_{kv},1,d_v]$ |
| 可读取的K | $[B,H_{kv},P,d_k]$ | $[B,H_{kv},T,d_k]$ |
| 若显式保存分数 | $[B,H_q,P,P]$ | $[B,H_q,1,T]$ |

prefill需要为$P$个位置做投影与FFN；decode只对新来的一个位置做这些计算。旧位置的各层K/V不需要重算，因为因果模型的旧表示不依赖尚未来到的新token。

但新查询仍需要历史：最后一行的长度从$P$变成了$T$，没有变成1。模型不是只看新token、忘掉整段提示；历史被放在缓存中继续参与计算。

分数形状也不代表必须真的分配那样大的数组。[FlashAttention](/zh-cn/course/12-training-systems/flash-attention)可以分块计算而不保存整张分数表。数学上参与的查询—键关系，与实现是否显式存下中间矩阵，是两张不同的账。

### 词表投影不是“所有隐藏位置都能省掉”

普通生成只需要最后位置的下一token分布，不必总为prefill的每个位置都生成完整词表logits。支持相应接口的模型可以只对最后隐藏位置做词表投影；固定Transformers版本在支持`logits_to_keep`且调用者未指定时，会将它设为1。[固定入口2510–2514行](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/utils.py#L2510-L2514)

这省的是词表投影及其输出，不能据此说prefill只计算了最后一个token。此前各层的提示K/V还要建立，最后位置也要根据合法历史产生隐藏表示。有些实现仍返回所有位置logits，有些只返回少数位置；成本表应写实际选择，不能固定假设总有`[B,P,V]`。

## 4．先数线性层，再数注意力位置对

下面只数前向的主要矩阵乘法。一次乘法和一次加法合计2 FLOPs，按通常的乘加规模公式计数；不追逐每个点积首项少一次加法的指令细节。暂不计归一化、非线性、softmax、mask、RoPE、Embedding查表、采样、数据搬运和反向。

先采用**普通两矩阵FFN**，中间宽度$f$：$d\to f\to d$，无bias。不是三投影的SwiGLU，也不是MoE。如果换结构，应替换相应项，不能把模型总参数数直接套进来。

一层四个注意力投影和FFN的矩阵参数数为

$$
\begin{aligned}
W_{\mathrm{layer}}
={}&dH_qd_k+dH_{kv}(d_k+d_v)\\
&+H_qd_vd+2df.
\end{aligned}
$$

前两项对应Q及K/V，第三项对应头输出到$d$维的投影，最后一项是FFN。若$L$层形状相同，令

$$
W_{\mathrm{lin}}=L W_{\mathrm{layer}}.
$$

这里的$W_{\mathrm{lin}}$是**实际参与这些矩阵计算的参数个数**，不是一个权重矩阵，更不是包含Embedding、归一化等所有对象的模型总参数。处理$R$个输入行，每行经过这些层，主要线性计算为

$$
F_{\mathrm{lin}}=2R W_{\mathrm{lin}}.
$$

完整prefill中$R=BP$；同长batch的一次decode中$R=B$。因此

$$
F_{\mathrm{lin,prefill}}=2BPW_{\mathrm{lin}},
$$

$$
F_{\mathrm{lin,decode}}=2BW_{\mathrm{lin}}.
$$

对相同batch，后者少了提示长度$P$这个因子。它仍然要经过全部模型层和相应矩阵，不能读成“后面不需要模型权重”。

### 注意力core按合法位置对计数

一对查询和键的点积按$2d_k$ FLOPs计，再按这对关系把V贡献到输出，按$2d_v$计。一个查询头每个位置对共计

$$
2(d_k+d_v)
$$

FLOPs。prefill若只计算合法因果下三角，一条请求的位置对数是

$$
1+2+\cdots+P=\frac{P(P+1)}2.
$$

于是理想因果core为

$$
F_{\mathrm{core,prefill}}
=2BLH_q(d_k+d_v)\frac{P(P+1)}2.
$$

若实现计算完整方形分数，再mask未来位置，应改用$P^2$，不能把已经算过的未来元素从实际算量里删掉。Lab43采用的完整方形参考路径就属于这种情况。

单token decode只有一个新查询，它可见$T$个位置，因而

$$
F_{\mathrm{core,decode}}
=2BLH_q(d_k+d_v)T.
$$

它随历史长度线性增加。式中仍有$H_q$：共享K/V头不意味着查询头数量减少，各查询仍需自己的分数和输出。GQA能减少K/V投影及缓存载荷，但不能把这一项直接除以分组大小。

### 单独加上词表投影

若词表大小为$V$，输出权重形状为$[V,d]$，每次只为最后位置产生logits，则一次选择前的词表投影成本为

$$
F_{\mathrm{head}}=2BdV.
$$

若prefill实际计算所有$P$个位置的logits，这一项变为$2BPdV$。这些是计算量；即使Embedding和输出层共享同一份权重存储，执行词表投影仍要计算，不能因“权重绑定”就把FLOPs删掉。

## 5．一份小形状账，把三个公式放在一起

给出一个可以手核的假想decoder结构，所有层相同：

```text
batch B = 2，提示长度 P = 4
层数 L = 2，隐藏宽度 d = 8
查询头 Hq = 2，KV头 Hkv = 1
每头 dk = dv = 4
普通两矩阵FFN中间宽度 f = 16
```

这不是Lab43的配置，也没有为这个形状训练模型。它只服务于计算量推导，乘加计数约定与上一节相同。

每层Q/K/V/O投影参数分别为64、32、32、64，合计192；FFN两矩阵有$2\times8\times16=256$个参数。因此

$$
W_{\mathrm{lin}}=2\times(192+256)=896.
$$

首次处理四枚提示以后，再输入一枚新token，此时$T=5$。对照如下：

| 项目 | 四位置prefill | 单位置decode，$T=5$ |
| --- | ---: | ---: |
| 本次进入各层的总行数 | $2\times4=8$ | 2 |
| 各层主要线性FLOPs | 14336 | 3584 |
| 每请求理想因果位置对 | 10 | 5 |
| 理想因果attention core FLOPs | 1280 | 640 |
| 若prefill计算方形core | 2048 | decode仍为640 |

例如prefill的线性项是$2\times8\times896=14336$。core每个位置对在全部请求、层和查询头中合计

$$
2\times2\times2\times2\times(4+4)=128
$$

FLOPs，分别乘10或5，得到1280或640。两项变化幅度不同，不能用“新输入少了四倍”推断整个模型各部分都少四倍。

若再假设词表$V=32$，输出权重为`[32,8]`，只产生最后位置logits时另加$2\times2\times8\times32=1024$ FLOPs。prefill若输出所有四位置logits，则这一项为4096。表格没有悄悄把词表投影混进896个块内线性参数。

### 如果不使用缓存，重做了哪些位置

仍然需要选出三枚新增token。不使用缓存的简单路径，每轮都将完整前缀送进模型，其输入宽度为4、5、6；使用缓存时为4、1、1。

每条请求累计经过块内投影与FFN的位置数分别是

$$
4+5+6=15,
\qquad 4+1+1=6.
$$

一般地，在没有提前停止的本合同下，不缓存的总位置数为

$$
\sum_{t=1}^{N}(P+t-1)
=NP+\frac{N(N-1)}2;
$$

缓存路径则为$P+N-1$。它直接展示了历史投影与FFN重算被省去的部分。

在这个$B=2$的小形状中，三次选择对应的主要计算为：

| 路径 | 块内线性FLOPs总计 | 理想因果core FLOPs总计 |
| --- | ---: | ---: |
| 每次重送完整前缀 | 53760 | 5888 |
| 首轮提示，此后只送新token | 21504 | 2688 |

线性列分别为$2B\times896\times15$与$2B\times896\times6$。core列分别使用位置对数$10+15+21=46$与$10+5+6=21$，再乘128。这里**两条路径都采用理想只算合法因果关系的口径**，没有把某条路径的方形实算量和另一条的理想量混比。

词表投影若两边每次都只算最后位置，仍各做三次；它不会随省掉旧隐藏位置而一起消失。其它被排除的操作同样要在实际成本表中另计。

这张表支持的是指定结构和计数约定下少做了哪些矩阵工作。它没有测时间，更没有证明节省同样比例的FLOPs就一定获得同样比例的延迟下降。

## 6．缓存省重算，没让历史读取消失

继续上一节的小形状，假设K/V每个数占$s=2$字节。每条请求每个位置的紧凑有效KV载荷为

$$
L H_{kv}(d_k+d_v)s
=2\times1\times8\times2
=32\ \text{字节}.
$$

batch有两条请求，所以每新增一个位置，共产生64字节新的KV有效内容。首次处理四位置后，紧凑有效缓存为256字节；随后两条请求各处理一枚新token，变成320字节。

这些是**有效内容的存储量**，没有计预分配、页表、对齐、临时按查询头展开的副本或其它执行状态。具体如何分配缓存、保持位置语义和复用前缀，需要专门的缓存章节；本章只用这份载荷理解计算成本。

一次decode开始时，已有的四位置KV合计256字节。若这些旧KV都必须跨所选设备DRAM接口、各读恰好一次，那么这部分旧状态的读取量是256字节；另有新KV的64字节需要保存。实际读取可能命中更近的缓存，也可能重复访问。**追加后存着320字节，不等于本轮从DRAM恰好读了320字节。**

对同长请求，紧凑有效存储按

$$
M_{\mathrm{KV}}=BLT H_{kv}(d_k+d_v)s
$$

增长。一次新查询对全部历史做注意力时，$T$越来越长，对应的历史访问也会越来越多。GQA减少需要保留的KV头，但若实现为了计算把它们显式展开，暂存和实际流量又要另外核。[GQA的缓存与暂存区别](/zh-cn/course/09-modern-architectures/shared-key-values)

因此后续每步的成本并不必然恒定。即使块内线性层处理的行数没变，历史更长、参与的请求更多、缓存搬运策略变化，都可能让相邻输出间隔变化。

模型权重也还在工作。新token要重新经过Q/K/V/O、FFN和词表投影，涉及这些矩阵。K/V缓存不会替它保存一份“未来所有新token的答案”，更不会让新输入跳过模型所有层。

## 7．为什么小batch可能忙着搬数据，大batch却未必

一次线性层的权重能被同一batch中的多行输入复用。单条decode只有一行，这一轮读到的权重只服务一个新位置；多条请求一起decode，或一次处理很多已知提示位置，同样一份权重可能服务更多行。

“可能”很重要：能否复用、复用到哪一级存储、kernel是否把计算单元用满，都需要具体实现。我们先做一份限定很强的Roofline纸面预算，不给某款设备预报速度。

设分析的矩阵部分共有$W=30$亿个FP16权重，每权重2字节；一次要处理$R$行输入。假设所有这些权重每轮都要从选定的设备DRAM接口读一遍，并能在本轮各输入行之间理想复用，暂时只记权重流量，不记KV、激活、输出、元数据及其它操作。

这份模型给出

$$
F=2RW,
\qquad Q_{\mathrm{weights}}=2W=6\ \mathrm{GB}.
$$

这里GB用十进制$10^9$字节。$W$只代表选中矩阵的参数总量，属于本算例给定条件，不能声称某个真实“3B模型”的完整权重、加载格式和每步算量都正好如此。

计算强度为

$$
I=\frac{F}{Q_{\mathrm{weights}}}
=R\ \text{FLOP/byte}.
$$

再给这一路FP16乘法、FP32累加的矩阵计算一个假想可用算力上限$\Pi=30$ TFLOP/s，给选定DRAM接口带宽上限$\beta=300$ GB/s。这不是读取任何设备规格或实测带宽。两者对应同一计算路径与同一存储边界，理想时间满足

$$
t\ge\max\!\left(\frac{F}{\Pi},\frac{Q}{\beta}\right).
$$

| 本轮输入行数$R$ | 矩阵FLOPs | 计算下界 | 权重读取下界 | 二者给出的下界 |
| --- | ---: | ---: | ---: | ---: |
| 1 | 6 GFLOPs | 0.2 ms | 20 ms | 20 ms |
| 8 | 48 GFLOPs | 1.6 ms | 20 ms | 20 ms |
| 128 | 768 GFLOPs | 25.6 ms | 20 ms | 25.6 ms |

例如6GB除以300GB/s是0.02秒。把输入行数从1增到8，假设的权重流量不变，却做了8倍矩阵工作，因而摊薄了每行承担的权重读取成本。继续增到128行，单看这份简化账，计算下界反而超过权重读取下界。

一轮decode中$R=B$；一轮无padding的完整prefill中$R=BP$。所以单请求128-token prefill与128请求的一轮decode，都可能让这些线性层处理128行。但两者的注意力关系、缓存、排队与后续依赖完全不同，不能据线性行数相同就认为总成本相同。

### 深入一步：这张表为什么还不够判断实际瓶颈

第一，漏掉的KV读取可能很大。更多decode请求通常带来更多份历史，权重可复用，并不表示各请求的历史也相同；不能把KV流量也当成不随batch增长。

第二，矩阵形状决定实际利用率。给定峰值或假想上限，不意味着很窄的矩阵能达到它。同步、kernel启动、通信和调度也可能影响短步骤。

第三，更多行需要更多激活、输出与缓存容量。为了凑大batch等更久，可能提高总吞吐却让第一位同学等得更久。计算阶段之外还有排队成本。

第四，整模型多层顺序执行，prefill和后续decode也有依赖。把全程FLOPs和字节相加再套一次max，只能得到更松的总下界。已知串行阶段时，更细的下界是

$$
t_{\mathrm{total}}
\ge\sum_j\max\!\left(
\frac{F_j}{\Pi_j},\frac{Q_j}{\beta_j}
\right).
$$

$j$表示按所分析执行合同不能重叠的阶段；允许重叠的阶段不能不加说明地全串起来。在同精度、同接口等条件一致时，相关阶段的资源账才可按相应口径合并。[计算与搬运下界](/zh-cn/course/12-training-systems/compute-and-bandwidth)

因此“小batch decode常受权重或缓存搬运影响”是有条件的工程判断。不是所有decode都一定受带宽限制，也不是所有prefill都一定算力受限；长度、batch、模型结构、布局、硬件与请求调度共同决定结果。

