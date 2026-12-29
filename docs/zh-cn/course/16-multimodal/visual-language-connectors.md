---
id: course-visual-language-connectors
title: 视觉特征怎样接到语言模型
description: 从让模型回答红圆问题开始，推导视觉投影、冻结后的梯度、Q-Former与重采样器，再逐位置检查多图可见性、门控和训练标签。
kind: course
part: 第十六编 · 从图像和声音到多模态模型
order: 1604
prerequisites:
  - id: course-image-text-alignment
    title: 图片和文字怎样学会匹配
    link: /zh-cn/course/16-multimodal/image-text-alignment
  - id: course-causal-attention
    title: 亲手算一次因果 Attention：Q、K、V 与不能偷看的位置
    link: /zh-cn/course/06-transformer/causal-attention
  - id: course-chain-rule-computation-graphs
    title: 链式法则与计算图：把变化率一步步传回来
    link: /zh-cn/course/03-math-ml/chain-rule-computation-graphs
related:
  - course-image-resolution-and-documents
  - course-visual-sequences
  - course-image-inputs
  - course-data-splits-generalization
goals:
  - 区分视觉向量、词表token与下一词预测
  - 手算线性投影并解释MLP不改变位置数
  - 用链式法则解释冻结参数与切断梯度的差别
  - 比较Q-Former三种信息可见性和OPT、T5接入路径
  - 推导重采样器的latent K/V及两个独立门
  - 逐位置追踪图片直接可见性与文字历史的间接路径
  - 核对标签、一次移位和全局有效目标分母
code: labs/100-visual-language-connectors/README.md
sources:
  - title: Visual Instruction Tuning
    url: https://proceedings.neurips.cc/paper_files/paper/2023/hash/6dcf277ea32ce3288914faf369fe6de0-Abstract-Conference.html
    version: NeurIPS2023正式25页版本；与早期实现、后续1.5分别定位
  - title: Improved Baselines with Visual Instruction Tuning
    url: https://arxiv.org/abs/2310.03744v2
    version: 2024-05-15固定v2，15页；标准LLaVA-1.5与HD分开
  - title: BLIP-2：Bootstrapping Language-Image Pre-training with Frozen Image Encoders and Large Language Models
    url: https://proceedings.mlr.press/v202/li23q.html
    version: ICML2023正式13页版本，含附加材料；不混入InstructBLIP
  - title: Flamingo：a Visual Language Model for Few-Shot Learning
    url: https://proceedings.neurips.cc/paper_files/paper/2022/hash/960a172bc7fbf0177ccccbb411a7d800-Abstract-Conference.html
    version: 主文21页与补充54页去重后54个唯一内容页；原作者实现专有
  - title: LLaVA-1.5历史作者实现
    url: https://github.com/haotian-liu/LLaVA/tree/db93a98096e5d3df5851e63bd06a978f49b038c1
    version: 2023-10-12历史提交的采用文件与train选段，不声称精确对应论文全部实验
  - title: BLIP-2早期LAVIS实现
    url: https://github.com/salesforce/LAVIS/tree/5ee63d688ba4cebff63acee04adaef2dee9af207
    version: 2023-01-31采用范围；后续冻结修订另记，不能直接当当前可运行栈
  - title: 固定LLaVA-1.5-7B HF检查点
    url: https://huggingface.co/llava-hf/llava-1.5-7b-hf/tree/b234b804b114d9e37bb655e11cbbb5f5e971b7a9
    version: 配置、模板、分词器及权重身份固定；配套协议使用Transformers4.57.3
---

<script setup>
import VisualLanguageConnectors from '../../../.vitepress/theme/components/VisualLanguageConnectors.vue'
import ConnectorSlots from '../../../.vitepress/theme/components/ConnectorSlots.vue'
</script>

# 视觉特征怎样接到语言模型

把一张白底红圆放在模型面前，问：“图案是什么颜色、什么形状？”[上一章的双塔](./image-text-alignment)可以从候选句里选出`a red circle`。现在要求模型自己写出`A red circle.`，它必须连续做出多个词表预测。

语言模型原本接收的是一排词向量。图像编码器给出的却是一排视觉向量：它们宽度可能不同，训练中表达的意义也不同。把视觉文件放在聊天消息里，只是应用层提交了图片，尚未解释图片怎样参与下一词计算。

本章沿三种已经发表的设计看这条连接：LLaVA把视觉向量放进语言输入队列；BLIP-2先用一组可学习位置读图，再接入语言模型；Flamingo在语言层之间增加读取视觉信息的模块。它们共享一些工具，却有不同的信息路径和训练条件。

## 1．先认清图片进入的是哪一种位置

### 1.1 图片占位符不是图片内容

