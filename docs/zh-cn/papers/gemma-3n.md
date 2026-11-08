---
id: paper-gemma-3n
title: Gemma 3n 官方资料与机制带读：一项省资源设计，需要哪些证据
description: 连读官方资料、MatFormer、AltUp和LAuReL原论文，推导共享前缀与低秩残差，核对对照实验、预算、代码改法和公开范围。
kind: paper
part: 小模型的架构与工程证据
originalTitle: "Introducing Gemma 3n: The developer guide"
originalUrl: "https://developers.googleblog.com/en/introducing-gemma-3n-developer-guide/"
order: 118
sourceChecked: 2026-09-20
prerequisites:
  - id: model-gemma-3n
    title: Gemma 3n结构
    link: /zh-cn/models/gemma-3n
  - id: course-torch-autograd
    title: 自动求导
    link: /zh-cn/course/04-neural-networks/autograd
related:
  - lab-gemma-3n
  - model-gemma-history
  - resource-memory-ledger
sources:
  - title: Gemma 3n发布技术博客
    url: https://developers.googleblog.com/en/introducing-gemma-3n-developer-guide/
    version: 2025-06-26
  - title: MatFormer
    url: https://arxiv.org/pdf/2310.07707v2
    version: v2，30页，正文与附录A到G、checklist
  - title: Alternating Updates for Efficient Transformers
    url: https://arxiv.org/pdf/2301.13310v2
    version: v2，19页，正文与补充A到G
  - title: LAuReL
    url: https://arxiv.org/pdf/2411.07501v4
    version: v4，11页；正文与参考文献，无独立附录
  - title: Gemma 3n固定实现
    url: https://github.com/huggingface/transformers/blob/c587bc884db2c2e31fc2b8102314656b17aa07b1/src/transformers/models/gemma3n/modeling_gemma3n.py
    version: 机制采用方式以代码为准
---

# Gemma 3n 官方资料与机制带读：一项省资源设计，需要哪些证据

读到“模型只有二十亿有效参数”时，下一步该找什么？总权重计数、卸载结构、运行配置，都比再找一句宣传语有用。读到“更快87%”时，也要追问比较的是哪两个点，分母是什么，是否测了同等质量的完整系统。

Gemma 3n 的材料适合练这种阅读。这里使用官方概览、模型卡、发布博客、固定代码，以及三篇机制论文。三篇论文分别回答一个更窄的问题：能不能从一份权重取出多种宽度？能不能保留更宽表示而不把主干全部加宽？能不能用便宜的变换增强残差？

## 1. 先把来源各自负责的结论分清

| 材料 | 能直接支持什么 | 还需要什么 |
|---|---|---|
| Gemma 3n模型卡 | 输入输出、数据大类、PT/IT评测条件 | 完整训练配方、逐模块消融 |
| 发布博客与配置 | E2/E4切片、PLE卸载、KV共享、模态路线 | 特定设备的完整复现配置 |
| 三篇机制论文 | 方法动机、公式和各自对照实验 | 发布模型具体采用了哪种变体 |
| 固定实现 | 形状、顺序、哪些张量共享 | 原训练超参、硬件性能和任务质量 |

例如：代码中有 LAuReL，不等于原论文匿名4B模型就是 Gemma 3n；博客说包含 AltUp，也不等于原论文 Algorithm 1 的每个操作原封不动保留。把这些材料拼起来时，要保留它们之间的接缝。

## 2. MatFormer：切片为什么不只是剪掉一半

