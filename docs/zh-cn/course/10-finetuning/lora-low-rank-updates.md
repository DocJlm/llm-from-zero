---
id: course-lora-low-rank-updates
title: 只改一小部分参数：LoRA 的低秩增量
description: 从同一个两层网络比较全量更新与低秩增量，手算初始化梯度、冻结底座的反传路径、有效目标分母，再解释缩放、目标模块、Dropout 与合并保存。
kind: course
part: 第十编 · 微调与后训练
order: 1004
prerequisites:
  - id: course-choosing-adaptation
    title: 想让现成模型做好一件事，先决定改哪里
    link: ./choosing-adaptation
  - id: course-torch-autograd
    title: 自动求导：让手算的链式法则变成可检查的程序
    link: /zh-cn/course/04-neural-networks/autograd
  - id: course-torch-modules-parameters
    title: 把权重放进模型：Module、Linear 与参数注册
    link: /zh-cn/course/04-neural-networks/modules-and-parameters
  - id: course-loss-input-contracts
    title: 损失函数：分数、标签与平均分母
    link: /zh-cn/course/04-neural-networks/loss-input-contracts
related:
  - course-capability-improvement-project
  - course-reproducing-a-specific-claim
  - course-reading-research-evidence
  - course-qlora-quantized-base
  - course-validation-modes-regularization
goals:
  - 从矩阵形状推导低秩增量的参数量与表达限制
  - 手算零B初始化，以及冻结的底座如何继续传播输入梯度
  - 区分训练缩放、有效目标平均、Dropout 与推理合并
  - 检查目标模块和保存格式，避免重复应用同一个增量
code: labs/53-low-rank-adaptation/adaptation.py
sources:
  - title: LoRA 原始论文
    url: https://arxiv.org/abs/2106.09685v2
    version: v2；§4–7，附录参数与秩分析；全文与全部图表已读
  - title: Microsoft loralib 实现
    url: https://github.com/microsoft/LoRA/blob/c4593f060e6a368d7bb5af5273b8e42810cdef90/loralib/layers.py
    version: c4593f0；Linear、Embedding、MergedLinear 的初始化与合并
  - title: PEFT 历史 LoRA 实现
    url: https://github.com/huggingface/peft/blob/0769587a3cd80ad2ae508cc06efbf54ddca821b3/src/peft/tuners/lora.py
    version: v0.4.0；所选 target、普通 Linear 与 4bit 分支
  - title: 同名适配器的矩阵登记
    url: https://github.com/huggingface/peft/blob/v0.11.1/src/peft/tuners/lora/layer.py#L109
    version: PEFT 0.11.1 普通线性层，配合两层随机模型做 CPU 更新对照
---

<script setup>
import OptimizerObjects from '../../../.vitepress/theme/components/OptimizerObjects.vue'
</script>

# 只改一小部分参数：LoRA 的低秩增量

中文学习助手准备给一道题挑一种反馈：解释概念、补充例子，或者安排练习。假设它已经有一组能工作的权重，现在想用新数据调整选择方式。之前的训练代码让所有权重都能变化；这次先问一个更具体的问题：能不能保留原权重，只学习一小块改动？

下面先用一个很小的分类网络把计算看清。输入是人工给定的四个数，输出是三种反馈的分数。它没有读原始中文，也不代表训练出了会教学的语言模型。我们关心的是：哪些数参与更新，梯度怎样穿过冻结的层，保存后怎样恢复同一个函数。换回语言模型做 SFT 时，仍要按[对话模板与回答标签](./chat-templates-and-labels)检查回答位置、一次 shift 和 padding；LoRA 改变的是允许更新哪些参数。

打开[第十编 CPU 实验包](/labs/finetuning-experiments/finetuning-experiments.zip)中的 `labs/53-low-rank-adaptation`，可以把这一层的手算梯度和保存的一步更新逐项比较。

## 保留原矩阵，旁边放一条可以学习的路径

先看一层。输入列向量 $x\in\mathbb R^d$，原权重 $W_0\in\mathbb R^{k\times d}$，偏置 $b\in\mathbb R^k$。输出是：

$$
y=W_0x+b.
$$

全量微调直接改变 $W_0$。LoRA 保留 $W_0$，把变化写成两个较小矩阵的乘积：

$$
\begin{aligned}
A&\in\mathbb R^{r\times d},\\
B&\in\mathbb R^{k\times r},\\
\Delta W&=sBA,\qquad s=\alpha/r,\\
y&=W_0x+b+sB(Ax).
\end{aligned}
$$

