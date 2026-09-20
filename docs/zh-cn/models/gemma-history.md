---
id: model-gemma-history
title: Gemma 1 到 3：小模型怎样学得更好、看得更远
description: 从学习助手的三个实际需求进入Gemma历史，连接模型结构、教师概率、长上下文和图像接入，核对版本、参数口径与资源条件。
kind: model
part: 开放权重模型的历史演进
order: 113
family: Gemma
versions:
  - Gemma 1 PT与1.0/1.1 IT
  - Gemma 2
  - Gemma 3（2025年报告范围）
sourceChecked: 2026-09-20
prerequisites:
  - id: course-decoder-block
    title: 完整的微型解码器
    link: /zh-cn/course/06-transformer/decoder-block
  - id: course-language-model-evaluation
    title: 语言模型损失与困惑度
    link: /zh-cn/course/05-text-language/perplexity
related:
  - paper-gemma-1
  - paper-gemma-2
  - paper-gemma-3
  - lab-gemma-history
  - resource-memory-ledger
sources:
  - title: Gemma第一代报告
    url: https://arxiv.org/pdf/2403.08295v4
    version: v4；正文含1.1 IT，附录含1.0 IT
  - title: Gemma 2报告
    url: https://arxiv.org/pdf/2408.00118v3
    version: v3
  - title: Gemma 3报告
    url: https://arxiv.org/pdf/2503.19786v1
    version: v1
  - title: 官方历史PyTorch配置与实现
    url: https://github.com/google/gemma_pytorch/tree/014acb7ac4563a5f77c76d7ff98f31b568c16508/gemma
    version: 固定提交014acb7；配置、语言模块、视觉模块与预处理
---

# Gemma 1 到 3：小模型怎样学得更好、看得更远

假设我们要把中文学习助手放到一台资源有限的设备上。最初，它只需要读一段文字，解释其中的概念。后来，我们希望它回答得更可靠，但又不想把模型一直换大。再后来，输入变成一本长讲义，里面还有截图和表格。

这三个要求分别牵涉模型大小、训练信号、上下文和图像表示。Gemma 从第一代到第三代的变化，提供了一条很具体的学习线：先做可独立使用的语言模型，再用教师模型改善小模型训练，最后调整注意力与视觉接口，把输入范围扩出去。

本篇讨论三份固定历史报告，范围止于2025年报告中的 Gemma 3。后来的型号需要另看各自资料；“Gemma”这个名字也不意味着 Gemini 的内部训练配方已经公开。

## 1. 先看清你拿到的是哪一种权重

PT 是预训练模型。它主要学习“前文之后通常出现什么”，适合继续训练、研究语言建模和构建自己的后训练流程。IT 是经过指令训练的模型，在 PT 的基础上学习回答问题、遵守对话格式和人类偏好。二者可能拥有相同网络形状，却有不同参数和使用方式。型号里的B通常表示十亿参数量级；训练数量的1T表示一万亿token。型号名与精确参数总数还可能不同。

