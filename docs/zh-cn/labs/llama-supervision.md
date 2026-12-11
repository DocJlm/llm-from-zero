---
id: lab-llama-supervision
title: Lab 45：同一段对话，哪些位置在教模型回答
description: 用原创小词表和共享网络验证目标移位、损失掩码、输入梯度、奖励margin与偏好更新。
kind: lab
part: 后训练的目标与数据
order: 122
hardware: CPU；PyTorch；无需模型权重或API
code: labs/45-llama-supervision/run_lab.py
sourceChecked: 2026-09-20
prerequisites:
  - id: course-next-token-objective
    title: 预测下一个token
    link: /zh-cn/course/05-text-language/next-token-objective
  - id: course-torch-autograd
    title: 自动求导
    link: /zh-cn/course/04-neural-networks/autograd
related:
  - paper-llama-2
  - paper-llama-3
  - model-llama-history
sources:
  - title: Llama 2报告
    url: https://arxiv.org/pdf/2307.09288v2
    version: p9—17、附录A.3，监督目标、奖励margin与GAtt
  - title: The Llama 3 Herd of Models
    url: https://arxiv.org/pdf/2407.21783v3
    version: p15—20，SFT与DPO
---

# Lab 45：同一段对话，哪些位置在教模型回答

给学习助手一段记录：“用户说短一点，助手给出短句”。训练时把整段文字喂进去，是否就意味着每个位置都要计入损失？再进一步：用户位置不计损失，用户词的表示还会改变吗？

这两个问题分别涉及**直接监督目标**和**计算图中的信息路径**。本实验用12个原创词符、两个对话和一个很小的共享网络把它们分开。词符“可学习的数”只是小表中的一个编号，不是真实Llama分词结果；输出数字也只代表这里的小网络。