文字“红圆”经过分词器会得到若干整数ID，再查embedding表得到向量。图片也可以在消息里有一个`<image>`标记，但这个标记本身不会存下整幅图片的颜色、边缘和空间关系。

看一个概念序列：

```text
应用消息：    [图片文件]  “图案是什么？”
视觉编码器：  像素 → h₀, h₁, …, hₚ₋₁
语言输入：    [视觉向量若干位置] [问题的词向量若干位置]
语言输出：    下一token的词表分数 → 选一个token → 继续预测
```

这张图表示一种接入方式，不是所有视觉语言模型的统一接口。Flamingo的视觉向量放在单独的存储中，供新增交叉注意力读取，并不占据同样一排语言输入位置。

还要区分三个经常都被叫作token的对象：

| 对象 | 例子 | 是否必须是词表中的一个整数 |
|---|---|---|
| 文本token | 一段词片及其ID | 是，进入文本embedding查表 |
| 视觉位置 | 一个patch经过编码后的向量 | 否，可以直接是连续向量 |
| 图片占位标记 | 消息模板中的`<image>` | 由接口决定，可以是词表ID，也可以是稍后替换的特殊哨兵 |

视觉向量进入语言模型，不等于先被翻译成一串中文或英文描述。模型可以直接利用这些连续数值。反过来，界面显示了一个图片标记，也不证明视觉编码器的结果已经正确送进去。还不熟悉patch和视觉序列时，可以先回看[从局部计算到ViT](./visual-sequences)。

### 1.2 先用形状检查连接是否成立

设一张图得到$P$个向量，每个有$D_v$个数，排成$H_v\in\mathbb R^{P\times D_v}$。语言模型每个输入位置要求$D_l$个数。最直接的连接器就是把每一行从$D_v$变到$D_l$。

原始LLaVA使用线性投影。后来的标准LLaVA-1.5采用两层MLP。BLIP-2则先输出固定数量的query位置；Flamingo也用固定数量的latent，但在语言模型里接入的位置不同。不要只问“连接器有几层”，还要问“它输出多少个位置，放在哪里，谁能读到”。

## 2．LLaVA：把视觉向量放进语言队列

### 2.1 投影逐行改变宽度

用行向量约定写一层带偏置的投影：

$$
Z=H_vW+\mathbf 1b^\top,
\quad W\in\mathbb R^{D_v\times D_l},
\quad b\in\mathbb R^{D_l},
\quad Z\in\mathbb R^{P\times D_l}.
$$

$\mathbf 1b^\top$表示把同一条偏置加到每一行，不是给每个patch准备独立的bias。参数数是$D_vD_l+D_l$，与这次输入有多少个patch无关；计算量仍随$P$增加。

先取两行手工输入：

$$
H_v=\begin{bmatrix}1&0\\0&1\end{bmatrix},\quad
W=\begin{bmatrix}2&-1\\1&3\end{bmatrix},\quad
b=\begin{bmatrix}0.5\\-0.5\end{bmatrix}.
$$

第一行结果为$[1,0]W+[0.5,-0.5]=[2.5,-1.5]$；第二行是$[1.5,2.5]$。这里仍是两个位置。把$W$换成2×3矩阵，会得到两行、每行三个数，不会变成三个位置。

<VisualLanguageConnectors mode="projection" />

这些数是为了手算而指定的，不是红圆经过CLIP的特征。宽度相同只保证矩阵运算接得上；让投影后的表示帮助语言模型回答问题，还要靠训练。

### 2.2 两层MLP增加了什么

标准LLaVA-1.5的采用实现为：

$$
Z=\operatorname{GELU}(H_vW_1+\mathbf1b_1^\top)W_2+\mathbf1b_2^\top.
$$

每一行先做一次线性变换，经非线性GELU，再做一次线性变换。固定7B转换检查点中$D_v=1024,D_l=4096$，两层都是带bias的Linear，参数数为：

$$
1024\times4096+4096+4096\times4096+4096=20\,979\,712.
$$

336×336输入按14×14 patch切分，得到24×24=576个patch。采用的CLIP输出取倒数第二层并去掉CLS，所以投影形状是`[576,1024] → [576,4096]`。MLP没有把576个位置压成32或64，也没有自己增加跨patch注意力。不同patch之间的信息交流已经可以发生在视觉编码器中，进入语言模型以后还会按语言侧规则继续交流。

