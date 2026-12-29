---
id: course-cpu-to-gpu
title: 从 CPU 搬到 GPU：先核对计算，再比较速度
description: 分清设备、数据类型与存储位置，让模型和数据正确迁移，逐项比较前向和梯度，并用预热与同步写出有明确范围的计时。
kind: course
part: 第四编 · 神经网络与 PyTorch
order: 413
prerequisites:
  - id: course-debugging-training-loop
    title: 模型为什么不学习：从一小批数据开始排查
    link: ./debugging-a-training-loop
related:
  - course-data-and-batches
  - course-checkpoints-resume
goals:
  - 说明 device 与 dtype 各自改变什么
  - 正确移动输入、标签、参数和缓冲区
  - 在相同初始值下检查前向、损失、梯度和一次更新
  - 区分驻留设备计算与端到端耗时，正确预热和同步
sources:
  - title: Tensor.to
    url: https://docs.pytorch.org/docs/2.8/generated/torch.Tensor.to.html
    version: PyTorch 2.8，API 主体与本地 docstring
  - title: CUDA semantics
    url: https://docs.pytorch.org/docs/2.8/notes/cuda.html
    version: PyTorch 2.8，设备语义与 Asynchronous execution 小节
  - title: MPS backend
    url: https://docs.pytorch.org/docs/2.8/notes/mps.html
    version: PyTorch 2.8，完整技术正文
  - title: Numerical accuracy
    url: https://docs.pytorch.org/docs/2.8/notes/numerical_accuracy.html
    version: PyTorch 2.8，浮点误差与跨平台边界相关段落
---

# 从 CPU 搬到 GPU：先核对计算，再比较速度

上一章已经让一个小网络在 CPU 上正常更新。现在想换用 GPU，不需要先把线性层和交叉熵重新写一遍，但要说清楚：张量放在哪里，运算在哪执行，数据何时搬过去，以及比较的是哪一段时间。

对于大块可并行的张量运算，GPU 可以提供不同的计算资源；对九条请求、几十个参数这样的小任务，提交任务和搬数据的开销却可能比计算本身更明显。换设备不等于自动变快，更不会替代码修复标签错位或断开的梯度。

## device 与 dtype 是两件事

一张 Tensor 至少有三个需要核对的属性：

| 属性 | 例子 | 含义 |
|---|---|---|
| shape | (9,3) | 九个样本，每个三个特征 |
| dtype | float32 | 每个浮点数按什么格式表示 |
| device | cpu、cuda:0、mps | 张量交给哪个设备后端处理 |

`cuda:0` 表示编号从 0 开始的第一个 CUDA 设备；`mps` 是 PyTorch 在受支持 Apple 平台上使用 Metal 的设备后端。选中后端还要求当前 PyTorch 构建、驱动、操作系统与设备能够配合，不是把字符串改一下就获得算力。

**迁移设备不一定要同时改变 dtype。** 为了单独观察设备差异，本章比较时双方都用 float32。如果一边 CPU float64、一边 GPU float16，结果差异同时来自设备与精度，无法把原因拆开。

前几章用 float64 便于手算与差分检查。这里改成双方一致的 float32，并在报告里明确记录；这不是宣称任何任务都该使用同一种精度。

## 开了 BF16，哪一笔字节真的减半？ {#count-training-bytes}

沿用第 412 节的九条请求。三列输入经过八个隐藏单元，最后输出三类分数。两层都有偏置，共有 $(3\times8+8)+(8\times3+3)=59$ 个参数。每个 FP32 数占 4 字节，参数数据共 236 字节。先把输入、参数和标签各列一行，再看一次 AdamW 更新还会留下什么。

| 什么时候数 | 参数 | 参数梯度 | 一阶矩与二阶矩 | 步数计数器 |
| --- | ---: | ---: | ---: | ---: |
| 刚构建优化器 | 236 B | 0 B | 0 B | 0 B |
| 第一次反传之后 | 236 B | 236 B | 0 B | 0 B |
| 第一次更新之后 | 236 B | 236 B | 各 236 B | 16 B |
| 梯度设回 None 之后 | 236 B | 0 B | 各 236 B | 16 B |

两个权重矩阵和两个偏置是四个参数张量，AdamW 给它们分别保存步数，所以有四个标量计数器。另外还有归一化输入用的三个 FP32 尺度，占 12 字节。表中只加列出的张量。实际进程还会分配临时空间，训练峰值需要测量。

在[第四编实验包](/labs/neural-networks/neural-networks-v1.zip)中，进入 `labs/17-training-diagnostics` 后分别运行：

