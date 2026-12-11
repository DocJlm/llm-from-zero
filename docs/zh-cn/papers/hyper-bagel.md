---
id: paper-hyper-bagel
title: Hyper-BAGEL带读：文字与图像怎样分别加速
description: 深入元查询、正向KL加硬标签、CFG蒸馏、DMDO轨迹和缓存，区分NFE下降、实际延迟及整体与分项质量。
kind: paper
part: Seed与多模态
order: 221
originalTitle: "Hyper-Bagel: A Unified Acceleration Framework for Multimodal Understanding and Generation"
originalUrl: https://arxiv.org/abs/2509.18824v1
sourceChecked: 2026-10-27
code: labs/151-preserve-edits/seed-image-v1
prerequisites:
  - id: paper-bagel
    title: BAGEL带读：两条视觉路径怎样一起理解、生成与编辑
    link: /zh-cn/papers/bagel
related: [model-seed-image, model-seed-vision, paper-rewarddance, paper-seedream, lab-unified-multimodal, lab-preserve-edits]
sources:
  - title: Hyper-BAGEL报告
    url: https://arxiv.org/abs/2509.18824v1
    version: v1，2025-09-23；15页全文、6图3表和2公式
  - title: 官方项目页
    url: https://hyper-bagel.github.io/
    version: 2026-10-27核可获取正文；网页模板链接不是推理实现
---

# Hyper-BAGEL带读：文字与图像怎样分别加速

## 1. 一个多模态请求里有两种等待

用户让模型先说明应该怎样修改照片，再返回新图。文字逐个token产生；图像潜变量则经过多次去噪更新。二者都可能慢，却有不同原因。

文字侧可以让较小模型先猜几个token，再用原模型一起核验；图像侧可以训练一个少步模型，用较少次数逼近原来多步生成的效果。Hyper-BAGEL在BAGEL上组合这两条路径。不能因为名字里都叫“加速”，就把文字核验理解成对图像时间步的同一种操作。

## 2. draft模型需要看到哪些信息

小draft模型如果只读取一个简单投影，可能难以处理文字、ViT特征和干净图像潜变量混合的上下文。报告改进了原模型与draft之间的中间层，用可学习查询聚合原模型不同深度的特征。

对序列第i个位置，原模型的L层特征排成L×D；Q个查询组成Q×D。它们做交叉注意力，然后展平：

$$
f_c^i=\operatorname{Flatten}
\bigl(\operatorname{CrossAttention}(f_q,f_i,f_i)\bigr).
$$

每个位置得到QD个数。若原创示例取L=3、D=2、Q=2，一个位置就有三组两维特征，输出两组两维的聚合结果，共四个数。

关键是先对**同一token的不同层**聚合，不是任意读取其他未来token。之后还有序列中间decoder，以及参与逐步预测的draft decoder。报告采用两层draft；中间层不是这两层之一。Q和QD到后续维度的完整实现细节没有全部披露，不能凭图补造官方shape。

## 3. 零初始化与残差为何一起出现

报告复用原模型末层和语言输出头，并把若干中间投影零初始化，同时保留低、中、高层残差路径。这样可以逐步学会把已有信息送入较小draft，而不是从完全随机的表示开始。

但“零初始化”不等于所有层第一步都有梯度。看一个原创标量例子：`y=b(ax+e)`，a=b=0而e不为零。此时b可以收到梯度，a的梯度却被b=0挡住；等b更新后，a才可能收到信号。如果连e也为零，路径又不同。

