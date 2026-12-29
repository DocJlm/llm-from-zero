---
id: course-torch-tensors
title: 从 NumPy 到 Tensor：形状、类型、设备与存储
description: 把 XOR 手工网络迁移到 PyTorch，核对 CPU 安装与依赖，再通过修改实验区分共享存储、复制、转置、连续性和 view/reshape。
kind: course
part: 第四编 · 神经网络与 PyTorch
order: 402
prerequisites:
  - id: course-two-layer-representations
    title: 两层网络与隐藏表示：一条直线做不到的事
    link: ./two-layer-representations
related:
  - course-numpy-shapes-axes-broadcasting
goals:
  - 在明确版本的 CPU 环境运行 PyTorch
  - 同时核对 Tensor 的 shape、dtype 和 device
  - 从 NumPy 迁移广播和矩阵运算并保持样本对应
  - 通过实际修改区分共享存储与独立复制
  - 解释转置后的步幅及 view/reshape 的适用条件
sources:
  - title: PyTorch previous versions — v2.8.0
    url: https://pytorch.org/get-started/previous-versions/
    version: 2.8.0 安装小节，2026-09-19 核查
  - title: torch.from_numpy
    url: https://docs.pytorch.org/docs/2.8/generated/torch.from_numpy.html
    version: PyTorch 2.8，API 正文与示例
  - title: Tensor.view
    url: https://docs.pytorch.org/docs/2.8/generated/torch.Tensor.view.html
    version: PyTorch 2.8，shape/stride 规则与示例
  - title: torch.tensor
    url: https://docs.pytorch.org/docs/2.8/generated/torch.tensor.html
    version: PyTorch 2.8，复制、参数与类型规则
  - title: Tensor.numpy
    url: https://docs.pytorch.org/docs/2.8/generated/torch.Tensor.numpy.html
    version: PyTorch 2.8，默认转换条件与共享规则
---

# 从 NumPy 到 Tensor：形状、类型、设备与存储

上一章的网络只做了矩阵乘法、加偏置和 ReLU。NumPy 已经能够计算它。现在换成 PyTorch，是为了逐步使用它的张量运算与自动求导，而不是让同一组数字突然拥有另一套数学规则。

PyTorch 中存放这些数的主要对象叫 **Tensor（张量）**。概念上仍然可以是一个数、一排数、一张表或更多轴的数组。先把形状、数值类型和所在设备讲清楚，再讨论它怎样记录梯度。

## 在课程环境里安装 CPU 版本

本实验固定 PyTorch 2.8.0、NumPy 2.5.3，使用 Python 3.12。固定版本是为了让本书的行为检查可重复，不是把 2.8.0 宣称为当前最新版。

先看你正在用哪个 Python。终端若还在第三编的学习目录，运行下面这条命令。没有激活环境时，用原来运行练习的解释器路径替换开头的 `python`，例如 Windows 的 `.\.venv\Scripts\python.exe`。

```bash
python -c "import sys; print(sys.executable); print(sys.version)"
```

如果第一行指向项目的虚拟环境、第二行显示 Python 3.12，并且准备在里面安装本编的依赖，可以接着看安装命令。如果沿用第二编的 Python 3.14，要为这一编另建环境。虚拟环境会沿用创建它的解释器版本；在 3.14 环境中重试安装，仍找不到本章指定的 PyTorch 2.8.0 Windows CPU 安装包。

在 `llm-study` 目录新开终端。Windows 使用第二编的 Python 安装管理器时，先安装 3.12，再用它创建名为 `.venv-torch` 的环境：

```powershell
pymanager install 3.12
py -V:3.12 -m venv .venv-torch
.\.venv-torch\Scripts\Activate.ps1
```

macOS 或 Linux 先确认已安装的 `python3.12 --version` 输出以 `Python 3.12.` 开头，再运行：

```bash
python3.12 -m venv .venv-torch
source .venv-torch/bin/activate
```