先由 $A$ 把 $d$ 个数变成 $r$ 个数，再由 $B$ 变成 $k$ 个输出改动。$r$ 叫**秩参数**；$\alpha$ 是人为指定的缩放超参数，与 $r$ 一起决定 $s$。这条由 A/B 组成的增量分支常叫 **adapter（适配器）**。这里的“低秩”约束的是增量 $BA$，并没有要求原来的 $W_0$ 也是低秩矩阵。

把 $B$ 的第 $j$ 列记作 $B_{:,j}$，就能把增量展开成：

$$
BA=\sum_{j=1}^{r}B_{:,j}A_{j,:}.
$$

每一项都是一个列向量乘一个行向量。输出改动只能由这 $r$ 个方向组合，所以 $\operatorname{rank}(BA)\le r$。方向本身也在学习；它不是事先固定几个输出坐标。

完整矩阵有 $kd$ 个数，两个小矩阵有 $r(d+k)$ 个数。例如 $d=k=4096,r=8$，从可训练的 16,777,216 个数变成 65,536 个数。不过原权重仍要参与前向，通常也仍需存储。**可训练参数变少，不等于整个模型只剩这些参数。**

当矩阵本来就很小，LoRA 甚至可能增加参数。本章第二层是 $3\times4$，原矩阵只有 12 个数；取 $r=2$，adapter 有 $2(4+3)=14$ 个数。判断是否划算，要代入实际形状。

## 两层网络：同一个起点，两种更新范围

我们的隐藏层宽度是 4，使用 ReLU。两个适配位置写成：

$$
\begin{aligned}
z_1&=W_1x+b_1+s_1B_1A_1x,\\
h&=\max(z_1,0),\\
o&=W_2h+b_2+s_2B_2A_2h.
\end{aligned}
$$

$o$ 的三个数是 logits，经过 softmax 才得到三个类别的概率。这里 $W_1$ 为 $4\times4$，$W_2$ 为 $3\times4$；第一层 $r_1=1,\alpha_1=2$，第二层 $r_2=2,\alpha_2=3$，所以 $s_1=2,s_2=1.5$。

底座矩阵与偏置是：

$$
W_1=\begin{bmatrix}
1/2&0&1/4&0\\
0&1/2&0&-1/4\\
-1/4&0&1/2&0\\
0&1/4&0&1/2
\end{bmatrix}.
$$

$$
b_1=\begin{bmatrix}1/8\\-1/8\\1/8\\1/8\end{bmatrix}.
$$

$$
W_2=\begin{bmatrix}
1/2&0&-1/4&1/4\\
-1/4&1/2&1/4&0\\
0&-1/4&1/2&1/4
\end{bmatrix}.
$$

$$
b_2=\begin{bmatrix}1/8\\0\\-1/8\end{bmatrix}.
$$

初始 $B_1=B_2=0$，因此两个增量都是零。第一条输入 $x=(1,0,1,0)^T$ 的计算为：

$$
\begin{aligned}
z_1&=(7/8,-1/8,3/8,1/8)^T,\\
h&=(7/8,0,3/8,1/8)^T,\\
o&=(1/2,-1/8,3/32)^T.
\end{aligned}
$$

所有数据都在下面这段代码里。两组各三个槽位只是整理输入的方法，不表示三个 token，也没有跨槽位 Attention。最后一个槽位是 padding，标签 `-100` 表示不计入损失。

