---
id: course-moving-training-to-gpu
title: 把同一训练任务搬到GPU：设备、精度、分母和计时
description: 用可移植的微型decoder连接单卡float32与bfloat16 autocast，明确梯度累积、同步计时、内存账、完整更新边界的保存恢复及OOM处理。
kind: course
part: 第七编 · 从零训练小模型
order: 704
prerequisites:
  - id: course-training-controlled-experiments
    title: 改进之前先设计对照
    link: ./designing-controlled-experiments
  - id: course-cpu-to-gpu
    title: 从CPU到GPU
    link: /zh-cn/course/04-neural-networks/cpu-to-gpu
related:
  - course-checkpoints-resume
  - course-optimizers-learning-rate
  - course-loss-input-contracts
goals:
  - 将模型、输入、位置和标签放到同一设备并区分整数与浮点精度
  - 解释autocast改变哪些运算而不把所有参数改成低精度
  - 按真实有效目标数累积不等microbatch并只更新一次
  - 读懂同步计时、张量内存与缓存分配器指标
  - 在相同运行约定下保存与恢复完整更新状态
code: labs/32-training-upgrade/training_upgrade.py
sources:
  - title: PyTorch Automatic Mixed Precision
    url: https://docs.pytorch.org/docs/2.8/amp.html
    version: 2.8，autocast主体、前向与反向范围、算子精度和CPU例子；未声称整页所有后端通读
  - title: PyTorch AMP examples
    url: https://docs.pytorch.org/docs/2.8/notes/amp_examples.html
    version: 2.8，Typical Mixed Precision、unscaled gradient clipping与gradient accumulation小节
  - title: PyTorch CUDA semantics
    url: https://docs.pytorch.org/docs/2.8/notes/cuda.html
    version: 2.8，Asynchronous execution及Memory management主体；不将allocator扩展全文记已读
  - title: PyTorch previous versions
    url: https://pytorch.org/get-started/previous-versions/
    version: 官方2.8.0 wheel安装分组，CUDA12.6示例与CPU索引分别处理
---

# 把同一训练任务搬到GPU：设备、精度、分母和计时

假设我们准备把训练笔记扩充到更多文档。CPU上的一批输入是整数编号，经过模型得到 `[B,T,V]` 的分数，再按有效目标计算损失。这些关系搬到GPU后仍然成立。

改变的是数据存放位置和运算执行方式。若只把模型加一句 `.to("cuda")`，输入还留在CPU，程序会报设备不一致；若顺手把所有张量都转成浮点数，Embedding又不再收到合法的整数ID。若训练看起来快了，却只计到GPU任务提交完就停表，也可能得到错误速度。

这一章沿用Lab32的锚点任务，逐项接好迁移条件。原来的Lab28、Lab30继续保留CPU/float64约定；这里使用独立的 `PortableDecoder`，不偷偷改变以前实验的含义。

## 第一件事是让一批数据和模型相遇

本例需要同在一个设备上的四样东西：模型参数、token ID、位置ID、标签。后三者仍是 `torch.long`；参数先保持float32。

```python
import torch

device = torch.device("cpu")
embedding = torch.nn.Embedding(8, 4).to(device=device, dtype=torch.float32)
token_ids = torch.tensor([[2, 4, 5]], dtype=torch.long).to(device)
hidden = embedding(token_ids)
assert token_ids.dtype == torch.long
assert hidden.dtype == torch.float32
assert hidden.shape == (1, 3, 4)
print(token_ids.device, hidden.device, tuple(hidden.shape))
```

这段CPU代码就能检查数据类型约定。GPU路径使用相同关系，只是把 `device` 换成可用的 `cuda:0`。`cuda:0` 是当前进程可见的第一块CUDA设备；设备可见列表受到启动环境影响，不一定等于整台机器的物理编号。

Lab32的程序先检查CUDA是否可用，再检查设备序号；bf16模式还检查所选设备是否报告原生bfloat16支持。CPU包即使遇到一台有GPU的电脑，也不能自动变成CUDA包。

对于已有兼容NVIDIA设备和驱动的读者，可以**另建环境**，安装PyTorch2.8官方提供的一种CUDA构建。例如CUDA12.6 wheel：

```bash
python -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cu126
```