再次运行前面的解释器检查，第一行应指向 `.venv-torch`，第二行应是 3.12。若 PowerShell 拦下激活脚本，把后续命令开头的 `python` 换成 `.\.venv-torch\Scripts\python.exe` 即可。之前的 NumPy 练习仍可从原来的 `.venv` 运行。[创建虚拟环境](https://docs.python.org/3.12/library/venv.html) · [回看第二编的安装步骤](../02-computer-python/python-install-environments)

Windows、Linux 安装 CPU 版：

```bash
python -X utf8 -m pip install numpy==2.5.3
python -X utf8 -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu
```

macOS 使用官方该版本的普通 wheel 安装方式：

```bash
python -X utf8 -m pip install numpy==2.5.3
python -X utf8 -m pip install torch==2.8.0
```

PyTorch 2.8.0 的 Python 3.12 macOS wheel 提供的是 Apple Silicon 的 arm64 包；这条安装路线不承诺适配 Intel Mac。Windows 这里采用 64 位 x86 Python。遇到 `No matching distribution`，要核对 Python 版本、系统架构和该版本实际提供的 wheel，不能靠反复执行同一条安装命令解决。打开[官方安装说明](https://pytorch.org/get-started/previous-versions/)，用浏览器的页内查找定位 `v2.8.0`，再看对应系统下的命令。

本实验不需要处理图像、音频的额外包，因而只安装 `torch`。NumPy 2.5.3 要求 Python 至少 3.12；虽然 PyTorch 2.8.0 的包元数据允许更早的 Python，两者组合仍须满足较严格的要求。

检查安装：

```bash
python -X utf8 -c "import torch,numpy; print(torch.__version__); print(numpy.__version__); print(torch.tensor([1.0], device='cpu').device)"
```

Windows/Linux CPU 包的版本可能显示 `2.8.0+cpu`，最后一行应为 `cpu`。这里不会申请 GPU。若运行时找不到 `torch`，先比较安装与运行使用的 `sys.executable`；不要刚把包安装到一个环境，就换另一个解释器运行。

环境准备好后，[下载第四编五个 CPU 实验](/labs/neural-networks/neural-networks-v1.zip)，解压到学习目录。在能看到 `labs` 文件夹的这一层打开终端，用 `python -X utf8 labs/12-torch-basics/torch_basics.py` 开始。五个实验共用刚才的环境，后面的[训练恢复与独立评测](./checkpoints-and-resume#choose-and-resume)也在同一个包内。

## 同一张四点表，先核对三个属性

```python
import torch

X = torch.tensor(
    [[0, 0], [1, 0], [0, 1], [1, 1]],
    dtype=torch.float64,
    device="cpu",
)
labels = torch.tensor([0, 1, 1, 0], dtype=torch.int64, device="cpu")

print("X：", X)
print("shape：", tuple(X.shape))
print("dtype：", X.dtype)
print("device：", X.device)
print("标签：", labels, labels.dtype)
print("一个元素转成 Python 数：", X[1, 0].item())
```

`shape` 是 `(4,2)`，表示四条记录、两个特征。`dtype` 是 `torch.float64`，表示每个元素按 64 位浮点数存储。`device` 是 `cpu`，表示这份张量在 CPU 设备上。

类别编号使用 `int64`，参与权重计算的输入先用 `float64`，便于与之前的 NumPy 数值对应。本书后面会讨论其他精度；这里没有要求真实神经网络都用 64 位浮点数。

`item()` 取出只有一个元素的张量，得到一个 Python 数值，适合打印或保存。对含多个元素的张量调用它会报错。将张量变成普通 Python 数还会离开张量运算流程，下一章求导时要留意这个区别。

PyTorch 从 Python 浮点列表创建张量时，通常使用默认浮点类型 float32；从 NumPy float64 数组转换时又可能保留 float64。不要靠肉眼看起来都是 1.0 就判断类型一致。普通矩阵乘法中两边类型应兼容，本章直接显式统一为 float64。

**device 与 dtype 是两回事。** float64 不表示数据在 GPU 上，cpu 也不表示只能存整数。设备迁移或类型转换可以用 `x.to(device="cpu", dtype=torch.float64)`，并接住返回值。它不一定原地修改 `x`，也不保证一定复制：若本来已经符合要求，可能直接返回原对象。

## 把手工两层网络逐项迁移

```python
import torch

X = torch.tensor([[0, 0], [1, 0], [0, 1], [1, 1]], dtype=torch.float64)
W1 = torch.tensor([[1, -1], [-1, 1]], dtype=torch.float64)
b1 = torch.tensor([0, 0], dtype=torch.float64)
W2 = torch.tensor([[2], [2]], dtype=torch.float64)
b2 = torch.tensor([-1], dtype=torch.float64)

hidden = torch.relu(X @ W1 + b1)
logits = hidden @ W2 + b2
predicted = (logits[:, 0] >= 0).to(torch.int64)

print("隐藏表示：", hidden.tolist())
print("分数：", logits[:, 0].tolist())
print("预测：", predicted.tolist())
```

输出仍然是隐藏表示 `[[0,0],[1,0],[0,1],[0,0]]`、分数 `[-1,1,1,-1]`、预测 `[0,1,1,0]`。`tolist()` 将结果转换成 Python 列表，适合检查或写入 JSON。

`@` 仍是矩阵乘法，`*` 仍是逐元素乘法；广播也要遵守轴的匹配规则。换工具不会替你纠正样本与标签对应关系。例如预测为 `(4,1)`，标签为 `(4,)` 时，直接相减会广播成 `(4,4)`。本例先取 `logits[:,0]`，得到一维四个分数，与一维标签对齐。

`tensor.mean(dim=0)` 对第 0 轴求平均；`dim` 在这类 PyTorch 调用中对应前面 NumPy 的 `axis`。保留被归约的轴可以写 `keepdim=True`。仍然要先决定“对样本求平均”还是“对特征求平均”，不要只记参数名。

### 同一行输入，分两次找错 {#two-mismatches}

下面的输入有两个特征。试着只看矩阵的形状和类型，先猜哪一个能乘。把代码单独存为 `check_product.py`，在本章环境里运行 `python -X utf8 check_product.py`。

```python
import torch

x = torch.tensor([[1., 2.]], dtype=torch.float64)
for w in (torch.ones(3, 2, dtype=torch.float64),
          torch.ones(2, 3, dtype=torch.float32),
          torch.ones(2, 3, dtype=torch.float64)):
    print(tuple(w.shape), w.dtype)
    try:
        product = x @ w
    except RuntimeError as error:
        print(error)
    else:
        print(product.tolist())
```

<details><summary>两次报错，该改同一处吗？</summary>

第一张权重表有三行，输入只有两个数，连相乘的项都配不齐。若三行分别代表三个输出，就要先转置。第二张表形状对了，但这次普通矩阵乘法的左右类型不同。把它转成和输入一样的类型，只会改变存数的方式。第三次两处都合适，每个输出都算 $1+2$，得到 `[[3.0, 3.0, 3.0]]`。

只在这次排错练习里我们让程序打印错误后继续试下一张表。自己的训练程序遇到意料之外的错误，应保留出错位置，先停下来看。

</details>

## NumPy 转 Tensor，默认是不是复制

先亲手改一次数据：

```python
import numpy as np
import torch

array = np.array([1.0, 2.0, 3.0], dtype=np.float64)
shared = torch.from_numpy(array)
copied = torch.tensor(array)
cloned = shared.clone()

array[0] = 9.0
shared[1] = 8.0

print("NumPy：", array.tolist())
print("共享：", shared.tolist())
print("torch.tensor 复制：", copied.tolist())
print("clone 复制：", cloned.tolist())

back = shared.numpy()
back[2] = 7.0
print("从 Tensor 回来的数组修改后：", shared.tolist())
```

前两行都是 `[9.0,8.0,3.0]`；两份复制仍为 `[1.0,2.0,3.0]`。最后一行共享张量变为 `[9.0,8.0,7.0]`。

在这个受支持、可写的 NumPy float64 数组上，`torch.from_numpy` 与原数组共享底层数值存储；两种对象只是提供了不同的操作接口。`torch.tensor(array)` 会复制数据。`shared.clone()` 也创建一份数值副本。[from_numpy 的共享规则](https://docs.pytorch.org/docs/2.8/generated/torch.from_numpy.html)

这段代码使用 CPU、普通实数稠密张量，且没有开启梯度记录，`shared.numpy()` 也能共享存储。不能把这个结论推广成“任何 Tensor 转 NumPy 都零复制”：设备、梯度状态、数值类型和特殊布局都会影响转换条件。[Tensor.numpy 的条件](https://docs.pytorch.org/docs/2.8/generated/torch.Tensor.numpy.html)

还要记住边界：

- NumPy 数组若被设成只读，不要经由共享 Tensor 写入它；官方明确不支持这种写入。
- NumPy 切片可能有 PyTorch 2.8 不支持的负步幅，例如倒序切片；可先用 `array.copy()` 得到独立的普通数组，再转换。
- 共享转换不是为原数组随意更改大小提供许可。这里始终保持既定元素数和布局。
- `clone()` 的数值独立，不等于自动求导关系也被切断；这是下一章会单独验证的两个维度。

## 转置改变了什么：数据顺序与步幅

看一张更容易逐项辨认的表：

$$
A=
\begin{bmatrix}
0&1&2\\
3&4&5
\end{bmatrix}.
$$

默认按行看，六个数的顺序是 0、1、2、3、4、5。转置后逻辑上变成：

$$
A^\top=
\begin{bmatrix}
0&3\\
1&4\\
2&5
\end{bmatrix}.
$$

PyTorch 通常不需要为了这个转置立刻复制六个数。它可以保留同一份存储，改变“沿每个轴走一步，要在存储中跨过多少元素”的规则。这个规则叫**步幅（stride）**。

`A.stride()` 为 `(3,1)`：行号加 1，跨 3 个元素；列号加 1，跨 1 个。转置后为 `(1,3)`。形状说明每个轴有多长，步幅说明怎样找到对应元素，它们不是同一个属性。

```python
import torch

A = torch.arange(6, dtype=torch.float64).reshape(2, 3)
T = A.transpose(0, 1)

print("A 形状、步幅、连续：", tuple(A.shape), A.stride(), A.is_contiguous())
print("T 形状、步幅、连续：", tuple(T.shape), T.stride(), T.is_contiguous())
print("T：", T.tolist())

try:
    T.view(-1)
except RuntimeError:
    print("这个转置结果不能直接 view 成一维")

flat = T.reshape(-1)
print("reshape 的逻辑顺序：", flat.tolist())

packed = T.contiguous()
print("连续副本的步幅：", packed.stride())
print("连续后 view：", packed.view(-1).tolist())
```

这里 A 连续，T 非连续；T 的逻辑行顺序为 `[0,3,1,4,2,5]`。将这个 T 展成一维时，`view(-1)` 不能只改形状就完成，因此报错。

**连续（contiguous）**在这里指符合默认行优先布局的连续性条件，并不意味着非连续张量缺少数据或不能计算。`T.contiguous()` 在需要时整理成连续存储；若本来已经连续，调用它可能返回原对象，不保证另复制一份。

`view` 要求新形状与原来的形状、步幅兼容，并共享原存储；`reshape` 在能共享时给出视图，不能共享时可以复制。不要依赖 `reshape` 永远复制或永远共享的猜测。[PyTorch 2.8 的 view/reshape 规则](https://docs.pytorch.org/docs/2.8/generated/torch.Tensor.view.html)

### 非连续不等于所有 view 都失败

例如从一张三行四列的表中，每隔一列取一次：

```python
import torch

A = torch.arange(12).reshape(3, 4)
sliced = A[:, ::2]
flat = sliced.view(-1)

print(sliced.tolist())
print("形状、步幅、连续：",
      tuple(sliced.shape), sliced.stride(), sliced.is_contiguous())
print("view 成一维：", flat.tolist())
```

切片为 `[[0,2],[4,6],[8,10]]`，步幅为 `(4,2)`，虽然不是默认连续布局，却可以展成一维。因为沿这六个逻辑元素一直以步幅 2 前进即可，无须重排数据。

官方的相邻轴合并条件是：

$$
\operatorname{stride}[i]
=\operatorname{stride}[i+1]\times\operatorname{size}[i+1].
$$

这里 $4=2\times2$，满足合并要求。前一个转置例子却有 $1\ne3\times2$。其他维度的拆分还有各自兼容条件，因此实用做法是：需要共享且明确理解布局时用 `view`，只要求得到指定形状时通常用 `reshape`；需要独立数值副本时明确 `clone`。

另外，`reshape(3,2)` 不是 `transpose(0,1)` 的替代写法。前者按既有逻辑顺序分成三行两列，后者交换轴的含义。形状一样，元素位置仍可能完全不同。

## 六个练习

### 1. 同样是 1，类型一定相同吗？

`torch.tensor([1,2])` 与 `torch.tensor([1.0,2.0])` 通常分别是什么类型？为什么本章输入显式指定 float64？

<details>
<summary>查看解答</summary>

前者通常推断为 int64，后者在未改变默认浮点类型时通常为 float32。本章指定 float64，是为了与前面 NumPy 例子的精度对齐，让数值检查更明确。不能因为打印出来的数值相似，就忽略矩阵乘法等操作对类型的要求。

</details>

### 2. 核对错误广播

预测形状为 `(4,1)`，标签为 `(4,)`，相减会得到什么形状？如何让它表示逐条误差？

<details>
<summary>查看解答</summary>

会得到 `(4,4)`，产生每个预测与每个标签的交叉组合。可以将预测取成 `prediction[:,0]`，使两边都为 `(4,)`；或者把标签变成 `labels[:,None]`，使两边都为 `(4,1)`。选择后保持后续损失的归约口径一致。

</details>

### 3. 共享转换后，谁会变化？

先创建 `shared=torch.from_numpy(array)`、`copy=shared.clone()`，再修改 array 的一个元素。shared 与 copy 哪个变化？

<details>
<summary>查看解答</summary>

shared 会看到原数组的修改，copy 的数值不变。from_numpy 在这里共享存储，clone 另存一份数值。这个回答只讨论存储；自动求导关系是否保留，需要另看相应操作规则。

</details>

### 4. 为什么形状一样仍可能不是同一张表？

从正文中按行写入 0 至 5 的两行三列表 A 出发，`A.reshape(3,2)` 和 `A.T` 各是什么？

<details>
<summary>查看解答</summary>

reshape 得到 `[[0,1],[2,3],[4,5]]`；转置得到 `[[0,3],[1,4],[2,5]]`。两者都为 `(3,2)`，但前者重新分配既有逻辑序列的行列，后者交换两个轴。只检查 shape 不足以证明样本和特征仍对应。

</details>

### 5. 非连续一定要先 contiguous 才能 view 吗？

正文步幅 `(4,2)`、形状 `(3,2)` 的切片给出了什么反例？

<details>
<summary>查看解答</summary>

它虽然不是默认连续布局，却满足这两个轴合并时 $4=2\times2$ 的步幅关系，能直接 view 成步幅 2 的一维张量。应检查兼容条件，而不是把“非连续”与“任何 view 都失败”划等号。

</details>

### 6. to 和 contiguous 能当作复制命令吗？

如果张量本来就在 CPU、类型也已经匹配，调用 to 或 contiguous 后能保证获得独立存储吗？

<details>
<summary>查看解答</summary>

不能。to 在设备和类型无需改变时可能返回原对象，contiguous 对已经连续的张量也可能返回原对象。如果需要独立数值存储，明确使用 clone，并用实际修改或受控检查验证，而不是靠变量名不同来判断复制成功。

</details>

## 数值准备好后，再记录它怎样算出来

我们已经能区分张量的形状、类型、设备和存储关系。下一章保留这些约定，为浮点参数开启梯度记录，让 PyTorch 按已经学过的链式法则完成反向计算。

