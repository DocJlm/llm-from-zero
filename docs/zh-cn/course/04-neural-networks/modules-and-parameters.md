---
id: course-torch-modules-parameters
title: 把权重放进模型：Module、Linear 与参数注册
description: 将手工两层网络逐项写成 nn.Module，核对 Linear 的权重方向、参数数目，以及参数、子模块、普通张量和 buffer 的区别。
kind: course
part: 第四编 · 神经网络与 PyTorch
order: 404
prerequisites:
  - id: course-torch-autograd
    title: 自动求导：让手算的链式法则变成可检查的程序
    link: ./autograd
related:
  - course-two-layer-representations
  - course-torch-tensors
goals:
  - 将已有矩阵公式逐项映射到 Module 与 Linear
  - 区分模型的计算过程与它管理的参数
  - 检查参数注册、子模块与 buffer，而不凭变量名判断
  - 计算总参数量和当前需要梯度的参数量
sources:
  - title: Module
    url: https://docs.pytorch.org/docs/2.8/generated/torch.nn.Module.html
    version: PyTorch 2.8，构造、forward、参数枚举和 register_buffer 小节
  - title: Linear
    url: https://docs.pytorch.org/docs/2.8/generated/torch.nn.Linear.html
    version: PyTorch 2.8，完整 API 正文及已安装版本 Python 实现
  - title: Parameter
    url: https://docs.pytorch.org/docs/2.8/generated/torch.nn.parameter.Parameter.html
    version: PyTorch 2.8，API 正文
---

# 把权重放进模型：Module、Linear 与参数注册

前几章的两层网络只有四组数字：第一层的权重和偏置，第二层的权重和偏置。我们把它们写成四个变量，还能一眼找到。层数多起来以后，问题变成：哪些数字属于模型？更新时怎样遍历？某一层放进另一层以后，还能找到里面的权重吗？

PyTorch 用 **模块（Module）**组织这些对象。一个模块既能拥有参数，也能定义输入怎样变成输出。它不必是一整个神经网络：一个仿射层是模块，几个层组合起来仍是模块。

先保持[401 的手工两层网络](./two-layer-representations)完全不变，只替换代码的组织方式。这样可以检查新写法有没有偷偷改掉计算。

## 先认清 Linear 的两个数字

下面是一层从两个输入数得到三个输出数的计算：

$$
\begin{aligned}
y_1&=x_1+2x_2+0.5,\\
y_2&=-x_1+3x_2-1,\\
y_3&=2x_1-x_2.
\end{aligned}
$$

输入 $[1,2]$ 时，三个结果是 $[5.5,4,0]$。每个输出需要两个权重和一个偏置，总共 $3\times2+3=9$ 个数。

PyTorch 把这样的层写成 `nn.Linear(2, 3)`：第一个数是每条输入的特征数，第二个数是输出特征数。这里的 `Linear` 默认带偏置，实际执行的是仿射变换。

```python
import torch
from torch import nn

layer = nn.Linear(2, 3, dtype=torch.float64)
with torch.no_grad():
    layer.weight.copy_(torch.tensor(
        [[1., 2.], [-1., 3.], [2., -1.]], dtype=torch.float64
    ))
    layer.bias.copy_(torch.tensor([0.5, -1., 0.], dtype=torch.float64))

x = torch.tensor([[1., 2.]], dtype=torch.float64)
y = layer(x)
manual = x @ layer.weight.T + layer.bias
print("权重、偏置形状：", tuple(layer.weight.shape), tuple(layer.bias.shape))
print("输出：", y.detach().tolist())
print("等于手写计算：", torch.allclose(y, manual))
print("参数数目：", sum(p.numel() for p in layer.parameters()))
```

输出形状为 `(1, 3)`，数值是 `[[5.5, 4.0, 0.0]]`。外面的那一层列表表示这批只有一条输入。

有一个方向必须记清楚：

$$
\begin{aligned}
X&:\ (B,d_{\mathrm{in}}),\\
A&:\ (d_{\mathrm{out}},d_{\mathrm{in}}),\\
Y&=XA^{\mathsf T}+b.
\end{aligned}
$$

$B$ 是这一批的记录数，$d_{\mathrm{in}}$ 和 $d_{\mathrm{out}}$ 分别是输入、输出维度。`layer.weight` 就是 $A$，它的**每一行对应一个输出**。