Gemma 第一代还有一个容易忽略的版本区别：固定报告 v4 的主体已经更新为 **1.1 IT**，附录保留 **1.0 IT**。如果把正文和附录里的最好成绩拼起来，就创造了一个不存在的检查点。读报告时，模型名后面至少要带上代际、尺寸、PT/IT和具体版本。[第一代报告，第5、17页](https://arxiv.org/pdf/2403.08295v4)

| 历史阶段 | 发布尺寸与输入 | 值得追问的变化 |
|---|---|---|
| Gemma 1 | 2B、7B；文本；8192上下文 | 一个解码器怎样适配不同部署尺寸？PT怎样变成IT？ |
| Gemma 2 | 2B、9B、27B；文本；8192上下文 | 教师概率能否让有限大小的学生学得更有效？ |
| Gemma 3 | 1B、4B、12B、27B；1B纯文本，其余接图像 | 怎样扩展上下文，又控制注意力与图像输入的成本？ |

Gemma 3 的1B上下文是32K，其余三个尺寸是128K；不能把摘要里的128K套到每个型号。上述是报告规格，实际运行还要核对选用代码的配置与后端。[Gemma 3报告，第1—3页](https://arxiv.org/pdf/2503.19786v1)

## 2. 第一代：把熟悉的解码器落实到真实形状

在[微型解码器](/zh-cn/course/06-transformer/decoder-block)里，我们把词向量、注意力、FFN和残差接成了一条计算链。Gemma 第一代仍沿这条链工作，变化集中在每个模块的具体选择：RoPE提供位置，RMSNorm控制特征尺度，GeGLU负责逐位置的非线性变换，输入词表与输出词表共用嵌入矩阵。

先看两个真实形状。$d$是残差向量宽度，$H_q$与$H_{kv}$是查询头数和键值头数，$D$是每头宽度。

| 第一代 | $d$ | 层数 | $H_q$ | $H_{kv}$ | $D$ | 每路FFN宽度 $m$ |
|---|---:|---:|---:|---:|---:|---:|
| 2B | 2048 | 18 | 8 | 1 | 256 | 16384 |
| 7B | 3072 | 28 | 16 | 16 | 256 | 24576 |

2B的八个查询头共享一组K/V，称为 MQA；7B的每个查询头分别配K/V，是普通 MHA。共享K/V减少缓存，但每个查询头仍保留自己的Q，仍能问不同问题。

7B还有一个很好的形状检查题：$16\times256=4096$，并不等于残差宽度3072。注意力把16个头拼成4096维，再由输出投影映射回3072维，就能与残差相加。**每头宽度不必等于残差宽度除以头数。**[报告表1](https://arxiv.org/pdf/2403.08295v4)、[固定配置](https://github.com/google/gemma_pytorch/blob/014acb7ac4563a5f77c76d7ff98f31b568c16508/gemma/config.py)

GeGLU也值得展开。输入 $X\in\mathbb R^{T\times d}$，其中$T$是位置数；两路投影都是$d\to m$：

$$
G=\operatorname{GELU}(XW_g),\qquad U=XW_u.
$$

$$
\operatorname{FFN}(X)=(G\odot U)W_d.
$$

$W_g,W_u$的形状为$d\times m$，$W_d$为$m\times d$，$\odot$表示逐元素相乘。忽略偏置时，三块矩阵共有$3dm$个参数。报告写的FFN宽度32768、49152是两路合计口径；代码的每路宽度分别为16384、24576。把报告数字误当成每一路，会把这一模块参数算大一倍。[固定MLP实现](https://github.com/google/gemma_pytorch/blob/014acb7ac4563a5f77c76d7ff98f31b568c16508/gemma/model.py)

第一代2B、7B分别训练了3T和6T token，主要来自英语网页、数学和代码；末期提高相关高质量数据的比重。之后，SFT使用人类与合成的英语问答，RLHF再用成对偏好训练奖励模型。报告说明奖励模型采用Bradley–Terry形式，却没有公开策略更新的完整算法。这里能讲清训练阶段的作用，无法据此补出一份精确的PPO配置。[报告，第3—5页](https://arxiv.org/pdf/2403.08295v4)

## 3. 第二代：把“正确答案”扩成一个概率分布

假设一个位置只有四个候选词符。普通训练样本只告诉学生，下一项是第一个词符，目标是$(1,0,0,0)$。教师可能给出：

$$
p=(0.55,\ 0.25,\ 0.15,\ 0.05).
$$

教师同意第一个最有可能，同时告诉学生：第二项也合理，第四项很不合适。蒸馏把这种相对关系作为训练信号。Gemma 2的2B、9B在预训练中学习教师概率，27B主要使用通常的语料下一token监督。它们都还在预测下一token，区别在目标分布。[Gemma 2报告，第1、3页](https://arxiv.org/pdf/2408.00118v3)

设学生logits为$z_i$，概率$q_i=\operatorname{softmax}(z)_i$，教师$p_i$在这一步固定。损失为：

$$
L=-\sum_i p_i\log q_i.
$$

把$\log q_i=z_i-\log\sum_j e^{z_j}$代入，利用$\sum_i p_i=1$，得到：

$$
\frac{\partial L}{\partial z_i}=q_i-p_i.
$$

学生某项概率低于教师时，梯度为负；做梯度下降会提高这一项logit。损失也可以写成：

$$
L=H(p)+D_{\mathrm{KL}}(p\Vert q).
$$

$H(p)$是教师熵，对学生参数不变；因此最小化这个交叉熵等价于最小化从教师到学生的前向KL。不能把它改写成反向KL再声称复现原目标。

[Lab36](/zh-cn/labs/gemma-history)用上述$p$和四个学生logits实际做了一步更新，交叉熵从1.448752降到1.382990。这只是四个数的优化实验，说明梯度在做什么；模型蒸馏的能力收益仍要看训练数据、教师质量和完整评测。

更接近因果证据的是报告第5页的对照：同为2B学生、训练500B token，用7B教师蒸馏时，三项基准平均由60.3升至67.7。这里的学生、预算和教师都是消融实验条件，不能替换成正式9B训练的结果。蒸馏还增加了教师推理或目标缓存的开销，小学生不意味着训练免费。[表6](https://arxiv.org/pdf/2408.00118v3)

## 4. 第二代还改了计算块里的哪些位置

Gemma 2把所有尺寸改为GQA：每两个Q头共用一个KV头。2B、9B、27B的Q/KV头数分别为8/4、16/8、32/16。“每组两个查询头”不等于“整个模型只有两个KV头”。

它交替使用局部和全局注意力。局部层只看最近4096个位置，全局层可看8192上下文内全部历史。局部层会保留近邻细节，全局层给远处信息建立直接通道；两者还会通过残差和后续层反复组合。

第二个改动是softcap。对原始分数$s$，定义：

$$
f(s)=c\tanh(s/c).
$$

Gemma 2注意力分数用$c=50$，最终词表logits用$c=30$。小分数附近近似不变，大分数逐渐压向$\pm c$。导数$1-\tanh^2(s/c)$连续衰减，和直接截断的硬clip不同。

正确顺序是“算分数→softcap→加mask→softmax”。若先把未来位置设为$-\infty$再softcap，它会变成$-c$，未来位置重新获得有限概率。Lab中取$c=2$让问题清楚可见，真实配置的50不能与教学数值混用。

第三个改动在归一化的位置。简写一个注意力支路：

$$
u=\operatorname{Attn}(\operatorname{RMSNorm}_{\rm pre}(x)),
$$

$$
y=x+\operatorname{RMSNorm}_{\rm post}(u).
$$

post-norm作用于支路输出$u$，之后才和$x$相加。写成$\operatorname{RMSNorm}(x+u)$会连残差主路一起缩放，计算和梯度路径都变了。FFN支路也是同样安排。[Gemma 2报告第2页](https://arxiv.org/pdf/2408.00118v3)、[固定实现](https://github.com/google/gemma_pytorch/blob/014acb7ac4563a5f77c76d7ff98f31b568c16508/gemma/model.py)

还有一项参数化细节：27B每头宽128，注意力却按$\sqrt{144}$作分母；144来自配置的$4608/32$。照搬“永远除以$\sqrt{D}$”会得到不同分数。讲公式时要写出实际配置，而不是靠常见习惯补齐。

## 5. 第三代：多数层看附近，少数层连接远处

Gemma 3把局部与全局的安排改为**五个局部层接一个全局层**。1B局部窗口512，其余1024。报告中的4B、12B、27B先用32K序列预训练，末段再扩到128K。[报告，第2、7页](https://arxiv.org/pdf/2503.19786v1)

位置表示仍用RoPE。对一个二维通道对子$(a,b)$，位置$t$的旋转为：

$$
\begin{bmatrix}a'\\b'\end{bmatrix}
=\begin{bmatrix}\cos\theta_t&-\sin\theta_t\\
\sin\theta_t&\cos\theta_t\end{bmatrix}
\begin{bmatrix}a\\b\end{bmatrix}.
$$

每对通道使用不同频率，Q和K一起旋转后，点积会随相对位置变化。Gemma 3局部层使用基数10000，全局层使用1000000；全局RoPE还采用因子8的位置插值，让角度变化变慢。32K扩到128K是四倍长度，实验选出的插值因子却是8，二者没有必须相等的定律。

这一代在RoPE之前对Q、K做RMSNorm，并去掉前代softcap。对向量$x\in\mathbb R^D$：

$$
\begin{aligned}
\rho(x)&=\sqrt{D^{-1}\sum_i x_i^2+\epsilon},\\
\operatorname{RMSNorm}(x)_j&=\frac{x_j}{\rho(x)}(1+w_j).
\end{aligned}
$$

$\epsilon$防止分母为零，$w$是学习到的缩放偏移。它控制输入点积的尺度，但不会自动保证任何上下文长度都能用好。报告中的长文评测仍随长度变化，支持128K输入不等于能无损利用128K每一处信息。[报告第7页、附录第22页](https://arxiv.org/pdf/2503.19786v1)

## 6. 一张图怎样进入语言模型

Gemma 3的4B、12B、27B有视觉分支，1B没有。以896×896输入为例，每个patch为14×14，所以视觉编码器先接收：

$$
(896/14)^2=4096
$$

个patch向量。它们在视觉Transformer中交换信息，结束后恢复为64×64的空间网格，再对每个4×4块平均，得到16×16=256个向量。随后经归一化与投影，变成语言模型能接收的宽度。[报告第8页](https://arxiv.org/pdf/2503.19786v1)、[视觉实现](https://github.com/google/gemma_pytorch/blob/014acb7ac4563a5f77c76d7ff98f31b568c16508/gemma/siglip_vision/siglip_vision_model.py)

这里节省的是送进语言主干的序列长度。视觉主干已经处理了4096个patch，并没有凭空少做前面的视觉计算。报告所列约417M参数也只是视觉编码器，接入语言模型的投影另算。

如果图片是一张细长发票，强行缩成方形可能挤掉小字。Pan & Scan会保留原图，并按长边加入最多四张裁剪，每个视图都独立编码。因此最多五个视图产生$5\times256=1280$个视觉向量，外加边界与提示文本。多看几个局部能保留细节，同时增加计算、缓存和输入长度。[固定预处理](https://github.com/google/gemma_pytorch/blob/014acb7ac4563a5f77c76d7ff98f31b568c16508/gemma/gemma3_preprocessor.py)

图像作为已知输入，同一图像块内部可以采用双向注意力；待生成的文本仍受因果约束。这和“让模型看见下一句答案”是不同的依赖关系。

## 7. 第三代的训练信号继续变化

Gemma 3的所有尺寸都使用蒸馏。为控制教师输出存储与传输，报告描述从教师概率加权采样256个候选，未选中项置零，然后重归一化。它不是“词表只有256项”，也不是“永远取概率最高的256项”。是否有放回等细节没有完整公开，复现时必须把自己的选择单独写明。

这代训练token数依尺寸为2T、4T、12T、14T，计数包含视觉token；增加多语言数据与采样平衡。IT阶段结合教师蒸馏、改进的BOND/WARM/WARP路线，以及偏好、代码执行和数学答案等奖励。公开报告给出了方法方向，尚不足以恢复所有配比、奖励权重和更新超参数。[报告，第3—4页](https://arxiv.org/pdf/2503.19786v1)

量化也有训练版本：报告的QAT用约5000步，让量化模型学习未量化检查点的概率。QAT有参数更新；只把现有权重转换成低位格式的PTQ则没有这段训练。两者都要检查任务效果，不能只凭文件缩小就断言能力不变。

## 8. 模型小不小，要分别算权重、缓存和训练

“4B能不能跑”至少要交代权重精度、上下文、batch和缓存实现。用Gemma 3 4B的34层、4个KV头、每头256维，取batch=1、K/V每元素2字节，若全部层分配长度$T$：

$$
M_{\rm full}=2\times34\times T\times4\times256\times2.
$$

最前面的2表示K和V。若部署后端真的把29个局部层做成1024窗口缓存，只让5个全局层保留完整历史，则：

$$
\begin{aligned}
S&=5T+29\min(T,1024),\\
M_{\rm compact}&=4096S,\\
4096&=2\times4\times256\times2.
\end{aligned}
$$

| 显式设置的上下文 | 全层全长K/V | 局部层紧凑存储的理论K/V |
|---|---:|---:|
| 8192 | 1.0625 GiB | 0.2695 GiB |
| 131072 | 17 GiB | 2.6133 GiB |

这些是字节数换算，尚未加权重、临时张量、视觉输入处理和运行时开销。固定历史PyTorch实现仍给每一层分配完整长度；采用局部mask不代表已经实现紧凑缓存。该代码4B配置默认继承8192，报告中的128K需要结合正确配置与实现，不能直接当这个入口的默认行为。[配置](https://github.com/google/gemma_pytorch/blob/014acb7ac4563a5f77c76d7ff98f31b568c16508/gemma/config.py)、[缓存分配](https://github.com/google/gemma_pytorch/blob/014acb7ac4563a5f77c76d7ff98f31b568c16508/gemma/gemma3_model.py)

推理所需内存与训练所需资源要分开计算。全量训练还有梯度、优化器状态和激活；蒸馏还有教师；多模态还有数据处理。第一代报告中的数百至数千TPU是作者完成预训练的资源记录，并不是部署一份量化权重的最低门槛。具体任务可接着读[资源记账](/zh-cn/resources/memory-ledger)。

## 9. 练习

### 1. 第一代7B拼头后4096维，为什么能接3072维残差？
<details><summary>展开解答</summary>

输出投影把4096维映射成3072维，其矩阵按本文行向量约定为$4096\times3072$。残差要求相加的两个结果同形状，不要求每个中间表示都等宽。把每头强行改成192维会改掉真实架构。
</details>

### 2. 每路GeGLU宽度是16384，报告为什么可以写32768？
<details><summary>展开解答</summary>

gate和up各输出16384维，两路总计32768，逐元素相乘后仍是16384维。参数量是$2048\times16384$的两块输入矩阵，加$16384\times2048$的回投，共100663296；并没有一条32768维的乘积结果。
</details>

### 3. 学生某项概率0.30，教师0.05，这项logit往哪走？
<details><summary>展开解答</summary>

梯度是$0.30-0.05=0.25$。梯度下降从logit减去正数，使这一项相对概率倾向降低；所有logits共同改变，最终概率要重新softmax。只看本项方向可以解释更新，但不能把logit差当概率差。
</details>

### 4. 27B每头128维，分母能直接写成$\sqrt{128}$吗？
<details><summary>展开解答</summary>

Gemma 2的固定配置使用$\sqrt{144}$，来自$4608/32$；Gemma 3 27B使用$\sqrt{168}$，来自$5376/32$。头宽和分数缩放是两个配置量。错用缩放会改变softmax尖锐程度，即使形状完全正确。
</details>

### 5. 五个视图为什么不只占256个视觉位置？
<details><summary>展开解答</summary>

每个视图分别经视觉编码和池化，输出256个向量。原图加四裁剪共有1280个视觉向量，还要计图像边界和文字。这种做法通过多次编码保留局部细节，不能把它当一次编码后的免费放大。
</details>

### 6. 给局部层加mask，17 GiB的缓存会自动变为2.61 GiB吗？
<details><summary>展开解答</summary>

不会。mask决定允许读取什么，分配器决定存储多少。只有后端对局部层采用窗口存储和正确的位置管理，上面的紧凑公式才适用；固定历史入口全层全长分配仍是17 GiB。两种数都只算指定条件的K/V。
</details>

下一步可以按兴趣进入[第一代报告](/zh-cn/papers/gemma-1)、[Gemma 2蒸馏证据](/zh-cn/papers/gemma-2)、[Gemma 3长文与视觉](/zh-cn/papers/gemma-3)，再运行[Lab36](/zh-cn/labs/gemma-history)。