先读[论文第4—5页](https://arxiv.org/pdf/2310.07707v2)。式1从一个普通 FFN 开始，在中间神经元维度取前缀。为了避免作者矩阵存放方向与常用框架不同，自己统一定义：输入列向量 $x\in\mathbb R^D$，输入矩阵 $A\in\mathbb R^{M\times D}$，输出矩阵 $B\in\mathbb R^{D\times M}$。

$$
f_m(x)=B[:,:m]\,\sigma(A[:m,:]x).
$$

对第 $i$ 个输出分量展开：

$$
[f_m(x)]_i
=\sum_{j=1}^{m}B_{ij}
\sigma\!\left(\sum_{k=1}^{D}A_{jk}x_k\right).
$$

这说明输出是前 $m$ 个中间神经元贡献的和。把完整模型尾部输出列清零，会得到同一代数结果；它通常不等于完整模型原输出。Gemma的门控FFN还多一条逐元素相乘的投影，但切片仍发生在同一神经元轴。

### 2.1 一步到底计算几个子模型

固定 v2 的训练在每步抽一个粒度 $m_i$，概率为 $p_i$。期望目标写成

$$
J(\theta)=\sum_i p_i\,
\mathbb E_{(x,y)}[\ell(f_{m_i}(x;\theta),y)].
$$

$\theta$ 是共享权重，$\ell$ 是训练损失。采样粒度再反向传播，得到这个目标的随机梯度估计。**公式有求和，不代表每一步都必须运行求和中的全部模型。**

还可以问某个神经元多久被训练一次。第 $j$ 个神经元只在 $m_i\ge j$ 时使用，因此参与一步的概率是

$$
\Pr(\text{第 }j\text{ 个神经元参与})
=\sum_{i:m_i\ge j}p_i.
$$

若宽度为 $M/8,M/4,M/2,M$，均匀抽样：最前面的 $M/8$ 每步参与，最后面的 $M/2$ 只在选最大粒度时参与，概率为1/4。这给共享前缀更频繁的训练机会，也带来不同粒度间的优化取舍。

### 2.2 去附录核预算

附录 B 的对照是：四个独立模型各训练 $X$ tokens，整个家族总计 $4X$；MatFormer总计处理 $4X$ tokens，均匀抽样时每种粒度约拿到 $X$。因此“同预算”对应整个模型家族，不能改写成“一份通用模型只花训练一份最大模型的钱”。共享前缀见到的数据多，但它接收的是不同计算路径下的梯度。

附录 Table 6 的概率消融更加直接：

| 小到大的抽样概率 | 最小模型损失 | 最大模型损失 |
|---|---:|---:|
| 0.44/0.31/0.15/0.10 | 2.963 | 2.877 |
| 0.25/0.25/0.25/0.25 | 2.970 | 2.846 |
| 0.17/0.20/0.22/0.41 | 3.010 | 2.829 |

这是原论文850M规模设置的结果。多照顾最大粒度，其损失下降，最小粒度却变差。它支持“要选择任务和预算间的取舍”，而非一种抽样概率使所有规格同时最优。

### 2.3 Mix-n-Match 的证据有多强

论文组合各层已训练的宽度，再用启发式或搜索找合适配置。这里有三个层次：形状上允许组合；组合后的损失可以测；测过的较好配置不等于全空间最优。

附录 Table 7 还比较了“普通 ViT 预训练后才用 MatFormer 微调”和“预训练、微调都用 MatFormer”。小子模型在后一种安排下更好，支持嵌套结构需要训练配合。检索实验也要看数据库 encoder 是否固定：固定大encoder与小queryencoder需要表示对齐；两端都改成同一个小encoder时，是另一种实验条件。

回到 Gemma 3n：公开配置证明哪些FFN宽度和哪些层被保留，发布资料证明其嵌套训练设计。原论文的四粒度概率、80B token实验和TPU配置都不能移植成3n训练事实。

## 3. AltUp：一个预测误差怎样修正多路表示

[AltUp 第4—5页](https://arxiv.org/pdf/2301.13310v2)把 token 表示扩成 $K$ 路，每路 $D$ 维。昂贵主干只算一路，其余路用标量混合更新。经典算法为

$$
\hat x_i=\sum_j p_{ij}x_j,
$$

$$
z=L(x_a),\qquad \delta=z-\hat x_a,
$$

$$
x'_i=\hat x_i+g_i\delta.
$$

$a$ 是活动路，$L$ 是该层昂贵计算，$p_{ij},g_i$ 是可学习标量。这里“预测”是内部向量的估计，不是预测下一个token的词表概率。不同路共享同一个误差向量，但乘不同系数，因而传播方向可以不同。

若 $K=4$，每层这些标量只有 $K^2+K=20$ 个，混合工作约为 $O(DK^2)$。直接将所有主干矩阵加宽到 $KD$，不少成本是 $O(D^2K^2)$。但原算法还增加了 embedding 宽度，起止两端也会多计算；不能只数20个标量就声称整模型只增20个参数。

### 3.1 “87%更快”怎样读

Figure 4 用 T5 系列和 TPUv3八核测延迟，任务包括GLUE、SuperGLUE、SQuAD、TriviaQA。比较是在相同质量位置上，对 dense 模型曲线进行插值或外推。文中相对提速定义为

$$
r=\frac{t_{\mathrm{dense}}-t_{\mathrm{AltUp}}}
{t_{\mathrm{AltUp}}}.
$$

若 $r=0.87$，则 $t_{\mathrm{dense}}=1.87t_{\mathrm{AltUp}}$。换成“相对dense延迟减少多少”，是 $0.87/1.87\approx46.5\%$，不是87%。而且它是该T5等质量对照，不能变成Gemma3n端侧推理实测。

附录 Table 3 给了另一种问题的答案：在相同原始T5规格上增加AltUp，训练速度会下降，例如Base从52.4变为42.3 examples/s/core，但模型质量提高。**更划算**与**加模块后一点不慢**是两种不同结论。

### 3.2 原论文的变体与发布实现

Recycled-AltUp复制同一个入口embedding、最后相加，减少扩大词表带来的参数成本。Sequence-AltUp把类似预测校正用在序列位置上；附录Algorithm2对跳过计算的位置传播附近已计算位置的误差。这些是原论文的扩展，并不都被Gemma3n采用。

Gemma3n的实际实现固定活动路0，用输入相关的系数，昂贵主干处理预测后的活动路；入口通过可学习投影生成额外表示，末端再投影、配幅并平均。其router输出虽经过tanh，后续线性投影后的混合系数仍不是softmax概率。阅读源码时要追踪**输入是什么、哪一步相加、哪个轴是路线**，不能只搜索类名便认定与原论文一致。

## 4. LAuReL：把完整矩阵拆开之后，什么变了

[LAuReL 第2—3页](https://arxiv.org/pdf/2411.07501v4)提出三个方向：RW为残差与主干分配可学习权重；LR增强当前残差的线性变换；PA从若干前面层的激活补充信息。它们可组合，但不同变体有不同参数和激活成本。

本节统一用下投影 $U\in\mathbb R^{r\times D}$、上投影 $V\in\mathbb R^{D\times r}$：

$$
x'=f(x)+x+V(Ux).
$$

这样每个矩阵乘的维度清楚：$D\to r\to D$。原论文式3附近的A/B文字形状与乘法次序有不一致，所以理解时应以维度重新写清楚，不能机械复制字母顺序。

参数数目是 $2Dr$；按两次矩阵向量乘实现，每token大约需要 $2Dr$ 次乘加。先算 $VU$ 形成一个 $D\times D$ 矩阵，再乘 $x$，就浪费了分解带来的计算优势。论文效率表给出的 $O(rD^2)$ 只是松上界，不能拿它替代实际运算路径分析。

### 4.1 一边零初始化与两边全零，有什么不同

设 $y=x+V(Ux)$，损失对 $y$ 的梯度为 $g$。有

$$
\frac{\partial\ell}{\partial V}=g(Ux)^\top,
$$

$$
\frac{\partial\ell}{\partial U}=V^\top g x^\top.
$$

若 $V=0$、$U$ 非零，初始增量为零，$U$ 的初始梯度也为零，但 $V$ 通常能收到非零梯度。更新 $V$ 后，后续步可以再更新 $U$。

若 $U=V=0$，两个梯度都为零。仅靠这条双线性路径，普通梯度下降无法迈出第一步。因此“把低秩分支零初始化”必须交代到底哪个因子置零。原论文使用一侧零、另一侧非零的安排；本单元的 CPU 实验直接验证两种情况。

Gemma3n另外对 $V(Ux)$ 加了RMSNorm，它的梯度还要经过归一化的Jacobian。不能拿上述裸低秩梯度直接宣称完整Gemma块的梯度公式；实验分别检查裸低秩与带归一化的支路。

### 4.2 参数少，为什么可能仍稍慢

原论文有几组不同规模的实验，不能连成一条混合曲线：ImageNet/ResNet五次trial；匿名1B和4B模型各约0.5T训练token；C4约10Btoken的小模型消融；另有修改配置后的40／41层比较。

最后一组特别适合读工程取舍：

| 设置 | 参数 | 每步时间 |
|---|---:|---:|
| 40层baseline | 4.400B | 1.65秒 |
| 41层baseline | 4.560B | 1.68秒 |
| 40层加LAuReL | 4.404B | 1.69秒 |

LAuReL新增参数更少，但这一组每步时间略长。许多小运算的调用、访存和融合方式都会影响延迟，参数量并非秒表。表中的下游改善有其模型和评测条件；它并没有给Gemma3n逐模块训练一个完整消融表。

## 5. 回到 Gemma 3n，沿一层真正的数据流核对

依照[固定 DecoderLayer](https://github.com/huggingface/transformers/blob/c587bc884db2c2e31fc2b8102314656b17aa07b1/src/transformers/models/gemma3n/modeling_gemma3n.py#L1274)，一层的关键连接是：

1. AltUp从四路表示预测四路，取活动路0。
2. 活动预测归一化后，分别进入Attention与LAuReL支路。
3. 归一化Attention输出加原活动预测；再与LAuReL支路相加、除以 $\sqrt2$。
4. 经过归一化、门控FFN、支路归一化与残差相加。
5. 用得到的昂贵结果校正四路；以校正后的活动路生成PLE门控，把PLE增量加到其余三路。

这份顺序解决几个常见误解：PLE不是在每层重做普通词表预测；四路并没有各自执行一份Attention；LAuReL接在具体的归一化位置；共享KV影响K/V来源而非取消后层query。

首10层还对gate投影使用高斯阈值稀疏化：根据当前激活均值、总体标准差和目标分位数设阈值，再做ReLU。0.95是阈值设计的目标稀疏率，并不是按排序精确保留5%元素的top-k。若要比较实际稀疏比例，需要统计真实激活，不能仅看配置数字。

## 6. 把复现拆成可以完成的层次

[Lab 38](/zh-cn/labs/gemma-3n)验证以下事实：前缀FFN与尾列清零等价；未选神经元本步梯度为零；PLE在重复token下仍可因当前hidden不同而输出不同；AltUp确实只调用一次昂贵函数；低秩两乘和显式矩阵结果一致；共享K/V仍允许不同query读出不同内容。

这些代数验证使实现可检查。要进一步验证质量，则要训练控制模型：相同数据、预算和评测，分别去掉PLE、AltUp或LAuReL，检查改变后是否需要重新调学习率或模型宽度。只把已训练模型某块置零会同时改变分布，不能代替“训练时没有这块”的公平对照。

资源复现还应分别报告权重存储、加速器常驻、CPU／设备传输、持久KV、prefill峰值和tokens/s。官方图里的有效参数不能直接相乘得到全系统峰值。公开资料目前没有给出足以完成全部训练和设备性能复现的条件，因此本单元把可检查的计算、作者报告的实验和仍未知的配置分别保留。

## 练习

### 1. 四个宽度均匀抽样，最后四分之一的中间神经元多久参与一次？

<details><summary>展开解答</summary>

宽度为M/8、M/4、M/2、M时，最后四分之一只在选M时参与，概率1/4。最前M/8每次都参与。这里说一次抽样训练步的使用频率，不能等同每部分学到的信息量或最终质量。

</details>

### 2. 期望目标含四项损失，为什么仍可以每步只算一项？

<details><summary>展开解答</summary>

按目标中的概率抽i，单项梯度的期望等于四项加权梯度和，前提是采样规则和损失定义一致。一次算四项平均会有不同梯度方差、batch与优化器步数，虽期望可能相同，训练轨迹与资源花费不相同。

</details>

### 3. “相对AltUp的延迟差是87%”，如何换成相对dense的延迟下降？

<details><summary>展开解答</summary>

令AltUp为1，则dense为1.87，下降比例 $(1.87-1)/1.87\approx46.5\%$。还要保留论文的等质量曲线比较、任务和TPU条件。它不是给任意模型添加AltUp之后都得到的提速。

</details>

### 4. 低秩路径中 $U\ne0,V=0$ 时，哪一个因子先得到非零梯度？

<details><summary>展开解答</summary>

通常V先收到 $g(Ux)^\top$，U梯度含 $V^\top$，所以初始为零。若数据或上游梯度恰好使该乘积为零，V也可能不动；“通常”并非对任意输入的保证。两边全零则该路径两梯度都为零。

</details>

### 5. Gemma式LAuReL为什么不能随意合并成一个固定矩阵？

<details><summary>展开解答</summary>

裸低秩支路 $x+VUx=(I+VU)x$ 可以。Gemma额外的RMSNorm分母依赖输入增量的平方均值，归一化缩放会随x改变，通常破坏可加性，无法用一个固定矩阵对所有输入精确表示。代码实验检查了这个反例。

</details>

### 6. 已训练模型删掉PLE后分数下降，能否证明公平重训后的模型也一定更差？

<details><summary>展开解答</summary>

不能。直接删除改变了训练时形成的计算分布，说明现有权重依赖这条路径。公平比较还需从训练开始构建对照，控制数据和资源预算，并考虑去掉模块后的调参需求。两种实验回答不同问题，结果可以都报告，但应标清条件。

</details>