我们以前写 `X @ W` 时，$W$ 是“输入数 × 输出数”。因此把旧权重放入 `Linear` 时，应复制 $W^{\mathsf T}$。本例故意用了不同的输入、输出维度，方向写反就很容易发现；方阵尺寸相同时，写反可能不报错，却已经改了模型。[Linear 的官方形状约定](https://docs.pytorch.org/docs/2.8/generated/torch.nn.Linear.html)与此一致。

`copy_` 将数值写入现有张量，末尾的下划线表示原地修改。我们在 `no_grad` 中填写手工参数，避免把“填写初始值”记录为待求导的计算。这里没有用数据训练参数。

## 自己定义一个模块

第二编已经讲过类和对象。这里的 `class HandXOR(nn.Module)` 表示新类沿用 `nn.Module` 提供的参数管理等行为。你只需要补两件事：

- `__init__`：模型创建时，准备有哪些层和参数。
- `forward`：给定输入，本次计算按什么顺序执行。

```python
import torch
from torch import nn

class HandXOR(nn.Module):
    def __init__(self):
        super().__init__()
        self.hidden = nn.Linear(2, 2, dtype=torch.float64)
        self.output = nn.Linear(2, 1, dtype=torch.float64)
        with torch.no_grad():
            self.hidden.weight.copy_(torch.tensor(
                [[1., -1.], [-1., 1.]], dtype=torch.float64
            ))
            self.hidden.bias.zero_()
            self.output.weight.copy_(torch.tensor([[2., 2.]], dtype=torch.float64))
            self.output.bias.fill_(-1.)

    def forward(self, x):
        h = torch.relu(self.hidden(x))
        return self.output(h)

model = HandXOR()
x = torch.tensor([[0., 0.], [1., 0.], [0., 1.], [1., 1.]],
                 dtype=torch.float64)
logits = model(x)
print("分数：", logits.detach().squeeze(1).tolist())
print("预测：", (logits.squeeze(1) >= 0).to(torch.int64).tolist())
for name, parameter in model.named_parameters():
    print(name, tuple(parameter.shape), parameter.requires_grad)
print("参数数目：", sum(p.numel() for p in model.parameters()))
```

分数仍是 `[-1, 1, 1, -1]`，按分数大于等于零判为 1，预测为 `[0, 1, 1, 0]`。这是学习助手两个标记是否相异的四点例子，边界由我们指定；写成 `Module` 没有使它自动学会训练。

`super().__init__()` 先初始化父类的管理结构，之后才给 `self.hidden` 等属性赋值。`self.hidden` 和 `self.output` 都是 **子模块**。它们像类的普通属性一样访问，但赋值时会被 `Module` 登记起来。

参数名会显示为：

| 名字 | 形状 | 元素数 |
|---|---|---:|
| `hidden.weight` | `(2, 2)` | 4 |
| `hidden.bias` | `(2,)` | 2 |
| `output.weight` | `(1, 2)` | 2 |
| `output.bias` | `(1,)` | 1 |

总数为 9。`numel()` 返回张量包含多少个元素；`named_parameters()` 给出名称和参数对象，默认还会递归查找子模块里的参数。这就是外层模型能找到内部权重的原因。

调用时写 `model(x)`。PyTorch 会通过模块的调用过程进入 `forward`，同时保留框架的其他调用行为。直接写 `model.forward(x)` 在这个简单例子里可能数值相同，但会绕开模块调用时的附加机制，因此不应养成这种调用习惯。[Module 文档](https://docs.pytorch.org/docs/2.8/generated/torch.nn.Module.html#torch.nn.Module.forward)明确区分了这两条路径。

不要在每次 `forward` 里重新写 `nn.Linear(...)`。那会每次创建一组新参数，原来那组权重还没来得及学，下次就被另一组替换了。层一般在构造时创建，前向过程重复使用它们。

### 把同一张表抄进 Linear {#copy-directions}

[第 401 课的第二列翻倍](./two-layer-representations#transpose-trap)保留了四个分数。请把那一版写进 `HandXOR`。第一层按行存每个输出所需的权重，第二层只输出一个分数。先在纸上画出两张表，再打开答案。

<details><summary>该抄哪两行，才能让最后一条仍得 −1？</summary>

第一个隐藏单元算 $x_1-x_2$，所以第一行是 `[1., -1.]`。第二个算 $-2x_1+2x_2$，所以第二行是 `[-2., 2.]`。输出层改成一行 `[2., 1.]`。两处偏置保持原值。

在上面定义模型的代码里替换两张权重表，再运行一次。四个分数仍是 `[-1, 1, 1, -1]`。若把第一层写成 `[[1., -2.], [-1., 2.]]`，尺寸仍合适，最后一条却变成 0。看到零时记得检查用的是大于还是大于等于。

</details>

## 名字叫 weight，不代表它已经登记

在上一章，普通 Tensor 只要设置 `requires_grad=True` 就能求导。**能求导**和**被模块登记为参数**是两件事。

`nn.Parameter` 是一种专门用来表示模块参数的 Tensor。把它赋给模块属性，模块就会把它加入参数表。普通 Tensor 即使叫 `self.weight`，即使需要梯度，也不会因此自动进入这张表。[Parameter 的定义](https://docs.pytorch.org/docs/2.8/generated/torch.nn.parameter.Parameter.html)解释了这个区别。

这段完整代码故意让两个属性都参与计算：

```python
import torch
from torch import nn

class TwoNumbers(nn.Module):
    def __init__(self):
        super().__init__()
        self.registered = nn.Parameter(torch.tensor(2., dtype=torch.float64))
        self.ordinary = torch.tensor(3., dtype=torch.float64, requires_grad=True)

    def forward(self, x):
        return x * self.registered + self.ordinary

model = TwoNumbers()
model(torch.tensor(4., dtype=torch.float64)).backward()
print("登记名称：", [name for name, _ in model.named_parameters()])
print("两个梯度：", model.registered.grad.item(), model.ordinary.grad.item())
```

登记名称只有 `registered`，但梯度分别为 4 和 1。若后面只将 `model.parameters()` 交给更新参数的程序，`ordinary` 就不会被包含进去。不能靠“梯度不为 `None`”判断参数登记是否正确。

反过来，`nn.Parameter(..., requires_grad=False)` 仍是登记的参数，只是当前不需要为它计算梯度。谈“参数量”时最好分清：

- 总参数量：遍历所有登记参数，累加 `numel()`。
- 当前需要梯度的参数量：只对 `requires_grad` 为真的参数累加。

这两个数字在本章手工网络中都是 9。它们不包括普通缓存张量，也不包括下一节的 buffer。共享同一个参数对象时，默认参数枚举会去重，不能把对象被引用几次当成有几份独立权重。

<details><summary>接着运行 model.zero_grad(set_to_none=True)，两个梯度都清掉了吗？</summary>

只清掉了 `registered.grad`。接在 `TwoNumbers` 的例子后面运行这句，再打印 `model.registered.grad, model.ordinary.grad.item()`，会看到 `None 1.0`。模块按登记表清理梯度。即使一个变量能从这次前向拿到梯度，模块也未必知道该清理它。[模块的梯度清理规则](https://docs.pytorch.org/docs/2.8/generated/torch.nn.Module.html#torch.nn.Module.zero_grad)

</details>

## 有些数要跟着模型走，却不是要训练的权重

假设学习助手的一项数值特征，在训练集上的均值是 3。我们已经在[数据划分一章](../03-math-ml/data-splits-and-generalization)讲过：这个均值应从训练集确定，验证时沿用，不能拿验证集重新拟合。

它需要跟着模型一起转数据类型、移到相应设备，但不希望被当成可学习的权重。这样的状态可以登记成 **buffer（缓冲状态）**。

```python
import torch
from torch import nn

class CenteredScore(nn.Module):
    def __init__(self):
        super().__init__()
        self.weight = nn.Parameter(torch.tensor(2., dtype=torch.float64))
        self.bias = nn.Parameter(torch.tensor(1., dtype=torch.float64))
        self.register_buffer("center", torch.tensor(3., dtype=torch.float64))
        self.scratch = torch.tensor(9., dtype=torch.float64)

    def forward(self, x):
        return (x - self.center) * self.weight + self.bias

model = CenteredScore()
print("结果：", model(torch.tensor([2., 4.], dtype=torch.float64)).detach().tolist())
print("参数：", [name for name, _ in model.named_parameters()])
print("buffer：", [name for name, _ in model.named_buffers()])
print("状态名字：", list(model.state_dict()))
model.float()
print("转换后：", model.weight.dtype, model.center.dtype, model.scratch.dtype)
```

结果为 `[-1, 3]`。参数只有 `weight`、`bias`；buffer 只有 `center`。`state_dict()` 返回以名字为键的模型状态，本例含两个参数及默认持久保存的 `center`。这里只查看里面的名字，还没有写文件或做保存续训。

`model.float()` 会把浮点参数和 buffer 改为 `float32`。普通属性 `scratch` 仍是 `float64`，不会被这种模块管理操作自动转换。这个例子在 CPU 上就能检查“登记”的实际后果。

buffer 不是自动冻结或自动不可求导的另一种 Tensor。它的区别是管理身份：不在 `parameters()` 里。本例用的是默认不求导的常量，是否允许梯度仍与具体张量和计算有关。`register_buffer(..., persistent=False)` 可以让某个 buffer 不进入 `state_dict`，但它仍属于 buffer，仍接受相应的设备和类型转换。具体行为见 [register_buffer](https://docs.pytorch.org/docs/2.8/generated/torch.nn.Module.html#torch.nn.Module.register_buffer)。

## 模型长起来时，先查这几处

如果新层的参数没出现在 `named_parameters()` 中，先查它是否真的赋给了模块属性。把层放在普通 Python 列表里，不等于把列表里的层逐个登记。需要动态层列表时，可使用 `nn.ModuleList`：它负责登记，具体按什么顺序执行仍由 `forward` 决定。

如果报矩阵维度不匹配，检查输入最后一维是不是 `in_features`，再检查复制进来的权重是否是“输出 × 输入”。不要为了消掉报错随意增加转置。

如果更新似乎没有改变模型，先检查参数是否登记、是否需要梯度，以及后面交给更新程序的是不是这组参数。填初始值时用 `copy_` 修改现有参数，不要随手用一个普通 Tensor 替换它；这也能避免后续更新程序还引用着旧对象。

`Linear` 可以处理不止二维的输入。例如 `(2, 5, 3)` 输入 `Linear(3, 4)`，输出是 `(2, 5, 4)`：只改变最后一维，前面的记录组织方式保持不变。以后我们把一批句子的每个 token 都表示为向量时，这个规则会很常用。

## 六个练习

### 1. 算一层参数

`nn.Linear(3, 5)` 有多少个参数？若 `bias=False` 呢？

<details><summary>展开解答</summary>

权重形状为 `(5, 3)`，共有 15 个元素，偏置还有 5 个，合计 20。关闭偏置后只剩 15。这里数的是可调整的数值位置，不是 Python 变量的个数。

</details>

### 2. 给旧矩阵找位置

旧公式是 `Y = X @ W + b`，其中 `X.shape=(4, 2)`、`W.shape=(2, 3)`、`b.shape=(3,)`。应创建哪种 `Linear`，复制什么？

<details><summary>展开解答</summary>

创建 `nn.Linear(2, 3)`，将 `W.T` 复制到 `layer.weight`，将 `b` 复制到 `layer.bias`。输出为 `(4, 3)`。创建和输入的数据类型也要一致，例如都用 `float64`。

</details>

### 3. 梯度有了，为什么参数表里没有

把一个 `requires_grad=True` 的普通 Tensor 放在 `self.extra`，参与前向后得到了非零梯度。它一定出现在 `model.parameters()` 中吗？

<details><summary>展开解答</summary>

不一定，普通 Tensor 不会因需要梯度而自动注册。若它确实是一组待训练权重，应在构造时用 `nn.Parameter` 并赋给属性。若它是输入或临时值，就不应为“让它出现”而乱改身份。

</details>

### 4. 均值应该放在哪里

已由训练集确定的特征均值，要随模型转换类型，但不进入常规参数更新列表，该如何表达？

<details><summary>展开解答</summary>

可以用 `self.register_buffer("center", tensor)`。它默认进入模型状态，并接受模块的类型、设备转换；不在 `parameters()` 中。验证时复用训练均值，不能在每次前向中从验证输入重新估计。

</details>

### 5. 参数“减少”了吗

手工 XOR 模型有 9 个参数。把 `output.bias.requires_grad_(False)` 后，总参数量和当前需要梯度的参数量分别是多少？

<details><summary>展开解答</summary>

总量仍是 9，当前需要梯度的数量为 8。这个偏置没有从模型中消失，只是不再为它记录所需梯度。本例偏置原先没有旧梯度；若在已经训练的过程中冻结参数，还应正确处理旧梯度和更新程序，而不能只看这个计数。

</details>

### 6. 创建层的位置

为什么 `forward` 中临时创建 `nn.Linear(2, 1)`，与构造时设置 `self.output = nn.Linear(2, 1)` 不是一回事？

<details><summary>展开解答</summary>

前者每次调用都创建新的权重，也没有作为这个模型的稳定子模块登记。后者创建一次，此后重复使用同一组参数，外层模型能枚举到它们。训练需要改变并保留这一组数，否则上次更新没有可延续的对象。

</details>

现在网络结构和参数身份都能检查了。下一章要处理它们刚创建时的数值：为什么同一个结构，有的初始值让信号越来越小，有的却使它越传越大。