```python
import torch
import torch.nn.functional as F

torch.set_num_threads(1)
D = torch.float64
X = torch.tensor([
    [[1, 0, 1, 0], [0, 1, 0, 1], [1, 1, 0, 0]],
    [[0, 0, 1, 1], [1, -1, 1, 0], [0, 0, 0, 0]],
], dtype=D).reshape(6, 4)
y = torch.tensor([0, 1, 2, 1, 0, -100])
W1 = torch.tensor([[.5, 0, .25, 0], [0, .5, 0, -.25],
                   [-.25, 0, .5, 0], [0, .25, 0, .5]], dtype=D)
b1 = torch.tensor([.125, -.125, .125, .125], dtype=D)
W2 = torch.tensor([[.5, 0, -.25, .25], [-.25, .5, .25, 0],
                   [0, -.25, .5, .25]], dtype=D)
b2 = torch.tensor([.125, 0, -.125], dtype=D)
A1 = torch.tensor([[.25, -.5, .125, .25]], dtype=D, requires_grad=True)
B1 = torch.zeros((4, 1), dtype=D, requires_grad=True)
A2 = torch.tensor([[.25, 0, -.5, .125], [-.125, .25, .25, -.5]],
                  dtype=D, requires_grad=True)
B2 = torch.zeros((3, 2), dtype=D, requires_grad=True)

def predict():
    h = (X @ W1.T + b1 + 2 * (X @ A1.T) @ B1.T).relu()
    return h @ W2.T + b2 + 1.5 * (h @ A2.T) @ B2.T

logits = predict()                            # [6, 3]
loss = F.cross_entropy(logits, y, ignore_index=-100)
loss.backward()
print("第一条 logits:", logits[0].detach().tolist())
print("初始 loss:", round(loss.item(), 9))
print("两层 A 梯度为零:", bool((A1.grad == 0).all()),
      bool((A2.grad == 0).all()))
print("两层 B 梯度非零:", bool((B1.grad != 0).any()),
      bool((B2.grad != 0).any()))
print("底座参数梯度:", W1.grad, W2.grad)
with torch.no_grad():
    for parameter in (A1, B1, A2, B2):
        parameter -= .05 * parameter.grad
print("一步后 loss:", round(F.cross_entropy(predict(), y).item(), 9))
```

初始 loss 约为 `1.102476239`，LoRA 一步后约为 `1.098485805`。这段代码省略了通用模块封装，让形状和更新位置直接可见；在正式模型里，A/B 应注册为参数，随后核对优化器究竟拿到了哪些参数。

同一底座还有一个全量更新分支，只使用 $W_1,b_1,W_2,b_2$，不挂 adapter。它有 35 个可训练参数；LoRA 分支有 22 个可训练参数，底座 35 个数冻结。两者初始预测相同。Lab53 中同样使用一步 SGD、学习率 0.05，全量分支 loss 约为 `1.089395321`。

这两个一步结果只是更新范围不同的可复查记录。它们不构成微调效果排名，也没有验证集或测试集质量结论。

## 为什么 B 从零开始，A 还能学起来

单层输出对输入的增量是 $sBAx$。先把来自后面的输出梯度写成列向量 $g=\partial L/\partial y$。链式法则给出：

$$
\begin{aligned}
\frac{\partial L}{\partial B}&=s\,g(Ax)^T,\\
\frac{\partial L}{\partial A}&=s\,(B^Tg)x^T,\\
\frac{\partial L}{\partial x}&=W_0^Tg+sA^TB^Tg.
\end{aligned}
$$

每个形状都能对上：第一式是 $k\times r$，第二式是 $r\times d$，最后是长度为 $d$ 的输入梯度。

初始 $B=0$，于是 $\partial L/\partial A=0$。只要 $Ax$ 和上游梯度没有使结果抵消，$\partial L/\partial B$ 可以非零。第一步先改变 B；之后 B 不再为零，A 才可能拿到非零梯度。这不是“训练没启动”。

如果 A、B 都从零开始，两式都为零，在这里只有这条乘积路径的情况下，普通梯度更新会停住。LoRA 论文采用随机 A、零 B；具体实现未必使用同一种随机分布。固定版本的 `loralib.Linear` 用 Kaiming 初始化 A、零初始化 B，而 `Embedding` 的零侧不同。检查目标层的代码，比记一句“LoRA 总是这样初始化”可靠。

本实验用固定分数代替随机 A，让每个人能核算同一组数。正式梯度检查还使用非零 B，再让每个连续变量上下扰动 $10^{-6}$，比较中央差分与解析梯度。两种状态加固定 Dropout 状态，共检查 243 个坐标；[下一章的两个量化状态](./qlora-quantized-base)再检查 92 个。单独的标量实现不用张量矩阵乘法，避免仅把同一公式换个函数名执行两遍。

### 矩阵有梯度，为什么执行一步后数值没变？ {#optimizer-objects}

第一步刚结束，你回到笔记本上方，把“给模型装上 LoRA”那一格又运行了一次。参数总数没变，下一步也能算出梯度。可比较更新前后的 B，里面一个数都没动。刚才的推导能解释新 A 的梯度为零，怎么连有梯度的 B 也停了？