想先用真实编号试试，可以打开 [Llama 的消息结束与整轮结束对照](../models/llama-history#same-id)，分别选第 9 和第 8 项。回到本实验时仍按这里的小词表查编号。把外部模型的大编号直接填进只有十二行的词向量表，会超出它的范围。

下载[模型家族实验包](/labs/model-family-experiments/model-family-experiments.zip)并解压。在能看到 `START.txt` 和 `labs` 的文件夹打开终端，这就是下文运行命令的根目录。本节的程序在 `labs/45-llama-supervision`。

## 1. 先把目标向左对齐一格

第一段原始序列如下。所有位置从0起；`ASSISTANT`等是本实验的角色标记。

| 原位置 | 词符 | 它作为目标时，由哪个输入位置预测 | 计入助手损失 |
|---|---|---:|---|
| 0 | BOS | 无 | 否 |
| 1 | USER | 0 | 否 |
| 2 | 说短句 | 1 | 否 |
| 3 | ASSISTANT | 2 | 否 |
| 4 | 先看例子 | 3 | 是 |
| 5 | END | 4 | 是 |
| 6 | USER | 5 | 否 |
| 7 | 再短一点 | 6 | 否 |
| 8 | ASSISTANT | 7 | 否 |
| 9 | 看例子 | 8 | 是 |
| 10 | END | 9 | 是 |

因此输入是原序列去掉最后一个词，目标是去掉第一个词。目标mask也随目标移动：原位置4的答案对应mask下标3。第二个对话只有一个助手回答，共两个目标词符；这个batch一共监督6个位置。

实验约定助手正文和`END`都学，角色header不学。这是便于观察的显式协议。Llama 3.1报告关于排除header/termination的特殊修改属于**DPO**，不能据此推成所有SFT都不学结束标记。[报告p16](https://arxiv.org/pdf/2407.21783v3)

令第$b$个样本、输入位置$t$预测正确下一词的概率为$p_{b,t}$，mask为$m_{b,t}\in\{0,1\}$。损失是：

$$
\begin{gathered}
N=\sum_{b,t}m_{b,t},\\
\mathcal L=\frac{1}{N}\sum_{b,t}m_{b,t}[-\log p_{b,t}].
\end{gathered}
$$

分母是6，而非所有padding后的位置数。如果一条回答有4个有效词、另一条有2个，先各自求平均再平均，相当于给两条回答相同总权重；这里选择让每个有效词拥有相同权重。两种训练目标都可以定义，不能在实现中不知不觉换掉。

## 2. 用一个真正共享参数的网络观察梯度

只让每个位置拥有独立logits表，虽然容易计算，却看不到前文输入怎样参与后文预测。这里为每个词建立4维向量$E[x_i]$，在位置$t$计算：

$$
\begin{gathered}
u_t=\frac{1}{t+1}\sum_{i=0}^{t}E[x_i],\\
h_t=\tanh(u_t),\\ z_t=W h_t.
\end{gathered}
$$

$E$是`12×4`嵌入表，$W$是`12×4`输出矩阵，$z_t$是12个候选词的分数。这个前缀均值网络是原创因果算例，目的在于保留“前面输入影响后面答案”的路径；它没有实现Llama的Transformer。

参数由固定正弦、余弦数值初始化，因此无需下载数据或依赖随机采样。右侧padding的位置不被监督，也不会进入更早位置的前缀。

把损失对logits的梯度和对embedding的梯度分别保留下来，会看到：

| 观察 | CPU float64实际值 |
|---|---:|
| 有效词加权NLL | 2.4543471843 |
| 先平均每条样本再平均 | 2.4413222201 |
| 将padding等位置也算入平均分母 | 0.7363041553 |
| 被mask位置的直接logits梯度最大绝对值 | 0 |
| “说短句”embedding梯度第一维 | −0.0279773313 |
| 学习率0.3，一步SGD后的正确NLL | 2.4478247814 |

“说短句”只作为用户输入出现。它的向量参加了后续助手位置的前缀均值，所以会收到梯度。把某个**目标**从损失删除，并没有把这个词的**输入表示**从后续计算删除。

标准库oracle用Python循环、`math.tanh`和显式softmax重新计算网络；与Torch的logits最大差约$1.1\times10^{-16}$。测试还用有限差分检验embedding梯度，避免只拿同一实现验证自己。

## 3. GAtt：先生成材料，再换回实际训练输入

Llama 2的Ghost Attention处理“前几轮还记得要求，后面忘了”的问题。它改变数据构造，没有新增一个名为Ghost的注意力层。原报告p16给出的阶段顺序可以写成下面这个原创例子：

| 阶段 | 第一个用户消息 | 第二个用户消息 | 直接学习的答案 |
|---|---|---|---|
| 合成材料生成 | 说短句＋问题甲 | 说短句＋问题乙 | 这一行只是生成条件 |
| 构造SFT样本 | 说短句＋问题甲 | 问题乙 | 只学末轮答乙 |
| 使用模型 | 说短句＋问题甲 | 问题乙 | 当前待生成回答 |

中间助手消息仍在输入里，但它们是带额外约束生成出来的。为了避免把改变后的上下文与此前答案强行作为逐轮训练目标，论文将以前各轮的直接损失置零，只监督最后一轮。实验函数`ghost_attention_example()`分别返回这三个阶段的符号列表；真正SFT列表的目标在原位置10和11，对应“答乙、END”。[Llama 2 p16及附录表30](https://arxiv.org/pdf/2307.09288v2)

这里的回答是手写词符，我们验证的是序列和mask的含义。要验证模型是否记得20轮，还需要实际训练、未见过的约束和足够多的对话评测。

## 4. 偏好先教一个评分器

给同一道问题两份回答，设人更喜欢$y_c$，不太喜欢$y_r$。奖励模型输出标量$r_c,r_r$，希望差$d=r_c-r_r$增大。Llama 2在成对logistic损失中加入偏好强度margin：

$$
\begin{gathered}
\mathcal L_{\rm RM}=\log(1+e^{m-d}),\\
\frac{\partial\mathcal L_{\rm RM}}{\partial d}
=-\sigma(m-d).
\end{gathered}
$$

$m\ge0$是要求的分数间隔。它不是“这个回答客观好多少分”的真值。令$d=0.8$，从$m=0$改到$m=1$，相同分数差下损失和推动差距增大的梯度都更大。附录中margin的实际取值按人标偏好强弱确定，实验的0、0.5、1只是容易比较的三个条件。[Llama 2式1—2及表27—28](https://arxiv.org/pdf/2307.09288v2)

有了评分器，可以每题生成多个候选，选最高分再微调，这叫报告中的拒绝采样微调。我们的题“8＋7”有候选14、15、16，人为评分分别0.9、0.7、0.6。选出14完全符合评分规则，却没有算对。独立算术答案15使我们能看到：提高奖励和提高正确率是两个需要同时检查的结果。

## 5. 从分数比较走到策略的概率更新

Llama 3.1的报告采用DPO，并加入chosen回答的NLL。令$\ell_\theta(y|x)$为策略给回答的对数概率，$\ell_0$为固定reference的对数概率，定义：

$$
\begin{gathered}
\Delta_\theta=\ell_\theta(y_c|x)-\ell_\theta(y_r|x),
\\
\Delta_0=\ell_0(y_c|x)-\ell_0(y_r|x).
\end{gathered}
$$

$$
\mathcal L_{\rm DPO}
=-\log\sigma\!\left(\beta(\Delta_\theta-\Delta_0)\right).
$$

$$
\mathcal L_{\rm combined}
=\mathcal L_{\rm DPO}+\alpha[-\ell_\theta(y_c|x)].
$$

这里$\beta=0.1,\alpha=0.2$来自报告；reference在更新期间固定。实验有一个正文位置和两条回答各自的结束位置。正文用三个候选词，第一项是chosen，第二项是rejected，第三项是其他输出。实验明确将额外NLL限定为chosen的**一个正文词**；报告没有完全交代的生产聚合细节不由这个小表补齐。

初始策略与reference一致，纯DPO为$\log2$。只把chosen之后的结束符logit加3，正文概率没有变化：排除格式的DPO仍是0.693147；把结束符算进去则变成0.653113。后者用格式概率的变化改善了偏好目标，却没有改善正文。本实验组合目标一次真实更新从0.910335降到0.885727。

还有一个更容易误判的现象。让三个logits共享同一个参数$t$：

$$
z(t)=(2t,t,5t).
$$

从$t=0$开始，纯DPO的一步更新让$t=0.025$；chosen/rejected的对数比从0增加到0.025，但chosen本身的概率从$1/3$**降到0.327526**，因为第三个词涨得更快。加入chosen NLL后，本例$t$改向−0.041667，chosen概率升到0.341875，代价是chosen/rejected比下降。额外目标参与的是具体取舍，不是保证所有指标同时改善的开关。

## 6. 运行、修改与检查

准备Python和PyTorch，在项目根目录执行：

```sh
python labs/45-llama-supervision/checks.py
python labs/45-llama-supervision/run_lab.py --output labs/45-llama-supervision/results/my-run.json
```

程序会保存词符输入、mask、主要概率、梯度、更新结果和代码SHA；共享网络的E/W由源码中的固定初始化公式重建，并未逐项写入JSON。已有文件拒绝覆盖。异目录运行可把脚本和输出改为绝对路径。当前参考结果是`results/reference-v2.json`，原始资料范围见实验目录的`sources.json`。

先改`assistant`为`last_assistant`看有效词变成4，再比较梯度；不要只看损失下降就声称答案更好。若全mask报错，先检查移位后目标是否真的选中；若梯度为`None`，检查张量是否脱离计算图，和“梯度计算出来恰为0”区分开。偏好实验中reference无梯度是刻意设计，策略无梯度则需要排查。

本实验21项检查覆盖目标位置、有效分母、未来独立、有限差分、真实更新和格式扰动。完整Llama训练、真实奖励标注、PPO及真实模型能力不在这些小算术的结果里。

## 练习

**1. 原位置9是“看例子”，它对应哪个loss下标？为什么？**
<details><summary>展开解答</summary>

下标8。输入位置8使用截至ASSISTANT的信息预测原位置9。目标数组等于原序列`[1:]`，所以原位置减1；mask必须按同样规则移动。
</details>

**2. 两条回答分别有4、2个有效词，平均NLL为1、3。两种平均各是多少？**
<details><summary>展开解答</summary>

有效词加权是$(4×1+2×3)/6=5/3$；样本等权是$(1+3)/2=2$。前者每个词等权，后者较短回答里的每个词获得更大权重。padding不应悄悄改变任一种既定权重。
</details>

**3. 为什么用户词的直接logits梯度是0，embedding梯度却不为0？**
<details><summary>展开解答</summary>

该位置输出不参与目标，所以对它的直接输出梯度是0。但embedding沿前缀均值进入后面被监督的位置，链式法则会从那些位置传回梯度。只有把对应输入路径也切断，才可能阻断这一条间接影响。
</details>

**4. GAtt的第二轮指令在哪里出现、在哪里移除？**
<details><summary>展开解答</summary>

生成合成回答时出现；构造真正SFT输入时移除，只保留第一轮指令。此前各轮含助手的直接损失置零，只监督末答。把指令每轮留在训练输入里，会改变论文想训练的条件任务。
</details>

**5. 在$d=0.8$不变时增大margin，梯度下降会怎么推$d$？**
<details><summary>展开解答</summary>

梯度为$-\sigma(m-0.8)$。margin越大，其绝对值越大，梯度下降越强地增加$d$。这是要求更明显的分数分离，不代表所有细微偏好都该设大margin；标注噪声和难以区分的回答可能因此受损。
</details>

**6. DPO让chosen/rejected比增加，为何不能直接说chosen概率增加？**
<details><summary>展开解答</summary>

比值只比较两项。其他输出也分享softmax分母，并且参数可能共享。例子$(2t,t,5t)$中第三项涨得更快，使chosen绝对概率下降。要判断结果，必须同时读三项概率、相对比与组合目标；额外NLL也可能牺牲一部分相对偏好收益。
</details>
