---
id: course-training-precision
title: 把数存得更短，更新为什么还能积起来
description: 从一个被舍入吞掉的小更新开始，分清浮点范围与间距、参数与算子精度，再把缩放、累积、裁剪、跳步和恢复连成一次更新。
kind: course
part: 第十二编 · 训练系统与资源核算
order: 1205
prerequisites:
  - id: course-moving-training-to-gpu
    title: 把同一训练任务搬到GPU：设备、精度、分母和计时
    link: /zh-cn/course/07-first-training/moving-training-to-gpu
  - id: course-training-memory-lifecycle
    title: 为什么能加载，却不能完成一次更新
    link: /zh-cn/course/12-training-systems/training-memory-lifecycle
  - id: course-training-profiling
    title: 一次更新慢在哪里，怎样把时间量清楚
    link: /zh-cn/course/12-training-systems/training-profiling
related:
  - course-compute-and-bandwidth
  - course-architecture-budgets
  - course-rl-resource-costs
goals:
  - 用浮点数间距解释非零更新为什么仍可能消失
  - 区分参数存储、算子输入、乘加累积、输出、梯度与优化器状态
  - 按同一个有效目标分母完成缩放、累积、反缩放和裁剪
  - 说明跳过优化器更新时哪些计数和状态仍会改变
  - 为精度对照和中断恢复写明设备、状态与比较条件
code: labs/32-training-upgrade/training_upgrade.py
sources:
  - title: Mixed Precision Training
    url: https://arxiv.org/abs/1710.03740v3
    version: v3，2018-02-15；FP32主权重、FP16工作副本、loss scaling与累加精度的历史方案
  - title: PyTorch Automatic Mixed Precision
    url: https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/amp.md
    version: v2.8.0，固定算子规则与autocast/GradScaler实现
  - title: PyTorch AMP examples
    url: https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/notes/amp_examples.rst
    version: v2.8.0；普通更新、反缩放后裁剪、累积与多个optimizer
  - title: BFloat16 semantics
    url: https://cloud.google.com/blog/products/ai-machine-learning/bfloat16-the-secret-to-high-performance-on-cloud-tpus
    version: 2019-08-23；采用格式字段与范围说明，不采用TPU性能数字
  - title: PyTorch CUDA precision controls
    url: https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/notes/cuda.rst
    version: v2.8.0；TF32与低精度中间归约相关范围
  - title: PyTorch CUDA AMP kernels
    url: https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/aten/src/ATen/native/cuda/AmpKernels.cu
    version: v2.8.0；反缩放前的非有限值检查与乘法顺序
---



<script setup>
import SmallUpdates from '../../../.vitepress/theme/components/SmallUpdates.vue'
</script>

# 把数存得更短，更新为什么还能积起来

学习助手的一次反向已经算完。某个权重是 1，梯度不为零，学习率也不为零。你执行更新，再打印这个权重，结果还是 1。

这不一定是忘了调用 `optimizer.step()`。还有一种可能：这次更新太小，写回参数时被舍入掉了。

可训练配置又常写“FP16”或“BF16”，模型照样能学。细小的更新怎么留下来？把参数改成半精度、打开 autocast、使用 loss scaling，是不是同一件事？

先在纸上算清这一个权重，再回到矩阵、梯度和保存文件。这里的“小数位”指二进制位，不是屏幕打印了几位十进制数字。

下载[第十二编训练系统实验包](/labs/training-systems/training-systems.zip)，从解压后包含 `labs` 的目录运行。Lab68 的两条路径都用 CPU FP64，只改变是否重算。第七编 [Lab32](/zh-cn/course/07-first-training/moving-training-to-gpu) 的 CPU 路径用 FP32，另有 CUDA BF16 选项。要观察精度的影响，不能直接拿这两个实验的结果相减。

## 1. 同样占两字节，能表示的数并不一样

先想十进制科学计数法：$1.234\times10^5$。前面的有效数字决定这一片范围里能分得多细，后面的指数决定小数点能移动多远。二进制浮点数也把位数分给这两件事。

对于正常范围内的二进制浮点数，可以写成：

$$
x=(-1)^s\left(1+\frac{f}{2^m}\right)2^e.
$$

这里 $s$ 是符号位，0 表示正，1 表示负；$m$ 是存储的小数位数；$f$ 是这些位代表的整数，范围为 0 至 $2^m-1$；$e$ 是二进制指数，已经减去了编码使用的偏移量。

括号里的 1 没有单独占一个小数位。因此，FP16 虽然存了 10 位小数部分，正常数有 11 位有效二进制精度。零、特别小的次正规数、无穷大和 NaN 使用特殊编码，不直接套上式。

| 格式 | 总位数 | 符号位 | 指数位 | 存储的小数部分 | 正常数的有效二进制位数 |
| --- | ---: | ---: | ---: | ---: | ---: |
| FP32 | 32 | 1 | 8 | 23 | 24 |
| FP16 | 16 | 1 | 5 | 10 | 11 |
| BF16 | 16 | 1 | 8 | 7 | 8 |