先看下面的第 1 层 Q 投影。留意 B 的两行数值，再把「换矩阵，留旧优化器」切换成「换矩阵，重建优化器」。这两次对照用了完全相同的新矩阵、输入和梯度。试着找出变了的那一项。

<OptimizerObjects />

在这个例子里，优化器保存着一组具体的张量对象。重新安装同名适配器后，模型用的 B 换了，先前建好的优化器仍然保存旧 B。反向传播把梯度写到新 B 上，旧优化器执行更新时却找不到它。

用第 1 层 Q 的 B 验算。我们用没有动量、没有权重衰减的 SGD，学习率是 0.01。新 B 的梯度绝对值最大约为 0.00453。把它交给优化器，最大改动就约为 0.01 × 0.00453 = **0.0000453**。保留旧优化器时，这个值是 **0**。再切到「保留原矩阵」，看看已经更新过一步的 B 如何让 A 也获得梯度。

这次 CPU 实验用随机初始化的两层小模型。每层 Q、K、V、O 四个投影各装一对秩为 8 的矩阵，共 16 个矩阵、6,272 个可训练参数。三组的参数个数一样。能把问题定位出来的是下面这项检查。在普通单模型、单优化器的训练循环里，等模型装好、优化器建好后运行它。

~~~python
registered = {id(p) for group in optimizer.param_groups for p in group["params"]}
missing = [name for name, p in model.named_parameters()
           if p.requires_grad and id(p) not in registered]
print(missing)  # 看哪些可训练张量没交给这个优化器
~~~

这里的 `id` 用来判断两个变量当前是否指向同一对象。只在同一进程、这些对象都还活着时比较。用多个优化器分工时，需要分别核对各自负责的参数。采用分片训练时，应按框架提供的参数映射核对。

<details class="check-question"><summary>重新创建优化器，上一轮学到的东西也会回来吗？</summary>

不会自动恢复。如果原来的适配器已经被替换，新建优化器只能让它拿到现在的矩阵。要从上次中断的地方继续，先找回对应的权重和训练状态，核对训练步数、参数分组与数据位置。再做一步小检查，比较更新前后的张量。可以回看[参数如何登记到模型里](../04-neural-networks/modules-and-parameters)。