因此解释实际网络时，应核查残差、投影与梯度路径。报告消融也不是简单相加：只去掉零初始化，比同时去掉零初始化和CE的接受长度更低，说明组件之间存在相互作用。[报告§3.1与表1](https://arxiv.org/abs/2509.18824v1)

## 4. “减轻KL约束”实际写成了什么

报告的损失保留正向KL，再加teacher最大概率token的硬标签CE：

$$
L=\operatorname{KL}(p\Vert q)
+\lambda[-\log q_k],\qquad
k=\arg\max_j p_j,\quad\lambda=0.1.
$$

p是固定teacher分布，q是draft分布。它没有把KL改成反向KL，也没有在式子里减少KL系数。展开与q有关的项后，可以看成把p再加一份权重λ的one-hot监督。

对draft的第j个logit求导：

$$
\frac{\partial L}{\partial z_j}
=(1+\lambda)q_j-p_j-\lambda\mathbf1[j=k].
$$

若teacher分布为(0.6,0.3,0.1)，新目标的最优分布是 `(0.7,0.3,0.1)/1.1`，约为(0.6364,0.2727,0.0909)。它比原分布更偏向最高概率token。这个推导帮助理解辅助项怎样改变目标，不证明任意模型都因此更快。

## 5. 6-NFE图像模型分三阶段训练

NFE是函数求值次数。一个积分时间步可能包含多个条件分支前向，因此NFE与时间点数、积分更新数并不总相等。

第一阶段蒸馏CFG，把文字尺度和编辑时的图像尺度编码进单次前向。报告文字尺度采样范围为1到5，图像尺度为1到2.5；这些是其训练设置，不是所有模型的推荐值。

第二阶段直接采用三段的一致性配置，使用纯对抗目标和多头判别器来改善结构。它没有沿用旧Hyper-SD逐步减少分段的全部流程；“三段”也不等于最终只执行三次函数求值。

第三阶段是DMDO，试图在少步ODE采样下匹配分布、改善细节。它保留Euler式采样过程，并交替更新fake模型与生成器。每个阶段的目标与参数状态要分别记录，不能把整个流程缩写成一条没有条件的“蒸馏损失”。

## 6. DMDO里有两种不同的中间图像

先让少步生成器从噪声xT走到结果x₀，并保存真实ODE轨迹。该轨迹可能弯曲；随后又用起点与终点作线性插值，为fake模型构造训练输入。真实轨迹上的某个中间状态，不一定等于同一时间比例的直线插值。

fake更新时，生成器轨迹被停止梯度；fake模型学习的目标速度为xT−x₀。生成器更新时，复用先前轨迹中的边界状态，对前缀停止梯度，再从选定边界沿后缀重新计算。之后重新抽时间t′，与原噪声端点混合，送到real与fake模型形成分布匹配信号。

报告图4明确标出停止梯度的位置。若把整个轨迹都重新纳入反向，或者将后缀也断开，得到的梯度会不同。本书附件用六步标量Euler路径检查这种差异；它没有补造报告未展开的DMD梯度归一化与完整损失。[报告§3.2.3](https://arxiv.org/abs/2509.18824v1)

## 7. 从六步进一步压到一步，质量合同也变了

1-NFE模型在6-NFE基础上继续做ADP与ReFL。ADP用6-NFE端点作为目标，通过潜空间和像素空间判别器帮助建立结构；ReFL则用HPSv3提供更丰富的偏好指导。

报告引用RewardDance支持奖励规模的思路，但实际这一步使用的奖励模型不是RewardDance本体。原文还给出ReLU奖励阈值6.0，却将具体损失转引到其他工作，不能自行选择正负号后称为官方公式。

一步模型在报告中存在细节与指令遵循折中。例如数字或某些小物件可能不准确。它可以是面向更低延迟的一种选择，但不应与六步方案共享一个不加限定的“无损”标签。

## 8. 动手：调用次数与完整请求成本

<div id="acceleration-contract">

<ImageAccelerationLab />

</div>

交互使用原创成本单位。旧方案N次调用、新方案6次调用，每次成本c、固定开销a时：

$$
S=\frac{a+Nc}{a+6c}.
$$

a=0时才得到N/6。若N=100、c=1、a=20，完整请求成本由120降到26，加速约4.62倍。它没有否定调用预算下降，只是把原来省略的工作补回同一个分母。

作者文字侧TPS98.3→212.4给出单A100、SGLang链解码的运行条件，约2.16倍；图像16.67倍和编辑22倍则与100/6、132/6的NFE比一致。两种证据口径不同，不把它们互换成任意硬件上的承诺。

把[连续图像和离散文字怎样接成序列](/zh-cn/course/16-multimodal/unified-multimodal#_6-transfusion-文字继续选词-图像继续去噪)里的图像段单独圈起来。即使把图像更新压到一步，读入前文和继续写字仍可能需要计算。若要估计整次请求能快多少，还缺这些阶段各自的时间。

## 9. 总体接近，不代表每个子项不下降

报告重测BAGEL的GenEval overall为0.8640，6-NFE为0.8647。两者很接近，但“两对象、颜色、位置”三个子项下降；单对象、计数、颜色属性上升。

GEdit的整体分数也略有增加，同时有保持或画质子项下降。上方交互按原表显示差值，并保留1-NFE的折中。它不把没有误差范围的微小差异宣布成显著胜利。

还要区别作者引用的旧BAGEL结果和本报告自己重测的结果。比较6-NFE方案时，应先使用同一报告的重测基线，再说明条件与遗漏项；不能任意挑更有利的旧数。

## 10. 原权重prefill能保住什么，不能保住什么

扩散蒸馏冻结理解分支。报告提出去噪时使用蒸馏生成权重，而把最终干净latent写入后续上下文时，切回原模型的生成分支，并丢弃临时带噪KV缓存。

这可以保持**给定同一张干净图像**时的原上下文计算。可是如果少步生成器画出了另一张图，下一段文字读到的内容已经变了。原权重不会把两张不同图片自动变成相同上下文。

所以应分别验证：固定输入下文字投机与核验是否保持目标分布；干净图的prefill是否使用正确权重；真实少步生成图作为后续条件时，任务质量是否仍满足要求。前两项不能代替第三项。

## 11. 用原创附件核数学，用独立任务核质量

[Seed图像伴随包](/labs/seed-image/seed-image-v1.zip)检查KL+CE的解析梯度、逐token层聚合、ODE轨迹与直线插值、冻结前缀后的梯度，以及成本与公开分项差值。模型质量仍应由[Lab113](/zh-cn/labs/unified-multimodal)和[Lab151](/zh-cn/labs/preserve-edits)的任务协议分别评价。

项目页当前提供论文和展示材料，其中GitHub链接指向网页模板，不能当作可直接运行的Hyper-BAGEL推理仓库。实验扩展采用明确的原创实现与设计边界；没有取得的官方细节保留未知。

<details class="check-question"><summary>1. 元查询是不是在全部token之间任意找信息？</summary>
报告先对同一token的多个层特征聚合，再经过序列中间层。因果性仍需遵守，不能把未来token一起展平后无掩码读取。
</details>

<details class="check-question"><summary>2. 加0.1倍硬标签CE是否等于反向KL？</summary>
不是。正向KL仍在；新项提高teacher最高概率token的监督权重，可以通过展开目标和logit梯度直接看出。
</details>

<details class="check-question"><summary>3. ODE轨迹上的中间状态等于端点线性插值吗？</summary>
只有特定直线路径才会相等。一般速度场产生的轨迹可能弯曲，DMDO使用它们的不同用途应分开。
</details>

<details class="check-question"><summary>4. 100次降到6次，为什么不一定快16.67倍？</summary>
完整请求还有固定开销，每次调用的成本也可能不同。NFE比是计算次数口径，端到端速度需要测相同范围的实际时间。
</details>

<details class="check-question"><summary>5. overall从0.8640到0.8647说明所有能力无损吗？</summary>
不能。原表有下降子项，且未给足够不确定性信息；只能按该基准整体结果描述近似保持。
</details>

<details class="check-question"><summary>6. 后文使用原模型，为什么对话输出仍可能改变？</summary>
少步生成器可能改变作为后文条件的图像。相同权重在不同上下文上的输出本来就可能不同，固定权重不等于固定整段对话分布。
</details>