论文的1.5改进同时包含数据、格式提示、MLP、分辨率等变化。不能把最终总分相对原始系统的全部提升记在MLP名下。标准336版与1.5-HD也要分开：HD切成多个图块、重组和去padding等操作不是这里的576位置合同。[LLaVA-1.5原文](https://arxiv.org/abs/2310.03744v2)给出了逐步消融和HD条件。

### 2.3 连续向量怎样占据序列位置

为了看清位置，假设图片只产生两个视觉向量$v_0,v_1$，问题只有两个文本位置$A,B$：

```text
输入embedding： [v₀] [v₁] [e(A)] [e(B)]
位置编号：         0    1      2      3
预测：                            从位置3的logit预测第一个答案token
```

真实图片可能是576个位置，机制相同：图像增加语言序列长度，后续问题与回答可以在因果注意力中读取这些早先位置。视觉位置自身不一定被要求预测某个词表token，但它们仍会影响有监督的后续输出。

两个历史接口不要混用。早期作者实现把图片标记编码为−200哨兵，在查文本embedding前取出它、插入视觉向量；配套HF转换版使用32000号词表占位，processor先展开为576个位置，再在模型内替换相应embedding。给后一种接口直接传−200，并不会自动复现前一种路径。

原始LLaVA两阶段教学上可以理解为：先训练连接部分以适应冻结的两座底座，再用视觉指令数据训练连接部分和语言模型、保持视觉塔冻结。但具体实现还可能学习图片起止标记的embedding。早期代码有新增边界行及旧行恢复逻辑；本章固定1.5脚本关闭这类标记，不能把一张“仅训练投影”表无条件套给所有历史版本。

## 3．语言模型冻结了，梯度怎么还能传回来

### 3.1 不更新参数，不等于不计算导数

设连接器只有一个参数$w$，下游模型只有一个参数$a$：

$$
z=wx,\qquad y=az,\qquad L=\tfrac12(y-t)^2.
$$

令$x=3,w=2,a=5,t=7$，得到$z=6,y=30,L=264.5$。现在冻结$a$，只训练$w$。链式法则仍然给出：

$$
\frac{\partial L}{\partial w}
=\frac{\partial L}{\partial y}\frac{\partial y}{\partial z}\frac{\partial z}{\partial w}
=(30-7)\times5\times3=345.
$$

中间的5就是冻结下游对输入的导数。我们不改变$a$的数值，但必须知道“$z$变一点会让$y$变多少”，才能更新前面的$w$。

纸面上也能算出$\partial L/\partial a=138$。这不表示自动微分程序一定会为冻结的$a$保存`.grad=138`。数学导数存在、框架是否保存梯度、optimizer是否更新参数，是三个不同的问题。

| 操作 | 影响 |
|---|---|
| 对下游参数设`requires_grad=False` | 不为这些参数累积梯度；若输入需要梯度，仍可沿下游运算传回 |
| 从optimizer中排除参数 | optimizer不更新它；框架仍可能计算并存储它的梯度 |
| 调用`eval()` | 改变dropout等模块的行为，不自动冻结参数 |
| 在整个下游前向使用`no_grad()` | 不记录该段计算图，可能使上游连接器失去梯度 |
| 对连接器输出调用`detach()` | 从这里切断原图；后续输出不再连接到连接器参数 |

### 3.2 视觉塔和语言塔的冻结位置不同

视觉塔在连接器前面。如果像素和视觉参数都不求梯度，可以不保留这部分图，拿输出作为连接器的输入。语言模型在连接器后面，若要训练连接器，就必须保留损失对这些视觉输入向量的梯度。

```python
# 示意训练结构，不是完整模型加载脚本
vision.requires_grad_(False)
language.requires_grad_(False)
connector.requires_grad_(True)
with torch.no_grad():
    visual_features = vision(pixels)
visual_prefix = connector(visual_features)
loss = language_loss(visual_prefix, text_inputs, labels)  # 这里保留自动微分
loss.backward()
```

如果把最后两行的前向也包进`no_grad()`，程序可能直接报“张量没有grad_fn”，或者某个连接器梯度为None。应该保存这种失败，而不是手工补一个0宣称反向传播成功。Lab100的标量算例和随机小型HF模型分别检查了这条边界。

冻结还能省掉哪些状态？被冻结参数不需要参数梯度和optimizer矩，但权重仍要存储；语言模型为了计算输入梯度还可能保留激活。因此“只训练约2100万连接器参数”不等于“训练显存只需存2100万参数”。

## 4．BLIP-2：先用一组可学习位置读图

### 4.1 Query不是用户写下的问题

如果图片产生很多视觉位置，能不能先让少数位置提取需要的信息？BLIP-2使用一组可学习query。它们是模型参数中的向量，不是32句自然语言问题。

原始BLIP-2使用32个、每个768维的query。query通过交叉注意力读取冻结图像编码器的输出，通过自注意力互相交流。Q-Former的相关子模块共享自注意力权重，主要从BERT-base初始化，新增交叉注意力随机初始化；它不是两个完全独立的Transformer拼在一起。

若图像特征为$H_v\in\mathbb R^{P\times D_v}$，query为$Q\in\mathbb R^{K\times D_q}$，一次交叉注意力可抽象写为：

$$
\operatorname{softmax}\left(\frac{(QW_Q)(H_vW_K)^\top}{\sqrt d}\right)(H_vW_V).
$$

分数矩阵是$K\times P$，输出有$K$行。原论文$K=32$，经过Q-Former再投影到语言模型需要的宽度。固定输出32行并不使输入编码成本变成常数：视觉塔仍要处理$P$个位置，query读图也要计算这些交叉关系。压缩可能丢细节，是否足够要在相应任务上检验。

### 4.2 同一个Q-Former，三种训练任务看见的东西不同

阶段一先学习图文相关表示，视觉编码器冻结。三个目标对信息流提出不同要求：

| 目标 | query与文字的关系 | 为什么这样设 |
|---|---|---|
| ITC，图文对比 | 两组互不可见，各自内部可交流 | 保持两边可独立表示，比较匹配程度 |
| ITG，以图生成文字 | query不读文字；文字读query及此前/当前位置文字 | 生成当前位置之后的文字时，不能偷看未来答案 |
| ITM，图文匹配判别 | query与文字可以双向交流 | 对一个已给定图文对进行联合判断 |

在ITC中，原论文用多个query与文本表示的相似度中最大者作为图文相似度；ITM则在query输出上做匹配判别并汇总。这些目标不只是换一个名称。ITG需要保留图像信息来帮助生成，ITM需要细粒度地检查一对图文，ITC又要避免两边互相抄答案。

下面的原创例用2个query与3个文字位置。行是接收信息的位置，列是被读取的位置。为了只看mask的作用，把允许位置的注意力权重设成均匀分布；这不是完整Q-Former训练。

<VisualLanguageConnectors mode="query" />

先选ITG，再切换“只改最后文字”的配对例：query和前面的文字输出不变，因为它们没有读取最后文字的边。切到ITM，同样修改可以影响前面的位置。真实网络存在一条路径不保证任何权重下都产生明显数值变化，所以干预实验还需要固定非退化的参数和输入。

文字能读取query，不等于文字都直接对视觉特征做了交叉注意力。本结构中视觉读取发生在query侧。实际实现还可以先算query、缓存KV，再处理文字；逻辑可见性比“是否画成一张大矩阵”更根本。

### 4.3 接OPT和接T5，不是一种标签摆法

阶段二把query输出投影到冻结语言模型的宽度，并通过语言损失训练Q-Former和投影。原始BLIP-2的这条路径由图像产生query，不应因为后来InstructBLIP采用了问题条件，就倒写成“BLIP-2每次先把用户问题送进Q-Former”。

| 后端 | 图像query的输出放在哪里 | 生成目标 |
|---|---|---|
| decoder-only，如OPT | 在文本embedding前作为视觉前缀 | 在同一因果序列中预测后续文字 |
| encoder-decoder，如T5 | 与输入文字一起送encoder | decoder读取encoder结果，另外预测目标序列 |

T5的encoder可双向读有效输入；decoder自己的文字历史仍是因果的，还可以交叉读取encoder。不能拿一张下三角mask同时概括encoder和decoder。提示文字是否监督、EOS怎样添加、由谁shift-right，也要按这条路径单独定义。

这套方法节省的是需要训练的部分，而不是把所有大模型计算消掉。原论文Q-Former约188M参数，不能把它说成整个系统只有188M。公开实现也存在早期冻结修订；研究历史代码时应区分“论文设计要求冻结”与“某个提交确实设置了冻结”。

## 5．Flamingo：在语言层之间继续读取视觉

### 5.1 重采样输出固定数量的视觉位置

Flamingo先用视觉编码器处理图像或视频帧，再由Perceiver Resampler生成固定数量的视觉latent。原论文每个视觉输入输出64个latent。这里的latent也是可学习向量，不是64个词。

一个容易漏掉的细节是：Resampler的K/V不仅来自视觉特征，还包含latent本身。以一次简化注意力为例：

$$
Q=L W_Q,\qquad K=[F;L]W_K,\qquad V=[F;L]W_V,
$$

其中$F$有$P$行，$L$有$K$行，分数形状为$K\times(P+K)$。这里用同一个字母$K$表示位置数量时要与键矩阵区分；读代码可以把数量叫`num_latents`。

令视觉行$F=[[1,0],[0,1]]$、一个latent为$[0,0]$，投影均为单位矩阵。所有分数为0，所以三个K/V位置各占1/3，注意力输出为$[1/3,1/3]$。若误把latent从K/V里删去，就变成$[1/2,1/2]$。这不是数值误差，而是算了另一个模块。

<VisualLanguageConnectors mode="resampler" />

这个小例只保留单头注意力与query残差，省掉完整模型的归一化、前馈层和位置/时间编码。真实模型不是把所有特征永远平均。切到非均匀算例，可以看到同样的输入位置数下，不同logit产生不同权重。

### 5.2 两个门控制两条新增分支

Flamingo并不把这些latent全部塞进原语言模型的输入token队列。它在若干冻结语言层之间加入可训练的gated cross-attention block。按论文伪代码的结构抽象写为：

$$
u=x+\tanh(\alpha_c)\,C(x,V),\qquad
h=u+\tanh(\alpha_f)\,F(u),\qquad
y=\operatorname{LMBlock}(h).
$$

$C$是新增视觉交叉注意力，$F$是新增前馈分支，$\alpha_c$和$\alpha_f$是两个独立的门。不能只写一个门替代两者。原语言层冻结，新分支与Resampler训练。

门初始化为0时，新增分支的输出暂不改变$x$，这样能从原语言模型的行为起步。但“乘0”不等于门永远学不动。取一个分支的标量例：

$$
y=x+\tanh(\alpha)\theta v,\quad L=\tfrac12(y-t)^2.
$$

由链式法则：

$$
\frac{\partial L}{\partial\theta}=(y-t)\tanh(\alpha)v,
\qquad
\frac{\partial L}{\partial\alpha}=(y-t)\theta v\left(1-\tanh^2(\alpha)\right).
$$

当$x=2,\theta=3,v=4,t=5,\alpha=0$时，$y=2,L=4.5$。分支参数梯度为0，门梯度却为−36。学习率0.01、无动量和weight decay的SGD更新后，$\alpha$变为0.36，$\theta$仍为3。

<VisualLanguageConnectors mode="gates" />

若误差恰好为0，或分支输出恰好为0，门的梯度也可以是0。因此正确说法是“零门不必阻止门自身学习”，不是“门一定在第一步打开”。Adam的旧动量或weight decay还可能使当前梯度为0的参数变化，分析第一步时要固定optimizer条件。

### 5.3 只直接看最近一张图，为什么还可能知道前图

考虑六个文字位置。在位置2之前出现图A，在位置4之前出现图B。最近前图的直接读取关系是：

```text
文字位置           0  1  2  3  4  5
视觉cross-attn    无 无 A  A  B  B
文字self-attn     每个位置仍可读当前及更早文字
```

位置4的视觉分支只直接读B，但早先文字状态2、3可能已带有A的信息。它通过因果文字注意力读历史，仍可能间接取得A的信息。这两条路径不能用“只看最近一张”一句话抹平。

<VisualLanguageConnectors mode="media" />

小例把A设为2、B设为7，直接注入值为$[0,0,2,2,7,7]$；再用均匀因果平均演示文字历史。位置4的结果是$(0+0+2+2+7)/5=2.2$。只把A改成4，位置4的直接视觉值仍为7，但历史平均变成3。这证明一条允许的间接路径可以传值，不证明真实模型一定保存了前图的全部细节。

原始Flamingo训练还会在一个网页内整体选择“关联前图”或“关联后图”的分支，推理采用前图。选择未来的图片并不等于允许读取未来文字。本Lab把无图行的视觉输出明确设为0，避免全屏蔽行softmax出现NaN；这是我们的数值合同，不拿它补猜未公开作者实现的所有边界。

## 6．从视觉输入到训练损失，逐位置核一遍

### 6.1 忽略一个label，不是屏蔽这个输入

先用四个符号位置$[A,B,C,D]$，A/B是条件，C/D是答案。假设词表ID分别为0、1、2、3，labels写为：

```text
输入位置：       0     1     2     3
输入：           A     B     C     D
labels：       -100  -100    2     3
用于目标的logit：      1→C   2→D
```

位置1的logit预测位置2的C；位置2的logit预测位置3的D。这是一次移位。不能先在准备数据时shift一次，再让模型内部shift第二次。

在前面加两个视觉位置，再加一个右侧padding：

```text
输入：      v₀   v₁   A    B    C    D   pad
labels：   -100 -100 -100 -100  2    3  -100
有效输入：   1    1    1    1    1    1    0
目标：                         logit3→C，logit4→D
```

有效目标仍为2。视觉位置的label被忽略，但它们是有效输入；后面答案可以读取它们。padding既不应作为可读取的有效键，也不应产生目标。**attention mask管信息能否读取，label mask管哪些预测进入loss**，两者不是同一张表。

<VisualLanguageConnectors mode="labels" />

算例D01/D02使用相同两行目标logit。预测C的一行为$[0,1,2,-1]$，正确ID2的概率约0.643914，损失约0.440190；预测D的一行为$[2,0,-2,1]$，正确ID3概率约0.241783，损失约1.419717。两项目标均值约0.929953。增加视觉前缀和padding后，目标行移了位置，但这两行数值未改，所以该算例loss不变。

这不意味着真实模型加图后loss也必须不变。这里只固定logit来隔离索引问题。词表交叉熵是对每个目标位置的词表分布计算，不能对视觉向量本身做“红色token交叉熵”。

### 6.2 T5另有一条decoder输入队列

在encoder-decoder路线中，encoder可以接收`[视觉,问题]`；decoder的目标为`[C,D]`。若decoder起始ID是0，准备给decoder的输入为`[start,C]`，第0个输出位置预测C，第1个预测D。

配套S01含一个忽略尾位：labels为`[2,3,-100]`，shift-right得到decoder输入`[0,2,3]`。模型负责shift-right时，不应在外面再次右移。encoder的padding、decoder的因果mask和目标忽略仍各自明确。本Lab把忽略尾位的查询输出也屏蔽以便观察；不能据此声称所有T5实现使用完全相同的query屏蔽矩阵。

### 6.3 字符边界不一定是token边界

实际模板里的`ASSISTANT:`和答案之间有空格。BPE token可能同时覆盖这个空格与答案第一个字母。如果只查“token起点必须等于答案起点”，可能把整段答案漏掉。

另一个方向也会出错：模板加在答案后面的空格，可能与下一轮`USER`的一部分合成token。把整个模板generation区间都监督，可能选入角色字母。本章固定处理器的实际检查发现了两种问题：内置助手mask在采用样本上全0；第一版自有规则在多轮中混入了`US`。修订规则只覆盖答案内容与明确的EOS，并拒绝选中含外侧非空白字符的token。

还要先映射图片展开：原来一个`<image>`变成576个占位后，后面答案的字符坐标已经移动。只在原提示文字上标区间，再直接用展开后token的offset，会混用两种坐标。最可靠的排查输出是：原提示、展开提示、全部token ID、字符范围、最终选中的文本，而不是只有一个平均loss。

### 6.4 不同长度的答案，不能简单平均各卡loss

某次更新中第一组只有1个目标、损失和2，第二组有3个目标、损失和12。完整目标的均值是：

$$
L=\frac{2+12}{1+3}=3.5.
$$

两个本地均值分别为2和4，再平均会得到3，它把两个目标数不同的组当成等权。Lab100的W01保存了这个对照。微批累积也有同样的问题：先汇总整个更新窗的有效目标数，再用统一分母。

如果标准DDP最终平均$R$个rank的梯度，每个rank反传的缩放损失应为$R S_r/N_{\text{total}}$，其中$S_r$为本rank损失和。多微批时每个微批仍用同一更新窗的$N_{\text{total}}$，不要再多除一次累积次数。这是在固定默认归约行为下的推导；换自定义通信hook、join策略或框架自动loss缩放时，要重新核合同。

## 7．把三条路径放到同一张检查表里

| 路线 | 视觉信息的出口 | 怎样进入语言计算 | 哪些边界最容易错 |
|---|---|---|---|
| 原始LLaVA/标准1.5 | 保留patch数的线性/MLP投影 | 占据语言输入序列位置 | 占位符展开、上下文长度、视觉label忽略、冻结阶段 |
| BLIP-2 + OPT | 固定32个query再投影 | decoder输入前缀 | learned query不是用户问题，前缀不作目标，LM需传输入梯度 |
| BLIP-2 + T5 | query再投影 | encoder图文输入，decoder另生成 | encoder/decoder mask分开，shift-right只做一次 |
| Flamingo | 固定64个视觉latent | 新增语言层间cross-attention | latent也进Resampler K/V、两个门、直接前图与历史路径 |

这些系统使用的数据、语言底座、视觉底座和训练目标并不相同。不能只比较“32、64、576哪个少”来断定哪个模型更好。输出长度影响下游成本，视觉信息是否足够则要看任务；读小字、数多个对象、比较多张图可能有不同要求。

连接器也不负责凭空修复前处理。[图片输入一章](./image-inputs)里，左侧图案在中心裁剪中被裁掉以后，增加MLP层数不能恢复那部分原像素。先看送进去的图，再看表示如何连接，最后看模型回答，能避免把三种问题混为一谈。

## 8．从手算到实际模型，怎样安排实验

### 8.1 CPU先把机制核清楚

Lab100有9条原创路线、66个冻结输入，含38个有效输入和28个预期拒绝；NumPy结果与独立Decimal参考比较。自动微分入口另外检查冻结、门、query参与Q/K/V、两种标签路径与梯度。

在`labs/100-visual-language-connectors`中运行：

```powershell
python run.py --output results/my-run
python check_autograd.py --output results/my-autograd
```

新结果目录拒绝覆盖已有记录。只有NumPy/PyTorch的小数组实验就能完成这些检查，不需要先下载7B权重。另一个随机小型HF模型检查实际库的投影、embedding替换、loss、checkpoint和KV缓存；随机模型吐出的符号ID没有识别能力含义。

### 8.2 真实模型先固定输入，再观察回答

要检查你的程序有没有把同一张图接到两个不同的位置，可以先从双图交换顺序的样本做起。把红圆和蓝方分别输入，记下各自的 576 个位置，再把两张图按相反顺序放进同一条消息。应当随图交换的是整组位置；每张图的位置数和特征宽度应当保持。实验包的 `real-model-inputs/dataset.json` 给出了这两条消息和原图次序，可从 `START.txt` 开始操作。[视觉连接器与分辨率实验包](/labs/vision-language/vision-language.zip)

配套[完整协议](https://github.com/DocJlm/llm-from-zero/blob/main/labs/100-visual-language-connectors/REAL_MODEL_PROTOCOL.md)固定LLaVA-1.5-7B检查点、分词器、模板、图像processor与软件版本。使用12幅原创几何图、24问答和4诊断，分别比较原生中心裁剪与先填方形。图片身份、实际输入ID、答案label和异常都保存。

这次用固定的预训练视觉塔和投影层实际走了一遍。每张图在 336 × 336 的画布上产生 24 × 24 个图块。取视觉塔倒数第二层时还有一个汇总位置，共 577 行，每行 1024 个数。拿掉汇总位置，把每一行依次送过两层线性变换，中间用 GELU，得到 576 行、每行 4096 个数。改变的是每行的宽度，图块的次序仍可逐行追踪。

双图消息里，第一段图像位置从 5 到 580，第二段从 583 到 1158（从零数）。怎样知道第一段果真来自红圆？把双图第一份投影与红圆单独运行的投影逐元素相减，绝对差的平均值约为 0.0000012；与蓝方相比约为 0.196。交换两张图，第一份就更接近蓝方。再比较六张横图的中心裁剪和先补方两条路线，三处抽样位置的投影都发生了变化；六张已经是正方形的图则逐值相同。这里实际测到的是图像特征与消息位置的对应关系，文字解码仍是后续一步。[固定检查点](https://huggingface.co/llava-hf/llava-1.5-7b-hf/tree/b234b804b114d9e37bb655e11cbbb5f5e971b7a9)

先把下面的位置移到 580，再按 581、582 和 583。580 是第一张图的最后一块，接下来两个位置是文字侧的 ID 29871 和 13，583 才是第二张图的第一块。两幅图的占位 ID 都是 32000，仅查这个数字分不清是哪幅图。

<ConnectorSlots />

把顺序改成蓝方在前，留在位置 583。现在紧跟分隔符的是红圆，和红圆单图比较的差值变小了。原始记录按消息里的图片顺序放两列，切换顺序时两列也跟着换。这里把对照列始终排成红圆、蓝方，方便直接比较。差值来自整段投影，不能用它判断某一个图块画了什么。

先teacher forcing核一次shift的CE，再做自由生成。前者已给定正确答案作为历史的一部分，不能拿它当“模型自己答对”。生成保留原始token、文本、EOS或长度上限、失败样本和完整分母；双图正反序单列诊断，不能由处理器接受双图推断模型经过多图训练。

适配设计只训练projector，20个optimizer step、三个种子，按来源组固定train/validation/test。全部图案出自同一绘图程序，留出颜色形状组合也不代表现实照片泛化。验证集选择checkpoint，测试集在选择后使用；原始模型、继续适配原projector、重置projector后适配分成三个对照，失败同样保留。

### 8.3 资源不足时，先知道省掉了什么

固定检查点按配置推导约70.63亿参数，FP16/BF16权重约13.157GiB；FP32约26.313GiB。它们只是权重存储算术，未包括激活、KV、optimizer、加载峰值与运行库。标准FP16 KV在B1、4096位置下约2GiB，576个视觉位置也进入这段缓存。

| 资源条件 | 可安排的实验 | 结果应怎样表述 |
|---|---|---|
| 普通CPU | 冻结算例、tokenizer/processor、小型随机模块 | 机制和输入合同，不报预训练质量 |
| 足够RAM的CPU或单GPU | 固定7B逐例前向/生成 | 该检查点在固定素材上的原始行为 |
| 单GPU适配 | projector训练，改变精度/微批/checkpoint时另设组 | 梯度、更新、loss、验证选择和实际峰值 |
| 多GPU复制 | 分片推理或DDP，同一全局batch对照 | 不重不漏、全局目标分母、真实通信和吞吐 |
| 多GPU切分 | FSDP分权重/梯度/状态，保存恢复 | 切分覆盖、峰值聚合、恢复后下一步一致性 |

复制模型不会降低每卡的权重占用；切分也不能简单用总量除以卡数当显存保证，因为当前层可能临时聚合。完整协议给出计时边界、原始耗时、OOM状态、全局梯度对照和恢复检查。先选一个能回答当前问题的层级，再准确陈述该层级的证据。

## 9．练习：把位置、导数与分母写出来

### 练习1：非方阵投影

给定$H=[[1,2],[-1,3]]$、$W=[[1,0,2],[0,-1,1]]$、$b=[0,0.5,-0.5]$。计算$HW+b$、输出形状及参数数；再判断它是否增加了视觉位置。

<details><summary>查看解答</summary>

第一行$[1,2]W=[1,-2,4]$，加bias为$[1,-1.5,3.5]$。第二行为$[-1,-2.5,0.5]$。输入2×2，输出2×3，参数$2×3+3=9$，视觉位置仍为2。对应P02。若把W误转置，这次维度就不能相乘，非方阵能暴露方阵例藏住的错误。

</details>

### 练习2：冻结与断图

在$x=3,w=2,a=5,t=7$的标量链中，冻结a，只训练w，求w的梯度。若在z之后detach，或者只把下游设为eval，结果分别怎样？

<details><summary>查看解答</summary>

$dL/dw=345$。冻结a保留$dy/dz=5$；a的`.grad`可以为None。detach使损失不再连接w，不能要求它仍出现345。仅eval不改变这条标量运算的求导关系，也不自动冻结a。对应C01及自动微分的四模式对照。

</details>

### 练习3：看见未来了吗

两query、三文字，排列为$[q_0,q_1,t_0,t_1,t_2]$。ITG中写出$t_0$能读哪些列；ITM中又能读哪些？修改$t_2$后，ITG的$q_0$或$t_0$是否存在读取这次修改的边？

<details><summary>查看解答</summary>

ITG的$t_0$行是$[1,1,1,0,0]$，可读两个query和自己；ITM为$[1,1,1,1,1]$。ITG的query不读文字，$t_0$不读未来$t_2$，所以在本层没有这两条边；在保持同样因果/隔离规则的层间也不会突然泄漏。不要只改一个layer的mask，却让另一个旁路预先混入未来文字。对应Q03/Q04与Q05/Q06。

</details>

### 练习4：latent也在分母里

视觉行仍为$[1,0],[0,1]$，现在用两个全零query。单位投影、视觉与latent共同作K/V，每个query的输出是多少？输出固定两行，是否说明成本不随图片位置数变化？

<details><summary>查看解答</summary>

K/V有4行，所有logit为0，权重均1/4，注意力输出和加零残差后的结果都是$[1/4,1/4]$，共两行。分数矩阵是2×4。若增加视觉位置P，输出仍两行，分数矩阵宽度随P增大，视觉编码成本也会变。对应R03/R04。

</details>

### 练习5：两个零门

采用标量双门$u=x+\tanh(\alpha_c)\theta_cv$、$h=u+\tanh(\alpha_f)\theta_fu$、$y=h$，设$x=2,v=4,\theta_c=3,\theta_f=2,t=5$，两个门均0。求两个门和两个分支参数的梯度，给出学习率0.01的无动量SGD更新。

<details><summary>查看解答</summary>

$u=h=y=2$，误差−3。两个分支参数梯度都为0；$dL/d\alpha_c=(-3)×3×4=-36$，$dL/d\alpha_f=(-3)×2×2=-12$。门更新为0.36、0.12，分支参数仍为3、2。两个门不能共用一个梯度，后续非零时还要考虑FFW对u的链式影响。对应G03。

</details>

### 练习6：完整位置审计

输入$[v_0,v_1,A,B,C,D,pad]$中C/D为答案。写出labels和预测它们的logit位置。另一批两rank的有效目标数为1和3、损失和为2和12，正确均值及DDP每rank缩放损失各是多少？

<details><summary>查看解答</summary>

labels为$[-100,-100,-100,-100,2,3,-100]$，logit3预测C，logit4预测D，目标数2；视觉有效、pad无效，不能把两者都当不可见。另一批全局均值$14/4=3.5$。R=2时各rank反传$2×2/4=1$、$2×12/4=6$，平均为3.5；本地均值2、4直接平均得到3，错误地给两rank等权。对应D02/W01。

</details>

遇到“模型看不见图”时，可以从这条排查顺序开始：先看实际裁剪后的像素，再数视觉位置和embedding替换，再查信息可见性，最后读答案标签、梯度和原始生成。每一层都留可核对的输入与输出，才能知道问题发生在哪一步。

要继续追踪图像进入连接器之前保留了多少细节，以及多张图怎样对应消息位置，可以接着读[小字、表格与多图为什么更难](./image-resolution-and-documents)。