在新环境里执行这条命令，保留复核旧实验用的 CPU 环境。打开[官方历史版本页](https://pytorch.org/get-started/previous-versions/)，查找 `v2.8.0`。同一个版本下有多条安装命令，要核对所选 wheel 与 GPU 及驱动是否兼容。Lab32 的 README 给出了 Windows 和 Linux 新环境的完整步骤。

先以float32跑一个短检查，再考虑混合精度：

```bash
python -X utf8 labs/32-training-upgrade/training_upgrade.py --config labs/32-training-upgrade/configs/context32.json --device cuda:0 --precision fp32 --until-step 5 --output labs/32-training-upgrade/outputs/my-cuda-fp32-check
```

参数不足4.5万的这个网络在CPU上已能很快运行。把它搬到GPU主要是检查流程；小批次、Python开销与数据搬运可能占很大比例，不能保证它一定加速。

## float32与bf16不是只差一个名字

float32用32位表示一个浮点数，bfloat16用16位。bf16保留较大的指数范围，但尾数精度更低，因此同一实数经过舍入后可能不一样。它不是“完全相同结果、内存自动减半”的开关。

自动混合精度（autocast）按算子选择计算精度：一部分矩阵运算使用较低精度，另一些对数值范围敏感的操作使用float32。**使用autocast时，模型参数仍以float32创建；不要先把整个模型 `.bfloat16()`。** PyTorch也建议把autocast范围放在前向和损失计算周围，反向传播放在范围外。[AMP文档](https://docs.pytorch.org/docs/2.8/amp.html)

这一段是Lab32中一次microbatch的顺序摘录，不是可以缺少模型和数据单独运行的脚本：

```text
with torch.autocast(device_type="cuda", dtype=torch.bfloat16):
    logits = model(token_ids, position_ids)
    total_loss = cross_entropy(logits.float(), labels, reduction="sum", ...)
    contribution = total_loss / entire_update_valid_targets
contribution.backward()
```

`logits.float()`是可求导的转换，不会切断计算图；叶参数仍为float32，收到的参数梯度以及本例AdamW的矩估计也保持float32。整数ID不会被autocast变成浮点数。

本模型还显式把注意力的分数矩阵与softmax放在关闭autocast的子区域里，用float32计算。只写 `q.float() @ k.float()` 而继续留在启用autocast的区域，不足以保证这个矩阵乘法仍用float32：符合条件的算子可能再次被自动转换。关闭子区域后再转换输入，才把这个局部精度条件说清楚。

支持bf16的CUDA设备可运行：

```bash
python -X utf8 labs/32-training-upgrade/training_upgrade.py --config labs/32-training-upgrade/configs/context32.json --device cuda:0 --precision bf16 --until-step 5 --output labs/32-training-upgrade/outputs/my-cuda-bf16-check
```

这套实现只开放float32和bf16，不提供fp16路径。bf16实验没有启用梯度缩放器；若以后增加fp16，不能只换dtype。通常还需使用 `GradScaler` 处理梯度下溢，裁剪前先解除缩放，在整次累积完成后统一step/update，并保存scaler状态。[官方梯度累积示例](https://docs.pytorch.org/docs/2.8/notes/amp_examples.html#gradient-accumulation)

精度切换属于新的数值条件。比较时应核对有限损失、梯度、短程变化和任务指标，不要求GPU混合精度与CPU逐位相等，也不因一次有限loss就保证长训练稳定。

## 装不下一整批，就分批反传，但不要改平均分母

本任务一次更新最多使用16个目标。假设将它们分成4个microbatch，每个4个目标，分批前向和反传之后才更新一次参数，可以减少同时保留的激活。

末批可能不足16项。更一般地，若三个microbatch分别有3、3、1个有效目标，整个更新应当是：

$$
L=\frac{S_1+S_2+S_3}{7},
$$

$S_j$是第$j$个microbatch的损失总和。每次分别对 $S_j/7$ 反向，累积后就是这一目标的梯度。若把各批均值除以3，会得到：

$$
L_{\text{错}}=
\frac{1}{3}\left(\frac{S_1}{3}+\frac{S_2}{3}+S_3\right).
$$

最后那个单目标被赋予了更大权重。

用一个标量参数做完整可运行的梯度检查：

```python
import torch

targets = torch.tensor([0., 0., 0., 0., 0., 0., 7.], dtype=torch.float64)

def gradient(parts, wrong=False):
    w = torch.tensor(1., dtype=torch.float64, requires_grad=True)
    for group in parts:
        errors = (w - targets[group]) ** 2
        loss = errors.mean() / len(parts) if wrong else errors.sum() / len(targets)
        loss.backward()
    return float(w.grad)

whole = gradient([list(range(7))])
pieces = gradient([[0, 1, 2], [3, 4, 5], [6]])
wrong = gradient([[0, 1, 2], [3, 4, 5], [6]], wrong=True)
assert abs(whole - pieces) < 1e-12
print(round(whole, 6), round(pieces, 6), round(wrong, 6))  # 0.0 0.0 -2.666667
```

Lab32里每个锚点恰有一个有效标签，所以当前整个更新的分母等于实际锚点数。若改回“片段内每个位置都监督”，就必须数所有非ignored标签，不能继续用句子条数当分母。

### 用第 49 步核对最后一小批 {#short-final-batch}

在 Lab32 的 `outputs/formal-20260920/context32/report.json` 里找到 `history` 中 `step` 为 49 的一行。它是第一轮最后一次更新。`micro_counts` 为 `[4, 4, 4, 2]`，每个目标都应占整次更新的 $1/14$。

如果先求四个小批各自的均值再平均，前三批的每个目标只占 $1/16$，最后两个却各占 $1/8$。这样一来，最后两个目标各有前面单个目标两倍的分量。再查 `nll_sum_before_update`，约 71.388841 除以 14 得到 5.099203，能对回这一行的 `mean_nll_before_update`。换成固定的 16 就对不上了。

一次累积期间，参数保持不变：先清梯度，各份前向与反传，再统一裁剪和 `optimizer.step()`，最后清零。若每份都step，就做成了多次小批更新；若每份都zero_grad，前面累积的贡献又被擦掉。

对不含随机Dropout、批间耦合BatchNorm等因素的本网络，正确累积与一次大batch的梯度在浮点容差内一致。改变矩阵形状和加法顺序仍可能改变末尾几位，测试采用容差，不虚构逐位相等要求。

## GPU任务提交完，不代表算完

GPU操作通常异步执行。Python发出一个矩阵乘法后可能立即继续，而设备仍在处理队列。如果这样计时：

```text
开始计时
提交GPU计算
立即停止计时
```

测到的可能主要是提交成本。Lab32在更新计时的开始前和结束前各做一次设备同步，确保区间覆盖所需工作；CPU路径不用CUDA同步。[CUDA异步执行说明](https://docs.pytorch.org/docs/2.8/notes/cuda.html#asynchronous-execution)

报告中的 `update_seconds` 包含Python取样、构造batch、搬运、前向、损失读取、反向、裁剪和更新，不包含验证、保存及开始前两次无更新的前向预热。它是这个教学循环的端到端更新时间，不是某个GPU算子的纯内核时间，也不是精细调优后的稳定吞吐基准。

吞吐的分子用真正处理的有效目标数。假设观察区间有3192个目标、耗时8秒，得到399目标/秒。不能把右侧PAD或每个锚点的全部历史长度都算成已经监督的目标；若还想统计输入token工作量，应另列指标。

恢复运行的计时只包括恢复后的区间，不把上次保存前的时间拼入当前计数。时间诊断没有写进决定训练轨迹的检查点，因此连续与恢复比较不会被墙钟波动搅乱。

## 显存先算什么，再测什么

固定参数数目为44,608、权重float32，单份参数张量是178,432字节。加上梯度与AdamW两份矩估计，四份同形张量为：

$$
\begin{aligned}
44\,608\times4\times4
&=713\,728\ \text{bytes}\\
&\approx0.681\ \text{MiB}.
\end{aligned}
$$

这不是整个训练显存。它没有包含激活、梯度反传需要保存的中间值、CUDA运行时和分配器缓存，也省略了每个参数组/计数器的小量状态。

当前显式注意力的一份分数矩阵形状为 `[microbatch, heads, T, T]`。在microbatch=4、heads=4、T=32、分数float32时：

$$
\begin{aligned}
4\times4\times32^2\times4
&=65\,536\ \text{bytes}\\
&=64\ \text{KiB}.
\end{aligned}
$$

这只是**单层的一份分数矩阵**，不是单层总激活。窗口从8变32，单看这一项扩大16倍；不能据此推断整个程序慢16倍或显存恰好扩大16倍。参数与FFN等部分的增长方式不同。

bf16 autocast也不会自动把上面四份参数形状张量减半，因为它们仍是float32；当前注意力分数还被明确固定为float32。较低精度的中间运算可能节省部分激活，收益需要按实际模型和执行方式测量。

CUDA运行时，程序分别记录：

- `max_memory_allocated`：PyTorch张量占用的分配器峰值。
- `max_memory_reserved`：缓存分配器管理的内存峰值，通常还包含暂时未被张量使用的缓存。

两者从无更新预热结束后的重置点开始记录，后续验证也包含在这一范围内。它们不是整张卡上所有进程的总内存；也不应把 `nvidia-smi` 的数字直接当作模型权重大小。`empty_cache()`能释放未使用的缓存，不能释放仍被活跃张量引用的内存。[PyTorch内存管理说明](https://docs.pytorch.org/docs/2.8/notes/cuda.html#memory-management)

在 JSON 报告里，上面两项依次叫 `cuda_peak_allocated_bytes` 和 `cuda_peak_reserved_bytes`。CPU 正式报告中的这两项是 `null`，不是“实测GPU用了0字节”。GPU速度与峰值由读者自己的运行生成，本书不填没有执行过的测量值。

## 保存之后，先问要恢复哪一种状态

检查点仍然需要模型、优化器、配置、步数、数据排列/游标、洗牌发生器和完整评估记录。单卡运行还保存所选CUDA设备的随机状态；Python和CPU RNG另存。配置与数据/词表/源码校验值用于防止无意接错实验。

保存只允许在**一次完整更新、梯度清零之后**。如果刚反向了三个microbatch中的第一个，保存内容还需包括未完成的梯度和当前累积位置；本程序没有实现这一种中途恢复，不能假装 `state_dict` 已包含它们。

在 CPU 上可以先验证自己手里的检查点。解压[第七编实验包](/labs/first-training/first-training.zip)，从含 `labs` 的目录运行以下命令。程序复算两种历史长度的开发集损失，把长历史分支训练到第 77 步，存盘，恢复到第 200 步，再将训练状态逐项对回包内的正式记录。

```bash
python -X utf8 labs/32-training-upgrade/verify_saved.py
```

有相应 CUDA 环境时，可以用同一设备、同一精度分两段执行：

```bash
python -X utf8 labs/32-training-upgrade/training_upgrade.py --config labs/32-training-upgrade/configs/context32.json --device cuda:0 --precision bf16 --until-step 77 --output labs/32-training-upgrade/outputs/my-gpu-step77
python -X utf8 labs/32-training-upgrade/training_upgrade.py --resume labs/32-training-upgrade/outputs/my-gpu-step77/last.pt --until-step 200 --output labs/32-training-upgrade/outputs/my-gpu-resumed
```

恢复命令默认沿用检查点里的设备与精度。程序先重建对象，装入模型和优化器状态，再恢复随机状态；加载采用 `weights_only=True`，只使用自己保存或明确可信的文件。固定学习率没有scheduler，fp32/bf16路径没有GradScaler，所以没有对应的虚假状态字段。

CPU上实际检查了从磁盘读取77步，再继续123步，与连续200步的完整状态一致，也检查了重复加载同一个对象不会被上一次恢复修改。这个软件对照支持本例CPU约定。它不自动证明所有GPU内核、驱动、设备或版本之间逐位相同。

**把CPU权重迁到GPU继续研究，是新的迁移条件；从相同环境检查点精确接续，是另一个问题。** 当前恢复入口拒绝改变记录中的设备/精度约定。若要开展跨设备迁移，应明确创建新运行、核对参数与优化器搬运并重新验证数值，不要关闭错误检查后仍声称重现了原轨迹。

## OOM时先定位是哪一段

OOM（out of memory）表示所需内存不足。不要立刻同时减模型、减窗口、改精度；先看失败发生在模型创建、前向、反向、首次optimizer更新还是验证。

| 出错时点 | 可以检查的原因与处理 |
|---|---|
| 创建模型就失败 | 权重本身、已有进程或旧张量占用；先检查资源与对象引用 |
| 前向/反向失败 | microbatch、窗口和激活；保持每更新目标数，先减microbatch做累积 |
| 首次AdamW更新失败 | 一二阶矩通常此时创建；预算不能只算权重 |
| 训练能过、验证失败 | 验证batch可能更大；Lab32评估函数默认32，需要同时核对它 |
| 每次循环越跑越大 | 是否把带计算图的loss/logits存入列表，而没有detach或转换成数值 |

具体的低激活配置可以从 `context32.json` 复制一份，只把 `microbatch` 从4改为1，保留 `update_targets=16`。这是改变执行分块，目标预算不变；不能覆盖原配置后继续冒称预登记对照。程序的验证函数默认batch32，若扩大网络后验证也装不下，需要一起降低 `evaluate` 的 `batch_size` 并保存新的代码版本。不要只缩训练批次而忽略验证阶段。

减短历史或缩网络通常也能减资源，但它们改变了学习问题，应作为新实验记录。无GPU时可继续用CPU和较少更新步数检查流程，保留完整数据和错误说明；没必要为这份小语料租用GPU来证明算法已经工作。

## 练习

### 1. 哪些张量不能转成bf16

模型使用autocast时，token ID、position ID、labels和参数分别应采用什么类型？

<details>
<summary>查看解答</summary>

前三者是索引，保持torch.long。参数在本方案中保持float32；autocast只在选定算子中使用合适计算类型，不等于把全部存储都改成bf16。整数标签里的-100仍是忽略位置，不拿来查Embedding。

</details>

### 2. 三个microbatch怎样平均

三份数据各有3、3、1个目标，损失总和分别为6、9、5。完整平均损失是多少？若平均三个小批均值会得到多少？

<details>
<summary>查看解答</summary>

完整平均为$(6+9+5)/7=20/7\approx2.857143$。错误的均值平均是$(2+3+5)/3=10/3\approx3.333333$。正确反向对每份总和统一除以7，累积后再step。

</details>

### 3. 为什么裁剪一次而不是四次

四个microbatch构成一个更新，若每个反向后都裁剪当前累计梯度，与最后统一裁剪等价吗？

<details>
<summary>查看解答</summary>

通常不等价。裁剪是依赖当前总范数的非线性缩放；中途裁剪会改变较早贡献与后面贡献的相对关系。应先累积本次全部目标的梯度，再对完整向量裁剪、更新一次。使用fp16缩放时还需在合适时点先unscale，本例bf16/fp32没有这一层缩放。

</details>

### 4. 参数用了bf16计算，四份状态账能直接减半吗

44,608参数，float32参数/梯度/Adam两矩。启用bf16 autocast后，这四份原始张量共多少字节？

<details>
<summary>查看解答</summary>

仍约为$44\,608\times4\times4=713\,728$字节。该方案没有把参数与优化器状态转成bf16；节省可能来自部分中间运算和激活。张量原始字节也不能代替包含激活与运行时的显存峰值。

</details>

### 5. 16倍注意力矩阵，是否等于16倍总显存

microbatch=4、heads=4，窗口8变32，分数使用float32。一份分数矩阵从多少字节变为多少字节？能否同样缩放所有开销？

<details>
<summary>查看解答</summary>

从$4\times4\times8^2\times4=4096$字节变为65536字节，即4KiB到64KiB，扩大16倍。但参数不随此次可见窗口变化，FFN激活等项主要按长度增长，其他缓存另有开销，所以总显存和时间都不能直接乘16。

</details>

### 6. 为何不保存到第一个microbatch反向之后

一共准备累积四份，刚完成第一份反向就只保存model和optimizer。能准确从第二份继续吗？

<details>
<summary>查看解答</summary>

不能保证。模型参数尚未更新，但已经积累的梯度一般不在模型/优化器state_dict里，接续还需当前目标列表、分母和microbatch位置。本程序选择完整update后清梯度再保存，因此恢复从下一次完整更新开始，避开这个额外约定；它没有实现任意指令位置的恢复。

</details>