```text
python -X utf8 precision_bill.py
python -X utf8 precision_bill.py --bf16
```

第二条命令在 CPU 前向允许适用的算子自动选择 BF16。两份输出里的 `hidden` 同为九行八列，FP32 占 288 字节，BF16 占 144 字节；九行三列的输出 `logits` 从 108 字节变成 54 字节。回头看 `parameters` 和 `gradients`，二者仍各占 236 字节。九个整数标签也始终占 72 字节。拿隐藏值的减半比例去乘整次训练的内存，会算错多项。[PyTorch 2.8 自动混合精度](https://docs.pytorch.org/docs/2.8/amp.html)

### 更新后清空梯度，还剩多少字节？ {#after-clear}

把上表中第一次更新后的四列加起来，别漏了两份矩。再加上输入归一化用的 12 字节。下一行去掉的是哪一项？

<details><summary>用 precision_bill.py 对照两次加法</summary>

读 `after_first_step`，参数和梯度各 236 字节，两个矩又各 236 字节，加上计数器和缓冲区，合计 $4\times236+16+12=972$ 字节。再读 `after_clear`，梯度从 236 变成 0，还剩 736 字节。下次更新要接着用前面的矩与步数，所以它们还在。

两次都没把输入、标签、输出、激活或临时工作区算进去。观察进程占用时，即使梯度张量不再由参数引用，分配器也可能留着这块空间待下次使用。

</details>

::: details 为什么 257 在 FP16 能原样读回，换成 BF16 却成了 256？
这两个格式都用两个字节，分给指数和有效数字的位数不同。在 256 附近，BF16 相邻可表示数是 256、258，257 在正中间，按就近舍入、平局取偶落在 256。FP16 在这个范围分得更细。再看 70,000，FP16 会溢出到无穷，BF16 仍能存一个有限近似值 70,144。回看 `roundtrip` 的实值，再到[第十二编的数值精度](../12-training-systems/training-precision)追踪很小的参数更新。
:::

## 先检查能用什么，不要把回退当成功

下面先查后端，再实际创建一个数，打印这个数所在的设备。即使能构造设备名，也要确认真能在上面分配张量。

```python
import torch

print("CUDA 可用：", torch.cuda.is_available())
print("MPS 可用：", torch.backends.mps.is_available())

requested = "cpu"  # 可改成 cuda 或 mps；不可用就明确停止
if requested == "cuda" and not torch.cuda.is_available():
    raise RuntimeError("请求了 CUDA，但当前运行环境不可用")
if requested == "mps" and not torch.backends.mps.is_available():
    raise RuntimeError("请求了 MPS，但当前运行环境不可用")
device = torch.device(requested)
probe = torch.zeros(1, device=device)
print("本次实际设备：", probe.device)
```

CPU 是完整可运行的起点。若指定 CUDA/MPS，却不可用，不要静默改成 CPU 后仍把结果记成 GPU 实验。

带 `+cpu` 的 PyTorch 安装包不包含 CUDA 执行后端，仅改脚本无法改变构建。如果要试 GPU，保留前面能运行的环境，另建一个环境。在 [PyTorch 历史版本页](https://pytorch.org/get-started/previous-versions/)里搜索本书示例的版本号 `v2.8.0`，核对操作系统、计算平台和命令中的 `torch==2.8.0`。MPS 的可用性检测与迁移方式见[官方 MPS 文档](https://docs.pytorch.org/docs/2.8/notes/mps.html)。

## to 返回什么

Tensor 的 `to` 返回满足目标要求的张量。发生类型或设备转换时，不会把原来的变量名自动指向新结果：

```python
import torch

x = torch.tensor([1., 2.], dtype=torch.float32)
x.to(torch.float64)  # 返回值被丢掉了
assert x.dtype == torch.float32

x64 = x.to(torch.float64)
assert x64.dtype == torch.float64
assert x.dtype == torch.float32

same = x.to(device="cpu", dtype=torch.float32)
print("无需转换时是同一对象：", same is x)
forced_copy = x.to(device="cpu", copy=True)
assert forced_copy.data_ptr() != x.data_ptr()
```

当 dtype 和 device 已相符，默认可以返回同一个张量；如果明确指定 `copy=True`，则要求复制。[Tensor.to 的约定](https://docs.pytorch.org/docs/2.8/generated/torch.Tensor.to.html) 实际写迁移代码时通常要接住返回值：`x = x.to(device)`。

Module 的 `to` 则会就地迁移已注册参数和缓冲区，并返回模块本身。普通 Tensor 属性不属于这套自动管理。我们用 CPU 上的 dtype 转换就能观察这个区别：

```python
import torch
from torch import nn

class Example(nn.Module):
    def __init__(self):
        super().__init__()
        self.linear = nn.Linear(2, 1)
        self.register_buffer("scale", torch.ones(2))
        self.plain_tensor = torch.ones(2)

model = Example()
returned = model.to(dtype=torch.float64)
assert returned is model
print("参数：", model.linear.weight.dtype)
print("缓冲区：", model.scale.dtype)
print("普通属性：", model.plain_tensor.dtype)
assert model.scale.dtype == torch.float64
assert model.plain_tensor.dtype == torch.float32
```

若 `plain_tensor` 后面参与 GPU 前向，它可能仍在 CPU。需要随模块迁移、保存但不训练的状态，应像 `scale` 一样注册为 buffer；确实临时产生的张量，则根据当前输入构造，例如 `x.new_zeros(...)` 或明确给出 `device=x.device`。

这里转换成 float64 的是浮点参数与缓冲区。BN 的 batch 计数等整数缓冲区迁移设备时会跟着走，但不会因为 `model.to(dtype=...)` 就被改成浮点计数。

## 模型、输入和标签要一起检查

对于本章的 Linear 运算，输入浮点 dtype 要与权重匹配；相关张量也应放在正确设备上。不能让权重在 CUDA、输入仍在 CPU，却指望矩阵乘法自动把整批数据搬过去。

类别索引又不同：CrossEntropy 的硬标签仍是 `torch.long`。把数据迁移到 GPU，不意味着把所有东西一律变成 float32。模型与输入是浮点，标签保留整数：

```text
model = model.to(device=device, dtype=torch.float32)
x = x.to(device=device, dtype=torch.float32)
y = y.to(device=device)  # 仍是 long
optimizer = SGD(model.parameters(), ...)
```

上面是顺序摘录。**先迁移模型，再构造优化器**，可以避免优化器引用旧参数对象或让已有状态留在不匹配的位置。若恢复带优化器状态的检查点，应结合前一章的加载顺序明确处理，而不是在训练过程中随意来回搬模型。

出错时，打印实际参与出错算子的 shape、dtype 和 device。注意有些逐元素运算会发生类型提升，不能据此推断 Linear 也会自动接受任意混合 dtype。

## 不只比较最终 loss

先在 CPU 创建一份初始参数，再复制到目标设备。这样比较的是**相同数值的模型**，而不是指望不同设备的随机初始化碰巧一致。

下面完整检查一个两输入、两类别的线性模型。默认目标仍是 CPU；准备好相应环境后才改成 CUDA 或 MPS：

```python
import copy
import torch
from torch import nn
from torch.nn import functional as F

device = torch.device("cpu")
cpu_model = nn.Linear(2, 2, dtype=torch.float32)
with torch.no_grad():
    cpu_model.weight.copy_(torch.tensor([[1., 2.], [-1., .5]]))
    cpu_model.bias.copy_(torch.tensor([.1, -.2]))
target_model = copy.deepcopy(cpu_model).to(device)

x = torch.tensor([[1., 3.], [2., 4.]], dtype=torch.float32)
y = torch.tensor([0, 1], dtype=torch.long)
target_x, target_y = x.to(device), y.to(device)
cpu_optimizer = torch.optim.SGD(cpu_model.parameters(), lr=.1)
target_optimizer = torch.optim.SGD(target_model.parameters(), lr=.1)

cpu_logits = cpu_model(x)
target_logits = target_model(target_x)
cpu_loss = F.cross_entropy(cpu_logits, y)
target_loss = F.cross_entropy(target_logits, target_y)
cpu_loss.backward()
target_loss.backward()

torch.testing.assert_close(target_logits.cpu(), cpu_logits,
                           rtol=1e-5, atol=1e-6)
torch.testing.assert_close(target_loss.cpu(), cpu_loss,
                           rtol=1e-5, atol=1e-6)
for left, right in zip(cpu_model.parameters(), target_model.parameters()):
    torch.testing.assert_close(right.grad.cpu(), left.grad,
                               rtol=1e-5, atol=1e-6)

cpu_optimizer.step()
target_optimizer.step()
for left, right in zip(cpu_model.parameters(), target_model.parameters()):
    torch.testing.assert_close(right.cpu(), left, rtol=1e-5, atol=1e-6)
print("前向、loss、梯度、一次更新均通过比较")
```

第一个样本的两类 logits 可以先手算：$1\times1+3\times2+0.1=7.1$；$1\times(-1)+3\times0.5-0.2=0.3$。第二个样本对应 $[10.1,-0.2]$。先有这个参考，再检查代码输出。

浮点加法不满足数学上的严格结合律，不同设备或内核可能改变运算分组，因此不普遍要求逐位相同。[PyTorch 的数值边界说明](https://docs.pytorch.org/docs/2.8/notes/numerical_accuracy.html)

这里的容限含两部分。若把 CPU 结果记为参考 $r$，目标结果为 $a$，逐元素检查近似条件是：

$$
|a-r|\le \text{atol}+\text{rtol}|r|.
$$

`atol` 是接近零时也有效的绝对误差余量；`rtol` 随参考值大小缩放。shape 或类别顺序错了，不能靠放宽容限解决。也不要把本例的容限当成所有算子、dtype 和长训练的统一标准。

## 计时前先写下“包括什么”

“这次前向用了 1 毫秒”还不够完整。至少要分清：

| 范围 | 包含 | 适合回答 |
|---|---|---|
| 数据已驻留设备的前向 | 模型前向及本段调用开销 | 模型这一步计算要多久 |
| 一个训练更新 | 前向、损失、反传、优化器，按定义含调度 | 每次更新要多久 |
| 端到端任务 | 读数据、预处理、搬运、计算、输出 | 用户等一次结果多久 |

如果 CPU 计时包含读文件，GPU 计时却从数据已经搬好后开始，两个数字不是同一口径。即使口径相同，batch、shape、dtype、模式、线程数也要一致。

本章 Lab 17 只测一个明确片段：输入和模型都已驻留设备，float32，输入 `(288,3)`，MLP `3→8→3`，eval、no_grad；计时含 Python 循环调用和前向分配开销，不含传输、反传、优化器或文件读写。它不自称设备纯算力测试。

## 为什么 GPU 计时需要同步

CPU 提交一个 GPU 运算后，Python 代码可能已经继续执行，GPU 还在工作。这叫**异步执行**：提交任务与等待结果完成分开进行。

如果刚提交矩阵乘法就停止计时，得到的可能主要是提交时间。正确的墙钟计时需要在开始前等之前的任务完成，在结束时等本段任务完成：

```text
预热 → 同步 → 开始计时 → 多次前向 → 同步 → 停止计时
```

CUDA 可用 `torch.cuda.synchronize(device)`，MPS 可用 `torch.mps.synchronize()`。同步是等待，不是把结果复制回 CPU。CUDA 也可以用设备事件计时；本章先采用容易核对的同步墙钟方式。[CUDA 异步执行与计时](https://docs.pytorch.org/docs/2.8/notes/cuda.html#asynchronous-execution)

下面是完整小例子，默认 CPU，改目标设备时仍使用对应同步：

```python
import statistics
import time
import torch
from torch import nn

torch.set_num_threads(1)
torch.manual_seed(29)
device = torch.device("cpu")
model = nn.Sequential(nn.Linear(3, 8), nn.ReLU(), nn.Linear(8, 3))
model = model.to(device).eval()
x = torch.ones(288, 3, dtype=torch.float32, device=device)

def synchronize(device):
    if device.type == "cuda":
        torch.cuda.synchronize(device)
    elif device.type == "mps":
        torch.mps.synchronize()

iterations, repeats = 100, 5
times = []
with torch.no_grad():
    for _ in range(10):
        result = model(x)  # 预热不进入记录
    synchronize(device)
    for _ in range(repeats):
        synchronize(device)
        start = time.perf_counter()
        for _ in range(iterations):
            result = model(x)
        synchronize(device)
        elapsed = time.perf_counter() - start
        times.append(elapsed / iterations)

print("每组折算的一次前向微秒数：", [t * 1e6 for t in times])
print("中位数 / 微秒：", statistics.median(times) * 1e6)
print("结果检查：", result.shape)
assert result.shape == (288, 3)
```

预热让首次调用中的初始化等开销不混进每组稳定执行测量。每组重复 100 次再除以 100，减小计时器粒度的影响；保留五组原始值和中位数，避免只挑最快的一次。

如果真正要研究冷启动耗时，就应另设“首次调用”实验，不能用预热后的结果回答冷启动问题。

循环中没有打印、`.item()` 或 `.cpu()`。读取设备上的值给 CPU 看可能触发等待；每步打印会把本来想测的执行方式改掉。本例在计时结束后才检查结果。

## 小任务为什么可能更慢

这一小网络只有几十个参数，计算量很少。设备启动、Python 调用、内核提交与数据搬运可能占主要时间；GPU 的并行单元未必充分用上。

可以扩大 batch 或模型再测，但这时改变了工作负载，要重新记录 shape 和配置。若同时用更低精度和更大 batch，即使速度提高，也不能全部归功于换设备。

内存不足也不能只按权重大小判断。训练还要保存梯度、优化器状态和反向所需的中间激活；框架分配器及临时工作区也会占空间。本章先做到设备与计算正确，详细分项核算不混进这个小计时实验。

常见排错位置：

- **设备不一致**：检查模型参数、buffer、输入、标签和临时张量，不只检查一个 `device` 变量。
- **dtype 不一致**：尤其检查从 NumPy 来的 float64 与模型 float32；标签仍按损失合同保留整数。
- **后端不可用**：区分设备、驱动和安装包；不要把 CPU 回退结果写成 GPU 成绩。
- **没有明显加速**：先核对计时范围和工作量；小 batch 可能本来就不适合用这个实验判断加速能力。
- **迁移后结果差很多**：先比前向与一次更新，确认模式和初值相同，再检查容限。不要直接比较两个重新随机初始化模型的长训练曲线。

完整 Lab 17 默认使用 CPU；明确指定可用设备时才走对应路径：

```bash
python -X utf8 labs/17-training-diagnostics/training_diagnostics.py --device cpu --output labs/runs/lab17-cpu-a
python -X utf8 labs/17-training-diagnostics/training_diagnostics.py --device cuda --output labs/runs/lab17-cuda-a
python -X utf8 labs/17-training-diagnostics/training_diagnostics.py --device mps --output labs/runs/lab17-mps-a
```

三条命令选一条即可。在解压后与 `labs` 同级的位置运行，输出目录名要尚未使用。不可用的显式请求会报错。报告记录实际后端、float32 比较误差条件、五组计时和范围，不填补未运行设备的“预计实测”。不要覆盖已有结果来挑选最好看的一次。

## 练习

### 1. 调用了 to，为什么还在原处

`x` 是 CPU float32 张量，执行 `x.to(torch.float64)` 后丢弃返回值。`x.dtype` 会改变吗？迁移设备时应怎么写？

<details>
<summary>展开解答</summary>

不会，原变量仍是 float32。应接住返回张量，如 `x = x.to(device=device, dtype=torch.float32)`。Module.to 会就地修改注册状态，不能把两者的行为混为一谈。

</details>

### 2. 标签也改成 float32 吗

三分类采用 CrossEntropy 的类别索引标签，模型与输入从 CPU 移到 CUDA。标签应该是什么 dtype 和 device？

<details>
<summary>展开解答</summary>

标签应在参与损失计算的设备上，本例为 CUDA，但仍是 torch.long，shape 为 `(batch,)`。设备迁移和类型转换是不同问题。软标签接口有另一套 shape/类型合同，不能为了省事把硬标签统一转成浮点。

</details>

### 3. 容限怎么算

参考值 $r=10$，`atol=1e-6`、`rtol=1e-5`。允许的绝对误差上限是多少？参考值为 0 呢？

<details>
<summary>展开解答</summary>

前者为 $10^{-6}+10^{-5}\times10=0.000101$；参考值为 0 时剩下 $10^{-6}$。这说明 rtol 和 atol 作用不同。没有先检查 shape、dtype 和计算含义，容限通过也没有解释价值。

</details>

### 4. 为什么只在开始同步不够

开始计时前已同步，循环结束后直接读时钟。对异步 GPU 执行，这个耗时可能漏掉什么？

<details>
<summary>展开解答</summary>

它可能漏掉还在设备上排队或执行的尾部计算，只测到提交工作所需时间。开始同步用于排除之前积压的任务；结束同步用于等本段任务完成。两者解决的是不同边界。

</details>

### 5. 这个比较公平吗

CPU 计时包含读取文件和预处理，GPU 计时从数据驻留设备后开始。GPU 数字更小，能否直接说端到端任务更快？

<details>
<summary>展开解答</summary>

不能，两边范围不同。若问端到端速度，应把相同的读取、预处理、传输和结果输出纳入双方；若问驻留设备前向，则双方都排除这些步骤，并固定模型、输入 shape、dtype、模式等条件。

</details>

### 6. GPU 没更快，要先加大模型吗

一个 59 参数网络、很小 batch，GPU 比 CPU 慢。能否据此断言 GPU 不适合训练，或马上增大模型让图表更好看？

<details>
<summary>展开解答</summary>

都不合适。这个负载可能主要花在提交、搬运和 Python 调用上。先核对同步与计时范围，再按真实任务需要决定是否测更大工作量。扩大模型是新的实验条件，应保留原记录，不能把改负载后的结果冒充同一比较。

</details>