FP16 和 BF16 都占 2 字节，分配方法不同。FP16 在有限的范围里分得较细；BF16 给指数留了更多位置，能覆盖的数量级与 FP32 相近，但同一数量级里分得更粗。这不是把三个名字按“谁更先进”排队。[FP32/FP16 字段说明](https://developer.nvidia.com/blog/mixed-precision-programming-cuda-8/)、[BF16 字段说明](https://cloud.google.com/blog/products/ai-machine-learning/bfloat16-the-secret-to-high-performance-on-cloud-tpus)

把范围缩到 $[1,2)$，此时 $e=0$。$f$ 每增加 1，数值就增加 $2^{-m}$。所以这一段相邻数的间距是：

$$
\begin{aligned}
\Delta_{\mathrm{FP32}}&=2^{-23},\\
\Delta_{\mathrm{FP16}}&=2^{-10},\\
\Delta_{\mathrm{BF16}}&=2^{-7}.
\end{aligned}
$$

$\Delta$ 是这一段相邻可表示数的距离。到了 $[2,4)$，距离扩大一倍；往 $[1/2,1)$ 走，距离缩小一半，并非处处相同。

因此，指数一样宽，不等于保存小变化的能力一样。范围问数会不会装不下，细度问相近的数还能不能区分。

### 1.1 太大、太小与太接近，是三种麻烦

FP16 最大有限正数是 65504，最小正常正数是 $2^{-14}$。再往零靠近，还有一段间距固定的次正规数，最小正次正规数为 $2^{-24}$。这些范围不是说“低于最小正常数立刻都变零”。

本章纸面例子采用**就近舍入，恰好在中间时取最低有效位为偶数的那个值**，也称就近偶数舍入，并假定支持渐进下溢。零与 $2^{-24}$ 的中点为 $2^{-25}$：小于这个中点的正数舍入为零；恰好在中点也取零；稍高于中点则可能舍入到 $2^{-24}$。具体设备和算子若把次正规数直接归零，边界又不同。

现在能区分三个现象：

- **溢出**：结果大到超出有限范围，可能变成 `inf`，后续运算还可能产生 `NaN`。
- **下溢**：很小的结果进入次正规范围，甚至被舍入或直接处理成零。
- **更新被舍入吞掉**：更新本身能够表示，但加到一个更大的参数上时，结果仍被舍入回原参数。

下面的更新能被 FP16 表示，却可能一次也留不住。

## 2. 为什么更新八次，参数还能一直是 1

设权重 $w$ 起初为 1，每次都要减去同一个量：

$$
\delta=2^{-13}.
$$

$\delta$ 是固定更新量，可看成学习率乘梯度。这里让八次更新相同，只研究舍入，不模拟真实训练的梯度变化。

1 下方最近的 FP16 数是 $1-2^{-11}$。为什么不是上一节的 $1-2^{-10}$？因为 1 的下方落在 $[1/2,1)$，那一段的间距是 $2^{-11}$。两者中点为 $1-2^{-12}$。

本次只减 $2^{-13}$，还没有跨过中点。因此：

$$
\operatorname{round}_{16}(1-2^{-13})=1.
$$

$\operatorname{round}_{16}$ 表示按前面约定舍入成 FP16。若每次都从已舍入的参数继续更新：

$$
w_{t+1}=\operatorname{round}_{16}(w_t-\delta),
\qquad w_0=1,
$$

那么每一步都从 1 开始，又回到 1。重复八次依旧如此：前一次扔掉的部分没有保存，下一次接不上它。

### 2.1 给小更新留一本更细的账

如果把持续接收更新的参数保存在 FP32，另在需要低精度计算时生成一个 FP16 工作副本，可以写成：

$$
\begin{aligned}
u_{t+1}&=\operatorname{round}_{32}(u_t-\delta),\\
w_{t+1}^{(16)}&=\operatorname{round}_{16}(u_{t+1}).
\end{aligned}
$$

$u$ 是接收更新的 FP32 参数，常称**主权重**；$w^{(16)}$ 是送去低精度计算的副本。在本例这八次减法中，FP32 可以准确保存这些二进制分数。八步后：

$$
u_8=1-8\times2^{-13}=1-2^{-10}.
$$

这个变化也能写进 FP16 副本。每次必须持续更新 $u$；将舍入后的 $w^{(16)}$ 转回 FP32，找不回已丢掉的细节。

这是《Mixed Precision Training》保留 FP32 主权重的一个理由。它要持续接收更新，不能只在训练开始时备份一次。[论文第 3 页与图 1](https://arxiv.org/abs/1710.03740v3)

但它没有消除所有误差。前向如果使用 FP16 工作副本，仍然只看到舍入后的数；这一轮算出的梯度也可能与全 FP32 路径不同。保留主权重解决的是“更新如何累计”，不是让低精度前向突然等于高精度前向。

### 2.2 副本第一次离开 1，是第二步还是第三步？

把 $2^{-13}$ 叫作一份。向下走，两个相邻 FP16 数相隔四份。我们从 1 所在的第 0 格开始数。甲每步写回低精度参数，乙保留 FP32 主权重，再把它抄进低精度副本。

先保持“FP16、减去、1 份”。按第 2 步，再按第 3 步。乙的主权重一直在变，副本却要等到第 3 步才变。第 2 步正好在第 0 格与第 1 格中间，取偶数格，仍然是 1。

<SmallUpdates />

再试第 6 步。主权重又在中点，这次夹在第 1 格和第 2 格之间。副本取第 2 格，一下写出减去八份的结果。到第 7 步，乙究竟从减去六份还是减去八份的位置继续？看中间那一行就能回答。

把方向换成“加上”。从 1 向上，FP16 的间距变成八份，副本第一次变化推迟到第 5 步。还可以改成 BF16、减去、每步 4 份，看看第 4 步和第 5 步之间发生了什么。这里每次点选都从初值 1 重新推算到所选步数。

### 2.3 存两个版本，不一定更省权重空间

一份 FP32 权重需要每参数 4 字节；如果同时保留 FP32 主权重与 FP16 工作权重，单算这两项就是：

$$
4+2=6\ \text{byte/参数}.
$$

权重项反而增加了。混合精度可能减少的是大量激活、某些中间结果与搬运量，并可能使用不同的计算单元。总峰值是否下降，要回到[内存生命周期](/zh-cn/course/12-training-systems/training-memory-lifecycle)按对象和阶段核算，不能把“工作张量两字节”直接翻译成“全部训练内存减半”。

下面的 PyTorch autocast 并不自动采用这套“两份参数”结构，要看参数实际怎样创建和更新。

## 3. 矩阵乘里面，也不只有一种精度

学习助手的线性层做一次矩阵乘。先挑其中一个输出元素，它是许多乘积的和：

$$
y=\sum_{i=1}^{K}a_i b_i.
$$

$a_i$ 和 $b_i$ 是配对输入，$K$ 是内积长度。算完这一行前，程序要不断累加。即使输入用低精度存，累加器也可以用更高精度，再在最后按输出格式存回去。

输入存储、乘法路径、中间累积、输出存储要分别问。只查看 `y.dtype`，无法回答前面三件事。

历史混合精度论文使用 FP16 输入乘积、FP32 累积，再按需要转成 FP16 输出；部分大归约也采用更高精度。这个安排让“每次加到较大的部分和上”时不那么容易损失小项。它不能恢复输入先前已经舍入掉的细节，也不是所有现代内核都必须使用的唯一合同。[论文第 5 页，§3.3](https://arxiv.org/abs/1710.03740v3)

### 3.1 交换加法顺序，结果为什么能变

实数中加法满足结合律，浮点加法每一步却可能舍入。仍以 FP16、就近偶数舍入为条件，比较这两种计算次序：

$$
\begin{aligned}
(1+2^{-11})-1&\ \longrightarrow\ 0,\\
1+(2^{-11}-1)&\ \longrightarrow\ 2^{-11}.
\end{aligned}
$$

第一行先算 $1+2^{-11}$。它恰好处在 1 与 $1+2^{-10}$ 的中点，舍入回 1，再减 1 得到 0。第二行先算 $-1+2^{-11}$，这个数可以表示，再加 1 留下 $2^{-11}$。两行在实数里都是同一个答案，在所选逐步舍入条件下却不同。

分块、并行归约和融合操作都可能改变计算次序。数学目标相同，不能直接推出不同设备或内核的结果逐位相同。

PyTorch 2.8 的 CUDA 文档还提醒，部分 FP16/BF16 矩阵乘可能使用低精度的中间归约。准确性需求高时，要核采用内核与相关配置，而不是看到“FP32 累积”四个字就认定全部部分和始终以 FP32 保存。本章不把这些开关作为默认调参菜单；先看哪里出现误差，再对对应路径做有条件的比较。[固定版本的低精度归约说明](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/notes/cuda.rst#L148-L204)

## 4. autocast 选运算精度，参数仍由你管理

回到 [Lab32](/zh-cn/course/07-first-training/moving-training-to-gpu)。模型创建后保持 FP32，设备迁移只改变位置。GPU 的 BF16 路径把前向放进 autocast，参数对象并未统一改成 BF16。

这一方案可以按下面几行理解：

| 位置 | Lab32 对应做法 | 从这里能知道什么 |
| --- | --- | --- |
| 常驻参数 | 创建后 `.float()`，再搬到设备 | 原参数保持 FP32 |
| 线性层等前向操作 | CUDA BF16 autocast | 符合规则的操作可以采用 BF16 |
| 注意力 scores 与 softmax | 子域关闭 autocast，q/k 显式转 FP32 | 这一子域主动保留 FP32 路径 |
| 交叉熵输入 | `logits.float()`，按有效标签求和 | 损失计算收到 FP32 logits |
| 反向 | 放在 autocast 上下文外 | 按前向对应的计算图回传，不代表所有中间梯度都是 FP32 |
| 叶参数 `.grad` | 对应 FP32 参数 | 不要把它与低精度中间梯度混称 |

`autocast` 会按设备与算子规则决定适用精度。`GradScaler` 负责后面要讲的梯度缩放。两者是可分开使用的组件，不是同一个开关。[PyTorch 2.8 AMP 说明](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/amp.md)

### 4.1 一段上下文，不等于里面所有操作都降精度

下面是**局部调用片段**：PyTorch 2.8，已 `import torch`，要求支持相应操作的 CUDA 环境。已有 `model` 的参数为 FP32，`ids`、`positions`、`labels` 是同设备整数张量；模型返回 `[B,T,V]` logits，标签为 `[B,T]`，忽略位置为 -100。片段不负责创建模型、数据或 optimizer，也没有给 Lab32 增加 FP16 入口。

```python
with torch.amp.autocast("cuda", dtype=torch.float16):
    logits = model(ids, positions)
    loss_sum = torch.nn.functional.cross_entropy(
        logits.float().flatten(0, 1),
        labels.flatten(),
        ignore_index=-100,
        reduction="sum",
    )
```

`B` 是批量，`T` 是时间位置数，`V` 是词表大小。这里先求总损失，后面再除完整更新的真实有效目标数；不要在每份长短不同的 microbatch 上各取平均后直接平均它们。

CUDA autocast 对矩阵乘、线性层与交叉熵等采用不同规则。原地操作、带 `out=` 的调用、显式指定 dtype 的操作，也不能简单套用“会自动转成低精度”。具体以固定版本算子表为准。离开上下文后，已经产生的低精度 tensor 不会自动转回 FP32。[算子资格与 CUDA 规则](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/amp.md#L157-L310)

若确实想让某一段保持 FP32，需同时禁用该子域的 autocast，并转换从外层传进来的低精度输入。只写 `.float()`，然后继续让自动转换规则接管下一次矩阵乘，可能又被转下去。

Lab32 的 scores 子域就是这种做法。更换 fused attention 后，应重新看其精度合同。

### 4.2 BF16 不是“精度更差，所以必然更难训练”

BF16 在 1 附近的间距比 FP16 大，但指数范围宽得多。对经常遇到很大或很小中间量的计算，避免范围不足可能比多留几位小数更要紧。对另外一些计算，舍入误差又可能更重要。还要结合 FP32 参数、累加和归约的位置判断。

BF16 路径常常不需要像 FP16 那样依靠 loss scaling 缓解小梯度范围问题，仍需检查稳定性。反过来，BF16 模型改成 FP16，也不保证调小 scale 就能训练。[AMP 的范围提醒](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/amp.md#L113-L155)

CPU 与 CUDA 的 autocast 支持和算子表不同。CPU 上能创建某种 dtype，不能证明它在所有 CPU 操作上都可用，更不能证明与 CUDA 同速。Lab32 的 CPU 路径明确使用 FP32；它的 BF16 入口只针对满足条件的 CUDA 设备。照着它的命令切到 `fp16` 会被拒绝，因为原实验没有实现这条路径。

## 5. 小梯度要在消失之前放大

FP32 主权重让小更新有地方累积，但如果梯度在到达参数之前已经变成零，主权重收到的也只是零。

假设某条低精度反向路径要产生一个 $2^{-26}$ 量级的梯度。在前面约定的 FP16 舍入条件下，它会舍入成零。先保存成零，再乘 8，仍然是零。

另一种办法是在反向开始之前，把 loss 乘以正数 $S$。本步把 $S$ 看成与参数无关的常量，则：

$$
\widetilde L=SL,
\qquad
\nabla_\theta\widetilde L=S\nabla_\theta L.
$$

$L$ 是原损失，$\widetilde L$ 是缩放后的损失，$\theta$ 是参数，$\nabla_\theta$ 表示对参数求梯度。反向传播的上游信号先乘 $S$，下游贡献也随之放大。

例如选 $S=8$，理想对应贡献就成为 $2^{-23}$，能落在 FP16 可表示范围内。等梯度到达适当的高精度存储后，再除以 8，恢复原来的量级。这个纸面例子说明缩放发生的位置，不保证实际网络每条中间路径都恰好按这一个数运行。

**loss scaling，损失缩放**，就由这两个配套动作构成：反向前乘，更新前除。少做后一步，会把优化器收到的梯度幅度也改掉；对 Adam 等优化器，更不能简单说“这就等于把学习率调大同样倍数”。

缩放因子不是越大越好。它帮助小梯度离开零附近，也会把大梯度推向上界。若某些梯度变成 inf/NaN，继续把它们喂给优化器，参数和历史状态都可能被污染。

### 5.1 GradScaler 怎么处理这次更新

PyTorch 2.8 中，普通 optimizer 路径可以按下面的状态顺序理解：

    缩放损失 → 反向与累积 → 反缩放并记录非有限值
                           ↓
                已记录非有限值：跳过optimizer.step
                未记录非有限值：调用optimizer.step
                           ↓
                    更新下一次的scale

`scaler.unscale_(optimizer)` 对这个 optimizer 的梯度反缩放，并记录检查时发现的 inf/NaN。若没有显式调用它，普通 `scaler.step(optimizer)` 会先代做；若已经反缩放，就不会再除一次。这里的记录不等于“之后所有梯度都一定有限”，下一节会把检查时刻说清楚。

`scaler.update()` 再根据本轮记录调整 S。正常动态策略遇到非有限值时缩小 S；连续一定次数没有触发跳过后，可以增大 S。增长间隔是次数，增长和回退因子是倍率，不能把它们混成学习率。默认值与状态字段由固定版本实现定义；不是原始 FP16 论文已经给出的现代 API。[GradScaler 实现](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/amp/grad_scaler.py#L53-L157)

scale 也不保证始终至少为 1。有些模型的数值范围本来就不适合 FP16，scale 持续下降可能是排查信号，不能靠把它硬限在 1 以上解决。

两处细节会影响代码：

第一，`scaler.step()` 返回 optimizer 自己的返回值。常见 optimizer 成功调用后也返回 `None`；因此不能用“返回值不是 None”判断更新成功。

第二，显式 `unscale_` 已经记录了非有限值，普通 step 会用这个记录。如果在它之后自定义修改梯度、重新引入 NaN，不能指望 step 必定再扫描一遍。检查发生的时刻要与梯度修改的时刻对上。[反缩放与 step 状态机](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/amp/grad_scaler.py#L291-L469)

本章这条顺序限定普通 optimizer；某些 fused 或自定义 optimizer 接收缩放和非有限值信息后自行决定更新，不能照搬“Python step 函数被调用了，所以参数一定更新”这个判断。

## 6. 缩放、累积和裁剪，要按什么顺序放

学习助手的一次更新可能分成多份 microbatch。设第 $j$ 份有 $n_j$ 个有效目标，总损失为 $H_j$，整次更新的有效目标数是：

$$
N=\sum_j n_j.
$$

要优化这些目标的平均损失，应把各份总损失除以同一个 $N$：

$$
L=\frac{\sum_j H_j}{N},
\qquad
g=\sum_j\nabla_\theta\frac{H_j}{N}.
$$

$g$ 是整次更新的平均梯度。保持同一个缩放因子 $S$，依次反向 $S H_j/N$，最后累积得到 $Sg$，再统一除以 S，就能还原这个目标对应的梯度。这里先谈精确算术的关系，实际累加还有舍入。

如果第一份用 $S_1$，第二份换成 $S_2$，保存下来的是两种不同倍率的贡献。最后只除一个 S 就无法统一还原。因此，一个完整累积窗口内保持 S 不变；完成所有 microbatch 后才 unscale、step 和 update，不能逐份推进 scaler。[官方累积合同](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/notes/amp_examples.rst#L114-L155)

### 6.1 先裁剪还是先反缩放，差别可以很大

原梯度取 $g=(3,4)$，二范数为 5。若范数上限为 $C=1$，理想裁剪后的梯度为：

$$
g_{\mathrm{clip}}
=g\min\left(1,\frac{C}{\lVert g\rVert_2}\right)
=(0.6,0.8).
$$

$\lVert g\rVert_2$ 是二范数，$C$ 是允许的最大范数。选 S=8，缩放后的梯度是 $(24,32)$。如果先把它裁到范数 1，再除以 8，得到的只是 $(0.075,0.1)$，范数为 $1/8$。

你原本希望限制原梯度的幅度，却无意中把限制收紧了 8 倍。所以应该**先反缩放，再按原梯度尺度裁剪**。上式忽略实现为避免除零加入的 epsilon；它解释顺序，不能被当成库函数的逐位输出。

### 6.2 一份明确边界的局部更新片段

下面仍是**训练循环局部片段**。它要求 PyTorch 2.8、支持 FP16 路径的 CUDA 环境、已 `import torch`，并且满足这些条件：

- `model` 的可训练参数在同一 CUDA 设备，保持 FP32；`optimizer` 管理这些参数，采用普通、非 fused 的更新路径。
- `microbatches` 是这一完整更新窗口的非空列表，每项为同设备的 `(ids, positions, labels)`。形状、忽略标签和模型输出合同与上一节相同，全部梯度为普通稠密梯度。
- `scaler = torch.amp.GradScaler("cuda")` 在训练开始时创建一次，不能每个窗口重新创建。下面不使用 scheduler，不负责保存文件；这两件事下一节单独处理。

```python
optimizer.zero_grad(set_to_none=True)
N = sum(int((labels != -100).sum().item())
        for _, _, labels in microbatches)
if N <= 0:
    raise ValueError("本次更新没有有效目标")

for ids, positions, labels in microbatches:
    with torch.amp.autocast("cuda", dtype=torch.float16):
        logits = model(ids, positions)
        total = torch.nn.functional.cross_entropy(
            logits.float().flatten(0, 1), labels.flatten(),
            ignore_index=-100, reduction="sum",
        )
        loss = total / N
    scaler.scale(loss).backward()

grads = [p.grad for p in model.parameters() if p.grad is not None]
if not grads:
    raise ValueError("没有参数收到梯度")

scaled_finite = all(bool(torch.isfinite(g).all().item()) for g in grads)
scaler.unscale_(optimizer)
finite = all(bool(torch.isfinite(g).all().item()) for g in grads)
if scaled_finite and not finite:
    raise FloatingPointError("反缩放新产生非有限值，本次窗口未完成")
if scaled_finite and finite:
    torch.nn.utils.clip_grad_norm_(
        model.parameters(), max_norm=1.0, error_if_nonfinite=True,
    )

scaler.step(optimizer)
scaler.update()
optimizer.zero_grad(set_to_none=True)
```

代码为什么在反缩放前后各查一次？固定版本的 CUDA 实现先检查乘法前的值，再乘反缩放因子；普通 scaler 后面使用已有记录，不重新检查乘积。假设 S 为 1/4，某个已缩放的 FP32 梯度是有限的 $2^{127}$，再乘 4 就可能溢出。这是根据格式范围和源码构造的纸面反例，没有加入新的 GPU 实测。[CUDA 反缩放实现](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/aten/src/ATen/native/cuda/AmpKernels.cu#L39-L163)

因此，这段代码分三种情况处理。梯度原本已有 inf/NaN，就略过裁剪，由 scaler 已记录的标志跳过更新；原本全有限、反缩放后才出现非有限值，就明确报错，不把它交给 optimizer；前后都有限，才进入裁剪。若元素有限但范数计算仍产生非有限结果，裁剪处也会报错。这两种报错都表示窗口尚未完成，不能保存成成功更新边界，也不能接着盲目重试 step。

逐个检查和 `.item()` 会产生读取与同步开销，这个片段用于把控制流讲清楚，不是声称已经优化过的生产循环。也不能用它替代损失、激活或数据问题的全面排查：scaler 记录的是 optimizer 梯度的非有限值，不是训练中每一个数。

`total / N` 是按有效目标平均，`scaler.scale` 才是数值缩放。两个除法和乘法服务不同目的。阅读代码时若把它们都叫“缩放 loss”，很容易在末小批或恢复时弄错。

## 7. 跳过一次更新后，学习率该不该往前走

先给训练记两本计数：

- **尝试次数**：已经取出材料、做完前向反向并尝试提交多少次更新。
- **实际应用次数**：普通 optimizer 的更新真正执行了多少次。

没有溢出时两者可能相同；出现跳步后就分开了。这里“应用更新”也不要求参数字节一定改变：梯度可能恰好为零，有限精度下也可能舍入回原数，不能靠比较两个权重文件是否不同判断 step 有没有执行。

假定一个纸面策略初始 S=8，遇非有限值减半，连续两次正常更新后翻倍。四次尝试按“有限、溢出、有限、有限”排列：

| 尝试 | 梯度情况 | 普通 optimizer 是否更新 | update 后的 S | 累计实际应用次数 |
| --- | --- | --- | ---: | ---: |
| 1 | 有限 | 是 | 8 | 1 |
| 2 | 溢出 | 否 | 4 | 1 |
| 3 | 有限 | 是 | 4 | 2 |
| 4 | 有限 | 是 | 8 | 3 |

这是指定增长策略的状态推演，不是训练日志。它让我们看到：第二次参数没更新，数据却已经处理过，S 和后续控制状态也会改变。若打算重放这份材料，需要在配方中明确重试规则，不能假定“跳步”自动把数据游标退回去。

### 7.1 scheduler 并不知道 scaler 替你跳过了什么

学习率调度器 `scheduler` 由用户调用推进。PyTorch 2.8 的基本 scheduler 会检查部分调用顺序，却不会逐次询问 scaler 是否跳过了更新。它的初始化还可能做一次内部 step，所以内部计数也不能直接当成训练成功次数。[LRScheduler 基类](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/optim/lr_scheduler.py#L82-L224)

如果配方规定学习率按**实际应用的更新次数**变化，那么第二次跳步时不该推进它；上表对应推进三次。如果配方明确按**已处理 token、尝试次数或 epoch**变化，跳步后继续推进可能正是其定义。先说明学习率横轴是什么，再谈是否调用 scheduler。

不要凭 `scaler.step()` 的返回值判断，也不要无条件推广“scale 下降就跳过，没下降就成功”。在普通单 optimizer、正常动态 update 等条件下，可以利用前后 scale 变化判断该协议的状态；多个 optimizer 共享 scaler 时，各自是否跳过却可能不同，一个全局 S 不能说明每个 optimizer 都执行了更新。[多 optimizer 的独立跳步](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/notes/amp_examples.rst#L241-L283)

实际程序应为所采用的 optimizer 路径明确记录“是否应用更新”，再按照预定时钟推进 scheduler。这样，报表、学习率和恢复文件使用同一种含义，而不是都叫 `step` 却指三件不同的事。

### 7.2 保存时，scaler 也是训练状态

若只保存模型和 optimizer，恢复后重新建一个初始 scaler，下一步 S 和连续成功计数可能已经不同。只保存 S 也不够，因为“再成功几次才增长”还依赖增长计数。

固定版本 scaler 的状态包括五项：当前 scale、增长倍率、回退倍率、增长间隔、增长计数。推荐在本次 `update()` 之后保存。它不会替用户保存未完成的梯度累积、采样游标或 RNG。[scaler 状态接口](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/amp/grad_scaler.py#L607-L677)

本章沿用 Lab32 容易检查的边界，并在增加 scaler/scheduler 时扩充：

    累积完成 → 反缩放与检查 → 更新或跳过 → scaler.update
             → 按约定推进scheduler → 清梯度 → 保存

保存的模型、optimizer、scaler、scheduler、两类步数、有效目标数、数据游标、随机状态与配置必须来自同一个边界。初始化新对象可能改变学习率或消耗随机数，恢复时应先构造，再装载对应状态，核对实际学习率，并在准备好执行下一份数据前恢复所需 RNG。

只在完整窗口保存，可以避免记录一半已经反缩放、一半仍待累积的状态。若确实要从 microbatch 中途恢复，就必须保存已有 `.grad`、当前 S、剩余数据位置等额外状态；“模型文件能加载”不等于“从原来的下一次运算接上了”。

### 7.3 只记住 4，第四次更新就能接上吗？ {#resume-scale}

回到上表的第三行。此刻缩放因子是 4，从上次回退算起，已经连续成功一次。假设保存文件里只写了 4。恢复时你把缩放因子设回 4，连续成功次数却从零开始。下一次梯度有限，两种做法会怎样？

| 进入第四次尝试时 | 这次反向使用的倍率 | 尝试结束后的倍率 |
| --- | ---: | ---: |
| 恢复完整状态，已有一次连续成功 | 4 | 8 |
| 只设倍率，连续成功次数清零 | 4 | 4 |

两边在第四次反向时用的倍率相同。只比较这次写回的参数，可能看不出问题。到第五次反向，两边乘上的数已经不同了。检查恢复要把下一步将用的状态也拿出来对照。

可以用一个标量观察完整恢复。给它一个带动量的 SGD 优化器，学习率从 $1/8$ 开始，每次实际更新后减半。第二次尝试在反缩放前人为把梯度改成无穷大。第三次结束，已经应用两次更新，下一次要用 $1/32$。在此处保存，恢复后再执行一次，检查学习率是否走到 $1/64$，缩放因子是否回到 8。这个例子只需要 CPU 上的 FP32 参数和 CPU GradScaler，不需要让模型真的溢出。

## 8. BF16、TF32、FP8，不要贴成同一张标签

到了这里，再看配置里的格式名字，就有具体问题可问了。

**TF32** 在本章采用的 CUDA/PyTorch 路径中，是部分 FP32 矩阵乘和卷积的内部计算选择。输入 tensor 仍是 `torch.float32`，计算时可将输入舍入到较少有效位，并用 FP32 累积。它不是把每个 FP32 参数变成两字节存储的开关。矩阵乘与 cuDNN 卷积的配置还各自独立。[PyTorch 2.8 TF32 说明](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/notes/cuda.rst#L62-L91)

**FP8** 进一步缩短一些数的表示，需要看格式、缩放分组、哪些操作采用它，以及哪些状态继续保留较高精度。以 DeepSeek-V3 的公开报告为例，大量线性层 GEMM 使用 FP8 输入，但输出、归一化、attention 等并非全部变成 FP8；其方案还配合分组缩放与更高精度状态。读到“FP8 训练”，不能把全部参数、梯度和优化器各项统一按一字节算。具体设计见 [DeepSeek-V3 专题](/zh-cn/models/deepseek-v3)，本章不把它缩写成一个 autocast 开关。[报告 §3.3](https://arxiv.org/abs/2412.19437v2)

### 8.1 少了多少字节，要逐项写

设可训练参数有 $P$ 个。暂时假定参数、梯度、Adam 两个历史矩都为 FP32，每项每元素 4 字节，仅这四张表就是：

$$
M_{\mathrm{state}}=P(4+4+4+4)=16P\ \text{byte}.
$$

$M_{\mathrm{state}}$ 是所列训练状态的原始元素载荷，没有算激活、额外权重缓存、临时工作区和分配器开销。若 autocast 只改变适用的运算与激活，不能把这个式子直接改成 $8P$。如果实现另外保留一份低精度工作权重，还要按它的实际生存期记入账；也不能既把常驻 FP32 参数称主权重，又无缘无故再加一份同样的“主权重”。

速度同样要分别看。换精度可能减少搬运字节，可能改变可用计算单元，也可能新增转换和同步。哪些因素主导，要回到[计算与带宽](/zh-cn/course/12-training-systems/compute-and-bandwidth)及[性能观察](/zh-cn/course/12-training-systems/training-profiling)里固定工作量和计时边界。原始混合精度论文的历史硬件结果，不能直接当作当前学习助手的加速比。

## 9. 怎样安排一次有意义的精度对照

先把“程序能跑”“同一数学目标的误差可接受”“训练质量可接受”“确实节省时间或峰值”分成几件事。一次短小的 dtype 检查，回答不了后面全部问题。

在 CPU 学习阶段，可以沿已有 FP32 模型读清张量位置、有效目标分母、累积与保存边界，再完成本章纸笔题。Lab32 已有 CPU FP32 对照和完整更新边界恢复材料；它没有实现 FP16/scaler/scheduler。这些旧结果应保留原来的含义，不需要为了这一章重复训练。

有合适 CUDA 条件时，另建明确版本的精度对照：固定参数初值、材料、顺序、监督位置和更新预算，比较 FP32 与所选低精度路径。记录 dtype、loss、梯度范数、scale、跳步、实际应用次数及学习率；检查所关心的输出与梯度误差。若要比较质量，还需固定验证与选择规则，不能只看头几步 loss 是否下降。

吞吐与峰值测量则独立注明预热、同步、验证和保存是否计入。调用 `.item()` 取数、检查梯度、运行 profiler 都会影响观察；不要把诊断循环的时间当作最优化训练速度，也不要为了报更高 token/s 删除有效目标分母。

排错时按“参数精度→损失与梯度→反缩放与裁剪→step/skip→调度与恢复”定位。若顺序正确仍有 NaN，继续查数据和具体算子的范围，不能只反复调整 scale。

## 10. 练习：沿着一笔更新追到底

### 练习 1：都占两字节，为什么选择还能不同

FP16 和 BF16 各有多少位用于指数与存储的小数部分？在 $[1,2)$ 中，哪种间距更小？一段计算经常出现超过 65504 的有限中间量，能否仅凭“FP16 的小数位更多”就选它？

<details>
<summary>展开详解</summary>

FP16 为 5 位指数、10 位小数部分；BF16 为 8 位指数、7 位小数部分。两者还有各 1 位符号位。

在 $[1,2)$，间距分别为 $2^{-10}$ 与 $2^{-7}$，所以 FP16 分得更细。但 65504 已是 FP16 最大有限正数，数值范围不足时，多几个小数位不能容纳更大的指数。BF16 的范围更宽，却仍需看其它运算与保存位置；不能据此保证整个训练稳定。

</details>

### 练习 2：把半精度权重转回 FP32，能找回丢掉的更新吗

从 $w=1$ 开始，每次减去 $2^{-13}$。比较：甲每步直接写回 FP16；乙持续更新 FP32 主权重，按需生成 FP16 工作副本。按正文的舍入条件，八步后各得到什么？如果甲在第八步后转成 FP32，能变成乙的值吗？

<details>
<summary>展开详解</summary>

1 下方的 FP16 邻点为 $1-2^{-11}$，中点为 $1-2^{-12}$。甲每次只减 $2^{-13}$，会舍入回 1，因此八步后仍为 1。

乙在 FP32 中保存每次变化，本例得到：

$$
u_8=1-8\times2^{-13}=1-2^{-10}.
$$

该数也可写进 FP16 工作副本。甲已经丢掉了每次变化，最后转回 FP32 只是用更多位准确存储 1，不会凭空恢复历史。乙的主权重必须一直参与更新，而不是临时从低精度副本重建。

</details>

### 练习 3：累积途中换 scale，最后除回来还对吗

一次更新含两份材料：第一份有 2 个有效目标，梯度总和为 6；第二份有 1 个有效目标，梯度总和为 3。这里只考虑一个标量参数。若第一份用 S=8，第二份用 S=4，每份先除完整目标数 N=3，最后统一除 8，得到多少？正确值是多少？

<details>
<summary>展开详解</summary>

正确平均梯度是：

$$
g=(6+3)/3=3.
$$

两份未缩放贡献分别为 $6/3=2$ 与 $3/3=1$。混用缩放因子后，累积结果为 $8\times2+4\times1=20$，最后除 8 得到 2.5，无法还原成 3。

如果两份都用 S=8，则累积为24，再除8得到3。有效目标分母 N 和数值缩放因子 S 各有职责；不能为了适配最后一个 S，临时改掉原本正确的监督分母。反缩放与 scaler.update 都应等待整个累积窗口完成。

</details>

### 练习 4：反缩放前裁剪，实际限到了多少

原梯度为 $(3,4)$，S=8，原尺度范数上限为1。比较“先反缩放再裁剪”与“先把缩放梯度裁到范数1，再反缩放”。以下忽略裁剪实现中的 epsilon。

<details>
<summary>展开详解</summary>

原范数为5，正确裁剪得到 $(3/5,4/5)=(0.6,0.8)$，范数为1。

缩放后是 $(24,32)$，范数40。先裁到1，得到 $(0.6,0.8)$；再除8得到 $(0.075,0.1)$，范数只有1/8。相当于对原梯度使用了更小的阈值。

阈值按原梯度定义时，应先 unscale，再 clip；不要用临时改学习率掩盖顺序错误。

</details>

### 练习 5：四次尝试，只更新了三次，文件里该怎么写

采用第7节“有限、溢出、有限、有限”的固定轨迹。学习率按实际应用的更新数推进。有人把 `attempt=4` 写成“完成4次参数更新”，恢复时只装模型和 optimizer，重新创建初始 scaler 与 scheduler。指出问题，并给出应保存的边界。

<details>
<summary>展开详解</summary>

尝试了4次，实际应用3次；按该配方 scheduler 应推进3次。第二次虽然跳过参数更新，材料已消费，scaler 也回退；不能把整个过程当作只执行了三批数据。

本例 S 回到8，增长计数也归零，scaler 的数值状态可以碰巧与起点相同；但模型、optimizer、scheduler 和数据游标已经向前推进。应保存 scaler 完整状态、scheduler、两类更新计数、有效目标量、数据游标、RNG、配置与来源身份，不能因此重置整份训练状态。

边界应在完整累积、step/skip、scaler.update、按约定推进 scheduler、清梯度之后。恢复后核下一份数据和实际学习率；只给 scheduler 一个猜出来的 step 数不是完整恢复。

若另一配方按尝试或 token 推进学习率，它可以有不同的 scheduler 位置，但必须在开始前明确，不能见到溢出后临时换解释。

</details>

### 练习 6：打开 BF16，16P 字节为何没自动变成8P

某方案有 P 个可训练参数，参数、梯度和 Adam 两矩均保持 FP32，只给部分前向操作启用 BF16 autocast。有人估算四项状态只剩8P字节；另一个人说 TF32 也能把这些 tensor 压成两字节。两句话错在哪里？怎样设计下一步核查？

<details>
<summary>展开详解</summary>

四项仍各是每参数4字节，所列原始状态载荷为16P字节。某些激活或运算输入变成BF16，不会自动改写常驻参数、叶梯度和优化器状态的 dtype。若实现产生额外低精度缓存，还要按其生命周期记录，不能漏算，也不要与已有参数重复算主权重。

TF32 是此处 FP32 矩阵乘/卷积的内部精度选择，并不把 FP32 tensor 的存储改成两字节。因此它不能支持“状态文件减半”的结论。

先逐项观察参数、梯度、状态与中间输出的 dtype；再在固定输入和更新预算下比较输出、梯度与训练稳定性。最后按统一预热、同步和测量边界记录时间及峰值。逻辑载荷、分配器峰值和全设备占用分开；没有测过的值不写成0，也不从格式名直接推断加速。

</details>