本例固定 PEFT 0.11.1、Transformers 4.47.1 和 PyTorch 2.4.1 的 CPU 版。重复挂载同名适配器时，[这一版的处理逻辑](https://github.com/huggingface/peft/blob/v0.11.1/src/peft/tuners/lora/model.py#L213)会进入已有层，再[按名称写入新矩阵](https://github.com/huggingface/peft/blob/v0.11.1/src/peft/tuners/lora/layer.py#L109)。换版本或挂载方式后，应先核对实际参数对象。

</details>

## 冻结 W，不是切断这层的反向传播

看刚才的输入梯度：即使不更新 $W_0$，仍有 $W_0^Tg$。在两层网络里，第二层的底座也是第一层获得梯度的一条重要路径。

用批量写法更容易对应代码。设 $H$ 为六行隐藏向量，$G_2$ 为第二层 logits 的梯度矩阵。有效行的梯度是 `(概率 − onehot) / 5`，padding 行为零。则：

$$
\begin{aligned}
\nabla_{B_2}L&=s_2G_2^T(HA_2^T),\\
\nabla_{A_2}L&=s_2(G_2B_2)^TH,\\
\nabla_HL&=G_2W_2+s_2(G_2B_2)A_2.
\end{aligned}
$$

$G_2$ 是 $6\times3$，所以最后得到 $6\times4$ 的隐藏层梯度。再乘第一层 ReLU 的门，才能向第一层传播。代码里令 `W2.requires_grad=False` 只是不为它累计参数梯度；把整个第二层包进 `torch.no_grad()`，或者把 h `detach()`，会切断所需的计算图。

只看输出，怎么发现这条梯度断了？把第二层拆成底座和旁路。保持两层 B 初始为零，仍让旁路参与求导，只把第二层的底座输出从计算图里分离出来。可以接着用上面的数组做这个对照。上面已经更新过一次，所以这里先把两个 B 归零。

```python
for cut in (False, True):
    u = X.clone().requires_grad_()
    v1 = torch.zeros_like(B1, requires_grad=True)
    v2 = torch.zeros_like(B2, requires_grad=True)
    h = (u @ W1.T + b1 + 2 * (u @ A1.T) @ v1.T).relu()
    base = h @ W2.T + b2
    out = (base.detach() if cut else base) + 1.5 * (h @ A2.T) @ v2.T
    grads = torch.autograd.grad(F.cross_entropy(out, y), (u, v1, v2))
    print(cut, [round(g.abs().max().item(), 6) for g in grads])
```

每列取梯度绝对值的最大值。两次前向的 18 个分数完全相同。不断开时，输入、第一层 B、第二层 B 的三个数是 `0.051169、0.173909、0.105506`。断开后是 `0、0、0.105506`。第二层 B 仍然有梯度，说明只在最后一层查“梯度非零”会漏掉前一层的问题。若第二层 B 已经非零，旁路还能把一部分梯度送回来，这时还要查数值是否正确。

同样，`model.eval()` 是改变 Dropout、BatchNorm 等模块行为，不是冻结参数开关。哪些参数训练，要分别检查 `requires_grad` 和优化器参数组。

## 一个 batch 的平均分母，不会因为用了 LoRA 而改变

本例五条有效记录分成了三条和两条。令两批的平均损失分别是 $L_1,L_2$，整批损失应为：

$$
L=\frac{3L_1+2L_2}{5}.
$$

对应梯度也按这个权重相加。直接算 $(L_1+L_2)/2$ 会给第二批中的每条记录更高权重。

在非零 B 的固定数据上，正确整批 loss 为 `1.097557946`；错误平均得到 `1.087417740`，两者梯度的最大绝对差约为 `0.03813`。损失看上去更低，原因只是改了计算口径。Lab 先返回 loss 总和与有效数，再统一除分母。

## alpha、目标层和 Dropout，都在改变适配方式

$s=\alpha/r$ 决定增量分支的缩放。先固定同一组 A、零 B，只改变 s，则初始增量始终为零，预测不变，但 B 梯度与 s 成正比。

如果只做普通 SGD 的第一步，$B_{\rm new}=-\eta\nabla_B L$ 本身带一个 s；把它代回 $sB_{\rm new}A$ 又乘一次 s。因此在这个特定起点，第一步合并增量与 $s^2$ 成正比。这不意味着任意训练过程都能用“学习率乘 $s^2$”替代：A 会变化，Adam 的归一化也不同，改变 r 还会改变参数形状和初始化。

回到第一层，保持 A 和学习率不变。把两层的缩放都减半、保持原值、加倍，第一步更新后的第一层 $s_1B_1A_1$ 中，绝对值最大的元素依次约为 0.002174、0.008695、0.034782。先用未舍入的值比较，它们的比例是 $1:4:16$。这里比的是权重改动的大小，经过 ReLU 和第二层后，不能照这个比例推断损失会降多少。

实际模型也要选**目标模块**，也就是在哪些矩阵旁边加 adapter。只改 Q/V、改全部 Q/K/V/O、再加 FFN，参数量和可调整的函数范围都不同。不要按名字猜所有模型的形状：

| 情况 | 需要先核对什么 |
|---|---|
| Q/K/V 合在一个线性层 | 输出的哪些行对应 Q、K、V，是否支持只选部分行 |
| GQA | K/V 的输出维度通常小于 Q，不能按四个方阵计数 |
| 权重绑定 | 两处使用是否指向同一个参数，避免重复统计或破坏共享 |
| bias、词表、输出头 | 是否冻结、是否额外保存，不从“LoRA”名称推断 |

例如 Q 为 $8\times8$，K/V 各 $4\times8$，O 为 $8\times8$，四处都取 $r=2$，adapter 参数分别为 32、24、24、32，总计 112。Lab 采用精确模块名，不存在的目标和重复目标直接报错；真实库的后缀或正则匹配规则还要按版本核对。

LoRA Dropout 通常作用于 adapter 的输入：

$$
y=W_0x+b+sBA\,\operatorname{Dropout}(x).
$$

本例训练时丢弃率为 $p=0.25$，保留下来的输入乘 $1/(1-p)=4/3$。底座路径仍用原 x。第二层同理：只对进入第二层 adapter 的 h 做 Dropout。

反向传播要用同一张掩码。做差分时若每次扰动都重新抽掩码，测到的变化混入了随机性，不能再拿它核导数。Lab 固定 seed 和实际掩码，再检查梯度。

### 写了七个目标，为什么只改了两类？ {#matched-projections}

想给 Q、K、V、O 以及前馈网络的门、上行、下行投影都加上低秩分支。你把下面这张名单交给三个模型，三个都能完成包装。要是只检查有没有报错，会漏掉什么？

```python
targets = ["q_proj", "k_proj", "v_proj", "o_proj",
           "gate_proj", "up_proj", "down_proj"]
```

同样取秩 8，在 Transformers 4.57.3 建立的结构上用 PEFT 0.17.1 实际挂接，逐层核对新增的矩阵形状。下表只检查结构和参数数目。

| 模型与权重目录 | 每层命中的种类 | 总共多少处 | 新增可训练参数 |
| --- | ---: | ---: | ---: |
| [Phi-3 mini](https://huggingface.co/microsoft/Phi-3-mini-4k-instruct/blob/f39ac1d28e925b323eae81227eaba4464caced4e/model.safetensors.index.json) | 2 | 64 | 4,456,448 |
| [Yi-6B-Chat](https://huggingface.co/01-ai/Yi-6B-Chat/blob/2dbf63b0cb7bc493c0243502c6e6111a36e3a093/model.safetensors.index.json) | 7 | 224 | 18,153,472 |
| [MiniCPM5-1B](https://huggingface.co/openbmb/MiniCPM5-1B/blob/ac83f813ba7da263c51a9f3ec37c2072597e54af/model.safetensors.index.json) | 7 | 168 | 5,603,328 |

Phi-3 把 Q、K、V 合在一块 `qkv_proj`，又把门和上行投影合成 `gate_up_proj`。[这一版的匹配规则](https://github.com/huggingface/peft/blob/v0.17.1/src/peft/tuners/tuners_utils.py#L1224-L1261)按完整名称或点号分隔的末段检查名单。于是只剩 `o_proj` 和 `down_proj`。32 层，每层两处。前者输入输出都是 3,072，后者从 8,192 到 3,072。用 32 × 8 × [(3,072 + 3,072) + (8,192 + 3,072)] 可以复算表中第一行。

::: details 如果只写错一个名字，库会不会提醒？
把 Yi 的 `q_proj` 换成 `q_attn`，其他六项不动。实际仍能包装，但只命中 192 处，剩下 16,056,320 个可训练参数。少了 32 份 Q 投影，每份少 8 × (4,096 + 4,096) 个数。再删掉那六个可用名字，只留 `q_attn`，才会因为一个也没找到而报错。

在开始训练前，逐类列出命中的完整路径、层数、A 和 B 的形状。若要改动融合投影中的一部分，还要先弄清哪些行属于哪一路。直接把整个融合模块加入名单，会让多路都能被更新。
:::

### 三路投影共用一个 A，少了多少参数？ {#packed-input-rank}

假设手里只有一次训练留下的模型结构和参数总数。怎么检查这两个记录能不能对上？打开[百川微调 Notebook 的保存结果](https://github.com/datawhalechina/self-llm/blob/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/BaiChuan/04-Baichuan2-7B-chat%20Lora%20%E5%BE%AE%E8%B0%83.ipynb)，从第一个标题格算起，第 13 格列出模型结构，第 17 格给出秩和目标。先遮住第 19 格的总数，试着自己算一遍。

这里有 32 层，秩取 8。按[该版 PEFT 的线性层写法](https://github.com/huggingface/peft/blob/v0.4.0/src/peft/tuners/lora.py#L631-L632)，每个命中的线性层各有一对不带偏置的小矩阵。先算一层。

| 改哪一处 | 输入维数 → 输出维数 | 新增参数 |
| --- | --- | ---: |
| 三路合在一起的 W_pack | 4096 → 12288 | 131,072 |
| 注意力输出投影 | 4096 → 4096 | 65,536 |
| 前馈网络的门、上行、下行 | 两次 4096 → 11008，一次反向 | 3 × 120,832 |

每层合计 559,104，乘 32 得到 **17,891,328**，与第 19 格留下的可训练参数数目相同。这个对照只用到形状和配置，无法据此判断训练效果。

再做一次假设。把第一行换成三个独立的 $4096\to4096$ 投影，分别加秩 8 的分支。三个 $B$ 的总行数仍是 12288，变化在输入一侧。原来三路共用 $A$ 算出的八个数，现在各自选八个数。每层多两份 $8\times4096$ 的 $A$，全模型多 $2\times8\times4096\times32=2{,}097{,}152$ 个参数。

为什么这还会改变能学到什么？把输入缩成两个数，秩缩成 1。如果第一路只需要第一个数，第二路只需要第二个数，两路可以分别用 $[1,0]$ 和 $[0,1]$。若只能共用一个 $A$，两个输出都只能是同一个数的倍数，没法对所有输入同时完成这两件事。

## 推理时能合并，但保存时要知道自己保存了什么

关闭 Dropout 后：

$$
W_0x+sBAx=(W_0+sBA)x.
$$

于是可以把增量合进原矩阵，推理时不必保留两次小矩阵乘法。在本例中两层都合并后，六条输出与未合并分支一致。训练态使用本例保存的 Dropout 掩码时，与上述推理合并矩阵的差异约为 `0.03111`。若只看一张固定掩码，把它写成对角矩阵 $D$，这一层可以合并为 $W_0+sBAD$。但本例各行的掩码不同，训练时还会重新抽取，不能直接用同一张推理矩阵 $W_0+sBA$ 代表所有这些输出。

保存时至少分清三种东西：

| 产物 | 包含什么 | 加载时需要什么 |
|---|---|---|
| adapter-only | A/B、目标层、rank、alpha、bias 策略等 | 完全对应的原底座及其版本 |
| 完整未合并状态 | 底座和 adapter 都在 | 按未合并结构重建 |
| 已合并推理状态 | 底座已加上增量 | 不再叠加同一份 adapter |

只存 A/B，并不能说明它们应接到哪个底座。Lab 用底座数值的 SHA256 指纹检查，故意换掉一个权重会拒绝加载。已合并状态再加载同一 adapter，则会重复加增量，也直接拒绝。

adapter 文件通常也不包含完整续训所需的优化器、调度器、RNG 和数据位置。Lab53 只有一步 SGD，因此只检查新对象能否重建相同前向，以及独立 Dropout 随机状态能否恢复下一张掩码；完整训练恢复沿用前面检查点章节的要求。

### 换一个新对象，增量还会再加一次吗 {#reload-once}

把输入写成 $x=(1,2)^\top$，原来的一行权重是 $W_0=(2,3)$，得到 $2\times1+3\times2=8$。加一条秩为 1 的旁路，取 $A=(1,-1)$、$B=(2)$、缩放系数 1。先算 $Ax=1-2=-1$，再乘 2，旁路贡献 $-2$。现在输出是 6。

把旁路并入原矩阵，权重变成 $(2,3)+(2,-2)=(4,1)$。新对象只用这一行，输出仍为 6。若保存时把已经合并的权重和原有的 $A,B$ 都写进去，加载器又默认打开旁路，就会在 6 上再加一次 $-2$，输出变成 4。原对象可以用一个布尔值记住自己合并过，重新加载时这个值却未必还在。检查保存格式，最好关掉原对象再从文件重建一次。

[下载标签与权重恢复练习](/labs/shift-reload/shift-reload.zip)，在含 `labs` 的解压目录运行。默认只用 Python 3.10 及以上版本的标准库。

~~~sh
python labs/53-low-rank-adaptation/verify_boundaries.py --scale 1
~~~

读 `adapter` 下面的 `separate`、`restored`、`duplicated`，分别对应保留旁路、只用合并权重和重复叠加。先猜把缩放系数改为 0 会发生什么，再试 2。系数为 0 时三种输出都是 8，这样的输入检查不出重复加载。系数为 2 时应依次得到 4、4、0。

已有本书 PyTorch 环境时，加 `--labs` 可用 Lab53 的两层非零增量再验一次。程序把部署记录序列化后读回，比较最终输出和第一层激活前的值，还会故意请求在合并权重上再加适配器。`duplicate_refused` 为真表示这项错误请求被拒绝。同一包还可以检查[回答的第一项由哪一格预测](./chat-templates-and-labels#lost-target)。

## 运行并读报告

在项目根目录、已有本书 Python 环境中运行：

```bash
python -X utf8 labs/53-low-rank-adaptation/check_examples.py
python -X utf8 labs/53-low-rank-adaptation/adaptation.py --output-dir my-runs/lab53
python -X utf8 labs/53-low-rank-adaptation/verify_saved.py --report my-runs/lab53/report.json
```

目标目录必须不存在。不传 `--output-dir` 时只打印结果。`gradient_cases` 保存梯度与差分；`steps` 保存一次更新的前后值；`microbatch` 保存分母反例；`artifacts` 保存三种教学格式。这个 JSON 格式不兼容 PEFT 或 bitsandbytes，不应拿去加载实际大模型。

如果 A 第一轮没变，先看 B 是否为零；如果 B 也没有梯度，检查是否误用 `no_grad`、漏进优化器或把 A 也设零。若合并前后不同，先检查 Dropout 模式、矩阵转置、alpha/r，以及是否加了两遍；浮点误差要用合理容差判断，不把每次 merge/unmerge 当作逐位可逆操作。

LoRA 原论文在所选模型与任务上展示了低秩增量的实用性，也分析了目标矩阵和秩的选择。那些实验支持的是给定条件下的结果，不证明所有新领域只需很小的 r。数据、目标模块、训练预算和评测任务仍决定这种约束是否够用。

## 练习

### 1. 小矩阵一定省参数吗

原矩阵 $3\times4$。分别取 $r=1,2$，adapter 有多少参数？底座冻结后，存储中的总矩阵参数又是多少？不计 bias。

<details><summary>查看解答</summary>

adapter 有 $r(3+4)=7r$ 个数，分别为 7 和 14。底座 12 个数没有消失，合并前总矩阵参数分别为 19 和 26。只有可训练部分降到了 7 或变成了 14；后者比全量训练原矩阵还多 2 个数。能否节省优化器状态、是否值得，还要看实际维度与部署方式。

</details>

### 2. 第一行的损失梯度

第一行 logits 为 $(1/2,-1/8,3/32)$，标签为 0，全批有效目标数为 5。写出它对第一个 logit 的梯度。如果 padding 错误计入分母，会发生什么？

<details><summary>查看解答</summary>

令 $Z=e^{1/2}+e^{-1/8}+e^{3/32}$，则 $p_0=e^{1/2}/Z$，梯度为 $(p_0-1)/5$。其他两项为 $p_1/5,p_2/5$。若损失仍只累加五行，却除以六，所有有效行梯度都缩小为正确值的 $5/6$；这并没有增加一个真实训练目标。

</details>

### 3. 两个矩阵为什么不能都设零

用 $dB=s\,g(Ax)^T$ 和 $dA=s(B^Tg)x^T$ 解释零 B、非零 A，以及双零的区别。

<details><summary>查看解答</summary>

零 B 使 dA 为零，但非零 A 可能让 Ax 非零，所以 dB 仍可非零。更新 B 后，后续步骤的 dA 才可能出现。双零时 Ax、$B^Tg$ 都为零，两个梯度一起为零，当前这条双线性增量路径无法靠普通梯度更新启动。非零 A 也不保证每条样本的 dB 非零，梯度可能为零或在 batch 中抵消。

</details>

### 4. 冻结第二层，第一层还能训练吗

有人为节省计算，把第二层前向整体放进 `torch.no_grad()`，说 W2 已经冻结所以没有影响。问题在哪里？

<details><summary>查看解答</summary>

冻结参数表示不计算或保存 W2 的参数梯度，不表示输出对输入 h 没有导数。正常情况下，$\nabla_H L$ 包含 $G_2W_2$，还可能包含第二层 adapter 的贡献。整体 `no_grad()` 会切断这些路径，第一层无法从分类损失获得所需梯度。应冻结 W2 的 `requires_grad`，保留从 h 到输出的计算图。

</details>

### 5. 两个微批的平均

两批分别有 3 和 2 个有效目标，平均 loss 为 1.2 和 0.8。正确整批 loss 与错误的平均各是多少？

<details><summary>查看解答</summary>

正确值是 $(3\times1.2+2\times0.8)/5=1.04$；直接平均为 1.0。错误平均给第二批每条样本的权重 $1/4$，第一批每条为 $1/6$；正确权重都为 $1/5$。梯度累积应累加 loss 总和后统一除有效目标数，或给两个均值分别乘 $3/5,2/5$。

</details>

### 6. 同一份 adapter 被加了几次

假设推理矩阵已经保存为 $W_m=W_0+sBA$。加载后又应用一次同样 adapter，关闭 Dropout，输出是什么？若还开着 Dropout，能直接用一个固定矩阵代表训练前向吗？

<details><summary>查看解答</summary>

再次应用会得到 $W_0x+2sBAx+b$，重复叠加了改动。应保存并检查 merged 状态，或回到原底座再加载 adapter。训练态 Dropout 掩码随前向变化，一般不能用同一个固定的 $W_0+sBA$ 代表每一次训练输出；推理关闭 Dropout 后才适用本章的合并等式。

</details>
